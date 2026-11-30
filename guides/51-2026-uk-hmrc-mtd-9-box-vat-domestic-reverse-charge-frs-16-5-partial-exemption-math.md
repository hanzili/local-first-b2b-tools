---
title: 'Engineering a 2026 UK HMRC MTD 9-Box VAT Engine in JavaScript: Construction CIS Domestic Reverse Charge, PVA Imports, FRS 16.5% LCT & Partial Exemption De Minimis Math'
published: true
tags: [nodejs, vat, hmrc, accounting]
description: 'Deterministic 2026 UK HMRC Making Tax Digital (MTD) 9-Box VAT return engine in JavaScript: Construction Industry Scheme (CIS) Domestic Reverse Charge (Box 1/4/7 vs Box 6 exclusion), Postponed VAT Accounting (PVA) CDS imports, Flat Rate Scheme (FRS) 16.5% Limited Cost Trader (<2% OR <£250/qtr) & £2,000 CapEx carve-out, Partial Exemption Regulation 101(4) ceil-percent & De Minimis (<=£625/mo AND <=50%), and balanced £0.00 VAT Control clearing JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/51-2026-uk-hmrc-mtd-9-box-vat-domestic-reverse-charge-frs-16-5-partial-exemption-math.md'
---

**UK Making Tax Digital (MTD) VAT bridging spreadsheets** trigger HMRC compliance enquiries, misstated turnover checks, and overpaid VAT across five recurring engineering failures: dumping **Construction Industry Scheme (CIS) Domestic Reverse Charge (`VAT Act 1994 s.55A`)** subcontractor purchases into **Box 6**—confusing CIS DRC with overseas B2B services reverse charges and inflating reported sales; misbooking **Postponed VAT Accounting (PVA)** monthly CDS import statements so businesses double-pay `20%` port VAT or omit Box 7 customs values; applying a **Flat Rate Scheme (FRS)** sector percentage (`12.0%–14.5%`) when the **Limited Cost Trader (LCT)** dual test (`< 2.00%` relevant goods **OR** `< £250.00/quarter`) mandates **`16.50%`** on VAT-inclusive turnover—and forgetting the single-purchase **`>= £2,000.00` capital goods** reclaim carve-out; rounding **Partial Exemption** standard-method recovery ratios down or to decimals instead of **HMRC Regulation 101(4)'s mandatory ceiling to the next whole percentage point**, or misapplying the **`<= £625.00/month` AND `<= 50.00%`** De Minimis cliff; and posting unbalanced period-end VAT clearing journals that leave lingering suspense balances against HMRC Box 5. Running MTD 9-Box VAT engines locally keeps sales ledgers, subcontractor invoices, and CDS import statements private.

## 1. HMRC MTD 9-Box VAT Mechanics, CIS Domestic Reverse Charge & PVA Imports

Under **HMRC VAT Notice 700/12** and **MTD for VAT (`£90,000` registration threshold / `£88,000` deregistration threshold in 2025/2026)**, Boxes `1`–`5` are reported to the exact penny (`£0.01`), while **Boxes `6`–`9` MUST be truncated to whole pounds** (`Math.trunc()`). The single highest-frequency UK construction accounting error is placing **CIS Domestic Reverse Charge (DRC)** subcontractor purchases into Box 6:

```text
HMRC MTD 9-Box Return Equations & Self-Accounting Routing
  Box 1 (Output VAT)   = StdSalesVAT + CIS_DRC_PurchVAT + PVA_ImportVAT + B2B_OverseasSvcVAT
  Box 2 (NI EU Acq)    = NI_WindsorFramework_EU_AcqVAT                      // £0.00 for GB-only firms
  Box 3 (Total VAT Due)= Box 1 + Box 2
  Box 4 (Input VAT)    = StdPurchVAT + CIS_DRC_RecovVAT + PVA_RecovVAT - BlockedVAT - IrrecovExemptVAT
  Box 5 (Net Payable)  = abs(Box 3 - Box 4)                                 // Pay HMRC if Box3 >= Box4; else Reclaim
  Box 6 (Net Outputs)  = trunc(StdSales + ZeroSales + CIS_DRC_Sales + ExemptSales)  // EXCLUDE CIS DRC Purch & PVA!
  Box 7 (Net Inputs)   = trunc(StdPurch + CIS_DRC_Purch + PVA_CustomsVal + OtherNetPurch)
  Box 8 / Box 9        = NI_EU_Dispatches / NI_EU_Acquisitions              // £0 for GB-only firms

CIS Domestic Reverse Charge (VAT Act 1994 s.55A) Asymmetry:
  Supplier (Subcontractor): Box 1 = £0.00   | Box 6 = +NetSale (whole £)   | Invoice: "Reverse charge: s.55A applies"
  Customer (Contractor)   : Box 1 = +20%VAT | Box 4 = +20%VAT | Box 7 = +NetPurch | Box 6 = £0 (NEVER include!)
```

