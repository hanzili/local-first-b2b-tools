---
title: 'Engineering a 2026 IRC §409A Valuation Engine in JavaScript: AICPA OPM Backsolve Breakpoints, Finnerty/Chaffe/Longstaff DLOM, Form 709 DLOC×DLOM & 5×5 Sensitivity Math'
published: true
tags: [nodejs, finance, startup, valuation]
description: 'Deterministic 2026 IRC §409A private-company equity valuation engine in JavaScript: AICPA Practice Aid OPM Backsolve Black-Scholes Breakpoint Waterfall (Non-Participating vs Participating 1x Preferred), binary-search convergence to exact preferred issue price (<$0.0001), Quantitative Put-Option DLOM comparison (Chaffe 1993, Finnerty 2012, Longstaff 1995), Form 709 Multiplicative 1-(1-DLOC)(1-DLOM) vs naive additive error trap, PWERM + Market Comps + OPM weighted blend, and 5x5 Volatility x Term sensitivity grid.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/58-2026-irc-409a-opm-backsolve-black-scholes-breakpoints-finnerty-chaffe-dlom-dloc-math.md'
---

**DIY startup 409A spreadsheets** fail Big-4 ASC 718 cheap-stock audits and expose employees to **IRC §409A's `20%` federal penalty tax plus immediate income inclusion** across five recurring engineering failures: equating a Series A headline post-money valuation (`10M shares × $2.50 = $25.0M`) to enterprise equity value instead of running an **AICPA Practice Aid Option Pricing Method (OPM) Backsolve** through Black-Scholes breakpoints; mismodeling **Participating vs. Non-Participating `1x` Liquidation Preferences**—missing a **`-48.69%`** common-share FMV swing (`$0.5315` vs. `$1.0358`); applying **Longstaff (1995)** lookback-put DLOM blindly to `65%`-volatility startups (where the raw equation explodes past **`126.19%`**!) instead of **Finnerty (2012) Average-Strike Put (`26.81%`)** or **Chaffe (1993) (`34.34%`)**; stacking **DLOC and DLOM additively (`15% + 26.81% = 41.81%`)** instead of **IRS Form 709 / Rev. Rul. 59-60's multiplicative formula (`1 - (1 - DLOC)(1 - DLOM) = 37.79%`)**—overstating discounts by **`402 bps`**; and mistakenly applying DLOC a second time to an OPM Backsolve that is already on a minority-interest basis. Running 409A valuation engines locally keeps cap tables, financing term sheets, ARR projections, and M&A exit probabilities private.

## 1. AICPA OPM Backsolve Black-Scholes Breakpoints & Participating vs. Non-Participating Preferred

Under the **AICPA Accounting and Valuation Guide (*Valuation of Privately-Held-Company Equity Securities Issued as Compensation*)**, each equity class is modeled as a portfolio of European call options on total firm equity value `V` expiring at expected liquidity horizon `T`, with strike prices set at the **waterfall breakpoints** where payout percentages change.

Consider a Series A startup with **`8,000,000` Common shares** (`80%`) and **`2,000,000` Series A Preferred shares** (`20%`) recently issued at **`$2.5000/share`** (`$5,000,000` `1x` liquidation preference; `$25,000,000` headline post-money valuation), evaluated at `T = 3.00` years, risk-free rate `r = 4.25%` (3-Year US Treasury), and peer equity volatility `σ = 65.00%`:

```text
AICPA OPM Black-Scholes Breakpoint Waterfall & Backsolve Equations
  Black-Scholes Call C(V, K, T, r, σ) = V * N(d1) - K * exp(-r*T) * N(d2)
    d1 = (ln(V/K) + (r + 0.5*σ^2)*T) / (σ * sqrt(T))   |   d2 = d1 - σ * sqrt(T)

  Case A: Non-Participating 1x Preferred (2 Breakpoints: BP1 = $5,000,000, BP2 = $5M / 0.20 = $25,000,000)
    Tranche 1 ($0   -> $5M)  = C(V, 0)   - C(V, $5M)   -> 100% Series A Pref |   0% Common
    Tranche 2 ($5M  -> $25M) = C(V, $5M) - C(V, $25M)  ->   0% Series A Pref | 100% Common (catch-up)
    Tranche 3 (> $25M)       = C(V, $25M)              ->  20% Series A Pref |  80% Common (conversion!)
    Val_Pref(V)   = T1 + 0.20 * T3                     |  Val_Common(V) = T2 + 0.80 * T3
    Conservation  : Val_Pref(V) + Val_Common(V) === V  ($0.00 exact identity!)

  Case B: Participating 1x Preferred — Uncapped (1 Breakpoint: BP1 = $5,000,000)
    Tranche 1 ($0 -> $5M)    = C(V, 0) - C(V, $5M)     -> 100% Series A Pref |   0% Common
    Tranche 2 (> $5M)        = C(V, $5M)               ->  20% Series A Pref |  80% Common (double-dip!)
    Val_Pref(V)   = T1 + 0.20 * T2                     |  Val_Common(V) = 0.80 * T2

  Binary-Search Backsolve Objective:
    Find V* such that |Val_Pref(V*) / N_Pref - $2.5000| < $0.0001  (80 bisection steps -> < 1e-15!)
```

- **Why Headline Post-Money Overstates Implied Equity Value by `34.72%`–`56.76%`:** Because Series A Preferred carries downside liquidation protection (`$5.0M` senior claim) plus full upside optionality, binary-search convergence solves **Non-Participating `V* = $16,320,844.77`** (yielding exact **`$2.5000/sh`** preferred and **`$1.4151/sh`** marketable common before DLOM). Switching the exact same `$2.50` round to **Uncapped Participating `1x` Preferred** strips away the common catch-up tranche (`$5M`–`$25M`), slashing implied equity to **`V* = $10,809,293.96`** and marketable common to **`$0.7262/sh`** (`$0.5315/sh` post-DLOM vs. `$1.0358/sh` Non-Participating!).

```text
2026 IRC §409A Valuation & Discount Reconciliation Pipeline
 ├─ 1. Backsolve OPM: Bisect V* until Val_Pref(V*)/N_Pref === $2.5000 (<1e-15 err; $0.00 conservation)
 ├─ 2. Put-Opt DLOM:  Benchmark Finnerty (2012) vs Chaffe (1993) vs Longstaff (1995) upper bound
 ├─ 3. Form 709 Disc: Apply DLOM only to minority OPM/PWERM; apply 1-(1-DLOC)(1-DLOM) to controlling Comps
 └─ 4. Audit Grid:    Weight 50% OPM / 30% PWERM / 20% Comps -> Emit 5x5 Volatility x Term matrix
```

## 2. Put-Option DLOM (`Chaffe`, `Finnerty`, `Longstaff`), Form 709 Multiplicative `DLOC×DLOM` & Method Blending

- **Quantitative Put-Option DLOM Comparison:** Because private common stock cannot be sold until an exit event at `T`, analysts quantify illiquidity using normalized (`S = K = 1, q = 0`) option-pricing formulas:

```text
Quantitative Put-Option DLOM Models & IRS Form 709 Multiplicative Discount Formula
  Chaffe (1993) Protective Put    : DLOM = exp(-r*T) * N(-d2) - N(-d1)
  Finnerty (2012) Avg-Strike Put  : v*sqrt(T) = sqrt( ln( (2*(exp(σ^2*T) - σ^2*T - 1)) / (σ^4*T^2) ) )
                                    DLOM = 2 * N( v*sqrt(T) / 2 ) - 1
  Longstaff (1995) Lookback Bound : DLOM = (2 + 0.5*σ^2*T)*N(0.5*σ*sqrt(T))
                                           + (σ*sqrt(T)/sqrt(2*π))*exp(-σ^2*T/8) - 1  // Breaks >100% at high σ*sqrt(T)!

  IRS Form 709 / Rev. Rul. 59-60 Combined Discount (Controlling -> Minority Non-Marketable):
    CORRECT Multiplicative : Combined = 1 - (1 - DLOC) * (1 - DLOM)   // 15% & 26.81% -> 37.79%
    WRONG Naive Additive   : Combined = DLOC + DLOM                   // 15% + 26.81% -> 41.81% (+402 bps error!)
```

