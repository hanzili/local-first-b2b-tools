---
title: 'Engineering a 2026 FBAR (FinCEN 114), Form 8938 FATCA, $132,900 FEIE 330-Day PPT Optimizer & Form 1116 FTC Engine in JavaScript'
published: true
tags: [nodejs, expat, tax, finance]
description: 'Deterministic 2026 U.S. expat & cross-border tax engine in JavaScript: FinCEN Form 114 FBAR aggregate $10,000 highest-balance trap with Treasury Fiscal Data Dec 31 FX rates (joint & signature authority), Form 8938 FATCA resident/abroad thresholds, 2026 Form 2555 $132,900 FEIE pro-rata exclusion + 330-full-day PPT sliding-window optimizer, and Form 1116 FTC vs FEIE stacking crossover.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/45-2026-fbar-fincen-114-form-8938-fatca-2555-feie-132900-ppt-math.md'
---

**U.S. expat and cross-border compliance spreadsheets** trigger severe FinCEN penalties and thousands in overpaid federal tax across five recurring bugs: testing the **FinCEN Form 114 (FBAR) `$10,000`** threshold on *year-end* balances instead of summing each foreign account's **highest balance at any point during the year** (converted at **Treasury Fiscal Data December 31 FX rates**); omitting `100%` of **joint** and **corporate signature-authority** accounts from FBAR while mistakenly including signature-authority-only accounts on **IRS Form 8938 (FATCA)**; testing the **Form 2555 Physical Presence Test (PPT)** only on Jan 1–Dec 31 instead of sliding a **365-day window** backward into unused pre-departure U.S. days to maximize 2026 pro-rata **`$132,900` FEIE**; forgetting the **IRC §911(f) stacking rule** on non-excluded wages; and electing FEIE in high-tax countries where **Form 1116 Foreign Tax Credit (FTC)** eliminates U.S. tax while preserving **`$18,000+`** in 10-year FTC carryforwards. Running cross-border checks locally keeps foreign IBANs, passport travel logs, and payroll statements private.

## 1. FinCEN Form 114 (FBAR) vs. Form 8938 (FATCA) Dual-Threshold Math

**FBAR** (filed with FinCEN via BSA E-Filing) and **Form 8938** (attached to Form 1040 under **IRC §6038D**) use distinct asset scopes and thresholds. For FBAR, every foreign financial account's *single-day maximum local balance* is divided by the **U.S. Treasury Bureau of the Fiscal Service Dec 31 rate** (foreign currency units per `$1.00 USD`) and summed—meaning transferring `$6,000.00` from Foreign Bank A to Foreign Bank B mid-year produces an aggregate FBAR maximum of **`$12,000.00 > $10,000.00`**, triggering mandatory filing even though total cash never exceeded `$6,000.00` on any day!

```text
FBAR (FinCEN 114) vs. Form 8938 (FATCA) Scope & Trigger Formulas
  MaxUSD(a)        = MaxLocalBalance_2026(a) / TreasuryDec31Rate(ccy)
  FBAR_AggMax      = sum(MaxUSD(a) for a in Bank, Brokerage, Joint[100%], SigAuthority[100%])
  FBAR_Required    = (FBAR_AggMax > $10,000.00)

  FATCA_Scope      = Specified foreign financial assets (EXCLUDES sig-authority-only corp accounts;
                     INCLUDES non-custodial foreign private equity / foreign pensions)
  Form8938_Trigger = (FATCA_EOY > EOY_Limit) OR (FATCA_Max > Max_Limit)
    Living in U.S. : Single/MFS ($50K EOY / $75K Max)   | MFJ ($100K EOY / $150K Max)
    Living Abroad  : Single/MFS ($200K EOY / $300K Max) | MFJ ($400K EOY / $600K Max)
```

```text
2026 Cross-Border FBAR, FATCA, 330-Day PPT & FTC/FEIE Pipeline
 ├─ 1. FBAR (114):   Treasury Dec 31 FX -> Sum Account Peaks (Joint + Sig Auth) -> >$10,000 Check
 ├─ 2. FATCA (8938): Separate Scope (-Sig Auth, +Non-Custodial) -> U.S. vs Abroad EOY/Peak Limits
 ├─ 3. 330-Day PPT:  365-Day Sliding Window Optimizer -> Maximize 2026 Overlap / 365 * $132,900
 └─ 4. FTC vs FEIE:  §911(f) Stacking Tax | §911(d)(6) Scaled FTC | Pure Form 1116 Crossover
```

## 2. 2026 `$132,900` FEIE 330-Day Sliding-Window Optimizer & Form 1116 Crossover

