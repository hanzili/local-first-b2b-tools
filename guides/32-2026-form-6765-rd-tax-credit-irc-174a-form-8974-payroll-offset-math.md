---
title: 'Engineering a 2026 Form 6765 R&D Tax Credit & IRC §174A Engine in JavaScript: 80% Wage Rule, 65%/0% Offshore, §280C(c)(2) & Form 8974 $500K Offset'
published: true
tags: [nodejs, tax, startups, accounting]
description: 'Deterministic 2026 IRS Form 6765 R&D tax credit and P.L. 119-21 IRC §174A engine in JavaScript: IRC §41(b)(2)(B) 80% substantially-all wage rule, 65% US vs 0% offshore contract research (15-yr foreign §174 3.33% Yr 1), ASC 14% vs Regular 20%, §280C(c)(2) 79% election trap, and Form 8974 $500K QSB payroll tax offset.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/32-2026-form-6765-rd-tax-credit-irc-174a-form-8974-payroll-offset-math.md'
---

Startup R&D sheets misstate **IRS Form 6765** and **Form 8974** across five rules: skipping the **IRC §41(b)(2)(B)** **`80%` substantially-all wage lift** (`100%` QRE when R&D time `>= 80%`); mixing **`65%` U.S. contract research** with **`0%` offshore contractors** (trapped in **15-yr Foreign §174** `3.33%` Yr-1 amortization); using **Regular `20%`** without checking **ASC `14%`**; blindly checking **IRC §280C(c)(2) `79%` Reduced Credit** inside a loss-making **QSB** (burning `21%` of **Form 8974** payroll cash); and keeping **TCJA 5-yr** amortization instead of **P.L. 119-21 IRC §174A** **`100%` immediate domestic expensing**. Running locally keeps W-2 payroll and contractor ledgers private.

## 1. QRE `80%` Wage Lift, `65%`/`0%` Contracts & P.L. 119-21 IRC §174A

Under **IRC §41(b)**, Qualified Research Expenses (`QRE`) follow exact statutory rules: **W-2 wages (`§41(b)(2)(B)`)** get **`100%`** QRE if R&D time `>= 80%` (else exact `W * pct`); **supplies & dev cloud (`§41(b)(2)(C)`)** qualify at `100%`; **U.S. contract research (`§41(b)(3)`)** qualifies at **`65%`** while **offshore contractors (`§41(d)(4)(F)`)** get **`0%`** QRE. Under **P.L. 119-21 IRC §174A**, domestic R&E is **`100%` immediately deductible** in Year 1 (vs. old TCJA 5-yr mid-year `10%`), while **foreign R&E stays on 15-yr §174 mid-point amortization** (`1/30 = 3.3333%` Yr 1):

$$\Delta D_{174\text{A}} = D_{\text{dom}} - 0.10\cdot D_{\text{dom}} = 0.90\cdot D_{\text{dom}}, \qquad D_{\text{for, Yr1}} = \frac{E_{\text{for}}}{30}$$

```text
2026 Form 6765 + IRC §174A + Form 8974 Pipeline
 ├─ 1. QRE Rollup:  Wages (>=80% -> 100%) + Supplies (100%) + US Contract (65%) + Foreign (0%)
 ├─ 2. §174A / 174: Domestic -> 100% Yr-1 (§174A) | Foreign -> 3.33% Yr-1 (15-yr mid-point)
 ├─ 3. Form 6765:   max(ASC 14% over 50% 3-yr avg, Regular 20% over max(FBP*4yrGR, 50%*QRE))
 ├─ 4. §280C(c)(2): Profitable C-Corp -> 79% saves state tax | Loss QSB -> FULL 100% (+21% cash)
 └─ 5. Form 8974:   QSB (<$5M GR, <=5 yrs) -> Up to $500K/yr ($250K OASDI + $250K Medicare)
```

## 2. ASC `14%` vs. Regular `20%`, §280C(c)(2) & Form 8974 `$500K` Cap

