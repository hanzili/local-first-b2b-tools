---
title: 'Engineering a 2026 Real Estate Cost Segregation & Form 3115 Engine in JavaScript: 5/7/15-Yr MACRS, 100%/60%/40% Bonus NPV, §481(a) Catch-Up & §1245/§1250 Recapture Math'
published: true
tags: [nodejs, tax, realestate, accounting]
description: 'Deterministic 2026 real estate cost segregation & IRS Form 3115 (DCN 7) engine in JavaScript: $4.5M commercial property ($3.6M depreciable basis) split 18% 5-yr / 10% 15-yr / 72% 39-yr using IRS Pub. 946 Tables A-1 & A-7a, Year 1-5 depreciation & 7% NPV tax shield comparison across 100% (OBBBA), 60%, and 40% bonus depreciation, prior-year Form 3115 §481(a) catch-up adjustment, and Year-7 exit §1245 ordinary vs §1250 25% recapture preview.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/61-real-estate-cost-segregation-macrs-bonus-form-3115-guide.md'
---

**DIY real estate cost segregation spreadsheets** fail IRS Cost Segregation Audit Technique Guide (`Pub. 5653`) reviews, over-depreciate basis past `100%`, and mislead investors on after-tax exit economics across five recurring engineering bugs: applying **partial bonus depreciation (`60%` or `40%`) AND full Year-1 MACRS percentages on `100%` of cost basis** instead of applying MACRS solely to the **remaining non-bonus basis `(1 - b)`**—double-counting deductions and violating 40-year basis conservation; failing to carve out **non-depreciable land (`$900,000.00`)** before splitting `$4,500,000.00` purchase basis into 5-year, 15-year, and 39-year buckets; using unadjusted `(11.5 / 12) / 39 = 2.457%` instead of **official IRS Pub. 946 Table A-7a's `2.461%`** Month-1 commercial rate (breaking exact `100.000%` 40-year basis reconciliation); filing amended tax returns instead of an automatic **IRS Form 3115 (`DCN 7`) IRC `§481(a)` catch-up adjustment** for a prior-year acquisition—leaving **`-$709,812.00`** in immediate Year-3 catch-up deductions trapped behind closed statute years; and ignoring **Year-7 exit `§1245` ordinary-income recapture (`37%`) vs. `§1250` unrecaptured gain (`25%` cap)**—including the statutory rule that accelerated/bonus depreciation in excess of straight-line on **15-year land improvements (`$204,000.00`)** is recaptured at ordinary rates (`37%`), not `25%`. Running cost segregation engines locally keeps property appraisals, depreciation schedules, investor tax brackets, and Form 3115 workpapers private.

## 1. 5/7/15-Yr MACRS Reclassification, OBBBA `100%` vs. `60%`/`40%` Bonus Depreciation & NPV Tax Shield

Under **IRC `§168`** and the **One Big Beautiful Bill Act (`OBBBA`, P.L. 119-21)** clarified by **IRS Notice `2026-11`**, `100%` first-year bonus depreciation under `IRC §168(k)` is permanently restored for qualifying `<= 20`-year MACRS property acquired (via written binding contract) and placed in service **after January 19, 2025**. Acquisitions bound on or before January 19, 2025 remain on the TCJA phase-down (**`60%`** for 2024 acquisitions, **`40%`** for 2025 placed-in-service acquisitions, or taxpayers electing transitional `40%`/`60%` rates).

