---
title: 'Post-Money YC SAFE Stacking & Iterative Option Pool Shuffle Math: Exact Fixed-Point Formulas & Worked Series A Cap Table'
published: true
tags: [nodejs, startups, finance, algorithms]
description: 'Exact fixed-point formulas and damped Node.js solver for stacked YC Post-Money SAFEs, accrued-interest convertible notes, pre-money vs. post-money Series A Option Pool Shuffle math, and YC pro-rata side letters.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/10-yc-post-money-safe-iterative-option-pool-shuffle-math.md'
---

Modeling a Series A with **two stacked YC Post-Money SAFEs**, an **interest-bearing bridge convertible note**, and a **10% post-closing unallocated option pool** triggers Excel circular-reference errors because of **algebraic coupling**. Three unknowns depend simultaneously on one another:
1. The **Series A share price** (`p`),
2. **Total converting SAFE/Note shares** (`S`), and
3. The **option pool top-up shares** (`U`) needed to hit an exact post-closing unallocated ESOP fraction (`τ`).

Below is the exact coupled fixed-point system, damped relaxation convergence method, runnable Node.js solver, and a verified Series A cap table quantifying **Pre-Money Option Pool Shuffle** vs. **Post-Money Pool** dilution.

## 1. Exact Coupled Fixed-Point Equations `(p, S, U)`

Let `E = F + O_issued + O_unalloc` denote pre-existing fully diluted shares, `V_pre` pre-money valuation, `I_new` new Series A cash, and `τ = targetPostPoolPct / 100`.

### Equation 1: Conversion Denominators & Accrued Balances

- **YC 2018+ Post-Money SAFE:** `Company Capitalization` equals `safeCap = E + S` (includes all converting SAFEs/notes; excludes Series A new shares and pool top-up).
- **Pre-Money SAFE / Convertible Note:** Cap denominator equals `preCap = E + U_pre` (`U_pre = U` under pre-money shuffle, `0` under post-money pool). Accrued note balance is `A = P * (1 + r * m/12)` (simple) or `P * (1 + r)^(m/12)` (compound).

Each instrument converts at its lowest eligible price:

```text
c_i = min( p,  p * (1 - d_i),  cap_i / denom_i )
S   = sum_i( A_i / c_i )
```

### Equation 2 & 3: Share Price, Lead Shares & Option Pool Top-Up

```text
p          = V_pre / (E + S + U_pre)        // U_pre = U (pre_money) or 0 (post_money)
L          = I_new / p
totalPost  = (E + S + L - O_unalloc) / (1 - τ)
U          = max(0, τ * totalPost - O_unalloc)
```

Under **`pre_money`**, `U` lowers `p`, increasing `L` so the Series A lead locks in `I_new / (V_pre + I_new) = 20.00%` while **pre-Series-A holders absorb 100% of the pool top-up**.

### Damped Relaxation (`α = 0.55`) & YC Pro-Rata Side Letters

Plain fixed-point iteration can oscillate when discount notes sit atop large post-money SAFEs. Damped updates **`x_{k+1} = 0.45 * x_k + 0.55 * F(x_k)`** across `(p, S, U)` converge monotonically to relative error `< 1e-10`. For SAFE holders with a **YC Pro-Rata Side Letter**, allocation sizes off pre-round ownership:

```text
proRataUsd_i = I_new * (shares_i / (E + S))
```

## 2. Runnable Node.js Fixed-Point Cap Table Solver

```javascript
// node --input-type=module
function accrued(i) {
  if (i.type !== 'convertible_note') return i.investment;
  const r = (i.rate || 0) / 100, y = (i.months || 0) / 12;
  return i.compound ? i.investment * Math.pow(1 + r, y) : i.investment * (1 + r * y);
}

export function solveSeriesA(cfg) {
  const E = cfg.founders + cfg.issued + cfg.unalloc;
  const tau = cfg.targetPoolPct / 100, isPre = cfg.shuffle === 'pre_money';
  let p = cfg.preMoney / E, S = 0, U = 0, iter = 0;

  for (let k = 1; k <= 300; k += 1) {
    iter = k;
    const safeCap = E + S, preCap = E + (isPre ? U : 0);
    let nextS = 0;
    for (const inst of cfg.instruments) {
      const discP = inst.disc ? p * (1 - inst.disc / 100) : Infinity;
      const capP = inst.cap ? inst.cap / (inst.type === 'post_money_safe' ? safeCap : preCap) : Infinity;
      nextS += accrued(inst) / Math.min(p, discP, capP);
    }
    const nextP = cfg.preMoney / (E + nextS + (isPre ? U : 0));
    const L = cfg.newCash / nextP;
    const nextU = Math.max(0, tau * ((E + nextS + L - cfg.unalloc) / (1 - tau)) - cfg.unalloc);
    const err = Math.max(Math.abs(nextP - p) / p, Math.abs(nextS - S) / (nextS + E), Math.abs(nextU - U) / (nextU + E));
    p = 0.45 * p + 0.55 * nextP;
    S = 0.45 * S + 0.55 * nextS;
    U = 0.45 * U + 0.55 * nextU;
    if (err < 1e-10) break;
  }

  const safeCap = E + S, L = cfg.newCash / p, totalPost = safeCap + U + L;
  return {
    shuffle: cfg.shuffle, iter, sharePrice: +p.toFixed(4), postVal: +(totalPost * p).toFixed(2),
    poolTopUp: Math.round(U), leadShares: Math.round(L), totalPost: Math.round(totalPost),
    founderPct: +((cfg.founders / totalPost) * 100).toFixed(2),
    leadPct: +((L / totalPost) * 100).toFixed(2),
    unallocPct: +(((cfg.unalloc + U) / totalPost) * 100).toFixed(2),
  };
}

const deal = {
  founders: 9_000_000, issued: 400_000, unalloc: 600_000,
  preMoney: 24_000_000, newCash: 6_000_000, targetPoolPct: 10,
  instruments: [
    { type: 'post_money_safe', investment: 800_000, cap: 8_000_000, disc: 0 },
    { type: 'post_money_safe', investment: 1_500_000, cap: 15_000_000, disc: 20 },
    { type: 'convertible_note', investment: 500_000, cap: 30_000_000, disc: 20, rate: 6, months: 12 },
  ],
};
console.log(solveSeriesA({ ...deal, shuffle: 'pre_money' }));
console.log(solveSeriesA({ ...deal, shuffle: 'post_money' }));
```

