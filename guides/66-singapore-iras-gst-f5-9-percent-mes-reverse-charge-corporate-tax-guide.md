---
title: 'Engineering a 2026 Singapore IRAS GST Form F5 (9% Rate) & YA 2026 Corporate Tax Engine in JavaScript: Boxes 1–13, MES, Reverse Charge, Reg 26/27 & PTE vs SUTE Math'
published: true
tags: [nodejs, singapore, tax, accounting]
description: 'Deterministic 2026 Singapore IRAS GST Form F5 (9% rate) & YA 2026 Corporate Tax engine in JavaScript: S$1.8M standard-rated, S$950K zero-rated exports, S$120K exempt De Minimis test (<=S$40K/mo & <=5%), S$240K Reverse Charge imported B2B services (Boxes 1/5/6/7/14), Reg 26/27 disallowed motor/club GST (S$4.5K), MES S$420K suspended import GST (Box 9), Box 4 vs Box 13 tie-out (S$0.00 GL JE), and YA 2026 17% CIT Partial Tax Exemption (PTE) vs Start-Up Tax Exemption (SUTE).'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/66-singapore-iras-gst-f5-9-percent-mes-reverse-charge-corporate-tax-guide.md'
---

**DIY Singapore GST Form F5 and Form C-S spreadsheets** trigger IRAS Assisted Self-Help Kit (`ASK`) audit queries, `5%`–`200%` late/incorrect return penalties, and unnecessary Customs cash-flow drag across five recurring engineering bugs: claiming **`9%` input GST on Regulation 26/27 disallowed expenses** (private passenger `S`-plate motor car leasing/maintenance `S$40,000.00` and country club subscriptions `S$10,000.00`)—illegally inflating Box 7 by **`S$4,500.00`**; reporting **Reverse Charge (`RC`) imported B2B services (`S$240,000.00`)** inside **Box 13 Accounting Revenue** instead of **Boxes 1, 5, 6, 7, and 14 ONLY**—corrupting P&L revenue by `S$240,000.00` and breaking the mandatory IRAS Box 4 (`S$3,110,000.00`) minus Box 13 (`S$2,870,000.00`) reconciliation; failing to test **BOTH prongs of the `Reg 28` De Minimis Rule** (`<= S$40,000/month` average AND `<= 5%` of total own supplies)—missing that a single extra dollar of realized FX exempt gains beyond `S$120,000.00/quarter` triggers `Reg 29` partial-exemption apportionment (rounded UP to the nearest whole percent, e.g., `94.83% -> 95%`, turning `S$1,080.00` of RC GST into permanent irrecoverable cost); omitting **Major Exporter Scheme (`MES`) Box 9** suspended imports (`S$420,000.00`, saving **`S$37,800.00`** in upfront `9%` Singapore Customs cash outlay); and misapplying **YA 2026 `17%` Corporate Tax Start-Up Tax Exemption (`SUTE`: `75%` first `S$100K` + `50%` next `S$100K`)** to a Year-4+ company restricted to **Partial Tax Exemption (`PTE`: `75%` first `S$10K` + `50%` next `S$190K`)**—understating corporate tax payable by **`S$3,825.00`**. Running Singapore GST F5 and YA 2026 CIT engines locally keeps sales ledgers, FX treasury gains, supplier tax invoices, and IRAS filing workpapers completely confidential.

## 1. IRAS GST Form F5 (`9%` Rate): Boxes 1–14, De Minimis Rule, Reg 26/27 & Reverse Charge