Consider a **`$4,500,000.00`** commercial building acquired and placed in service in **Month 1 (January)** with **`$900,000.00` (`20%`) non-depreciable land** and **`$3,600,000.00` (`80%`) depreciable basis**, reclassified by an engineering cost segregation study into:
- **5-Year Tangible Personal Property (`18%` = `$648,000.00`):** Specialty electrical/plumbing, carpeting, cabinetry, decorative lighting, removable partitions (`200%` DB, Half-Year Convention — IRS Pub. 946 Table A-1).
- **15-Year Land Improvements (`10%` = `$360,000.00`):** Asphalt parking lots, curbing, sidewalks, storm drainage, exterior lighting, fencing (`150%` DB, Half-Year Convention — IRS Pub. 946 Table A-1).
- **39-Year Structural Real Property (`72%` = `$2,592,000.00`):** Core shell, roof, HVAC base building, structural walls (Straight-Line, Mid-Month Convention — IRS Pub. 946 Table A-7a: Year 1 `2.461%`, Years 2–39 `2.564%`, Year 40 `0.107%`).

```text
IRS Pub. 946 MACRS + §168(k) Partial/Full Bonus Depreciation & NPV Tax Shield Equations
  DepreciableBasis      = PurchasePrice - LandValue                         // $4,500,000 - $900,000 = $3,600,000
  ReclassifiedShortLife = Basis_5yr ($648,000) + Basis_15yr ($360,000)      // $1,008,000 (28% bonus-eligible!)
  RemainingStructural   = Basis_39yr ($2,592,000)                           // 72% straight-line (NOT bonus-eligible)

  Year 1 Deduction (Short-Life Class c with Bonus Rate b in {1.00, 0.60, 0.40}):
    Dep_c(1)            = Basis_c * b + Basis_c * (1 - b) * MACRS_c[1]      // NEVER apply MACRS to 100% of Basis_c!
  Years t >= 2 Deduction:
    Dep_c(t)            = Basis_c * (1 - b) * MACRS_c[t]
  40-Year Conservation  : sum_{t=1..40}(Dep_CS(t)) === sum_{t=1..40}(Dep_Base(t)) === $3,600,000.00 ($0.00 drift!)

  Incremental Tax Shield & Time-Value NPV (Marginal Tax Rate T = 37%, Discount Rate d = 7%):
    DeltaDep(t)         = Dep_CS(t) - Dep_Base(t)                           // Positive early, negative later!
    DeltaTaxShield(t)   = DeltaDep(t) * T
    NPV_TaxShield(N)    = sum_{t=1..N}( DeltaTaxShield(t) / (1 + d)^t )     // End-of-year discounting
```

- **Why Cost Segregation Is Pure Time-Value Arbitrage (`$363,781.45` Year-1 Cash Shield):** Over a full 40-year hold, both the No-Cost-Seg baseline and all three Cost Segregation regimes depreciate the **exact same `$3,600,000.00`** (`$0.00` variance). Yet under **`100%` bonus depreciation**, Year-1 depreciation explodes from `$88,596.00` (`$3.6M * 2.461%`) to **`$1,071,789.12`** (`$648,000 + $360,000 + $63,789.12`)—generating **`+$983,193.12`** in extra Year-1 deductions and **`+$363,781.45`** in immediate Year-1 federal tax savings at `37%` (`$339,982.66` PV at `7%`). Even after subtracting the smaller structural deductions in Years 2–5 (`-$25,845.12/yr`), the **5-year cumulative incremental tax shield NPV is `$309,710.84`** (`$262,746.12` at `60%` bonus; `$239,263.76` at `40%` bonus), and the **full 40-year life NPV gain is `$222,044.73`** (`$195,161.92` at `60%`; `$181,720.53` at `40%`)!

```text
2026 Cost Segregation, Form 3115 & Exit Recapture Verification Pipeline
 ├─ 1. Basis Carveout:  Strip 20% non-depreciable land ($900K) -> Allocate $3.6M across 5/15/39-yr classes
 ├─ 2. MACRS + Bonus:   Apply Pub. 946 Tables A-1 & A-7a to (1-b) residual -> Verify $3.6M exact 40-yr sum
 ├─ 3. Form 3115 DCN 7: Compute Prior Claimed - Allowable (2024-2025) -> 100% negative §481(a) in Year 3
 └─ 4. Yr-7 Exit Audit: Split §1245 (37%) + 15-yr excess-over-SL (37%) vs §1250 (25%) -> Net 7-yr NPV check
```

