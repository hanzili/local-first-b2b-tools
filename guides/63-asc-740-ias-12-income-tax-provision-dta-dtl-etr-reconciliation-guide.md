---
title: 'Engineering a 2026 ASC 740 & IAS 12 Income Tax Provision Engine in JavaScript: Schedule M-1/M-3, Blended 25.74% Rate, DTA/DTL Rollforward, ETR Bridge & FIN 48 UTP Math'
published: true
tags: [nodejs, tax, accounting, finance]
description: 'Deterministic 2026 ASC 740 & IAS 12 income tax provision engine in JavaScript: $5M pre-tax GAAP income, Schedule M-1/M-3 permanent vs temporary differences, 25.74% blended federal+state rate (21% + 6% net of federal benefit vs 27% additive bug), DTA/DTL rollforward, Valuation Allowance check, FIN 48 cumulative >50% UTP reserve ($18K vs expected-value error), exact 21.00% to 23.85% ETR bridge, and $0.00 balanced GL journal entry.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/63-asc-740-ias-12-income-tax-provision-dta-dtl-etr-reconciliation-guide.md'
---

**DIY corporate income tax provision spreadsheets** fail Big 4 ASC 740 / IAS 12 audit tie-outs, generate unexplainable Effective Tax Rate (`ETR`) plugs, and misstate Deferred Tax Assets (`DTA`) and Deferred Tax Liabilities (`DTL`) across five recurring engineering bugs: summing federal (`21.00%`) and state (`6.00%`) statutory rates **additively (`27.00%`)** instead of computing the **federal-benefit-adjusted blended rate (`21.00% + 6.00% * (1 - 21.00%) = 25.74%`)**—overstating ending gross DTLs by **`+$20,412.00`** and DTAs by **`+$13,860.00`** (`+126 bps` rate distortion); conflating **Schedule M-1/M-3 permanent differences** (50% nondeductible meals, government penalties, tax-exempt municipal interest) with **temporary differences** (MACRS excess tax depreciation, bad debt allowances, unpaid accrued bonuses, deferred revenue)—either booking bogus DTAs on permanent items or letting temporary differences leak into the ETR bridge; deducting **Current State Income Tax** *after* computing federal tax instead of subtracting **`$299,400.00`** state tax under `IRC §164` before applying `21%` federal tax—breaking the exact tie-out between `Current + Deferred Tax` and the statutory rate bridge by **`$62,874.00`**; measuring **FIN 48 (`ASC 740-10-25`) Uncertain Tax Positions (UTPs)** on an `$120,000.00` R&D credit using probability-weighted expected value (**`$83,700.00`**, over-reserving by **`+$18,300.00`**) instead of the mandatory **cumulative `>50%` largest-benefit threshold (`$102,000.00` recognized -> `$18,000.00` UTP liability)**; and failing to evaluate **Valuation Allowance (`ASC 740-10-30-5`)** scheduling coverage (`1.47x` reversing DTLs) alongside **IAS 12 / IFRIC 23** IFRS divergence. Running tax provision engines locally keeps pre-tax earnings, Schedule M-3 workpapers, R&D credit audit reserves, and tax return positions completely confidential.

## 1. Blended `25.74%` Rate, Schedule M-1/M-3 Permanent vs. Temporary Split & Current Tax Proof

Under **ASC 740 (`Income Taxes`)** and **IRC Form 1120 Schedule M-1 / M-3**, a corporate tax provision starts from **Pre-Tax GAAP Book Income (`$5,000,000.00`)** and enforces a strict mathematical wall between **permanent differences** (which alter the Effective Tax Rate forever and NEVER create a DTA or DTL) and **temporary differences** (which shift tax cash flow between periods, create DTAs/DTLs at the enacted blended tax rate, and leave the ETR completely unchanged at `0.00%` impact).

