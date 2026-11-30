---
title: 'Late-2026 US Economic Nexus Engineering: Illinois HB 2755 & Kentucky HB 757 200-Transaction Repeals, Marketplace Facilitators & NY/CT AND-Rules'
published: true
tags: [nodejs, ecommerce, taxtech, compliance]
description: 'Late-2026 51-jurisdiction US economic sales tax nexus engine architecture: Illinois HB 2755 & Kentucky HB 757 200-tx repeals, statutory marketplace inclusion matrices, NY/CT AND-rules, and deregistration flags.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/07-2026-us-sales-tax-nexus-il-ky-200-tx-repeal-engine.md'
---

Eight years after *South Dakota v. Wayfair*, U.S. economic sales tax nexus logic can no longer be modeled as a uniform "$100K or 200 transactions" rule. By **late 2026**, three statutory divergences break legacy tax monitors:

1. **2026 200-Transaction Repeals:** **Illinois HB 2755** (effective **January 1, 2026**) and **Kentucky HB 757** (effective **August 1, 2026**) eliminated their 200-transaction prongs—joining Utah (`Jul 2025`), Alaska ARSSTC (`Jan 2025`), North Carolina (`Jul 2024`), Indiana (`Jan 2024`), Louisiana (`Aug 2023`), South Dakota (`Jul 2023`), and Maine (`Jan 2022`).
2. **Asymmetric Marketplace Facilitator Counting:** Exactly **21 jurisdictions include** marketplace-facilitated sales (Amazon, Etsy, Walmart, TikTok Shop) toward a remote seller's threshold (`AK`, `CA`, `CT`, `DC`, `IA`, `KS`, `ME`, `MD`, `MI`, `NE`, `NV`, `NJ`, `NC`, `OH`, `RI`, `SC`, `SD`, `VT`, `WA`, `WV`, `WI`), while **26 exclude** them (`AL`, `AZ`, `AR`, `CO`, `FL`, `GA`, `HI`, `ID`, `IL`, `IN`, `KY`, `LA`, `MA`, `MN`, `MS`, `MO`, `NM`, `NY`, `ND`, `OK`, `PA`, `TN`, `TX`, `UT`, `VA`, `WY`).
3. **Conjunctive `AND` Thresholds (`NY` & `CT`):** New York (`$500K` **AND strictly `> 100`** transactions) and Connecticut (`$100K` **AND `>= 200`** transactions) require *both* conditions simultaneously.

Because Shopify, Stripe, WooCommerce, and Amazon order CSVs contain customer PII and channel margins, running a deterministic **51-jurisdiction** scanner locally in Node.js or browser RAM avoids uploading raw order ledgers to cloud dashboards.

## 1. Late-2026 51-Jurisdiction Rule Topology

All 50 states + DC map to four mutually exclusive boolean operators:

| Operator | Count | Jurisdictions | Trigger Formula |
| :--- | :---: | :--- | :--- |
| **`REVENUE_ONLY`** | **30** | `AL`/`MS` (`$250K`), `CA`/`TX` (`$500K`), plus 26 states at `$100K` (including **`IL`** & **`KY`**) | `countedRev >= revThreshold` |
| **`OR`** | **15** | `AR`, `DC`, `GA`, `HI`, `MD`, `MI`, `MN`, `NE`, `NV`, `NJ`, `OH`, `RI`, `VT`, `VA`, `WV` | `countedRev >= 100K \|\| countedTx >= 200` |
| **`AND`** | **2** | **`CT`** (`$100K` AND `>= 200`), **`NY`** (`$500K` AND **`> 100`**) | `revCrossed && txCrossed` |
| **`NONE`** | **4** | `DE`, `MT`, `NH`, `OR` (no statewide sales tax) | Always `NO_SALES_TAX` |

Two subtle edge cases matter in production code:
- **NY strict inequality (`>`):** NY Tax Law § 1101(b)(8)(iv) triggers at `countedTx > 100` (not `>= 100`) across the preceding 4 sales-tax quarters (`Mar–May`, `Jun–Aug`, `Sep–Nov`, `Dec–Feb`).
- **Progress percentage (`effectivePct`):** `OR` states use `max(revPct, txPct)` to raise `APPROACHING (>= 80%)` warnings early; `AND` states use `min(revPct, txPct)` so `$520K` across `20` NY orders reports `20.0%` progress, not `104%`.

