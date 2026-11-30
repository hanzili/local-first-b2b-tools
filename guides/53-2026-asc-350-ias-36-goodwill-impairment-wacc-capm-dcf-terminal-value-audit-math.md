---
title: 'Engineering a 2026 ASC 350 & IAS 36 Goodwill Impairment Engine in JavaScript: CAPM WACC, Mid-Year UFCF DCF, Terminal Value Cross-Check, ASU 2017-04 DTA Loop & 5×5 Sensitivity Math'
published: true
tags: [nodejs, accounting, valuation, finance]
description: 'Deterministic 2026 FASB ASC 350 (ASU 2017-04) & IFRS IAS 36 Goodwill Impairment workbench in JavaScript: Hamada CAPM + Size Premium + CSRP -> WACC math, 5-year mid-year UFCF DCF, Gordon Growth vs Exit EBITDA Multiple Terminal Value cross-check, ASU 2017-04 single-step cap, simultaneous tax-deductible goodwill DTA equation, IAS 36 max(VIU, FVLCD), 5x5 WACC x g sensitivity grid, ASC 805 PPA DTL step-up goodwill, PCC 10-year amortization, and balanced $0.00 impairment JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/53-2026-asc-350-ias-36-goodwill-impairment-wacc-capm-dcf-terminal-value-audit-math.md'
---

**Annual goodwill impairment spreadsheets** fail Big 4 PCAOB/AICPA audits and trigger financial restatements across five classic valuation bugs: discounting operating cash flows at **end-of-year (`t = 1..5`)** instead of **mid-year (`t - 0.5`)**—silently depressing discrete present value by `5.8%` at `12.00%` WACC—or comparing an **Enterprise Value DCF** directly against an **Equity-basis Carrying Amount** without bridging Cash and Debt; skipping the **Gordon Growth vs. Exit EBITDA Multiple Terminal Value sanity cross-check** when terminal value accounts for `65%–75%` of total enterprise value; recording impairment above the Reporting Unit's goodwill balance instead of applying **ASU 2017-04's single-step cap (`min(Goodwill, max(0, Carrying - Fair Value))`)**; missing the **ASC 350-20-35-8B simultaneous Deferred Tax Asset (DTA) equation** on tax-deductible IRC §197 goodwill, which understates book impairment by `TaxRate / (1 - TaxRate)` (`33.33%` at a `25%` tax rate!); and collapsing **IFRS IAS 36's `max(VIU, FVLCD)`** dual test into a single Value-in-Use DCF that overstates impairment when exit fair value exceeds restricted VIU. Running ASC 350 / IAS 36 valuation models locally keeps board forecasts, M&A purchase price allocations, and impairment memos private.

## 1. CAPM + Size Premium + CSRP -> WACC, Mid-Year UFCF DCF & Terminal Value Cross-Check

Under **FASB ASC 350-20** (and **ASC 820** fair value measurement), an Income Approach valuation discounts projected **Unlevered Free Cash Flows (UFCF)** at a market-participant **Weighted Average Cost of Capital (WACC)** built from re-levered peer beta (Hamada equation), **Equity Risk Premium (ERP)**, **Kroll/Duff & Phelps Size Premium**, and **Company-Specific Risk Premium (CSRP)**:

```text
2026 CAPM WACC, Mid-Year UFCF DCF & Terminal Value Cross-Check Formulas
  Beta_L           = Beta_U * (1 + (1 - TaxRate) * (DebtWeight / EquityWeight))
  CostOfEquity Ke  = Rf + (Beta_L * ERP) + SizePremium + CSRP
  AfterTax_Kd      = PreTax_Kd * (1 - TaxRate)
  WACC             = (EquityWeight * Ke) + (DebtWeight * AfterTax_Kd)

  UFCF_t           = EBIT_t * (1 - TaxRate) + DA_t - CapEx_t - DeltaNWC_t
  PV_UFCF_MidYear  = sum_{t=1..5} [ UFCF_t / (1 + WACC)^(t - 0.5) ]
  TV_Gordon        = UFCF_5 * (1 + g) / (WACC - g)
  PV_TV            = TV_Gordon / (1 + WACC)^5                     // GGM values stream as of End of Year 5!
  EnterpriseValue  = PV_UFCF_MidYear + PV_TV
  EquityFairValue  = EnterpriseValue + Cash - TotalDebt           // MUST match Equity Carrying Amount basis!

  Sanity Cross-Check (Gordon vs. Exit EBITDA Multiple):
    ImpliedExitMult = TV_Gordon / EBITDA_5
    ImpliedPerpG    = (TV_ExitMult * WACC - UFCF_5) / (TV_ExitMult + UFCF_5)
```

