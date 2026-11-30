---
title: 'Engineering a 2026 Canada CRA GST34, HST & Quebec QST Engine in JavaScript: 13-Province Place-of-Supply, Apr 2025 NS 14% HST, 50% M&E Cap & Quick Method Math'
published: true
tags: [nodejs, accounting, tax, canada]
description: 'Deterministic 2026 Canada CRA Form GST34 (Lines 101-115) & Revenu Québec FPZ-500-V (Lines 203/206/209) engine in JavaScript: all 13 provincial/territorial Place-of-Supply rates (incl. Nova Scotia 14% HST lowered Apr 1, 2025 and Quebec 5% GST + 9.975% QST = 14.975%), 50% Meals & Entertainment ITC/ITR cap (ETA s.236), CRA Quick Method ($400K cap, 8.8% ON Service vs 4.4% Retail, 1% credit on first $30,000 = $300 max), $30,000 Small Supplier rolling vs single-quarter cliff, and balanced $0.00 GL clearing JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/55-2026-canada-cra-gst34-hst-qst-quick-method-place-of-supply-itc-50-percent-math.md'
---

**Canadian multi-province sales tax spreadsheets** fail CRA GST/HST audits, Revenu Québec FPZ-500-V checks, and corporate tax reconciliations across five recurring engineering bugs: hardcoding **Nova Scotia's legacy `15%` HST rate** instead of the **`14%` HST rate effective April 1, 2025**—overcharging NS enterprise buyers by `100 bps`; compounding **Quebec's `9.975%` QST** on top of `5%` GST (`15.47375%` tax-on-tax abolished in 2013) instead of computing both taxes on the pre-tax base (**`14.975%` combined**); claiming `100%` of GST/HST/QST paid on client dinners instead of enforcing **Excise Tax Act (`ETA`) `s.236`'s `50%` Meals & Entertainment ITC/ITR cap** and expensing the disallowed half to P&L; electing the **CRA Quick Method of Accounting (`RC4058`)** without modeling the **`$400,000` tax-included worldwide cap**, the mandatory **`1%` credit on the first `$30,000` (`$300.00` max)**, capital property ITC carve-outs, and the cash trap for zero-rated exporters; and misreading the **`$30,000` Small Supplier threshold (`ETA s.148`)** by assuming a one-month grace period applies when a single-quarter revenue spike breaches `$30,000` immediately on the crossing invoice. Running Canadian GST/HST/QST engines locally keeps customer billing ledgers, supplier invoices, and provincial revenue splits private.

## 1. 13-Province Place-of-Supply Rates, CRA Form `GST34` & Revenu Québec `FPZ-500-V`

Under the **New Harmonized Value-Added Tax System Regulations**, Place of Supply for B2B services, SaaS, and intangible personal property follows the **customer's ordinary business address**—never the supplier's home province. An Ontario software company invoicing clients in Halifax, Montreal, Calgary, and New York must charge **`14%` HST (NS)**, **`5%` GST + `9.975%` QST (QC)**, **`5%` GST (AB)**, and **`0%` zero-rated export (US)** respectively.

```text
2026 Canada 13-Province & Territory Place-of-Supply Schedule (Pre-Tax Base)
  HST Participating (5) : ON = 13% (5%+8%) | NS = 14% (5%+9%, lowered Apr 1, 2025!)
                          NB = 15% (5%+10%) | NL = 15% (5%+10%) | PE = 15% (5%+10%)
  Quebec Dual Admin (1) : QC = 5% GST (CRA/RQ) + 9.975% QST (RQ) = 14.975% (NO compounding!)
  GST + Separate PST(3) : BC = 5% GST (+7% PST) | SK = 5% GST (+6% PST) | MB = 5% GST (+7% RST)
  GST-Only (4)          : AB = 5% GST | YT = 5% GST | NT = 5% GST | NU = 5% GST
  Zero-Rated Export     : US / Non-Resident (ETA Sch. VI, Pt. V) = 0% Output Tax + 100% ITCs

CRA Form GST34 (Lines 101-115) & Revenu Québec FPZ-500-V (Lines 203-209) Equations
  Line 101 (Sales)       = sum(PreTaxTaxable + ZeroRatedExports + Exempt)   // Excludes GST/HST/QST!
  Line 103 (Tax Coll.)   = sum(PreTax_i * FedOrHstRate_i)                   // 5% GST or 13%/14%/15% HST
  Line 105 (Total Tax)   = Line 103 + Line 104 (Adjustments)
  Line 106 (ITCs)        = sum(PaidGstHst_j * (IsMealsEnt ? 0.50 : 1.00))   // ETA s.236 50% M&E Cap
  Line 108 (Total ITCs)  = Line 106 + Line 107 (ITC Adjustments)
  Line 109 (Net Tax)     = Line 105 - Line 108
  Line 113C (Balance)    = Line 109 - Line 110 (Instalments) - Line 111 (Rebates)
  Line 114 / Line 115    = (Line 113C < 0 ? abs(Line 113C) Refund : Line 113C Amount Owing)

  FPZ-500-V Line 203     = sum(QC_PreTax_i * 0.09975)                       // QST Collected (NOT * 1.05!)
  FPZ-500-V Line 206     = sum(PaidQst_j * (IsMealsEnt ? 0.50 : 1.00))      // QST ITRs (50% M&E Cap!)
  FPZ-500-V Line 209     = Line 203 - Line 206                              // Net QST Payable/(Refund)
```