- **ASC (`14%`) vs. Regular (`20%`):** With three prior nonzero `QRE` years, ASC yields `14%` above `50%` of the 3-yr average (`6%` flat otherwise). Regular yields `20%` above $\max(\text{FBP}\cdot\overline{\text{GR}}_{4\text{yr}},\; 0.50\cdot\text{QRE})$—so the **`50%` floor (`§41(c)(2)`)** caps Regular at `10%` of `QRE`, making **ASC `14%`** stronger for fast-growing teams.
- **§280C(c)(2) Trap:** Profitable `21%` C-Corps equalize federal tax under `79%` Reduced Credit vs. Full Credit + add-back while avoiding state add-backs. **Loss-making QSBs electing Form 8974** owe `0%` current income tax, so checking §280C(c)(2) forfeits **`21%` of immediate payroll cash**.
- **Form 8974 (`§41(h)` / `§3111(f)`):** QSBs (`< $5M` gross receipts, `0` prior to 5-yr window) offset up to **`$500K/yr`** of Form 941 employer FICA—applied **first to OASDI (`6.2%`, `$250K` cap)** and **second to Medicare (`1.45%`, `$250K` cap)**, rolling excess forward.

## 3. Runnable Node.js 2026 Form 6765, IRC §174A & Form 8974 Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;

export function calcQre174({ wages, supplies, usCon, forCon }) {
  const rows = wages.map(([role, w2, pct]) => {
    const qre = r2(pct >= 0.80 ? w2 : w2 * pct); // IRC §41(b)(2)(B) 80% rule
    return { role, w2, pct, qre, lift80: r2(qre - w2 * pct) };
  });
  const qreW = r2(rows.reduce((s, w) => s + w.qre, 0)), qreC = r2(usCon * 0.65);
  const totalQre = r2(qreW + supplies + qreC);
  const domRe = r2(wages.reduce((s, [, w2, p]) => s + w2 * p, 0) + supplies + usCon);
  const yr1Tcja = r2(domRe * 0.10), yr1For = r2(forCon / 30), dedDelta = r2(domRe - yr1Tcja);
  return {
    rows, qreW, supplies, qreC, totalQre, domRe, forRe: forCon,
    yr1Dom174A: domRe, yr1Tcja, yr1For, dedDelta,
    cashSaved21: r2(dedDelta * 0.21), forDrag21: r2((forCon - yr1For) * 0.21),
  };
}

export function calc6765({ totalQre, prior3, avg4Gr, fbp = 0.03, rate = 0.21 }) {
  const h3 = prior3.length === 3 && prior3.every((x) => x > 0);
  const ascBase = h3 ? r2((prior3.reduce((a, b) => a + b, 0) / 3) * 0.50) : 0;
  const ascGross = h3 ? r2(Math.max(0, totalQre - ascBase) * 0.14) : r2(totalQre * 0.06);
  const regBase = r2(Math.max(avg4Gr * fbp, totalQre * 0.50));
  const regGross = r2(Math.max(0, totalQre - regBase) * 0.20);
  const gross = Math.max(ascGross, regGross), red280C = r2(gross * (1 - rate));
  return { ascBase, ascGross, regBase, regGross, best: ascGross >= regGross ? 'ASC_14' : 'REG_20', gross, red280C, qsbDelta: r2(gross - red280C) };
}

export function calc8974({ elected, qOasdi, qMed, currGr, zeroPre5 = true }) {
  const ok = currGr < 5_000_000 && zeroPre5;
  let rem = ok ? Math.min(elected, 500_000) : 0, cO = 250_000, cM = 250_000;
  const qtrs = [1, 2, 3, 4].map((q) => {
    const uO = r2(Math.min(rem, qOasdi, cO)); rem = r2(rem - uO); cO = r2(cO - uO);
    const uM = r2(Math.min(rem, qMed, cM)); rem = r2(rem - uM); cM = r2(cM - uM);
    return { q, uO, uM, tot: r2(uO + uM), rem };
  });
  return {
    ok, elected: ok ? Math.min(elected, 500_000) : 0,
    yrOasdi: r2(qtrs.reduce((s, x) => s + x.uO, 0)),
    yrMed: r2(qtrs.reduce((s, x) => s + x.uM, 0)),
    yrTot: r2(qtrs.reduce((s, x) => s + x.tot, 0)), carryOut: rem, qtrs,
  };
}

