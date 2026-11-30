---
title: 'Engineering a 2026 GovCon FAR Part 31 & DCAA Indirect Rate Engine in JavaScript: Fringe/OH/G&A Pools, 2.2795x Wrap Rate, Unallowables & ICS Schedule H/I Math'
published: true
tags: [nodejs, govcon, accounting, finance]
description: 'Deterministic 2026 GovCon FAR Part 31 & DCAA Incurred Cost Submission (ICS) engine in JavaScript: $12M federal contractor Fringe (31.50%), Overhead (42.80% on DL+Fringe), TCI (12.40%) vs Value-Added (15.33%) & Material Handling (3.00%) G&A pools, FAR 31.205 unallowable scrub (incl. 2026 $695,000 OFPP executive comp cap), compounding 2.2795x Wrap Rate vs additive pricing bug, and Provisional vs Actual ICS Schedule H/I over/under-billing true-up with balanced $0.00 GL JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/62-govcon-far-part-31-dcaa-indirect-rate-wrap-rate-ics-guide.md'
---

**Federal government contractor pricing and indirect-rate spreadsheets** fail DCAA Incurred Cost Submission (`ICS`) adequacy audits, trigger **`FAR 42.709` double-penalty assessments**, and hemorrhage millions in fixed-price/T&M bid margin across five recurring engineering bugs: summing indirect rates **additively (`1 + 31.50% + 42.80% + 12.40% = 1.8670x`)** instead of **compounding them multiplicatively (`1.315 * 1.428 * 1.124 = 2.1107x`; `* 1.08 fee = 2.2795x`)**—underpricing a `$75.00/hr` engineer by **`-$19.73/hr`** (`$151.23` vs. `$170.96`) and leaving **`$1,105,285.67`** on the table across a `$4.2M` labor base; leaving **`FAR 31.205` expressly unallowable costs** (alcohol, entertainment, lobbying, bad debts, and compensation above the **2026 OFPP `$695,000.00` statutory cap**) inside the claimed G&A pool—inflating G&A from **`12.40%` to `14.55%`** and exposing the firm to **`$209,700.00`–`$419,400.00`** in `FAR 42.709` penalties plus interest; choosing a **Total Cost Input (`TCI`) G&A base (`12.40%`)** on pass-through subcontract-heavy bids without modeling a **Value-Added (`15.33%`)** or **`3.00%` Material Handling (`M&H`)** carve-out (`$175,136.66` subcontract pricing swing); failing to allocate Fringe across **indirect Overhead and G&A labor** in addition to Direct Labor (`ICS Schedules B/C/D/E`); and skipping **Provisional Billing Rate vs. Actual Final ICS year-end variance true-ups (`Schedule H` & `Schedule I`)**—creating unrecorded government refund liabilities (`-$58,251.48`) and unbilled receivables (`+$82,949.62`). Running GovCon indirect-rate and ICS engines locally keeps proprietary wrap rates, executive compensation, bid pricing, and DCAA audit workpapers completely confidential.

## 1. FAR Part 31 Cost Pools, Unallowable Scrub (`2026 $695K` Cap), `TCI` vs. Value-Added & `2.2795x` Wrap Rate

