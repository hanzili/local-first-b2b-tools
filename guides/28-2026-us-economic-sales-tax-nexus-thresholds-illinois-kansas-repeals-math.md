---
title: 'Building a 2026 50-State US Economic Sales Tax Nexus Engine in JavaScript: IL/UT/AK/KS Repeals, Measurement Bases, TTM Windows & Penalty/VDA Accruals'
published: true
tags: [nodejs, ecommerce, taxtech, compliance]
description: 'Engineering spec for a 2026 post-Wayfair US economic nexus evaluator in JavaScript: 200-transaction repeals (IL HB 2755, UT SB 47, AK ARSSTC, KS revenue-only), gross vs. retail vs. taxable vs. marketplace-excluded measurement bases, TTM vs. calendar-year lookbacks, and penalty/interest VDA accrual math.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/28-2026-us-economic-sales-tax-nexus-thresholds-illinois-kansas-repeals-math.md'
---

Post-*Wayfair* monitors fail across four rules: keeping static "`$100K` or `200` transactions" logic after **2025–2026 200-transaction repeals** in **Illinois (`HB 2755`, Jan 2026)**, **Utah (`SB 47`, Jul 2025)**, **Alaska (`ARSSTC`, Jan 2025)**, and **Kentucky (`HB 757`, Aug 2026)**—plus **Kansas's `$100K` revenue-only rule (`SB 50`)**; applying one gross base instead of each state's **statutory measurement base** (gross vs. retail vs. taxable, with asymmetric **marketplace facilitator** rules); mixing **trailing-12-month (`TTM`)**, **prior-or-current**, and **prior-year-only** (`FL`, `AL`) lookbacks; and omitting **uncollected tax**, **penalties**, **interest**, and **VDA** waivers. Running locally keeps customer PII and margins private.

## 1. 2026 Repeals, 4 Statutory Measurement Bases & Lookback Windows

A 50-state + DC engine parameterizes **operator** (`REV`, `OR`, `AND`, or `NONE` for `DE`/`MT`/`NH`/`OR`), **measurement base** $B_s$, and **lookback window** $W_s$:

```text
2026 Economic Nexus Pipeline (Per State s)
 ├─ Base:   GROSS_INCL_MKT (KS,AK,CA,WA,NJ) | GROSS_EXCL_MKT (UT,TX,CO,PA)
 │          RETAIL_EXCL_MKT (IL,NY)         | TAX_EXCL_MKT (FL)
 ├─ Window: PRIOR_CY (FL,AL) | PRIOR_OR_CUR (KS,UT,AK,NJ) | TTM_12M/4Q (TX,IL,NY)
 └─ Gate:   REV (30) | OR (15 legacy >=200 tx) | AND (NY >100; CT >=200)
```

Two traps recur: (1) evaluate `CY 2025` and `CY 2026` **independently** in `PRIOR_OR_CUR` states rather than mixing `max(rev)` and `max(tx)` across years; (2) bases flip outcomes—**Illinois (`RETAIL_EXCL_MKT`)** counts `$76,000` of `$150,000` gross (`219` tx, **SAFE** post-HB 2755), while **Kansas (`GROSS_INCL_MKT`)** crosses `$100K` via `$54,000` direct + `$52,000` marketplace = **`$106,000`**.

## 2. Uncollected Exposure, Penalty/Interest Accrual & VDA Waiver Math

Exposure applies strictly to post-trigger **uncollected direct taxable sales** $U_s$ (registered facilitators remit on marketplace orders; valid certificates exempt resale). Over $m_s$ unfiled months with combined rate $r_s$, monthly penalty $p_s$ (capped at $p_{\max,s}$), and annual interest $i_s$:

$$\text{Tax}_s = U_s r_s, \qquad \text{Pen}_s = \text{Tax}_s \min(p_{\max,s},\; p_s m_s), \qquad \text{Int}_s = \text{Tax}_s \frac{i_s}{12} m_s$$

$$\text{Audit}_s = \text{Tax}_s + \text{Pen}_s + \text{Int}_s, \qquad \text{VDA}_s = \text{Tax}_s + \text{Int}_s \quad (\text{100\% penalty waiver})$$

