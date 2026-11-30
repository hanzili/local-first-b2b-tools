---
title: 'Engineering a 2026 IRS Schedule E Engine in JavaScript: Pub. 527 Basis, 27.5-Yr MACRS, 5-/15-Yr 100% Bonus, Rev. Proc. 2019-38 QBI & §469 PAL'
published: true
tags: [nodejs, realestate, accounting, tax]
description: 'Deterministic 2026 IRS Schedule E engine in JavaScript: Pub. 527 land/building basis allocation, 27.5-year mid-month MACRS (Table A-6), 5-/15-yr cost segregation with P.L. 119-21 100% bonus, Rev. Proc. 2019-38 250-hour §199A QBI safe harbor, 2026 split-year mileage, and §469(i) $25K PAL phase-out.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/27-2026-irs-schedule-e-27-5-year-macrs-bonus-depreciation-qbi-safe-harbor-math.md'
---

Landlord spreadsheets drift from **IRS Schedule E** and **Form 4562** across five rules: omitting **Pub. 527** capitalizable closing costs or county-assessor land carve-outs; approximating **27.5-year MACRS** as `1/27.5` instead of **Pub. 946 Table A-6** **mid-month** rates; conflating **5-year**, **15-year**, and **27.5-year** classes under **P.L. 119-21 `100%` bonus depreciation** (**IRC §168(k)** / **Notice 2026-11**); counting financing/travel hours inside the **Rev. Proc. 2019-38** **250-hour §199A QBI safe harbor**; and missing **§469(i) passive activity loss (`PAL`)** phase-outs between **`$100K`–`$150K` MAGI**. Running this locally keeps closing disclosures, rent rolls, and taxpayer MAGI off third-party clouds.

## 1. Pub. 527 Basis Allocation, 27.5-Yr Mid-Month MACRS & 5-/15-Yr `100%` Bonus

Under **Pub. 527**, acquisition basis equals purchase price plus capitalizable closing costs (title insurance, recording, legal, survey—excluding loan points and escrows). Carve out non-depreciable land via the county assessor ratio:

$$B_{\text{total}} = P + C_{\text{cap}}, \qquad B_{\text{land}} = B_{\text{total}} \cdot \frac{V_{\text{land}}}{V_{\text{land}} + V_{\text{bldg}}}, \qquad B_{\text{impr}} = B_{\text{total}} - B_{\text{land}}$$

Cost segregation splits $B_{\text{impr}}$ into **5-year personal property** (appliances/carpets—Table A-1 HY: `20.0%` Yr 1, `32.0%` Yr 2), **15-year land improvements** (driveways/fencing—Table A-1 HY: `5.0%` Yr 1, `9.5%` Yr 2), and the **27.5-year residential shell** (bonus-ineligible, **Table A-6** mid-month: $(12.5 - m)/330$ in Year 1—e.g., **`2.273%`** for Month 5—then **`3.636%`** Years 2–9, alternating `3.637%`/`3.636%` Years 10–27, stub Year 28/29). Under **P.L. 119-21**, 5-year and 15-year additions acquired after **Jan 19, 2025** qualify for **`100%` bonus** unless opted out under **§168(k)(7)**.

```text
2026 Schedule E Pipeline
 ├─ 1. Pub. 527:  $620K + $12.5K Cap Close = $632,500 | 20% Land ($126,500) -> $506,000 Impr
 ├─ 2. Cost Seg:  5-Yr (18%=$91,080) & 15-Yr (7%=$35,420) -> 100% Bonus | 27.5-Yr ($379,500) -> A-6
 ├─ 3. Mileage:   H1 (< Jul 1) * $0.725/mi + H2 (>= Jul 1) * $0.760/mi -> Sched E Line 6
 └─ 4. QBI / PAL: Net>0 -> Rev. Proc. 2019-38 250h QBI (20%) | Net<0 -> §469(i) / Form 8582
```

## 2. Rev. Proc. 2019-38 `250`-Hour QBI, 2026 Mileage & §469(i) PAL Phase-Out

