---
title: 'Engineering a 2026 Australia ATO BAS Engine in JavaScript: GST 1/11th Truncation, $69,674 Car Limit, PAYG W4 47%, Fuel Tax Credits 7D & ABN Mod-89 Math'
published: true
tags: [nodejs, accounting, tax, australia]
description: 'Deterministic 2026 Australia ATO Business Activity Statement (BAS) engine in JavaScript: GST 1/11th extraction and whole-dollar truncation (G1-G11, 1A/1B), $69,674 Luxury Car Limit ($6,334 max GST credit), PAYG Withholding W1-W5 with 47% No-ABN W4, PAYG Instalment T1xT2 (5A) GST-exclusive check, Fuel Tax Credits 7D (Off-Road 50.8c/L vs Heavy >4.5t net 20.3c/L after 30.5c/L Road User Charge), 11-digit ABN Mod-89 checksum validation, Label 9 tie-out, and balanced $0.00 ATO ICA clearing JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/56-2026-australia-ato-bas-g1-g11-gst-1a-1b-payg-fuel-tax-credits-7d-abn-mod89-math.md'
---

**Australian Business Activity Statement (BAS) spreadsheets** trigger ATO GST reviews, overstated PAYG instalments, and Integrated Client Account (ICA) suspense drift across five recurring engineering failures: computing GST as `10%` of gross receipts instead of the statutory **`1/11th` extraction rule**, or rounding `1A`/`1B` with `Math.round()` instead of **ATO mandatory whole-dollar truncation (`Math.trunc()`)**; claiming `100%` of the GST on a `$110,000` executive SUV instead of enforcing the **`$69,674` Luxury Car Limit (`$6,334` maximum GST credit)** under `GST Act s.69-10`; paying contractors who quote a **transposed 11-digit ABN** without running the **ATO Mod-89 checksum**—missing mandatory **`47%` No-ABN Withholding (`W4`)**; multiplying the **PAYG Instalment rate (`T2`)** against **GST-inclusive `G1`** instead of GST-exclusive ordinary income **`T1`** (`+10%` overpayment on every taxable dollar); and misclaiming **Fuel Tax Credits (`7D`)** on light `<= 4.5t` vehicles or forgetting to subtract the **`30.5c/L` Road User Charge (RUC)** from heavy on-road trucks (`50.8c/L - 30.5c/L = 20.3c/L`). Running ATO BAS engines locally keeps Australian sales ledgers, payroll withholding totals, supplier ABNs, and fleet fuel logs private.

## 1. ATO BAS `1/11th` Rule, Whole-Dollar Truncation (`G1`–`G11`, `1A`/`1B`) & `$69,674` Luxury Car Limit

Under **A New Tax System (Goods and Services Tax) Act 1999**, Australia levies a flat `10%` GST on taxable supplies, meaning any GST-inclusive tax invoice contains exact GST equal to **`Gross / 11`**. Every monetary label on the ATO BAS (`G1`, `G2`, `G3`, `G10`, `G11`, `1A`, `1B`, `W1`–`W5`, `T1`, `5A`, `7D`, `8A`, `8B`, `9`) MUST be **truncated to whole dollars** by dropping cents completely (`Math.trunc()`), never rounded up.

```text
2026 ATO Quarterly BAS Labels (G1-G11, 1A/1B) & Luxury Car Limit Equations
  G1  (Total Sales, GST-Incl)  = trunc(TaxableSalesIncGST + Exports_G2 + OtherGstFree_G3)
  G2  (Export Sales, GST-Free) = trunc(Exports_G2)                         // 0% GST; full 1B credits
  G3  (Other GST-Free Sales)   = trunc(OtherGstFree_G3)                    // Basic food, medical, etc.
  1A  (GST on Sales)           = trunc(TaxableSalesIncGST / 11)            // DROP cents (never round!)

  Luxury Car Limit (s.69-10)   = $69,674 (2024-25 / 2025-26) -> Max GST Credit = trunc($69,674 / 11) = $6,334
  G10 (Capital Purchases)      = trunc(NonCarCapExIncGST + min(CarGross, $69,674))
  G11 (Non-Capital Purchases)  = trunc(TaxableNonCapIncGST + GstFreeBusinessPurchases)
  1B  (GST on Purchases)       = trunc(NonCarCapEx/11 + min(CarGross/11, $6,334) + TaxableNonCap/11)

  Truncation vs. Rounding Proof:
    Raw 1A = $44,200.79  ->  ATO Filed 1A = $44,200  (Math.round() wrongly files $44,201!)
    Raw 1B = $28,584.88  ->  ATO Filed 1B = $28,584  (Math.round() wrongly files $28,585!)
```