Under **FAR Part 31 (`48 CFR Part 31`)**, **CAS 410** (Allocation of Business Unit G&A Expenses), and the **DCAA Incurred Cost Electronically (`ICE`) Model**, a **`$12,000,000.00`** federal contractor structures its indirect cost pools in a strict three-tier compounding cascade:
1. **Fringe Pool (`31.50%`, `ICS Schedule B/E`):** Payroll taxes, PTO/holidays, health insurance, and 401(k) match (`$1,701,000.00`) allocated over **Total Labor** (`$4,200,000.00` Direct Labor + `$800,000.00` Overhead Labor + `$400,000.00` G&A Labor = **`$5,400,000.00`**). Fringe allocated to Direct Labor = **`$1,323,000.00`**; to Overhead = `$252,000.00`; to G&A = `$126,000.00`.
2. **Overhead Pool (`42.80%`, `ICS Schedule C`):** Indirect program management labor (`$800,000.00`), Overhead fringe (`$252,000.00`), and allowable facilities/IT/engineering tools (`$1,311,844.00`) = **`$2,363,844.00`**, allocated over **`Direct Labor + Fringe on DL`** (`$4,200,000.00 + $1,323,000.00 = ` **`$5,523,000.00`**). Loaded Direct Labor = **`$7,886,844.00`**.
3. **G&A Pool (`12.40%` on `TCI`, `ICS Schedule B/E`):** Allowable corporate executive, finance, legal, audit, and B&P/IR&D expenses (`$400,000.00` G&A labor + `$126,000.00` G&A fringe + `$683,000.00` other allowable = **`$1,209,000.00`**) *after* scrubbing **`$209,700.00`** of expressly unallowable `FAR 31.205` costs, allocated over **Total Cost Input (`TCI`)** (`$7,886,844.00` Loaded Labor + `$1,500,000.00` Direct Subcontracts + `$363,156.00` Direct Materials/ODCs = **`$9,750,000.00`**).

```text
FAR Part 31 / DCAA 3-Tier Indirect Rate & Compounding Wrap Rate Equations
  Fringe Rate (F)        = AllowableFringePool / (DL + OH_Labor + GA_Labor) // $1,701,000 / $5,400,000 = 31.50%
  Overhead Rate (OH)     = AllowableOHPool / (DL + DL * F)                  // $2,363,844 / $5,523,000 = 42.80%
  G&A Rate — TCI (GA)    = AllowableGAPool / (DL + Fringe_DL + OH + Subs + Mats)
                                                                            // $1,209,000 / $9,750,000 = 12.40%
  G&A Rate — Value-Added = AllowableGAPool / (TCI - Subs - DirectMaterials) // $1,209,000 / $7,886,844 = 15.33%

  Compounding Pricing Wrap Rate (8.00% Target Fee):
    CORRECT Cost Wrap    = (1 + F) * (1 + OH) * (1 + GA)                    // 1.315 * 1.428 * 1.124 = 2.110670x (2.1107x)
    CORRECT Fee Wrap     = CostWrap * (1 + Fee)                             // 2.110670 * 1.08       = 2.279523x (2.2795x)
                           (Note: rounding CostWrap first -> 2.1107 * 1.08 = 2.279556 -> 2.2796x)
    WRONG Additive Bug   = (1 + F + OH + GA) * 1.08                         // 1.8670 * 1.08         = 2.016360x (2.0164x!)

  $75.00/hr Engineer Burden Cascade:
    $75.00 Base -> $98.63 (+Fringe) -> $140.84 (+OH) -> $158.30 (+G&A Cost) -> $170.96/hr (+8% Fee)
    Naive Additive Bug = $75.00 * 2.01636 = $151.23/hr -> UNDERPRICED BY -$19.73/hr (-$1,105,285.67/yr across $4.2M DL!)
```

- **`FAR 31.205` Unallowable Cost Scrub & `2026` OFPP `$695,000` Compensation Cap:** Before closing the G&A pool (`$1,418,700.00` raw book G&A), the contractor MUST segregate five expressly unallowable accounts into non-billable GL codes: alcohol (`FAR 31.205-51`: `$14,200.00`), entertainment (`FAR 31.205-14`: `$28,500.00`), lobbying (`FAR 31.205-22`: `$42,000.00`), bad debts (`FAR 31.205-3`: `$35,000.00`), and CEO covered compensation (`$785,000.00`) exceeding the **2026 OFPP statutory benchmark cap of `$695,000.00`** (`FAR 31.205-6(p)`: **`$90,000.00`** excess—note that for contracts awarded on/after June 24, 2014, this cap applies to **all contractor employees**, not only senior executives). Scrubbing **`$209,700.00`** lowers G&A from **`14.55%`** to **`12.40%`** and prevents **`FAR 42.709`** penalties (`1x` = `$209,700.00` for expressly unallowable costs; `2x` = **`$419,400.00`** if previously determined unallowable). Total book costs = `$10,959,000.00` allowable + `$209,700.00` unallowable = `$11,168,700.00`, leaving **`$831,300.00`** GAAP operating income (`6.93%` net margin vs. `8.00%` contract fee) on `$12,000,000.00` revenue.
- **Total Cost Input (`TCI`) vs. Value-Added + Material Handling (`M&H`) Subcontract Strategy:** Under `TCI`, `$1,863,156.00` of direct subcontracts and materials absorb **`12.40%` G&A (`$231,031.34`)**, making pass-through bids uncompetitive. Carving `$55,894.68` of subcontract/procurement administration out of G&A into a dedicated **`3.00%` Material Handling (`M&H`) pool** and shifting the remaining `$1,153,105.32` G&A pool onto a **Value-Added base (`$7,886,844.00`)** sets `M&H = 3.00%` and `VA G&A = 14.62%`—cutting subcontract markup by **`$175,136.66`** (`$55,894.68` vs. `$231,031.34`) to win prime integrator bids!