- **Nova Scotia `14%` HST & Quebec `9.975%` Non-Compounding Bugs:** On a quarterly Canadian SaaS & consulting firm billing `$40,000.00` into Nova Scotia and `$80,000.00` into Quebec, hardcoding Nova Scotia's pre-April-2025 `15%` rate charges `$6,000.00` instead of **`$5,600.00`** (**`+$400.00` illegal overcollection**). Similarly, applying legacy pre-2013 QST compounding (`($80,000 + $4,000 GST) * 9.975% = $8,379.00`) overcharges Quebec clients by **`+$399.00`** relative to the exact **`$7,980.00`** (`$80,000 * 9.975%`). Note also that **BC PST (`7%`), SK PST (`6%`), and MB RST (`7%`)** are non-recoverable provincial retail taxes administered outside Form `GST34`—they NEVER enter `Line 103` or `Line 106`.
- **`50%` Meals & Entertainment ITC/ITR Cap (`ETA s.236` / `ITA s.67.1`):** On `$4,800.00` of Ontario client meals (`$624.00` HST paid) and `$1,200.00` of Quebec client meals (`$60.00` GST + `$119.70` QST paid), the taxpayer may claim only **`$312.00 + $30.00 = $342.00`** on `Line 106` and **`$59.85`** on `Line 206`. The disallowed **`$401.85`** (`$342.00` GST/HST + `$59.85` QST) MUST be flushed out of the ITC/ITR asset accounts into **`Meals & Entertainment — Disallowed Tax Expense`** during period-end clearing.

```text
2026 Canada CRA GST34 & Revenu Québec FPZ-500-V Compliance Pipeline
 ├─ 1. Place-of-Supply: Map customer province -> 13-jurisdiction rate table (NS 14%, QC 5%+9.975%)
 ├─ 2. ITC/ITR Filter:  Apply ETA s.236 50% cap to M&E; strip non-creditable BC/SK/MB PST
 ├─ 3. Regime Check:    Test $30K Small Supplier cliff & <=$400K Quick Method (8.8% vs 4.4% + $300)
 └─ 4. File & Clear:    Emit GST34 Lines 101-115 + FPZ Lines 203/206/209 -> $0.00 Balanced GL JE
```

## 2. CRA Quick Method (`$400K` Cap, `8.8%` vs `4.4%` + `$300` Credit) & `$30,000` Small Supplier Cliff

- **CRA Quick Method of Accounting (`RC4058`):** Eligible businesses (excluding legal, accounting, bookkeeping, financial consulting, and tax preparation firms) whose **worldwide taxable supplies including GST/HST** (and associates, excluding capital property/real estate) are **`<= $400,000.00`** over the prior 4 consecutive quarters can elect to remit a reduced percentage of **tax-included sales** while foregoing routine operating ITCs:

```text
CRA Quick Method (RC4058) & Small Supplier (ETA s.148) Formulas
  TaxIncludedSales       = NetDomesticSales * (1 + ApplicableGstHstRate)
  QuickMethodEligible    = (TaxIncludedSales + ZeroRatedExports) <= $400,000.00
  OnePercentCredit       = min(TaxIncludedSales, $30,000.00) * 0.01          // Capped at $300.00/year!
  QuickMethod_NetTax     = round2(TaxIncludedSales * PrescribedRate) - OnePercentCredit - CapitalProperty_ITCs
  RegularMethod_NetTax   = Collected_GST_HST - Operating_ITCs - CapitalProperty_ITCs
  QuickMethod_CashSaving = RegularMethod_NetTax - QuickMethod_NetTax         // Taxable income under ITA s.12(1)(x)!

  Small Supplier Dual Cliff (ETA s.148):
    SingleQuarter > $30,000  -> CEASES IMMEDIATELY on the crossing invoice (charge GST/HST on THAT invoice!)
    Rolling 4Q    > $30,000  -> CEASES at end of month following the breach quarter (register within 29 days)
```

- **Why High-Margin Service Firms Win Big While Exporters & High-COGS Retailers Lose:**
  - **Ontario IT Services (`8.8%` QM Rate):** On `$250,000.00` net Ontario sales (`$282,500.00` tax-included, `$32,500.00` HST collected), `$20,000.00` operating inputs (`$2,600.00` ITC), and a `$5,000.00` capital laptop purchase (`$650.00` CapEx ITC still `100%` claimable under Quick Method!), Regular Method owes **`$29,250.00`**, whereas Quick Method owes `$282,500 * 8.8% - $300.00 - $650.00 = ` **`$23,910.00`**—a **`$5,340.00` net cash saving** (note: under `ITA s.12(1)(x)`, the `$5,340.00` kept HST is included in taxable business income).
  - **Ontario Retail Goods (`4.4%` QM Rate, High COGS):** On `$320,000.00` net sales (`$361,600.00` tax-included) with `$200,000.00` inventory/operating inputs (`$26,000.00` ITC), Regular Method owes **`$15,600.00`**, whereas Quick Method owes `$361,600 * 4.4% - $300.00 = ` **`$15,610.40`**—losing **`-$10.40`** because heavy input ITCs beat the `4.4%` discount.
  - **Ontario + US Exporter (`8.8%` QM Rate):** Zero-rated exports (`$180,000.00`) count toward the `$400,000` eligibility ceiling (`$315,600.00 <= $400K`), yield `$0.00` Quick Method benefit, and **forfeit `$7,800.00` of Canadian input ITCs**—costing **`$11,632.80` vs. `$7,800.00` Regular (`-$3,832.80` worse)**!
  - **`>$400,000` Tax-Included Disqualification Trap:** A firm with `$360,000.00` **pre-tax** Ontario sales assumes it is under `$400,000`, forgetting that the cap is measured **tax-included** (`$360,000 * 1.13 = $406,800.00 > $400,000.00`) -> **DISQUALIFIED**!

## 3. Runnable Node.js 2026 Canada CRA `GST34`, `FPZ-500-V` & Quick Method Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const cad = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-CA', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// 1. All 13 Canadian Provinces/Territories Place-of-Supply Table (2025/2026)
// Nova Scotia lowered HST from 15% -> 14% effective April 1, 2025.
export const CA_RATES = {
  ON: { regime: 'HST',     gst: 0.05, prov: 0.08, hst: 0.13, qst: 0,       pst: 0,    fedLines: 0.13 },
  NS: { regime: 'HST',     gst: 0.05, prov: 0.09, hst: 0.14, qst: 0,       pst: 0,    fedLines: 0.14 },
  NB: { regime: 'HST',     gst: 0.05, prov: 0.10, hst: 0.15, qst: 0,       pst: 0,    fedLines: 0.15 },
  NL: { regime: 'HST',     gst: 0.05, prov: 0.10, hst: 0.15, qst: 0,       pst: 0,    fedLines: 0.15 },
  PE: { regime: 'HST',     gst: 0.05, prov: 0.10, hst: 0.15, qst: 0,       pst: 0,    fedLines: 0.15 },
  QC: { regime: 'GST+QST', gst: 0.05, prov: 0,    hst: 0,    qst: 0.09975, pst: 0,    fedLines: 0.05 },
  BC: { regime: 'GST+PST', gst: 0.05, prov: 0,    hst: 0,    qst: 0,       pst: 0.07, fedLines: 0.05 },
  SK: { regime: 'GST+PST', gst: 0.05, prov: 0,    hst: 0,    qst: 0,       pst: 0.06, fedLines: 0.05 },
  MB: { regime: 'GST+RST', gst: 0.05, prov: 0,    hst: 0,    qst: 0,       pst: 0.07, fedLines: 0.05 },
  AB: { regime: 'GST',     gst: 0.05, prov: 0,    hst: 0,    qst: 0,       pst: 0,    fedLines: 0.05 },
  YT: { regime: 'GST',     gst: 0.05, prov: 0,    hst: 0,    qst: 0,       pst: 0,    fedLines: 0.05 },
  NT: { regime: 'GST',     gst: 0.05, prov: 0,    hst: 0,    qst: 0,       pst: 0,    fedLines: 0.05 },
  NU: { regime: 'GST',     gst: 0.05, prov: 0,    hst: 0,    qst: 0,       pst: 0,    fedLines: 0.05 },
  US: { regime: 'ZERO',    gst: 0,    prov: 0,    hst: 0,    qst: 0,       pst: 0,    fedLines: 0    },
};