- **The `$69,674` Luxury Car Limit Trap (`$3,666.00` Blocked GST):** When a company acquires a `$55,000.00` workshop CNC lathe (`$5,000.00` GST) and a `$110,000.00` GST-inclusive executive SUV (`$10,000.00` GST on the dealer invoice), `GST Act s.69-10` caps the passenger car's creditable acquisition cost at **`$69,674`** and its GST input credit at **`$6,334`** (`1/11th`). Claiming the full `$10,000.00` overstates `1B` by **`$3,666.00`**—an automatic ATO motor-vehicle data-matching audit trigger! The blocked `$3,666.00` is permanently non-creditable and excluded from `G10` (`$55,000 + $69,674 = $124,674`).

```text
2026 Australia ATO Quarterly BAS Compliance Pipeline
 ├─ 1. GST Extraction: Apply 1/11th rule + $69,674 Luxury Car Cap ($6,334 max) -> Math.trunc() G1-G11, 1A/1B
 ├─ 2. ABN & PAYG W:   Run 11-digit ABN Mod-89 check -> Trigger 47% W4 withholding on invalid/missing ABNs
 ├─ 3. PAYG I & FTC:   Compute 5A = trunc(GST-Excl T1 * T2) + 7D Fuel Credits (50.8c off-road / 20.3c >4.5t)
 └─ 4. ICA Tie-Out:    Label 9 = 8A - 8B -> Clear GL cents & $0.09 truncation rounding to $0.00 Variance
```

## 2. ABN Mod-89 Checksum, `47%` `W4` Withholding, PAYG Instalment `5A`, Fuel Tax Credits `7D` & Label `9`

- **11-Digit ABN Mod-89 Checksum & `47%` No-ABN Withholding (`W4`):** Under `TAA 1953 Schedule 1 s.12-190`, if a supplier invoices **`> $75.00` (excl. GST)** without quoting a valid **11-digit ABN**, the payer MUST withhold **`47.00%`** (`45%` top marginal rate + `2%` Medicare Levy) and remit it at **`W4`**! To catch transposed digits before releasing AP payments, run the official ATO Mod-89 algorithm:

```text
ATO Official 11-Digit ABN Mod-89 Algorithm, PAYG Instalment (5A) & Fuel Tax Credits (7D)
  Step 1: Strip whitespace -> verify 11 decimal digits [d0, d1, ..., d10]
  Step 2: Subtract 1 from leftmost digit -> w0 = d0 - 1
  Step 3: WeightedSum = sum(digit_i * Weight_i), Weights = [10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
  Step 4: VALID iff (WeightedSum % 89 === 0)   // e.g. 51 824 753 556 -> sum=534 -> 534 % 89 = 0 (VALID)
                                               // Transposed 51 824 753 565 -> sum=532 -> mod 87 -> 47% W4!

  PAYG Withholding (Label 4)   : W5 = W2 (Payroll Withheld) + W3 (Other) + W4 (47% No-ABN)
  PAYG Instalment (Label 5A)   : T1 = trunc((TaxableSalesIncGST - Raw1A) + G2 + G3)  // GST-EXCLUSIVE!
                                 5A = trunc(T1 * T2)                                 // NEVER G1 * T2!
  Fuel Tax Credits (Label 7D)  : Off-Road / Auxiliary = 50.8c/L ($0.508/L)           // Zero RUC
                                 Heavy On-Road (>4.5t)= 20.3c/L (50.8c - 30.5c RUC)  // Net of RUC!
                                 Light On-Road (<=4.5t)= 0.0c/L                      // INELIGIBLE!
                                 7D = trunc(OffRoadL * 0.508 + HeavyOnRoadL * 0.203)
  BAS Summary (Label 9)        : 8A = 1A + W5 + 5A  |  8B = 1B + 7D  |  Label 9 = 8A - 8B
```

