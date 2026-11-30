---
title: 'Engineering a 2026 Dec 31 Gift Tax, P.L. 119-21 $15M Exemption & Form 709 Engine in JavaScript: Gift Splitting, DSUE Portability, 529 Superfunding & §1014 vs §1015 Math'
published: true
tags: [nodejs, tax, finance, estate]
description: 'Deterministic 2026 gift and estate tax engine in JavaScript: Dec 31 $19,000 single / $38,000 gift-splitting annual exclusion, P.L. 119-21 $15,000,000 lifetime unified exemption, Form 709 Schedule A Part 1/Part 2 & Form 706 DSUE portability ordering, 5-year §529 superfunding ($95K/$190K) with recapture math, §1014 Step-Up vs §1015 Carryover Basis breakeven, and Crummey 5-and-5 hanging power timing.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/43-2026-december-31-gift-tax-exclusion-15m-pl119-21-form-709-math.md'
---

**Year-end gift and estate tax spreadsheets** silently miscalculate 2026 transfer taxes across five recurring bugs: forgetting that **IRC §2513 gift splitting** (`$38,000` per donee) forces *both* spouses to file **Form 709** even when net taxable gifts equal `$0.00`; applying the **Form 706 DSUE portability** allowance in the wrong order—missing **Treas. Reg. §25.2505-2(b)**, which consumes ported DSUE *before* the surviving spouse's own **P.L. 119-21 `$15,000,000` Basic Exclusion Amount**; miscalculating **5-year §529 superfunding** (`$95,000` single / `$190,000` split) when contributions exceed the cap or the donor dies mid-window; gifting low-basis stock without testing the **§1014 Step-Up at Death vs. §1015 Carryover Basis** breakeven multiple; and overlooking **Crummey withdrawal notice** timing and the **§2514(e) 5-and-5 lapse cap**. Running gift-tax models locally keeps trust instruments, family net worth, and cost-basis lots private.

## 1. 2026 `$19K/$38K` Annual Exclusion, P.L. 119-21 `$15M` Unified Exemption & Form 709 Math

Under **Rev. Proc. 2025-32** and **P.L. 119-21** (effective January 1, 2026), each U.S. donor receives a **`$19,000`** present-interest annual gift tax exclusion per donee (completed on or before **December 31, 2026**) and a permanent **`$15,000,000`** lifetime unified Basic Exclusion Amount (**BEA**) for estate, gift, and Generation-Skipping Transfer (**GST**) taxes (`$30,000,000` combined for married couples), with excess transfers taxed at **`40%`**.

On **Form 709 Schedule A**, transfers split strictly by skip status before applying the per-donee annual exclusion:

```text
Form 709 Schedule A & Unified Credit Equations (2026)
  SpouseShare(d)     = Split ? Gift(d) / 2 : Gift(d)
  Reportable529(d)   = min(SpouseShare(d), $95,000) / 5 + max(0, SpouseShare(d) - $95,000)
  Schedule A Part 1  = Non-Skip gifts (children, Crummey non-skip trusts)
  Schedule A Part 2  = Direct Skips (grandchildren -> also triggers Schedule D GST allocation)
  TaxableGift(d)     = max(0, Reportable(d) - $19,000)

DSUE Ordering Rule (Treas. Reg. §25.2505-2(b))
  DSUE_Ported        = max(0, $15,000,000 - (Spouse1_TaxableEstate + Spouse1_PriorTaxableGifts))
  DSUE_ConsumedFirst = min(DSUE_Ported, Spouse2_CurrentTaxableGifts)
  BEA_ConsumedNext   = min(Spouse2_AvailBEA, Spouse2_CurrentTaxableGifts - DSUE_ConsumedFirst)
```