- **Why CIS DRC Purchases Must Stay Out of Box 6:** Unlike B2B overseas services reverse charges (where HMRC requires the UK customer to enter the net value in *both* Box 6 and Box 7), **CIS Domestic Reverse Charge** purchases by a UK main contractor enter **Box 1**, **Box 4**, and **Box 7 ONLY**. On a quarterly GB fit-out contractor with `£180,000` standard commercial sales (`£36,000` VAT), `£25,000` zero-rated residential new-build sales, `£45,000` DRC sales as subcontractor, `£70,000` UK materials (`£14,000` VAT), **`£35,000` CIS DRC electrical subcontractor purchases (`£7,000` self-accounted VAT)**, **`£30,000` PVA HVAC imports (`£6,000` self-accounted VAT)**, and `£2,500` client hospitality (`£500` blocked VAT), exact **Box 6 = `£250,000`** (`£180k + £25k + £45k`). Mistakenly adding the `£35,000` DRC purchase bloats Box 6 to **`£285,000`** (`+14.00%` phantom turnover), triggering HMRC VAT/Corporation Tax turnover reconciliation notices.
- **Postponed VAT Accounting (PVA) Cash-Flow Neutrality:** Rather than paying `£6,000.00` import VAT upfront at the UK border and waiting for a C79 certificate, downloading the monthly **CDS Postponed Import VAT Statement** routes `+£6,000.00` into Box 1, `+£6,000.00` into Box 4 (for a `100%` taxable business; scaled by the recovery percentage if partially exempt), and `+£30,000` customs value into Box 7—yielding **`£0.00` net cash outflow** (`£6,000 - £6,000`). Combined with standard purchases (`£14,000`) and DRC (`£7,000`), total Box 1 = **`£49,000.00`**, Box 4 = **`£27,000.00`** (`£500` entertaining VAT permanently blocked), and **Box 5 payable = `£22,000.00`**.

```text
2026 UK HMRC MTD 9-Box VAT Compliance Pipeline
 ├─ 1. Classify Txns:  Tag STD / ZERO / EXEMPT / CIS_DRC_SALE / CIS_DRC_PURCH / PVA_IMPORT / BLOCKED
 ├─ 2. Regime Branch:  Standard vs FRS 16.5% LCT (<2% OR <£250/qtr) + >=£2,000 CapEx Carve-Out
 ├─ 3. Partial Exempt: Reg 101(4) ceil(Taxable/Total) % -> Test De Minimis (<=£625/mo AND <=50%)
 └─ 4. File & Clear:   Emit Exact Pence Box 1-5 + Truncated Whole-£ Box 6-9 -> £0.00 VAT Control JE
```

## 2. Flat Rate Scheme (`16.5%` LCT), Partial Exemption De Minimis & `£0.00` Clearing JEs

- **Flat Rate Scheme (`VAT Notice 733`) & the `16.5%` Limited Cost Trader Trap:** Small UK businesses (`<= £150,000` VAT-exclusive taxable turnover to join; must exit above `£230,000` VAT-inclusive total income) calculate Box 1 as `FRS_Rate * VAT_Inclusive_Turnover` (including zero-rated and exempt sales) and forfeit ordinary input VAT recovery—**except** on a single purchase of **capital expenditure goods costing `>= £2,000.00` (VAT-inclusive)**. Every quarter, the trader MUST test **Limited Cost Trader (LCT)** status using VAT-inclusive spending on **relevant goods** (excluding services, SaaS, rent, accountancy, food/drink for staff, capital assets, and vehicles/fuel):

