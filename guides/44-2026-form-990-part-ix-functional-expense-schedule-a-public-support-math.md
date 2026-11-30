---
title: 'Engineering a 2026 IRS Form 990, Part IX Functional Expense, Schedule A Public Support & §512(a)(6) UBIT Engine in JavaScript'
published: true
tags: [nodejs, nonprofit, tax, accounting]
description: 'Deterministic 2026 nonprofit compliance engine in JavaScript: IRS Form 990/990-EZ/990-N filing thresholds, Part IX Functional Expense Allocation with SOP 98-2 joint-cost audit and Charity Navigator ratios, Schedule A 5-Year 33.33% Public Support Test (Part II 2% excess donor cap & 10% floor vs Part III 33.33% investment cap), ASC 958 Net Assets rollforward, and IRC §512(a)(6) UBIT siloing.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/44-2026-form-990-part-ix-functional-expense-schedule-a-public-support-math.md'
---

**Nonprofit Form 990 workbooks** trigger IRS private-foundation reclassification, donor-watchdog downgrades, and surprise Form 990-T bills across five calculation errors: filing **Form 990-EZ** when gross receipts stay under `$200,000` but year-end total assets cross **`$500,000`**; allocating gala or direct-mail **joint costs** into Program Services without passing **ASC 958-720 (SOP 98-2)** criteria; omitting the **Schedule A Part II `2%` excess donor limitation**, which can collapse an apparently healthy `90%` public-support ratio below the **`33.33%`** statutory test; missing **Schedule A Part III's `33.33%` investment income ceiling**; and netting unrelated business losses across **2-digit NAICS silos** in violation of **IRC §512(a)(6)**. Running 990 diagnostics locally keeps Schedule B donor identities, payroll splits, and grant agreements private.

## 1. Form 990 Thresholds, Part IX Functional Expenses & Schedule A 5-Year Public Support Math

IRS filing tiers test *both* gross receipts and year-end total assets (private foundations always file **Form 990-PF**, and any exempt entity with `>= $1,000` gross unrelated business income files **Form 990-T**):

```text
IRS Form 990 Tier Rules & Part IX Zero-Drift Conservation
  Form 990-N  : GrossReceipts <= $50,000
  Form 990-EZ : GrossReceipts < $200,000 AND TotalAssets < $500,000
  Form 990    : GrossReceipts >= $200,000 OR TotalAssets >= $500,000

  Part IX Row : Col(A) Total === Col(B) Program + Col(C) M&G + Col(D) Fundraising (Drift === $0.00)
  Benchmarks  : ProgramRatio = Program / Total (>= 75% Charity Navigator top tier; < 70% flag)
                FundEff      = Fundraising / ContributedSupport (<= $0.20 per $1 raised)
```

For **501(c)(3) public charity status**, **Schedule A** evaluates a rolling **5-year window** (current tax year plus 4 prior years) under either **Part II** (donative charities under **IRC §509(a)(1) / §170(b)(1)(A)(vi)**) or **Part III** (gross-receipts service charities under **IRC §509(a)(2)**):

```text
Schedule A Part II (Donative Test) & Part III (Dual Support + Investment Cap Test)
  Part II 2% Cap   = 0.02 * TotalSupport_5Yr
  DonorExcess(k)   = max(0, Donor5YrTotal(k) - PartII_2PctCap)   // Non-gov / non-public-charity donors
  PartII_Ratio     = (NetGiftsGrants_5Yr - sum(DonorExcess)) / TotalSupport_5Yr
                     >= 33.33% -> PASS | 10.00%..33.32% -> Facts & Circumstances | < 10.00% -> 990-PF

  Part III Leg 1   = (GiftsAndExemptReceipts - DisqualifiedExcluded) / TotalSupport_5Yr > 33.33%
  Part III Leg 2   = (GrossInvestmentIncome + NetUBTI_LessTax)       / TotalSupport_5Yr <= 33.33%
```

```text
2026 Form 990, Schedule A, ASC 958 & UBIT Siloing Pipeline
 ├─ 1. Filing Tier:   Receipts ($50K / $200K) & Assets ($500K) -> 990-N / 990-EZ / Full 990 + 990-T
 ├─ 2. Part IX & SOP: Natural Expenses -> Program / M&G / Fundraising | SOP 98-2 Joint-Cost Stress
 ├─ 3. Schedule A:    5-Yr Part II (2% Donor Excess + 10% Floor) vs Part III (33.33% Inv Income Cap)
 └─ 4. ASC 958 / UBI: Without vs With Donor Restrictions Rollforward | §512(a)(6) NAICS UBIT Silos
```