## 2. IL HB 2755 & KY HB 757 Deregistration Flags & Exposure Math

A low-AOV seller with `205` Illinois orders (`$61,500`) crossed nexus in 2025 but falls below the `$100,000` revenue-only rule in 2026. Emitting **`DEREGISTRATION_CHECK_2026`** whenever `rule.repeal2026 && !crossed && countedTx >= 200` surfaces immediate filing-cost savings for SALT CPA review (accounting for trailing nexus and physical inventory).

Even in `INCLUDES` states (`NC`, `WA`, `CA`), estimated direct uncollected tax exposure applies *only* to net direct taxable sales (registered facilitators remit on marketplace orders):

```text
netDirectTaxable  = max(0, directRevenue - exemptRevenue - refunds)
estimatedExposure = crossed ? round(netDirectTaxable * avgCombinedRate) : 0
```

## 3. Runnable Node.js Late-2026 Nexus Evaluator

```javascript
// node --input-type=module
const RULES = {
  CA: { op: 'REVENUE_ONLY', rev: 500_000, tx: null, mkt: 'INCLUDES', rate: 0.0885 },
  CT: { op: 'AND',          rev: 100_000, tx: 200,  mkt: 'INCLUDES', rate: 0.0635 },
  FL: { op: 'REVENUE_ONLY', rev: 100_000, tx: null, mkt: 'EXCLUDES', rate: 0.0700 },
  IL: { op: 'REVENUE_ONLY', rev: 100_000, tx: null, mkt: 'EXCLUDES', rate: 0.0886, repeal2026: { bill: 'HB 2755', priorTx: 200 } },
  KY: { op: 'REVENUE_ONLY', rev: 100_000, tx: null, mkt: 'EXCLUDES', rate: 0.0600, repeal2026: { bill: 'HB 757', priorTx: 200 } },
  NC: { op: 'REVENUE_ONLY', rev: 100_000, tx: null, mkt: 'INCLUDES', rate: 0.0700 },
  NY: { op: 'AND',          rev: 500_000, tx: 100,  mkt: 'EXCLUDES', rate: 0.0853 },
  PA: { op: 'REVENUE_ONLY', rev: 100_000, tx: null, mkt: 'EXCLUDES', rate: 0.0634 },
  WA: { op: 'REVENUE_ONLY', rev: 100_000, tx: null, mkt: 'INCLUDES', rate: 0.0945 },
};

export function evaluateState(code, d, mode = 'statutory') {
  const r = RULES[code];
  const incl = mode === 'include' ? true : mode === 'exclude' ? false : r.mkt === 'INCLUDES';
  const rev = +(d.dirRev + (incl ? d.mktRev : 0)).toFixed(2);
  const tx = d.dirTx + (incl ? d.mktTx : 0);
  const revPct = (rev / r.rev) * 100, txPct = r.tx ? (tx / r.tx) * 100 : 0;

  let crossed = false, pct = revPct;
  if (r.op === 'REVENUE_ONLY') crossed = rev >= r.rev;
  else if (r.op === 'OR') { crossed = rev >= r.rev || tx >= r.tx; pct = Math.max(revPct, txPct); }
  else if (r.op === 'AND') {
    const txOk = code === 'NY' ? tx > r.tx : tx >= r.tx;
    crossed = rev >= r.rev && txOk;
    pct = Math.min(revPct, txPct);
  }

  const dereg = Boolean(r.repeal2026 && !crossed && tx >= r.repeal2026.priorTx);
  const status = crossed ? 'CROSSED' : dereg ? 'DEREGISTRATION_CHECK_2026' : pct >= 80 ? 'APPROACHING' : 'SAFE';
  const netDir = Math.max(0, d.dirRev - (d.exempt || 0) - (d.refunds || 0));
  return { code, status, incl, rev, tx, pct: +pct.toFixed(1), exp: crossed ? Math.round(netDir * r.rate) : 0 };
}

const sample = [
  ['FL', { dirRev: 112500, dirTx: 25,  mktRev: 15000, mktTx: 5,  exempt: 9000, refunds: 1000 }],
  ['NC', { dirRev: 62000,  dirTx: 20,  mktRev: 42000, mktTx: 14, exempt: 0,    refunds: 300 }],
  ['WA', { dirRev: 68000,  dirTx: 20,  mktRev: 45000, mktTx: 15, exempt: 0,    refunds: 1000 }],
  ['IL', { dirRev: 61500,  dirTx: 205, mktRev: 3600,  mktTx: 12 }],
  ['KY', { dirRev: 51000,  dirTx: 204, mktRev: 2500,  mktTx: 10 }],
  ['NY', { dirRev: 520000, dirTx: 20,  mktRev: 0,     mktTx: 0 }],
];
console.table(sample.map(([c, d]) => evaluateState(c, d, 'statutory')));
```

