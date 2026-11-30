---
title: 'Engineering a 2026 US CBP TFTEA 19 U.S.C. §1313 Duty Drawback Engine in JavaScript: 99% Section 301 Refunds, MPF Rules, 8-Digit HTS Lesser-Of, USMCA 19 CFR §182.44 & FIFO Lot Matching'
published: true
tags: [nodejs, customs, tariffs, finance]
description: 'Deterministic 2026 US CBP TFTEA (19 U.S.C. §1313 / 19 CFR Part 190) Duty Drawback engine in JavaScript: exact 99% refund math across Column 1 MFN + Section 301 China Tariffs + FY 2026 MPF (§1313(j) eligible vs §1313(a)/(b) ineligible) vs 0% ineligible Section 232 / AD-CVD / HMF, TFTEA 8-digit HTS substitution lesser-of unit-value cap, USMCA 19 CFR §182.44 Canada/Mexico lesser-of cap, 5-year statute cutoff, FIFO lot matching, and balanced $0.00 Duty Refund Receivable JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/52-2026-us-cbp-tftea-19-usc-1313-section-301-duty-drawback-99-percent-refund-fifo-math.md'
---

**U.S. importer tariff-recovery spreadsheets** trigger CBP ACE rejections, clawback liquidated damages, and millions in unrecovered **Section 301 China tariffs** across five recurring compliance errors: lumping **0% ineligible Section 232 steel/aluminum tariffs, Antidumping/Countervailing Duties (AD/CVD), and Harbor Maintenance Fees (HMF)** into the `99%` refund pool—or leaving **`99%`-eligible Section 301 tariffs (`7.5%–25%`)** on the table; claiming the **Merchandise Processing Fee (MPF — `0.3464%`, FY 2026 min `$33.58` / max `$651.50`)** on **Manufacturing Drawback (`19 U.S.C. §1313(a)/(b)`)** when MPF is **only refundable under Unused Merchandise Drawback (`§1313(j)`)**; ignoring the **TFTEA 8-digit HTS substitution "lesser-of" unit-value cap (`19 CFR §190.32(b)`)** when discounted or clearance exports ship below the original import unit value; overlooking the **USMCA `19 CFR §182.44` Canada/Mexico lesser-of cap** that slashes manufacturing drawback to **`$0.00`** on duty-free USMCA-originating shipments; and failing to enforce the **5-year statutory filing window (`19 U.S.C. §1313(r)(1)`)** measured from the **import date** (not the export date) during Entry-to-Export FIFO lot matching. Running CBP drawback engines locally keeps CF 7501 entry summaries, vendor unit costs, and AES export invoices private.

## 1. 99% Statutory Eligibility Matrix, MPF Split & TFTEA 8-Digit HTS "Lesser-Of" Cap

Under the **Trade Facilitation and Trade Enforcement Act (TFTEA, `19 U.S.C. §1313`, `19 CFR Part 190`)**, CBP refunds up to **`99.00%`** of eligible customs duties, taxes, and fees paid on imported merchandise that is subsequently exported or destroyed. Not every line on a **CBP Form 7501 Entry Summary** qualifies:

```text
2026 CBP TFTEA 19 U.S.C. §1313 Eligibility & Lesser-Of Unit-Value Formulas
  FY 2026 MPF (0.3464%)    = min($651.50, max($33.58, round2(CustomsValue * 0.003464)))
  HMF (Ocean 0.125%)       = round2(CustomsValue * 0.00125)               // ALWAYS 0% Ineligible!

  EligiblePool_1313(j)     = Col1_MFN + Sec301_China + MPF                // Unused Merchandise (99% eligible)
  EligiblePool_1313(a)/(b) = Col1_MFN + Sec301_China                      // Manufacturing (MPF = 0% INELIGIBLE!)
  Ineligible_0_Pct         = Sec232 + AD_CVD + HMF (+ IEEPA tariffs)      // Strictly 0% across all drawback types

  TFTEA 8-Digit Substitution (§1313(j)(2)) Lesser-Of Cap (19 CFR §190.32(b)):
    ImportDutyPerUnit      = EligiblePool_1313(j) / ImportedQty
    LesserOfRatio          = min(1.0, ExportUnitValue / ImportUnitValue)
    Refund_1313(j)(2)      = round2(MatchedQty * ImportDutyPerUnit * LesserOfRatio * 0.99)
```