Consider a profitable U.S. C-Corporation operating in a `6.00%` single-state jurisdiction with a `21.00%` federal statutory rate:
- **Blended Federal + State Statutory Rate (`25.74%`):** Because state corporate income taxes are deductible on the federal return under `IRC §164`, every `$1.00` of state income tax reduces federal taxable income by `$1.00` and saves `$0.21` in federal tax. Thus the net-of-federal-benefit state rate is `6.00% * (1 - 21.00%) = 4.74%`, yielding an exact **Blended Effective Statutory Rate of `21.00% + 4.74% = 25.74%`**.
- **Permanent Differences (`+$30,000.00` net M-1/M-3 addition + `-$120,000.00` Federal R&D Credit):**
  - `50%` Nondeductible Business Meals (`IRC §274(n)`): **`+$40,000.00`** (increases taxable income & ETR by `+$10,296.00` / `+0.21%`).
  - Nondeductible Government Fines & Penalties (`IRC §162(f)`): **`+$25,000.00`** (increases taxable income & ETR by `+$6,435.00` / `+0.13%`).
  - Tax-Exempt Municipal Bond Interest (`IRC §103`): **`-$35,000.00`** (reduces taxable income & ETR by `-$9,009.00` / `-0.18%`).
  - Federal Research & Development Tax Credit (`IRC §41`): **`-$120,000.00`** direct dollar-for-dollar reduction of current federal tax payable (reduces ETR by **`-2.40%`**; subject to FIN 48 UTP testing below).
- **Current-Year Temporary Differences (`-$40,000.00` net M-1/M-3 subtraction):**
  - Excess Tax Depreciation (`MACRS` over GAAP straight-line): **`-$420,000.00`** (reduces current taxable income -> creates/increases **DTL** by **`$108,108.00`**).
  - Bad Debt Allowance Increase (`ASC 326` CECL reserve, non-deductible until specific write-off): **`+$110,000.00`** (increases current taxable income -> creates/increases **DTA** by **`$28,314.00`**).
  - Accrued Employee Bonuses (paid `>2.5` months post-year-end, `IRC §404(a)(5)`): **`+$180,000.00`** (increases current taxable income -> creates/increases **DTA** by **`$46,332.00`**).
  - Deferred Revenue (advance customer cash taxable upon receipt under `IRC §451(c)`): **`+$90,000.00`** (increases current taxable income -> creates/increases **DTA** by **`$23,166.00`**).

```text
ASC 740 Blended Rate, Schedule M-1/M-3 Taxable Income & Current Tax Equations
  StateRate_NetFed   = StateRate * (1 - FedRate)                     // 6.00% * (1 - 21.00%) = 4.74%
  BlendedRate        = FedRate + StateRate_NetFed                    // 21.00% + 4.74% = 25.74% (NOT 27.00%!)

  PreStateTaxable    = BookIncome + NetPermDiffs + NetTempDiffs      // $5,000,000 + $30,000 - $40,000 = $4,990,000.00
  CurrentStateTax    = PreStateTaxable * StateRate                   // $4,990,000 * 6.00% = $299,400.00
  FederalTaxable     = PreStateTaxable - CurrentStateTax             // $4,990,000 - $299,400 = $4,690,600.00 (IRC §164!)
  GrossFederalTax    = FederalTaxable * FedRate                      // $4,690,600 * 21.00% = $985,026.00
  CurrentFederalTax  = GrossFederalTax - FederalRDCredit             // $985,026 - $120,000 = $865,026.00
  TotalCurrentTax    = CurrentFederalTax + CurrentStateTax           // $865,026 + $299,400 = $1,164,426.00

  Algebraic Tie-Out Proof:
    TotalCurrentTax  === PreStateTaxable * BlendedRate - RDCredit    // $4,990,000 * 25.74% - $120,000 = $1,164,426.00!
```