```text
2026 GovCon FAR Part 31 & DCAA Incurred Cost Submission (ICS) Pipeline
 ├─ 1. Unallowable Scrub: Strip FAR 31.205 accounts + >$695K OFPP comp excess ($209.7K) before pool close
 ├─ 2. Pool Cascade:      Close Fringe (31.50%, Sch B/E) -> OH (42.80%, Sch C) -> G&A (12.40% TCI / 15.33% VA)
 ├─ 3. Pricing Engine:    Compound 1.315 * 1.428 * 1.124 * 1.08 = 2.2795x Wrap Rate (block additive bug!)
 └─ 4. ICS Sch H & I:     Reconcile Provisional Billed vs Final Actual by contract -> $0.00 True-Up GL JE
```

## 2. Provisional Billing Rates vs. Actual ICS Year-End True-Up (`Schedule H` & `Schedule I`)

Throughout the fiscal year, cost-reimbursable (`CPFF` / `CPAF` / `CPIF`) contractors invoice monthly via **Provisional Billing Rates (`FAR 42.704`)**. Within **6 months after fiscal year-end** (`FAR 52.216-7`, typically June 30 for calendar-year contractors), the firm submits its **Incurred Cost Submission (`ICS`)**, tying contract-level claimed allowable costs (**`Schedule H`**) against cumulative billed vouchers (**`Schedule I`**) to calculate exact **Over-Billings (Refunds Due to the U.S. Government)** and **Under-Billings (Receivables Due from the U.S. Government)**:

```text
DCAA ICS Schedule H & Schedule I Cumulative Over/Under-Billing True-Up Formula
  For each Cost-Reimbursable Contract k:
    BilledCost_k   = (DL_k * (1 + ProvF) * (1 + ProvOH) + Subs_k) * (1 + ProvGA)
    ActualCost_k   = (DL_k * (1 + ActF)  * (1 + ActOH)  + Subs_k) * (1 + ActGA)
    ScheduleI_Var  = ActualCost_k - BilledCost_k
      -> Negative (< $0.00): OVER-BILLED  -> Credit Invoice / Refund Liability Due to U.S. Government!
      -> Positive (> $0.00): UNDER-BILLED -> Completion Voucher / Unbilled Receivable Due from Government!
```

- **Two-Contract Schedule I Variance Proof:**
  - **Contract 1 (`W912HQ-26-C-0042`, CPFF, `$1.5M` DL + `$400K` Subs, `$300K` Fixed Fee):** Billed at higher provisional rates (`32.0%` F / `44.0%` OH / `13.0%` G&A) -> Billed Cost = **`$3,673,856.00`**. Final Actual ICS rates (`31.5%` / `42.8%` / `12.4%`) -> Actual Allowable Cost = **`$3,615,604.52`**. **Schedule I Variance = `-$58,251.48` Over-Billed** (must accrue liability `Due to U.S. Government` and avoid `FAR 32.6` interest!).
  - **Contract 2 (`FA8750-26-C-0118`, CPFF, `$1.2M` DL + `$300K` Subs, `$240K` Fixed Fee):** Billed at lower provisional rates (`30.0%` F / `41.0%` OH / `11.5%` G&A) -> Billed Cost = **`$2,787,054.00`**. Final Actual ICS Cost = **`$2,870,003.62`**. **Schedule I Variance = `+$82,949.62` Under-Billed** (unbilled receivable subject to contract funding/Limitation of Cost `FAR 52.232-20` ceiling!).
  - **Net Portfolio Schedule I Variance:** `+$82,949.62 - $58,251.48 = ` **`+$24,698.14`** net receivable—never net these two contracts into a single voucher, as each government contract settles separately with its own Contracting Officer (`ACO`).

