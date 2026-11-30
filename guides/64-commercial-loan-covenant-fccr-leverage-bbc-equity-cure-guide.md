---
title: 'Engineering a 2026 Commercial Loan Covenant & ABL Borrowing Base Engine in JavaScript: FCCR (1.62x), Senior/Total Leverage (3.15x), BBC Availability & Equity Cure Math'
published: true
tags: [nodejs, finance, credit, accounting]
description: 'Deterministic 2026 commercial credit agreement covenant & ABL Borrowing Base Certificate (BBC) engine in JavaScript: $3.2M GAAP to $3.65M Adjusted EBITDA, exact 1.62x FCCR vs 1.20x min ($744K headroom vs denominator bug), 2.60x Senior & 3.15x Total Leverage vs 3.50x max ($365K breach threshold), 85% Eligible AR (>90d, cross-aging, 20% concentration haircuts) + 50% Eligible Inventory NOLV BBC ($2.30M excess availability), and $285K Equity Cure vs $997.5K Debt Paydown math.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/64-commercial-loan-covenant-fccr-leverage-bbc-equity-cure-guide.md'
---

**DIY commercial credit agreement compliance certificates** trigger unnecessary Event-of-Default notices, misstate Asset-Based Lending (`ABL`) Borrowing Base availability by half a million dollars, and over-wire sponsor rescue capital across five recurring engineering bugs: placing **Unfinanced CapEx (`$450,000.00`) and Cash Taxes (`$320,000.00`) in the Fixed Charge Coverage Ratio (`FCCR`) denominator** instead of subtracting them from the **numerator (`Adjusted EBITDA - UFCX - Cash Taxes`)**—artificially crushing a compliant **`1.62x` FCCR down to `1.43x`** (`-0.19x` false covenant erosion); calculating **Senior (`2.60x`) and Total (`3.15x`) Leverage** without solving the **binding breach EBITDA threshold (`$3,285,000.00`, a `10.00%` / `$365,000.00` cushion)**—blindsiding CFOs when one weak quarter triggers default; applying **`85%` AR and `50%` inventory advance rates to gross ledger balances** while omitting **cross-aging taint rules (`>25%` delinquent customer balance)**, **`20%` customer concentration caps**, and **Net Orderly Liquidation Value (`NOLV`) appraisals**—creating a **`$560,000.00` phantom inventory overadvance** that triggers immediate cash dominion; **double-counting an Equity Cure injection** by both adding `$285,000.00` to LTM Adjusted EBITDA *and* netting `$285,000.00` against Debt in the cure quarter (explicitly barred by every standard syndicated credit agreement); and failing to quantify the **`3.50x` capital-efficiency spread** between an **EBITDA Equity Cure (`$285,000.00`)** and pure **Debt Paydown (`$997,500.00`)** when curing a simulated `3.83x` breach. Running loan covenant and BBC engines locally keeps lender compliance certificates, customer AR aging files, EBITDA add-backs, and equity cure simulations completely private.

## 1. Adjusted EBITDA, Exact `1.62x` FCCR Headroom & `3.15x` Senior/Total Leverage Thresholds

Middle-market syndicated credit agreements and ABL revolvers govern borrower liquidity through two tightly defined trailing-twelve-month (`LTM`) financial maintenance covenants tested quarterly on the **Compliance Certificate**:
1. **Adjusted EBITDA (`$3,650,000.00`):** Starts from GAAP LTM EBITDA (**`$3,200,000.00`**) plus credit-agreement-permitted add-backs totaling **`+$450,000.00`**: non-cash stock-based compensation (`$140,000.00`, uncapped), sponsor management fees (`$100,000.00`, permitted), and documented one-time restructuring/M&A integration expenses (`$210,000.00`, verified below the standard `15%` pre-cap EBITDA ceiling of `$516,000.00`).
2. **Fixed Charge Coverage Ratio (`FCCR = 1.62x` vs. `1.20x` Minimum Covenant):** Under standard commercial ABL and Cash-Flow credit definitions, **Unfinanced Capital Expenditures (`$450,000.00`)** and **Cash Income Taxes Paid (`$320,000.00`)** are deducted in the **numerator** to isolate cash flow available for debt service (`CFADS = $2,880,000.00`), while **Fixed Charges** in the **denominator** equal **Cash Interest Expense (`$680,000.00`) + Scheduled Principal Amortization (`$1,100,000.00`) = `$1,780,000.00`**.
   - **Exact FCCR:** `$2,880,000.00 / $1,780,000.00 = 1.6180x` (**`1.62x`**).
   - **Exact Dollar Headroom Above `1.20x` Minimum:** Minimum required numerator = `1.20 * $1,780,000.00 = $2,136,000.00`. Headroom = `$2,880,000.00 - $2,136,000.00 = ` **`$744,000.00`** (`20.38%` of Adjusted EBITDA).
   - **Denominator Placement Bug Warning:** Moving `$450K` UFCX and `$320K` Cash Taxes into the denominator (`$3,650,000 / $2,550,000`) collapses the ratio to **`1.43x`** (`-0.19x` error)—misstating covenant cushion by **`-$154,000.00`** (`$590,000.00` vs. `$744,000.00`)!
