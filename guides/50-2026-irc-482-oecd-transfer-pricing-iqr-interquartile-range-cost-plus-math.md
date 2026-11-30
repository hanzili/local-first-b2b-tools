---
title: 'Engineering a 2026 IRC §482 & OECD Transfer Pricing Engine in JavaScript: Interquartile Range (IQR), Median True-Up, §6662 Penalties & Chapter VII Cost-Plus Math'
published: true
tags: [nodejs, transferpricing, tax, finance]
description: 'Deterministic 2026 IRC §482 & OECD Transfer Pricing workbench in JavaScript: exact Treas. Reg. §1.482-1(e)(2)(iii)(C) Interquartile Range (Q1/Median/Q3) vs Excel PERCENTILE.INC trap, TNMM Net Cost Plus / Operating Margin / Berry Ratio / Resale-Minus PLIs, automatic Median True-Up, IRC §6662(e)/(h) 20%/40% penalties, OECD Chapter VII 0% Shareholder carve-out + 5% LVAIGS vs IRS SCM management fees, $0.00 balanced eliminating JEs, and Form 5472 / €750M CbCR (Form 8975) thresholds.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/50-2026-irc-482-oecd-transfer-pricing-iqr-interquartile-range-cost-plus-math.md'
---

**Cross-border intercompany pricing spreadsheets** fail IRS IRC §482 audits and trigger severe tax adjustments across five recurring bugs: calling Excel `PERCENTILE.INC` instead of the exact **Treas. Reg. §1.482-1(e)(2)(iii)(C)** quartile rule—falsely marking compliant tested parties as out-of-range by `30–60 bps`; assuming an out-of-range tested party adjusts merely to the nearest quartile edge (`Q1` or `Q3`) when **Treas. Reg. §1.482-1(e)(3)** snaps the result **all the way back to the `50th` percentile Median**; thinking **IRC §6662(e)/(h)** `20%/40%` valuation misstatement penalties only hit `$5M/$20M` Fortune 500s while overlooking the **`10% / 20%` of gross receipts** lower bound that catches mid-market subsidiaries; bundling **0% non-rechargeable Shareholder Costs** into **OECD Chapter VII** management fee pools or misbooking eliminating consolidation JEs; and missing **IRS Form 5472 `$25,000`** per-party penalties or the **`€750M` OECD CbCR vs. `$850M` IRS Form 8975** FX secondary-filing trap. Running transfer pricing benchmarks locally keeps comparable sets, intercompany agreements, and subsidiary trial balances private.

## 1. Exact Treas. Reg. §1.482-1(e)(2)(iii)(C) IQR Quartiles, PLIs & Median True-Up Math

Under **Treas. Reg. §1.482-1(e)(2)(iii)(C)**, quartiles over `n` sorted uncontrolled comparable Profit Level Indicators (`x[1] <= ... <= x[n]`, 1-indexed) do **not** use linear interpolation (`1 + (n - 1) * p`). Instead, for percentile `p` (`0.25`, `0.50`, `0.75`), compute `k = n * p`: if `k` is an **exact integer**, take the midpoint `(x[k] + x[k + 1]) / 2`; if `k` is **not an integer**, take the single observation `x[ceil(k)]`:

```text
Treas. Reg. §1.482-1(e)(2)(iii)(C) IQR & Profit Level Indicator (PLI) Formulas
  k                  = n * p                                         // p in {0.25, 0.50, 0.75}
  IRS_Percentile(p)  = isInteger(k) ? (x[k] + x[k + 1]) / 2 : x[ceil(k)]

  Net Cost Plus (NCP)= OperatingProfit / (COGS + OpEx)               // Captive R&D / Contract Mfg
  Operating Margin   = OperatingProfit / NetRevenue                  // Limited-Risk Distributor
  Berry Ratio        = GrossProfit / OperatingExpenses               // Routine Intermediary (>1.00x)
  Resale-Minus (RPM) = GrossProfit / ThirdPartyResaleRevenue         // TransferPrice = Rev*(1 - GM)

Automatic Median True-Up (Treas. Reg. §1.482-1(e)(3))
  InRange            = (TestedPLI >= Q1) AND (TestedPLI <= Q3)
  TargetPLI          = InRange ? TestedPLI : Median                  // Snaps to Median, NOT Q1/Q3
  MedianTrueUp       = InRange ? 0 : abs(BilledRevenue - round(TotalCosts * (1 + Median)))
```

