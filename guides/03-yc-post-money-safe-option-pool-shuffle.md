---
title: 'Solving Stacked YC Post-Money SAFEs & the Series A Option Pool Shuffle in Pure TypeScript (With Fixed-Point Iteration)'
published: true
tags: [typescript, startups, finance, algorithms]
description: 'Why stacked YC post-money SAFEs and a Series A post-money option pool top-up create a circular equation—and how to solve the exact cap table math in pure TypeScript with fixed-point iteration.'
---

Founders love raising on Y Combinator's post-money SAFE because the headline math sounds trivial: *"Raise $1M on a $10M post-money cap, sell 10%."*

Then the company raises a second uncapped SAFE with a 20% discount, and signs a Series A term sheet for $4M on a $20M pre-money valuation **including a 10% unallocated post-money option pool**. Suddenly, nobody's spreadsheet agrees on the Series A share price—and the founders lose six extra percentage points of ownership.

Excel models break here because of **algebraic coupling**. In a priced round with stacked SAFEs and an option pool top-up (the "Option Pool Shuffle"), the Series A share price depends on SAFE conversion shares and the new option pool, while discount SAFEs and the pool top-up both depend on the Series A share price.

Let's unpack the exact YC Post-Money SAFE mechanics and build a zero-dependency TypeScript fixed-point solver that converges to machine precision in under 10 iterations.

## How Post-Money SAFEs Convert (YC 2018+ Standard)

The **YC Post-Money SAFE** defines `Company Capitalization` inside the contract as:

```text
Company Capitalization (for SAFE Cap Price):
  = Founder & Common Shares
  + Issued & Unallocated Pre-Round Option Pool
  + ALL Converting SAFEs & Convertible Notes
  (EXCLUDES Series A New Money Shares AND Series A Option Pool Top-Up)
```

Three consequences follow immediately:
1. **Cap SAFEs do not dilute each other's pre-Series-A ownership.** A $1M SAFE at a $10M post-money cap owns `10.00%` right before the Series A money and pool increase land.
2. **All SAFE dilution lands exclusively on existing common holders** (founders and early employees).
3. **The Series A Option Pool Shuffle is carved out of the pre-money valuation**, diluting pre-Series-A holders rather than the new lead investor.

## Why Closed-Form Math Breaks on Mixed Stacks

If *every* SAFE converts strictly on its post-money cap, total pre-Series-A SAFE ownership is closed-form: `S = sum(investment_i / cap_i)` and `safeShares = existingShares * S / (1 - S)`.

That breaks as soon as you add:
1. **A Discount SAFE (or Cap + Discount SAFE)**: Conversion price is `min(capPrice, roundPrice * (1 - discount))`, coupling SAFE shares directly to `roundPrice`.
2. **A Target Post-Money Option Pool (`targetPostPoolPct`)**: Increasing the pool lowers `roundPrice`, which increases Series A investor shares, which increases `totalPostMoneyShares`, requiring an even larger pool.

```text
   ┌────────────────────────────────────────────────────────┐
   ▼                                                        │
Guess roundPrice ──► Solve SAFE shares (min cap/discount)   │
                           │                                │
                           ▼                                │
                  Solve Option Pool Top-Up (target post %)  │
                           │                                │
                           ▼                                │
                  roundPrice = preMoney / (existing +       │
                               safes + poolTopUp)           │
                           └───────── Repeat until |Δp| < 1e-10
```

For any economically valid round (`S + targetPostPoolPct + seriesAOwnership < 1`), this mapping is a contraction and **fixed-point iteration** converges monotonically.

## Fixed-Point Cap Table Solver in TypeScript