## 4. Verified Worked Ledger: 793 Orders (`$2,165,300` Gross)

Scanning a 793-order trailing-12-month ledger (`$1,751,200` direct + `$414,100` marketplace across 18 active states) in **`statutory`** mode yields **3 CROSSED**, **2 DEREGISTRATION_CHECK_2026**, **3 APPROACHING**, **39 SAFE**, and **4 NO_SALES_TAX** (`$17,826` estimated direct exposure):

| State | Rule (2026) | Mkt | Direct (Tx) | Mkt (Tx) | Counted (Tx) | Prog. | Status | Exposure |
| :---: | :--- | :---: | ---: | ---: | ---: | ---: | :--- | ---: |
| `FL` | `$100K` | `EXCL` | `$112.5K` (25) | `$15K` (5) | `$112.5K` (25) | `112.5%` | **`CROSSED`** | **`$7,175`** |
| `WA` | `$100K` | `INCL` | `$68.0K` (20) | `$45K` (15) | `$113.0K` (35) | `113.0%` | **`CROSSED`** | **`$6,332`** |
| `NC` | `$100K` | `INCL` | `$62.0K` (20) | `$42K` (14) | `$104.0K` (34) | `104.0%` | **`CROSSED`** | **`$4,319`** |
| `IL` | `$100K` (HB 2755) | `EXCL` | `$61.5K` (205) | `$3.6K` (12) | `$61.5K` (205) | `61.5%` | **`DEREGISTRATION_CHECK_2026`** | `$0` |
| `KY` | `$100K` (HB 757) | `EXCL` | `$51.0K` (204) | `$2.5K` (10) | `$51.0K` (204) | `51.0%` | **`DEREGISTRATION_CHECK_2026`** | `$0` |
| `CA` / `PA` / `CO` | `$500K`/`$100K` | Mixed | — | — | `88%`/`88%`/`84.6%` | `>=80%` | **`APPROACHING`** (3) | `$0` |
| `NY` | `$500K` & `>100` | `EXCL` | `$520.0K` (20) | `$0` (0) | `$520.0K` (20) | `20.0%` | `SAFE` (`AND` rule) | `$0` |
| `CT` | `$100K` & `200` | `INCL` | `$112.5K` (15) | `$0` (0) | `$112.5K` (15) | `7.5%` | `SAFE` (`AND` rule) | `$0` |

Marketplace mode changes the compliance footprint immediately: **`exclude`** misses `NC` and `WA` (`1` crossed: `FL`), **`statutory`** flags `FL`, `NC`, `WA` (`3`), and **`include`** falsely triggers `PA` (`4`: `$88K + $24K = $112K`). For SaaS/digital sellers, layer product taxability separately (`TX` taxes 80% of SaaS; `CT` taxes B2B SaaS at 1% vs. 6.35% B2C; Chicago levies an 11% PPLTT).

> *Disclaimer: Informational economic nexus screening only—not tax or legal advice. Verify physical nexus (FBA inventory, remote staff), local home-rule taxes (CO SUTS, Chicago PPLTT), and trailing nexus with a SALT CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [us-sales-tax-nexus-cli](https://github.com/hanzili/us-sales-tax-nexus-cli) and browser-local scanner [NexusSheet](https://nexus.hanzilla.co) running these late-2026 51-jurisdiction rules client-side.*