3. **Senior Secured & Total Debt Leverage (`2.60x` / `3.15x` vs. `3.00x` / `3.50x` Max Covenants):**
   - **Senior Secured Debt:** Term Loan A (`$8,000,000.00`) + Drawn ABL Revolver (`$1,497,500.00`) = **`$9,497,500.00`** -> **Senior Leverage = `2.6021x` (`2.60x`)** vs. `3.00x` Max Covenant. Minimum EBITDA before Senior breach = `$9,497,500 / 3.00 = $3,165,833.33` (cushion **`$484,166.67`** / `13.26%`).
   - **Total Debt:** Senior Secured Debt (`$9,497,500.00`) + Subordinated Mezzanine Debt (`$2,000,000.00`) = **`$11,497,500.00`** -> **Total Leverage = `3.1500x` (`3.15x`)** vs. `3.50x` Max Covenant. Minimum EBITDA before Total breach = `$11,497,500 / 3.50 = ` **`$3,285,000.00`** (exact cushion **`$365,000.00`** / **`10.00%`** EBITDA drop). Comparing all three cushions (`$744K` FCCR, `$484.2K` Senior, **`$365K` Total Leverage**) immediately identifies **`3.50x` Total Leverage as the borrower's binding constraint**.

```text
Commercial Credit Agreement FCCR, Leverage Headroom & Binding Constraint Equations
  AdjustedEBITDA       = GAAP_EBITDA ($3,200,000) + PermittedAddBacks ($450,000) = $3,650,000.00

  FCCR (Standard)      = (AdjEBITDA - UnfinancedCapEx - CashTaxes) / (CashInterest + SchedPrincipal)
                       = ($3,650,000 - $450,000 - $320,000) / ($680,000 + $1,100,000)
                       = $2,880,000 / $1,780,000 = 1.6180x (1.62x)  |  Min Covenant: 1.20x
  FCCR_Headroom_USD    = Numerator - (1.20 * Denominator) = $2,880,000 - $2,136,000 = $744,000.00!
  [BUG: Denominator]   = $3,650,000 / ($450K + $320K + $680K + $1,100K) = 1.4314x (-0.19x error!)

  SeniorLeverage       = SeniorDebt ($9,497,500) / AdjEBITDA ($3,650,000) = 2.6021x (2.60x vs 3.00x max)
  TotalLeverage        = TotalDebt ($11,497,500) / AdjEBITDA ($3,650,000) = 3.1500x (3.15x vs 3.50x max)
  Breach_EBITDA_Total  = TotalDebt / 3.50 = $11,497,500 / 3.50 = $3,285,000.00 (Cushion: $365,000 / 10.00%!)
```

```text
Commercial Covenant, ABL Borrowing Base & Equity Cure Verification Pipeline
 ├─ 1. Maintenance:  Test FCCR (1.62x), Senior (2.60x), Total (3.15x) -> Identify $365K binding constraint
 ├─ 2. AR Haircuts:  Strip >90d ($420K), >25% Cross-Aging ($260K), Foreign ($120K), >20% Conc ($200K) * 85%
 ├─ 3. Inv NOLV:     Strip $600K slow/WIP -> Apply 80% Appraised NOLV ($2.08M) * 50% -> Subtract $220K reserves
 └─ 4. Equity Cure:  Simulate Q4 $3.0M EBITDA breach (3.83x) -> Compare $285K Equity Cure vs $997.5K Paydown
```