## 2. Form 3115 (`DCN 7`) `§481(a)` Look-Back Catch-Up & Year-7 Exit `§1245` vs. `§1250` Recapture

- **Form 3115 (`DCN 7`) Look-Back Catch-Up Without Amended Returns:** Suppose the same `$4,500,000.00` commercial building was bought and placed in service in **January 2024** (when **`60%` bonus depreciation** applied), and the owner depreciated all `$3,600,000.00` straight-line over 39 years for **2024 and 2025** (`$88,596.00 + $92,304.00 = $180,900.00` claimed). In **2026 (Year 3)**, an engineering cost segregation study establishes that **`$890,712.00`** (`$727,629.12` Yr 1 + `$163,082.88` Yr 2) was allowable under `60%` bonus + MACRS. Under **Rev. Proc. `2024-23` (Designated Automatic Accounting Method Change Number `DCN 7`)**, the taxpayer files **Form 3115** with the 2026 return and takes the **entire `-$709,812.00` negative `IRC §481(a)` catch-up adjustment in Year 3 (`2026`)**, PLUS regular Year-3 reclassified depreciation of **`$128,537.28`** = **`$838,349.28`** total Year-3 deduction (**`$310,189.23`** cash tax saved in 2026 alone, including **`$262,630.44`** from the `§481(a)` catch-up)!

```text
Form 3115 (DCN 7) §481(a) Catch-Up & Year-7 Exit §1245 / §1250 Recapture Math
  Form 3115 §481(a) Adjustment (2024 Acq @ 60% Bonus -> Study in Year 3 / 2026):
    PriorClaimed (2024-25) = $88,596.00 + $92,304.00 = $180,900.00
    AllowableCS  (2024-25) = $727,629.12 + $163,082.88 = $890,712.00
    Sec481a_Adjustment     = PriorClaimed - AllowableCS = -$709,812.00      // 100% deductible in Year 3!
    Year 3 Total Deduction = |$481a| ($709,812.00) + Yr3_CS ($128,537.28) = $838,349.28 -> $310,189.23 tax saved!

  Year-7 Exit Recapture Statutory Split ($5,500,000 Sale; 100% Bonus Case):
    5-Yr Personal Property (§1245)       : $648,000.00 -> 100% Ordinary Recapture @ 37%
    15-Yr Land Improvements (§1250 Accel): Total Taken = $360,000.00 | 7-Yr HY Straight-Line = $360K * (6.5/15) = $156,000.00
      -> Excess Over SL ($204,000.00)    : Ordinary Recapture @ 37% (IRC §1250(a)/(b)!)
      -> Straight-Line Equiv ($156,000)  : Unrecaptured §1250 Gain @ 25% Cap
    39-Yr Structural (§1250 SL, 7 Yrs)   : $462,542.40 -> Unrecaptured §1250 Gain @ 25% Cap
    Pure Price Appreciation ($5.5M-$4.5M): $1,000,000.00 -> Long-Term Capital Gain @ 20%
```

- **Does Cost Segregation Still Win on a Taxable Year-7 Exit (`$5,500,000` Sale)?** Assuming full recapture without a `§1031` like-kind exchange or residual personal-property price allocation:
  - **No-Cost-Seg Baseline Exit Tax:** `$642,420.00` unrecaptured `§1250` (`25%` = `$160,605.00`) + `$1,000,000.00` LTCG (`20%` = `$200,000.00`) = **`$360,605.00`**.
  - **100%-Bonus Cost Seg Exit Tax:** `$852,000.00` ordinary recapture (`$648,000` `§1245` + `$204,000` 15-yr excess-over-SL @ `37%` = **`$315,240.00`**) + `$618,542.40` unrecaptured `§1250` (`$462,542.40` 39-yr + `$156,000.00` 15-yr SL equiv @ `25%` = **`$154,635.60`**) + `$200,000.00` LTCG = **`$669,875.60`** (**`+$309,270.60`** higher exit tax in Year 7).
  - **Net 7-Year After-Tax NPV Proof (`7%` Discount Rate):** The PV of incremental tax shields earned across Years 1–7 is **`$297,383.66`**, whereas the PV of the `+$309,270.60` extra Year-7 exit tax discounted 7 years (`$309,270.60 / 1.07^7`) is only **`$192,598.19`**—leaving a **net positive after-tax NPV wealth gain of `+$104,785.47`** even on a fully taxable Year-7 sale (and **`+$297,383.66`** if deferred via `§1031` exchange or stepped up at death under `§1014`)!