- **330-Full-Day Sliding-Window Optimization (IRC §911(d)(1)(B)):** For 2026 (**Rev. Proc. 2025-32**), the maximum **Form 2555 FEIE** is **`$132,900.00`**, prorated by `QualifyingDaysIn2026 / 365` (2026 is a 365-day year). Only *full* midnight-to-midnight days inside a foreign country count toward `>= 330` days in any consecutive 365-day period (days touching U.S. soil or over international waters fail). Because a 365-day period allows up to `35` non-foreign days (`365 - 330`), sliding the window *backward* before a mid-year departure date absorbs unused U.S. day allowance to expand `QualifyingDaysIn2026`: arriving abroad `2026-04-01` with `24` U.S./transit days later in 2026 leaves `11` spare U.S. days—shifting the window from `2026-04-01..2027-03-31` (`275` days -> `$100,130.14`) back to **`2026-03-21..2027-03-20`** (`286` days -> **`$104,135.34`**) adds **`+$4,005.20`** of pure 2026 exclusion!
- **IRC §911(f) Stacking Rule & Form 1116 FTC Crossover:** FEIE does *not* shave income off the top tax bracket. The Form 1040 Foreign Earned Income Tax Worksheet computes `US_Tax_FEIE = Tax(TotalTaxable) - Tax(ExcludedFEIE)`. On `$180,000.00` foreign salary (2026 Single, `$16,100.00` standard deduction), the remaining `$31,000.00` of taxable wages stacks atop `$132,900.00` inside the **`24%` bracket**, owing **`$7,440.00`** instead of a naive `$3,472.00` (**`+$3,968.00` stacking surcharge**). Under **§911(d)(6)**, combining FEIE with **Form 1116 FTC** scales eligible foreign taxes down by `(ForeignWages - ExcludedFEIE) / ForeignWages` (`26.17%`), permanently forfeiting `73.83%` of foreign taxes paid! Once the foreign effective tax rate reaches **`17.74%`** (`$31,934 / $180,000`), **Pure Form 1116 FTC** wipes out U.S. tax completely (`$0.00`) while banking far larger 10-year FTC carryforwards, preserving IRA/ACTC eligibility, and avoiding the 5-year FEIE revocation lockout (**§911(e)(2)**).

## 3. Runnable Node.js 2026 FBAR, FATCA, 330-Day PPT & FTC Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const STD_2026 = 16100, FEIE_2026 = 132900;
const ORD_2026 = [[12400, .10], [50400, .12], [105700, .22], [201775, .24], [256225, .32], [640600, .35], [Infinity, .37]];
const ordTax = (x) => { let p = 0, t = 0; for (const [c, r] of ORD_2026) { if (x <= p) break; t += (Math.min(x, c) - p) * r; p = c; } return r2(t); };

const FX = { USD: 1.0, EUR: 0.92, GBP: 0.785, JPY: 152.5, CHF: 0.88, CAD: 1.395 };
const FATCA = { us_single: { eoy: 5e4, max: 75e3 }, us_mfj: { eoy: 1e5, max: 15e4 }, abroad_single: { eoy: 2e5, max: 3e5 }, abroad_mfj: { eoy: 4e5, max: 6e5 } };

export function evalFbar8938(accts, profile = 'us_single') {
  let fbarMax = 0, f8938Eoy = 0, f8938Max = 0;
  for (const a of accts) {
    const maxU = r2(a.max / FX[a.ccy]), eoyU = r2(a.eoy / FX[a.ccy]);
    if (a.fbar !== false) fbarMax = r2(fbarMax + maxU);
    if (!a.sigOnly) { f8938Eoy = r2(f8938Eoy + eoyU); f8938Max = r2(f8938Max + maxU); }
  }
  const lim = FATCA[profile];
  return { fbarMax, fbarReq: fbarMax > 10000, f8938Eoy, f8938Max, f8938Req: f8938Eoy > lim.eoy || f8938Max > lim.max };
}

const toDay = (s) => { const [y, m, d] = s.split('-').map(Number); return Math.floor(Date.UTC(y, m - 1, d) / 864e5); };
const toYmd = (d) => new Date(d * 864e5).toISOString().slice(0, 10);