```text
Flat Rate Scheme (FRS 16.5% LCT) & Partial Exemption (VAT Notice 706) Formulas
  GrossTurnover       = NetTaxableSales * (1 + VAT_Rate) + ZeroRatedSales + ExemptSales
  IsLimitedCostTrader = (RelevantGoodsIncVAT / GrossTurnover < 0.02) OR (RelevantGoodsIncVAT < £250.00)
  AppliedFRS_Rate     = IsLimitedCostTrader ? 16.50% : SectorFRS_Rate
  FRS_Box5_Payable    = round2(GrossTurnover * AppliedFRS_Rate) - CapExGoodsVAT_IfSinglePurchase>=£2,000

  Reg101(4)_RecovPct  = ceil((TaxableOutputs / (TaxableOutputs + ExemptOutputs)) * 100) / 100
  TotalExemptInputVAT = DirectExemptInputVAT + ResidualInputVAT * (1 - Reg101(4)_RecovPct)
  DeMinimis_PASS      = (TotalExemptInputVAT <= £1,875.00/qtr [£625/mo]) AND (TotalExemptInputVAT <= 50% * TotalInputVAT)
  Box4_Recoverable    = DeMinimis_PASS ? TotalInputVAT : (DirectTaxableInputVAT + ResidualInputVAT * Reg101(4)_RecovPct)
```

  Look closely at the **dual-condition `OR` trap** in the LCT test: on a `£36,000.00` VAT-inclusive quarter (`£30,000` net IT consultancy), buying `£480.00` of relevant goods (`1.33% < 2.00%`) forces the **`16.50%` LCT rate** (`£5,940.00` payable—an effective **`19.80%`** of net sales!), costing **`+£540.00` MORE** than Standard VAT Accounting (`£5,400.00` after `£600.00` input VAT)! Even on a quiet `£10,000.00` VAT-inclusive quarter where relevant goods equal `£220.00` (`2.20% >= 2.00%`), falling under the **`£250.00/quarter` floor** STILL triggers **`16.50%` LCT** (`£1,650.00` vs. `£1,416.67` standard VAT = **`+£233.33` overpayment**). Conversely, a single `£2,400.00` VAT-inclusive server purchase (`>= £2,000.00` capital goods) lets even an LCT reclaim **`£400.00`** in Box 4 (`£5,540.00` net payable).
- **Partial Exemption Standard Method (`Regulation 101(4)`) & De Minimis Cliff:** For a mixed commercial/residential landlord generating `£148,200.00` taxable commercial rent (`20%` VAT = `£29,640.00`) and `£51,800.00` exempt residential rent (`£200,000.00` total), the raw taxable ratio is **`74.10%`**. Under **VAT Regulations 1995 reg. 101(4)**, any fractional recovery percentage rounds **UP** to the next whole percent (**`75.00%`**; two decimal places apply only if residual input tax exceeds `£400,000/month`). On `£12,000.00` direct taxable input VAT and `£4,000.00` residual overhead VAT (`25%` non-recoverable = `£1,000.00`):
  - If direct exempt input VAT is **`£800.00`**, total exempt input tax = **`£1,800.00`** (`<= £1,875.00/qtr` AND `10.71% <= 50.00%`) -> **De Minimis PASS**, recovering **`100%` (`£16,800.00`)** in Box 4 (`£0.00` irrecoverable!).
  - Add just `£600.00` of direct exempt roof repairs (`£1,400.00` direct exempt), and total exempt input tax jumps to **`£2,400.00`** (`> £1,875.00`) -> **De Minimis FAIL**, forfeiting the entire **`£2,400.00`** from Box 4 (`£15,000.00` reclaimed; `£2,400.00` expensed to P&L; `£14,640.00` Box 5 payable)!

## 3. Runnable Node.js 2026 UK HMRC MTD 9-Box VAT Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const gbp = (n) => `${n < 0 ? '-' : ''}£${Math.abs(r2(n)).toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

