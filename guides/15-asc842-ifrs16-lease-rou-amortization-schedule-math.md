---
title: 'Implementing a Zero-Drift ASC 842 & IFRS 16 Lease Liability & ROU Asset Amortization Engine in JavaScript'
published: true
tags: [nodejs, accounting, fintech, compliance]
description: 'Engineering spec for deterministic ASC 842 (Operating & Finance) and IFRS 16 lease schedules in JavaScript: Annuity Due vs. Ordinary Annuity PV, escalating rent, IDC/TI ROU adjustments, $0.00 terminal plug proofs, 5-year maturity footnotes, and balanced ERP journal entries.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/15-asc842-ifrs16-lease-rou-amortization-schedule-math.md'
---

Spreadsheet lease schedules fail audit tie-outs in four places: discounting Day-1 rent with Excel's Ordinary Annuity `PV()` instead of Annuity Due, omitting Tenant Improvement (TI) allowances or Initial Direct Costs (IDC) from the opening ROU Asset, letting cent rounding leave a Month-60 residual, or breaking the **ASC 842-20-50** maturity footnote tie-out. Running the engine locally in JavaScript keeps lease contracts off third-party clouds while guaranteeing **`$0.00`** maturity balances and balanced ERP journal entries.

## 1. Dual-Model Math: ASC 842 Operating vs. Finance / IFRS 16

Under **ASC 842**, **Operating Leases** recognize straight-line expense while **Finance Leases**—and **all on-balance-sheet IFRS 16 leases**—split expense into front-loaded effective interest plus straight-line ROU amortization. Both share identical **Lease Liability** mechanics:

```text
Commencement (Day 1)
 ├─ Lease Liability (L_0) = PV(Cash, IBR/12, Timing)
 │    ├─ BEGINNING (Annuity Due):  Σ P_i/(1+r)^i        (i=0..N-1)
 │    └─ END (Ordinary Annuity):   Σ P_i/(1+r)^(i+1)    (i=0..N-1)
 └─ ROU Asset (ROU_0) = L_0 + Prepaid + IDC - TI Allowance

Monthly Roll-Forward (t = 1..N)
 ├─ Interest (I_t)   = BEGINNING ? round2((BegLiab-Cash)*r) : round2(BegLiab*r)
 ├─ Principal (P_t)  = Cash - I_t                       [EndLiab = BegLiab - P_t]
 ├─ ASC 842 Operating: SL = (Σ Cash+Prepaid+IDC-TI)/N;  ROUAmort = SL - I_t
 └─ Finance / IFRS 16: ROUAmort = round2(ROU_0/N);      Expense  = I_t + ROUAmort
```

**Why `BEGINNING` vs. `END` matters:** Commercial rent is paid on Day 1 (**Annuity Due**). Using Ordinary Annuity (`END`) understates initial Lease Liability and ROU Asset by `1/(1+r)`—a **`$2,637.24`** misstatement on a 60-month `$10K/mo` escalating lease at `6.0%` IBR.

**Terminal `$0.00` penny-plug proof:** Monthly rounding drifts slightly over `N` periods. In period `N`, forcing:

$$I_N = \text{Cash}_N - \text{BegLiab}_N, \quad \text{Principal}_N = \text{BegLiab}_N, \quad \text{ROUAmort}_N = \text{BegROU}_N$$

guarantees `EndLiab_N === $0.00`, `EndROU_N === $0.00`, `Σ I_t === Σ Cash_t - L_0`, and lifetime expense `=== Σ Cash + Prepaid + IDC - TI` under **both** models.

## 2. Balance Sheet Split, Maturity Footnote & Balanced GL Entries

Auditors tie **ASC 842-20-50-6 / IFRS 16 ¶58** footnotes directly to the reporting-date trial balance (`2026-12-31`, Month 12):
- **Current vs. Non-Current Split:** Set `NonCurrent = EndLiab` 12 periods after the balance sheet date (`0` if `<=12` months left), then `Current = TotalLiab - NonCurrent`.
- **Maturity Tie-Out:** Sum remaining cash by fiscal year (`Year+1..Year+5` + `Thereafter`), subtract `ImputedInterest = UndiscountedCash - CarryingLiab`, and assert `$0.00` variance.
- **Balanced QBO/Xero/NetSuite JEs:** Day-1 capitalizes Prepaid/IDC and nets TI against ROU Asset; monthly entries enforce `Σ DR === Σ CR` (`$0.00` variance).