Effective January 1, 2024 and continuing through 2026, Singapore's standard **Goods and Services Tax (`GST`)** rate is **`9.00%`**. Consider a quarterly GST-registered Singapore trading and SaaS `Pte Ltd` (a member of a partially-exempt GST group or voluntary Reverse Charge reporter with Major Exporter Scheme status):
- **Box 1 — Total Value of Standard-Rated Supplies (`S$2,040,000.00`):** Combines local Singapore standard-rated supplies (**`S$1,800,000.00`**, `9%` output GST = `S$162,000.00`) PLUS **Reverse Charge (`RC`) imported B2B services (`S$240,000.00`**, e.g. overseas cloud/consulting invoices from non-GST-registered foreign vendors, `9%` self-accounted output GST = `S$21,600.00`).
- **Box 2 — Total Value of Zero-Rated Supplies (`S$950,000.00`):** Direct export of physical goods (`s21(1)`, supported by bills of lading/export permits within 60 days) and international B2B SaaS services supplied to overseas customers (`s21(3)`).
- **Box 3 — Total Value of Exempt Supplies (`S$120,000.00`):** Net realized foreign-exchange gains and financial interest income (`Fourth Schedule` exempt supplies).
  - **`Reg 28` De Minimis Rule Dual Test:** Exempt supplies qualify for `100%` input tax recovery ONLY if **both** tests pass: (1) monthly average exempt supplies **`<= S$40,000.00/month`** (`S$120,000 / 3 = S$40,000.00/mo` -> **PASSES on the exact boundary!**), AND (2) exempt supplies **`<= 5.00%`** of total own supplies (`S$120,000 / S$2,870,000 = ` **`4.18% <= 5.00%`** -> **PASS**).
  - **De Minimis Breach Sensitivity (`S$150,000.00` Exempt Supplies):** If quarterly exempt FX gains rose by just `S$30,000` to `S$150,000.00` (`S$50,000/mo > S$40,000` AND `5.17% > 5%`), the company **fails De Minimis**. Under `Reg 29(2)(d)`, residual input tax (including RC input GST) is apportioned by `(Box1_own + Box2) / (Box1_own + Box2 + Box3) = S$2,750,000 / S$2,900,000 = 94.8276%`, which **IRAS mandates rounding UP to the nearest whole percentage (`95%`)**—making `5%` (**`S$1,080.00`** on `S$21,600` RC GST) a permanent unrecoverable P&L expense!
- **Box 5 — Total Value of Taxable Purchases (`S$1,340,000.00`):** Starts from `S$1,150,000.00` total local taxable purchases (`S$103,500.00` gross input GST) and **excludes `S$50,000.00` of Regulation 26/27 disallowed expenses** (`S$40,000` passenger motor car lease/maintenance + `S$10,000` country club fees -> **`S$4,500.00` disallowed input GST**), leaving `S$1,100,000.00` allowable local purchases PLUS **`S$240,000.00`** Reverse Charge imported services = **`S$1,340,000.00`**.
- **Boxes 6, 7 & 8 — Net GST Payable (`S$63,000.00`):**
  - **Box 6 (Output Tax Due):** `S$162,000.00` (local) + `S$21,600.00` (RC) = **`S$183,600.00`**.
  - **Box 7 (Input Tax Claimed):** `S$99,000.00` (claimable local = `S$103,500 - S$4,500`) + `S$21,600.00` (RC input, 100% claimable under De Minimis pass) = **`S$120,600.00`**.
  - **Box 8 (Net GST Payable to IRAS):** `S$183,600.00 - S$120,600.00 = ` **`S$63,000.00`**.
- **Boxes 9–14 — MES, Tourist Refund (`eTRS`), Revenue Tie-Out & Reverse Charge Disclosure:**
  - **Box 9 (`MES` Imports):** **`S$420,000.00`** of inventory imported under the **Major Exporter Scheme (`MES`)** (available when zero-rated supplies exceed `50%` of total supplies or `S$10M/yr`), suspending **`S$37,800.00`** (`9%`) of import GST at Singapore Customs!
  - **Box 10 (Tourist Refund Scheme / `eTRS`):** `No` (`S$0.00`; applies only to participating retailers issuing eTRS refunds on `>= S$100` qualifying tourist purchases via the Central Refund Agency).
  - **Box 11 (Bad Debt Relief) & Box 12 (Pre-Registration Claims):** `No` (`S$0.00`; bad debt relief under `Reg 104` requires `>= 12` months overdue plus reasonable recovery steps).
  - **Box 13 (Accounting Revenue):** **`S$2,870,000.00`** (`S$1,800,000 + S$950,000 + S$120,000`). **CRITICAL IRAS CHECK:** Box 4 (`S$3,110,000.00`) minus Box 13 (`S$2,870,000.00`) equals **`S$240,000.00`**—reconciling *to the exact cent* with **Box 14 (`Yes` — `S$240,000.00` Reverse Charge imported services)**!