For **5-year §529 superfunding** (**IRC §529(c)(2)(B)**), a lump sum up to `5 × $19,000 = $95,000` (`$190,000` split) elects 5-year ratable reporting on Form 709. Two traps apply: (1) any contribution above `$95,000` per spouse cannot be spread and hits Year 1 immediately as a taxable gift; and (2) if the donor dies during Year `k` (`1 <= k <= 5`), the unallocated fraction `(5 - k) / 5` of original principal is pulled back into the donor's gross estate under **§529(c)(4)(C)**, while all post-contribution market growth remains *outside* the estate.

```text
2026 Year-End Gift Tax, Form 709, DSUE & Basis Breakeven Pipeline
 ├─ 1. Form 709 Sch A:  Part 1 (Non-Skip) + Part 2 (Direct Skip/GST) | $19K Single vs $38K Split
 ├─ 2. 529 Superfund:   5-Yr Election ($95K/$190K) | Year-1 Excess Trap | Mid-Window Death Recapture
 ├─ 3. Form 706 DSUE:   Timely Portability Election | DSUE-First Consumption | Second-Death 40% Tax
 └─ 4. Basis & Crummey: §1014 Step-Up vs §1015 Carryover Breakeven | 30-Day Notice & 5-and-5 Lapse
```

## 2. §1014 Step-Up vs. §1015 Carryover Breakeven & Crummey Notice Timing

- **§1014 vs. §1015 Exact Breakeven Multiple:** Gifting an appreciated asset with current fair market value `V0` and basis `B` freezes its estate-tax inclusion at `V0` (saving `40%` estate tax on post-gift growth `FV - V0` for estates above `$15M/$30M`), but forfeits the **§1014 Step-Up in Basis** at death, forcing heirs to pay combined capital gains tax `r_cg` (federal LTCG + `3.8%` NIIT + state) on the *entire* cumulative gain `FV - B` under **§1015**:

```text
Net-to-Heirs Comparison (Taxable Estate at Marginal Rate r_est = 40%)
  Net_Hold  = FV * (1 - r_est)                            // Estate pays 40% on FV; heir gets §1014 step-up ($0 CG)
  Net_Gift  = FV - r_est * V0 - r_cg * (FV - B)           // Exemption usage costs r_est * V0; heir pays §1015 CG
  GiftAdv   = Net_Gift - Net_Hold = r_est * (FV - V0) - r_cg * (FV - B)

Exact Breakeven Future Multiple M* = FV* / V0 (where GiftAdv === $0.00, for r_est > r_cg)
  M*        = (r_est - r_cg * (B / V0)) / (r_est - r_cg)
```

  If the donor's estate is below the **`$15M/$30M` P.L. 119-21 exemption** (`r_est = 0%`), `GiftAdv = -r_cg * (FV - B)` is *strictly negative*—gifting low-basis assets destroys wealth purely through lost step-up. Even for a `40%` taxable estate, a `$2,000,000` position with `$200,000` basis (`10%` basis ratio) must grow **`2.3222x`** (`$4,644,444.44`) at `23.8%` federal cap gains, **`3.3143x`** (`$6,628,571.43`) with a `5.0%` state tax (`28.8%`), or **`12.5138x`** (`$25,027,586.21`) in California (`37.1%`) before gifting beats holding to death!
- **Crummey Notice Timing & §2514(e) 5-and-5 Hanging Power:** Transfers to an irrevocable trust (such as an ILIT) qualify for the `$19,000` present-interest exclusion only if beneficiaries hold a genuine, non-illusory withdrawal right (typically `30` days with written notice; per **Rev. Rul. 83-108**, a December gift with a 30-day window crossing into January still counts for the current tax year if notice is promptly delivered). When that withdrawal right lapses, **IRC §2514(e)** shelters only `LapseLimit = max($5,000, 5% × TrustCorpus)` per year—any excess over the 5-and-5 limit becomes a taxable lapse by the beneficiary unless the trust includes a **hanging power** that carries the excess forward until future 5-and-5 room absorbs it.