- **Why Excel `PERCENTILE.INC` Breaks IRS Audits:** On `8` sorted Net Cost Plus (NCP) comparables (`[4.20%, 5.60%, 6.80%, 7.40%, 8.60%, 9.20%, 10.80%, 13.40%]`), **Treas. Reg. §1.482-1(e)(2)(iii)(C)** yields `Q1 = 6.20%`, `Median = 8.00%`, `Q3 = 10.00%` (whereas Excel `PERCENTILE.INC` narrows the band to `[6.50%, 9.60%]`, shrinking `Q1` by `+30 bps` and `Q3` by `-40 bps`!). A captive R&D subsidiary earning **`6.35%` NCP** passes cleanly under IRS law (`$0.00` adjustment), yet fails under Excel `PERCENTILE.INC`! On an odd `n = 7` sample (`[4.50%, 6.00%, 7.20%, 8.10%, 9.50%, 11.20%, 14.00%]`), the `ceil(k)` rule produces `[6.00%, 8.10%, 11.20%]` vs. Excel's `[6.60%, 8.10%, 10.35%]` (`60–85 bps` drift!).
- **Automatic Median Snap-Back & IRC §6662(e)/(h) `20% / 40%` Penalties:** When foreign captive R&D sub `DevSub` (`$25,000,000.00` costs) bills U.S. parent `USCo` `$28,500,000.00` (`14.00%` NCP > `Q3 10.00%`), §482 snaps `DevSub` back to the **`8.00%` Median** (`$27,000,000.00`), generating a **`$1,500,000.00`** U.S. taxable-income adjustment (**`+$500,000.00`** worse than a naive `Q3` boundary adjustment!). Under **IRC §6662(e)(1)(B)(ii)** and **§6662(h)(2)(A)(iii)** (absent contemporaneous **Treas. Reg. §1.6662-6(d)** documentation), the net §482 penalty triggers at the **lesser of `$5M` or `10%` of gross receipts (`20%` penalty)** and the **lesser of `$20M` or `20%` of gross receipts (`40%` penalty)**—in addition to the transactional `>= 200% / <= 50%` (`20%`) and `>= 400% / <= 25%` (`40%`) price tests. Thus, on `$12,000,000.00` U.S. gross receipts (`10% = $1.2M`), that `$1.5M` adjustment triggers **`$315,000.00`** tax (`21%`) + **`$63,000.00`** (`20%` penalty); on `$7,000,000.00` gross receipts (`20% = $1.4M`), it triggers the **`40%` gross penalty (`$126,000.00`)**!

```text
2026 IRC §482 & OECD Transfer Pricing Compliance Pipeline
 ├─ 1. Benchmark IQR: Sort Comparables -> Apply §1.482-1(e)(2)(iii)(C) k = n*p Rule (No Excel Drift)
 ├─ 2. Median True-Up: Outside [Q1, Q3] -> Snap to 50th Median -> Test §6662(e) 20% / §6662(h) 40%
 ├─ 3. Ch. VII Fees:  Carve Out 0% Shareholder Costs -> 5% OECD LVAIGS vs 0% IRS SCM -> $0.00 Elim JEs
 └─ 4. Global Filing: Form 5472 ($25K/Party + 30-Day Rolls) | €750M OECD CbCR vs $850M IRS Form 8975
```

## 2. OECD Chapter VII Management Fees, `$0.00` Eliminating JEs, Form 5472 & CbCR Thresholds

- **OECD Chapter VII Intercompany Management Fee Allocation (LVAIGS vs. IRS SCM):** Headquarters shared-service pools must first strip out **Shareholder / Stewardship Costs** (board governance, parent investor relations, M&A equity structuring, consolidated statutory audit — **OECD ¶7.9–7.10**, **Treas. Reg. §1.482-9(l)(3)(iv)**), which carry a mandatory **`0.00%` recharge** and stay on the parent's books. Remaining direct-charged and pooled routine back-office services (IT helpdesk, payroll ops, AP/AR) are allocated via objective keys (headcount/revenue) under either:
  1. **OECD `5.00%` LVAIGS Safe Harbor (Chapter VII Section D, ¶7.43–7.65):** Applies a fixed `5.00%` markup without a bespoke benchmark study; or
  2. **IRS Services Cost Method (SCM, Treas. Reg. §1.482-9(b)):** Permits a **`0.00%` markup (at cost)** for specified covered back-office services (**Rev. Proc. 2007-13**) or low-margin services (`median <= 7%`) that are not core business activities.