// 2. CRA Form GST34 (Lines 101-115) & Revenu Québec FPZ-500-V (Lines 203/206/209) + 50% M&E Cap
export function computeGst34AndQst({ sales, purchases, line104Adj = 0, line107Adj = 0, line110Inst = 0, line111Rebate = 0 }) {
  let line101 = 0, line103 = 0, line203 = 0, legacyNsBug = 0, legacyQstCompoundBug = 0;
  for (const s of sales) {
    const r = CA_RATES[s.prov];
    line101 = r2(line101 + s.net);
    const gstHst = r2(s.net * r.fedLines);
    const qst = r2(s.net * r.qst);
    line103 = r2(line103 + gstHst);
    line203 = r2(line203 + qst);
    if (s.prov === 'NS') legacyNsBug = r2(legacyNsBug + r2(s.net * 0.15 - gstHst));
    if (s.prov === 'QC') legacyQstCompoundBug = r2(legacyQstCompoundBug + r2((s.net + gstHst) * 0.09975 - qst));
  }
  let line106 = 0, line206 = 0, totalPaidGstHst = 0, totalPaidQst = 0, meDisGstHst = 0, meDisQst = 0;
  for (const p of purchases) {
    const r = CA_RATES[p.prov];
    const paidGstHst = r2(p.net * r.fedLines);
    const paidQst = r2(p.net * r.qst);
    totalPaidGstHst = r2(totalPaidGstHst + paidGstHst);
    totalPaidQst = r2(totalPaidQst + paidQst);
    const factor = p.isMealsEnt ? 0.50 : 1.00;
    const itc = r2(paidGstHst * factor);
    const itr = r2(paidQst * factor);
    line106 = r2(line106 + itc);
    line206 = r2(line206 + itr);
    meDisGstHst = r2(meDisGstHst + r2(paidGstHst - itc));
    meDisQst = r2(meDisQst + r2(paidQst - itr));
  }
  const line105 = r2(line103 + line104Adj);
  const line108 = r2(line106 + line107Adj);
  const line109 = r2(line105 - line108);
  const line113C = r2(line109 - line110Inst - line111Rebate);
  const line114Refund = line113C < 0 ? Math.abs(line113C) : 0;
  const line115Owing = line113C > 0 ? line113C : 0;
  const line209 = r2(line203 - line206);
  return {
    line101, line103, line104: line104Adj, line105, line106, line107: line107Adj, line108,
    line109, line110: line110Inst, line111: line111Rebate, line113C, line114Refund, line115Owing,
    line203, line206, line209, combinedNetTax: r2(line109 + line209),
    totalPaidGstHst, totalPaidQst, meDisGstHst, meDisQst, legacyNsBug, legacyQstCompoundBug,
  };
}

// 3. CRA Quick Method ($400K tax-incl cap, 8.8% ON Service vs 4.4% Retail, 1% credit max $300, CapEx ITC)
export function evalQuickMethod({ name, netOnSales, zeroExports = 0, opInputsNet, capexNet = 0, hstRate = 0.13, qmRate }) {
  const onHst = r2(netOnSales * hstRate);
  const onGross = r2(netOnSales + onHst);
  const worldwideTaxableGross = r2(onGross + zeroExports);
  const eligible = worldwideTaxableGross <= 400000;
  const opItc = r2(opInputsNet * hstRate);
  const capexItc = r2(capexNet * hstRate);
  const regularNet = r2(onHst - opItc - capexItc);
  const qmRemitGross = r2(onGross * qmRate);
  const onePctCredit = r2(Math.min(onGross, 30000) * 0.01);
  const qmNet = eligible ? r2(qmRemitGross - onePctCredit - capexItc) : null;
  const savings = eligible ? r2(regularNet - qmNet) : null;
  return { name, onGross, worldwideTaxableGross, eligible, regularNet, qmRemitGross, onePctCredit, capexItc, qmNet, savings };
}