```text
IRAS GST Form F5 (9% Rate) Core Reconciliation & Reg 28 De Minimis Equations
  DeMinimis_Test   = (Exempt / 3 <= S$40,000) AND (Exempt / OwnSupplies <= 5.00%)
                   = (S$40,000 <= S$40,000 [PASS]) AND (4.18% <= 5.00% [PASS]) -> 100% Recovery!
  Box 1 (Std + RC) = S$1,800,000 + S$240,000 (RC)                  = S$2,040,000.00
  Box 4 (1+2+3)    = S$2,040,000 + S$950,000 + S$120,000           = S$3,110,000.00
  Box 5 (Purch+RC) = (S$1,150,000 - S$50,000 Reg26/27) + S$240,000 = S$1,340,000.00
  Box 6 (Out GST)  = (S$1,800,000 * 9%) + (S$240,000 * 9%)         = S$183,600.00
  Box 7 (In GST)   = (S$103,500 - S$4,500 Disallowed) + S$21,600   = S$120,600.00
  Box 8 (Net Pay)  = Box 6 - Box 7 = S$183,600 - S$120,600         = S$63,000.00 Payable to IRAS
  Box 4 - Box 13   = S$3,110,000 - S$2,870,000                     = S$240,000.00 === Box 14 RC Exact!
```

```text
Singapore IRAS GST F5 (9%) & YA 2026 Corporate Tax Verification Pipeline
 ├─ 1. De Minimis:  Test S$120K exempt (S$40K/mo & 4.18%) -> PASS (vs S$150K fail -> 95% Reg 29 ceiling)
 ├─ 2. Reg 26/27:   Scrub S$50K motor/club (S$4,500 GST) -> Expensed to P&L, excluded from Box 5 & Box 7
 ├─ 3. RC & MES:    Report S$240K RC in Boxes 1/5/6/7/14 (excl. Box 13); report S$420K MES in Box 9
 ├─ 4. GL Clear:    Clear Output (S$183.6K) + Disallowed (S$4.5K) vs Input (S$125.1K) + Payable (S$63K) = S$0.00
 └─ 5. YA 2026 CIT: Compare 17% PTE (S$59,075 / 13.13% ETR) vs SUTE (S$55,250 / 12.28% ETR) on S$450K CI
```

## 2. YA 2026 Singapore Corporate Tax (`17%`): Partial Tax Exemption (`PTE`) vs. Start-Up (`SUTE`)

Singapore levies a flat **`17.00%` headline Corporate Income Tax (`CIT`)** rate under a single-tier territorial system (no capital gains tax, no dividend withholding tax), dramatically lowered for SMEs and startups via two mutually exclusive statutory exemption tiers on the first **`S$200,000.00`** of Normal Chargeable Income:
- **Partial Tax Exemption (`PTE` — All Standard Companies, Year 4+):**
  - `75%` exempt on first `S$10,000.00` = **`S$7,500.00`** exempt
  - `50%` exempt on next `S$190,000.00` = **`S$95,000.00`** exempt
  - **Maximum Statutory PTE Exemption = `S$102,500.00`** (max tax shield = **`S$17,425.00`**).