- **Balanced `$0.00` Eliminating Consolidation JEs:** On a `$3,000,000.00` HQ cost pool (`$450,000.00` Shareholder carve-out, `$150,000.00` direct-charged routine LVAIGS onboarding to `DE_GmbH`, `$2,400,000.00` pooled across `US_Parent 40% / UK_Ltd 35% / DE_GmbH 25%`), `US_Parent` retains `$1,410,000.00` at cost and invoices subsidiaries **`$1,669,500.00`** under OECD `5.00%` LVAIGS (`$1,590,000.00` cost + **`$79,500.00`** markup) vs. **`$1,590,000.00`** under IRS SCM. In GAAP/IFRS consolidation, eliminating intercompany revenue/expense (`$1,669,500.00`) and IC A/R & A/P (`$1,669,500.00`) totals **`$3,339,000.00` DR = `$3,339,000.00` CR (`$0.00` net proof)**, restoring consolidated HQ expense to exactly `$3,000,000.00`.
- **Form 5472 `$25,000` Penalty & `€750M` OECD CbCR (`Form 8975`) FX Trap:**

```text
Statutory Reporting & Penalty Threshold Formulas
  Form5472_Penalty   = RelatedParties * $25,000 * (1 + ceil(DaysPast90DayIRSNotice / 30))
  OECD_CbCR_Trigger  = (GroupRevenue_USD / EUR_USD_FX) >= €750,000,000
  IRS_8975_Trigger   = GroupRevenue_USD >= $850,000,000
  SecondaryCbCR_Trap = (!IRS_8975_Trigger) AND OECD_CbCR_Trigger     // EU local filing exposure!
```

  Any `25%` foreign-owned U.S. corporation—or **foreign-owned single-member U.S. disregarded LLC** (**Treas. Reg. §301.7701-2(c)(2)(vi)**)—that misses **Form 5472** for `3` foreign related parties and runs `60` days past the IRS 90-day cure notice owes **`$225,000.00`** (`3 * $25,000` initial + `3 * 2 * $25,000` continuation) even with `$0.00` U.S. taxable income! Likewise, a U.S.-parented group with **`$830,000,000.00`** revenue sits *below* the IRS **Form 8975 `$850M`** floor (**Treas. Reg. §1.6038-4(h)**), yet at `1.08 EUR/USD` equals **`€768,518,518.52 >= €750M`**, exposing EU subsidiaries to local **secondary CbCR filing** unless the U.S. parent files Form 8975 voluntarily.

## 3. Runnable Node.js 2026 IRC §482 & OECD Transfer Pricing Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

// 1. Exact Treas. Reg. §1.482-1(e)(2)(iii)(C) quartile rule vs Excel PERCENTILE.INC
export function irs482Percentile(sorted, p) {
  const k = sorted.length * p;
  return Number.isInteger(k) ? r4((sorted[k - 1] + sorted[k]) / 2) : r4(sorted[Math.ceil(k) - 1]);
}

export function excelPercentileInc(sorted, p) {
  const pos = (sorted.length - 1) * p, lo = Math.floor(pos), hi = Math.ceil(pos);
  return r4(sorted[lo] + (pos - lo) * (sorted[hi] - sorted[lo]));
}

export function computeIqr(values) {
  const s = [...values].sort((a, b) => a - b);
  return {
    irs: { q1: irs482Percentile(s, 0.25), med: irs482Percentile(s, 0.50), q3: irs482Percentile(s, 0.75) },
    excel: { q1: excelPercentileInc(s, 0.25), med: excelPercentileInc(s, 0.50), q3: excelPercentileInc(s, 0.75) },
  };
}