// 4. $30,000 Small Supplier Threshold (Single-Quarter Spike vs Rolling 4-Quarter Cliff)
export function evalSmallSupplier(quarters) {
  let rolling = 0;
  return quarters.map((q) => {
    rolling = r2(rolling + q.rev);
    const status = q.rev > 30000
      ? 'BREACH_IMMEDIATE_ON_INVOICE'
      : rolling > 30000
        ? 'BREACH_END_OF_NEXT_MONTH'
        : 'SMALL_SUPPLIER_EXEMPT';
    return { quarter: q.q, rev: q.rev, rolling4Q: rolling, status };
  });
}

// 5. Balanced $0.00 GL Clearing JE Verifier
const verifyJe = (lines) => {
  const dr = r2(lines.reduce((s, x) => s + x.dr, 0));
  const cr = r2(lines.reduce((s, x) => s + x.cr, 0));
  return { dr, cr, variance: r2(dr - cr) };
};

const filing = computeGst34AndQst({
  sales: [
    { prov: 'ON', net: 120000 },
    { prov: 'NS', net: 40000 },
    { prov: 'NB', net: 20000 },
    { prov: 'QC', net: 80000 },
    { prov: 'AB', net: 30000 },
    { prov: 'BC', net: 25000 },
    { prov: 'US', net: 65000 },
  ],
  purchases: [
    { prov: 'ON', net: 60000, isMealsEnt: false },
    { prov: 'QC', net: 30000, isMealsEnt: false },
    { prov: 'NS', net: 10000, isMealsEnt: false },
    { prov: 'ON', net: 4800,  isMealsEnt: true },
    { prov: 'QC', net: 1200,  isMealsEnt: true },
  ],
  line110Inst: 4000,
});

const qmCases = [
  evalQuickMethod({ name: 'ON IT Services (8.8% QM + $5K CapEx)', netOnSales: 250000, opInputsNet: 20000, capexNet: 5000, qmRate: 0.088 }),
  evalQuickMethod({ name: 'ON Retail Goods (4.4% QM, High COGS)', netOnSales: 320000, opInputsNet: 200000, capexNet: 0, qmRate: 0.044 }),
  evalQuickMethod({ name: 'ON+US Exporter (8.8% QM Loses ITCs)',  netOnSales: 120000, zeroExports: 180000, opInputsNet: 60000, capexNet: 0, qmRate: 0.088 }),
  evalQuickMethod({ name: 'ON Agency (>$400K Tax-Incl Cap)',      netOnSales: 360000, opInputsNet: 40000, capexNet: 0, qmRate: 0.088 }),
];

const ssRolling = evalSmallSupplier([{ q: 'Q1', rev: 7000 }, { q: 'Q2', rev: 8500 }, { q: 'Q3', rev: 9000 }, { q: 'Q4', rev: 7500 }]);
const ssSpike = evalSmallSupplier([{ q: 'Q1', rev: 6000 }, { q: 'Q2', rev: 34000 }]);

const jeCombined = verifyJe([
  { acct: 'DR GST/HST Collected Liability (Line 103)', dr: filing.line103, cr: 0 },
  { acct: 'DR QST Collected Liability (FPZ Line 203)', dr: filing.line203, cr: 0 },
  { acct: 'DR Meals & Ent Disallowed Tax Expense (50% Cap)', dr: r2(filing.meDisGstHst + filing.meDisQst), cr: 0 },
  { acct: 'CR GST/HST Input Tax Credits Control (Total Paid)', dr: 0, cr: filing.totalPaidGstHst },
  { acct: 'CR QST Input Tax Refunds Control (Total Paid)', dr: 0, cr: filing.totalPaidQst },
  { acct: 'CR GST/HST Instalments Prepaid (Line 110)', dr: 0, cr: filing.line110 },
  { acct: 'CR CRA GST/HST Payable (Line 115)', dr: 0, cr: filing.line115Owing },
  { acct: 'CR Revenu Québec QST Payable (Line 209)', dr: 0, cr: filing.line209 },
]);