// 1. Standard MTD 9-Box Engine (CIS DRC Box 1/4/7 vs Box 6 Exclusion + PVA Imports + Blocked VAT)
export function computeMtd9Box(txns) {
  let b1 = 0, b2 = 0, b4 = 0, b6Raw = 0, b7Raw = 0, drcPurchNet = 0, blockedVat = 0;
  for (const t of txns) {
    const vat = r2(t.net * t.vatRate);
    if (t.type === 'STD_SALE') { b1 = r2(b1 + vat); b6Raw += t.net; }
    else if (t.type === 'ZERO_SALE' || t.type === 'DRC_SALE') { b6Raw += t.net; }
    else if (t.type === 'STD_PURCH') { b4 = r2(b4 + vat); b7Raw += t.net; }
    else if (t.type === 'DRC_PURCH') { b1 = r2(b1 + vat); b4 = r2(b4 + vat); b7Raw += t.net; drcPurchNet += t.net; }
    else if (t.type === 'PVA_IMPORT') { b1 = r2(b1 + vat); b4 = r2(b4 + vat); b7Raw += t.net; }
    else if (t.type === 'BLOCKED_ENT') { blockedVat = r2(blockedVat + vat); b7Raw += t.net; }
  }
  const b3 = r2(b1 + b2), b5Signed = r2(b3 - b4);
  return {
    box1: b1, box2: b2, box3: b3, box4: b4, box5: Math.abs(b5Signed),
    direction: b5Signed >= 0 ? 'PAYABLE_TO_HMRC' : 'RECLAIM_FROM_HMRC',
    box6: Math.trunc(b6Raw), box7: Math.trunc(b7Raw), box8: 0, box9: 0,
    blockedVat, buggyBox6WithDrc: Math.trunc(b6Raw + drcPurchNet),
  };
}

// 2. Flat Rate Scheme (FRS) & 16.5% Limited Cost Trader (<2% OR <£250/qtr) + >=£2,000 CapEx Reclaim
export function evalFrs({ name, netSales, exemptSales = 0, vatRate = 0.20, sectorRate, relGoodsIncVat, stdInputVat, capexGoodsIncVat = 0 }) {
  const outVat = r2(netSales * vatRate);
  const gross = r2(netSales + outVat + exemptSales);
  const goodsPct = relGoodsIncVat / gross;
  const isLct = goodsPct < 0.02 || relGoodsIncVat < 250;
  const appliedRate = isLct ? 0.165 : sectorRate;
  const capexReclaim = capexGoodsIncVat >= 2000 ? r2(capexGoodsIncVat - capexGoodsIncVat / (1 + vatRate)) : 0;
  const frsBox5 = r2(r2(gross * appliedRate) - capexReclaim);
  const stdBox5 = r2(outVat - stdInputVat - capexReclaim);
  return { name, gross, goodsPct, isLct, appliedRate, capexReclaim, frsBox5, stdBox5, frsExtraCost: r2(frsBox5 - stdBox5) };
}

// 3. Partial Exemption Standard Method (Reg 101(4) ceil %) & De Minimis (<=£1,875/qtr AND <=50%)
export function evalPartialExemption({ name, taxableOut, exemptOut, directTaxIn, directExemptIn, residualIn }) {
  const rawRatio = taxableOut / (taxableOut + exemptOut);
  const recoveryPct = Math.ceil(rawRatio * 100) / 100;
  const recovResidual = r2(residualIn * recoveryPct);
  const totalExemptInput = r2(directExemptIn + r2(residualIn - recovResidual));
  const totalInput = r2(directTaxIn + directExemptIn + residualIn);
  const exemptShare = totalExemptInput / totalInput;
  const deMinimisPass = totalExemptInput <= 1875 && exemptShare <= 0.50;
  const box4Reclaim = deMinimisPass ? totalInput : r2(directTaxIn + recovResidual);
  const irrecoverableVat = r2(totalInput - box4Reclaim);
  const outputVat = r2(taxableOut * 0.20);
  const box5Payable = r2(outputVat - box4Reclaim);
  return { name, rawRatio, recoveryPct, totalExemptInput, totalInput, exemptShare, deMinimisPass, box4Reclaim, irrecoverableVat, outputVat, box5Payable };
}