## 3. Runnable Node.js 2026 Cost Segregation, Bonus NPV, Form 3115 & Recapture Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const usd = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// 1. Official IRS Pub. 946 Tables A-1 (5-Yr & 15-Yr HY) & A-7a (39-Yr Nonresidential, Month 1 / Jan)
export const MACRS_5YR  = [0.2000, 0.3200, 0.1920, 0.1152, 0.1152, 0.0576];
export const MACRS_15YR = [0.0500, 0.0950, 0.0855, 0.0770, 0.0693, 0.0623, 0.0590, 0.0590, 0.0591, 0.0590, 0.0591, 0.0590, 0.0591, 0.0590, 0.0591, 0.0295];
export const MACRS_39YR_M1 = [0.02461, ...Array(38).fill(0.02564), 0.00107]; // Exact 100.000% sum!

// 2. Full 40-Year Cost Segregation vs. 39-Yr Baseline Schedule & NPV Tax Shield Engine
export function runCostSeg({ purchase = 4_500_000, land = 900_000, pct5 = 0.18, pct15 = 0.10, bonus = 1.00, taxRate = 0.37, discRate = 0.07 }) {
  const depBasis = r2(purchase - land);
  const b5  = r2(depBasis * pct5);
  const b15 = r2(depBasis * pct15);
  const b39 = r2(depBasis - b5 - b15);

  let sumBase40 = 0, sumCs40 = 0, sumDelta5 = 0, sumShield5 = 0, npv5 = 0, npv7 = 0, npv40 = 0;
  const rows = [];
  for (let y = 1; y <= 40; y++) {
    const r5  = MACRS_5YR[y - 1] || 0;
    const r15 = MACRS_15YR[y - 1] || 0;
    const r39 = MACRS_39YR_M1[y - 1] || 0;

    const base = r2(depBasis * r39);
    // Apply MACRS ONLY to (1 - bonus) remaining basis!
    const d5  = y === 1 ? r2(b5 * bonus + b5 * (1 - bonus) * r5)   : r2(b5 * (1 - bonus) * r5);
    const d15 = y === 1 ? r2(b15 * bonus + b15 * (1 - bonus) * r15) : r2(b15 * (1 - bonus) * r15);
    const d39 = r2(b39 * r39);
    const cs  = r2(d5 + d15 + d39);
    const delta  = r2(cs - base);
    const shield = r2(delta * taxRate);
    const pv     = r2(shield / Math.pow(1 + discRate, y));

    sumBase40 = r2(sumBase40 + base);
    sumCs40   = r2(sumCs40 + cs);
    if (y <= 5) { sumDelta5 = r2(sumDelta5 + delta); sumShield5 = r2(sumShield5 + shield); npv5 = r2(npv5 + pv); }
    if (y <= 7) npv7 = r2(npv7 + pv);
    npv40 = r2(npv40 + pv);
    rows.push({ y, base, d5, d15, d39, cs, delta, shield, pv });
  }
  return { depBasis, b5, b15, b39, rows, sumBase40, sumCs40, conservationDiff: r2(sumCs40 - sumBase40), sumDelta5, sumShield5, npv5, npv7, npv40 };
}