console.log('PROVINCE_COUNT:', Object.keys(CA_RATES).filter((k) => k !== 'US').length);
console.log('GST34_FPZ500V:', {
  L101: cad(filing.line101), L103: cad(filing.line103), L106: cad(filing.line106), L109: cad(filing.line109),
  L110: cad(filing.line110), L114: cad(filing.line114Refund), L115: cad(filing.line115Owing),
  L203: cad(filing.line203), L206: cad(filing.line206), L209: cad(filing.line209),
  meDisallowed: cad(r2(filing.meDisGstHst + filing.meDisQst)),
  nsBugPrevented: cad(filing.legacyNsBug), qstBugPrevented: cad(filing.legacyQstCompoundBug),
});
console.log('QUICK_METHOD:', qmCases.map((c) => ({
  name: c.name, wwGross: cad(c.worldwideTaxableGross), elig: c.eligible,
  reg: cad(c.regularNet), qm: c.eligible ? cad(c.qmNet) : 'DISQUALIFIED',
  savings: c.eligible ? cad(c.savings) : 'N/A',
})));
console.log('SMALL_SUPPLIER:', { rollingQ4: ssRolling[3], spikeQ2: ssSpike[1] });
console.log('JE_PROOF:', { dr: cad(jeCombined.dr), cr: cad(jeCombined.cr), variance: cad(jeCombined.variance) });
```

## 4. Verified 2026 CRA `GST34`, `FPZ-500-V`, Quick Method & `$0.00` GL Clearing Tie-Out

**Multi-Province CRA Form `GST34` (`Lines 101–115`) & Revenu Québec `FPZ-500-V` (`Lines 203/206/209`):**

| Form & Statutory Line | Exact Filed Value | Transaction Composition / Statutory Rule | Spreadsheet Bug Prevented |
| :--- | ---: | :--- | :--- |
| **`GST34` Line 101** (Sales & Revenue) | **`$380,000.00`** | ON `$120k` + NS `$40k` + NB `$20k` + QC `$80k` + AB `$30k` + BC `$25k` + US `$65k` | Including GST/HST/QST inside Line 101 |
| **`GST34` Line 103** (GST/HST Collected) | **`$30,950.00`** | ON `$15,600` + **NS `14%` `$5,600`** + NB `$3,000` + QC `5%` `$4,000` + AB `$1,500` + BC `$1,250` | Legacy NS `15%` overcharges **`+$400.00`**! |
| **`GST34` Line 106** (Input Tax Credits) | **`$11,042.00`** | ON `$7,800` + QC `$1,500` + NS `$1,400` + **`50%` M&E `$342.00`** (`$342.00` capped) | Claiming `100%` of client meal HST |
| **`GST34` Line 109** (Net GST/HST Tax) | **`$19,908.00`** | `Line 105 ($30,950.00) - Line 108 ($11,042.00)` | Misrouting Quebec QST into GST34 |
| **`GST34` Line 110** (Instalments Paid) | **`$4,000.00`** | Prior quarterly CRA GST/HST instalments remitted | Omitting prepaid instalments from clearing |
| **`GST34` Line 114 / 115** (Refund / Owing) | **`$0.00` / `$15,908.00`** | `Line 113C = $19,908.00 - $4,000.00 = $15,908.00` payable to CRA | Reporting positive balance on Line 114 |
| **`FPZ-500-V` Line 203** (QST Collected) | **`$7,980.00`** | `$80,000.00 * 9.975%` pre-tax Quebec base (**non-compounded!**) | Tax-on-tax bug charges `$8,379` (**`+$399`**)! |
| **`FPZ-500-V` Line 206** (QST ITRs) | **`$3,052.35`** | QC `$2,992.50` (`$30k * 9.975%`) + **`50%` M&E `$59.85`** (`$59.85` capped) | Forgetting `50%` M&E cap on QST ITRs |
| **`FPZ-500-V` Line 209** (Net QST Owing) | **`$4,927.65`** | `Line 203 ($7,980.00) - Line 206 ($3,052.35)` payable to Revenu Québec | Combining QST liability with CRA Line 115 |

**CRA Quick Method (`RC4058`) vs. Regular Method Savings Matrix & `$30,000` Small Supplier Cliff:**

| Business Scenario (Ontario `13%` HST Base) | Worldwide Tax-Incl Sales (`<= $400K?`) | Quick Method Rate & Credit | **Regular Net Tax** | **Quick Method Net Tax** | **Cash Saving / (Loss)** |
| :--- | ---: | :---: | ---: | ---: | ---: |
| **ON IT Services (`$250K` net + `$5K` CapEx)** | `$282,500.00` (`ELIGIBLE`) | `8.8%` - `$300` - `$650` CapEx | `$29,250.00` | **`$23,910.00`** | **`+$5,340.00` (SAVING)** |
| **ON Retail Goods (`$320K` net, `$200K` COGS)** | `$361,600.00` (`ELIGIBLE`) | `4.4%` - `$300` (`$0` CapEx) | `$15,600.00` | **`$15,610.40`** | **`-$10.40` (STAY REGULAR)** |
| **ON + US Exporter (`$120K` ON + `$180K` US)** | `$315,600.00` (`ELIGIBLE`) | `8.8%` on ON only - `$300` | `$7,800.00` | **`$11,632.80`** | **`-$3,832.80` (LOSES ITCs!)** |
| **ON Agency (`$360K` net = `$406.8K` incl.)** | **`$406,800.00` (`DISQUALIFIED`)** | Exceeds `$400,000` tax-incl cap | `$41,600.00` | **`DISQUALIFIED`** | **`N/A` (Must use Regular)** |
| **Small Supplier Rolling 4Q (`$7k+$8.5k+$9k+$7.5k`)** | **`$32,000.00` (`> $30K` in Q4)** | `ETA s.148` Rolling Breach | Register within `29` days | Effective end of month after Q4 | **1-Month Grace Window** |
| **Small Supplier Single-Qtr Spike (`$34,000` Q2)** | **`$34,000.00` (`> $30K` in 1 Qtr)** | `ETA s.148` Immediate Breach | Charge GST/HST on crossing invoice! | **Zero Grace Period** | **Immediate Registration** |

- **Balanced `$0.00` Period-End Combined CRA + Revenu Québec GL Clearing Journal Entry:**
  - `DR GST/HST Collected Liability (Line 103) $30,950.00`
  - `DR QST Collected Liability (FPZ-500-V Line 203) $7,980.00`
  - `DR Meals & Entertainment — Disallowed Tax Expense (50% Cap) $401.85` (`$342.00` GST/HST + `$59.85` QST)
  - `CR GST/HST Input Tax Credits Control (Total Paid) $11,384.00` (`$11,042.00` claimed + `$342.00` disallowed)
  - `CR QST Input Tax Refunds Control (Total Paid) $3,112.20` (`$3,052.35` claimed + `$59.85` disallowed)
  - `CR Prepaid CRA GST/HST Instalments (Line 110) $4,000.00`
  - `CR CRA GST/HST Payable (Line 115) $15,908.00`
  - `CR Revenu Québec QST Payable (Line 209) $4,927.65`
  - **Audit Proof:** **Total DR `$39,331.85` = Total CR `$39,331.85` (`$0.00` Variance)**; combined cash remittance = **`$20,835.65`** (`$15,908.00` CRA + `$4,927.65` Revenu Québec).

> *Disclaimer: Technical educational and preparation reference for Canada CRA Form `GST34`, Revenu Québec Form `FPZ-500-V`, 13-province Place-of-Supply rates (including Nova Scotia's April 1, 2025 `14%` HST reduction), `ETA s.236` `50%` Meals & Entertainment caps, CRA Quick Method (`RC4058`), and `ETA s.148` Small Supplier thresholds only—not CPA Canada, tax lawyer, CRA, or Revenu Québec filing advice. Confirm specified-province Quick Method rate tables, excluded professional services lists, non-resident digital platform QST/GST rules, and BC/SK/MB provincial PST registration obligations with a qualified Canadian indirect-tax specialist before filing.*

*Author disclosure: I maintain the browser-local Canada GST/HST/QST calculator and CRA Form GST34 / FPZ-500-V reconciliation workbench [CanadaGstHstSheet](https://canadagst.hanzilla.co), its zero-dependency MIT open-source Node.js CLI [ca-cra-gst34-hst-qst-quick-method-cli](https://github.com/hanzili/ca-cra-gst34-hst-qst-quick-method-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these 13-province Place-of-Supply rules, Nova Scotia `14%` HST and Quebec `9.975%` QST splits, `50%` Meals & Entertainment caps, Quick Method savings comparisons, and `$0.00` balanced GL clearing JEs entirely client-side.*