- **Start-Up Tax Exemption (`SUTE` — First 3 Consecutive YAs of Qualifying Newly Incorporated `Pte Ltd`):** Requires incorporation in Singapore, `<= 20` shareholders (either all individuals, or at least one individual holding `>= 10%` ordinary shares), and excluding investment-holding or property-development companies:
  - `75%` exempt on first `S$100,000.00` = **`S$75,000.00`** exempt
  - `50%` exempt on next `S$100,000.00` = **`S$50,000.00`** exempt
  - **Maximum Statutory SUTE Exemption = `S$125,000.00`** (max tax shield = **`S$21,250.00`** — saving **`S$3,825.00`** more than PTE!).
- **Exact YA 2026 Comparison Across Chargeable Income Levels:**
  - At **`S$200,000.00` Chargeable Income:** PTE pays **`S$16,575.00`** (`8.29%` ETR) vs. SUTE **`S$12,750.00`** (`6.38%` ETR) -> **`S$3,825.00`** saved (`-191 bps`).
  - At **`S$450,000.00` Chargeable Income (Worked Example):** PTE exempts `S$102,500.00` (`S$347,500.00` taxable @ `17%` = **`S$59,075.00`**, **`13.13%` ETR**) vs. SUTE exempting `S$125,000.00` (`S$325,000.00` taxable @ `17%` = **`S$55,250.00`**, **`12.28%` ETR**) -> **`S$3,825.00`** saved (`-85 bps`) before any annual Singapore Budget CIT Rebate!

```text
YA 2026 Singapore Corporate Income Tax (17% Flat) — PTE vs. SUTE on S$450,000 Chargeable Income
  PTE (Year 4+) : Exempt = (S$10,000 * 75%) + (S$190,000 * 50%)  = S$102,500.00
                  Net CI = S$450,000 - S$102,500 = S$347,500.00 -> Tax @ 17% = S$59,075.00 (13.13% ETR)
  SUTE (YA 1-3) : Exempt = (S$100,000 * 75%) + (S$100,000 * 50%) = S$125,000.00
                  Net CI = S$450,000 - S$125,000 = S$325,000.00 -> Tax @ 17% = S$55,250.00 (12.28% ETR)
  SUTE Advantage: S$59,075.00 - S$55,250.00 = S$3,825.00 exact statutory tax reduction (-0.85% ETR)!
```