```text
ASC 740 / IAS 12 Provision & ETR Reconciliation Pipeline
 ├─ 1. Blended Rate:    Compute 21% Fed + 6%*(1-21%) State = 25.74% (eliminating +126 bps additive bug)
 ├─ 2. Sch. M-1 / M-3:  Separate Perm (+$30K) vs Temp (-$40K) -> State $299.4K -> Fed $865.026K (post-R&D)
 ├─ 3. DTA/DTL Roll:    Roll Opening (-$123,552 net) + CY (-$10,296 net) = Ending (-$133,848) -> +$10,296 Def Exp
 ├─ 4. VA & FIN 48 UTP: Confirm 1.47x DTL coverage ($0 VA); apply >50% cum prob on R&D ($18K UTP reserve)
 └─ 5. ETR & GL Proof:  Tie 21.00% -> 23.85% ETR ($1,192,722.00 exact) & post $0.00 balanced GL entry
```

## 2. DTA/DTL Rollforward, Valuation Allowance (`ASC 740-10-30-5`), FIN 48 UTP & IAS 12 Divergence

- **Balance-Sheet DTA/DTL Rollforward (`$10,296.00` Net Deferred Tax Expense):** Under the **asset-and-liability method** (`ASC 740-10-25-2` / `IAS 12.15`), deferred tax expense is never guessed—it is strictly the period-over-period change in net deferred tax balances valued at the enacted `25.74%` blended rate:
  - **Opening Balances:** Gross DTA = **`$185,328.00`** (`$720,000.00` cumulative deductible temporary differences: `$250K` bad debt + `$320K` bonus + `$150K` deferred revenue); Gross DTL = **`-$308,880.00`** (`-$1,200,000.00` cumulative MACRS excess depreciation); Opening Net DTL = **`-$123,552.00`**.
  - **Current-Year Movement:** Gross DTA increases by **`+$97,812.00`** (`+$380,000.00 * 25.74%`); Gross DTL deepens by **`-$108,108.00`** (`-$420,000.00 * 25.74%`); Net movement = **`-$10,296.00`** (an increase in net DTL = **`+$10,296.00` Deferred Tax Expense**, matching `-(-$40,000.00) * 25.74%` to the penny!).
  - **Ending Balances:** Gross DTA = **`$283,140.00`** (`$1,100,000.00 * 25.74%`), Gross DTL = **`-$416,988.00`** (`-$1,620,000.00 * 25.74%`), Ending Net DTL = **`-$133,848.00`**. Under `ASU 2015-17` (and `IAS 12`), all deferred tax assets and liabilities are classified as **non-current** and netted within the same tax-paying jurisdiction (`-$133,848.00` Net Non-Current DTL on the balance sheet).