// 3. Form 3115 (DCN 7) IRC §481(a) Look-Back Catch-Up (2024 Acq @ 60% Bonus -> Study in Year 3 / 2026)
export function evalForm3115(sched60, taxRate = 0.37) {
  const priorClaimed = r2(sched60.rows[0].base + sched60.rows[1].base);
  const allowableCs  = r2(sched60.rows[0].cs + sched60.rows[1].cs);
  const sec481a = r2(priorClaimed - allowableCs); // Negative = immediate Year-3 deduction!
  const yr3Regular = sched60.rows[2].cs;
  const yr3TotalDeduction = r2(Math.abs(sec481a) + yr3Regular);
  return {
    priorClaimed, allowableCs, sec481a, yr3Regular, yr3TotalDeduction,
    catchupTaxSaved: r2(Math.abs(sec481a) * taxRate),
    yr3TotalTaxSaved: r2(yr3TotalDeduction * taxRate),
  };
}

// 4. Year-7 Exit §1245 Ordinary (37%) vs §1250 Unrecaptured (25%) Recapture Preview
export function evalYear7Exit(sched100, { purchase = 4_500_000, salePrice = 5_500_000, ordRate = 0.37, cap1250 = 0.25, ltcgRate = 0.20, discRate = 0.07 }) {
  const cumBase = r2(sched100.rows.slice(0, 7).reduce((s, r) => s + r.base, 0));
  const cum5    = r2(sched100.rows.slice(0, 7).reduce((s, r) => s + r.d5, 0));
  const cum15   = r2(sched100.rows.slice(0, 7).reduce((s, r) => s + r.d15, 0));
  const cum39   = r2(sched100.rows.slice(0, 7).reduce((s, r) => s + r.d39, 0));

  // IRC §1250(a)/(b): 15-yr accelerated/bonus depreciation IN EXCESS of 15-yr HY SL (6.5/15 yrs) is ordinary 37%!
  const sl15Equiv = r2(sched100.b15 * (6.5 / 15));
  const excess15OverSl = r2(cum15 - sl15Equiv);
  const ordRecapTax = r2((cum5 + excess15OverSl) * ordRate);
  const unrecap1250TaxCs = r2((cum39 + sl15Equiv) * cap1250);
  const ltcgTax = r2((salePrice - purchase) * ltcgRate);
  const totalExitTaxCs = r2(ordRecapTax + unrecap1250TaxCs + ltcgTax);
  const totalExitTaxBase = r2(r2(cumBase * cap1250) + ltcgTax);
  const extraExitTax = r2(totalExitTaxCs - totalExitTaxBase);
  const pvExtraExitTax = r2(extraExitTax / Math.pow(1 + discRate, 7));
  return {
    cumBase, cum5, cum15, sl15Equiv, excess15OverSl, cum39,
    ordRecapTax, unrecap1250TaxCs, ltcgTax, totalExitTaxCs, totalExitTaxBase, extraExitTax,
    pvShields7: sched100.npv7, pvExtraExitTax, net7YrNpvBenefit: r2(sched100.npv7 - pvExtraExitTax),
  };
}

const cs100 = runCostSeg({ bonus: 1.00 });
const cs60  = runCostSeg({ bonus: 0.60 });
const cs40  = runCostSeg({ bonus: 0.40 });
const f3115 = evalForm3115(cs60);
const exit7 = evalYear7Exit(cs100, {});

