---
title: 'Engineering a 2026 Surety-Ready ASC 606 Construction WIP Schedule in JavaScript: Non-Netted BIE/CIEB, Uninstalled Materials, Loss Accrual & Job-Borrow Math'
published: true
tags: [nodejs, construction, accounting, finance]
description: 'Deterministic 2026 construction WIP schedule & surety underwriting engine in JavaScript: ASC 606 Cost-to-Cost % Complete, strict non-netted BIE (overbilling) and CIEB (underbilling) balance sheet presentation, ASC 606-10-55-21(b) uninstalled stored materials zero-margin carve-out, ASC 605-35 immediate 100% loss contract accrual, and Job-Borrow / Profit Fade / 10x bonding capacity red flags.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/46-2026-surety-asc-606-construction-wip-non-netted-bie-cieb-loss-accrual-math.md'
---

**Contractor Work-in-Progress (WIP) spreadsheets** get rejected by surety underwriters and construction CPAs across four GAAP errors: **illegally netting** **Billings in Excess of Costs (`BIE` / Overbilling)** against **Costs in Excess of Billings (`CIEB` / Underbilling)** across different contracts—hiding hundreds of thousands in liabilities while inflating the Current Ratio; leaving **uninstalled stored materials** inside the Cost-to-Cost `% Complete` numerator and booking phantom gross profit on equipment sitting in a laydown yard; amortizing a losing contract's deficit over `% Complete` instead of booking **ASC 605-35-25-45's immediate `100%` loss accrual**; and missing **Job-Borrow** (`BIE > Cash`) and **Profit Fade** red flags that freeze a contractor's surety bonding program. Running WIP schedules locally keeps job-cost ledgers, owner billings, and bank/surety covenants private.

## 1. ASC 606 Cost-to-Cost `% Complete`, Stored Materials Carve-Out & Non-Netted BIE/CIEB

Under **ASC 606-10-25** and **ASC 606-10-55-21(b)**, percentage-of-completion revenue is measured contract-by-contract using only **approved** change orders and excluding **uninstalled stored materials (`U`)** from progress-toward-completion so stored equipment carries **`0%` margin** (`Revenue = Cost = U`) until installed:

```text
ASC 606 Contract-Level WIP & Stored Materials Carve-Out Equations
  RevisedContract_j  = OriginalContract_j + ApprovedChangeOrders_j   // Exclude unapproved COs
  TotalEstCost_j     = CostsIncurred_j + EstCostToComplete_j
  PctComplete_j      = min(1, (CostsIncurred_j - U_j) / (TotalEstCost_j - U_j))
  EarnedRevenue_j    = round((RevisedContract_j - U_j) * PctComplete_j + U_j)

Strict Non-Netted Contract Asset / Liability Split (ASC 606-10-45-1 to 45-4)
  CIEB_j (Underbill) = max(0, EarnedRevenue_j - BilledToDate_j)      // Current Asset
  BIE_j  (Overbill)  = max(0, BilledToDate_j  - EarnedRevenue_j)     // Current Liability
  Balance Sheet Rule : Report sum(CIEB_j) and sum(BIE_j) SEPARATELY; NEVER net across contracts!
```

On `Job 102` (`$2.5M` Hospital HVAC contract with `$300,000` of uninstalled rooftop chillers on site), naive Cost-to-Cost computes `$1,100,000 / $2,000,000 = 55.00%` (`$1,375,000.00` earned, `$275,000.00` GP). Applying **ASC 606-10-55-21(b)** excludes `$300,000` from numerator, denominator, and contract price: `$800,000 / $1,700,000 = 47.06%`, yielding **`$1,335,294.12`** earned revenue and **`$235,294.12`** GP—stripping **`$39,705.88`** of phantom profit immediately!

```text
2026 Surety-Ready Construction WIP & Underwriting Pipeline
 ├─ 1. ASC 606 PoC:    Approved COs Only -> Carve Out Stored Materials (0% Margin) -> Earned Rev
 ├─ 2. Non-Netted BS:  Per-Contract CIEB (Asset) vs BIE (Liability) -> Zero Cross-Job Netting
 ├─ 3. ASC 605-35:     Detect TotalEstCost > RevisedContract -> Immediate 100% Loss Provision
 └─ 4. Surety Flags:   Job-Borrow (BIE > Cash) | Profit Fade (bps) | 10x Adjusted WC Bonding Cap
```