## 3. Runnable Node.js Zero-Drift ASC 842 & IFRS 16 Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;

export function amortizeLease({ term, base, free = 0, escPct = 0, annualPct, timing = 'BEGINNING', standard = 'OPERATING', prepaid = 0, idc = 0, ti = 0, startYear = 2026 }) {
  const pay = Array.from({ length: term }, (_, i) => i < free ? 0 : r2(base * Math.pow(1 + escPct / 100, Math.floor(i / 12))));
  const r = annualPct / 100 / 12;
  const initLiab = r2(pay.reduce((s, p, i) => s + p / Math.pow(1 + r, timing === 'BEGINNING' ? i : i + 1), 0));
  const totalCash = r2(pay.reduce((a, b) => a + b, 0)), totalCost = r2(totalCash + prepaid + idc - ti);
  const sl = r2(totalCost / term), initRou = r2(initLiab + prepaid + idc - ti), finRou = r2(initRou / term);
  let begLiab = initLiab, begRou = initRou, totalInt = 0, totalExp = 0;
  const rows = [];
  for (let i = 0; i < term; i++) {
    const last = i === term - 1, cash = pay[i];
    let int = last ? r2(cash - begLiab) : timing === 'BEGINNING' ? r2((begLiab - cash) * r) : r2(begLiab * r);
    if (last && Math.abs(int) < 0.005) int = 0;
    const prin = r2(cash - int), endLiab = last ? 0 : r2(begLiab - prin);
    const rouAmort = standard === 'OPERATING' ? (last ? begRou : r2(sl - int)) : (last ? begRou : finRou);
    const exp = standard === 'OPERATING' ? (last ? r2(int + rouAmort) : sl) : r2(int + rouAmort);
    const endRou = last ? 0 : r2(begRou - rouAmort);
    totalInt = r2(totalInt + int); totalExp = r2(totalExp + exp);
    rows.push({ m: i + 1, yr: startYear + Math.floor(i / 12), cash, int, prin, endLiab, rouAmort, endRou, exp });
    begLiab = endLiab; begRou = endRou;
  }
  return { totalCash, totalCost, sl, initLiab, initRou, totalInt, totalExp, rows };
}

export function footnoteAsOf(sch, m) {
  const liab = sch.rows[m - 1].endLiab, rou = sch.rows[m - 1].endRou, rem = sch.rows.slice(m);
  const nonCurrent = rem.length > 12 ? rem[11].endLiab : 0, current = r2(liab - nonCurrent), byYr = {};
  for (const row of rem) byYr[row.yr] = r2((byYr[row.yr] || 0) + row.cash);
  const undiscounted = r2(rem.reduce((a, b) => a + b.cash, 0)), imputed = r2(undiscounted - liab);
  return { rou, liab, current, nonCurrent, byYr, undiscounted, imputed, tieDiff: r2(undiscounted - imputed - liab) };
}