- **Why Multiplying `T2` by `G1` Overpays `$2,144`:** On GST-inclusive domestic sales of `$486,208.69` (`$44,200.79` GST) plus `$85,400.80` exports and `$12,300.50` GST-free sales, **`G1 = $583,909`**, whereas GST-exclusive ordinary income **`T1 = $539,709`**. At an ATO instalment rate `T2 = 4.85%`, true **`5A = $26,175`**, whereas multiplying `G1 * 4.85%` files **`$28,319`**—unnecessarily draining **`+$2,144`** in working capital!
- **Fuel Tax Credits (`7D`) Road User Charge Separation:** On `4,200 L` off-road diesel (`$0.508/L = $2,133.60`), `12,500 L` heavy `> 4.5t` highway diesel (`$0.203/L` after `30.5c/L` RUC = `$2,537.50`), and `1,800 L` light `<= 4.5t` ute diesel (`$0.00/L`), raw FTC equals `$4,671.10` -> truncated **`7D = $4,671`**.

## 3. Runnable Node.js 2026 Australia ATO BAS & ABN Mod-89 Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const aud = (n, dec = 2) => `${n < 0 ? '-' : ''}$${Math.abs(dec === 0 ? Math.trunc(n) : r2(n)).toLocaleString('en-AU', { minimumFractionDigits: dec, maximumFractionDigits: dec })}`;

// 1. ATO 11-Digit ABN Mod-89 Checksum Validator
export function validateAbn(raw) {
  const digits = String(raw ?? '').replace(/\D/g, '');
  if (digits.length !== 11) return { abn: raw || '(NONE)', valid: false, weightedSum: 0, mod89: -1 };
  const weights = [10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19];
  const nums = [...digits].map(Number);
  nums[0] -= 1; // Step 1: subtract 1 from first digit
  const weightedSum = nums.reduce((s, d, i) => s + d * weights[i], 0);
  return { abn: digits, valid: weightedSum % 89 === 0, weightedSum, mod89: weightedSum % 89 };
}

// 2. ATO Quarterly BAS Engine: G1-G11, 1A/1B, $69,674 Car Limit, PAYG W1-W5 (47% W4), 5A, 7D, Label 9
export function computeAtoBas({ sales, capPurchases, nonCapPurchases, wages, supplierBills, paygRateT2, fuelLitres }) {
  const CAR_LIMIT = 69674;
  const CAR_MAX_GST = Math.trunc(CAR_LIMIT / 11); // $6,334 max credit

  const taxSalesInc = r2(sales.taxableIncGst);
  const g2Exports = r2(sales.exportsGstFree);
  const g3OtherFree = r2(sales.otherGstFree);
  const g1Raw = r2(taxSalesInc + g2Exports + g3OtherFree);
  const gst1ARaw = r2(taxSalesInc / 11);

  let g10Raw = 0, capGstRaw = 0, carBlockedGst = 0;
  for (const c of capPurchases) {
    if (c.isPassengerCar && c.gross > CAR_LIMIT) {
      g10Raw = r2(g10Raw + CAR_LIMIT);
      capGstRaw = r2(capGstRaw + CAR_MAX_GST);
      carBlockedGst = r2(carBlockedGst + r2(c.gross / 11 - CAR_MAX_GST));
    } else {
      g10Raw = r2(g10Raw + c.gross);
      capGstRaw = r2(capGstRaw + r2(c.gross / 11));
    }
  }
  const g11Raw = r2(nonCapPurchases.taxableIncGst + nonCapPurchases.gstFree);
  const nonCapGstRaw = r2(nonCapPurchases.taxableIncGst / 11);
  const gst1BRaw = r2(capGstRaw + nonCapGstRaw);

  // Mandatory ATO whole-dollar truncation (Math.trunc, NEVER Math.round!)
  const G1 = Math.trunc(g1Raw), G2 = Math.trunc(g2Exports), G3 = Math.trunc(g3OtherFree);
  const G10 = Math.trunc(g10Raw), G11 = Math.trunc(g11Raw);
  const label1A = Math.trunc(gst1ARaw), label1B = Math.trunc(gst1BRaw);

  // PAYG Withholding W1-W5 (47% W4 if supplier ABN fails Mod-89 & invoice > $75)
  const W1 = Math.trunc(wages.gross), W2 = Math.trunc(wages.withheld), W3 = Math.trunc(wages.otherWithheld || 0);
  const abnAudit = supplierBills.map((b) => {
    const chk = validateAbn(b.abn);
    const w4 = !chk.valid && b.amount > 75 ? Math.trunc(b.amount * 0.47) : 0;
    return { supplier: b.supplier, amount: b.amount, ...chk, w4Withheld: w4 };
  });
  const W4 = abnAudit.reduce((s, x) => s + x.w4Withheld, 0);
  const W5 = W2 + W3 + W4; // Carried to BAS Label 4

  // PAYG Instalment Option 2 (GST-exclusive T1 * T2)
  const T1 = Math.trunc(r2((taxSalesInc - gst1ARaw) + g2Exports + g3OtherFree));
  const label5A = Math.trunc(T1 * paygRateT2);
  const buggy5AOnG1 = Math.trunc(G1 * paygRateT2);

  // Fuel Tax Credits (7D): Off-Road 50.8c/L vs Heavy >4.5t net 20.3c/L vs Light <=4.5t 0c/L
  const ftcOffRoad = r2(fuelLitres.offRoad * 0.508);
  const ftcHeavyOnRoad = r2(fuelLitres.heavyOver45t * 0.203);
  const ftcRaw = r2(ftcOffRoad + ftcHeavyOnRoad);
  const label7D = Math.trunc(ftcRaw);

  const label8A = label1A + W5 + label5A;
  const label8B = label1B + label7D;
  const label9 = label8A - label8B;
  const roundingVariance = r2((gst1BRaw - label1B) - (gst1ARaw - label1A));

  return {
    G1, G2, G3, G10, G11, gst1ARaw, label1A, gst1BRaw, label1B, carBlockedGst,
    W1, W2, W3, W4, W5, abnAudit,
    T1, T2: paygRateT2, label5A, buggy5AOnG1, paygOverpayBug: buggy5AOnG1 - label5A,
    ftcOffRoad, ftcHeavyOnRoad, ftcRaw, label7D,
    label8A, label8B, label9, direction: label9 >= 0 ? 'PAYABLE_TO_ATO' : 'REFUND_FROM_ATO',
    roundingVariance,
  };
}