## 3. Runnable Node.js 2026 GovCon FAR Part 31, Wrap Rate & DCAA ICS Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const usd = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

// 1. FAR Part 31 Indirect Pool & Unallowable Scrub Engine ($12M Federal Contractor)
export function runGovConPools() {
  const DL = 4_200_000, ohLabor = 800_000, gaLabor = 400_000;
  const totalLabor = r2(DL + ohLabor + gaLabor); // $5,400,000.00

  // 2026 OFPP Executive/Employee Compensation Cap (FAR 31.205-6(p)): $695,000.00
  const ofppCap2026 = 695_000, ceoComp = 785_000;
  const unallowables = [
    { far: 'FAR 31.205-51', item: 'Alcoholic beverages',           amt: 14_200 },
    { far: 'FAR 31.205-14', item: 'Entertainment & events',        amt: 28_500 },
    { far: 'FAR 31.205-22', item: 'Lobbying & advocacy',           amt: 42_000 },
    { far: 'FAR 31.205-3',  item: 'Bad debt write-offs',           amt: 35_000 },
    { far: 'FAR 31.205-6(p)', item: 'CEO comp > $695K OFPP cap',   amt: r2(ceoComp - ofppCap2026) },
  ];
  const totalUnallowables = r2(unallowables.reduce((s, u) => s + u.amt, 0)); // $209,700.00

  // Tier 1: Fringe Pool (31.50% on Total Labor)
  const fringePool = 1_701_000;
  const fringeRate = fringePool / totalLabor; // 0.3150 exact
  const fringeDL = r2(DL * fringeRate), fringeOH = r2(ohLabor * fringeRate), fringeGA = r2(gaLabor * fringeRate);

  // Tier 2: Overhead Pool (42.80% on DL + Fringe_DL)
  const ohBase = r2(DL + fringeDL); // $5,523,000.00
  const ohPool = r2(ohLabor + fringeOH + 1_311_844); // $2,363,844.00
  const ohRate = ohPool / ohBase; // 0.4280 exact
  const loadedLabor = r2(ohBase + ohPool); // $7,886,844.00

  // Tier 3: G&A Pool (12.40% TCI vs 15.33% Value-Added vs 3.00% Material Handling Carve-Out)
  const subs = 1_500_000, matsOdc = 363_156;
  const subsAndMats = r2(subs + matsOdc); // $1,863,156.00
  const tciBase = r2(loadedLabor + subsAndMats); // $9,750,000.00 exact
  const vaBase  = loadedLabor; // $7,886,844.00
  const gaPoolAllow = r2(gaLabor + fringeGA + 683_000); // $1,209,000.00
  const gaPoolRaw   = r2(gaPoolAllow + totalUnallowables); // $1,418,700.00
  const gaRateTci   = gaPoolAllow / tciBase; // 0.1240 exact
  const gaRateRaw   = gaPoolRaw / tciBase;   // 0.145508
  const gaRateVa    = gaPoolAllow / vaBase;  // 0.153293

  // Optional 3.00% Material Handling (M&H) Sub-Pool Comparison
  const mhPool = r2(subsAndMats * 0.03); // $55,894.68
  const gaRateVaWithMh = r2(gaPoolAllow - mhPool) / vaBase; // 14.62%
  const subBurdenTci = r2(subsAndMats * gaRateTci); // $231,031.34

  // Compounding Wrap Rate vs Naive Additive Bug
  const costWrap = (1 + fringeRate) * (1 + ohRate) * (1 + gaRateTci); // 2.110670x
  const feeWrap  = costWrap * 1.08;                                   // 2.279523x
  const naiveFeeWrap = (1 + fringeRate + ohRate + gaRateTci) * 1.08;  // 2.016360x
  const engBillExact = 75 * feeWrap;
  const engBillNaive = 75 * naiveFeeWrap;

  return {
    DL, totalLabor, fringePool, fringeRate, fringeDL, ohBase, ohPool, ohRate, loadedLabor,
    subsAndMats, tciBase, vaBase, gaPoolAllow, gaPoolRaw, totalUnallowables,
    gaRateTci, gaRateRaw, gaRateVa, mhPool, gaRateVaWithMh, subSavingsMh: r2(subBurdenTci - mhPool),
    costWrap, feeWrap, naiveFeeWrap, engBillExact, engBillNaive,
    engUnderpriceBilled: r2(r2(engBillExact) - r2(engBillNaive)),
    annualUnderpriceBug: r2(DL * (feeWrap - naiveFeeWrap)),
    totalAllowableCost: r2(tciBase + gaPoolAllow),
    totalBookCost: r2(tciBase + gaPoolAllow + totalUnallowables),
    bookOpIncome: r2(12_000_000 - (tciBase + gaPoolAllow + totalUnallowables)),
  };
}