- **Section 301 vs. Section 232 & AD/CVD Segregation:** On Entry `ABC-2000202-2` (`1,000` units @ `$100.00` = `$100,000.00` entered value), an importer pays `$2,000.00` Column 1 MFN (`2%`), **`$25,000.00` Section 301 (`25%`)**, `$346.40` MPF (`0.3464%`), `$125.00` HMF (`0.125%`), and **`$25,000.00` Section 232 (`25%`)**—totaling `$52,471.40` in port outlays. Only **`$27,346.40`** (`MFN + Sec 301 + MPF`) enters the `§1313(j)` unused drawback pool (`$27,000.00` for `§1313(a)` manufacturing because MPF drops out!), while the `$25,000.00` Section 232 tariff and `$125.00` HMF are strictly **`0%` non-refundable**. Similarly, on Entry `ABC-3000303-3` (`$144,000.00` value carrying `$14,400.00` AD/CVD), the `$14,400.00` AD/CVD and `$180.00` HMF are stripped before multiplying by `99%`. *(Note: 2025/2026 IEEPA Executive Order tariffs similarly prohibit drawback and belong in the `0%` ineligible bucket.)*
- **Why TFTEA's 8-Digit HTS Substitution "Lesser-Of" Rule Cuts Discounted Export Claims:** Under `§1313(j)(2)` 8-digit HTSUS substitution (`19 CFR §190.32(b)`), CBP prevents importers from claiming high import duties via cheap liquidation exports by capping the per-unit refund at **`99%` of the duty attributable to the lesser of the imported unit value or exported unit value**. When `EXP-DE-01` exports `700` units to Germany at `$125.00/unit` against Entry `ABC-2000202-2` (`$100.00/unit` import value), `LesserOfRatio = min(1.0, 125/100) = 1.00`, recovering the full **`$18,951.06`**. When `EXP-UK-02` clears `900` units to the UK at a discounted **`$90.00/unit`**, FIFO consumes the remaining `300` units of `ABC-2000202-2` (`$100.00` import -> `0.90x` ratio, cutting `-$812.19`) plus `600` units of `ABC-3000303-3` (`$120.00` import -> `0.75x` ratio, cutting `-$4,873.13`), trimming the claim by **`-$5,685.32`** from `$27,614.40` down to **`$21,929.08`**!

```text
2026 US CBP TFTEA 19 U.S.C. §1313 Duty Drawback FIFO Pipeline
 ├─ 1. Statute Filter: Enforce ImportDate >= (FilingDate - 5 Years) -> Expire Stale Entries ($0.00)
 ├─ 2. Duty Carve-Out: Isolate 99% Eligible (MFN + Sec 301 + §1313(j) MPF) vs 0% (Sec 232 / AD-CVD / HMF)
 ├─ 3. FIFO & Caps:    Consume Oldest Unexpired Lots -> Apply TFTEA Lesser-Of & USMCA 19 CFR §182.44
 └─ 4. Audit & GL:     Track Residual Entry Lot Balances -> Book $0.00 Balanced Refund Receivable JEs
```

## 2. USMCA `19 CFR §182.44` Lesser-Of Cap, 5-Year FIFO Window & `$0.00` Receivable JEs

- **USMCA `19 CFR §182.44` Canada/Mexico Cap (`$0.00` Duty-Free Cliff):** Exports of **manufactured goods (`§1313(a)/(b)`)** to **Canada or Mexico** trigger the **USMCA Lesser-Of Rule**: CBP caps the U.S. refund at the **lesser of** (a) `99%` of eligible U.S. duties paid on the imported inputs (excluding MPF!), OR (b) the **actual customs duties paid to CBSA (Canada) or SAT (Mexico)** upon entry of the finished good. Furthermore, **`§1313(j)(2)` unused substitution is statutorily barred** for Canada/Mexico exports (`19 U.S.C. §1313(j)(4)`), whereas **`§1313(j)(1)` direct-identification unused same-condition exports** remain exempt from the USMCA cap (`19 CFR §182.45(b)`).