// 4. Balanced £0.00 VAT Control Clearing Journal Entry Verifier
const verifyJe = (lines) => {
  const dr = r2(lines.reduce((s, x) => s + x.dr, 0)), cr = r2(lines.reduce((s, x) => s + x.cr, 0));
  return { dr, cr, proof: r2(dr - cr) };
};

const contractor = computeMtd9Box([
  { type: 'STD_SALE', net: 180000, vatRate: 0.20 },
  { type: 'ZERO_SALE', net: 25000, vatRate: 0.00 },
  { type: 'DRC_SALE', net: 45000, vatRate: 0.20 },
  { type: 'STD_PURCH', net: 70000, vatRate: 0.20 },
  { type: 'DRC_PURCH', net: 35000, vatRate: 0.20 },
  { type: 'PVA_IMPORT', net: 30000, vatRate: 0.20 },
  { type: 'BLOCKED_ENT', net: 2500, vatRate: 0.20 },
]);

const frsCases = [
  evalFrs({ name: 'IT Co (LCT: <2% goods)', netSales: 30000, sectorRate: 0.145, relGoodsIncVat: 480, stdInputVat: 600 }),
  evalFrs({ name: 'IT Co (Sector 14.5%: >=2% & >=£250)', netSales: 30000, sectorRate: 0.145, relGoodsIncVat: 900, stdInputVat: 600 }),
  evalFrs({ name: 'Quiet Qtr (LCT: 2.20% BUT <£250)', netSales: 8333.33, sectorRate: 0.145, relGoodsIncVat: 220, stdInputVat: 250 }),
  evalFrs({ name: 'IT Co + £2,400 CapEx Server (LCT)', netSales: 30000, sectorRate: 0.145, relGoodsIncVat: 480, stdInputVat: 600, capexGoodsIncVat: 2400 }),
];

const pePass = evalPartialExemption({ name: 'De Minimis PASS', taxableOut: 148200, exemptOut: 51800, directTaxIn: 12000, directExemptIn: 800, residualIn: 4000 });
const peFail = evalPartialExemption({ name: 'De Minimis FAIL', taxableOut: 148200, exemptOut: 51800, directTaxIn: 12000, directExemptIn: 1400, residualIn: 4000 });

const jeContractor = verifyJe([
  { acct: 'DR Output VAT Control (Std £36k + DRC £7k + PVA £6k)', dr: 49000, cr: 0 },
  { acct: 'CR Input VAT Control (Std £14k + DRC £7k + PVA £6k)', dr: 0, cr: 27000 },
  { acct: 'CR HMRC VAT Control Payable (Box 5)', dr: 0, cr: 22000 },
]);

const jePeFail = verifyJe([
  { acct: 'DR Output VAT Control (Box 1)', dr: peFail.outputVat, cr: 0 },
  { acct: 'DR Irrecoverable Partial Exemption VAT Expense (P&L)', dr: peFail.irrecoverableVat, cr: 0 },
  { acct: 'CR Input VAT Control — Total Period Input Tax', dr: 0, cr: peFail.totalInput },
  { acct: 'CR HMRC VAT Control Payable (Box 5)', dr: 0, cr: peFail.box5Payable },
]);