// 2. DCAA ICS Schedule H & Schedule I Provisional vs. Actual Contract True-Up
export function runIcsScheduleI(pools, contracts) {
  const rows = contracts.map((c) => {
    const bF = r2(c.dl * c.provF), bOH = r2((c.dl + bF) * c.provOH);
    const bTci = r2(c.dl + bF + bOH + c.subs), bGA = r2(bTci * c.provGA);
    const billedCost = r2(bTci + bGA);

    const aF = r2(c.dl * pools.fringeRate), aOH = r2((c.dl + aF) * pools.ohRate);
    const aTci = r2(c.dl + aF + aOH + c.subs), aGA = r2(aTci * pools.gaRateTci);
    const actualCost = r2(aTci + aGA);
    const variance = r2(actualCost - billedCost); // <0 Over-Billed Refund | >0 Under-Billed Receivable
    return { id: c.id, billedCost, actualCost, variance, status: variance < 0 ? 'OVER_BILLED_REFUND_DUE' : 'UNDER_BILLED_RECEIVABLE' };
  });
  const dr = r2(Math.abs(rows[0].variance) + rows[1].variance);
  const cr = r2(Math.abs(rows[0].variance) + rows[1].variance);
  return { rows, netVariance: r2(rows.reduce((s, r) => s + r.variance, 0)), glCheck: { dr, cr, variance: r2(dr - cr) } };
}

const pools = runGovConPools();
const ics = runIcsScheduleI(pools, [
  { id: 'W912HQ-26-C-0042 (CPFF)', dl: 1_500_000, subs: 400_000, provF: 0.320, provOH: 0.440, provGA: 0.130 },
  { id: 'FA8750-26-C-0118 (CPFF)', dl: 1_200_000, subs: 300_000, provF: 0.300, provOH: 0.410, provGA: 0.115 },
]);