- **Why Finnerty (2012) Beats Longstaff (1995) for High-Volatility Startups:** At moderate volatility (`σ = 40%, T = 2.0y`), Finnerty gives **`13.14%`**, Chaffe gives **`17.52%`**, and Longstaff gives **`53.73%`**. At Series A startup volatility (`σ = 65%, T = 3.0y`), **Finnerty (2012)** stays disciplined at **`26.81%`** (and **Chaffe** at **`34.34%`**), whereas **Longstaff (1995)**—which assumes an impossible investor with perfect market-timing foresight—explodes to **`126.19%`** (capped at `100.00%`, implying worthless equity!).
- **Blending OPM Backsolve (`50%`) + PWERM (`30%`) + Guideline Market Comps (`20%`):**
  - **OPM Backsolve (`50%`):** Already minority-marketable (`DLOC = 0%`) -> `$1.4151 × (1 - 26.81%) = ` **`$1.0358/sh`**.
  - **PWERM (`30%`):** Four weighted exit scenarios (`15%` IPO `$120M`, `35%` M&A `$40M`, `30%` Acqui-Hire `$10M`, `20%` Liquidation `$3M`) yield `$3.3875/sh` expected future common payoff -> discounted `3.0` years at `18.00%` cost of equity = `$2.0617/sh` PV -> less `26.81%` Finnerty DLOM = **`$1.5090/sh`**.
  - **Guideline Market Comps (`20%`):** `$3.20M` ARR × `6.5x` peer median EV/ARR + `$2.20M` cash = **`$23.00M` Controlling Equity Value** -> routed through the Non-Part OPM waterfall = `$2.1121/sh` controlling marketable common -> reduced by **Form 709 Multiplicative `DLOC 15% × DLOM 26.81% = 37.79%`** -> **`$1.3140/sh`** (naive additive `41.81%` would understate this leg to `$1.2291/sh`!).
  - **Final Concluded 409A Strike Price:** `0.50 × $1.0358 + 0.30 × $1.5090 + 0.20 × $1.3140 = ` **`$1.2334/sh`** -> **`$1.23/share`**.

## 3. Runnable Node.js 2026 IRC §409A OPM Backsolve, DLOM & Sensitivity Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const usd = (n, dec = 2) => `${n < 0 ? '-' : ''}$${Math.abs(dec === 4 ? r4(n) : r2(n)).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