## 3. Runnable Node.js 2026 Economic Nexus & VDA Exposure Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const ST = {
  IL: { op:'REV', r:100e3, t:0,   b:'RETAIL_EXCL_MKT', w:'TTM_4Q',       rt:0.0886, pm:0.02, pc:0.25, ir:0.08 },
  KS: { op:'REV', r:100e3, t:0,   b:'GROSS_INCL_MKT',  w:'PRIOR_OR_CUR', rt:0.0865, pm:0.01, pc:0.24, ir:0.09 },
  UT: { op:'REV', r:100e3, t:0,   b:'GROSS_EXCL_MKT',  w:'PRIOR_OR_CUR', rt:0.0719, pm:0.02, pc:0.10, ir:0.07 },
  AK: { op:'REV', r:100e3, t:0,   b:'GROSS_INCL_MKT',  w:'PRIOR_OR_CUR', rt:0.0182, pm:0.05, pc:0.25, ir:0.09 },
  FL: { op:'REV', r:100e3, t:0,   b:'TAX_EXCL_MKT',    w:'PRIOR_CY',     rt:0.0700, pm:0.05, pc:0.25, ir:0.11 },
  TX: { op:'REV', r:500e3, t:0,   b:'GROSS_EXCL_MKT',  w:'TTM_12M',      rt:0.0820, pm:0.05, pc:0.10, ir:0.085 },
  NJ: { op:'OR',  r:100e3, t:200, b:'GROSS_INCL_MKT',  w:'PRIOR_OR_CUR', rt:0.0660, pm:0.05, pc:0.25, ir:0.10 },
  NY: { op:'AND', r:500e3, t:100, b:'RETAIL_EXCL_MKT', w:'TTM_4Q',       rt:0.0853, pm:0.05, pc:0.30, ir:0.145 },
};
// d = [dirTax, dirEx, dirWhs, mkt, dirTx, exTx, whsTx, mktTx]
const meas = ([dt, de, dw, mk, tx, ex, wx, mx], b) =>
  b === 'GROSS_INCL_MKT'  ? { rev: r2(dt + de + dw + mk), tx: tx + ex + wx + mx } :
  b === 'GROSS_EXCL_MKT'  ? { rev: r2(dt + de + dw),      tx: tx + ex + wx } :
  b === 'RETAIL_EXCL_MKT' ? { rev: r2(dt + de),           tx: tx + ex } : { rev: r2(dt), tx };

const test = (c, s, d) => {
  const m = meas(d, s.b), rh = m.rev >= s.r, th = s.t ? (c === 'NY' ? m.tx > s.t : m.tx >= s.t) : false;
  const hit = s.op === 'REV' ? rh : s.op === 'OR' ? (rh || th) : (rh && th);
  const prog = s.op === 'REV' ? m.rev / s.r : s.op === 'OR' ? Math.max(m.rev / s.r, m.tx / s.t) : Math.min(m.rev / s.r, m.tx / s.t);
  return { ...m, hit, prog };
};

export function evalNexus(c, per, uncoll, mos) {
  const s = ST[c];
  const w = s.w === 'PRIOR_CY' ? test(c, s, per.p) : s.w.startsWith('TTM') ? test(c, s, per.t) : (() => {
    const a = test(c, s, per.p), b = test(c, s, per.c); return a.hit ? a : b.hit ? b : (b.prog >= a.prog ? b : a);
  })();
  const tax = w.hit ? r2(uncoll * s.rt) : 0, pen = w.hit ? r2(tax * Math.min(s.pc, s.pm * mos)) : 0;
  const int = w.hit ? r2(tax * (s.ir / 12) * mos) : 0;
  return { c, base: s.b, win: s.w, rev: w.rev, tx: w.tx, hit: w.hit, tax, pen, int, audit: r2(tax + pen + int), vda: r2(tax + int) };
}