const cfg = { term: 60, base: 10000, free: 2, escPct: 3, annualPct: 6, prepaid: 10000, idc: 12000, ti: 25000 };
const opBeg = amortizeLease({ ...cfg, timing: 'BEGINNING', standard: 'OPERATING' });
const opEnd = amortizeLease({ ...cfg, timing: 'END', standard: 'OPERATING' });
const finBeg = amortizeLease({ ...cfg, timing: 'BEGINNING', standard: 'FINANCE' });
console.log('Init:', { opBeg: [opBeg.initLiab, opBeg.initRou, opBeg.totalInt], opEnd: [opEnd.initLiab, opEnd.initRou, opEnd.totalInt], sl: opBeg.sl });
console.log('OP Months:', [0, 1, 2, 11, 59].map((i) => opBeg.rows[i]));
console.log('Annual:', [2026, 2027, 2028, 2029, 2030].map((y) => [y, r2(opBeg.rows.filter((x) => x.yr === y).reduce((a, b) => a + b.exp, 0)), r2(finBeg.rows.filter((x) => x.yr === y).reduce((a, b) => a + b.exp, 0))]));
console.log('Footnote:', { op: footnoteAsOf(opBeg, 12), finRou: finBeg.rows[11].endRou });
```

## 4. Verified Worked Schedule: 60-Month Office Lease (`6.0%` IBR)

Inputs: **60m** (`2026–2030`), **`$10K/mo`**, **2m free rent**, **`3%` escalation**, **`6.0%` IBR**, **`$10K` prepaid**, **`$12K` IDC**, **`$25K` TI** (undiscounted **`$617,096.32`**; cost **`$614,096.32`**; SL **`$10,234.94/mo`**).

| Model / Timing | Init. Liability | Init. ROU | Total Interest | Lifetime Exp. | M60 End |
| :--- | ---: | ---: | ---: | ---: | :---: |
| **ASC 842 Operating (`BEGINNING`)** | **`$530,083.94`** | **`$527,083.94`** | `$87,012.38` | **`$614,096.32`** | **`$0.00`/`$0.00`** |
| **ASC 842 Operating (`END`)** | `$527,446.70` | `$524,446.70` | `$89,649.62` | `$614,096.32` | `$0.00`/`$0.00` |
| **Finance / IFRS 16 (`BEGINNING`)** | **`$530,083.94`** | **`$527,083.94`** | `$87,012.38` | **`$614,096.32`** | **`$0.00`/`$0.00`** |

| Period | Cash Rent | Interest | Principal | End Liab. | ROU Amort. | End ROU | Expense |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `M1` | `$0.00` | `$2,650.42` | `-$2,650.42` | `$532,734.36` | `$7,584.52` | `$519,499.42` | `$10,234.94` |
| `M2` | `$0.00` | `$2,663.67` | `-$2,663.67` | `$535,398.03` | `$7,571.27` | `$511,928.15` | `$10,234.94` |
| `M3` | `$10,000.00` | `$2,626.99` | `$7,373.01` | `$528,025.02` | `$7,607.95` | `$504,320.20` | `$10,234.94` |
| `M12` | `$10,000.00` | `$2,288.49` | `$7,711.51` | **`$459,986.70`** | `$7,946.45` | **`$434,167.42`** | `$10,234.94` |
| `M60` | `$11,255.09` | `-$0.05` | `$11,255.14` | **`$0.00`** | `$10,234.91` | **`$0.00`** | `$10,234.86` |

| Year | Operating Exp. | Finance/IFRS 16 | Maturity (`12/31/26`) | `2026-12-31` Footnote & Balanced JEs |
| :---: | ---: | ---: | ---: | :--- |
| `2026` | `$122,819.28` | `$135,319.52` | — | Op./Fin. ROU: **`$434,167.42`** / **`$421,667.18`** |
| `2027` | `$122,819.28` | `$129,696.18` | `$123,600.00` | Curr./Non-Curr.: **`$99,320.58`** / **`$360,666.12`** |
| `2028` | `$122,819.28` | `$123,447.54` | `$127,308.00` | Less Imputed Int.: **`-$57,109.62`** → **`$459,986.70`** |
| `2029` | `$122,819.28` | `$116,581.13` | `$131,127.24` | Day-1 JE: DR `$527,083.94`+`$25K` = CR `$530,083.94`+`$22K` |
| `2030` | `$122,819.20` | `$109,051.95` | `$135,061.08` | M3 Op. JE: DR `$10,234.94`+`$7,373.01` = CR `$7,607.95`+`$10K` |
| **Total** | **`$614,096.32`** | **`$614,096.32`** | **`$517,096.32`** | **Exact `$0.00` Footnote & GL Tie-Out** |

> *Disclaimer: Technical lease-accounting modeling reference only—not CPA, audit, tax, or legal advice. Verify lease classification (ASC 842-10-25-2), IBR determinations, embedded leases, modifications, and financial footnotes with a qualified CPA or auditor.*

*Author disclosure: I maintain the zero-dependency MIT CLI [asc842-ifrs16-lease-cli](https://github.com/hanzili/asc842-ifrs16-lease-cli) and browser-local lease accounting tool [ASC842Sheet](https://asc842.hanzilla.co) running these ASC 842 and IFRS 16 schedules, footnote tie-outs, and QBO/Xero/NetSuite journal exports client-side.*