## 2. ABL Borrowing Base Certificate (`BBC`) Haircuts & Equity Cure Injection Math (`3.50x` Multiplier)

- **ABL Borrowing Base Certificate (`BBC`) Waterfall (`$2,302,500.00` Net Excess Availability):** Under a `$5,000,000.00` ABL revolver, borrowing availability is capped at the lesser of the Revolver Commitment (`$5.00M`) and the **Net Borrowing Base (`$4,050,000.00`)**:
  - **Eligible Accounts Receivable (`85%` Advance Rate -> `$3,230,000.00`):** Starting from **`$4,800,000.00`** Gross AR, the engine strips four contractual ineligibles in exact precedence order:
    1. Invoices **`>90` days past invoice date**: **`-$420,000.00`**.
    2. **Cross-Aging Taint (`>25%` Delinquent Rule):** Customer *Acme Corp* owes `$400,000.00`, of which `$140,000.00` (`35% > 25%`) is already over 90 days (included above). Because Acme fails the `25%` cross-aging threshold, its *entire remaining current (`<=90d`) balance* of **`-$260,000.00`** becomes ineligible too!
    3. **Foreign / Contra / Intercompany AR:** **`-$120,000.00`** -> Pre-Concentration Eligible AR = **`$4,000,000.00`**.
    4. **Customer Concentration Cap (`20%` of Pre-Concentration Eligible AR = `$800,000.00` max per debtor):** Top customer *BetaCo* holds `$1,000,000.00` in current eligible AR -> excess **`-$200,000.00`** is carved out.
    - **Net Eligible AR** = **`$3,800,000.00`** -> `85%` AR Borrowing Base = **`$3,230,000.00`**.
  - **Eligible Inventory (`50%` of Appraised NOLV -> `$1,040,000.00`):** Gross Inventory at cost (**`$3,200,000.00`**) minus slow-moving, obsolete, WIP, and in-transit ineligibles (**`-$600,000.00`**) leaves **`$2,600,000.00`** Net Eligible Inventory. Applying the third-party appraiser's **`80.00%` Net Orderly Liquidation Value (`NOLV`)** yields **`$2,080,000.00` Eligible Inventory NOLV**, and the contractual **`50%` NOLV advance rate** generates **`$1,040,000.00`** Inventory Borrowing Base (compare against a naive `50%` of gross cost = `$1,600,000.00`, which fabricates **`+$560,000.00`** of phantom collateral!).
  - **Reserves & Springing Cash Dominion Check:** Total Gross Borrowing Base (`$3,230,000 + $1,040,000 = $4,270,000.00`) minus Lender Reserves (3-month Landlord Rent Reserve `$90,000.00` + AR Dilution Reserve `$130,000.00` = **`-$220,000.00`**) equals **`$4,050,000.00` Net Borrowing Base (`Line Cap`)**. Subtracting Drawn Revolver (`$1,497,500.00`) and Standby Letters of Credit (`$250,000.00`) leaves **`$2,302,500.00` Net Excess Availability**—safely **`+$1,796,250.00`** above the `12.5%` Springing Cash Dominion / Springing FCCR trigger (`$506,250.00`).