## 3. Verified Worked Series A Cap Table (`$24M` Pre / `$6M` New / 10% ESOP)

Stack: Founders `9,000,000` (Maya `5M`, Devon `4M`) + Issued ESOP `400K` + Unallocated ESOP `600K` (`E = 10M`); Pre-Seed SAFE `$800K @ $8M` cap (pro-rata); Seed SAFE `$1.5M @ $15M` cap / 20% disc (pro-rata); Bridge Note `$500K @ 6%` simple for 12 mo (**`$530,000` accrued**), `$30M` cap / 20% disc.

Under **`pre_money`** shuffle, the solver converges in **`42` iterations** to **`$1.6951/sh`** (`$1.695116`, `safeCapShares = 12,988,536`):

| Stakeholder | Conv. / Issue Price | Shares | Pre-Round % | Post-Money % | Implied Value |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Maya Lin (CEO) + Devon Patel (CTO) | — | 9,000,000 | 90.00% | **50.85%** | `$15,256,040` |
| Issued Employee Options | — | 400,000 | 4.00% | **2.26%** | `$678,046` |
| Unallocated Pool (`600K` + `1,169,791` top-up) | — | 1,769,791 | 6.00% | **10.00%** | `$3,000,000` |
| Pre-Seed SAFE (`$800K @ $8M` Cap) | `$0.6159` (Cap) | 1,298,854 | — | **7.34%** | `$2,201,707` |
| Seed SAFE (`$1.5M @ $15M` Cap) | `$1.1549` (Cap) | 1,298,854 | — | **7.34%** | `$2,201,707` |
| Bridge Note (`$530K` accrued @ 20% Disc) | `$1.3561` (Disc) | 390,829 | — | **2.21%** | `$662,500` |
| Series A Lead (`$6.0M`) | `$1.6951` (Priced) | 3,539,582 | — | **20.00%** | `$6,000,000` |
| **Total Fully Diluted** | — | **17,697,909** | **100.00%** | **100.00%** | **`$30,000,000`** |

Key invariants verified: both post-money SAFEs lock exact **`10.00%` pre-Series-A** (`1,298,854 / 12,988,536`) and receive **`$600,000`** each in pro-rata rights (`$1,200,000` combined); the Bridge Note switches to its 20% discount (`$530K / 0.80 = $662,500` exact).

## 4. Pre-Money Shuffle vs. Post-Money Pool Impact

| Metric | Pre-Money Shuffle | Post-Money Pool | Delta |
| :--- | ---: | ---: | ---: |
| **Series A Share Price** | `$1.6951` | **`$1.8538`** | **`+$0.1586/sh` (`+9.36%`)** |
| **Pool Top-Up / Total Post Shares** | `+1,169,791` / `17,697,909` | `+1,131,490` / `17,314,902` | `-383,007` shares |
| **Implied Post-Money Valuation** | `$30,000,000` | `$32,097,500` | `+$2,097,500` |
| **Founder Total Ownership** | **`50.85%`** | **`51.98%`** | **`+1.12%` saved** |
| **Series A Lead Ownership** | **`20.00%`** | `18.69%` | `-1.31%` shared dilution |

Before wire closing, counsel rounds share price to 4–5 decimals and truncates shares downward (`Math.floor`) to avoid fractional issuance—and remember that `1x`/participating liquidation preferences compound this ownership delta at exit.

> *Disclaimer: Quantitative engineering reference for startup equity modeling—not legal, tax, or investment advice. Verify exact `Company Capitalization` definitions, shadow preferred terms, and closing schedules with startup corporate counsel.*

*Author disclosure: I maintain the zero-dependency MIT CLI [yc-safe-captable-cli](https://github.com/hanzili/yc-safe-captable-cli) and browser-local cap table & waterfall engine [CapSheet](https://capsheet.hanzilla.co) running this exact fixed-point solver client-side.*
