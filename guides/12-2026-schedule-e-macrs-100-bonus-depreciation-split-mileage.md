---
title: '2026 IRS Schedule E Landlord Tax Math: 27.5-Yr MACRS, P.L. 119-21 100% Bonus Depreciation & 72.5¢/76.0¢ Split-Year Mileage'
published: true
tags: [nodejs, realestate, accounting, fintech]
description: 'Engineering spec for 2026 IRS Schedule E rental workpapers: 27.5-yr Pub. 946 Table A-6 MACRS, P.L. 119-21 100% vs. 20% bonus depreciation (Jan 19, 2025 cutoff), 72.5c/76.0c split-year mileage, $2,500 De Minimis flags, and 2026 §199A QBI & §469(i) PAL limits.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/12-2026-schedule-e-macrs-100-bonus-depreciation-split-mileage.md'
---

Generic landlord spreadsheets break in **Tax Year 2026** for three statutory reasons: **P.L. 119-21** (`IRC § 168(k)` / **IRS Notice 2026-11**) restores **100% Bonus Depreciation** for short-life cost-segregation property acquired **after January 19, 2025** (pre-cutoff acquisitions remain at **20%** TCJA phase-down); the IRS split 2026 standard mileage at **July 1, 2026** between **`72.5¢/mi`** (**Notice 2026-10**) and **`76.0¢/mi`** (**Announcement 2026-11**); and **Rev. Proc. 2025-32 § 4.26** raised **§ 199A QBI** thresholds to **`$201,750`** Single / **`$403,500`** MFJ. Running Schedule E rollups, MACRS schedules, and mileage logs locally keeps bank CSVs and property addresses off third-party clouds.

## 1. 27.5-Yr Mid-Month MACRS & P.L. 119-21 `100%` vs. `20%` Bonus Cutoff

Residential rentals depreciate over **27.5 years** using the **Mid-Month Convention** (**IRS Pub. 946 Table A-6**; commercial uses 39-year **Table A-7a**). Non-depreciable land must be carved out first:

```text
Acquisition Basis ($500,000) ─► Land (20% = $100,000, non-depreciable) + Depreciable ($400,000)
 ├─ 27.5-Yr Building (75% = $300,000) ──► Pub. 946 Table A-6 (Month 3 Yr 1 = 2.879% = $8,637)
 └─ 5-Yr Cost Segregation (25% = $100,000):
     ├─ Acquired > Jan 19, 2025 (P.L. 119-21) ──► 100% Bonus ($100,000) + $0 Reg  = $108,637 Yr 1
     └─ Acquired <= Jan 19, 2025 (TCJA)       ──► 20% Bonus ($20,000) + 20% A-1 ($16,000) = $44,637 Yr 1
```

For **`$500,000`** residential property (`20%` land, `25%` 5-yr cost seg, placed in service **March 2026 — Month 3**), that single acquisition-date bit shifts **`+$64,000.00`** in Year 1 deductions:

| Yr | Cal. Yr | Bldg A-6 | Bldg MACRS | `100%` Bonus (`>Jan 19, 2025`) | `20%` Bonus (`<=Jan 19, 2025`) | Delta |
|---:|---:|---:|---:|---:|---:|---:|
| **1** | **2026** | `2.879%` | `$8,637.00` | **`$108,637.00`** | **`$44,637.00`** | **`+$64,000.00`** |
| 2 | 2027 | `3.636%` | `$10,908.00` | `$10,908.00` | `$36,508.00` (`+$25,600`) | `-$25,600.00` |
| 3 | 2028 | `3.636%` | `$10,908.00` | `$10,908.00` | `$26,268.00` (`+$15,360`) | `-$15,360.00` |
| 4–5 | 2029–30 | `3.636%` | `$10,908/yr` | `$10,908/yr` | `$20,124/yr` (`+$9,216/yr`) | `-$9,216/yr` |
| 6 | 2031 | `3.636%` | `$10,908.00` | `$10,908.00` | `$15,516.00` (`+$4,608`) | `-$4,608.00` |
| 7–27 | 2032–52 | `3.636/3.637%` | `$10,908/$10,911` | `$10,908/$10,911` | `$10,908/$10,911` | `$0.00` |
| 28 | 2053 | `2.576%` | `$7,728.00` | `$7,728.00` | `$7,728.00` | `$0.00` |

Table A-6 alternates `3.636%`/`3.637%` from Year 10 onward so accumulated depreciation reaches exact **`$400,000.00`** (`$0.00` ending basis) in Year 28.

## 2. Split-Year Mileage, `$2,500` De Minimis & § 199A / § 469 Guardrails

1. **Split-Year Mileage (`2026-07-01`):** Trips `< '2026-07-01'` multiply by **`$0.725/mi`**; trips `>= '2026-07-01'` multiply by **`$0.760/mi`**. Always output **Form 4562 Part V** Lines 30–32 (`business`, `commuting`, `other personal` miles).
2. **`$2,500` De Minimis Safe Harbor (`Treas. Reg. § 1.263(a)-1(f)`):** Flag every single **Line 14 Repair** invoice `> $2,500` (`$5,000` with AFS) for Form 4562 capitalization review.
3. **2026 § 199A QBI & § 469(i) PAL:** Full 20% QBI applies below **`$201,750`** Single (`+$75K` phase-in) or **`$403,500`** MFJ (`+$150K`) with **`>= 250`** rental-service hours (**Rev. Proc. 2019-38**; NNN leases excluded). Active-participation **§ 469(i)** `$25,000` rental loss allowance phases out at `50%` of MAGI over `$100,000` (zero at `$150,000`); excess losses carry forward on **Form 8582**.