- **Valuation Allowance Realizability Test (`ASC 740-10-30-5`):** A Valuation Allowance (`VA`) is required if it is **more likely than not (`>50%`)** that some portion of a DTA will not be realized, weighing four statutory sources of taxable income: (1) future reversals of existing taxable temporary differences (DTLs), (2) future taxable income exclusive of reversing temporary differences, (3) taxable income in carryback years, and (4) tax-planning strategies. Here, ending finite-lived **MACRS DTLs (`$416,988.00`) cover `1.47x` of Gross DTAs (`$283,140.00`)**, supplemented by `$5.0M` recurring pre-tax profits -> **`$0.00` Valuation Allowance** required. (By contrast, if a loss-making subsidiary held an expiring `$25,000.00` state credit DTA with zero reversing state DTLs, booking a `100%` VA would immediately add `+$25,000.00` to deferred tax expense and `+0.50%` to ETR.)
- **FIN 48 (`ASC 740-10-25`) Two-Step Uncertain Tax Position (`UTP`) Reserve vs. Expected-Value Bug:** On the `$120,000.00` Federal R&D Credit (`IRC §41`), management evaluates IRS audit exposure under FIN 48's strict two-step rule:
  - **Step 1 (Recognition):** Based solely on technical merits assuming IRS examination with full knowledge of facts, the credit passes the `>50%` more-likely-than-not (`MLTN`) threshold.
  - **Step 2 (Measurement):** Recognize the **largest amount of tax benefit that has a cumulative probability strictly greater than `50%`** upon ultimate settlement:
    - `100%` sustained (`$120,000.00`): `25%` probability -> Cumulative `25%` (`<= 50%`, not yet met).
    - `85%` sustained (`$102,000.00`): `35%` probability -> **Cumulative `60%` (`> 50%` FIRST MET -> Recognize `$102,000.00`!)**.
    - `60%` sustained (`$72,000.00`): `25%` probability -> Cumulative `85%`.
    - `0%` sustained (`$0.00`): `15%` probability -> Cumulative `100%`.
  - **Resulting FIN 48 UTP Liability:** `$120,000.00` claimed on Form 6765 minus `$102,000.00` recognized = **`$18,000.00` Unrecognized Tax Benefit Liability** (`+0.36%` ETR hit). Notice the critical **IAS 12 / IFRIC 23 divergence**: under IFRS `IFRIC 23`, when outcomes span a continuous range of settlement percentages, companies may use the **expected-value method** (`$120K*25% + $102K*35% + $72K*25% + $0*15% = $83,700.00` recognized -> `$36,300.00` UTP liability, a **`+$18,300.00`** higher reserve than US GAAP FIN 48!). Furthermore, `IAS 12` omits a separate Valuation Allowance contra-account—unprobable DTAs are simply left unrecognized off-balance-sheet with footnote disclosure.

```text
ASC 740 Effective Tax Rate (ETR) Reconciliation Bridge & FIN 48 UTP Formula
  ExpectedTax_FedStat = $5,000,000 * 21.00%     = $1,050,000.00  ( 21.0000%)
  StateTax_NetFed     = $5,000,000 *  4.74%     =   +$237,000.00 ( +4.7400%)
  Perm: 50% Meals     =   +$40,000 * 25.74%     =    +$10,296.00 ( +0.2059%)
  Perm: Penalties     =   +$25,000 * 25.74%     =     +$6,435.00 ( +0.1287%)
  Perm: Muni Interest =   -$35,000 * 25.74%     =     -$9,009.00 ( -0.1802%)
  Federal R&D Credit  = -$120,000 (Direct Cr)   =   -$120,000.00 ( -2.4000%)
  FIN 48 UTP Reserve  = $120,000 - $102,000     =    +$18,000.00 ( +0.3600%)
  Valuation Allowance = 1.47x DTL Coverage      =          $0.00 (  0.0000%)
  --------------------------------------------------------------------------
  Total Tax Provision = $1,192,722.00 EXACT     =  23.8544% ETR  ( 23.85%!)
  Cross-Check: Current ($1,164,426) + Deferred ($10,296) + UTP ($18,000) = $1,192,722.00 ($0.00 diff!)
```

