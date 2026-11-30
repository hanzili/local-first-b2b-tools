---
title: 'Engineering a 2026 ASC 718 & IFRS 2 Stock-Based Compensation Engine in JavaScript: Black-Scholes-Merton, SAB 107 Expected Term, Graded Waterfall, Forfeiture True-Up & Audit Rollforward Math'
published: true
tags: [nodejs, accounting, finance, startup]
description: 'Deterministic 2026 ASC 718 and IFRS 2 stock option accounting engine in JavaScript: Black-Scholes-Merton grant-date fair value (d1, d2, N(d1), N(d2), Delta/Vega/Theta), SEC SAB 107/110 simplified expected term, ASC 718 Straight-Line vs IFRS 2 / FIN 28 Graded tranche-by-tranche front-loading waterfall, ASU 2016-09 forfeiture true-up vs actual-as-occurred elections, ASC 718-10-50-2 footnote rollforward, and $0.00 balanced SBC/DTA/tax windfall journal entries.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/48-2026-asc-718-ifrs-2-black-scholes-sab-107-forfeiture-true-up-math.md'
---

**Startup and growth-stage stock-based compensation (SBC) spreadsheets** trigger audit restatements and broken GAAP footnotes across five recurring errors: plugging the full `10`-year contractual life into **Black-Scholes-Merton (BSM)** instead of the **SEC SAB 107/110 Simplified Expected Term (`6.25` years)**—inflating grant-date fair value (`GDFV`) and operating expenses; booking **ASC 718 Straight-Line** expense (`25.00%` in Year 1) on an **IFRS 2** or graded-vesting (`FIN 28`) ledger that legally requires tranche-by-tranche acceleration (**`52.08%`** in Year 1—a **`+$207,187.50`** Year 1 expense understatement on a `$765,000` grant); misapplying **ASU 2016-09 forfeiture elections** by failing to book negative catch-up reversals when unvested options lapse; booking **Deferred Tax Assets (DTAs)** on Incentive Stock Options (**ISOs**) instead of restricting DTAs to Non-Qualified Stock Options (**NSOs**); and routing post-exercise **Tax Windfalls/Shortfalls** to APIC instead of **Income Tax Expense (P&L)**. Running equity compensation math locally keeps cap tables, 409A valuations, and executive option grants completely private.

## 1. Black-Scholes-Merton (BSM), Option Greeks & SEC SAB 107/110 Simplified Expected Term

Under **ASC 718-10-30** and **IFRS 2**, plain-vanilla employee stock options are valued once at grant date using **Black-Scholes-Merton** with the **SEC SAB 107 / SAB 110 Simplified Expected Term** (`T`) when the issuer lacks sufficient historical exercise data:

```text
SEC SAB 107 / 110 Simplified Expected Term & Black-Scholes-Merton Equations
  T_simplified   = (WeightedAvgVestingTerm + ContractualTerm) / 2
                   // 4-yr annual graded (25%/yr, 10-yr term): (2.50 + 10.00) / 2 = 6.25 yrs
                   // 1-yr 25% cliff + 36 monthly (10-yr term): (2.15625 + 10.00) / 2 = 6.0781 yrs

  d1             = (ln(S0 / K) + (r - q + 0.5 * sigma^2) * T) / (sigma * sqrt(T))
  d2             = d1 - sigma * sqrt(T)
  GDFV (Call)    = S0 * exp(-q * T) * N(d1) - K * exp(-r * T) * N(d2)

Option Greeks (Sensitivity & Audit Disclosure Diagnostics)
  Delta          = exp(-q * T) * N(d1)                                  // Change per +$1.00 FMV move
  Vega (per +1%) = S0 * exp(-q * T) * n(d1) * sqrt(T) / 100             // Change per +100 bps volatility
  Theta (Annual) = -(S0 * exp(-q * T) * n(d1) * sigma) / (2 * sqrt(T)) - r * K * exp(-r * T) * N(d2) + q * S0 * exp(-q * T) * N(d1)
```

For an at-the-money 2026 grant (`S0 = K = $12.00` 409A FMV, `T = 6.25 yrs`, continuous risk-free rate `r = 4.25%`, volatility `sigma = 65.00%`, dividend yield `q = 0.00%`), BSM yields `d1 = 0.9760`, `d2 = -0.6490`, `N(d1) = 0.8355`, `N(d2) = 0.2582`, and **`GDFV = $7.65`** per share (`$7.650272` exact), with **`Delta = 0.8355`**, **`Vega = $0.0743` per `+1%` vol**, and **`Theta = -$0.4875/yr`** (`-$0.0013/day`).