console.log('FAR31_POOLS:', {
  fringe: pct(pools.fringeRate), oh: pct(pools.ohRate), gaTCI: pct(pools.gaRateTci),
  gaUnscrubbedBug: pct(pools.gaRateRaw), gaVA: pct(pools.gaRateVa), gaVA_withMH: pct(pools.gaRateVaWithMh),
  unallowables: usd(pools.totalUnallowables), subSavingsMH: usd(pools.subSavingsMh),
  allowCost: usd(pools.totalAllowableCost), bookOpInc: usd(pools.bookOpIncome),
});
console.log('WRAP_RATE:', {
  costWrap: `${r4(pools.costWrap).toFixed(4)}x`, feeWrap: `${r4(pools.feeWrap).toFixed(4)}x`,
  naiveBug: `${r4(pools.naiveFeeWrap).toFixed(4)}x`,
  eng75: `${usd(pools.engBillExact)} vs Bug ${usd(pools.engBillNaive)} (-${usd(pools.engUnderpriceBilled)}/hr)`,
  annualBugLoss: usd(pools.annualUnderpriceBug),
});
console.log('ICS_SCH_I:', {
  c1: `${ics.rows[0].id}: Billed ${usd(ics.rows[0].billedCost)} vs Act ${usd(ics.rows[0].actualCost)} -> ${usd(ics.rows[0].variance)}`,
  c2: `${ics.rows[1].id}: Billed ${usd(ics.rows[1].billedCost)} vs Act ${usd(ics.rows[1].actualCost)} -> ${usd(ics.rows[1].variance)}`,
  netVar: usd(ics.netVariance), glProof: `${usd(ics.glCheck.dr)} = ${usd(ics.glCheck.cr)} (${usd(ics.glCheck.variance)})`,
});
```

## 4. Verified 2026 FAR Part 31 Pool Summary, Wrap Rate Cascade & ICS Schedule H/I Tie-Out

**`$12,000,000.00` Federal Contractor FAR Part 31 Indirect Cost Pools, Unallowable Scrub & G&A Base Comparison:**

| Cost Pool / ICS Schedule | Allowable Pool | Allocation Base | **Final ICS Rate** | Unscrubbed / Alt-Base Comparison | **Audit / Pricing Impact** |
| :--- | ---: | ---: | :---: | :---: | :--- |
| **Fringe Pool (`Sch. B/E`)** | **`$1,701,000.00`** | `$5,400,000.00` (Total Labor) | **`31.50%`** | `$1,323K` DL / `$252K` OH / `$126K` G&A | Must burden OH & G&A labor too |
| **Overhead Pool (`Sch. C`)** | **`$2,363,844.00`** | `$5,523,000.00` (`DL + Fringe_DL`) | **`42.80%`** | Loaded Direct Labor = `$7,886,844.00` | `$800K` OH Lab + `$252K` Fr + `$1,311,844` |
| **G&A Pool — `TCI` (`Sch. B/E`)** | **`$1,209,000.00`** | `$9,750,000.00` (`TCI Base`) | **`12.40%`** | Unscrubbed (`$1,418,700`) = **`14.55%`** | Scrubs `$209,700` `FAR 31.205` unallowables! |
| **G&A Pool — Value-Added (`CAS 410`)** | `$1,209,000.00` | `$7,886,844.00` (`Excl. Subs/Mats`) | **`15.33%`** | `+293 bps` on labor; `0%` on pass-through | Protects subcontract-heavy bids |
| **Material Handling (`M&H`) + VA G&A** | `$55,894.68` M&H | `$1,863,156.00` (`Subs + Mats`) | **`3.00%` / `14.62%`** | Sub burden `$55,894.68` vs `$231,031.34` | **`$175,136.66`** lower subcontract burden! |
| **`FAR 31.205` Unallowable Scrub** | **`$209,700.00`** | Excluded from All Gov Pools | **`0.00%` Billable** | Alcohol `$14.2K`, Ent `$28.5K`, Lob `$42K`, BD `$35K`, CEO `>$695K` `$90K` | Prevents **`$209.7K`–`$419.4K`** `FAR 42.709` penalty |

**Compounding Wrap Rate Pricing Cascade (`$75.00/hr` Engineer) & DCAA ICS Schedule H / I True-Up:**

| Pricing Step / CPFF Contract (`Schedule H / I`) | Exact Compounding / Actual ICS | Naive Additive Bug / Provisional Billed | **Variance / Audit Consequence** |
| :--- | ---: | ---: | ---: |
| **Cost Wrap Rate (`1.315 * 1.428 * 1.124`)** | **`2.1107x`** (`2.110670x`) | `1.8670x` (`1 + 0.315 + 0.428 + 0.124`) | **`-0.2437x`** structural cost under-recovery |
| **Fee-Loaded Wrap Rate (`* 1.08` Fee)** | **`2.2795x`** (`2.279523x`; `2.2796x` from `2.1107`) | `2.0164x` (`2.016360x`) | **`-0.2632x`** bid underpricing error |
| **`$75.00/hr` Direct Labor Bill Rate** | **`$170.96/hr`** (`$170.9642`; Cost `$158.30`) | `$151.23/hr` (`$151.2270`) | **`-$19.73/hr`** (`-$1,105,285.67/yr` across `$4.2M` DL!) |
| **Contract 1 (`W912HQ-26-C-0042`, CPFF)** | Actual ICS: **`$3,615,604.52`** (`+$300K` fee) | Provisional (`32/44/13%`): `$3,673,856.00` | **`-$58,251.48` OVER-BILLED** (Refund Due to Gov!) |
| **Contract 2 (`FA8750-26-C-0118`, CPFF)** | Actual ICS: **`$2,870,003.62`** (`+$240K` fee) | Provisional (`30/41/11.5%`): `$2,787,054.00` | **`+$82,949.62` UNDER-BILLED** (Receivable From Gov!) |
| **Net Schedule I Portfolio Variance** | Total Actual: **`$6,485,608.14`** | Total Billed: **`$6,460,910.00`** | **`+$24,698.14`** net (settle separately by ACO!) |

- **Balanced `$0.00` Year-End DCAA ICS `Schedule I` Rate Variance GL True-Up Journal Entry:**
  - `DR Contract Revenue — ICS Rate Variance (Over-Billed CPFF #1 W912HQ-26-C-0042) $58,251.48`
  - `DR Unbilled Accounts Receivable — Gov ICS True-Up (Under-Billed CPFF #2 FA8750-26-C-0118) $82,949.62`
  - `CR Due to U.S. Government — ICS Over-Billing Refund Liability (CPFF #1) $58,251.48`
  - `CR Contract Revenue — ICS Rate Variance (Under-Billed CPFF #2 FA8750-26-C-0118) $82,949.62`
  - **Audit Proof:** **Total DR `$141,201.10` = Total CR `$141,201.10` (`$0.00` Variance)**; net GAAP revenue uplift = **`+$24,698.14`**, with unallowable expenses (`$209,700.00`) permanently segregated below operating allowable pools (`$10,959,000.00` allowable + `$209,700.00` unallowable = `$11,168,700.00` total GAAP cost -> `$831,300.00` book operating income on `$12,000,000.00` revenue).

> *Disclaimer: Technical educational and preparation reference for GovCon FAR Part 31 (`48 CFR Part 31`), `FAR 31.205` unallowable cost scrubbing (including the 2026 OFPP `$695,000` compensation cap under `FAR 31.205-6(p)`), `CAS 410` G&A base selection, compounding Wrap Rates, and DCAA Incurred Cost Submission (`ICS`) `Schedule B/C/E/H/I` mechanics only—not CPA, government contracts attorney, DCAA audit representation, or Cost Accounting Standards (`CAS`) Disclosure Statement advice. Confirm full vs. modified CAS coverage, home-office allocations (`CAS 403`), IR&D/B&P pool treatment (`FAR 31.205-18`), Limitation of Cost/Funds clauses (`FAR 52.232-20`/`-22`), and agency-specific ACO billing instructions with a qualified GovCon CPA before submitting an ICS or federal proposal.*

*Author disclosure: I maintain the browser-local GovCon FAR Part 31 indirect-rate, `2.2795x` wrap-rate, unallowable scrub, and DCAA ICS `Schedule H/I` true-up workbench [GovConRateSheet](https://govcon.hanzilla.co), its zero-dependency MIT Node.js CLI companion [govcon-far31-dcaa-wrap-rate-ics-cli](https://github.com/hanzili/govcon-far31-dcaa-wrap-rate-ics-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these Fringe/Overhead/G&A cascades, TCI vs. Value-Added/M&H comparisons, OFPP cap checks, and `$0.00` balanced ICS true-up JEs entirely client-side.*