- **Simulated Q4 Leverage Breach (`3.83x`) & Specified Equity Cure Math (`$285,000.00` vs. `$997,500.00`):** Suppose Q4 LTM Adjusted EBITDA dips to **`$3,000,000.00`** while Total Debt stays at **`$11,497,500.00`**. Total Leverage spikes to **`3.8325x` (`3.83x`)**—breaching the `3.50x` ceiling by **`+0.33x`**.
  - **Path A — Specified Equity Cure (`$285,000.00` Cash Injection):** Within 10–15 business days after the compliance certificate due date, the equity sponsor contributes cash common equity deemed added dollar-for-dollar to LTM Adjusted EBITDA solely for financial covenant testing: `EquityCure = ($11,497,500 / 3.50) - $3,000,000 = $3,285,000 - $3,000,000 = ` **`$285,000.00`**. Pro forma Total Leverage drops to `$11,497,500 / $3,285,000 = ` **`3.5000x` (CURED!)**.
  - **Strict Credit Agreement Anti-Abuse Guardrails:** (1) **No Debt-Netting Double Count**—even if the `$285,000.00` equity proceeds are used to pay down the revolver, Total Debt is NOT reduced in the cure quarter for leverage testing (doing both would wrongly cut leverage to `3.41x`); (2) **No Over-Cure**—the cure amount cannot exceed the exact `$285,000.00` shortfall; (3) **Frequency Caps**—typically max 2 cures in any rolling 4 quarters and max 5 over the life of the facility; and (4) **Trailing Carry**—the `$285,000.00` deemed EBITDA remains in LTM EBITDA for the next 3 quarters until it rolls off.
  - **Path B — Pure Debt Paydown (No EBITDA Cure Right Available -> `$997,500.00`):** Without an EBITDA Equity Cure, reducing leverage to `3.50x` requires cutting Total Debt down to `3.50 * $3,000,000 = $10,500,000.00`—demanding **`$997,500.00`** in cash (**`3.50x`** the cash required by an Equity Cure, or **`+$712,500.00`** extra capital!).

```text
Simulated Q4 Leverage Breach ($3.00M EBITDA / $11.4975M Debt = 3.83x) — Cure Mechanics
  Actual Breach Leverage = $11,497,500 / $3,000,000 = 3.8325x (BREACH vs 3.50x Max!)
  Path A (Equity Cure)   = (TotalDebt / MaxLev) - ActualEBITDA
                         = ($11,497,500 / 3.50) - $3,000,000 = $3,285,000 - $3,000,000 = $285,000.00
    -> Pro Forma Check   = $11,497,500 / ($3,000,000 + $285,000) = 3.5000x EXACT! (No debt netting!)
  Path B (Debt Paydown)  = TotalDebt - (MaxLev * ActualEBITDA)
                         = $11,497,500 - (3.50 * $3,000,000) = $11,497,500 - $10,500,000 = $997,500.00
    -> Capital Spread    = $997,500 / $285,000 = 3.50x (Equity Cure saves $712,500.00 in cash!)
```