const qre = calcQre174({
  wages: [['Staff ML', 220_000, 0.85], ['Backend', 180_000, 0.80], ['Product', 165_000, 0.72], ['Eng Mgr', 190_000, 0.40]],
  supplies: 95_000, usCon: 200_000, forCon: 180_000,
});
const c = calc6765({ totalQre: qre.totalQre, prior3: [260_000, 340_000, 420_000], avg4Gr: 1_850_000 });
const fFull = calc8974({ elected: c.gross, qOasdi: 42_000, qMed: 11_500, currGr: 3_400_000 });
const fRed = calc8974({ elected: c.red280C, qOasdi: 42_000, qMed: 11_500, currGr: 3_400_000 });
const fCap = calc8974({ elected: 340_000, qOasdi: 75_000, qMed: 22_000, currGr: 4_200_000 });
console.log('QRE:', qre);
console.log('F6765:', c);
console.log('F8974_FULL:', fFull, 'F8974_RED:', fRed, 'F8974_CAP:', fCap);
```

## 4. Verified 2026 Form 6765, §174A & Form 8974 Tie-Out

**QRE & IRC §174A / §174 Breakdown (`Total QRE = $819,800.00`):**

| Cost Bucket | Gross Spend | Rule / Alloc. | Form 6765 QRE | `80%` Lift | 2026 §174A/§174 Yr-1 Ded. |
| :--- | ---: | :---: | ---: | ---: | ---: |
| Staff ML + Backend (`>=80%`) | `$400,000.00` | `85%`/`80%` → **`100%`** | **`$400,000.00`** | **`+$69,000.00`** | `$331,000.00` (`100%` §174A) |
| Product + Eng Mgr (`<80%`) | `$355,000.00` | `72%` / `40%` exact | `$194,800.00` | `$0.00` | `$194,800.00` (`100%` §174A) |
| Supplies / Dev Cloud | `$95,000.00` | `100%` qualified | `$95,000.00` | `$0.00` | `$95,000.00` (`100%` §174A) |
| U.S. Contract Research | `$200,000.00` | **`65%`** QRE / `100%` §174A | **`$130,000.00`** | `$0.00` | `$200,000.00` (`100%` §174A) |
| Offshore Contractors | `$180,000.00` | **`0%`** QRE / `15-yr` §174 | **`$0.00`** | `$0.00` | **`$6,000.00`** (`3.33%` Yr 1) |
| **Totals** | **`$1,230,000.00`** | — | **`$819,800.00`** | **`+$69,000.00`** | **`$826,800.00`** (`$820.8K` Dom) |

- **P.L. 119-21 §174A Delta:** Immediate domestic expensing (`$820,800.00`) vs. TCJA 5-yr (`$82,080.00`) adds **`+$738,720.00`** in Yr-1 deductions (**`$155,131.20`** C-Corp tax saved at `21%`). Offshore spend (`$180K`) yields `$0` QRE and defers `$174,000.00` (**`$36,540.00`** Yr-1 drag at `21%`).

| Form 6765 / Form 8974 Scenario | Base | Credit / Elected | OASDI Offset | Medicare | Yr-1 Relief | Carryout |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Regular `20%`** (`50%` floor) | `$409,900.00` | `$81,980.00` | — | — | — | — |
| **ASC `14%` — Full Credit** (`QSB`) | `$170,000.00` | **`$90,972.00`** | `$79,472.00` | `$11,500.00` | **`$90,972.00`** | `$0.00` |
| **ASC `14%` — §280C `79%`** (`QSB`) | `$170,000.00` | `$71,867.88` | `$60,367.88` | `$11,500.00` | `$71,867.88` | `$0.00` |
| **Scaled QSB (`$340K` Cap)** | — | **`$340,000.00`** | **`$250,000.00`** | **`$88,000.00`** | **`$338,000.00`** | **`$2,000.00`** |

**ASC `14%`** beats **Regular `20%`** by **`+$8,992.00`**, skipping §280C(c)(2) saves **`+$19,104.12`** in QSB payroll cash, and the scaled QSB caps OASDI at **`$250,000.00`** in Q4 while offsetting `$88,000.00` Medicare (`$2,000.00` carryout).

> *Disclaimer: Technical Form 6765, IRC §174A, and Form 8974 engineering reference only—not CPA, tax, or legal advice. Confirm Section G business-component reporting, controlled-group aggregation, state §174 conformity, and timely original-return elections with a qualified CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [form6765-rd-credit-174a-cli](https://github.com/hanzili/form6765-rd-credit-174a-cli) and browser-local R&D workbook [RDCreditSheet](https://rdcredit.hanzilla.co) running these 2026 Form 6765, IRC §174A, §280C(c)(2), and Form 8974 rules client-side.*