```text
2026 ASC 718 / IFRS 2 Stock-Based Compensation & Audit Pipeline
 ├─ 1. Grant Valuation:   SAB 107 Term (6.25 yrs) -> BSM GDFV ($7.65) + Greeks (Delta / Vega / Theta)
 ├─ 2. Amortization:      ASC 718 Straight-Line (25%/yr) vs IFRS 2 / FIN 28 Graded (52.08% Yr 1 Front-Load)
 ├─ 3. ASU 2016-09 Policy:Estimated Forfeiture Rate (10% + True-Up) vs Actual-as-Occurred (Q4 Reversal)
 └─ 4. Audit & Tax Close: ASC 718-10-50-2 Rollforward -> $0.00 Dept SBC JEs -> NSO DTA & P&L Windfall/Shortfall
```

## 2. ASC 718 Straight-Line vs. IFRS 2 Graded Acceleration, ASU 2016-09 Forfeitures & Tax Windfalls

- **ASC 718 Straight-Line vs. IFRS 2 / FIN 28 Graded (Accelerated) Attribution:** Under **ASC 718-10-35-8**, entities may elect straight-line expense for service-only graded awards provided cumulative recognized expense never falls below the legally vested portion (`25%, 50%, 75%, 100%`). Under **IFRS 2 (IG11)** and **ASC 718 graded (`FIN 28`)**, every vesting tranche is amortized independently over its own service period (`1`, `2`, `3`, and `4` years):

```text
Tranche-by-Tranche Graded Attribution & ASU 2016-09 Tax Equations
  Graded_Year(y)  = sum_{k = y..M} (TrancheFV_k / k)                    // Yr 1 = 25% + 12.5% + 8.33% + 6.25% = 52.08%
  Forfeiture CatchUp (Policy B) = -ForfeitedShares * (QuartersAccrued / TotalQuarters) * GDFV
  Forfeiture TrueUp  (Policy A) = -(ActualForfeited - EstForfeited) * (QuartersAccrued / TotalQuarters) * GDFV

  NSO Deferred Tax Asset (DTA)  = SBC_NSO * TaxRate                     // ISOs carry $0.00 DTA unless disqualifying disp.
  Tax Windfall / (Shortfall)    = ((FMV_ex - K) - GDFV) * ExercisedShares * TaxRate   // Flows directly to P&L Tax Expense!
```

- **Why Year 1 Front-Loading Matters:** On `100,000` options (`$765,000.00` total fair value, `$191,250.00` per annual tranche), ASC 718 Straight-Line recognizes **`$191,250.00`** (`25.00%`) in Year 1, whereas IFRS 2 / FIN 28 Graded recognizes **`$398,437.50`** (`52.08%`)—a **`+$207,187.50`** (`2.08x`) Year 1 P&L hit that reverses in Years 3 (`-$79,687.50`) and 4 (`-$143,437.50`) while converging to the identical `$765,000.00` lifetime total.
- **ASU 2016-09 Forfeiture Election Convergence:** When `16,000` unvested R&D options forfeit on October 1 before the Year 1 cliff (`84,000` surviving -> `21,000` vest at Year 1 = **`$160,650.00`**), **Policy B (Actual-as-Occurred)** accrues `$47,812.50/qtr` in Q1–Q3 and books a **`-$22,950.00`** catch-up reversal in Q4 (net Q4 = `$17,212.50`), whereas **Policy A (`10%` Estimated Forfeiture)** accrues `$43,031.25/qtr` in Q1–Q3 and takes a smoother **`-$8,606.25`** true-up in Q4 (net Q4 = `$31,556.25`). Both policies reconcile to **`$160,650.00`** (`$0.00` full-year variance).

## 3. Runnable Node.js 2026 ASC 718 / IFRS 2 BSM & SBC Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.sign(n) * Math.round((Math.abs(n) + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