console.log('BONUS_COMPARISON:', [
  { bonus: '100%', yr1Cs: usd(cs100.rows[0].cs), yr1Shield: usd(cs100.rows[0].shield), npv5: usd(cs100.npv5), npv40: usd(cs100.npv40), conserv: usd(cs100.conservationDiff) },
  { bonus: '60%',  yr1Cs: usd(cs60.rows[0].cs),  yr1Shield: usd(cs60.rows[0].shield),  npv5: usd(cs60.npv5),  npv40: usd(cs60.npv40),  conserv: usd(cs60.conservationDiff) },
  { bonus: '40%',  yr1Cs: usd(cs40.rows[0].cs),  yr1Shield: usd(cs40.rows[0].shield),  npv5: usd(cs40.npv5),  npv40: usd(cs40.npv40),  conserv: usd(cs40.conservationDiff) },
]);
console.log('FORM_3115_DCN7:', { prior2yr: usd(f3115.priorClaimed), allow2yr: usd(f3115.allowableCs), sec481a: usd(f3115.sec481a), yr3Total: usd(f3115.yr3TotalDeduction), yr3TaxSaved: usd(f3115.yr3TotalTaxSaved) });
console.log('YEAR_7_EXIT:', { csTax: usd(exit7.totalExitTaxCs), baseTax: usd(exit7.totalExitTaxBase), extraTax: usd(exit7.extraExitTax), pvShields7: usd(exit7.pvShields7), pvExtraTax: usd(exit7.pvExtraExitTax), netNpvGain: usd(exit7.net7YrNpvBenefit) });
```

## 4. Verified 2026 Cost Segregation MACRS Schedule, Bonus NPV, Form 3115 & Year-7 Recapture Tie-Out

**Year 1–5 Depreciation & Incremental `7%` NPV Tax Shield Comparison (`$3,600,000` Basis; `18%` 5-Yr / `10%` 15-Yr / `72%` 39-Yr; `37%` Tax Rate):**

| Tax Year | Baseline `39-Yr` SL | **`100%` Bonus CS** (`Delta` / `PV`) | **`60%` Bonus CS** (`Delta` / `PV`) | **`40%` Bonus CS** (`Delta` / `PV`) |
| :---: | ---: | ---: | ---: | ---: |
| **Year 1** | `$88,596.00` | **`$1,071,789.12`** (`+$983,193.12` \| `+$339,982.66` PV) | **`$727,629.12`** (`+$639,033.12` \| `+$220,974.07` PV) | **`$555,549.12`** (`+$466,953.12` \| `+$161,469.77` PV) |
| **Year 2** | `$92,304.00` | `$66,458.88` (`-$25,845.12` \| `-$8,352.42` PV) | `$163,082.88` (`+$70,778.88` \| `+$22,873.78` PV) | `$211,394.88` (`+$119,090.88` \| `+$38,486.88` PV) |
| **Year 3** | `$92,304.00` | `$66,458.88` (`-$25,845.12` \| `-$7,806.00` PV) | `$128,537.28` (`+$36,233.28` \| `+$10,943.54` PV) | `$159,576.48` (`+$67,272.48` \| `+$20,318.32` PV) |
| **Year 4** | `$92,304.00` | `$66,458.88` (`-$25,845.12` \| `-$7,295.33` PV) | `$107,406.72` (`+$15,102.72` \| `+$4,263.07` PV) | `$127,880.64` (`+$35,576.64` \| `+$10,042.26` PV) |
| **Year 5** | `$92,304.00` | `$66,458.88` (`-$25,845.12` \| `-$6,818.07` PV) | `$106,297.92` (`+$13,993.92` \| `+$3,691.66` PV) | `$126,217.44` (`+$33,913.44` \| `+$8,946.53` PV) |
| **5-Yr Total** | **`$457,812.00`** | **`$1,337,624.64`** (`+$879,812.64` \| **`$309,710.84` NPV**) | **`$1,232,953.92`** (`+$775,141.92` \| **`$262,746.12` NPV**) | **`$1,180,618.56`** (`+$722,806.56` \| **`$239,263.76` NPV**) |
| **40-Yr Total** | **`$3,600,000.00`** | **`$3,600,000.00`** (`$0.00` diff \| **`$222,044.73` NPV**) | **`$3,600,000.00`** (`$0.00` diff \| **`$195,161.92` NPV**) | **`$3,600,000.00`** (`$0.00` diff \| **`$181,720.53` NPV**) |

**Form 3115 (`DCN 7`) Prior-Year Catch-Up & Year-7 Taxable Exit (`$5,500,000` Sale) Recapture Reconciliation:**

| Analysis Module & Line Item | Statutory Treatment / Calculation | **Exact Verified Amount** | **Tax Impact / NPV Proof** |
| :--- | :--- | ---: | ---: |
| **Form 3115: Prior Claimed (2024–2025)** | `39-Yr` SL on `$3,600,000` (`$88,596 + $92,304`) | `$180,900.00` | Already deducted on 2024–25 returns |
| **Form 3115: Allowable CS (2024–2025 @ `60%`)** | `$727,629.12` (Yr 1) + `$163,082.88` (Yr 2) | `$890,712.00` | Recomputed under engineering study |
| **Form 3115: IRC `§481(a)` Catch-Up (`DCN 7`)** | `$180,900.00 - $890,712.00` (**100% in 2026!**) | **`-$709,812.00`** | **`$262,630.44`** catch-up tax saved |
| **Form 3115: Total 2026 (Yr 3) Deduction** | `$709,812.00` catch-up + `$128,537.28` Yr-3 CS | **`$838,349.28`** | **`$310,189.23`** total 2026 cash tax saved |
| **Yr-7 Exit (`100%` Bonus): Ordinary Recapture** | `$648,000` `§1245` + `$204,000` 15-yr excess over SL | **`$852,000.00`** | **`$315,240.00`** tax (`@ 37%` ordinary) |
| **Yr-7 Exit (`100%` Bonus): Unrecaptured `§1250`** | `$462,542.40` 39-yr + `$156,000.00` 15-yr SL equiv. | **`$618,542.40`** | **`$154,635.60`** tax (`@ 25%` cap) |
| **Yr-7 Exit: Total Exit Tax (CS vs. Baseline)** | CS `$669,875.60` vs. Base `$360,605.00` (incl. `$200K` LTCG) | **`+$309,270.60`** extra exit tax | **`$192,598.19`** PV of extra exit tax (`@ 7%`) |
| **Yr-7 Exit: Net After-Tax NPV Wealth Gain** | `7-Yr` Shield PV `$297,383.66` - Exit Tax PV `$192,598.19` | **`+$104,785.47`** | **Positive net wealth gain even w/o `§1031`!** |

> *Disclaimer: Technical educational and preparation reference for real estate cost segregation MACRS schedules (IRS Pub. 946 Tables A-1 & A-7a), `IRC §168(k)` bonus depreciation (`OBBBA` P.L. 119-21 & IRS Notice `2026-11`), Form 3115 (`DCN 7`) `IRC §481(a)` catch-up adjustments, and `IRC §1245` / `§1250` depreciation recapture modeling only—not CPA, tax attorney, qualified engineering cost segregation study, or real estate investment advice. Confirm passive activity loss (`IRC §469`), Real Estate Professional Status (`REPS`), Excess Business Loss (`§461(l)`), Net Investment Income Tax (`3.8%` NIIT), state bonus-depreciation non-conformity add-backs, and IRS `Pub. 5653` engineering documentation standards with a qualified tax advisor before filing.*

*Author disclosure: I maintain the browser-local real estate cost segregation, MACRS 5/7/15/39-year bonus NPV, Form 3115 `§481(a)` catch-up, and `§1245`/`§1250` recapture workbench [CostSegSheet](https://costseg.hanzilla.co), its zero-dependency MIT open-source Node.js CLI companion [irs-cost-segregation-macrs-form3115-cli](https://github.com/hanzili/irs-cost-segregation-macrs-form3115-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these IRS Pub. 946 depreciation schedules, `100%`/`60%`/`40%` bonus NPV comparisons, Form 3115 look-backs, and Year-7 exit recapture proofs entirely client-side.*