## 2. ASC 605-35 Immediate 100% Loss Accrual, Job-Borrow & Profit Fade Red Flags

- **ASC 605-35-25-45 Immediate 100% Loss Contract Accrual:** Whenever `ProjectedGP_j = RevisedContract_j - TotalEstCost_j < 0`, GAAP mandates recognizing **`100%`** of the full projected loss in the current period, regardless of `% Complete`:

```text
ASC 605-35 Loss Provision & Surety Underwriting Formulas
  LossProvision_j  = ProjectedGP_j < 0 ? max(0, (EarnedRevenue_j - CostsIncurred_j) - ProjectedGP_j) : 0
  JobBorrow        = max(0, sum(BIE_j) - UnrestrictedCash)           // Cash / BIE < 1.00x = RED FLAG
  ProfitFade_j     = OrigBidGP_j - CurrentProjectedGP_j              // > 200 bps erosion = RED FLAG
  AdjustedWC       = (CurrentAssets - CurrentLiabilities) - AR_Over90Days
  BondingCap_10x   = 10 * AdjustedWC                                 // Compare vs Remaining Backlog
```

  On `Job 103` (`$1.5M` contract, `$1.68M` revised est. cost -> `-$180,000.00` total loss at `40.00%` complete), standard PoC captures only `-$72,000.00` to date (`$600K - $672K`), forcing an immediate **`$108,000.00`** Current Liability loss provision so booked GP drops straight to **`-$180,000.00`**.
- **Why Netting BIE/CIEB Distorts Surety Underwriting:** Across the 4-job portfolio below, gross `CIEB` is **`$455,294.12`** and gross `BIE` is **`$450,000.00`** (net difference only `$5,294.12`). Even with the `$108,000` loss accrual booked, illegally netting `BIE` against `CIEB` removes `$450,000.00` from both sides of the balance sheet, artificially inflating the **Current Ratio** from **`1.22x`** to **`1.31x`** (and to **`1.44x`** if the `$108K` loss provision is also missed!). Worse, netting conceals **`$140,000.00` of Job Borrow** (`$450K` BIE vs. `$310K` Cash -> `0.69x` coverage) and **`123.96%` Underbilling-to-Working-Capital concentration**.

## 3. Runnable Node.js 2026 Surety ASC 606 Construction WIP Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

export function computeWip(jobs, cash, otherCA, otherCL, arOver90 = 0) {
  let totC = 0, totE = 0, totInc = 0, totEarn = 0, totBill = 0, totCieb = 0, totBie = 0;
  let totLoss = 0, totGp = 0, totBacklog = 0, totOrigGp = 0, totCurrGp = 0, totNaiveGp = 0;

  const rows = jobs.map((j) => {
    const revC = r2(j.orig + j.co), totCost = r2(j.inc + j.ctc), u = j.stored || 0;
    const naivePct = Math.min(1, j.inc / totCost), naiveEarn = r2(revC * naivePct), naiveGp = r2(naiveEarn - j.inc);
    const p = Math.min(1, (j.inc - u) / (totCost - u));
    const earned = r2((revC - u) * p + u);
    const cieb = earned > j.billed ? r2(earned - j.billed) : 0;
    const bie = j.billed > earned ? r2(j.billed - earned) : 0;
    const projGp = r2(revC - totCost), gpPre = r2(earned - j.inc);
    const lossAccr = projGp < 0 ? Math.max(0, r2(gpPre - projGp)) : 0;
    const gpBooked = r2(gpPre - lossAccr), backlog = r2(revC - earned);
    const origGp = r2(j.orig - j.origCost), fade = r2(origGp - projGp);
    const fadeBps = Math.round(((origGp / j.orig) - (projGp / revC)) * 10000);

    totC = r2(totC + revC); totE = r2(totE + totCost); totInc = r2(totInc + j.inc);
    totEarn = r2(totEarn + earned); totBill = r2(totBill + j.billed); totCieb = r2(totCieb + cieb);
    totBie = r2(totBie + bie); totLoss = r2(totLoss + lossAccr); totGp = r2(totGp + gpBooked);
    totBacklog = r2(totBacklog + backlog); totOrigGp = r2(totOrigGp + origGp);
    totCurrGp = r2(totCurrGp + projGp); totNaiveGp = r2(totNaiveGp + naiveGp);
    return { job: j.job, revC, totCost, p, earned, billed: j.billed, cieb, bie, lossAccr, gpBooked, backlog, fade, fadeBps, naivePct, naiveEarn, naiveGp };
  });

  const caProp = r2(cash + otherCA + totCieb), clProp = r2(otherCL + totBie + totLoss);
  const wcProp = r2(caProp - clProp), crProp = caProp / clProp;
  const netUnder = Math.max(0, r2(totEarn - totBill)), netOver = Math.max(0, r2(totBill - totEarn));
  const caNet = r2(cash + otherCA + netUnder), clNetOnly = r2(otherCL + netOver + totLoss), clNetNoLoss = r2(otherCL + netOver);
  const adjWc = r2(wcProp - arOver90), bondCap = r2(adjWc * 10);
  return {
    rows,
    tot: { totC, totE, totInc, totEarn, totBill, totCieb, totBie, totLoss, totGp, totBacklog, totFade: r2(totOrigGp - totCurrGp), totNaiveGp },
    bs: {
      caProp, clProp, wcProp, crProp, crNetOnly: caNet / clNetOnly, crNetNoLoss: caNet / clNetNoLoss, wcNetNoLoss: r2(caNet - clNetNoLoss),
      adjWc, bondCap, backlogExcess: r2(totBacklog - bondCap), jobBorrow: Math.max(0, r2(totBie - cash)), cashToBie: cash / totBie, ciebToWc: totCieb / wcProp,
    },
  };
}