## 3. Runnable Node.js 2026 ASC 740 & IAS 12 Income Tax Provision Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const usd = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// 1. Blended Rate, Schedule M-1/M-3 Current Tax, DTA/DTL Rollforward, FIN 48 UTP & ETR Bridge
export function runAsc740Provision({
  bookIncome = 5_000_000,
  fedRate = 0.21,
  stateRate = 0.06,
  permDiffs = [
    { name: '50% Nondeductible Meals (IRC §274(n))', amount: 40_000 },
    { name: 'Nondeductible Penalties (IRC §162(f))', amount: 25_000 },
    { name: 'Tax-Exempt Municipal Interest (IRC §103)', amount: -35_000 },
  ],
  rdCredit = 120_000,
  tempItems = [
    { name: 'Fixed Assets — MACRS Excess Tax Dep (DTL)', opening: -1_200_000, cy: -420_000 },
    { name: 'Allowance for Credit Losses (DTA)',         opening:    250_000, cy:  110_000 },
    { name: 'Accrued Bonuses >2.5 Months (DTA)',         opening:    320_000, cy:  180_000 },
    { name: 'Deferred Revenue — IRC §451(c) (DTA)',      opening:    150_000, cy:   90_000 },
  ],
  utpOutcomes = [
    { sustainPct: 1.00, benefit: 120_000, prob: 0.25 },
    { sustainPct: 0.85, benefit: 102_000, prob: 0.35 },
    { sustainPct: 0.60, benefit:  72_000, prob: 0.25 },
    { sustainPct: 0.00, benefit:       0, prob: 0.15 },
  ],
  valuationAllowance = 0,
} = {}) {
  const stateNetFed = r4(stateRate * (1 - fedRate));
  const blendedRate = r4(fedRate + stateNetFed);
  const naiveRate   = r4(fedRate + stateRate); // Classic additive bug (27.00%)

  // Schedule M-1 / M-3 Taxable Income & Current Provision
  const netPerm = r2(permDiffs.reduce((s, p) => s + p.amount, 0));
  const netTemp = r2(tempItems.reduce((s, t) => s + t.cy, 0));
  const preStateTaxable = r2(bookIncome + netPerm + netTemp);
  const currentStateTax = r2(preStateTaxable * stateRate);
  const fedTaxable      = r2(preStateTaxable - currentStateTax); // IRC §164 state deduction
  const grossFedTax     = r2(fedTaxable * fedRate);
  const currentFedTax   = r2(grossFedTax - rdCredit);
  const totalCurrentTax = r2(currentFedTax + currentStateTax);
  const currentTieDiff  = r2(totalCurrentTax - r2(preStateTaxable * blendedRate - rdCredit));

  // DTA / DTL Rollforward at exact 25.74% blended rate
  const rollforward = tempItems.map((t) => {
    const ending = r2(t.opening + t.cy);
    const openTax = r2(t.opening * blendedRate);
    const cyTax   = r2(t.cy * blendedRate);
    const endTax  = r2(ending * blendedRate);
    return { ...t, ending, openTax, cyTax, endTax, kind: ending >= 0 ? 'DTA' : 'DTL' };
  });
  const openDta = r2(rollforward.filter((r) => r.kind === 'DTA').reduce((s, r) => s + r.openTax, 0));
  const openDtl = r2(rollforward.filter((r) => r.kind === 'DTL').reduce((s, r) => s + r.openTax, 0));
  const cyDta   = r2(rollforward.filter((r) => r.kind === 'DTA').reduce((s, r) => s + r.cyTax, 0));
  const cyDtl   = r2(rollforward.filter((r) => r.kind === 'DTL').reduce((s, r) => s + r.cyTax, 0));
  const endDta  = r2(openDta + cyDta);
  const endDtl  = r2(openDtl + cyDtl);
  const netDeferredTaxExp = r2(-(cyDta + cyDtl) + valuationAllowance);
  const dtlCoverageRatio  = r4(Math.abs(endDtl) / endDta);
  const naiveEndDtaBug    = r2(rollforward.filter((r) => r.kind === 'DTA').reduce((s, r) => s + r.ending, 0) * naiveRate - endDta);
  const naiveEndDtlBug    = r2(Math.abs(rollforward.filter((r) => r.kind === 'DTL').reduce((s, r) => s + r.ending, 0) * naiveRate) - Math.abs(endDtl));

  // FIN 48 (ASC 740-10-25) Cumulative >50% Measurement vs. IFRIC 23 Expected-Value Comparison
  let cumProb = 0, fin48Recognized = 0, expectedValue = 0;
  const utpSchedule = utpOutcomes.map((o) => {
    cumProb = r4(cumProb + o.prob);
    const hit = fin48Recognized === 0 && cumProb > 0.5;
    if (hit) fin48Recognized = o.benefit;
    expectedValue = r2(expectedValue + o.benefit * o.prob);
    return { ...o, cumProb, selected: hit };
  });
  const utpReserveFin48 = r2(rdCredit - fin48Recognized);
  const utpReserveIfric23Ev = r2(rdCredit - expectedValue);

  // Total Provision & Statutory-to-ETR Bridge
  const totalTaxProvision = r2(totalCurrentTax + netDeferredTaxExp + utpReserveFin48);
  const etrPct = r4((totalTaxProvision / bookIncome) * 100);
  const bridge = [
    { label: 'Federal Statutory Tax (21.00%)',          tax: r2(bookIncome * fedRate) },
    { label: 'State Income Tax, Net of Federal (4.74%)', tax: r2(bookIncome * stateNetFed) },
    ...permDiffs.map((p) => ({ label: `Permanent: ${p.name}`, tax: r2(p.amount * blendedRate) })),
    { label: 'Federal R&D Tax Credit (IRC §41)',        tax: r2(-rdCredit) },
    { label: 'FIN 48 / ASC 740-10 UTP Reserve',         tax: utpReserveFin48 },
    { label: 'Valuation Allowance Change',              tax: valuationAllowance },
  ].map((b) => ({ ...b, pct: r4((b.tax / bookIncome) * 100) }));

  const bridgeTotal = r2(bridge.reduce((s, b) => s + b.tax, 0));
  const bridgeDiff  = r2(totalTaxProvision - bridgeTotal);

  // Balanced $0.00 GL Journal Entry Proof
  const je = [
    { side: 'DR', account: 'Income Tax Expense — Current Federal',        amount: currentFedTax },
    { side: 'DR', account: 'Income Tax Expense — Current State',          amount: currentStateTax },
    { side: 'DR', account: 'Income Tax Expense — Deferred (Net)',         amount: netDeferredTaxExp },
    { side: 'DR', account: 'Income Tax Expense — FIN 48 UTP Reserve',     amount: utpReserveFin48 },
    { side: 'DR', account: 'Deferred Tax Asset (Non-Current — Gross)',    amount: cyDta },
    { side: 'CR', account: 'Federal Income Taxes Payable',                amount: currentFedTax },
    { side: 'CR', account: 'State Income Taxes Payable',                  amount: currentStateTax },
    { side: 'CR', account: 'Deferred Tax Liability (Non-Current — Gross)',amount: Math.abs(cyDtl) },
    { side: 'CR', account: 'Unrecognized Tax Benefit Liability (FIN 48)', amount: utpReserveFin48 },
  ];
  const totalDr = r2(je.filter((j) => j.side === 'DR').reduce((s, j) => s + j.amount, 0));
  const totalCr = r2(je.filter((j) => j.side === 'CR').reduce((s, j) => s + j.amount, 0));

  return {
    blendedRate, stateNetFed, naiveRate, netPerm, netTemp,
    preStateTaxable, currentStateTax, fedTaxable, grossFedTax, currentFedTax, totalCurrentTax, currentTieDiff,
    rollforward, openDta, openDtl, cyDta, cyDtl, endDta, endDtl, netDeferredTaxExp,
    dtlCoverageRatio, naiveEndDtaBug, naiveEndDtlBug,
    utpSchedule, fin48Recognized, utpReserveFin48, expectedValue, utpReserveIfric23Ev,
    totalTaxProvision, etrPct, bridge, bridgeTotal, bridgeDiff,
    je, glCheck: { totalDr, totalCr, variance: r2(totalDr - totalCr) },
  };
}