## 3. Runnable Node.js 2026 Commercial Loan Covenant, BBC & Equity Cure Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const usd = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// 1. FCCR, Senior/Total Leverage, Binding Threshold, ABL BBC & Equity Cure Engine
export function runCovenantEngine({
  gaapEbitda = 3_200_000,
  addBacks = { sbc: 140_000, mgmtFee: 100_000, restructuring: 210_000 },
  ufcx = 450_000,
  cashTaxes = 320_000,
  cashInterest = 680_000,
  schedPrincipal = 1_100_000,
  minFccr = 1.20,
  termLoan = 8_000_000,
  revolverDrawn = 1_497_500,
  subDebt = 2_000_000,
  maxSeniorLev = 3.00,
  maxTotalLev = 3.50,
  bbc = {
    facilityCommitment: 5_000_000,
    grossAr: 4_800_000, over90Ar: 420_000, crossAgeAr: 260_000, foreignContraAr: 120_000,
    concCapPct: 0.20, topCustomerAr: 1_000_000, arAdvanceRate: 0.85,
    grossInv: 3_200_000, ineligInv: 600_000, invNolvPct: 0.80, invAdvanceRate: 0.50,
    rentReserve: 90_000, dilutionReserve: 130_000, lettersOfCredit: 250_000, dominionTriggerPct: 0.125,
  },
  stressEbitda = 3_000_000,
} = {}) {
  const totalAddBacks = r2(addBacks.sbc + addBacks.mgmtFee + addBacks.restructuring);
  const adjEbitda = r2(gaapEbitda + totalAddBacks);

  // FCCR (Standard vs. Denominator Bug)
  const fccrNumerator   = r2(adjEbitda - ufcx - cashTaxes);
  const fccrDenominator = r2(cashInterest + schedPrincipal);
  const fccr            = r4(fccrNumerator / fccrDenominator);
  const fccrMinReqNum   = r2(minFccr * fccrDenominator);
  const fccrHeadroom    = r2(fccrNumerator - fccrMinReqNum);
  const fccrBug         = r4(adjEbitda / (ufcx + cashTaxes + cashInterest + schedPrincipal));

  // Senior & Total Leverage + Breach EBITDA Thresholds
  const seniorDebt = r2(termLoan + revolverDrawn);
  const totalDebt  = r2(seniorDebt + subDebt);
  const seniorLev  = r4(seniorDebt / adjEbitda);
  const totalLev   = r4(totalDebt / adjEbitda);
  const minEbitdaSenior  = r2(seniorDebt / maxSeniorLev);
  const cushionSenior    = r2(adjEbitda - minEbitdaSenior);
  const minEbitdaTotal   = r2(totalDebt / maxTotalLev);
  const cushionTotal     = r2(adjEbitda - minEbitdaTotal);
  const cushionTotalPct  = r4((cushionTotal / adjEbitda) * 100);

  // ABL Borrowing Base Certificate (BBC)
  const preConcAr      = r2(bbc.grossAr - bbc.over90Ar - bbc.crossAgeAr - bbc.foreignContraAr);
  const concCapLimit   = r2(preConcAr * bbc.concCapPct);
  const concExcessAr   = r2(Math.max(0, bbc.topCustomerAr - concCapLimit));
  const netEligAr      = r2(preConcAr - concExcessAr);
  const arAvail        = r2(netEligAr * bbc.arAdvanceRate);

  const netEligInv     = r2(bbc.grossInv - bbc.ineligInv);
  const eligInvNolv    = r2(netEligInv * bbc.invNolvPct);
  const invAvail       = r2(eligInvNolv * bbc.invAdvanceRate);
  const naiveInvBug    = r2(bbc.grossInv * bbc.invAdvanceRate - invAvail);

  const grossBb        = r2(arAvail + invAvail);
  const totalReserves  = r2(bbc.rentReserve + bbc.dilutionReserve);
  const netBb          = r2(grossBb - totalReserves);
  const lineCap        = Math.min(bbc.facilityCommitment, netBb);
  const totalUsage     = r2(revolverDrawn + bbc.lettersOfCredit);
  const excessAvail    = r2(lineCap - totalUsage);
  const dominionThresh = r2(lineCap * bbc.dominionTriggerPct);
  const dominionBuffer = r2(excessAvail - dominionThresh);

  // Simulated Leverage Breach & Equity Cure vs. Debt Paydown
  const stressLev        = r4(totalDebt / stressEbitda);
  const equityCureReq    = r2(Math.max(0, totalDebt / maxTotalLev - stressEbitda));
  const proFormaLevCure  = r4(totalDebt / (stressEbitda + equityCureReq));
  const debtPaydownReq   = r2(Math.max(0, totalDebt - maxTotalLev * stressEbitda));
  const cureSavings      = r2(debtPaydownReq - equityCureReq);
  const doubleCountBug   = r4((totalDebt - equityCureReq) / (stressEbitda + equityCureReq));

  // Balanced $0.00 Equity Cure GL Journal Entry
  const cureJe = [
    { side: 'DR', account: 'Cash — Operating / Escrow Cure Account',          amount: equityCureReq },
    { side: 'CR', account: 'Additional Paid-In Capital — Specified Equity Cure', amount: equityCureReq },
  ];
  const glDiff = r2(cureJe[0].amount - cureJe[1].amount);

  return {
    adjEbitda, fccrNumerator, fccrDenominator, fccr, fccrMinReqNum, fccrHeadroom, fccrBug,
    seniorDebt, totalDebt, seniorLev, totalLev, minEbitdaSenior, cushionSenior, minEbitdaTotal, cushionTotal, cushionTotalPct,
    preConcAr, concCapLimit, concExcessAr, netEligAr, arAvail,
    netEligInv, eligInvNolv, invAvail, naiveInvBug, grossBb, totalReserves, netBb, lineCap, totalUsage, excessAvail, dominionThresh, dominionBuffer,
    stressLev, equityCureReq, proFormaLevCure, debtPaydownReq, cureSavings, doubleCountBug, cureJe, glDiff,
  };
}