## 3. Runnable Node.js 2026 Singapore IRAS GST F5 (9%) & YA 2026 Corporate Tax Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const sgd = (n) => `${n < 0 ? '-' : ''}S$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// 1. IRAS GST Form F5 (9% Rate) Engine: Boxes 1–14, De Minimis, Reg 26/27, Reverse Charge & MES
export function runSgGstF5({
  gstRate = 0.09,
  stdSupplies = 1_800_000,
  zeroRatedExports = 950_000,
  exemptSupplies = 120_000,
  reverseChargeServices = 240_000,
  grossTaxablePurchases = 1_150_000,
  reg26_27Disallowed = { motorCar: 40_000, clubSub: 10_000 },
  mesImports = 420_000,
  monthsInPeriod = 3,
} = {}) {
  const ownSupplies = r2(stdSupplies + zeroRatedExports + exemptSupplies);
  const exemptMonthly = r2(exemptSupplies / monthsInPeriod);
  const exemptPct = r4((exemptSupplies / ownSupplies) * 100);
  const deMinimisPass = exemptMonthly <= 40_000 && exemptSupplies / ownSupplies <= 0.05;

  // IRAS Reg 29(2)(d): If De Minimis fails, recovery ratio rounds UP to nearest whole %
  const rawRecoveryRatio = (stdSupplies + zeroRatedExports) / ownSupplies;
  const irasRecoveryRatio = deMinimisPass ? 1.0 : Math.ceil(rawRecoveryRatio * 100) / 100;

  const disallowedPurch = r2(reg26_27Disallowed.motorCar + reg26_27Disallowed.clubSub);
  const allowLocalPurch = r2(grossTaxablePurchases - disallowedPurch);

  // Form F5 Boxes 1-14
  const box1 = r2(stdSupplies + reverseChargeServices);
  const box2 = r2(zeroRatedExports);
  const box3 = r2(exemptSupplies);
  const box4 = r2(box1 + box2 + box3);
  const box5 = r2(allowLocalPurch + reverseChargeServices);

  const localOutGst = r2(stdSupplies * gstRate);
  const rcOutGst    = r2(reverseChargeServices * gstRate);
  const box6        = r2(localOutGst + rcOutGst);

  const grossLocalInGst = r2(grossTaxablePurchases * gstRate);
  const disallowedInGst = r2(disallowedPurch * gstRate);
  const allowLocalInGst = r2(grossLocalInGst - disallowedInGst);
  const claimableRcGst  = r2(rcOutGst * irasRecoveryRatio);
  const irrecovRcGst    = r2(rcOutGst - claimableRcGst);
  const box7            = r2(allowLocalInGst + claimableRcGst);
  const box8            = r2(box6 - box7);
  const box9Mes         = r2(mesImports);
  const mesCashSaved    = r2(mesImports * gstRate);
  const box13Revenue    = ownSupplies;
  const box4Minus13     = r2(box4 - box13Revenue);

  // Balanced S$0.00 Quarterly GST Clearing GL Entry
  const glDr = r2(box6 + disallowedInGst + irrecovRcGst);
  const glCr = r2(grossLocalInGst + rcOutGst + box8);
  return {
    ownSupplies, exemptMonthly, exemptPct, deMinimisPass, irasRecoveryRatio,
    box1, box2, box3, box4, box5, box6, box7, box8, box9Mes, mesCashSaved, box13Revenue, box4Minus13,
    localOutGst, rcOutGst, grossLocalInGst, disallowedInGst, allowLocalInGst, claimableRcGst, irrecovRcGst,
    glCheck: { dr: glDr, cr: glCr, variance: r2(glDr - glCr) },
  };
}

// 2. YA 2026 Singapore Corporate Income Tax (17% Flat): PTE vs. SUTE Comparison
export function runSgCorporateTax(chargeableIncome = 450_000, citRate = 0.17) {
  const pteExempt  = r2(Math.min(chargeableIncome, 10_000) * 0.75 + Math.max(0, Math.min(chargeableIncome - 10_000, 190_000)) * 0.50);
  const suteExempt = r2(Math.min(chargeableIncome, 100_000) * 0.75 + Math.max(0, Math.min(chargeableIncome - 100_000, 100_000)) * 0.50);
  const pteNetCi   = r2(chargeableIncome - pteExempt);
  const suteNetCi  = r2(chargeableIncome - suteExempt);
  const pteTax     = r2(pteNetCi * citRate);
  const suteTax    = r2(suteNetCi * citRate);
  return {
    chargeableIncome,
    pte:  { exempt: pteExempt,  netCi: pteNetCi,  tax: pteTax,  etrPct: r4((pteTax / chargeableIncome) * 100) },
    sute: { exempt: suteExempt, netCi: suteNetCi, tax: suteTax, etrPct: r4((suteTax / chargeableIncome) * 100) },
    suteSavings: r2(pteTax - suteTax),
  };
}

const f5 = runSgGstF5();
const f5Fail = runSgGstF5({ exemptSupplies: 150_000 });
const cit450 = runSgCorporateTax(450_000);
const cit200 = runSgCorporateTax(200_000);