## 3. Runnable Node.js 2026 MACRS, Split-Mileage & QBI/PAL Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const A6_YR1 = [3.485, 3.182, 2.879, 2.576, 2.273, 1.970, 1.667, 1.364, 1.061, 0.758, 0.455, 0.152];

export function macrsYr1({ basis, landPct, month, costSegPct, afterJan19 }) {
  const dep = r2(basis * (1 - landPct / 100)), cs = r2(dep * (costSegPct / 100)), bldg = r2(dep - cs);
  const bldgYr1 = r2(bldg * (A6_YR1[month - 1] / 100));
  const bonus = r2(cs * (afterJan19 ? 1.0 : 0.2));
  const csReg = r2((cs - bonus) * 0.2);
  return { bldgYr1, bonus, csReg, totalYr1: r2(bldgYr1 + bonus + csReg) };
}

export function splitMileage2026(trips, personal = 6000) {
  let h1 = 0, h2 = 0;
  for (const t of trips) (t.date < '2026-07-01' ? (h1 += t.mi) : (h2 += t.mi));
  const h1Ded = r2(h1 * 0.725), h2Ded = r2(h2 * 0.76), tot = r2(h1 + h2);
  return { h1: r2(h1), h1Ded, h2: r2(h2), h2Ded, tot, line6: r2(h1Ded + h2Ded), bizPct: r2((tot / (tot + personal)) * 100) };
}

export function qbiPal2026({ net, ti, filing, hrs, nnn, magi }) {
  const cap = filing === 'mfj' ? 403500 : filing === 'mfs' ? 201775 : 201750;
  const qbi = net > 0 && !nnn && hrs >= 250 && ti <= cap ? r2(net * 0.2) : 0;
  const palCap = r2(Math.max(0, 25000 - Math.min(25000, Math.max(0, (magi - 100000) * 0.5))));
  const loss = net < 0 ? Math.abs(net) : 0, allowed = r2(Math.min(loss, palCap));
  return { qbi, allowed, suspendedForm8582: r2(loss - allowed) };
}

console.log('100% Bonus:', macrsYr1({ basis: 500000, landPct: 20, month: 3, costSegPct: 25, afterJan19: true }));
console.log('20% Bonus:', macrsYr1({ basis: 500000, landPct: 20, month: 3, costSegPct: 25, afterJan19: false }));
console.log('Mileage:', splitMileage2026([
  { date: '2026-02-10', mi: 115.2 }, { date: '2026-05-18', mi: 224.0 }, { date: '2026-06-22', mi: 26.8 },
  { date: '2026-07-04', mi: 76.8 }, { date: '2026-09-12', mi: 224.0 }, { date: '2026-11-08', mi: 84.8 },
]));
console.log('QBI:', qbiPal2026({ net: 28000, ti: 185000, filing: 'single', hrs: 265, nnn: false, magi: 195000 }));
console.log('PAL:', qbiPal2026({ net: -18000, ti: 115000, filing: 'mfj', hrs: 180, nnn: false, magi: 125000 }));
```

## 4. Verified Worked 3-Property Portfolio (`$55,110` Rent & 13 Trips)

Running `schedule-e-macrs-cli` across 37 synthetic 2026 transactions and 13 mileage trips reconciles Schedule E Lines 3–21, De Minimis alerts, and Form 4562 Part V:

| Property | Line 3 Rent | Line 14 Repairs | Line 20 Exp. | Line 21 Net | De Minimis Alert (`>$2,500`) |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Maple St SFR | `$17,100.00` | `$6,350.00` | `$14,778.00` | **`$2,322.00`** | `$3,850.00` HVAC Compressor (`+$1,350`) |
| Harbor View STR | `$20,410.00` | `$0.00` | `$7,786.10` | **`$12,623.90`** | None |
| Oak Ave Duplex | `$17,600.00` | `$2,920.00` | `$7,455.00` | **`$10,145.00`** | `$2,920.00` Sewer Line (`+$420`) |
| **Total** | **`$55,110.00`** | **`$9,270.00`** | **`$30,019.10`** | **`$25,090.90`** | **2 Line 14 invoices flagged** |

| Split Mileage / Tax Check | H1 (`$0.725/mi`) | H2 (`$0.760/mi`) | Total / Outcome |
| :--- | ---: | ---: | :--- |
| Maple St SFR / Harbor STR / Oak Duplex | `115.2` / `224.0` / `26.8 mi` | `76.8` / `224.0` / `84.8 mi` | `$141.89` / `$332.64` / `$83.88` |
| **Portfolio Mileage (13 trips)** | **`366.0 mi` (`$265.35`)** | **`385.6 mi` (`$293.06`)** | **`751.6 mi` = `$558.41`** (`11.13%` biz / `6,000` personal) |
| § 199A QBI (`$28K`, Single `$185K`, `265h`) | — | — | **`$5,600.00`** full 20% deduction |
| § 469(i) PAL (`-$18K`, MFJ `$125K` MAGI) | — | — | **`$12,500.00`** allowed / **`$5,500.00`** Form 8582 |

> *Disclaimer: Technical tax-preparation math reference only—not legal, accounting, or tax advice. Confirm Schedule E, Form 4562, Form 8582, Form 8995, cost segregation studies, De Minimis elections, and state bonus-depreciation nonconformity with a qualified CPA or Enrolled Agent before filing.*

*Author disclosure: I maintain the zero-dependency MIT CLI [schedule-e-macrs-cli](https://github.com/hanzili/schedule-e-macrs-cli) and browser-local landlord workbook [ScheduleESheet](https://schedulee.hanzilla.co) running these 2026 Schedule E, MACRS, and split-year mileage rules client-side.*