const verifyJe = (lines) => {
  const dr = r2(lines.reduce((s, x) => s + x.dr, 0));
  const cr = r2(lines.reduce((s, x) => s + x.cr, 0));
  return { dr, cr, variance: r2(dr - cr) };
};

const bas = computeAtoBas({
  sales: { taxableIncGst: 486208.69, exportsGstFree: 85400.80, otherGstFree: 12300.50 },
  capPurchases: [
    { desc: 'Workshop CNC Lathe', gross: 55000.00, isPassengerCar: false },
    { desc: 'Executive SUV (Luxury Car Limit)', gross: 110000.00, isPassengerCar: true },
  ],
  nonCapPurchases: { taxableIncGst: 189759.68, gstFree: 8200.00 },
  wages: { gross: 148500, withheld: 34210, otherWithheld: 0 },
  supplierBills: [
    { supplier: 'ATO Sample Valid Corp', abn: '51 824 753 556', amount: 12000 },
    { supplier: 'Valid Logistics Pty Ltd', abn: '53 004 085 616', amount: 8500 },
    { supplier: 'Typo Contractor (Transposed)', abn: '51 824 753 565', amount: 6400 },
    { supplier: 'Unregistered Handyman', abn: '', amount: 1200 },
  ],
  paygRateT2: 0.0485,
  fuelLitres: { offRoad: 4200, heavyOver45t: 12500, lightUnder45t: 1800 },
});

const jeIca = verifyJe([
  { acct: 'DR GST Collected Liability (GL exact cents)', dr: bas.gst1ARaw, cr: 0 },
  { acct: 'DR PAYG Withholding Liability (W5 -> Label 4)', dr: bas.W5, cr: 0 },
  { acct: 'DR PAYG Income Tax Instalment Expense (5A)', dr: bas.label5A, cr: 0 },
  { acct: 'DR BAS Whole-Dollar Rounding Variance (P&L)', dr: bas.roundingVariance, cr: 0 },
  { acct: 'CR GST Paid Input Credit Control (GL exact cents)', dr: 0, cr: bas.gst1BRaw },
  { acct: 'CR Fuel Tax Credit Benefit (7D)', dr: 0, cr: bas.label7D },
  { acct: 'CR ATO Integrated Client Account (ICA) Payable (Label 9)', dr: 0, cr: bas.label9 },
]);