function erf(x) {
  const s = x < 0 ? -1 : 1, ax = Math.abs(x), t = 1 / (1 + 0.3275911 * ax);
  return s * (1 - (((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t) * Math.exp(-ax * ax));
}
const N = (x) => 0.5 * (1 + erf(x / Math.SQRT2));
const n = (x) => Math.exp(-0.5 * x * x) / Math.sqrt(2 * Math.PI);

export function bsmCall({ S0, K, T, r, sigma, q = 0 }) {
  const sqT = Math.sqrt(T), d1 = (Math.log(S0 / K) + (r - q + 0.5 * sigma * sigma) * T) / (sigma * sqT), d2 = d1 - sigma * sqT;
  const Nd1 = N(d1), Nd2 = N(d2), nd1 = n(d1), eQ = Math.exp(-q * T), eR = Math.exp(-r * T);
  const fv = S0 * eQ * Nd1 - K * eR * Nd2;
  const thetaYr = -(S0 * eQ * nd1 * sigma) / (2 * sqT) - r * K * eR * Nd2 + q * S0 * eQ * Nd1;
  return { d1, d2, Nd1, Nd2, fv, gdfv: r2(fv), delta: eQ * Nd1, vega1Pct: (S0 * eQ * nd1 * sqT) / 100, thetaYr, thetaDay: thetaYr / 365 };
}

const T = ([1, 2, 3, 4].reduce((a, b) => a + b, 0) / 4 + 10) / 2; // SAB 107 = 6.25 yrs
const b26 = bsmCall({ S0: 12, K: 12, T, r: 0.0425, sigma: 0.65 });
const b24 = bsmCall({ S0: 6, K: 6, T, r: 0.04, sigma: 0.7 });
const totFV = r2(100000 * b26.gdfv), trFV = r2(totFV / 4);

const sl = [0, 1, 2, 3].map(() => trFV);
const gr = [0, 1, 2, 3].map((y) => r2([1, 2, 3, 4].slice(y).reduce((s, k) => s + r2(trFV / k), 0)));
const qA = [5625, 5625, 5625, 4125].map((sh) => r2(sh * b26.gdfv)); // Policy A: 10% Est + Q4 True-Up
const qB = [6250, 6250, 6250, 2250].map((sh) => r2(sh * b26.gdfv)); // Policy B: Actual-as-Occurred

const fmvEnd = 18, lots = [
  { dept: 'R&D', type: 'NSO', out: 30000, v: 20000, u: 10000, K: 6, gdfv: b24.gdfv, life: 7, rv: 1 },
  { dept: 'G&A', type: 'ISO', out: 20000, v: 15000, u: 5000, K: 6, gdfv: b24.gdfv, life: 7, rv: 1 },
  { dept: 'R&D', type: 'NSO', out: 44000, v: 11000, u: 33000, K: 12, gdfv: b26.gdfv, life: 9, rv: 3 },
  { dept: 'S&M', type: 'NSO', out: 25000, v: 6250, u: 18750, K: 12, gdfv: b26.gdfv, life: 9, rv: 3 },
  { dept: 'G&A', type: 'ISO', out: 15000, v: 3750, u: 11250, K: 12, gdfv: b26.gdfv, life: 9, rv: 3 },
];
const sum = (fn) => lots.reduce((s, l) => s + fn(l), 0);
const endOut = sum((l) => l.out), vestOut = sum((l) => l.v), unrec = r2(sum((l) => l.u * l.gdfv));

const rd = r2(10000 * b24.gdfv + 11000 * b26.gdfv), sm = r2(6250 * b26.gdfv), ga = r2(5000 * b24.gdfv + 3750 * b26.gdfv);
const apic = r2(rd + sm + ga), dta26 = r2((rd + sm) * 0.25);
const exDta = r2(10000 * b24.gdfv * 0.25), windfall = r2(10000 * (18 - 6) * 0.25 - exDta), shortfall = r2(10000 * (9 - 6) * 0.25 - exDta);

console.log('BSM_2026:', { T, d1: b26.d1.toFixed(4), d2: b26.d2.toFixed(4), Nd1: b26.Nd1.toFixed(4), Nd2: b26.Nd2.toFixed(4), gdfv: $(b26.gdfv), delta: b26.delta.toFixed(4), vega1Pct: `$${b26.vega1Pct.toFixed(4)}`, thetaYr: `-$${Math.abs(b26.thetaYr).toFixed(4)}` });
console.log('WATERFALL:', [0, 1, 2, 3].map((y) => ({ yr: y + 1, sl: $(sl[y]), graded: $(gr[y]), spread: $(r2(gr[y] - sl[y])) })));
console.log('FORFEITURE_YR1:', { qA: qA.map($), totA: $(qA.reduce((a, b) => r2(a + b), 0)), qB: qB.map($), totB: $(qB.reduce((a, b) => r2(a + b), 0)) });
console.log('ROLLFORWARD:', { endOut, endWaep: $(sum((l) => l.out * l.K) / endOut), endWagdfv: $(sum((l) => l.out * l.gdfv) / endOut), endWarcl: (sum((l) => l.out * l.life) / endOut).toFixed(2), endAiv: $(sum((l) => l.out * (fmvEnd - l.K))), vestOut, vestWaep: $(sum((l) => l.v * l.K) / vestOut), vestWagdfv: $(sum((l) => l.v * l.gdfv) / vestOut), vestWarcl: (sum((l) => l.v * l.life) / vestOut).toFixed(2), vestAiv: $(sum((l) => l.v * (fmvEnd - l.K))), unrec: $(unrec), recYrs: (sum((l) => l.u * l.gdfv * l.rv) / unrec).toFixed(2) });
console.log('JOURNAL_TAX:', { rd: $(rd), sm: $(sm), ga: $(ga), apic: $(apic), diff: $(r2(rd + sm + ga - apic)), dta26: $(dta26), exDta: $(exDta), windfall: $(windfall), shortfall: $(shortfall) });
```

## 4. Verified 2026 ASC 718 / IFRS 2 Waterfall, Rollforward & `$0.00` Journal Tie-Out

**ASC 718 Straight-Line vs. IFRS 2 / FIN 28 Graded Amortization Waterfall (`100,000` Options, `$7.65` GDFV, `$765,000.00` Total):**

| Vesting Year | Tranche 1 (`1 yr`) | Tranche 2 (`2 yr`) | Tranche 3 (`3 yr`) | Tranche 4 (`4 yr`) | **ASC 718 SL (`%`)** | **IFRS 2 Graded (`%`)** | **Graded - SL Spread** |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Year 1** | `$191,250.00` | `$95,625.00` | `$63,750.00` | `$47,812.50` | `$191,250.00` (`25.00%`) | **`$398,437.50` (`52.08%`)** | **`+$207,187.50` (`2.08x`)** |
| **Year 2** | `$0.00` | `$95,625.00` | `$63,750.00` | `$47,812.50` | `$191,250.00` (`25.00%`) | `$207,187.50` (`27.08%`) | `+$15,937.50` |
| **Year 3** | `$0.00` | `$0.00` | `$63,750.00` | `$47,812.50` | `$191,250.00` (`25.00%`) | `$111,562.50` (`14.58%`) | `-$79,687.50` |
| **Year 4** | `$0.00` | `$0.00` | `$0.00` | `$47,812.50` | `$191,250.00` (`25.00%`) | `$47,812.50` (`6.25%`) | `-$143,437.50` |
| **4-Yr Total** | `$191,250.00` | `$191,250.00` | `$191,250.00` | `$191,250.00` | **`$765,000.00` (`100%`)** | **`$765,000.00` (`100%`)** | **`$0.00`** |

**ASU 2016-09 Forfeiture Election Quarterly Comparison (`16,000` R&D Options Forfeited Oct 1 Before Year 1 Cliff):**

| Quarter (FY2026) | Policy A (`10%` Est. + Q4 True-Up) | Policy B (Actual-as-Occurred) | Variance (`B - A`) | Q4 Adjustment Mechanics |
| :---: | ---: | ---: | ---: | :--- |
| **Q1 / Q2 / Q3 (each)** | `$43,031.25` (`5,625` sh/qtr) | `$47,812.50` (`6,250` sh/qtr) | `+$4,781.25` | `3`-qtr cum: `$129,093.75` (A) vs. `$143,437.50` (B) |
| **Q4 (16K Forfeited)** | **`$31,556.25`** (`4,125` sh net) | **`$17,212.50`** (`2,250` sh net) | **`-$14,343.75`** | Regular `$40,162.50` minus `-$8,606.25` (A) vs. `-$22,950.00` (B) |
| **Full Year 1 Total** | **`$160,650.00`** (`21,000` sh) | **`$160,650.00`** (`21,000` sh) | **`$0.00`** | **Exact Full-Year Convergence** on `84,000` surviving grants |

**ASC 718-10-50-2 Audit Footnote Rollforward (`FY2026`, Dec 31 FMV = `$18.00/sh`, 2024 GDFV = `$3.99`, 2026 GDFV = `$7.65`):**

| Stock Option Activity | Options | `WAEP` | `WAGDFV` | `WARCL` | Aggregate Intrinsic Value |
| :--- | ---: | ---: | ---: | :---: | ---: |
| **Outstanding — Jan 1, 2026** | `60,000` | `$6.00` | `$3.99` | — | — |
| **+ Granted (`60K` R&D / `25K` S&M / `15K` G&A)** | `100,000` | `$12.00` | `$7.65` | — | — |
| **- Exercised (`2024-A` NSO @ `$18.00` FMV)** | `(10,000)` | `$6.00` | `$3.99` | — | `$120,000.00` (at exercise) |
| **- Forfeited (`2026-A` R&D NSO)** | `(16,000)` | `$12.00` | `$7.65` | — | — |
| **Outstanding — Dec 31, 2026** | **`134,000`** | **`$9.76`** | **`$6.28`** | **`8.25 yrs`** | **`$1,104,000.00`** |
| **Vested & Exercisable — Dec 31, 2026** | **`56,000`** | **`$8.25`** | **`$5.36`** | **`7.75 yrs`** | **`$546,000.00`** |

- **ASC 718-10-50-2(i) Disclosure:** Unrecognized compensation cost at December 31, 2026 equals **`$541,800.00`**, to be recognized over a weighted-average remaining period of **`2.78` years**.

**`$0.00` Balanced FY2026 Department SBC, NSO DTA & ASU 2016-09 Tax Windfall/Shortfall Journal Entries (`25.00%` Statutory Tax Rate):**

| Journal Entry / Scenario | Account | Debit (`DR`) | Credit (`CR`) | Imbalance / Rule Check |
| :--- | :--- | ---: | ---: | :--- |
| **JE #1: FY2026 SBC Accrual** (`2024` Yr 3 `$59,850` + `2026` Yr 1 `$160,650`) | SBC Expense — R&D / S&M / G&A | `$124,050.00` / `$47,812.50` / `$48,637.50` | — | Total DR **`$220,500.00`** |
| | Additional Paid-In Capital (APIC) | — | **`$220,500.00`** | **`$0.00` Balanced** |
| **JE #2: FY2026 NSO DTA (`25%`)** (Excludes `$48,637.50` G&A ISOs!) | Deferred Tax Asset (DTA) / Deferred Tax Benefit | **`$42,965.63`** | **`$42,965.63`** | **`$0.00` Balanced** (`25% * $171,862.50`) |
| **JE #3: NSO Exercise Windfall** (`10K` sh @ `$18.00` FMV, `$120K` ded.) | Income Tax Payable (`$120K * 25%`) | **`$30,000.00`** | — | Excess benefit -> P&L! |
| | DTA Reversal (`10K * $3.99 * 25%`) / **Tax Windfall (P&L)** | — | `$9,975.00` / **`$20,025.00`** | **`$0.00` Balanced** (ASU 2016-09) |
| **Sensitivity: Tax Shortfall** (Same `10K` NSOs @ `$9.00` FMV, `$30K` ded.) | Income Tax Payable / **Tax Shortfall (P&L)** | `$7,500.00` / **`$2,475.00`** | — | Deficiency -> P&L Tax Exp.! |
| | DTA Reversal (`10K * $3.99 * 25%`) | — | **`$9,975.00`** | **`$0.00` Balanced** (No APIC pool) |

> *Disclaimer: Technical educational and preparation reference for ASC 718 / IFRS 2 stock-based compensation math, Black-Scholes-Merton modeling, SAB 107 simplified expected term, and ASU 2016-09 forfeiture/tax mechanics only—not CPA, audit, legal, tax, or IRC §409A valuation advice. Obtain independent 409A fair market valuations, peer-group volatility studies, and auditor sign-off on market/performance awards, modifications, and international tax withholding before finalizing GAAP or IFRS financial statements.*

*Author disclosure: I maintain the browser-local ASC 718 & IFRS 2 stock compensation calculator and audit rollforward workbench [StockCompASC718](https://asc718.hanzilla.co), its zero-dependency MIT Node.js CLI companion [asc718-ifrs2-black-scholes-sbc-cli](https://github.com/hanzili/asc718-ifrs2-black-scholes-sbc-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these Black-Scholes-Merton valuations, SAB 107 terms, graded vs. straight-line waterfalls, forfeiture true-ups, and `$0.00` balanced journal entries entirely client-side.*