## 3. Runnable Node.js 2026 Gift Tax, Form 709, DSUE & Basis Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const EXC_2026 = 19000, BEA_2026 = 15000000, RATE_EST = 0.40;

export function computeForm709(gifts, split = false, priorTaxable = 0, dsue = 0) {
  const byDonee = new Map();
  for (const g of gifts) {
    const share = split ? r2(g.amt / 2) : g.amt;
    const max529 = EXC_2026 * 5;
    const spreadBase = g.super529 ? Math.min(share, max529) : 0;
    const reportable = g.super529 ? r2(spreadBase / 5 + Math.max(0, share - max529)) : share;
    const prev = byDonee.get(g.donee) || { donee: g.donee, skip: g.skip, raw: 0, share: 0, reportable: 0, deferred529: 0 };
    prev.raw = r2(prev.raw + g.amt);
    prev.share = r2(prev.share + share);
    prev.reportable = r2(prev.reportable + reportable);
    prev.deferred529 = r2(prev.deferred529 + (g.super529 ? r2(spreadBase * 4 / 5) : 0));
    byDonee.set(g.donee, prev);
  }
  let part1 = 0, part2 = 0, totExcl = 0, totTaxable = 0, gstAlloc = 0;
  const rows = [];
  for (const d of byDonee.values()) {
    const excl = Math.min(d.reportable, EXC_2026);
    const taxable = r2(d.reportable - excl);
    if (d.skip) { part2 = r2(part2 + d.reportable); gstAlloc = r2(gstAlloc + taxable); }
    else part1 = r2(part1 + d.reportable);
    totExcl = r2(totExcl + excl);
    totTaxable = r2(totTaxable + taxable);
    rows.push({ ...d, excl, taxable });
  }
  const dsueUsed = Math.min(dsue, totTaxable);
  const availBea = Math.max(0, r2(BEA_2026 - priorTaxable));
  const beaUsed = Math.min(availBea, r2(totTaxable - dsueUsed));
  return { rows, part1, part2, totRep: r2(part1 + part2), totExcl, totTaxable, gstAlloc, beaRem: r2(availBea - beaUsed) };
}

export function computeDsue(s1Est, s1Prior, s2EstAfterGift, s2Gift) {
  const dsue = Math.max(0, r2(BEA_2026 - (s1Est + s1Prior)));
  const dsueUsed = Math.min(dsue, s2Gift);
  const beaUsed = Math.min(BEA_2026, r2(s2Gift - dsueUsed));
  const remShelterPort = r2((dsue - dsueUsed) + (BEA_2026 - beaUsed));
  const taxWithPort = r2(Math.max(0, s2EstAfterGift - remShelterPort) * RATE_EST);
  const remShelterNoPort = Math.max(0, r2(BEA_2026 - s2Gift));
  const taxNoPort = r2(Math.max(0, s2EstAfterGift - remShelterNoPort) * RATE_EST);
  return { dsue, s2TotalExemp: r2(BEA_2026 + dsue), dsueUsed, beaUsed, remShelterPort, taxWithPort, taxNoPort, savings: r2(taxNoPort - taxWithPort) };
}

export function basisBreakeven(v0, basis, rCg, rEst = RATE_EST) {
  const mult = rEst > rCg ? (rEst - rCg * (basis / v0)) / (rEst - rCg) : Infinity;
  const evalAt = (m) => {
    const fv = r2(v0 * m), netHold = r2(fv * (1 - rEst));
    const cgGift = r2(Math.max(0, fv - basis) * rCg), netGift = r2(fv - v0 * rEst - cgGift);
    return { m, fv: $(fv), netHold: $(netHold), cgGift: $(cgGift), netGift: $(netGift), adv: $(netGift - netHold) };
  };
  return { mult: Number.isFinite(mult) ? `${mult.toFixed(4)}x` : 'NEVER', fvStar: Number.isFinite(mult) ? $(v0 * mult) : 'N/A', at2x: evalAt(2), at4x: evalAt(4) };
}