## 2. SOP 98-2 Joint Costs, ASC 958 Net Assets & IRC §512(a)(6) UBIT Siloing

- **SOP 98-2 Joint Cost Trap:** Fundraising appeals embedded in educational mailings or galas default to **`100%` Fundraising** unless all three **ASC 958-720** criteria (*Purpose, Audience, Content*) are documented. Failing SOP 98-2 on a `$200,000` joint campaign reclassifies `$140,000` out of Program Services—dropping the Program Ratio from **`76.91%`** (top tier) to **`69.91%`** (watchdog flag) and pushing Fundraising Efficiency from **`$0.13`** to **`$0.22`** per `$1` raised.
- **ASC 958 Net Assets Rollforward:** Statement of Activities tracks **Without Donor Restrictions (`NAWDR`)** and **With Donor Restrictions (`NAWR`)** separately. **Net Assets Released from Restrictions** adds `+R` to `NAWDR` and subtracts `-R` from `NAWR` (netting to `$0.00` in total net assets). Boards monitor **Months of Liquid Unrestricted Operating Reserve** = `(End_NAWDR - Unrestricted_NetPPE) / (TotalExpenses / 12)` against a `3.0`-month floor.
- **IRC §512(a)(6) UBIT Siloing:** Under **Treas. Reg. §1.512(a)-6**, each separate unrelated trade or business (grouped by **2-digit NAICS code**) is computed in isolation: `TaxableUBTI = max(0, sum(max(0, Silo_i)) - $1,000)`, taxed at the **`21%`** corporate rate. A `-$48,000` loss in a commercial cafe (`NAICS 72`) cannot offset `+$155,000` of profit from magazine ads (`NAICS 54`) and debt-financed rentals (`NAICS 53`)—adding **`$10,080.00`** in immediate Form 990-T tax while locking the `$48,000.00` NOL exclusively to `NAICS 72`.

## 3. Runnable Node.js 2026 Form 990, Schedule A & UBIT Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

export function classify990(receipts, assets, isPf = false, grossUbi = 0) {
  const form = isPf ? 'Form 990-PF' : receipts <= 50000 ? 'Form 990-N' : (receipts < 200000 && assets < 500000) ? 'Form 990-EZ' : 'Form 990 (Full)';
  return { receipts: $(receipts), assets: $(assets), form, req990T: grossUbi >= 1000 };
}

export function computePartIX(lines, contribSupport) {
  let tot = 0, prog = 0, mg = 0, fund = 0, drift = 0;
  for (const l of lines) {
    const p = r2(l.amt * l.p), m = r2(l.amt * l.m), f = r2(l.amt - p - m);
    drift = r2(drift + Math.abs(l.amt - (p + m + f)));
    tot = r2(tot + l.amt); prog = r2(prog + p); mg = r2(mg + m); fund = r2(fund + f);
  }
  return { tot, prog, mg, fund, drift, progPct: prog / tot, mgPct: mg / tot, fundPct: fund / tot, fundEff: fund / contribSupport };
}

export function computeSchedAPartII(gifts5Yr, inv5Yr, donors) {
  const totSup = r2(gifts5Yr + inv5Yr), cap2 = r2(totSup * 0.02);
  const excess = r2(donors.reduce((s, d) => s + Math.max(0, r2(d.amt - cap2)), 0));
  const pubSup = r2(gifts5Yr - excess), ratio = pubSup / totSup;
  const status = ratio >= 1 / 3 ? 'PASS (>=33.33%)' : ratio >= 0.10 ? 'FACTS & CIRCUMSTANCES (10%-33.32%)' : 'FAIL -> 990-PF';
  return { totSup, cap2, excess, pubSup, naive: gifts5Yr / totSup, ratio, status };
}

export function computeSchedAPartIII(giftsExempt, disqExcl, grossInv, netUbti) {
  const totSup = r2(giftsExempt + grossInv + netUbti);
  const pubSup = r2(giftsExempt - disqExcl), invSup = r2(grossInv + netUbti);
  const pubRatio = pubSup / totSup, invRatio = invSup / totSup;
  return { totSup, pubSup, pubRatio, invSup, invRatio, status: (pubRatio > 1 / 3 && invRatio <= 1 / 3) ? 'PASS' : 'FAIL -> 990-PF' };
}