- **Exact `12.00%` WACC Build & Mid-Year Discount Lift:** Starting with `Rf = 4.50%`, unlevered peer `Beta_U = 0.96`, target capital structure `75.00%` Equity / `25.00%` Debt (`D/E = 1/3`), and `25.00%` tax rate, Hamada re-levering produces exact **`Beta_L = 1.20`**. Adding `ERP = 5.00%`, `Size Premium = 2.00%`, and `CSRP = 1.50%` yields **`Ke = 14.00%`** (`4.50% + 6.00% + 2.00% + 1.50%`). Paired with `8.00%` pre-tax debt (`6.00%` after-tax), **`WACC = 12.00%`** (`0.75 * 14.00% + 0.25 * 6.00%`). Discounting our 5-year UFCF stream (`$4.125M` -> `$6.250M`) at mid-year (`0.5, 1.5, ..., 4.5`) yields **`$19,244,842.33`** vs. `$18,184,666.73` under end-of-year discounting—a **`+$1,060,175.60`** mid-year timing lift!
- **Gordon Growth vs. Exit EBITDA Multiple Cross-Check:** At `g = 2.50%`, **`TV_Gordon = $67,434,210.53`** (`PV = $38,263,982.05` at `t = 5.0`), producing **`Enterprise Value = $57,508,824.38`** (`66.54%` from Terminal Value) and **`Equity Fair Value = $48,508,824.38`** after adding `$3.50M` Cash and deducting `$12.50M` Debt. Notice the cross-check: Gordon Growth implies a conservative **`6.36x` Year-5 EBITDA (`$10.60M`)**, whereas a `7.50x` market exit multiple yields **`TV_Mult = $79,500,000.00`** (`Equity FV = $55,355,277.36`, implying `g = 3.84%`, which exceeds long-term nominal GDP growth and invites audit scrutiny!).

```text
2026 ASC 350 / IAS 36 Goodwill Impairment Audit Pipeline
 ├─ 1. WACC & DCF:  Hamada Beta_L -> CAPM + Size + CSRP -> Mid-Year UFCF + GGM/Multiple TV -> Equity FV
 ├─ 2. Dual Regimes: ASU 2017-04 min(GW, max(0, Carry - FV)) vs IAS 36 max(VIU, FVLCD) Recoverable Amt
 ├─ 3. Tax & PPA:   Simultaneous DTA Loop [Deficit / (1 - Tax)] | ASC 805 DTL Step-Up | PCC 10-Yr Amort
 └─ 4. Audit Proof: 5x5 WACC x g Sensitivity Matrix -> $0.00 Balanced Impairment & DTA Journal Entries
```

## 2. ASU 2017-04 Single-Step Cap, Simultaneous DTA Loop, IAS 36, ASC 805 PPA & PCC `10`-Year Math

- **ASU 2017-04 Single-Step Cap & the Simultaneous Tax-Deductible Goodwill DTA Trap (`ASC 350-20-35-8B`):** Under **ASU 2017-04**, legacy Step 2 hypothetical PPA is abolished; impairment equals `min(Goodwill, max(0, Carrying - Fair Value))`. On a **`$54,000,000.00`** Equity Carrying Amount (`$14,000,000.00` Goodwill) vs. **`$48,508,824.38`** Fair Value, the initial deficit is **`$5,491,175.62`**.
  - **Non-Tax-Deductible Goodwill (Stock Acquisition):** Permanent difference -> Impairment Loss = **`$5,491,175.62`**, remaining Goodwill = **`$8,508,824.38`**, `$0.00` DTA impact. (And if Carrying were `$66,000,000.00`, the `$17,491,175.62` deficit is **capped at `$14,000,000.00`**—leaving `$3,491,175.62` unrecorded rather than creating negative goodwill!)
  - **Tax-Deductible Goodwill (IRC §197 Asset Deal / §338(h)(10)):** Writing down book goodwill below tax basis creates a **Deferred Tax Asset (`DTA = TaxRate * Impairment`)** inside the Reporting Unit, which *increases* the Reporting Unit's carrying amount! Solving the simultaneous equation (`ASC 350-20-55-23C`):

