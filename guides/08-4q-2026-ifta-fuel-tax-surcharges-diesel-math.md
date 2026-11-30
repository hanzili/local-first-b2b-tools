---
title: '4Q 2026 IFTA Fuel Tax Math: Fleet MPG, KY/IN/VA Non-Offsettable Surcharges, and Net-of-Tax Diesel Pump Optimization'
published: true
tags: [nodejs, logistics, accounting, fintech]
description: 'Exact 4Q 2026 IFTA fuel tax architecture across 58 US/Canada jurisdictions: Rule R1200 Fleet MPG, KY/IN/VA non-offsettable surcharges, 1.4023/0.7131 CAD FX, ELD audit red flags, and net-of-tax diesel pump math.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/08-4q-2026-ifta-fuel-tax-surcharges-diesel-math.md'
---

Interstate carriers operating qualified commercial trucks (`> 26,000 lbs` GVW or `>= 3` axles) across the **48 contiguous U.S. states and 10 Canadian provinces** (`58` member jurisdictions) reconcile quarterly diesel taxes under the **International Fuel Tax Agreement (IFTA)**. For **4Q 2026** (`Oct 1 – Dec 31, 2026`, due **Monday, February 1, 2027**), three math mistakes repeatedly drain fleet margins and trigger state audits:

1. **Offsetting `KY`, `IN`, or `VA` surcharges with pump tax credits** (surcharges apply to *all* taxable gallons consumed in those three states).
2. **Picking truck stops by billboard pump price** instead of **net-of-base-IFTA-tax cost** (ignoring that Pennsylvania's `$0.7410/gal` tax is a refundable IFTA credit).
3. **Misapplying 4Q 2026 Canadian FX (`1 USD = 1.4023 CAD` / `1 CAD = 0.7131 USD`)** or skipping ELD-vs-fuel-card pre-audit checks.

Running IFTA return math and CSV audits locally in Node.js or browser RAM keeps sensitive ELD lanes, VINs, and fuel-card statements off third-party clouds.

## 1. Two-Pass IFTA Rule R1200 Pipeline & Surcharge Trap

IFTA reconciles fuel in two strict passes: first a single **fleet average MPG** across *all* miles and *all* gallons (including non-IFTA miles), then per-jurisdiction tax allocation:

```text
Pass 1 (Rule R1200):
  fleetMpg = round2( (sum(IFTA_miles) + nonIftaMiles) / (sum(IFTA_gal) + nonIftaGal) )

Pass 2 (Per Jurisdiction j):
  taxableGal_j    = roundWholeOr2( max(0, totalMiles_j - exemptMiles_j) / fleetMpg )
  netTaxableGal_j = taxableGal_j - taxPaidGal_j
  baseTax_j       = round2( netTaxableGal_j * baseRate_j )
  surchargeTax_j  = round2( taxableGal_j    * surchargeRate_j )   // NEVER offset!
  netTaxDue_j     = round2( baseTax_j + surchargeTax_j )
```

Only three jurisdictions levy a **non-offsettable surcharge** (never collected at retail pumps):

| Jur | 4Q 2026 Base Diesel | Non-Offsettable Surcharge | Combined Rate | Engineering Rule |
| :---: | ---: | ---: | ---: | :--- |
| **`IN`** | `$0.3600/gal` | **`$0.2500/gal`** | `$0.6100/gal` | Multiply `taxableGal`, never `netTaxableGal` |
| **`KY`** | `$0.2160/gal` | **`$0.1020/gal`** | `$0.3180/gal` | Track separate KYU weight-distance tax |
| **`VA`** | `$0.3180/gal` | **`$0.1300/gal`** | `$0.4480/gal` | Extra VA pump gal only credits `$0.3180` |

Canadian provinces convert via `km / 1.60934`, `L / 3.78541`, and `caToUs = 0.7131` (e.g., Ontario: `0.3038 CAD/L × 3.78541 × 0.7131 = $0.8201/gal`). Late filings owe `max($50, 10% × max(0, netTaxDue))` plus `1%/month` interest computed **only on positive-balance jurisdictions** (credits never offset interest).

## 2. Net-of-Tax Diesel Pump Optimization

Because IFTA equalizes state base diesel taxes quarterly, pump tax is a refundable deposit. True fuel cost is **`Pump Price − State Base IFTA Rate`** (never subtracting `KY`/`IN`/`VA` surcharges):

| Rank | State | Retail Pump Price | Base IFTA Tax | True Base Cost | Delta (150-gal Fill) |
| :---: | :---: | ---: | ---: | ---: | ---: |
| **#1** | **`OH`** | `$3.690/gal` | `-$0.4700` | **`$3.2200/gal`** | **`$0.00` (BEST)** |
| #2 | **`KY`** | `$3.550/gal` | `-$0.2160` | `$3.3340/gal` | `+$17.10` |
| #3 | **`IN`** | `$3.790/gal` | `-$0.3600` | `$3.4300/gal` | `+$31.50` |
| #4 | **`PA`** | `$4.190/gal` | `-$0.7410` | `$3.4490/gal` | `+$34.35` |
| #5 | **`ON`** | `CA$1.72/L` (`$4.6429`) | `-$0.8201` | `$3.8228/gal` | `+$90.42` |

Kentucky looks **`$0.140/gal` cheaper** than Ohio on the highway sign (`$3.55` vs. `$3.69`), yet Ohio is **`$0.114/gal` cheaper net of tax** (`$17.10` saved per 150-gal fill). Over `20,000 gal/year`, choosing `#1 OH` over `#5 ON` saves **`$12,056/year`** (`$0.6028/gal`).

## 3. Runnable Node.js 4Q 2026 IFTA Calculator

```javascript
// node --input-type=module
const FX = { usToCa: 1.4023, caToUs: 0.7131 };
const RATES = {
  OH: { b: 0.470, s: 0 },     IN: { b: 0.360, s: 0.250 }, KY: { b: 0.216, s: 0.102 },
  IL: { b: 0.779, s: 0 },     MI: { b: 0.494, s: 0 },     PA: { b: 0.741, s: 0 },
  TN: { b: 0.270, s: 0 },     GA: { b: 0.372, s: 0 },     NC: { b: 0.405, s: 0 },
  VA: { b: 0.318, s: 0.130 }, MO: { b: 0.295, s: 0 },     ON: { b: 0.8201, s: 0 },
};
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;

export function calcIftaQ4(rows) {
  const miles = rows.reduce((a, r) => a + r.mi, 0);
  const gal = rows.reduce((a, r) => a + r.paid, 0);
  const mpg = r2(miles / gal);
  const sched = rows.map((r) => {
    const rt = RATES[r.c];
    const taxGal = Math.round(r.mi / mpg);
    const netGal = Math.round(taxGal - r.paid);
    const baseTax = r2(netGal * rt.b);
    const surTax = rt.s > 0 ? r2(taxGal * rt.s) : 0;
    return { ...r, taxGal, netGal, baseTax, surTax, netTax: r2(baseTax + surTax) };
  });
  const base = r2(sched.reduce((a, r) => a + r.baseTax, 0));
  const sur = r2(sched.reduce((a, r) => a + r.surTax, 0));
  const net = r2(base + sur);
  return { mpg, miles, gal, base, sur, net, netCad: r2(net * FX.usToCa), sched };
}

const out = calcIftaQ4([
  { c: 'OH', mi: 4820, paid: 810 }, { c: 'IN', mi: 3460, paid: 420 }, { c: 'KY', mi: 2940, paid: 390 },
  { c: 'IL', mi: 2680, paid: 485 }, { c: 'MI', mi: 2150, paid: 340 }, { c: 'PA', mi: 2490, paid: 455 },
  { c: 'TN', mi: 2310, paid: 315 }, { c: 'GA', mi: 2190, paid: 280 }, { c: 'NC', mi: 1640, paid: 225 },
  { c: 'VA', mi: 1420, paid: 150 }, { c: 'MO', mi: 1210, paid: 134 }, { c: 'ON', mi: 1140, paid: 155 },
]);
console.log({ mpg: out.mpg, base: out.base, sur: out.sur, net: out.net, netCad: out.netCad });
```

## 4. Verified Worked 4Q 2026 Return & Pre-Audit Red Flags

Running `calcIftaQ4` on `28,450 mi` / `4,159.00 gal` produces **`6.84 MPG`** (`2.91 km/L`) and **`4,161` taxable gallons**:

| Jur | Miles | Paid Gal | Tax Gal | Net Gal | Base Rate | Base Tax | Surcharge | Net Tax Due |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `OH` | 4,820 | 810 | 705 | -105 | `$0.4700` | `-$49.35` | `$0.00` | **`-$49.35`** |
| `IN` | 3,460 | 420 | 506 | +86 | `$0.3600` | `+$30.96` | **`+$126.50`** | **`+$157.46`** |
| `KY` | 2,940 | 390 | 430 | +40 | `$0.2160` | `+$8.64` | **`+$43.86`** | **`+$52.50`** |
| `IL` | 2,680 | 485 | 392 | -93 | `$0.7790` | `-$72.45` | `$0.00` | **`-$72.45`** |
| `MI` | 2,150 | 340 | 314 | -26 | `$0.4940` | `-$12.84` | `$0.00` | **`-$12.84`** |
| `PA` | 2,490 | 455 | 364 | -91 | `$0.7410` | `-$67.43` | `$0.00` | **`-$67.43`** |
| `TN` / `GA` / `NC` / `MO` | 7,350 | 954 | 1,075 | +121 | various | `+$39.85` | `$0.00` | **`+$39.85`** |
| `VA` | 1,420 | 150 | 208 | +58 | `$0.3180` | `+$18.44` | **`+$27.04`** | **`+$45.48`** |
| `ON` | 1,140 | 155 | 167 | +12 | `$0.8201` | `+$9.84` | `$0.00` | **`+$9.84`** |
| **TOTAL** | **28,450** | **4,159** | **4,161** | **+2** | — | **`-$94.34`** | **`+$197.40`** | **`+$103.06`** (`CA$144.52`) |

Over-buying in `OH`, `IL`, `MI`, and `PA` built a **`-$94.34`** base credit, yet **`+$197.40`** in non-offsettable `IN`/`KY`/`VA` surcharges flipped the quarter to **`+$103.06` payable**. Before filing, cross-audit ELD vs. fuel-card CSVs for `FUEL_IN_ZERO_MILE_STATE` (`WV: 84.5 gal / 0 mi`), `ODOMETER_GAP` (`>25 mi`, e.g., `Truck-104` 65-mi gap), `IMPOSSIBLE_MPG` (`<3.5` reefer mix or `>11.5` missing receipts—triggering punitive 4.00 MPG assessments), and `DUPLICATE_RECEIPT` (`INV-89001`).

> *Disclaimer: Technical reference for IFTA math and pre-audit checks—not tax, legal, or motor-carrier compliance advice. Confirm quarterly tax/FX rates, toll exemptions, and weight-distance taxes (KYU, NY HUT, OR/NM/CT) with IFTA, Inc. and your base jurisdiction.*

*Author disclosure: I maintain the zero-dependency MIT CLI [ifta-fuel-tax-cli](https://github.com/hanzili/ifta-fuel-tax-cli) and browser-local calculator & ELD auditor [IFTASheet](https://ifta.hanzilla.co) running these 4Q 2026 IFTA rules client-side.*