const c = runCovenantEngine();
console.log('COVENANTS:', {
  adjEbitda: usd(c.adjEbitda),
  fccr: `${c.fccr.toFixed(2)}x (exact ${c.fccr.toFixed(4)}x; bug ${c.fccrBug.toFixed(2)}x) | Headroom ${usd(c.fccrHeadroom)}`,
  seniorLev: `${c.seniorLev.toFixed(2)}x (cushion ${usd(c.cushionSenior)})`,
  totalLev: `${c.totalLev.toFixed(2)}x (breach EBITDA ${usd(c.minEbitdaTotal)} | cushion ${usd(c.cushionTotal)} / ${c.cushionTotalPct.toFixed(2)}%)`,
});
console.log('ABL_BBC:', {
  netEligAr: usd(c.netEligAr), arAvail: usd(c.arAvail), eligInvNolv: usd(c.eligInvNolv), invAvail: usd(c.invAvail),
  naiveInvBug: `+${usd(c.naiveInvBug)}`, netBb: usd(c.netBb), excessAvail: usd(c.excessAvail),
  dominionBuffer: `${usd(c.dominionBuffer)} above ${usd(c.dominionThresh)} trigger`,
});
console.log('EQUITY_CURE:', {
  stressLev: `${c.stressLev.toFixed(2)}x`, equityCure: usd(c.equityCureReq), proForma: `${c.proFormaLevCure.toFixed(2)}x`,
  debtPaydown: usd(c.debtPaydownReq), cashSaved: usd(c.cureSavings), doubleCountBug: `${c.doubleCountBug.toFixed(2)}x`,
  glProof: `${usd(c.cureJe[0].amount)} = ${usd(c.cureJe[1].amount)} (${usd(c.glDiff)})`,
});
```

## 4. Verified 2026 Maintenance Covenants, ABL Borrowing Base Waterfall & Equity Cure Tie-Out

**Financial Maintenance Covenant Compliance & Binding Breach Threshold Summary (`$3,650,000.00` Adjusted EBITDA):**

| Covenant / Metric | Formula & Inputs | **Actual Result** | **Covenant Limit** | **EBITDA / Cash Cushion** | **Compliance Status** |
| :--- | :--- | :---: | :---: | ---: | :--- |
| **Fixed Charge Coverage (`FCCR`)** | `($3.65M - $450K - $320K) / ($680K + $1.10M)` | **`1.62x`** (`1.6180x`) | `>= 1.20x` Min | **`$744,000.00`** (`20.38%`) | **PASS** (Bug `1.43x` avoided) |
| **Senior Secured Leverage** | `$9,497,500.00 / $3,650,000.00` | **`2.60x`** (`2.6021x`) | `<= 3.00x` Max | **`$484,166.67`** (`13.26%`) | **PASS** (Breach @ `$3.166M`) |
| **Total Debt Leverage (Binding)** | `$11,497,500.00 / $3,650,000.00` | **`3.15x`** (`3.1500x`) | `<= 3.50x` Max | **`$365,000.00`** (`10.00%`) | **PASS — BINDING** (Breach @ `$3.285M`) |
| **Simulated Q4 Stress Leverage** | `$11,497,500.00 / $3,000,000.00` | **`3.83x`** (`3.8325x`) | `<= 3.50x` Max | **`-$285,000.00`** shortfall | **BREACH (`+0.33x` over)** |
| **Option A: Specified Equity Cure** | `$285,000.00` deemed EBITDA (no debt net!) | **`3.50x`** (`3.5000x`) | `<= 3.50x` Max | **`$285,000.00`** cash needed | **CURED** (`$712.5K` cheaper!) |
| **Option B: Pure Debt Paydown** | Pay down debt to `$10,500,000.00` | **`3.50x`** (`3.5000x`) | `<= 3.50x` Max | **`$997,500.00`** cash needed | **CURED** (`3.50x` capital cost) |

**ABL Borrowing Base Certificate (`BBC`) Collateral Waterfall & Springing Cash Dominion Check (`$5.00M` Facility):**

| Borrowing Base Certificate Line Item | Haircut / Advance Rate Rule | **Collateral Balance** | **Borrowing Availability** |
| :--- | :--- | ---: | ---: |
| **Gross Accounts Receivable** | Per AR Subledger Aging | `$4,800,000.00` | — |
| Less: `>90` Days Past Invoice Date | Standard aging ineligible | `-$420,000.00` | — |
| Less: Cross-Aging Taint (`>25%` Delinquent) | Acme Corp remaining `<90d` balance (`35%` past due) | `-$260,000.00` | — |
| Less: Foreign, Contra & Intercompany AR | Non-U.S./non-credit-insured & offset accounts | `-$120,000.00` | — |
| Less: Customer Concentration Excess (`>20%`) | BetaCo `$1,000,000.00` vs. `$800,000.00` (`20%` of `$4.0M`) | `-$200,000.00` | — |
| **Net Eligible Accounts Receivable** | **`85.00%` Advance Rate** | **`$3,800,000.00`** | **`$3,230,000.00`** |
| **Gross Inventory (at Cost)** | Less `$600,000.00` slow-moving / obsolete / WIP | `$2,600,000.00` Elig. Cost | — |
| **Appraised Eligible Inventory NOLV (`80%`)** | **`50.00%` Advance Rate on Eligible NOLV** | **`$2,080,000.00` NOLV** | **`$1,040,000.00`** |
| **Total Gross Borrowing Base** | AR Availability + Inventory NOLV Availability | — | **`$4,270,000.00`** |
| Less: Lender Reserves | Rent Reserve (`$90,000`) + Dilution Reserve (`$130,000`) | — | `-$220,000.00` |
| **Net Borrowing Base (`Effective Line Cap`)** | `min($5,000,000.00 Commitment, $4,050,000.00 BB)` | — | **`$4,050,000.00`** |
| Less: Revolver Usage & Letters of Credit | Drawn Revolver (`$1,497,500`) + LCs (`$250,000`) | — | `-$1,747,500.00` |
| **Net Excess Availability** | **`+$1,796,250.00` above `$506,250.00` (`12.5%`) Dominion Trigger** | — | **`$2,302,500.00`** |

- **Balanced `$0.00` Specified Equity Cure GL Journal Entry (Simulated Q4 Cure):**
  - `DR Cash — Operating / Cure Escrow Account $285,000.00`
  - `CR Additional Paid-In Capital — Specified Equity Cure $285,000.00`
  - *(Optional subsequent ABL sweep, NOT netted from Q4 covenant Debt: `DR ABL Revolving Credit Facility $285,000.00` / `CR Cash $285,000.00`)*
  - **Audit Proof:** **Total DR `$285,000.00` = Total CR `$285,000.00` (`$0.00` Variance)**; Pro Forma Total Leverage = `$11,497,500.00 / ($3,000,000.00 + $285,000.00) = ` **`3.5000x`**.

> *Disclaimer: Technical educational and preparation reference for commercial credit agreement financial covenants (Adjusted EBITDA, FCCR, Senior/Total Leverage), Asset-Based Lending (`ABL`) Borrowing Base Certificate (`BBC`) collateral haircuts, and Specified Equity Cure mechanics only—not legal, banking, CPA, debt advisory, or restructuring counsel. Every credit agreement defines `Consolidated EBITDA`, `Unfinanced CapEx`, `Eligible Receivables`, `NOLV` caps, `Dilution Reserves`, `Springing Dominion` thresholds, and `Equity Cure` notice windows differently; verify exact section definitions and officer certification language with borrower's counsel and the administrative agent before delivering a Compliance Certificate or Borrowing Base Certificate.*

*Author disclosure: I maintain the browser-local commercial loan covenant, `FCCR` / leverage headroom, ABL Borrowing Base Certificate (`BBC`), and Specified Equity Cure workbench [CovenantSheet](https://covenant.hanzilla.co), its zero-dependency MIT open-source Node.js CLI companion [loan-covenant-fccr-bbc-equity-cure-cli](https://github.com/hanzili/loan-covenant-fccr-bbc-equity-cure-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these covenant cushions, cross-aging/concentration/NOLV haircuts, and `$0.00` balanced cure journal entries entirely client-side.*