const gifts = [
  { donee: 'Child A (Cash)', amt: 38000, skip: false },
  { donee: 'Child B (ILIT Crummey)', amt: 38000, skip: false },
  { donee: 'Child C (LLC Units)', amt: 250000, skip: false },
  { donee: 'Grandchild 1 (§529)', amt: 190000, skip: true, super529: true },
  { donee: 'Grandchild 2 (Brokerage)', amt: 120000, skip: true },
];
const single = computeForm709(gifts, false), split = computeForm709(gifts, true);
const port = computeDsue(4200000, 800000, 19500000, 12000000);
const rec529 = (c, yr, gf) => ({ c: $(c), incl: $(c * (5 - yr) / 5), exclPrin: $(c * yr / 5), exclGrowth: $(c * (gf - 1)) });
const crummey = (g, corpus) => { const lim = Math.max(5000, r2(corpus * 0.05)); return { corpus: $(corpus), lim: $(lim), hang: $(Math.max(0, g - lim)) }; };

console.log('FORM709_SINGLE:', { part1: $(single.part1), part2: $(single.part2), totRep: $(single.totRep), totExcl: $(single.totExcl), totTaxable: $(single.totTaxable), gstAlloc: $(single.gstAlloc), beaRem: $(single.beaRem) });
console.log('FORM709_SPLIT_PER_SPOUSE:', { part1: $(split.part1), part2: $(split.part2), totRep: $(split.totRep), totExcl: $(split.totExcl), totTaxable: $(split.totTaxable), gstAlloc: $(split.gstAlloc), beaRem: $(split.beaRem) });
console.log('DSUE_PORTABILITY:', Object.fromEntries(Object.entries(port).map(([k, v]) => [k, $(v)])));
console.log('REC529_YR3:', { single95k: rec529(95000, 3, 1.35), split190k: rec529(190000, 3, 1.35) });
console.log('BASIS_BREAKEVEN:', { fed238: basisBreakeven(2e6, 2e5, 0.238, 0.4), state288: basisBreakeven(2e6, 2e5, 0.288, 0.4), ca371: basisBreakeven(2e6, 2e5, 0.371, 0.4), nonTaxable: basisBreakeven(2e6, 2e5, 0.288, 0) });
console.log('CRUMMEY_5AND5:', [crummey(19000, 180000), crummey(19000, 400000)]);
```

## 4. Verified 2026 Form 709, DSUE, §529 & Basis Breakeven Tie-Out

**2026 Form 709 Schedule A Comparison (`$636,000.00` Gross Gifts across 5 Donees; Zero Reconciliation Drift):**

| Donee & Schedule A Part | Gross Gift | Single Reportable | Single Taxable | Split Share (Per Spouse) | Split Taxable (Per Spouse) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Child A — Cash (`Part 1`)** | `$38,000.00` | `$38,000.00` | `$19,000.00` | `$19,000.00` | **`$0.00`** |
| **Child B — ILIT Crummey (`Part 1`)** | `$38,000.00` | `$38,000.00` | `$19,000.00` | `$19,000.00` | **`$0.00`** |
| **Child C — LLC Units (`Part 1`)** | `$250,000.00` | `$250,000.00` | `$231,000.00` | `$125,000.00` | `$106,000.00` |
| **Grandchild 1 — §529 Superfund (`Part 2`)** | `$190,000.00` | `$114,000.00` | **`$95,000.00`** | `$95,000.00` (`$19K/yr`) | **`$0.00`** (`$76K` def.) |
| **Grandchild 2 — Brokerage (`Part 2`)** | `$120,000.00` | `$120,000.00` | `$101,000.00` | `$60,000.00` | `$41,000.00` |
| **Total (`Part 1` / `Part 2` / Taxable)** | **`$636,000.00`** | `$560,000.00` (`$326K`/`$234K`) | **`$465,000.00`** | `$242,000.00` (`$163K`/`$79K`) | **`$147,000.00`** (`$294K` couple) |

- **Exemption & GST Impact:** Gift splitting cuts combined taxable gifts from `$465,000.00` to `$294,000.00` (preserving **`$171,000.00`** of lifetime BEA, leaving `$14,853,000.00` per spouse vs. `$14,535,000.00` single) and cuts GST exemption consumed from `$196,000.00` to `$82,000.00` (`$41,000.00` per spouse).
- **Form 706 DSUE Portability (`$4.2M` Spouse 1 Estate + `$800K` Prior Gifts = `$5M` Used):** Timely Form 706 ports **`$10,000,000.00` DSUE**, giving Spouse 2 a `$25,000,000.00` total exemption. A subsequent `$12,000,000.00` lifetime taxable gift consumes **`$10,000,000.00` DSUE first** and only `$2,000,000.00` of Spouse 2's BEA, leaving `$13,000,000.00` BEA remaining. Against a `$19,500,000.00` remaining estate at second death, federal estate tax is **`$2,600,000.00`** with portability vs. **`$6,600,000.00`** without—a **`$4,000,000.00`** savings.
- **§529 Death-in-Year-3 Recapture (`+35%` Growth):** On a `$95,000.00` single superfund (`$190,000.00` split), `2/5` (`$38,000.00` single / `$76,000.00` split) re-enters the gross estate, while `3/5` principal (`$57,000.00` / `$114,000.00`) and `100%` of investment growth (`$33,250.00` / `$66,500.00`) remain estate-tax free.
- **Crummey §2514(e) 5-and-5 Hanging Power (`$19,000.00` Gift):** On a `$180,000.00` trust corpus, the `5%` lapse cap is **`$9,000.00`**, creating a **`$10,000.00` hanging balance**; once corpus reaches `$400,000.00` (`$20,000.00` cap), the full `$19,000.00` lapses cleanly (`$0.00` hanging).

**§1014 Step-Up at Death vs. §1015 Carryover Basis (`$2,000,000.00` FMV, `$200,000.00` Basis):**

| Tax Regime (`r_cg` / `r_est`) | Breakeven Multiple `M*` | Breakeven `FV*` | Gift Adv. at `2x` (`$4M`) | Gift Adv. at `4x` (`$8M`) |
| :--- | :---: | ---: | ---: | ---: |
| **Federal Only (`23.8%` CG / `40%` Est.)** | **`2.3222x`** | `$4,644,444.44` | `-$104,400.00` (Hold) | **`+$543,600.00`** (Gift) |
| **Fed + 5% State (`28.8%` CG / `40%` Est.)** | **`3.3143x`** | `$6,628,571.43` | `-$294,400.00` (Hold) | **`+$153,600.00`** (Gift) |
| **Fed + CA (`37.1%` CG / `40%` Est.)** | **`12.5138x`** | `$25,027,586.21` | `-$609,800.00` (Hold) | `-$493,800.00` (Hold) |
| **Non-Taxable Estate (`28.8%` CG / `0%` Est.)** | **NEVER** | `N/A` | `-$1,094,400.00` (Hold) | `-$2,246,400.00` (Hold) |

> *Disclaimer: Technical educational and preparation reference for 2026 Form 709, Form 706 DSUE portability, IRC §529, §1014/§1015 basis rules, and Crummey trusts only—not CPA, tax, legal, or estate-planning advice. Verify final IRS 2026 forms, state estate/inheritance taxes, community-property step-up rules, and trust drafting with a qualified tax attorney or CPA.*

*Author disclosure: I maintain the browser-local 2026 gift and estate planning workbench [EstateGiftSheet](https://estategift.hanzilla.co), its zero-dependency MIT CLI companion [form709-estate-gift-dsue-cli](https://github.com/hanzili/form709-estate-gift-dsue-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these Form 709 gift-splitting, DSUE portability, §529 superfunding, NY 105% cliff, and §1014/§1015 breakeven calculations locally.*