- **Rev. Proc. 2019-38 (`§199A`):** Requires (1) separate books/records, (2) **`>= 250` qualifying hours** (leasing, rent collection, maintenance, management—**excluding** financing, acquisitions, financial review, and travel), (3) contemporaneous logs, and (4) no NNN leases or `> 14`-day personal use (**§280A**). Below 2026 **Rev. Proc. 2025-32** thresholds (`$201,750` Single / `$403,500` MFJ), QBI equals $\min(0.20\cdot\text{NetRent},\; 0.20\cdot(\text{TI}-\text{CapGain}))$.
- **2026 Split Mileage (`Line 6`):** **`$0.725/mi`** H1 (**Notice 2026-10**) and **`$0.760/mi`** H2 (**Announcement 2026-11**).
- **§469(i) PAL Phase-Out:** Active-participation landlords (`>= 10%` stake) deduct up to `$25,000` (`$12,500` MFS apart; `$0` together), phased out at `50%` of MAGI over `$100,000` (zero at `$150,000`):

$$A_{469} = \max\!\big(0,\; \$25{,}000 - 0.50\cdot\max(0,\;\text{MAGI}-\$100{,}000)\big), \qquad S_{8582} = \max(0,\;|L_{\text{net}}| - A_{469})$$

## 3. Runnable Node.js 2026 Schedule E, MACRS, QBI & §469 PAL Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const A6 = [3.485, 3.182, 2.879, 2.576, 2.273, 1.970, 1.667, 1.364, 1.061, 0.758, 0.455, 0.152];

export function allocBasis(price, capClose, aLand, aBldg, p5, p15) {
  const tot = r2(price + capClose), lr = aLand / (aLand + aBldg), land = r2(tot * lr), impr = r2(tot - land);
  const b5 = r2(impr * p5 / 100), b15 = r2(impr * p15 / 100);
  return { tot, landPct: r2(lr * 100), land, impr, b5, b15, b275: r2(impr - b5 - b15) };
}

export function depr2026(a, mo, bon = true) {
  const m1 = A6[mo - 1], y1B = r2(a.b275 * m1 / 100), y2B = r2(a.b275 * 3.636 / 100);
  const b5 = bon ? a.b5 : 0, b15 = bon ? a.b15 : 0;
  const r5_1 = bon ? 0 : r2(a.b5 * 0.20), r15_1 = bon ? 0 : r2(a.b15 * 0.05);
  const r5_2 = bon ? 0 : r2(a.b5 * 0.32), r15_2 = bon ? 0 : r2(a.b15 * 0.095);
  return { m1, y1B, b5, b15, r5_1, r15_1, y1Tot: r2(y1B + b5 + b15 + r5_1 + r15_1), y2B, r5_2, r15_2, y2Tot: r2(y2B + r5_2 + r15_2) };
}

export function mileage2026(trips) {
  let h1 = 0, h2 = 0;
  for (const [d, m] of trips) (d < '2026-07-01' ? (h1 += m) : (h2 += m));
  const d1 = r2(h1 * 0.725), d2 = r2(h2 * 0.76);
  return { h1: r2(h1), d1, h2: r2(h2), d2, mi: r2(h1 + h2), ded: r2(d1 + d2) };
}

export function qbiPal({ net, mfj, ti, magi, logs, books = true, nnn = false, pers = 0 }) {
  const qH = r2(logs.filter((x) => x[1]).reduce((s, x) => s + x[0], 0));
  const xH = r2(logs.filter((x) => !x[1]).reduce((s, x) => s + x[0], 0));
  const sh = books && !nnn && pers <= 14 && qH >= 250;
  const qbi = sh && net > 0 && ti <= (mfj ? 403_500 : 201_750) ? r2(Math.min(r2(net * 0.2), r2(ti * 0.2))) : 0;
  const cap = r2(Math.max(0, 25_000 - r2(Math.max(0, (magi - 100_000) * 0.5))));
  const loss = net < 0 ? -net : 0, allow = r2(Math.min(loss, cap));
  return { net, qH, xH, sh, qbi, cap, allow, susp8582: r2(loss - allow) };
}