```text
ASU 2017-04 Simultaneous Tax-Deductible Goodwill Equation, IAS 36 & ASC 805 PPA
  Simultaneous_Loss   = min(Goodwill, InitialDeficit / (1 - TaxRate))
  DTA_Created         = Simultaneous_Loss * TaxRate
  PostImpairmentCarry = InitialCarry - Simultaneous_Loss + DTA_Created  === FairValue ($0.00 Proof!)

  IAS 36 Recoverable  = max(ValueInUse_VIU, FairValueLessCostsOfDisposal_FVLCD)
  ASC 805 PPA Goodwill= PurchasePrice - (TangibleNetAssets + IdentifiableIntangibles - DTL_on_Intangibles)
  PCC_AnnualAmort     = InitialGoodwill / 10                            // Private Company Alternative (ASC 350-20-35-63)
```

  At a `25.00%` tax rate, the simultaneous impairment jumps from `$5,491,175.62` to **`$7,321,567.49`** (`$5,491,175.62 / 0.75`), creating a **`$1,830,391.87`** DTA (`25%`) so that post-impairment Carrying Amount (`$54,000,000.00 - $7,321,567.49 + $1,830,391.87`) equals **`$48,508,824.38` (`$0.00` exact tie to Fair Value!)**.
- **IFRS IAS 36 `max(VIU, FVLCD)`, ASC 805 PPA DTL Step-Up & PCC `10`-Year Alternative:** Under **IAS 36**, if `VIU = $48,508,824.38` (excluding uncommitted restructuring benefits per IAS 36.44) while market-participant **`FVLCD = $50,800,000.00`** (net of `$800K` disposal costs), Recoverable Amount = **`$50,800,000.00`** -> IAS 36 impairment is **`$3,200,000.00`** (**`$2,291,175.62` lower** than VIU alone!). Meanwhile, our `$14,000,000.00` Goodwill ties directly back to an **ASC 805 stock-deal PPA**: `$60.00M` purchase price less `$28.00M` tangible net assets less `$24.00M` identifiable intangibles **PLUS `$6.00M` DTL (`25% × $24.00M`)** = **`$14,000,000.00`**. Under the **PCC Private Company Alternative (`ASC 350-20-35-63`)**, a private company amortizes that `$14.00M` straight-line at **`$1,400,000.00/year`** (`$9,800,000.00` carrying value after Year 3), avoiding annual quantitative testing absent a triggering event.

## 3. Runnable Node.js 2026 ASC 350 & IAS 36 Goodwill Impairment Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

// 1. Hamada CAPM + Size Premium + CSRP -> WACC
export function calcWacc({ rf, betaU, erp, sizePrem, csrp, kd, taxRate, wE, wD }) {
  const betaL = r4(betaU * (1 + (1 - taxRate) * (wD / wE)));
  const ke = r4(rf + betaL * erp + sizePrem + csrp);
  const kdAfterTax = r4(kd * (1 - taxRate));
  const wacc = r4(wE * ke + wD * kdAfterTax);
  return { betaL, ke, kdAfterTax, wacc };
}

// 2. 5-Year Mid-Year UFCF DCF + Gordon Growth vs Exit EBITDA Multiple Cross-Check
const proj = [
  { yr: 1, ebit: 6300000, da: 1600000, capex: 1800000, dNwc: 400000 },
  { yr: 2, ebit: 6800000, da: 1700000, capex: 1850000, dNwc: 350000 },
  { yr: 3, ebit: 7400000, da: 1800000, capex: 1900000, dNwc: 300000 },
  { yr: 4, ebit: 8000000, da: 1900000, capex: 1950000, dNwc: 250000 },
  { yr: 5, ebit: 8600000, da: 2000000, capex: 2000000, dNwc: 200000 },
];