export function optimizePpt(abroadStart, abroadEnd, usTrips) {
  const t0 = toDay('2025-07-01'), t1 = toDay('2027-12-31'), y0 = toDay('2026-01-01'), y1 = toDay('2026-12-31');
  const a0 = toDay(abroadStart), a1 = toDay(abroadEnd), nonF = new Set();
  for (const [s, e] of usTrips) for (let d = toDay(s); d <= toDay(e); d++) nonF.add(d);
  const len = t1 - t0 + 1, f = new Uint8Array(len);
  for (let i = 0; i < len; i++) { const d = t0 + i; if (d >= a0 && d <= a1 && !nonF.has(d)) f[i] = 1; }

  let cal2026 = 0; for (let d = y0; d <= y1; d++) cal2026 += f[d - t0];
  let unF = 0, unOv = 0;
  for (let d = a0; d < a0 + 365; d++) { unF += f[d - t0]; if (d >= y0 && d <= y1) unOv++; }
  const unFeie = unF >= 330 ? r2((unOv / 365) * FEIE_2026) : 0;

  let best = null, winF = 0;
  for (let i = 0; i < 365; i++) winF += f[i];
  for (let i = 0; i <= len - 365; i++) {
    if (i > 0) winF += f[i + 364] - f[i - 1];
    if (winF >= 330) {
      const ws = t0 + i, we = ws + 364, ov = Math.max(0, Math.min(we, y1) - Math.max(ws, y0) + 1);
      if (!best || ov > best.ov || (ov === best.ov && winF > best.winF))
        best = { start: toYmd(ws), end: toYmd(we), winF, ov, feie: r2((ov / 365) * FEIE_2026) };
    }
  }
  return { cal2026, unopt: { start: abroadStart, end: toYmd(a0 + 364), winF: unF, ov: unOv, feie: unFeie }, best, gain: r2(best.feie - unFeie) };
}

export function compareFeieFtc(wages, rate) {
  const fTax = r2(wages * rate), grossUs = ordTax(wages - STD_2026), excl = Math.min(wages, FEIE_2026);
  const usPureFeie = Math.max(0, r2(grossUs - ordTax(excl)));
  const eligF = r2(fTax * ((wages - excl) / wages)), usHyb = Math.max(0, r2(usPureFeie - eligF)), carryHyb = Math.max(0, r2(eligF - usPureFeie));
  const usPureFtc = Math.max(0, r2(grossUs - fTax)), carryFtc = Math.max(0, r2(fTax - grossUs));
  return { rate: `${(rate * 100).toFixed(2)}%`, fTax: $(fTax), usPureFeie: $(usPureFeie), usHyb: $(usHyb), usPureFtc: $(usPureFtc), carryHyb: $(carryHyb), carryFtc: $(carryFtc) };
}

const trap = evalFbar8938([{ ccy: 'USD', max: 6000, eoy: 0 }, { ccy: 'USD', max: 6000, eoy: 6000 }]);
const accts = [
  { ccy: 'EUR', max: 32200, eoy: 23000 }, { ccy: 'GBP', max: 15700, eoy: 11775 }, { ccy: 'JPY', max: 1830000, eoy: 1220000 },
  { ccy: 'CHF', max: 74800, eoy: 66000, sigOnly: true }, { ccy: 'CAD', max: 34875, eoy: 34875, fbar: false },
];
const usRes = evalFbar8938(accts, 'us_single'), abrRes = evalFbar8938(accts, 'abroad_single');
const ppt = optimizePpt('2026-04-01', '2027-06-30', [['2026-07-10', '2026-07-23'], ['2026-12-18', '2026-12-27']]);
const gross180 = ordTax(180000 - STD_2026), stack180 = r2(gross180 - ordTax(FEIE_2026)), naive31 = ordTax(31000);