console.log('IRAS_GST_F5_PRIMARY:', {
  deMinimis: `${f5.deMinimisPass ? 'PASS' : 'FAIL'} (${sgd(f5.exemptMonthly)}/mo | ${f5.exemptPct.toFixed(2)}%)`,
  box1: sgd(f5.box1), box2: sgd(f5.box2), box3: sgd(f5.box3), box4: sgd(f5.box4), box5: sgd(f5.box5),
  box6: sgd(f5.box6), box7: sgd(f5.box7), box8Payable: sgd(f5.box8),
  box9Mes: `${sgd(f5.box9Mes)} (saves ${sgd(f5.mesCashSaved)})`,
  box4Vs13Diff: `${sgd(f5.box4Minus13)} (matches Box 14 RC!)`,
  glProof: `${sgd(f5.glCheck.dr)} = ${sgd(f5.glCheck.cr)} (${sgd(f5.glCheck.variance)})`,
});
console.log('DE_MINIMIS_FAIL_SENSITIVITY:', {
  exempt: sgd(f5Fail.box3), deMinimis: f5Fail.deMinimisPass, irasRatio: `${(f5Fail.irasRecoveryRatio * 100).toFixed(0)}%`,
  irrecovRcCost: sgd(f5Fail.irrecovRcGst), box8Payable: sgd(f5Fail.box8),
});
console.log('YA_2026_CIT:', {
  ci450_PTE: `${sgd(cit450.pte.tax)} (${cit450.pte.etrPct.toFixed(2)}% ETR)`,
  ci450_SUTE: `${sgd(cit450.sute.tax)} (${cit450.sute.etrPct.toFixed(2)}% ETR)`,
  ci450_Savings: sgd(cit450.suteSavings),
  ci200_SUTE: `${sgd(cit200.sute.tax)} (${cit200.sute.etrPct.toFixed(2)}% ETR) vs PTE ${sgd(cit200.pte.tax)} (${cit200.pte.etrPct.toFixed(2)}%)`,
});
```

## 4. Verified 2026 IRAS GST Form F5 Boxes 1–14 Tie-Out & YA 2026 PTE vs. SUTE Comparison

**Singapore IRAS GST Form F5 (`9%` Standard Rate) Quarterly Filing Schedule:**

| IRAS Form F5 Box | Statutory Description | Calculation & Rule Notes | **Exact F5 Value (`S$`)** |
| :---: | :--- | :--- | ---: |
| **Box 1** | Standard-Rated Supplies | Own `S$1,800,000` + Reverse Charge `S$240,000` | **`S$2,040,000.00`** |
| **Box 2** | Zero-Rated Supplies | Exported goods & `s21(3)` international SaaS | **`S$950,000.00`** |
| **Box 3** | Exempt Supplies | Realized FX/financial gains (`4.18%` / `S$40K/mo` -> De Minimis PASS) | **`S$120,000.00`** |
| **Box 4** | Total Supplies (`Box 1 + 2 + 3`) | Reconciles to `Box 13 + Box 14 RC` (`S$2.87M + S$240K`) | **`S$3,110,000.00`** |
| **Box 5** | Total Taxable Purchases | `S$1,150,000 - S$50,000` Reg 26/27 + `S$240,000` RC | **`S$1,340,000.00`** |
| **Box 6** | Output Tax Due (`9%`) | `S$162,000.00` (local) + `S$21,600.00` (RC self-accounted) | **`S$183,600.00`** |
| **Box 7** | Input Tax & Refunds Claimed | `S$99,000.00` (`S$103.5K - S$4.5K` Reg 26/27) + `S$21,600.00` (RC) | **`S$120,600.00`** |
| **Box 8** | **Net GST Payable to IRAS** | **`Box 6 - Box 7`** (Due 1 month after accounting period end) | **`S$63,000.00`** |
| **Box 9** | Goods Imported Under `MES` / Approved Schemes | Suspends `S$37,800.00` (`9%`) Customs import GST cash drag | **`S$420,000.00`** |
| **Box 10** | Tourist Refund Claims (`eTRS`) | `No` (Not a participating eTRS retailer; `S$100` min rule) | `No (S$0.00)` |
| **Box 11** | Bad Debt Relief Claims (`Reg 104`) | `No` (Requires `>= 12` months overdue invoices) | `No (S$0.00)` |
| **Box 12** | Pre-Registration Input Tax Claims | `No` (Ongoing GST-registered entity) | `No (S$0.00)` |
| **Box 13** | Accounting Revenue (Per P&L) | Own supplies ONLY (`S$1.8M + S$950K + S$120K`; excl. RC!) | **`S$2,870,000.00`** |
| **Box 14** | Imported Services / LVG Under Reverse Charge | `Yes` — Reconciles `Box 4 - Box 13 = S$240,000.00` exact! | **`Yes (S$240,000.00)`** |

**YA 2026 Singapore Corporate Income Tax (`17%` Flat Rate) — Partial Tax Exemption (`PTE`) vs. Start-Up (`SUTE`):**

| Chargeable Income Tier | Statutory Scheme | Exempt Portion (`S$`) | Taxable CI (`S$`) | **YA 2026 Tax (`17%`)** | **Effective Tax Rate** |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **`S$200,000.00` CI** | **PTE (`75%` first `10K` + `50%` next `190K`)** | `S$102,500.00` | `S$97,500.00` | **`S$16,575.00`** | `8.29%` |
| **`S$200,000.00` CI** | **SUTE (`75%` first `100K` + `50%` next `100K`)** | `S$125,000.00` | `S$75,000.00` | **`S$12,750.00`** | **`6.38%`** (`-1.91%`) |
| **`S$450,000.00` CI** | **PTE (Year 4+ Standard Company)** | `S$102,500.00` | `S$347,500.00` | **`S$59,075.00`** | `13.13%` |
| **`S$450,000.00` CI** | **SUTE (First 3 Consecutive YAs)** | `S$125,000.00` | `S$325,000.00` | **`S$55,250.00`** | **`12.28%`** (`S$3,825` saved!) |

- **Balanced `S$0.00` Quarterly IRAS GST Form F5 Control Clearing GL Journal Entry:**
  - `DR GST Output Tax Control Account (Local S$162,000 + RC S$21,600) S$183,600.00`
  - `DR Operating Expenses — Disallowed Input GST (Reg 26/27 Motor Car & Club) S$4,500.00`
  - `CR GST Input Tax Control Account (Local Gross S$103,500 + RC S$21,600) S$125,100.00`
  - `CR IRAS GST Payable — Form F5 Box 8 Net Remittance S$63,000.00`
  - **Audit Proof:** **Total DR `S$188,100.00` = Total CR `S$188,100.00` (`S$0.00` Variance)**; Box 8 cash payment to IRAS = **`S$63,000.00`**; MES Customs GST cash suspended = **`S$37,800.00`**.

> *Disclaimer: Technical educational and preparation reference for Singapore IRAS GST Form F5 (`9%` GST rate), `Reg 26/27` disallowed input tax, `Reg 28/29` De Minimis and partial-exemption apportionment, Major Exporter Scheme (`MES`), Reverse Charge (`RC`) imported B2B services, and YA 2026 Corporate Income Tax (`17%` `PTE` vs. `SUTE`) mechanics only—not Singapore Accredited Tax Advisor (`SIATP`), CPA, or legal advice. Confirm GST Overseas Vendor Registration (`OVR`) low-value goods rules, `s21(3)` international services zero-rating documentation, annual Singapore Budget CIT Rebate / Cash Grant caps for YA 2026, ECI 3-month filing deadlines, and IRAS `ASK` self-review checklists with a qualified Singapore tax agent before filing via myTax Portal.*

*Author disclosure: I maintain the browser-local Singapore IRAS GST Form F5 (`9%`), MES / Reverse Charge, De Minimis / Reg 26/27, and YA 2026 `PTE` vs. `SUTE` Corporate Tax workbench [SGGSTSheet](https://sggst.hanzilla.co), its zero-dependency MIT open-source Node.js CLI companion [sg-iras-gst-f5-sute-pte-cli](https://github.com/hanzili/sg-iras-gst-f5-sute-pte-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these Boxes 1–14 reconciliations, Reg 29 apportionment sensitivities, and `S$0.00` balanced GST clearing journal entries entirely client-side.*