const p = runAsc740Provision();
console.log('RATES_AND_CURRENT:', {
  blended: `${(p.blendedRate * 100).toFixed(2)}%`, preStateTaxable: usd(p.preStateTaxable),
  currState: usd(p.currentStateTax), fedTaxable: usd(p.fedTaxable), currFed: usd(p.currentFedTax),
  totalCurr: usd(p.totalCurrentTax), tieDiff: usd(p.currentTieDiff),
});
console.log('DTA_DTL_AND_UTP:', {
  endDta: usd(p.endDta), endDtl: usd(p.endDtl), netEndDtl: usd(p.endDta + p.endDtl),
  defExp: usd(p.netDeferredTaxExp), dtlCover: `${p.dtlCoverageRatio.toFixed(2)}x`,
  fin48Utp: usd(p.utpReserveFin48), ifricEvUtp: usd(p.utpReserveIfric23Ev),
  naive27Bug: `DTA +${usd(p.naiveEndDtaBug)} / DTL +${usd(p.naiveEndDtlBug)}`,
});
console.log('ETR_AND_GL_PROOF:', {
  totalProvision: usd(p.totalTaxProvision), bridgeTotal: usd(p.bridgeTotal),
  bridgeDiff: usd(p.bridgeDiff), etr: `${p.etrPct.toFixed(2)}% (${p.etrPct.toFixed(4)}%)`,
  glProof: `${usd(p.glCheck.totalDr)} = ${usd(p.glCheck.totalCr)} (${usd(p.glCheck.variance)})`,
});
```

## 4. Verified 2026 ASC 740 DTA/DTL Rollforward, ETR Reconciliation Bridge & Balanced GL Entry

**Cumulative DTA / DTL Rollforward Schedule (Enacted `25.74%` Blended Rate vs. `27.00%` Additive Bug):**

| Temporary Difference Item | Opening Basis | CY Sch. M-1/M-3 | Ending Basis | Opening Tax (`25.74%`) | CY Deferred Move | **Ending DTA / (DTL)** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **MACRS Excess Tax Depreciation (`DTL`)** | `-$1,200,000.00` | `-$420,000.00` | `-$1,620,000.00` | `-$308,880.00` | `-$108,108.00` | **`-$416,988.00`** |
| **Bad Debt Allowance (`ASC 326`, `DTA`)** | `+$250,000.00` | `+$110,000.00` | `+$360,000.00` | `+$64,350.00` | `+$28,314.00` | **`+$92,664.00`** |
| **Accrued Bonuses `>2.5` Mos (`DTA`)** | `+$320,000.00` | `+$180,000.00` | `+$500,000.00` | `+$82,368.00` | `+$46,332.00` | **`+$128,700.00`** |
| **Deferred Revenue (`IRC §451(c)`, `DTA`)** | `+$150,000.00` | `+$90,000.00` | `+$240,000.00` | `+$38,610.00` | `+$23,166.00` | **`+$61,776.00`** |
| **Subtotal Gross DTA (`1.47x` Covered)** | `+$720,000.00` | `+$380,000.00` | `+$1,100,000.00` | `+$185,328.00` | `+$97,812.00` | **`+$283,140.00`** |
| **Net DTA / (DTL) (`$0.00` Val. Allow.)** | **`-$480,000.00`** | **`-$40,000.00`** | **`-$520,000.00`** | **`-$123,552.00`** | **`-$10,296.00`** | **`-$133,848.00`** |

**ASC 740 Effective Tax Rate (`ETR`) Reconciliation Bridge (`$5,000,000.00` Pre-Tax GAAP Book Income):**

| Rate Reconciliation Component | Basis / Rule | **Tax Provision Impact** | **Exact ETR Impact** | **Rounded (`0.01%`)** |
| :--- | :--- | ---: | ---: | ---: |
| **Expected Tax at U.S. Federal Statutory Rate** | `$5,000,000.00 * 21.00%` | `$1,050,000.00` | `21.0000%` | `21.00%` |
| **State Income Tax, Net of Federal Benefit** | `$5,000,000.00 * 4.74%` (`6% * 79%`) | `+$237,000.00` | `+4.7400%` | `+4.74%` |
| **Permanent: 50% Nondeductible Meals (`§274(n)`)** | `+$40,000.00 * 25.74%` | `+$10,296.00` | `+0.2059%` | `+0.21%` |
| **Permanent: Nondeductible Penalties (`§162(f)`)** | `+$25,000.00 * 25.74%` | `+$6,435.00` | `+0.1287%` | `+0.13%` |
| **Permanent: Tax-Exempt Muni Interest (`§103`)** | `-$35,000.00 * 25.74%` | `-$9,009.00` | `-0.1802%` | `-0.18%` |
| **Federal R&D Tax Credit (`IRC §41`)** | Direct credit against federal payable | `-$120,000.00` | `-2.4000%` | `-2.40%` |
| **FIN 48 UTP Reserve (`>50%` Cum. Threshold)** | `$120,000.00 - $102,000.00` recognized | `+$18,000.00` | `+0.3600%` | `+0.36%` |
| **Valuation Allowance Change (`ASC 740-10-30`)** | `1.47x` reversing DTLs + profitable | `$0.00` | `0.0000%` | `0.00%` |
| **Total Income Tax Provision & Effective Tax Rate** | **Current `$1,164,426` + Def `$10,296` + UTP `$18K`** | **`$1,192,722.00`** | **`23.8544%`** | **`23.85%`** |

*(Note: Individual rounded `0.01%` permanent-item lines display `+0.21% + 0.13% - 0.18% = +0.16%` due to standard half-up rounding, while exact unrounded precision sums to `+0.1544%` and ties to `23.8544%` -> **`23.85%`** with **`$0.00`** bridge variance.)*

- **Balanced `$0.00` Year-End ASC 740 Income Tax Provision GL Journal Entry:**
  - `DR Income Tax Expense — Current Federal $865,026.00`
  - `DR Income Tax Expense — Current State $299,400.00`
  - `DR Income Tax Expense — Deferred (Net) $10,296.00`
  - `DR Income Tax Expense — FIN 48 UTP Reserve $18,000.00`
  - `DR Deferred Tax Asset (Non-Current — Gross) $97,812.00`
  - `CR Federal Income Taxes Payable $865,026.00`
  - `CR State Income Taxes Payable $299,400.00`
  - `CR Deferred Tax Liability (Non-Current — Gross) $108,108.00`
  - `CR Unrecognized Tax Benefit Liability (FIN 48 / Long-Term) $18,000.00`
  - **Audit Proof:** **Total DR `$1,290,534.00` = Total CR `$1,290,534.00` (`$0.00` Variance)**; GAAP Net Income = `$5,000,000.00 - $1,192,722.00 = ` **`$3,807,278.00`**; Net Ending Deferred Tax Liability on Balance Sheet = `-$123,552.00 - $10,296.00 = ` **`-$133,848.00`**.

> *Disclaimer: Technical educational and preparation reference for US GAAP `ASC 740` and IFRS `IAS 12` / `IFRIC 23` income tax provisions, Schedule M-1/M-3 permanent vs. temporary reconciliations, blended federal+state tax rates, DTA/DTL rollforwards, Valuation Allowance testing, and FIN 48 UTP measurement mechanics only—not CPA, tax attorney, financial statement audit, or statutory tax filing advice. Confirm multi-state apportionment (`P.L. 86-272` & throwback rules), state non-conformity to federal `IRC §168(k)`/`§174` rules, `IRC §163(j)` interest limitations, Pillar Two `15%` GloBE top-up tax, `ASC 740-270` interim effective rate rules, and ASU `2023-09` disaggregated rate-reconciliation footnote disclosures with a qualified tax CPA before closing books or filing returns.*

*Author disclosure: I maintain the browser-local ASC 740 & IAS 12 income tax provision, Schedule M-1/M-3, `25.74%` blended-rate DTA/DTL rollforward, ETR reconciliation, and FIN 48 UTP workbench [ASC740Sheet](https://asc740.hanzilla.co), its zero-dependency MIT open-source Node.js CLI companion [`asc740-ias12-deferred-tax-etr-cli`](https://github.com/hanzili/asc740-ias12-deferred-tax-etr-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these current/deferred tax proofs, cumulative-probability UTP tables, and `$0.00` balanced provision journal entries entirely client-side.*