console.log('FBAR_TRAP:', { fbarMax: $(trap.fbarMax), req: trap.fbarReq });
console.log('FBAR_8938_US:', { fbarMax: $(usRes.fbarMax), fbarReq: usRes.fbarReq, eoy8938: $(usRes.f8938Eoy), max8938: $(usRes.f8938Max), req8938: usRes.f8938Req });
console.log('FBAR_8938_ABROAD:', { eoy8938: $(abrRes.f8938Eoy), max8938: $(abrRes.f8938Max), req8938: abrRes.f8938Req });
console.log('PPT_OPT:', { cal2026: ppt.cal2026, unopt: { ...ppt.unopt, feie: $(ppt.unopt.feie) }, best: { ...ppt.best, feie: $(ppt.best.feie) }, gain: $(ppt.gain) });
console.log('STACK_CROSS:', { grossUs: $(gross180), stackUs: $(stack180), naiveUs: $(naive31), surcharge: $(stack180 - naive31), ftcZeroRate: `${((gross180 / 180000) * 100).toFixed(2)}%`, hybZeroRate: `${((stack180 / (180000 - FEIE_2026)) * 100).toFixed(2)}%` });
console.log('FEIE_VS_FTC:', [0, 0.10, 0.15, 0.20, 0.32].map((r) => compareFeieFtc(180000, r)));
```

## 4. Verified 2026 FBAR, Form 8938, 330-Day PPT & FTC Tie-Out

**FinCEN Form 114 (FBAR) vs. Form 8938 (FATCA) Scope Tie-Out (Treasury Dec 31 FX Rates):**

| Foreign Account / Asset | Dec 31 FX Rate | Max Local -> USD | EOY Local -> USD | FBAR Scope | Form 8938 Scope |
| :--- | :---: | ---: | ---: | :---: | :---: |
| **Portuguese Checking (`EUR`, Joint 100%)** | `0.9200` | `$35,000.00` | `$25,000.00` | **YES** | **YES** |
| **UK Savings (`GBP`)** | `0.7850` | `$20,000.00` | `$15,000.00` | **YES** | **YES** |
| **Tokyo Bank (`JPY`)** | `152.50` | `$12,000.00` | `$8,000.00` | **YES** | **YES** |
| **Employer Treasury (`CHF`, Sig Auth Only)** | `0.8800` | `$85,000.00` | `$75,000.00` | **YES** | **NO** |
| **Foreign Private Equity (`CAD`, Non-Custodial)** | `1.3950` | `$25,000.00` | `$25,000.00` | **NO** | **YES** |
| **Filing Totals (`U.S. Single` vs. `Abroad Single`)** | — | **FBAR `$152,000.00`** | **8938 `$73K` EOY / `$92K` Max** | **REQUIRED (`>$10K`)** | **U.S.: YES / Abroad: NO** |

- **FBAR Mid-Year Transfer Trap:** Moving `$6,000.00` from Bank A to Bank B yields `$6,000.00 + $6,000.00` = **`$12,000.00`** aggregate peak (`> $10,000.00` -> **FBAR REQUIRED**).
- **2026 Form 2555 330-Day PPT Sliding-Window Optimizer (`$132,900.00` Cap, Move Abroad `2026-04-01`, `24` U.S./Transit Days):**
  - Naive Jan 1–Dec 31, 2026: `251` full foreign days -> **FAIL (`$0.00` FEIE)**.
  - Departure-aligned window (`2026-04-01` to `2027-03-31`): `341` foreign days (`PASS`), `275` overlap days -> **`$100,130.14` FEIE**.
  - **Optimal slid-back window (`2026-03-21` to `2027-03-20`)**: consumes `11` spare U.S. days (`330` foreign days, `PASS`), expanding overlap to **`286` days** -> **`$104,135.34` FEIE** (**`+$4,005.20`** pure window gain!).

**Form 2555 FEIE vs. Form 1116 FTC Crossover (`$180,000.00` Foreign Salary, 2026 Single, Gross U.S. Tax `$31,934.00`; §911(f) Stacking Tax `$7,440.00` vs. Naive `$3,472.00` = `+$3,968.00` Surcharge):**

| Foreign Eff. Tax Rate | Foreign Tax Paid | Pure FEIE U.S. Tax | Hybrid FEIE + Scaled FTC | Pure Form 1116 FTC | 10-Yr FTC Carry (`Hybrid` vs. `Pure`) | Optimal Strategy |
| :---: | ---: | ---: | ---: | ---: | :---: | :--- |
| **`0.00%`** (UAE) | `$0.00` | `$7,440.00` | **`$7,440.00`** | `$31,934.00` | `$0.00` / `$0.00` | **FEIE (`-$24,494.00`)** |
| **`10.00%`** (Low-Tax) | `$18,000.00` | `$7,440.00` | **`$2,730.00`** | `$13,934.00` | `$0.00` / `$0.00` | **Hybrid FEIE + FTC** |
| **`15.00%`** (Mid-Tax) | `$27,000.00` | `$7,440.00` | **`$375.00`** | `$4,934.00` | `$0.00` / `$0.00` | **Hybrid (`0%` at `15.80%`)** |
| **`20.00%`** (Above `17.74%`) | `$36,000.00` | `$7,440.00` | `$0.00` | **`$0.00`** | `$1,980.00` / **`$4,066.00`** | **Pure Form 1116 FTC** |
| **`32.00%`** (UK/DE) | `$57,600.00` | `$7,440.00` | `$0.00` | **`$0.00`** | `$7,632.00` / **`$25,666.00`** | **Pure FTC (`+$18,034.00` Carry)** |

> *Disclaimer: Technical educational and preparation reference for FinCEN Form 114 (FBAR), IRS Form 8938 (FATCA), Form 2555 FEIE/PPT, and Form 1116 FTC math only—not CPA, tax, legal, or immigration advice. Confirm actual Treasury Bureau of the Fiscal Service Dec 31 FX rates, totalization agreements, Bona Fide Residence rules, and PFIC/Form 8621 rules with a qualified international tax advisor.*

*Author disclosure: I maintain the zero-dependency MIT CLI [fbar114-form8938-feie2555-cli](https://github.com/hanzili/fbar114-form8938-feie2555-cli) and browser-local cross-border compliance workbench [ForeignTaxSheet](https://fbar8938.hanzilla.co) alongside the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these FBAR peak-balance checks, Form 8938 thresholds, 330-day PPT sliding-window optimizations, and Form 1116 FTC crossovers client-side.*