// 2. Profit Level Indicators (NCP, Operating Margin, Berry Ratio, Resale-Minus)
export function calcPlis({ revenue, cogs, opex }) {
  const gp = r2(revenue - cogs), totalCosts = r2(cogs + opex), opProfit = r2(revenue - totalCosts);
  return { gp, totalCosts, opProfit, ncp: opProfit / totalCosts, om: opProfit / revenue, berry: gp / opex, rpmGm: gp / revenue };
}

// 3. Automatic Median True-Up & IRC §6662(e)/(h) Net §482 Penalty Calculator
export function evalTestedPartyNcp({ name, totalCosts, billedRevenue, iqr, usGrossReceipts, corpTaxRate = 0.21 }) {
  const actualNcp = r2(billedRevenue - totalCosts) / totalCosts;
  const inRange = actualNcp >= iqr.q1 && actualNcp <= iqr.q3;
  const targetNcp = inRange ? actualNcp : iqr.med;
  const armLengthCharge = r2(totalCosts * (1 + targetNcp));
  const adjustment = inRange ? 0 : r2(Math.abs(billedRevenue - armLengthCharge));
  const medianSnapExtra = inRange ? 0 : r2(Math.abs(r2(totalCosts * (1 + iqr.q3)) - armLengthCharge));

  const thresh20 = Math.min(5000000, r2(usGrossReceipts * 0.10));
  const thresh40 = Math.min(20000000, r2(usGrossReceipts * 0.20));
  const penaltyRate = adjustment > thresh40 ? 0.40 : adjustment > thresh20 ? 0.20 : 0;
  const addlTax = r2(adjustment * corpTaxRate), penaltyAmt = r2(addlTax * penaltyRate);
  return { name, actualNcp, inRange, targetNcp, adjustment, medianSnapExtra, penaltyRate, addlTax, penaltyAmt, totalCashHit: r2(addlTax + penaltyAmt) };
}

// 4. OECD Chapter VII Management Fee Pool (0% Shareholder Carve-Out, 5% LVAIGS vs 0% IRS SCM) & $0.00 Elim JEs
export function allocateMgmtFees({ totalHqPool, shareholderCosts, directChargeDe, shares, lvaigsMarkup = 0.05 }) {
  const allocablePool = r2(totalHqPool - shareholderCosts - directChargeDe);
  const rows = shares.map((s) => {
    const baseAlloc = r2(allocablePool * s.weight);
    const direct = s.entity === 'DE_GmbH' ? directChargeDe : 0;
    const retainedShareholder = s.entity === 'US_Parent' ? shareholderCosts : 0;
    const costBase = r2(baseAlloc + direct + retainedShareholder);
    const isParent = s.entity === 'US_Parent';
    const lvaigsMarkupAmt = isParent ? 0 : r2(costBase * lvaigsMarkup);
    const lvaigsFee = isParent ? 0 : r2(costBase + lvaigsMarkupAmt);
    const scmFee = isParent ? 0 : costBase;
    return { entity: s.entity, baseAlloc, direct, retainedShareholder, costBase, lvaigsMarkupAmt, lvaigsFee, scmFee };
  });

  const subs = rows.filter((r) => r.entity !== 'US_Parent');
  const totalIcLvaigs = r2(subs.reduce((a, b) => a + b.lvaigsFee, 0));
  const totalIcScm = r2(subs.reduce((a, b) => a + b.scmFee, 0));
  const totalIcMarkup = r2(subs.reduce((a, b) => a + b.lvaigsMarkupAmt, 0));
  const elimJEs = [
    { acct: 'DR IC Management Fee Revenue (US_Parent)', dr: totalIcLvaigs, cr: 0 },
    ...subs.map((s) => ({ acct: `CR IC Management Fee Expense (${s.entity})`, dr: 0, cr: s.lvaigsFee })),
    ...subs.map((s) => ({ acct: `DR IC Payable — Due to US_Parent (${s.entity})`, dr: s.lvaigsFee, cr: 0 })),
    { acct: 'CR IC Receivable — Due from Subs (US_Parent)', dr: 0, cr: totalIcLvaigs },
  ];
  const totDr = r2(elimJEs.reduce((a, b) => a + b.dr, 0)), totCr = r2(elimJEs.reduce((a, b) => a + b.cr, 0));
  return { allocablePool, rows, totalIcLvaigs, totalIcScm, totalIcMarkup, totDr, totCr, proof: r2(totDr - totCr) };
}