console.log('MTD_9BOX:', { b1: gbp(contractor.box1), b3: gbp(contractor.box3), b4: gbp(contractor.box4), b5: gbp(contractor.box5), b6: contractor.box6, b7: contractor.box7, buggyB6: contractor.buggyBox6WithDrc });
console.log('FRS_MATRIX:', frsCases.map((c) => ({ name: c.name, gross: gbp(c.gross), goodsPct: pct(c.goodsPct), lct: c.isLct, rate: pct(c.appliedRate), frsBox5: gbp(c.frsBox5), stdBox5: gbp(c.stdBox5), extraCost: gbp(c.frsExtraCost) })));
console.log('PE_TESTS:', [pePass, peFail].map((p) => ({ name: p.name, raw: pct(p.rawRatio), reg101: pct(p.recoveryPct), exemptIn: gbp(p.totalExemptInput), share: pct(p.exemptShare), pass: p.deMinimisPass, box4: gbp(p.box4Reclaim), irrecov: gbp(p.irrecoverableVat), box5: gbp(p.box5Payable) })));
console.log('JE_PROOFS:', { contractor: { dr: gbp(jeContractor.dr), cr: gbp(jeContractor.cr), diff: gbp(jeContractor.proof) }, peFail: { dr: gbp(jePeFail.dr), cr: gbp(jePeFail.cr), diff: gbp(jePeFail.proof) } });
```

## 4. Verified 2026 UK HMRC MTD 9-Box, FRS `16.5%`, Partial Exemption & `£0.00` JE Tie-Out

**GB Construction Contractor MTD 9-Box Return (Standard + CIS DRC + PVA Import + Blocked Hospitality):**

| HMRC MTD Box | Exact Filed Value | Transaction Composition / Statutory Rule | Common Spreadsheet Bug Prevented |
| :--- | ---: | :--- | :--- |
| **Box 1** (VAT Due on Sales & Self-Accounted) | **`£49,000.00`** | `£36,000.00` Std Sales + `£7,000.00` CIS DRC Purch + `£6,000.00` PVA Import | Omitting DRC/PVA self-accounted output VAT |
| **Box 2** (NI EU Goods Acquisitions) | **`£0.00`** | GB-only entity (Windsor Framework N/A) | Legacy pre-Brexit EU acquisition posting |
| **Box 3** (Total VAT Due: `Box 1 + Box 2`) | **`£49,000.00`** | Exact penny sum (`£49,000.00 + £0.00`) | Manual Box 3 override mismatch |
| **Box 4** (VAT Reclaimed on Purchases) | **`£27,000.00`** | `£14,000.00` UK Std + `£7,000.00` CIS DRC + `£6,000.00` PVA (`£500` ent. blocked) | Reclaiming blocked client entertaining VAT |
| **Box 5** (Net VAT Payable to HMRC) | **`£22,000.00`** | `Box 3 - Box 4` (**`PAYABLE_TO_HMRC`**; exact `£0.00` cash hit from DRC & PVA) | Double-paying import VAT at port |
| **Box 6** (Total Net Outputs — Whole `£`) | **`£250,000`** | `£180,000` Std + `£25,000` Zero + `£45,000` DRC Sales (**Excludes `£35k` DRC Purch!**) | Adding DRC purch bloats Box 6 to **`£285,000`**! |
| **Box 7** (Total Net Inputs — Whole `£`) | **`£137,500`** | `£70,000` Std + `£35,000` DRC Purch + `£30,000` PVA Customs + `£2,500` Hosp. | Dropping PVA customs value from Box 7 |
| **Box 8 / Box 9** (NI EU Dispatches / Acq.) | **`£0` / `£0`** | GB-only entity (`£0` whole pounds) | Populating GB exports/imports in Box 8/9 |

**Flat Rate Scheme (FRS) `16.50%` Limited Cost Trader vs. Sector `14.50%` vs. Standard VAT Accounting:**

| Quarterly Scenario (IT Consultancy `14.50%` Sector) | VAT-Inc Turnover | Relevant Goods (`%`) | LCT Trigger? | Applied Rate | CapEx Reclaim | **FRS Box 5** | **Standard Box 5** | **FRS Extra Cost / (Saving)** |
| :--- | ---: | :---: | :---: | :---: | ---: | ---: | ---: | ---: |
| **IT Co — Goods `< 2%` (`£480` goods)** | `£36,000.00` | `£480.00` (`1.33%`) | **YES (`<2%`)** | **`16.50%`** | `£0.00` | **`£5,940.00`** | `£5,400.00` | **`+£540.00` (OVERPAID)** |
| **IT Co — Non-LCT (`£900` goods)** | `£36,000.00` | `£900.00` (`2.50%`) | **NO** | **`14.50%`** | `£0.00` | **`£5,220.00`** | `£5,400.00` | **`-£180.00` (SAVING)** |
| **Quiet Quarter — `>= 2%` BUT `< £250`** | `£10,000.00` | `£220.00` (`2.20%`) | **YES (`<£250`)** | **`16.50%`** | `£0.00` | **`£1,650.00`** | `£1,416.67` | **`+£233.33` (OVERPAID)** |
| **IT Co + `£2,400` Single Server CapEx** | `£36,000.00` | `£480.00` (`1.33%`) | **YES (`<2%`)** | **`16.50%`** | **`£400.00`** | **`£5,540.00`** | `£5,000.00` | **`+£540.00` (`£400` saved!)** |

**Partial Exemption Standard Method (`£148,200` Taxable / `£51,800` Exempt -> `74.10%` Raw -> Reg. 101(4) `75.00%` Rounded Up):**

| Partial Exemption Scenario | Direct Taxable / Exempt / Residual | Exempt Input Tax (`<= £1,875?`) | Share of Total (`<= 50%?`) | **De Minimis Verdict** | **Box 4 Reclaim** | **Irrecoverable P&L** | **Box 5 Payable** |
| :--- | :---: | ---: | :---: | :---: | ---: | ---: | ---: |
| **Advisory/Property (PASS)** | `£12,000` / `£800` / `£4,000` | **`£1,800.00`** (`PASS`) | `10.71%` (`PASS`) | **PASS (`100%` Recov)** | **`£16,800.00`** | **`£0.00`** | **`£12,840.00`** |
| **Mixed Landlord (FAIL)** | `£12,000` / `£1,400` / `£4,000` | **`£2,400.00`** (`FAIL`) | `13.79%` (`PASS`) | **FAIL (Blocked!)** | **`£15,000.00`** | **`£2,400.00`** | **`£14,640.00`** |

- **Balanced `£0.00` Period-End VAT Control Clearing Journal Entries:**
  - **GB Construction Contractor (Scenario A):** `DR Output VAT Control £49,000.00` (`£36,000` Std + `£7,000` CIS DRC + `£6,000` PVA) / `CR Input VAT Control £27,000.00` (`£14,000` Std + `£7,000` CIS DRC + `£6,000` PVA) / `CR HMRC VAT Control Payable (Box 5) £22,000.00` -> **Total DR `£49,000.00` = Total CR `£49,000.00` (`£0.00` Variance)**.
  - **Partially Exempt Landlord (De Minimis FAIL):** `DR Output VAT Control £29,640.00` / `DR Irrecoverable Partial Exemption VAT Expense (P&L) £2,400.00` / `CR Input VAT Control £17,400.00` / `CR HMRC VAT Control Payable (Box 5) £14,640.00` -> **Total DR `£32,040.00` = Total CR `£32,040.00` (`£0.00` Variance)**.

> *Disclaimer: Technical educational and preparation reference for UK HMRC Making Tax Digital (MTD) 9-Box VAT calculations, Construction CIS Domestic Reverse Charge (`VAT Act 1994 s.55A`), Postponed VAT Accounting (PVA), Flat Rate Scheme Limited Cost Trader rules (`VAT Notice 733`), and Partial Exemption (`VAT Notice 706`) only—not ICAEW/ACCA chartered accountant, tax advisor, legal, or HMRC filing advice. Confirm Capital Goods Scheme (`>= £250,000` property / `>= £50,000` IT), annual Partial Exemption adjustments, Northern Ireland Windsor Framework status, and MTD API digital-link rules with a qualified UK VAT specialist before submitting returns.*

*Author disclosure: I maintain the browser-local UK MTD VAT calculator and 9-Box reconciliation workbench [UkVatMtdSheet](https://ukvat.hanzilla.co), its zero-dependency MIT Node.js CLI companion [uk-hmrc-mtd-vat-drc-frs-cli](https://github.com/hanzili/uk-hmrc-mtd-vat-drc-frs-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these HMRC 9-Box CIS DRC/PVA routings, FRS `16.5%` LCT tests, Partial Exemption Regulation 101(4) De Minimis checks, and `£0.00` VAT Control clearing JEs entirely client-side.*