```text
USMCA 19 CFR §182.44 Cap & 5-Year Statute Cutoff Formulas
  IsExpiredEntry         = ImportDate < (FilingDate - 5 Years)            // 19 U.S.C. §1313(r)(1): Import date governs!
  USMCA_182_44_Refund    = min(Uncapped_99Pct_Mfg_Refund, ForeignDutyPaid_CA_or_MX)
  // If finished good enters Canada/Mexico USMCA duty-free ($0.00 paid to CBSA/SAT) -> Refund = $0.00!
```

  In our verified FIFO run (`FilingDate = 2026-06-15`, 5-year cutoff **`2021-06-15`**):
  1. Entry `ABC-1000101-1` (imported `2021-05-10`, `400` units, `$10,938.56` eligible duties) missed the 5-year window by `36` days -> **EXPIRED (`$0.00` recoverable; skipped by FIFO!)**.
  2. `EXP-MX-03` (`500` units manufactured under `§1313(a)` to Mexico, drawn from `ABC-3000303-3`, uncapped `99%` MFN+301 = **`$16,038.00`**, MPF excluded) paid **`$5,000.00`** in Mexican SAT duties -> USMCA `19 CFR §182.44` caps the refund at **`$5,000.00`** (`-$11,038.00` reduction).
  3. `EXP-CA-04` (`200` units manufactured under `§1313(a)` to Canada, splitting `100` units from `ABC-3000303-3` + `100` units from `ABC-4000404-4`, uncapped `99%` = **`$6,147.90`**) entered Canada **USMCA duty-free (`$0.00` CBSA duty)** -> capped at **`$0.00`** (`-$6,147.90` reduction), leaving exactly **`700` unused units** on Entry `ABC-4000404-4` for future Rest-of-World claims!
- **Balanced `$0.00` Duty Refund Receivable & Cash Settlement JEs:** Upon ACE acceptance/Accelerated Payment approval for the verified **`$45,880.14`** total refund (with a standard `10.00%` customs drawback broker contingency fee of **`$4,588.01`**, netting **`$41,292.13`** cash to the importer), booking the receivable accrual (`$50,468.15` DR = `$50,468.15` CR) and subsequent CBP Treasury ACH settlement (`$50,468.15` DR = `$50,468.15` CR) maintains exact **`$0.00`** trial-balance parity.

## 3. Runnable Node.js 2026 US CBP TFTEA Duty Drawback FIFO Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// FY 2026 CBP MPF (0.3464%, min $33.58, max $651.50) & HMF (0.125%, always 0% drawback)
export const calcMpf = (val) => Math.min(651.50, Math.max(33.58, r2(val * 0.003464)));
export const calcHmf = (val) => r2(val * 0.00125);