// 5. Form 5472 Penalty & OECD CbCR / IRS Form 8975 Thresholds
export function check5472AndCbcr({ relatedParties, daysPast90DayNotice, groupRevUsd, eurUsdRate }) {
  const initial5472 = r2(relatedParties * 25000);
  const continuation5472 = r2(relatedParties * (daysPast90DayNotice > 0 ? Math.ceil(daysPast90DayNotice / 30) : 0) * 25000);
  const groupRevEur = r2(groupRevUsd / eurUsdRate);
  return {
    initial5472, continuation5472, total5472Penalty: r2(initial5472 + continuation5472),
    groupRevEur, triggersIrs8975: groupRevUsd >= 850000000, triggersOecdCbcr: groupRevEur >= 750000000,
    secondaryFilingTrap: groupRevUsd < 850000000 && groupRevEur >= 750000000,
  };
}

const iqr8 = computeIqr([0.042, 0.056, 0.068, 0.074, 0.086, 0.092, 0.108, 0.134]);
const iqr7 = computeIqr([0.045, 0.060, 0.072, 0.081, 0.095, 0.112, 0.140]);
const pliDist = calcPlis({ revenue: 40000000, cogs: 32000000, opex: 6400000 });
const cases = [
  evalTestedPartyNcp({ name: 'DevSub Borderline (6.35% NCP)', totalCosts: 25000000, billedRevenue: 26587500, iqr: iqr8.irs, usGrossReceipts: 12000000 }),
  evalTestedPartyNcp({ name: 'DevSub Overcharge ($12M US Rev)', totalCosts: 25000000, billedRevenue: 28500000, iqr: iqr8.irs, usGrossReceipts: 12000000 }),
  evalTestedPartyNcp({ name: 'DevSub Overcharge ($7M US Rev)', totalCosts: 25000000, billedRevenue: 28500000, iqr: iqr8.irs, usGrossReceipts: 7000000 }),
  evalTestedPartyNcp({ name: 'Enterprise Sub ($100M US Rev)', totalCosts: 100000000, billedRevenue: 114000000, iqr: iqr8.irs, usGrossReceipts: 100000000 }),
  evalTestedPartyNcp({ name: 'Enterprise Sub ($200M US Rev)', totalCosts: 220000000, billedRevenue: 259600000, iqr: iqr8.irs, usGrossReceipts: 200000000 }),
];
const mgmt = allocateMgmtFees({
  totalHqPool: 3000000, shareholderCosts: 450000, directChargeDe: 150000,
  shares: [{ entity: 'US_Parent', weight: 0.40 }, { entity: 'UK_Ltd', weight: 0.35 }, { entity: 'DE_GmbH', weight: 0.25 }],
});
const reg = check5472AndCbcr({ relatedParties: 3, daysPast90DayNotice: 60, groupRevUsd: 830000000, eurUsdRate: 1.08 });