const a = allocBasis(620_000, 12_500, 112_000, 448_000, 18, 7);
const dBon = depr2026(a, 5, true), dStd = depr2026(a, 5, false);
const mi = mileage2026([['2026-01-18',84.5],['2026-04-09',142],['2026-06-25',93.5],['2026-07-14',118],['2026-09-28',164.5],['2026-11-19',127.5]]);
const noi = r2(58_800 - 18_200 - mi.ded);
const lOk = [[68,1],[124,1],[72,1],[46,0]], lNo = [[68,1],[124,1],[28,1],[46,0]];
console.log('ALLOC:', a);
console.log('BONUS:', dBon, 'STD:', dStd);
console.log('MILEAGE:', mi, 'NOI:', noi);
console.log('PAL:', qbiPal({ net: r2(noi - dBon.y1Tot), mfj: 1, ti: 128_000, magi: 132_000, logs: lOk }));
console.log('QBI_OK:', qbiPal({ net: r2(noi - dStd.y1Tot), mfj: 1, ti: 128_000, magi: 132_000, logs: lOk }));
console.log('QBI_FAIL:', qbiPal({ net: r2(noi - dStd.y1Tot), mfj: 1, ti: 128_000, magi: 132_000, logs: lNo }));
```

## 4. Verified 2026 Schedule E Tie-Out: Bonus vs. Opt-Out, Mileage, QBI & PAL

**Pub. 527 Basis & MACRS (`$620K` + `$12.5K` = `$632,500`; `20%` Land = `$126,500`; Placed in Service May 2026 — Mo `5`):**

| Asset Class | Basis | Yr 1 (`100%` Bon.) | Yr 1 (Opt-Out) | Yr 2 (`100%` Bon.) | Yr 2 (Opt-Out) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `5-Yr` Personal (`18%`) | `$91,080.00` | **`$91,080.00`** | `$18,216.00` (`20%`) | `$0.00` | `$29,145.60` (`32%`) |
| `15-Yr` Land Imp. (`7%`) | `$35,420.00` | **`$35,420.00`** | `$1,771.00` (`5%`) | `$0.00` | `$3,364.90` (`9.5%`) |
| `27.5-Yr` Bldg (`75%`) | `$379,500.00` | `$8,626.04` (`2.273%`) | `$8,626.04` (`2.273%`) | `$13,798.62` (`3.636%`) | `$13,798.62` (`3.636%`) |
| **Form 4562 Total** | **`$506,000.00`** | **`$135,126.04`** | **`$28,613.04`** | **`$13,798.62`** | **`$46,309.12`** |

- **2026 Mileage (`Line 6`):** `320.0 mi` H1 (`$232.00`) + `410.0 mi` H2 (`$311.60`) = **`730.0 mi` / `$543.60`**. With `$58,800` rent and `$18,200` cash OpEx, pre-depreciation NOI is **`$40,056.40`**.

| Scenario (MFJ, `$128K` TI, `$132K` MAGI → `$9,000` PAL Cap) | Line 21 Net | Qual / Excl Hrs | Safe Harbor | §199A QBI | §469 Allowed | Form 8582 Susp. |
| :--- | ---: | :---: | :---: | ---: | ---: | ---: |
| **`100%` Bonus** (`264h` qual) | **`-$95,069.64`** | `264h` / `46h` | Pass | `$0.00` | **`$9,000.00`** | **`$86,069.64`** |
| **Opt-Out MACRS** (`264h` qual) | **`+$11,443.36`** | `264h` / `46h` | **Pass** | **`$2,288.67`** | `$0.00` | `$0.00` |
| **Opt-Out MACRS** (`220h` qual) | `+$11,443.36` | `220h` / `46h` | **Fail** | **`$0.00`** | `$0.00` | `$0.00` |

`100%` bonus adds **`+$106,513.00`** in Year-1 depreciation, yet **`$86,069.64`** traps on **Form 8582** at `$132K` MAGI for non-REPS; meanwhile, counting `46` financing/travel hours inside a `220h` log fails **Rev. Proc. 2019-38** and forfeits **`$2,288.67`** of QBI.

> *Disclaimer: Technical Schedule E and MACRS engineering reference only—not CPA, tax, or legal advice. Confirm cost segregation, §168(k)(7) opt-outs, Rev. Proc. 2019-38 elections, Form 8582 carryforwards, and state bonus conformity with a qualified CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [schedule-e-macrs-cli](https://github.com/hanzili/schedule-e-macrs-cli) and browser-local landlord workbook [ScheduleESheet](https://schedulee.hanzilla.co) running these 2026 Schedule E, MACRS, mileage, QBI, and §469 PAL rules client-side.*