export function computeAsc958(begU, begR, uRev, rRev, rInv, rel, exp, ppeU) {
  const endU = r2(begU + uRev + rel - exp), endR = r2(begR + rRev + rInv - rel), endT = r2(endU + endR);
  const drift = r2(Math.abs(endT - (begU + begR + uRev + rRev + rInv - exp)));
  const liqU = r2(endU - ppeU), monthsRes = liqU / (exp / 12);
  return { endU, endR, endT, drift, liqU, monthsRes };
}

export function computeUbitSilos(silos) {
  const naiveNet = r2(silos.reduce((s, x) => s + x.net, 0));
  const naiveTax = r2(Math.max(0, naiveNet - 1000) * 0.21);
  const siloPos = r2(silos.reduce((s, x) => s + Math.max(0, x.net), 0));
  const lockedNol = r2(silos.reduce((s, x) => s + (x.net < 0 ? -x.net : 0), 0));
  const siloTax = r2(Math.max(0, siloPos - 1000) * 0.21);
  return { naiveNet, naiveTax, siloPos, lockedNol, siloTax, penalty: r2(siloTax - naiveTax) };
}

const expBase = [
  { name: 'Program Grants', amt: 620000, p: 1.00, m: 0.00 },
  { name: 'Salaries & Benefits', amt: 840000, p: 0.72, m: 0.16 },
  { name: 'Occupancy', amt: 180000, p: 0.75, m: 0.15 },
  { name: 'Gala & Direct Mail (Joint)', amt: 200000, p: 0.70, m: 0.00 },
  { name: 'Accounting & Legal', amt: 96000, p: 0.00, m: 1.00 },
  { name: 'IT, Ins. & Depr.', amt: 64000, p: 0.60, m: 0.30 },
];
const p9Pass = computePartIX(expBase, 1450000);
const p9Fail = computePartIX(expBase.map((x, i) => i === 3 ? { ...x, p: 0, m: 0 } : x), 1450000);
const sA2Base = computeSchedAPartII(2160000, 240000, [{ amt: 1180000 }, { amt: 140000 }]);
const sA2Stress = computeSchedAPartII(2160000, 240000, [{ amt: 1180000 }, { amt: 360000 }]);
const sA3 = computeSchedAPartIII(1290000, 130000, 680000, 30000);
const asc = computeAsc958(920000, 680000, 1310000, 540000, 35000, 490000, 2000000, 410000);
const ubit = computeUbitSilos([{ naics: '54', net: 124000 }, { naics: '72', net: -48000 }, { naics: '53', net: 31000 }]);