```typescript
export interface PostMoneySafe {
  id: string;
  investment: number;
  postMoneyCap?: number;
  discountPct?: number; // e.g. 0.20 for 20% discount
}

export interface SeriesARoundInput {
  founderShares: number;
  existingPoolIssued: number;
  existingPoolUnallocated: number;
  safes: PostMoneySafe[];
  preMoneyValuation: number;
  newMoney: number;
  targetPostPoolPct: number; // e.g. 0.10 for 10% unallocated post-closing
}

export interface SafeConversionResult {
  id: string;
  investment: number;
  conversionPrice: number;
  shares: number;
  basis: 'cap' | 'discount';
  postRoundOwnershipPct: number;
}

export interface CapTableSolution {
  roundPrice: number;
  seriesAShares: number;
  poolTopUpShares: number;
  totalPostMoneyShares: number;
  founderOwnershipPct: number;
  seriesAOwnershipPct: number;
  unallocatedPoolPct: number;
  safeConversions: SafeConversionResult[];
  iterations: number;
}

export function solvePricedRound(input: SeriesARoundInput): CapTableSolution {
  const preSafeExisting =
    input.founderShares + input.existingPoolIssued + input.existingPoolUnallocated;
  const seriesAOwnership = input.newMoney / (input.preMoneyValuation + input.newMoney);

  let roundPrice = input.preMoneyValuation / preSafeExisting;
  let safeSharesList: { safe: PostMoneySafe; shares: number; price: number; basis: 'cap' | 'discount' }[] = [];
  let poolTopUp = 0;
  let iterations = 0;

  for (let iter = 1; iter <= 200; iter++) {
    iterations = iter;

    // 1. Inner fixed-point for coupled SAFE shares under YC Post-Money definition
    let totalSafeShares = safeSharesList.reduce((s, r) => s + r.shares, 0);
    for (let k = 0; k < 50; k++) {
      const companyCapShares = preSafeExisting + totalSafeShares;
      let nextTotalSafe = 0;
      safeSharesList = input.safes.map((safe) => {
        const capPrice = safe.postMoneyCap ? safe.postMoneyCap / companyCapShares : Infinity;
        const discPrice = safe.discountPct ? roundPrice * (1 - safe.discountPct) : Infinity;
        const basis: 'cap' | 'discount' = capPrice <= discPrice ? 'cap' : 'discount';
        const price = Math.min(capPrice, discPrice);
        if (!Number.isFinite(price) || price <= 0) throw new Error(`Invalid SAFE ${safe.id}`);
        const shares = safe.investment / price;
        nextTotalSafe += shares;
        return { safe, shares, price, basis };
      });
      if (Math.abs(nextTotalSafe - totalSafeShares) < 1e-6) {
        totalSafeShares = nextTotalSafe;
        break;
      }
      totalSafeShares = nextTotalSafe;
    }

    // 2. Option Pool Shuffle: solve pool top-up so unallocated / postTotal = targetPostPoolPct
    const nonPoolPreShares = input.founderShares + input.existingPoolIssued + totalSafeShares;
    const remainingPct = 1 - seriesAOwnership - input.targetPostPoolPct;
    if (remainingPct <= 0) throw new Error('Series A % + target option pool % >= 100%.');

    const desiredUnallocated = (nonPoolPreShares / remainingPct) * input.targetPostPoolPct;
    poolTopUp = Math.max(0, desiredUnallocated - input.existingPoolUnallocated);

    // 3. Recompute Series A share price from pre-money denominator
    const nextRoundPrice = input.preMoneyValuation / (preSafeExisting + totalSafeShares + poolTopUp);
    if (Math.abs(nextRoundPrice - roundPrice) < 1e-10) {
      roundPrice = nextRoundPrice;
      break;
    }
    roundPrice = nextRoundPrice;
  }

  const seriesAShares = input.newMoney / roundPrice;
  const totalPostShares =
    preSafeExisting + safeSharesList.reduce((s, r) => s + r.shares, 0) + poolTopUp + seriesAShares;

  return {
    roundPrice,
    seriesAShares: Math.round(seriesAShares),
    poolTopUpShares: Math.round(poolTopUp),
    totalPostMoneyShares: Math.round(totalPostShares),
    founderOwnershipPct: (input.founderShares / totalPostShares) * 100,
    seriesAOwnershipPct: (seriesAShares / totalPostShares) * 100,
    unallocatedPoolPct: ((input.existingPoolUnallocated + poolTopUp) / totalPostShares) * 100,
    safeConversions: safeSharesList.map((r) => ({
      id: r.safe.id,
      investment: r.safe.investment,
      conversionPrice: r.price,
      shares: Math.round(r.shares),
      basis: r.basis,
      postRoundOwnershipPct: (r.shares / totalPostShares) * 100,
    })),
    iterations,
  };
}
```

## Verified Worked Example: The Dilution Shock in Numbers

Consider a realistic seed-to-Series A stack:
- **Founders**: `9,000,000` shares; **Pre-Round Pool**: `600,000` issued + `400,000` unallocated (`10,000,000` total)
- **SAFE 1**: `$1,000,000` at `$10,000,000` post-money cap
- **SAFE 2**: `$500,000` uncapped with `20%` discount
- **Series A**: `$4,000,000` on `$20,000,000` pre-money (`$24,000,000` post-money → `16.67%`), with a **10.00% post-closing unallocated option pool**

Running `solvePricedRound()` converges in **8 iterations** to **`$1.5783/share`**:

| Stakeholder | Shares | Issue / Conversion Price | Post-Series A Ownership |
| :--- | ---: | ---: | ---: |
| Founders (Common) | 9,000,000 | — | **59.19%** |
| Early Employees (Issued Options) | 600,000 | — | 3.95% |
| SAFE 1 (`$1M @ $10M` Post Cap) | 1,155,110 | `$0.8657` (cap) | 7.60% |
| SAFE 2 (`$500K @ 20%` Discount) | 395,991 | `$1.2627` (discount) | 2.60% |
| Unallocated Option Pool (`400K` + `1,120,605` top-up) | 1,520,605 | — | **10.00%** |
| Series A Lead (`$4M`) | 2,534,341 | `$1.5783` | **16.67%** |
| **Total Fully Diluted** | **15,206,047** | — | **100.00%** |

Compare that against the exact same round **without** the 10% pool top-up (`targetPostPoolPct = 0`): Series A would price at **`$1.7375/share`**, SAFE 1 would land cleanly at **`8.33%`**, and founders would keep **`65.16%`** instead of **`59.19%`**. That 10% post-money option pool top-up shifted nearly **6 full percentage points** straight off the pre-Series-A table.

## Closing-Doc Rounding Note

In formal Delaware closing schedules, counsel rounds share prices to 4 or 5 decimal places and truncates share counts downward (`Math.floor`) so no investor receives fractional shares exceeding their wire. Run one final pass with `Math.floor(investment / round4(price))` before wiring funds.

*Author disclosure: I maintain the open-source MIT CLI [yc-safe-captable-cli](https://github.com/hanzili/yc-safe-captable-cli) for scripted SAFE/Series A modeling and [CapSheet](https://capsheet.hanzilla.co), a browser-local YC post-money SAFE and waterfall calculator running this solver client-side.*