export function runDrawbackFifo({ filingDateStr, rawEntries, exportsList, brokerFeePct = 0.10 }) {
  const cutoff = new Date(`${filingDateStr}T00:00:00Z`);
  cutoff.setUTCFullYear(cutoff.getUTCFullYear() - 5); // 19 U.S.C. §1313(r)(1) 5-year import-date cutoff

  const entries = rawEntries.map((e) => {
    const val = r2(e.qty * e.unitVal);
    const mfn = r2(val * e.mfnRate), sec301 = r2(val * e.sec301Rate);
    const sec232 = r2(val * e.sec232Rate), adcvd = r2(val * e.adcvdRate);
    const mpf = calcMpf(val), hmf = calcHmf(val);
    const expired = new Date(`${e.importDate}T00:00:00Z`) < cutoff;
    const eligJ = r2(mfn + sec301 + mpf);     // §1313(j) Unused: MFN + Sec 301 + MPF
    const eligMfg = r2(mfn + sec301);         // §1313(a)/(b) Mfg: MPF is 0% INELIGIBLE
    const inelig = r2(sec232 + adcvd + hmf);  // Sec 232 + AD/CVD + HMF = 0%
    return { ...e, val, mfn, sec301, sec232, adcvd, mpf, hmf, expired, eligJ, eligMfg, inelig, remQty: expired ? 0 : e.qty };
  });

  let totUncapped = 0, totTfteaCut = 0, totUsmcaCut = 0, totRefund = 0;
  const claims = [];

  for (const ex of exportsList) {
    let need = ex.qty, expAfterTftea = 0;
    const legs = [];
    for (const lot of entries) {
      if (need <= 0) break;
      if (lot.remQty <= 0) continue;
      const take = Math.min(need, lot.remQty);
      lot.remQty -= take; need -= take;

      const isSub = ex.statute === '1313(j)(2)';
      const dutyPerUnit = (isSub ? lot.eligJ : lot.eligMfg) / lot.qty;
      const uncapped99 = r2(take * dutyPerUnit * 0.99);
      const lesserRatio = isSub ? Math.min(1, ex.expUnitVal / lot.unitVal) : 1;
      const afterTftea = r2(take * dutyPerUnit * lesserRatio * 0.99);
      const tfteaCut = r2(uncapped99 - afterTftea);

      expAfterTftea = r2(expAfterTftea + afterTftea);
      totUncapped = r2(totUncapped + uncapped99);
      totTfteaCut = r2(totTfteaCut + tfteaCut);
      legs.push({ entryNo: lot.entryNo, take, impVal: lot.unitVal, expVal: ex.expUnitVal, lesserRatio, uncapped99, afterTftea, tfteaCut });
    }
    const finalRefund = ex.foreignDutyPaid !== null ? r2(Math.min(expAfterTftea, ex.foreignDutyPaid)) : expAfterTftea;
    const usmcaCut = r2(expAfterTftea - finalRefund);
    totUsmcaCut = r2(totUsmcaCut + usmcaCut);
    totRefund = r2(totRefund + finalRefund);
    claims.push({ ...ex, legs, expAfterTftea, usmcaCut, finalRefund });
  }

  const brokerFee = r2(totRefund * brokerFeePct), netCash = r2(totRefund - brokerFee);
  const jeFiling = [
    { acct: 'DR Duty Drawback Receivable (CBP ACE)', dr: totRefund, cr: 0 },
    { acct: 'CR Cost of Goods Sold — Duty Recovery', dr: 0, cr: totRefund },
    { acct: 'DR Customs Broker Contingency Fee (10%)', dr: brokerFee, cr: 0 },
    { acct: 'CR Accrued Customs Broker Fee Payable', dr: 0, cr: brokerFee },
  ];
  const jeDr = r2(jeFiling.reduce((s, r) => s + r.dr, 0)), jeCr = r2(jeFiling.reduce((s, r) => s + r.cr, 0));
  return { entries, claims, totUncapped, totTfteaCut, totUsmcaCut, totRefund, proof: r2(totUncapped - totTfteaCut - totUsmcaCut - totRefund), brokerFee, netCash, jeDr, jeCr, jeProof: r2(jeDr - jeCr) };
}

const res = runDrawbackFifo({
  filingDateStr: '2026-06-15',
  rawEntries: [
    { entryNo: 'ABC-1000101-1', importDate: '2021-05-10', qty: 400, unitVal: 100, mfnRate: 0.02, sec301Rate: 0.25, sec232Rate: 0.00, adcvdRate: 0.00 },
    { entryNo: 'ABC-2000202-2', importDate: '2024-03-15', qty: 1000, unitVal: 100, mfnRate: 0.02, sec301Rate: 0.25, sec232Rate: 0.25, adcvdRate: 0.00 },
    { entryNo: 'ABC-3000303-3', importDate: '2024-09-20', qty: 1200, unitVal: 120, mfnRate: 0.02, sec301Rate: 0.25, sec232Rate: 0.00, adcvdRate: 0.10 },
    { entryNo: 'ABC-4000404-4', importDate: '2025-02-10', qty: 800, unitVal: 110, mfnRate: 0.02, sec301Rate: 0.25, sec232Rate: 0.00, adcvdRate: 0.00 },
  ],
  exportsList: [
    { expId: 'EXP-DE-01', dest: 'DE (ROW)', statute: '1313(j)(2)', qty: 700, expUnitVal: 125, foreignDutyPaid: null },
    { expId: 'EXP-UK-02', dest: 'UK (ROW)', statute: '1313(j)(2)', qty: 900, expUnitVal: 90, foreignDutyPaid: null },
    { expId: 'EXP-MX-03', dest: 'MX (USMCA)', statute: '1313(a)', qty: 500, expUnitVal: 150, foreignDutyPaid: 5000 },
    { expId: 'EXP-CA-04', dest: 'CA (USMCA $0)', statute: '1313(a)', qty: 200, expUnitVal: 150, foreignDutyPaid: 0 },
  ],
});