console.log('TIERS:', [classify990(42000, 35000), classify990(185000, 420000), classify990(185000, 540000, false, 2400), classify990(215000, 180000)]);
console.log('PART_IX_PASS:', { tot: $(p9Pass.tot), prog: $(p9Pass.prog), mg: $(p9Pass.mg), fund: $(p9Pass.fund), drift: $(p9Pass.drift), p: pct(p9Pass.progPct), m: pct(p9Pass.mgPct), f: pct(p9Pass.fundPct), eff: $(p9Pass.fundEff) });
console.log('PART_IX_FAIL:', { prog: $(p9Fail.prog), mg: $(p9Fail.mg), fund: $(p9Fail.fund), p: pct(p9Fail.progPct), m: pct(p9Fail.mgPct), f: pct(p9Fail.fundPct), eff: $(p9Fail.fundEff) });
console.log('SCHED_A_II:', { base: { cap2: $(sA2Base.cap2), excess: $(sA2Base.excess), pub: $(sA2Base.pubSup), naive: pct(sA2Base.naive), act: pct(sA2Base.ratio), st: sA2Base.status }, stress: { excess: $(sA2Stress.excess), pub: $(sA2Stress.pubSup), act: pct(sA2Stress.ratio), st: sA2Stress.status } });
console.log('SCHED_A_III:', { tot: $(sA3.totSup), pub: $(sA3.pubSup), pubPct: pct(sA3.pubRatio), inv: $(sA3.invSup), invPct: pct(sA3.invRatio), st: sA3.status });
console.log('ASC958:', { endU: $(asc.endU), endR: $(asc.endR), endT: $(asc.endT), drift: $(asc.drift), liqU: $(asc.liqU), mos: asc.monthsRes.toFixed(2) });
console.log('UBIT:', Object.fromEntries(Object.entries(ubit).map(([k, v]) => [k, $(v)])));
```

## 4. Verified 2026 Form 990, Schedule A, ASC 958 & UBIT Tie-Out

**Form 990 Part IX Functional Expense Allocation (`$2,000,000.00` Total, `$1,450,000.00` Contributed Support, `Drift === $0.00`):**

| Part IX Scenario | Program (`Col B`) | M&G (`Col C`) | Fundraising (`Col D`) | Ratios (`P / M / F`) | Fund Eff. | Status |
| :--- | ---: | ---: | ---: | :---: | ---: | :--- |
| **SOP 98-2 Pass (`$140K` Joint Prog.)** | **`$1,538,200.00`** | `$276,600.00` | `$185,200.00` | **`76.91%` / `13.83%` / `9.26%`** | **`$0.13`** | **PASS (`>= 75%`)** |
| **SOP 98-2 Fail (`100%` Fundraising)** | **`$1,398,200.00`** | `$276,600.00` | **`$325,200.00`** | **`69.91%` / `13.83%` / `16.26%`** | **`$0.22`** | **FLAG (`< 70%`)** |

**Schedule A 5-Year Public Support Test (`Part II 2% Cap` vs. `Part III 33.33% Investment Cap`):**

| Schedule A Test Scenario | 5-Yr Total Support | Exclusion / Cap Hit | Qualifying Numerator | Naive vs. Actual % | Outcome |
| :--- | ---: | ---: | ---: | :---: | :--- |
| **Part II Base (`$1.18M` + `$140K` Donors)** | `$2,400,000.00` | `$1,224,000.00` (`$48K` cap) | `$936,000.00` | `90.00%` -> **`39.00%`** | **PASS (`>= 33.33%`)** |
| **Part II Stress (`$1.18M` + `$360K` Donors)** | `$2,400,000.00` | `$1,444,000.00` (`$48K` cap) | `$716,000.00` | `90.00%` -> **`29.83%`** | **10% Facts & Circ.** |
| **Part III Endowment Heavy (`§509(a)(2)`)** | `$2,000,000.00` | `$710,000.00` Inv.+UBTI | `$1,160,000.00` Pub. | `58.00%` Pub / **`35.50%` Inv** | **FAIL (`> 33.33%` Inv)** |

- **Form 990 Tier Edge Case:** `$185,000.00` receipts with `$420,000.00` assets qualifies for **Form 990-EZ**, whereas `$185,000.00` receipts with **`$540,000.00`** assets triggers **Full Form 990** (plus **Form 990-T** if gross UBI `$2,400.00 >= $1,000.00`).
- **ASC 958 Net Assets Rollforward (`Drift === $0.00`):** Beginning `$920,000.00` `NAWDR` + `$1,310,000.00` unrestricted revenue + `$490,000.00` released - `$2,000,000.00` expenses = **`$720,000.00`** ending `NAWDR`; beginning `$680,000.00` `NAWR` + `$540,000.00` restricted gifts + `$35,000.00` restricted investment return - `$490,000.00` released = **`$765,000.00`** ending `NAWR`; total net assets = **`$1,485,000.00`**. Subtracting `$410,000.00` unrestricted Net PP&E leaves **`$310,000.00`** liquid reserve = **`1.86 months`** (below the `3.0`-month target).
- **IRC §512(a)(6) UBIT Siloing (`NAICS 54 +$124K`, `NAICS 72 -$48K`, `NAICS 53 +$31K`):** Naive netting yields `$107,000.00` net (`$22,260.00` tax after `$1,000` deduction at `21%`); statutory siloing taxes **`$154,000.00`** (`$155,000.00 - $1,000.00`) = **`$32,340.00`**—a **`+$10,080.00`** siloing surcharge with **`$48,000.00`** NOL locked to `NAICS 72`.

> *Disclaimer: Technical educational and preparation reference for IRS Form 990/990-EZ/990-N/990-T, Part IX functional allocation, Schedule A public support testing, ASC 958, and IRC §512(a)(6) only—not CPA, audit, tax, or legal advice. Confirm unusual-grant exclusions, state charitable solicitation filings, and final Form 990 schedules with a qualified nonprofit CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [form990-nonprofit-schedule-a-cli](https://github.com/hanzili/form990-nonprofit-schedule-a-cli) and the browser-local nonprofit compliance workbench [Nonprofit990Sheet](https://form990.hanzilla.co) alongside the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these Part IX allocations, 5-year Schedule A public-support tests, ASC 958 rollforwards, and §512(a)(6) UBIT silo checks client-side.*