const z = [0,0,0,0,0,0,0,0];
const rows = [
  ['IL', { p: z, c: z, t: [68e3, 8e3, 48e3, 26e3, 205, 14, 12, 64] }, 68e3, 6],
  ['KS', { p: [48e3,0,0,40e3,95,0,0,80], c: [54e3,0,0,52e3,110,0,0,104], t: z }, 42e3, 8],
  ['UT', { p: [50e3,0,30e3,15e3,210,0,5,30], c: [64e3,0,42e3,19e3,225,0,7,38], t: z }, 38e3, 5],
  ['AK', { p: [41e3,0,0,21e3,185,0,0,60], c: [46e3,0,0,25e3,162,0,0,56], t: z }, 46e3, 4],
  ['FL', { p: [88e3,16e3,28e3,35e3,140,24,6,70], c: [134e3,19e3,32e3,40e3,210,30,8,82], t: z }, 134e3, 6],
  ['TX', { p: z, c: z, t: [390e3,0,145e3,90e3,420,0,18,150] }, 165e3, 6],
  ['NJ', { p: [44e3,0,0,11e3,140,0,0,35], c: [58e3,0,0,14e3,172,0,0,40], t: z }, 35e3, 9],
  ['NY', { p: z, c: z, t: [540e3,0,40e3,65e3,100,0,6,90] }, 540e3, 6],
].map(([c, p, u, m]) => evalNexus(c, p, u, m));
console.table(rows);
const tot = ['tax','pen','int','audit','vda'].reduce((o, k) => ({ ...o, [k]: r2(rows.reduce((s, r) => s + r[k], 0)) }), {});
console.log('TOTALS:', { ...tot, vdaSave: tot.pen });
```

## 4. Verified 8-State Nexus Matrix & Audit vs. VDA Exposure Tie-Out

| State | Base / Lookback | Counted (Tx) | Crossed? | Uncoll. Tax | Penalty | Interest | **Audit Total** | **VDA Total** |
| :---: | :--- | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| **`IL`** | `RETAIL_EXCL_MKT` · `TTM_4Q` | `$76,000.00` (219) | **No** (HB 2755) | `$0.00` | `$0.00` | `$0.00` | `$0.00` | `$0.00` |
| **`KS`** | `GROSS_INCL_MKT` · `PRIOR_OR_CUR` | `$106,000.00` (214) | **Yes** (`$100K`) | `$3,633.00` | `$290.64` | `$217.98` | **`$4,141.62`** | **`$3,850.98`** |
| **`UT`** | `GROSS_EXCL_MKT` · `PRIOR_OR_CUR` | `$106,000.00` (232) | **Yes** (`$100K`) | `$2,732.20` | `$273.22` | `$79.69` | **`$3,085.11`** | **`$2,811.89`** |
| **`AK`** | `GROSS_INCL_MKT` · `PRIOR_OR_CUR` | `$71,000.00` (218) | **No** (ARSSTC) | `$0.00` | `$0.00` | `$0.00` | `$0.00` | `$0.00` |
| **`FL`** | `TAX_EXCL_MKT` · `PRIOR_CY` | `$88,000.00` (140) | **No** (CY25) | `$0.00` | `$0.00` | `$0.00` | `$0.00` | `$0.00` |
| **`TX`** | `GROSS_EXCL_MKT` · `TTM_12M` | `$535,000.00` (438) | **Yes** (`$500K`) | `$13,530.00` | `$1,353.00` | `$575.03` | **`$15,458.03`** | **`$14,105.03`** |
| **`NJ`** | `GROSS_INCL_MKT` · `PRIOR_OR_CUR` | `$72,000.00` (212) | **Yes** (`>=200` OR) | `$2,310.00` | `$577.50` | `$173.25` | **`$3,060.75`** | **`$2,483.25`** |
| **`NY`** | `RETAIL_EXCL_MKT` · `TTM_4Q` | `$540,000.00` (100) | **No** (`>100` AND) | `$0.00` | `$0.00` | `$0.00` | `$0.00` | `$0.00` |
| **Total** | **4 Crossed / 4 Safe** | — | **4 Active** | **`$22,205.20`** | **`$2,494.36`** | **`$1,045.95`** | **`$25,745.51`** | **`$23,251.15`** |

- **Audit & VDA Takeaways:** `IL` (`219` tx) and `AK` (`218` tx) remain **SAFE** after 200-tx repeals, while `NJ` (`212` tx) still triggers **`$3,060.75`** on its legacy `OR` rule. `UT` crosses via `$64K` direct + `$42K` wholesale despite SB 47; `FL` defers registration to **Jan 1, 2027** because CY 2025 taxable sales were `$88K`; `NY` stays **SAFE** at exactly `100` orders (`100 > 100` is false). Filing anonymous VDAs across `KS`/`UT`/`TX`/`NJ` waives **`$2,494.36`** in penalties (`$25,745.51 → $23,251.15`).

> *Disclaimer: Informational multi-state economic nexus and exposure reference only—not tax, CPA, or legal advice. Verify physical nexus (FBA/3PL inventory, remote staff), local home-rule taxes (CO SUTS, Chicago PPLTT), product taxability, trailing nexus, and VDA eligibility with a SALT CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [us-sales-tax-nexus-cli](https://github.com/hanzili/us-sales-tax-nexus-cli) and browser-local scanner [NexusSheet](https://nexus.hanzilla.co) running these 2026 50-state economic nexus rules, repeal checks, and VDA exposure estimates client-side.*