// 1. Standard Normal CDF (Abramowitz & Stegun 7.1.26, error < 7.5e-8) & Black-Scholes Call
export function normCdf(x) {
  const sign = x < 0 ? -1 : 1;
  const ax = Math.abs(x) / Math.SQRT2;
  const t = 1 / (1 + 0.3275911 * ax);
  const y = 1 - (((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t) * Math.exp(-ax * ax);
  return 0.5 * (1 + sign * y);
}

export function bsCall(S, K, T, r, sigma) {
  if (K <= 0) return S;
  if (S <= 0 || T <= 0) return Math.max(0, S - K);
  const sqT = Math.sqrt(T);
  const d1 = (Math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * sqT);
  const d2 = d1 - sigma * sqT;
  return S * normCdf(d1) - K * Math.exp(-r * T) * normCdf(d2);
}

// Cap Table: 8,000,000 Common + 2,000,000 Series A Preferred @ $2.50/sh ($5M 1x pref, 20% as-converted)
const CAP = { nCommon: 8_000_000, nPref: 2_000_000, prefPrice: 2.50, bp1: 5_000_000, bp2: 25_000_000, prefShare: 0.20, comShare: 0.80 };

// 2. AICPA OPM Breakpoint Waterfall (Non-Participating 1x vs Participating 1x Preferred)
export function opmWaterfall(V, T, r, sigma, participating = false) {
  const c1 = bsCall(V, CAP.bp1, T, r, sigma);
  if (!participating) {
    const c2 = bsCall(V, CAP.bp2, T, r, sigma);
    const t1 = V - c1, t2 = c1 - c2, t3 = c2;
    const valPref = t1 + CAP.prefShare * t3;
    const valCommon = t2 + CAP.comShare * t3;
    return { valPref, valCommon, prefSh: valPref / CAP.nPref, comSh: valCommon / CAP.nCommon, tranches: [t1, t2, t3], conservationDiff: r2(valPref + valCommon - V) };
  }
  const t1 = V - c1, t2 = c1;
  const valPref = t1 + CAP.prefShare * t2;
  const valCommon = CAP.comShare * t2;
  return { valPref, valCommon, prefSh: valPref / CAP.nPref, comSh: valCommon / CAP.nCommon, tranches: [t1, t2], conservationDiff: r2(valPref + valCommon - V) };
}

// 3. Binary-Search OPM Backsolve (Converges well below $0.0001 tolerance)
export function backsolveOpm(targetPrefPrice, T, r, sigma, participating = false) {
  let lo = CAP.bp1 * 0.5, hi = 120_000_000;
  for (let i = 0; i < 80; i++) {
    const mid = 0.5 * (lo + hi);
    if (opmWaterfall(mid, T, r, sigma, participating).prefSh < targetPrefPrice) lo = mid;
    else hi = mid;
  }
  const V = 0.5 * (lo + hi);
  const res = opmWaterfall(V, T, r, sigma, participating);
  return { V, ...res, priceErr: Math.abs(res.prefSh - targetPrefPrice) };
}

// 4. Quantitative Put-Option DLOM Models: Chaffe (1993), Finnerty (2012), Longstaff (1995)
export function dlomChaffe(T, r, sigma) {
  const sqT = Math.sqrt(T);
  const d1 = ((r + 0.5 * sigma * sigma) * T) / (sigma * sqT);
  const d2 = d1 - sigma * sqT;
  return Math.exp(-r * T) * normCdf(-d2) - normCdf(-d1);
}
export function dlomFinnerty(T, sigma) {
  const s2t = sigma * sigma * T;
  const vSqT = Math.log((2 * (Math.exp(s2t) - s2t - 1)) / (s2t * s2t));
  return 2 * normCdf(Math.sqrt(vSqT) / 2) - 1;
}
export function dlomLongstaff(T, sigma) {
  const sSqT = sigma * Math.sqrt(T);
  const raw = (2 + (sigma * sigma * T) / 2) * normCdf(sSqT / 2) + (sSqT / Math.sqrt(2 * Math.PI)) * Math.exp(-(sigma * sigma * T) / 8) - 1;
  return { raw, capped: Math.min(1, raw) };
}

const T = 3.0, r = 0.0425, sigma = 0.65, DLOC = 0.15;
const nonPart = backsolveOpm(CAP.prefPrice, T, r, sigma, false);
const part = backsolveOpm(CAP.prefPrice, T, r, sigma, true);
const chaffeBase = dlomChaffe(T, r, sigma), finnertyBase = dlomFinnerty(T, sigma), longstaffBase = dlomLongstaff(T, sigma);
const finnertyMod = dlomFinnerty(2.0, 0.40), chaffeMod = dlomChaffe(2.0, r, 0.40), longstaffMod = dlomLongstaff(2.0, 0.40);

// 5. Form 709 Multiplicative DLOC x DLOM vs Naive Additive Trap + 3-Method 409A Blend
const multCombined = 1 - (1 - DLOC) * (1 - finnertyBase);
const naiveAdditive = DLOC + finnertyBase;

const opmNonMktSh = nonPart.comSh * (1 - finnertyBase);
const pwermScenarios = [
  { prob: 0.15, exitVal: 120_000_000 },
  { prob: 0.35, exitVal: 40_000_000 },
  { prob: 0.30, exitVal: 10_000_000 },
  { prob: 0.20, exitVal: 3_000_000 },
];
const pwermExpFutureSh = pwermScenarios.reduce((s, sc) => {
  const comPayoff = sc.exitVal >= CAP.bp2 ? sc.exitVal * CAP.comShare : Math.max(0, sc.exitVal - CAP.bp1);
  return s + sc.prob * (comPayoff / CAP.nCommon);
}, 0);
const pwermPvSh = pwermExpFutureSh / Math.pow(1.18, T);
const pwermNonMktSh = pwermPvSh * (1 - finnertyBase);

const compsOpm = opmWaterfall(23_000_000, T, r, sigma, false);
const compsNonMktSh = compsOpm.comSh * (1 - multCombined);
const compsBugAdditiveSh = compsOpm.comSh * (1 - naiveAdditive);
const blended409aSh = 0.50 * opmNonMktSh + 0.30 * pwermNonMktSh + 0.20 * compsNonMktSh;

// 6. 5x5 Volatility x Term Sensitivity Grid (Non-Part OPM + Finnerty DLOM)
const vols = [0.45, 0.55, 0.65, 0.75, 0.85], terms = [1.0, 2.0, 3.0, 4.0, 5.0];
const grid = vols.map((v) => ({
  sigma: pct(v),
  cells: terms.map((t) => usd(backsolveOpm(CAP.prefPrice, t, r, v, false).comSh * (1 - dlomFinnerty(t, v)))),
}));

console.log('OPM_NON_PART:', { V: usd(nonPart.V), prefSh: usd(nonPart.prefSh, 4), comSh: usd(nonPart.comSh, 4), tranches: nonPart.tranches.map((x) => usd(x)), err: nonPart.priceErr.toExponential(2), conservation: usd(nonPart.conservationDiff), postDlom: usd(opmNonMktSh, 4) });
console.log('OPM_PART:', { V: usd(part.V), prefSh: usd(part.prefSh, 4), comSh: usd(part.comSh, 4), tranches: part.tranches.map((x) => usd(x)), err: part.priceErr.toExponential(2), conservation: usd(part.conservationDiff), postDlom: usd(part.comSh * (1 - finnertyBase), 4) });
console.log('DLOM_MODELS:', { base65_3y: { finnerty: pct(finnertyBase), chaffe: pct(chaffeBase), longstaffRaw: pct(longstaffBase.raw), longstaffCap: pct(longstaffBase.capped) }, mod40_2y: { finnerty: pct(finnertyMod), chaffe: pct(chaffeMod), longstaff: pct(longstaffMod.raw) } });
console.log('FORM709_BLEND:', { multDisc: pct(multCombined), addBugDisc: pct(naiveAdditive), overstateBps: Math.round((naiveAdditive - multCombined) * 10000), opm50: usd(opmNonMktSh, 4), pwerm30: usd(pwermNonMktSh, 4), comps20Mult: usd(compsNonMktSh, 4), compsBugAdd: usd(compsBugAdditiveSh, 4), blendedExact: usd(blended409aSh, 4), blendedFinal: usd(blended409aSh, 2) });
console.log('GRID_5X5:', grid);
```

## 4. Verified 2026 IRC §409A OPM Backsolve, DLOM/DLOC Blend & `5×5` Sensitivity Tie-Out

**AICPA OPM Backsolve Comparison (`$2.5000` Series A Issue Price; `T = 3.0y`, `r = 4.25%`, `σ = 65.00%`):**

| Liquidation Preference Structure | Implied Total Equity `V*` | Breakpoint Tranche Values (`$0.00` Conservation) | Solved Pref/Sh (`Err`) | Marketable Common/Sh | **Post-Finnerty (`26.81%`) 409A FMV** |
| :--- | ---: | :--- | :---: | ---: | ---: |
| **Non-Participating `1x` Pref** | **`$16,320,844.77`** | `T1: $3,882,905.29` \| `T2: $6,852,465.93` \| `T3: $5,585,473.56` | **`$2.5000`** (`0.00e+0`) | `$1.4151` | **`$1.0358` (`$1.04`)** |
| **Participating `1x` (Uncapped)** | **`$10,809,293.96`** | `T1: $3,547,676.51` \| `T2: $7,261,617.46` (`$0.00` diff) | **`$2.5000`** (`4.44e-16`) | `$0.7262` | **`$0.5315` (`$0.53`)** |

**Quantitative Put-Option DLOM Models, Form 709 Multiplicative `DLOC×DLOM` & Final Weighted 409A Blend:**

| Valuation Leg / Discount Model | Basis & Parameters | **Applied Discount** | Indicated Common/Sh | Weight | **Weighted Contribution / Audit Note** |
| :--- | :--- | :---: | ---: | :---: | :--- |
| **Finnerty (2012) Avg-Strike Put** | `σ = 65%, T = 3.0y` (`σ=40%, 2y`: `13.14%`) | **`26.81%`** | — | — | AICPA-preferred realistic DLOM (no timing bias) |
| **Chaffe (1993) Protective Put** | `σ = 65%, T = 3.0y` (`σ=40%, 2y`: `17.52%`) | **`34.34%`** | — | — | `+753 bps` deeper than Finnerty |
| **Longstaff (1995) Lookback Bound** | `σ = 65%, T = 3.0y` (`σ=40%, 2y`: `53.73%`) | **`126.19%` -> `100%`** | — | — | Breaks down at high `σ*sqrt(T)` (upper bound only!) |
| **Leg 1: OPM Backsolve (Non-Part)** | Minority Marketable (`$1.4151/sh`; `DLOC 0%`) | `26.81%` (DLOM only) | **`$1.0358`** | `50%` | **`$0.5179`** (No double-counting DLOC!) |
| **Leg 2: PWERM (4 Exit Scenarios)** | `$3.3875` Exp. Future -> `$2.0617` PV (`18%` WACC) | `26.81%` (DLOM only) | **`$1.5090`** | `30%` | **`$0.4527`** (`15%` IPO / `35%` M&A / `30%` Acq / `20%` Liq) |
| **Leg 3: Market Comps (`$23.0M` Eq.)** | Controlling (`$2.1121/sh`); `15%` DLOC × `26.81%` DLOM | **`37.79%` (Mult.)** | **`$1.3140`** | `20%` | **`$0.2628`** *(Additive `41.81%` bug = `$1.2291`, `+402 bps` err!)* |
| **Final Blended 409A FMV/Share** | `0.50*$1.0358 + 0.30*$1.5090 + 0.20*$1.3140` | — | **`$1.2334`** | **`100%`** | **Concluded 409A Strike = `$1.23/share` (`49.3%` of Pref)** |

**`5 × 5` Volatility (`σ`) × Liquidity Horizon (`T`) Sensitivity Grid (Non-Participating OPM Backsolve + Finnerty DLOM):**

| Equity Volatility (`σ`) | `T = 1.0 yr` | `T = 2.0 yrs` | **`T = 3.0 yrs` (Base)** | `T = 4.0 yrs` | `T = 5.0 yrs` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`σ = 45.00%`** | `$1.31` | `$1.21` | `$1.19` | `$1.20` | `$1.20` |
| **`σ = 55.00%`** | `$1.12` | `$1.08` | `$1.09` | `$1.10` | `$1.10` |
| **`σ = 65.00%` (Base)** | `$1.02` | `$1.02` | **`$1.04`** | `$1.04` | `$1.04` |
| **`σ = 75.00%`** | `$0.97` | `$0.99` | `$1.00` | `$1.00` | `$0.98` |
| **`σ = 85.00%`** | `$0.94` | `$0.97` | `$0.97` | `$0.95` | `$0.92` |

> *Disclaimer: Technical educational and preparation reference for IRC §409A private-company equity valuation math, AICPA Practice Aid OPM Backsolve Black-Scholes waterfalls, Chaffe/Finnerty/Longstaff put-option DLOMs, IRS Form 709 multiplicative `DLOC × DLOM` rules, and PWERM/Market Comps weighting only—not independent ASA/CFA/AICPA ABV valuation report, IRC §409A safe-harbor presumption-of-reasonableness opinion, tax, or legal advice. To obtain the IRC §409A safe-harbor burden-of-proof presumption, engage a qualified independent third-party valuation provider before granting stock options.*

*Author disclosure: I maintain the browser-local IRC §409A OPM Backsolve, Finnerty/Chaffe/Longstaff DLOM, and PWERM valuation workbench [Valuation409ASheet](https://val409a.hanzilla.co), its zero-dependency MIT Node.js CLI companion [irc409a-opm-backsolve-dlom-cli](https://github.com/hanzili/irc409a-opm-backsolve-dlom-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these Black-Scholes breakpoint waterfalls, binary-search backsolves, multiplicative Form 709 `DLOC × DLOM` checks, weighted 409A blends, and `5×5` sensitivity grids entirely client-side.*