console.log('ENTRIES:', res.entries.map((e) => ({ entryNo: e.entryNo, expired: e.expired, eligJ: $(e.eligJ), eligMfg: $(e.eligMfg), inelig: $(e.inelig), remQty: e.remQty })));
console.log('CLAIMS:', res.claims.map((c) => ({ expId: c.expId, statute: c.statute, afterTftea: $(c.expAfterTftea), usmcaCut: $(c.usmcaCut), refund: $(c.finalRefund) })));
console.log('TOTALS:', { uncapped: $(res.totUncapped), tfteaCut: $(res.totTfteaCut), usmcaCut: $(res.totUsmcaCut), finalRefund: $(res.totRefund), proof: $(res.proof), brokerFee: $(res.brokerFee), netCash: $(res.netCash), jeDr: $(res.jeDr), jeCr: $(res.jeCr), jeProof: $(res.jeProof) });
```

## 4. Verified 2026 CBP TFTEA Entry Ledger, FIFO Allocations & `$0.00` JE Tie-Out

**CBP Form 7501 Import Entry Pool (HTS `8481.80.90`, Filing Date `2026-06-15`, 5-Year Cutoff `2021-06-15`):**

| CF 7501 Entry No. | Import Date (`Status`) | Qty × Unit Val (`Entered`) | Col 1 MFN (`2%`) + Sec 301 (`25%`) | FY 2026 MPF (`0.3464%`) | `0%` Ineligible (Sec 232 / AD-CVD / HMF) | **§1313(j) Pool** | **§1313(a) Pool** | End FIFO Qty |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **`ABC-1000101-1`** | `2021-05-10` (**EXPIRED**) | `400 × $100` (`$40,000.00`) | `$10,800.00` | `$138.56` | `$50.00` (HMF) | `$0.00` *(Expired)* | `$0.00` *(Expired)* | `0` *(Forfeit)* |
| **`ABC-2000202-2`** | `2024-03-15` (`ACTIVE`) | `1,000 × $100` (`$100,000.00`) | `$27,000.00` | `$346.40` | `$25,125.00` (`$25k` S232 + `$125` HMF) | **`$27,346.40`** | **`$27,000.00`** | `0` |
| **`ABC-3000303-3`** | `2024-09-20` (`ACTIVE`) | `1,200 × $120` (`$144,000.00`) | `$38,880.00` | `$498.82` | `$14,580.00` (`$14.4k` AD/CVD + `$180` HMF) | **`$39,378.82`** | **`$38,880.00`** | `0` |
| **`ABC-4000404-4`** | `2025-02-10` (`ACTIVE`) | `800 × $110` (`$88,000.00`) | `$23,760.00` | `$304.83` | `$110.00` (HMF) | **`$24,064.83`** | **`$23,760.00`** | **`700`** |

**Entry-to-Export FIFO Lot Matching, TFTEA 8-Digit Lesser-Of & USMCA `19 CFR §182.44` Tie-Out:**

| Export Shipment (`Dest` / Statute) | FIFO Matched Lot (`Qty`) | Imp vs. Exp Unit Val (`Ratio`) | Uncapped `99%` | TFTEA Lesser-Of Cut | USMCA `§182.44` Cut | **Verified CBP Refund** |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: |
| **`EXP-DE-01`** (`DE` / `§1313(j)(2)`) | `ABC-2000202-2` (`700`) | `$100` vs. `$125` (`1.00x`) | `$18,951.06` | `$0.00` | `$0.00` | **`$18,951.06`** |
| **`EXP-UK-02`** (`UK` / `§1313(j)(2)`) | `ABC-2000202-2` (`300`) | `$100` vs. `$90` (**`0.90x`**) | `$8,121.88` | `-$812.19` | `$0.00` | **`$7,309.69`** |
| **`EXP-UK-02`** (`UK` / `§1313(j)(2)`) | `ABC-3000303-3` (`600`) | `$120` vs. `$90` (**`0.75x`**) | `$19,492.52` | `-$4,873.13` | `$0.00` | **`$14,619.39`** |
| **`EXP-MX-03`** (`MX` / `§1313(a)` Mfg) | `ABC-3000303-3` (`500`) | `$120` vs. `$150` (`No MPF`) | `$16,038.00` | `$0.00` | **`-$11,038.00`** (`SAT $5k`) | **`$5,000.00`** |
| **`EXP-CA-04`** (`CA` / `§1313(a)` Mfg) | `ABC-3000303-3` (`100`) + `ABC-4000404-4` (`100`) | `$120/$110` vs. `$150` (`No MPF`) | `$6,147.90` | `$0.00` | **`-$6,147.90`** (`CBSA $0`) | **`$0.00`** |
| **Total Claim Reconciliation** | **`2,300` Exported (`700` Left)** | **Exact Waterfall Proof** | **`$68,751.36`** | **`-$5,685.32`** | **`-$17,185.90`** | **`$45,880.14`** (`$0.00` Diff) |

- **Balanced `$0.00` Duty Drawback Receivable & Settlement Journal Entries (`10.00%` Broker Contingency Fee):**
  - **At ACE Filing / Accelerated Payment Approval:**
    - `DR Duty Drawback Refund Receivable (CBP ACE) $45,880.14` / `CR Cost of Goods Sold — Customs Duty Recovery $45,880.14`
    - `DR Customs Broker Contingency Fee Expense (10%) $4,588.01` / `CR Accrued Customs Broker Fee Payable $4,588.01`
    - **Trial Balance Proof:** Total DR **`$50,468.15`** = Total CR **`$50,468.15`** (**`$0.00` Variance**).
  - **At CBP Treasury ACH Collection & Broker Settlement:**
    - `DR Cash — Operating Bank (CBP ACH Refund) $45,880.14` / `CR Duty Drawback Refund Receivable $45,880.14`
    - `DR Accrued Customs Broker Fee Payable $4,588.01` / `CR Cash — Operating Bank (Broker Fee) $4,588.01`
    - **Net Cash Retained by Importer:** **`$41,292.13`** (**Total DR `$50,468.15` = Total CR `$50,468.15` -> `$0.00` Variance**).

> *Disclaimer: Technical educational and preparation reference for U.S. CBP TFTEA Duty Drawback (`19 U.S.C. §1313`, `19 CFR Part 190`, `19 CFR §182.44`), MPF/HMF/Section 301/Section 232/AD-CVD eligibility, and FIFO lot accounting only—not licensed customs broker, trade attorney, CPA, or CBP ACE filing advice. Verify 8-digit vs. 10-digit "other" HTS substitution descriptions, Accelerated Payment bond limits, destruction notices (CBP Form 7553), and active Executive Order tariff exclusions with a licensed U.S. customs broker before filing ACE drawback claims.*

*Author disclosure: I maintain the browser-local U.S. CBP duty drawback calculator and FIFO lot matcher [DutyDrawbackSheet](https://drawback.hanzilla.co), its zero-dependency MIT Node.js CLI companion [cbp-1313-section301-duty-drawback-cli](https://github.com/hanzili/cbp-1313-section301-duty-drawback-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these `99%` Section 301/MPF eligibility filters, TFTEA 8-digit lesser-of caps, USMCA `19 CFR §182.44` checks, 5-year statute cutoffs, and `$0.00` balanced receivable JEs entirely client-side.*