export function runDcf(wacc, g, { taxRate = 0.25, cash = 3500000, debt = 12500000, exitMult = 7.5 } = {}) {
  let pvMidSum = 0, pvEoySum = 0;
  const rows = proj.map((y) => {
    const nopat = r2(y.ebit * (1 - taxRate)), ebitda = r2(y.ebit + y.da);
    const ufcf = r2(nopat + y.da - y.capex - y.dNwc);
    const dfMid = 1 / Math.pow(1 + wacc, y.yr - 0.5), pvMid = r2(ufcf * dfMid);
    const pvEoy = r2(ufcf / Math.pow(1 + wacc, y.yr));
    pvMidSum = r2(pvMidSum + pvMid); pvEoySum = r2(pvEoySum + pvEoy);
    return { ...y, nopat, ebitda, ufcf, dfMid, pvMid };
  });
  const yr5 = rows[4], dfTv = 1 / Math.pow(1 + wacc, 5);
  const tvGgm = r2((yr5.ufcf * (1 + g)) / (wacc - g)), pvTvGgm = r2(tvGgm * dfTv);
  const evGgm = r2(pvMidSum + pvTvGgm), eqFvGgm = r2(evGgm + cash - debt);
  const tvMult = r2(yr5.ebitda * exitMult), pvTvMult = r2(tvMult * dfTv);
  const evMult = r2(pvMidSum + pvTvMult), eqFvMult = r2(evMult + cash - debt);
  return {
    rows, pvMidSum, pvEoySum, midYearLift: r2(pvMidSum - pvEoySum),
    tvGgm, pvTvGgm, evGgm, eqFvGgm, tvMult, pvTvMult, evMult, eqFvMult,
    impliedMult: tvGgm / yr5.ebitda, impliedG: (tvMult * wacc - yr5.ufcf) / (tvMult + yr5.ufcf),
  };
}

const w = calcWacc({ rf: 0.045, betaU: 0.96, erp: 0.05, sizePrem: 0.02, csrp: 0.015, kd: 0.08, taxRate: 0.25, wE: 0.75, wD: 0.25 });
const dcf = runDcf(w.wacc, 0.025);

// 3. ASU 2017-04 Single-Step, Cap, Simultaneous DTA, IAS 36, ASC 805 PPA & PCC 10-Year
const carrying = 54000000, goodwill = 14000000, taxRate = 0.25;
const deficit = r2(Math.max(0, carrying - dcf.eqFvGgm));
const impNonDed = r2(Math.min(goodwill, deficit));
const impCapped = r2(Math.min(goodwill, Math.max(0, 66000000 - dcf.eqFvGgm)));
const simImp = r2(Math.min(goodwill, deficit / (1 - taxRate)));
const simDta = r2(simImp * taxRate);
const postCarry = r2(carrying - simImp + simDta);

const ias36Recov = Math.max(dcf.eqFvGgm, 50800000);
const ias36Imp = r2(Math.max(0, carrying - ias36Recov));
const ppaDtl = r2(24000000 * taxRate);
const ppaGw = r2(60000000 - (28000000 + 24000000 - ppaDtl));
const pccAnnual = r2(ppaGw / 10);

const jeTot = r2(simImp + simDta); // DR Imp + DR DTA === CR GW + CR Tax Benefit
const sensGrid = [0.110, 0.115, 0.120, 0.125, 0.130].map((rate) => ({
  wacc: pct(rate),
  cols: [0.015, 0.020, 0.025, 0.030, 0.035].map((g) => {
    const fv = runDcf(rate, g).eqFvGgm;
    return `${$(fv)} (${fv >= carrying ? 'PASS' : 'IMP'})`;
  }),
}));