const jobs = [
  { job: '101 Civic MEP', orig: 3000000, co: 200000, origCost: 2460000, inc: 1560000, ctc: 1040000, billed: 2340000, stored: 0 },
  { job: '102 Hospital HVAC', orig: 2500000, co: 0, origCost: 2000000, inc: 1100000, ctc: 900000, billed: 1120000, stored: 300000 },
  { job: '103 Bridge Deck', orig: 1500000, co: 0, origCost: 1320000, inc: 672000, ctc: 1008000, billed: 630000, stored: 0 },
  { job: '104 Data Conduit', orig: 2000000, co: 0, origCost: 1640000, inc: 1230000, ctc: 410000, billed: 1260000, stored: 0 },
];
const w = computeWip(jobs, 310000, 1240000, 1080000, 140000);
const j2 = w.rows[1];

console.log('JOBS:', w.rows.map((r) => ({ job: r.job, pct: pct(r.p), earned: $(r.earned), cieb: $(r.cieb), bie: $(r.bie), loss: $(r.lossAccr), gp: $(r.gpBooked), backlog: $(r.backlog), fade: $(r.fade), bps: r.fadeBps })));
console.log('JOB102_STORED:', { naivePct: pct(j2.naivePct), naiveEarn: $(j2.naiveEarn), naiveGp: $(j2.naiveGp), ascPct: pct(j2.p), ascEarn: $(j2.earned), ascGp: $(j2.gpBooked), removed: $(j2.naiveGp - j2.gpBooked) });
console.log('TOTALS:', Object.fromEntries(Object.entries(w.tot).map(([k, v]) => [k, $(v)])));
console.log('SURETY_BS:', { caProp: $(w.bs.caProp), clProp: $(w.bs.clProp), wcProp: $(w.bs.wcProp), crProp: `${w.bs.crProp.toFixed(2)}x`, crNetOnly: `${w.bs.crNetOnly.toFixed(2)}x`, crNetNoLoss: `${w.bs.crNetNoLoss.toFixed(2)}x`, wcNetNoLoss: $(w.bs.wcNetNoLoss), adjWc: $(w.bs.adjWc), bondCap: $(w.bs.bondCap), excess: $(w.bs.backlogExcess), jobBorrow: $(w.bs.jobBorrow), cashToBie: `${w.bs.cashToBie.toFixed(2)}x`, ciebToWc: pct(w.bs.ciebToWc) });
```

## 4. Verified 2026 Surety ASC 606 Construction WIP & Red-Flag Tie-Out

**4-Job Active Contractor WIP Schedule (`$9,200,000.00` Revised Contracts, `$7,920,000.00` Total Est. Cost):**

| Job | `% Comp.` | Earned Rev. | Billed | **CIEB (Asset)** | **BIE (Liab.)** | Loss Accrual | **Booked GP** | Profit Fade (`bps`) |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **101 Civic MEP** | `60.00%` | `$1,920,000.00` | `$2,340,000.00` | `$0.00` | **`$420,000.00`** | `$0.00` | `$360,000.00` | `-$60,000.00` (`-75`) |
| **102 Hospital HVAC (`$300K` Stored)** | **`47.06%`** | `$1,335,294.12` | `$1,120,000.00` | **`$215,294.12`** | `$0.00` | `$0.00` | `$235,294.12` | `$0.00` (`0`) |
| **103 Bridge Deck (Loss Job)** | `40.00%` | `$600,000.00` | `$630,000.00` | `$0.00` | **`$30,000.00`** | **`$108,000.00`** | **`-$180,000.00`** | **`+$360,000.00` (`+2,400`)** |
| **104 Data Conduit** | `75.00%` | `$1,500,000.00` | `$1,260,000.00` | **`$240,000.00`** | `$0.00` | `$0.00` | `$270,000.00` | `$0.00` (`0`) |
| **Portfolio Total (Backlog `$3,844,705.88`)** | — | **`$5,355,294.12`** | `$5,350,000.00` | **`$455,294.12`** | **`$450,000.00`** | **`$108,000.00`** | **`$685,294.12`** | **`+$300,000.00`** |

- **GAAP Gross Profit Haircut:** Naive PoC books `$833,000.00` GP across the portfolio; carving out `Job 102` stored materials (`-$39,705.88`) plus booking `Job 103`'s immediate ASC 605-35 loss accrual (`-$108,000.00`) cuts booked GP by **`-$147,705.88`** to **`$685,294.12`**.

**Balance Sheet Distortion & Surety Underwriting Diagnostics (`$310K` Cash, `$1.24M` Other CA incl. `$140K >90d` AR, `$1.08M` Other CL):**

| Reporting Presentation / Surety Metric | Value | Benchmark / Status |
| :--- | ---: | :--- |
| **Proper Non-Netted ASC 606 + ASC 605-35** | CA `$2,005,294.12` / CL `$1,638,000.00` / WC **`$367,294.12`** | Current Ratio **`1.22x`** (GAAP compliant) |
| **Buggy Netted BIE/CIEB (With vs. Without Loss Accrual)** | CR **`1.31x`** (Pure Net) / CR **`1.44x`** & WC `$475,294.12` (No Loss) | **ILLEGAL NETTING** (Hides `$450K` BIE & `$450K` CIEB) |
| **Job-Borrow Exposure (`BIE - Unrestricted Cash`)** | **`$140,000.00`** (`Cash / BIE = 0.69x`) | **RED FLAG (`< 1.00x`)** — spent customer prepayments |
| **Underbilling Concentration (`CIEB / Working Capital`)** | **`123.96%`** (`$455,294.12 / $367,294.12`) | **RED FLAG (`> 25%`)** — verify unapproved COs |
| **Surety Adjusted WC (`-$140K >90d` AR) & `10x` Bonding Cap** | Adj. WC **`$227,294.12`** -> Cap **`$2,272,941.20`** | **OVER-EXTENDED (`+$1,571,764.68` over cap)** vs. `$3,844,705.88` Backlog |

> *Disclaimer: Technical educational and preparation reference for ASC 606 percentage-of-completion WIP schedules, ASC 605-35 loss accruals, and surety financial ratio analysis only—not CPA, audit, legal, or surety underwriting advice. Confirm unapproved change-order probability, retainage classification, and bonding-program multipliers with your construction CPA and surety broker.*

*Author disclosure: I maintain the browser-local construction WIP and surety workbench [ConstructionWIPSheet](https://wipschedule.hanzilla.co) and its zero-dependency MIT Node.js CLI [asc606-construction-wip-surety-cli](https://github.com/hanzili/asc606-construction-wip-surety-cli) alongside the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these non-netted BIE/CIEB schedules, stored-material carve-outs, ASC 605-35 loss accruals, and Job-Borrow checks client-side.*