console.log('BAS_GST:', { G1: aud(bas.G1, 0), G2: aud(bas.G2, 0), G3: aud(bas.G3, 0), G10: aud(bas.G10, 0), G11: aud(bas.G11, 0), raw1A: aud(bas.gst1ARaw), L1A: aud(bas.label1A, 0), raw1B: aud(bas.gst1BRaw), L1B: aud(bas.label1B, 0), carBlocked: aud(bas.carBlockedGst) });
console.log('PAYG_FTC:', { W1: aud(bas.W1, 0), W2: aud(bas.W2, 0), W4: aud(bas.W4, 0), W5: aud(bas.W5, 0), T1: aud(bas.T1, 0), L5A: aud(bas.label5A, 0), buggy5A: aud(bas.buggy5AOnG1, 0), overpay: aud(bas.paygOverpayBug, 0), L7D: aud(bas.label7D, 0) });
console.log('SUMMARY:', { L8A: aud(bas.label8A, 0), L8B: aud(bas.label8B, 0), L9: aud(bas.label9, 0), dir: bas.direction, roundingVar: aud(bas.roundingVariance) });
console.log('ABN_AUDIT:', bas.abnAudit.map((a) => ({ supplier: a.supplier, abn: a.abn, sum: a.weightedSum, mod89: a.mod89, valid: a.valid, w4: aud(a.w4Withheld, 0) })));
console.log('JE_PROOF:', { dr: aud(jeIca.dr), cr: aud(jeIca.cr), variance: aud(jeIca.variance) });
```

## 4. Verified 2026 Australia ATO BAS, ABN Mod-89, Fuel Tax Credits & `$0.00` ICA JE Tie-Out

**Quarterly ATO BAS Return Tie-Out (GST `G1`–`G11`, `1A`/`1B`, PAYG `W1`–`W5`, `5A`, Fuel `7D` & Summary `Label 9`):**

| ATO BAS Label | Raw Exact Cents | **Filed Whole `$`** | Statutory Basis / Calculation Proof | Spreadsheet Bug Prevented |
| :--- | ---: | ---: | :--- | :--- |
| **`G1`** (Total Sales, GST-Incl) | `$583,909.99` | **`$583,909`** | `$486,208.69` Tax + `$85,400.80` `G2` + `$12,300.50` `G3` | Rounding `$583,909.99` up to `$583,910` |
| **`G2` / `G3`** (Exports / Other Free) | `$85,400.80` / `$12,300.50` | **`$85,400` / `$12,300`** | Zero-GST exports & other GST-free supplies | Applying `1/11th` GST to exports |
| **`G10`** (Capital Purchases) | `$124,674.00` | **`$124,674`** | `$55,000` CNC + **`$69,674` SUV Cap** (`$110k` invoice!) | Reporting full `$110,000` passenger SUV |
| **`G11`** (Non-Capital Purchases) | `$197,959.68` | **`$197,959`** | `$189,759.68` Taxable + `$8,200.00` GST-free | Dropping cents inconsistently |
| **`1A`** (GST on Sales) | `$44,200.79` | **`$44,200`** | `trunc($486,208.69 / 11)` (**`0.79` truncated!**) | `Math.round()` wrongly files `$44,201` |
| **`1B`** (GST on Purchases) | `$28,584.88` | **`$28,584`** | `$5,000` CNC + **`$6,334` SUV** + `$17,250.88` Non-Cap | Overclaiming **`+$3,666.00`** luxury car GST |
| **`W1` / `W2`** (Gross Wages / Tax) | `$148,500.00` / `$34,210.00` | **`$148,500` / `$34,210`** | Quarterly STP Phase 2 payroll totals | Excluding reportable fringe/bonus wages |
| **`W4` / `W5`** (No-ABN `47%` / Total) | `$3,572.00` / `$37,782.00` | **`$3,572` / `$37,782`** | `47%` on `$6,400` bad ABN + `$1,200` no ABN (`Label 4`) | Paying transposed ABNs without `47%` cut |
| **`T1` / `5A`** (PAYG Inst `4.85%`) | `$539,709.20` -> `$26,175.88` | **`$539,709` / `$26,175`** | GST-exclusive `T1 * 4.85%` | Using `G1 * 4.85%` overpays **`+$2,144`**! |
| **`7D`** (Fuel Tax Credits) | `$4,671.10` | **`$4,671`** | `4,200L * 50.8c` (`$2,133.60`) + `12,500L * 20.3c` (`$2,537.50`) | Claiming `<=4.5t` utes or omitting `30.5c` RUC |
| **`8A` / `8B` / `Label 9`** (Net Payable) | — | **`$108,157` / `$33,255` / `$74,902`** | `8A = 1A+W5+5A` \| `8B = 1B+7D` \| **`PAYABLE_TO_ATO`** | Unreconciled ICA suspense balance |

**11-Digit ABN Mod-89 Checksum Audit & `47%` `W4` Trigger Matrix:**

| Supplier / Contractor | Quoted ABN | Weighted Sum | `Sum mod 89` | Valid ABN? | Invoice (`> $75`) | **`W4` (`47%` Withheld)** |
| :--- | :---: | ---: | :---: | :---: | ---: | ---: |
| **ATO Sample Valid Corp** | `51 824 753 556` | `534` | **`0`** | **YES** | `$12,000.00` | **`$0`** |
| **Valid Logistics Pty Ltd** | `53 004 085 616` | `445` | **`0`** | **YES** | `$8,500.00` | **`$0`** |
| **Typo Contractor (Transposed)** | `51 824 753 565` | `532` | **`87`** | **NO (FAIL)** | `$6,400.00` | **`$3,008`** |
| **Unregistered Handyman** | `(NONE)` | `0` | **`-1`** | **NO (MISSING)** | `$1,200.00` | **`$564`** |

- **Balanced `$0.00` Period-End ATO Integrated Client Account (ICA) Clearing Journal Entry:**
  - `DR GST Collected Liability (GL exact cents) $44,200.79`
  - `DR PAYG Withholding Liability (W5 -> Label 4) $37,782.00`
  - `DR PAYG Income Tax Instalment Expense (5A) $26,175.00`
  - `DR BAS Whole-Dollar Truncation Rounding Variance (P&L) $0.09` (`$0.88` input cents dropped minus `$0.79` output cents dropped)
  - `CR GST Paid Input Credit Control (GL exact cents) $28,584.88` (`$5,000.00` CNC + `$6,334.00` capped SUV + `$17,250.88` non-cap)
  - `CR Fuel Tax Credit Benefit (Label 7D) $4,671.00`
  - `CR ATO Integrated Client Account (ICA) Payable (Label 9) $74,902.00`
  - **Audit Proof:** **Total DR `$108,157.88` = Total CR `$108,157.88` (`$0.00` Variance)**, leaving zero lingering cents in GST Control accounts and matching ATO Portal **Label 9 (`$74,902`)** to the dollar.

> *Disclaimer: Technical educational and preparation reference for Australian Taxation Office (ATO) Business Activity Statement (BAS) calculations, GST `1/11th` rules, `s.69-10` Luxury Car Limits (`$69,674`), PAYG Withholding (`W1`–`W5`), PAYG Instalments (`T1`/`5A`), Fuel Tax Credits (`7D`), and 11-digit ABN Mod-89 validation only—not registered Australian BAS Agent, CPA Australia/CA ANZ, or ATO lodgment advice. Verify semi-annual February/August CPI indexation of Fuel Tax Credit rates, current-year Luxury Car Tax thresholds, Simpler BAS eligibility (`< $10M` turnover), and ABR live ABN status with a registered BAS or Tax Agent before lodging via ATO Online Services.*

*Author disclosure: I maintain the zero-dependency MIT CLI [au-ato-bas-gst-payg-ftc-cli](https://github.com/hanzili/au-ato-bas-gst-payg-ftc-cli), the browser-local Australia ATO BAS calculator, ABN Mod-89 validator, and Fuel Tax Credit reconciliation workbench [AustraliaBasSheet](https://aubas.hanzilla.co), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these `1/11th` whole-dollar truncations, `$69,674` Luxury Car caps, `47%` No-ABN `W4` checks, `7D` RUC splits, and `$0.00` ATO ICA clearing JEs entirely client-side.*