console.log('IQR_N8:', { irs: Object.fromEntries(Object.entries(iqr8.irs).map(([k, v]) => [k, pct(v)])), excel: Object.fromEntries(Object.entries(iqr8.excel).map(([k, v]) => [k, pct(v)])) });
console.log('IQR_N7:', { irs: Object.fromEntries(Object.entries(iqr7.irs).map(([k, v]) => [k, pct(v)])), excel: Object.fromEntries(Object.entries(iqr7.excel).map(([k, v]) => [k, pct(v)])) });
console.log('PLI_DIST:', { gp: $(pliDist.gp), opProfit: $(pliDist.opProfit), ncp: pct(pliDist.ncp), om: pct(pliDist.om), berry: `${pliDist.berry.toFixed(2)}x`, rpmGm: pct(pliDist.rpmGm) });
console.log('TRUEUP_6662:', cases.map((t) => ({ name: t.name, ncp: pct(t.actualNcp), inRange: t.inRange, target: pct(t.targetNcp), adj: $(t.adjustment), snapExtra: $(t.medianSnapExtra), penRate: pct(t.penaltyRate), tax: $(t.addlTax), pen: $(t.penaltyAmt), total: $(t.totalCashHit) })));
console.log('MGMT_FEES:', { pool: $(mgmt.allocablePool), icLvaigs: $(mgmt.totalIcLvaigs), icScm: $(mgmt.totalIcScm), markup: $(mgmt.totalIcMarkup), jeDr: $(mgmt.totDr), jeCr: $(mgmt.totCr), proof: $(mgmt.proof) });
console.log('REG_5472_CBCR:', { init: $(reg.initial5472), cont: $(reg.continuation5472), total: $(reg.total5472Penalty), revEur: `€${reg.groupRevEur.toLocaleString('en-US', { minimumFractionDigits: 2 })}`, trap: reg.secondaryFilingTrap });
```

## 4. Verified 2026 IRC §482 IQR, Median True-Up, Chapter VII & Eliminating JE Tie-Out

**Treas. Reg. §1.482-1(e)(2)(iii)(C) Quartiles vs. Excel `PERCENTILE.INC` Drift & Distributor PLI Check:**

| Benchmark Set / PLI Test | **IRS §1.482 IQR (`Q1` / `Med` / `Q3`)** | Excel `PERCENTILE.INC` | Boundary Drift (`Q1` / `Q3`) | Compliance Impact |
| :--- | :---: | :---: | :---: | :--- |
| **`n = 8` NCP Comps (`k = 2, 4, 6`)** | **`6.20%` / `8.00%` / `10.00%`** | `6.50%` / `8.00%` / `9.60%` | `+30 bps` / `-40 bps` | `6.35%` Tested Party: **IRS PASS** vs. Excel FAIL |
| **`n = 7` NCP Comps (`ceil(k)`)** | **`6.00%` / `8.10%` / `11.20%`** | `6.60%` / `8.10%` / `10.35%` | `+60 bps` / `-85 bps` | Exact observation rule widens arm's-length band |
| **Distributor PLIs (`$40M` Rev, `$32M` COGS, `$6.4M` OpEx)** | **GP `$8.00M` / EBIT `$1.60M`** | **NCP `4.17%` / OM `4.00%`** | **Berry `1.25x` / RPM `20.00%`** | All 4 TNMM/RPM PLIs reconciled to exact cent |

**Automatic Median True-Up (`8.00%` Target on `[6.20%, 10.00%]`) & IRC §6662(e)/(h) Penalty Exposure (`21%` U.S. Corp Tax):**

| Tested Party Scenario | Actual NCP | Status -> Target | **§482 Adjustment** | Extra Median Snap vs. Q3 | Penalty Tier | Add'l Tax (`21%`) | **§6662 Penalty** | **Total Cash Hit** |
| :--- | :---: | :---: | ---: | ---: | :---: | ---: | ---: | ---: |
| **DevSub Borderline (`$12M` US Rev)** | `6.35%` | **PASS** -> `6.35%` | `$0.00` | `$0.00` | `0.00%` | `$0.00` | `$0.00` | **`$0.00`** |
| **DevSub Overcharge (`$12M` US Rev)** | `14.00%` | **FAIL** -> `8.00%` | **`$1,500,000.00`** | `+$500,000.00` | **`20.00%`** (`>$1.2M`) | `$315,000.00` | **`$63,000.00`** | **`$378,000.00`** |
| **DevSub Overcharge (`$7M` US Rev)** | `14.00%` | **FAIL** -> `8.00%` | **`$1,500,000.00`** | `+$500,000.00` | **`40.00%`** (`>$1.4M`) | `$315,000.00` | **`$126,000.00`** | **`$441,000.00`** |
| **Enterprise Sub (`$100M` US Rev)** | `14.00%` | **FAIL** -> `8.00%` | **`$6,000,000.00`** | `+$2,000,000.00` | **`20.00%`** (`>$5.0M`) | `$1,260,000.00` | **`$252,000.00`** | **`$1,512,000.00`** |
| **Enterprise Sub (`$200M` US Rev)** | `18.00%` | **FAIL** -> `8.00%` | **`$22,000,000.00`** | `+$4,400,000.00` | **`40.00%`** (`>$20.0M`) | `$4,620,000.00` | **`$1,848,000.00`** | **`$6,468,000.00`** |

**OECD Chapter VII HQ Management Fee Pool (`$3,000,000.00` Total: `$450K` 0% Shareholder, `$150K` Direct LVAIGS, `$2.4M` Pooled):**

| Legal Entity | Allocation Key | Pooled Share | Direct / Retained | Total Cost Base | **OECD `5%` LVAIGS Billing** (`Markup`) | **IRS `0%` SCM Billing** |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **`US_Parent` (Retained — Non-Billed)** | `40.00%` | `$960,000.00` | `$450,000.00` (`0%` SH) | `$1,410,000.00` | `$0.00` (`Retained at Cost`) | `$0.00` (`Retained`) |
| **`UK_Ltd` (IC Billed)** | `35.00%` | `$840,000.00` | `$0.00` | `$840,000.00` | **`$882,000.00`** (`+$42,000.00`) | **`$840,000.00`** |
| **`DE_GmbH` (IC Billed)** | `25.00%` | `$600,000.00` | `$150,000.00` (Direct) | `$750,000.00` | **`$787,500.00`** (`+$37,500.00`) | **`$750,000.00`** |
| **Group Cost / Intercompany Total** | **`100.00%`** | **`$2,400,000.00`** | **`$600,000.00`** | **`$3,000,000.00`** | **`$1,669,500.00`** (**`+$79,500.00`**) | **`$1,590,000.00`** |

- **`$0.00` Balanced Eliminating Consolidation JEs (OECD `5%` LVAIGS Basis):**
  - P&L Elimination: `DR IC Management Fee Revenue (US_Parent) $1,669,500.00` / `CR IC Expense (UK_Ltd) $882,000.00` / `CR IC Expense (DE_GmbH) $787,500.00`.
  - Balance Sheet Elimination: `DR IC Payable (UK_Ltd) $882,000.00` / `DR IC Payable (DE_GmbH) $787,500.00` / `CR IC Receivable (US_Parent) $1,669,500.00`.
  - **Consolidation Proof:** Total Debits **`$3,339,000.00`** = Total Credits **`$3,339,000.00`** (**`$0.00` Variance**; consolidated HQ expense returns cleanly to `$3,000,000.00`).
- **Form 5472 & OECD CbCR (`Form 8975`) Compliance Alerts:**
  - **Form 5472 Penalty (`3` Foreign Related Parties, `60` Days Past IRS 90-Day Notice):** `$75,000.00` initial (`3 * $25,000`) + `$150,000.00` continuation (`3 * 2 * $25,000`) = **`$225,000.00`** statutory penalty.
  - **CbCR FX Secondary-Filing Trap (`$830,000,000.00` Revenue @ `1.08 EUR/USD`):** Below IRS Form 8975's `$850M` threshold (`triggersIrs8975 = false`), yet equals **`€768,518,518.52 >= €750M`** (`triggersOecdCbcr = true`) -> **SECONDARY FILING TRAP** in EU jurisdictions unless U.S. parent voluntarily files Form 8975.

> *Disclaimer: Technical educational and preparation reference for IRC §482 interquartile range statistics, Profit Level Indicators, IRC §6662(e)/(h) penalty thresholds, OECD Chapter VII management fee allocations, and Form 5472 / Form 8975 CbCR rules only—not CPA, international tax, legal, or transfer-pricing economist advice. Contemporaneous Treas. Reg. §1.6662-6(d) documentation, functional/FAR analyses, local-country LVAIGS adoption, withholding taxes on management fees, and DEMPE intangible rules must be reviewed with a qualified international tax advisor.*

*Author disclosure: I maintain the browser-local transfer pricing and intercompany benchmark workbench [TransferPricingSheet](https://transferprice.hanzilla.co), its zero-dependency MIT Node.js CLI companion [`oecd-irc482-transfer-pricing-iqr-cli`](https://github.com/hanzili/oecd-irc482-transfer-pricing-iqr-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these exact Treas. Reg. §1.482-1(e)(2)(iii)(C) IQR solvers, Median True-Up calculations, OECD Chapter VII LVAIGS/SCM fee allocations, and `$0.00` balanced eliminating consolidation JEs client-side.*