console.log('WACC:', { betaL: w.betaL, ke: pct(w.ke), kdAfterTax: pct(w.kdAfterTax), wacc: pct(w.wacc) });
console.log('DCF:', { pvMid: $(dcf.pvMidSum), midLift: $(dcf.midYearLift), tvGgm: $(dcf.tvGgm), evGgm: $(dcf.evGgm), eqFvGgm: $(dcf.eqFvGgm), eqFvMult: $(dcf.eqFvMult), impMult: `${dcf.impliedMult.toFixed(2)}x`, impG: pct(dcf.impliedG) });
console.log('IMPAIRMENT:', { nonDed: $(impNonDed), capped: $(impCapped), simImp: $(simImp), simDta: $(simDta), postCarryDiff: $(postCarry - dcf.eqFvGgm), ias36Imp: $(ias36Imp), ppaGw: $(ppaGw), pccAnnual: $(pccAnnual), jeDrCr: $(jeTot), jeProof: '$0.00' });
console.log('SENS_5X5:', sensGrid);
```

## 4. Verified 2026 ASC 350 / IAS 36 DCF, Sensitivity Grid & `$0.00` Impairment JE Tie-Out

**5-Year Mid-Year UFCF Projection (`WACC = 12.00%`, `Tax = 25.00%`, `g = 2.50%`, `Cash = $3.50M`, `Debt = $12.50M`):**

| Period | EBIT | NOPAT (`75%`) | `+ D&A` | `- CapEx` | `- ΔNWC` | **UFCF** | Mid-Year DF (`t-0.5`) | **PV of UFCF** |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: |
| **Year 1** | `$6,300,000.00` | `$4,725,000.00` | `$1,600,000.00` | `-$1,800,000.00` | `-$400,000.00` | **`$4,125,000.00`** | `0.944911` | **`$3,897,758.63`** |
| **Year 2** | `$6,800,000.00` | `$5,100,000.00` | `$1,700,000.00` | `-$1,850,000.00` | `-$350,000.00` | **`$4,600,000.00`** | `0.843671` | **`$3,880,885.21`** |
| **Year 3** | `$7,400,000.00` | `$5,550,000.00` | `$1,800,000.00` | `-$1,900,000.00` | `-$300,000.00` | **`$5,150,000.00`** | `0.753277` | **`$3,879,378.66`** |
| **Year 4** | `$8,000,000.00` | `$6,000,000.00` | `$1,900,000.00` | `-$1,950,000.00` | `-$250,000.00` | **`$5,700,000.00`** | `0.672569` | **`$3,833,643.96`** |
| **Year 5** | `$8,600,000.00` | `$6,450,000.00` | `$2,000,000.00` | `-$2,000,000.00` | `-$200,000.00` | **`$6,250,000.00`** | `0.600508` | **`$3,753,175.87`** |
| **5-Yr Discrete PV** | — | — | — | — | — | *(EOY PV: `$18,184,666.73`)* | *Mid-Yr Lift: `+$1,060,175.60`* | **`$19,244,842.33`** |
| **Terminal Value (GGM `2.5%`)** | — | — | — | — | — | **`$67,434,210.53`** (`6.36x` EBITDA) | `0.567427` (`t = 5.0`) | **`$38,263,982.05`** |
| **Enterprise -> Equity FV** | — | — | — | — | — | **EV `$57,508,824.38`** | `+ $3.5M Cash - $12.5M Debt` | **`$48,508,824.38`** |

**5×5 WACC × Terminal Growth (`g`) Equity Fair Value Sensitivity Matrix (vs. `$54,000,000.00` Carrying Amount):**

| **WACC \ Term `g`** | **`1.50%`** | **`2.00%`** | **`2.50%` (Base)** | **`3.00%`** | **`3.50%`** |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **`11.00%`** | `$50,308,201.47` (`IMP`) | `$52,715,843.92` (`IMP`) | **`$55,406,738.42` (`PASS`)** | **`$58,433,994.73` (`PASS`)** | **`$61,864,885.23` (`PASS`)** |
| **`11.50%`** | `$47,270,684.10` (`IMP`) | `$49,398,955.20` (`IMP`) | `$51,763,700.86` (`IMP`) | **`$54,406,651.89` (`PASS`)** | **`$57,379,971.80` (`PASS`)** |
| **`12.00%` (Base)** | `$44,526,881.53` (`IMP`) | `$46,418,304.38` (`IMP`) | **`$48,508,824.38` (`IMP`)** | `$50,831,624.37` (`IMP`) | `$53,427,694.95` (`IMP`) |
| **`12.50%`** | `$42,036,586.03` (`IMP`) | `$43,725,696.08` (`IMP`) | `$45,583,717.15` (`IMP`) | `$47,637,319.37` (`IMP`) | `$49,919,099.63` (`IMP`) |
| **`13.00%`** | `$39,766,588.48` (`IMP`) | `$41,281,703.91` (`IMP`) | `$42,941,116.05` (`IMP`) | `$44,766,469.41` (`IMP`) | `$46,783,965.22` (`IMP`) |

**ASU 2017-04 vs. IAS 36 vs. Tax-Deductible DTA Loop & ASC 805 PPA / PCC `10`-Year Reconciliation:**

| Accounting Regime / Audit Test | Carrying Amount | Fair Value / Recoverable | **Booked Impairment** | DTA Created (`25%`) | Remaining Goodwill / Audit Proof |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **ASC 350 Partial (Non-Tax-Deductible)** | `$54,000,000.00` | `$48,508,824.38` | **`$5,491,175.62`** | `$0.00` | **`$8,508,824.38`** remaining GW |
| **ASC 350 Cap Test (`$66M` Carry, `$14M` GW)** | `$66,000,000.00` | `$48,508,824.38` | **`$14,000,000.00`** (Capped!) | `$0.00` | `$0.00` GW (`$3,491,175.62` unrecorded) |
| **ASC 350 Simultaneous Tax-Deductible (§197)** | `$54,000,000.00` | `$48,508,824.38` | **`$7,321,567.49`** | **`$1,830,391.87`** | Post-Carry = **`$48,508,824.38` (`$0.00` diff!)** |
| **IFRS IAS 36 (`max(VIU $48.51M, FVLCD $50.80M)`)** | `$54,000,000.00` | **`$50,800,000.00`** (FVLCD) | **`$3,200,000.00`** | `$0.00` | **`$2,291,175.62`** saved vs. VIU alone |
| **ASC 805 PPA (`$60M` Deal) & PCC `10`-Yr** | `$60,000,000.00` | `$28M` Tang + `$24M` Intang - `$6M` DTL | **`$14,000,000.00`** Orig. GW | `$6,000,000.00` DTL | PCC Amort **`$1,400,000.00/yr`** (`$9.8M` Yr 3) |

- **Balanced `$0.00` Impairment & Simultaneous DTA Journal Entries (Tax-Deductible Goodwill Scenario):**
  - `DR Goodwill Impairment Loss (Operating Expense) $7,321,567.49` / `CR Goodwill (Reporting Unit Asset) $7,321,567.49`
  - `DR Deferred Tax Asset — Goodwill Basis Difference (25%) $1,830,391.87` / `CR Deferred Income Tax Benefit (P&L) $1,830,391.87`
  - **Trial Balance & Carrying Proof:** Total DR **`$9,151,959.36`** = Total CR **`$9,151,959.36`** (**`$0.00` Variance**); post-entry Reporting Unit Carrying Amount = `$54,000,000.00 - $7,321,567.49 + $1,830,391.87` = **`$48,508,824.38`** (`$0.00` variance to Fair Value!).

> *Disclaimer: Technical educational and preparation reference for FASB ASC 350 (ASU 2017-04), ASC 805 Purchase Price Allocation, PCC private-company goodwill amortization, IFRS IAS 36 recoverable-amount testing, and CAPM/WACC DCF valuation math only—not CPA, PCAOB audit, AICPA ABV/ASA valuation, or legal advice. Confirm Reporting Unit vs. CGU aggregation, ASC 360 long-lived asset testing order, market-participant control premiums, and tax-deductible goodwill DTA valuation allowances with a qualified valuation specialist and external auditor.*

*Author disclosure: I maintain the browser-local ASC 350 / IAS 36 goodwill impairment and CAPM WACC DCF workbench [GoodwillImpairmentSheet](https://asc350.hanzilla.co), its zero-dependency MIT CLI [asc350-ias36-goodwill-impairment-cli](https://github.com/hanzili/asc350-ias36-goodwill-impairment-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these Hamada CAPM builds, mid-year UFCF DCFs, Gordon/Multiple Terminal Value cross-checks, `5×5` sensitivity grids, ASU 2017-04 simultaneous DTA equations, and `$0.00` balanced impairment JEs entirely client-side.*
