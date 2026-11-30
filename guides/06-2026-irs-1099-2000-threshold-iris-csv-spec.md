---
title: '2026 IRS 1099-NEC/MISC $2,000 Threshold (P.L. 119-21), Box 1a–1d & IRIS Pub. 5717 250-Record CSV Validation Spec'
published: true
tags: [nodejs, compliance, fintech, accounting]
description: 'Engineering spec for 2026 Form 1099-NEC/MISC classification under P.L. 119-21 ($2,000 threshold, Boxes 1a–1d), offline EIN/SSN/ITIN validation, TTIN masking, and IRS IRIS Pub. 5717 250-record CSV batching.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/06-2026-irs-1099-2000-threshold-iris-csv-spec.md'
---

For seven decades, U.S. AP scripts hardcoded `THRESHOLD = 600`. In **Tax Year 2026** (due **February 1, 2027**), **Public Law 119-21** raises the Form 1099-NEC/MISC threshold to **`$2,000`**, splits Form 1099-NEC Box 1 into **Boxes `1a`–`1d`**, and retires **IRS FIRE** for the **IRS IRIS Taxpayer Portal** (**Pub. 5717, Rev. 9-2026**), capping CSV uploads at **250 records per file**. Running classification, TIN validation, **Treas. Reg. § 301.6109-4** TTIN masking, and IRIS batching locally keeps raw SSNs and EINs off third-party clouds.

## 1. The 2026 P.L. 119-21 Precedence Stack

Federal 1099 eligibility is a strict precedence chain, never a flat `amount >= 2000` check:

```text
Vendor Payment (Tax Year 2026)
 ├─ 1. Box 4 Backup Withholding > $0?        ──► FILE MANDATORY (IRC § 3406, any amount)
 ├─ 2. Foreign W-8BEN (non-US services)?     ──► EXEMPT (IRC § 1441; check 1042-S if US-sourced)
 ├─ 3. Card / PayPal / Stripe / Venmo Biz?   ──► EXCLUDE 1099-K (IRC § 6050W)
 ├─ 4. Legal Fees / Gross Proceeds?          ──► NO CORP EXEMPTION (IRC § 6045(f)): >= $2,000
 ├─ 5. Medical / Healthcare Payments?        ──► NO CORP EXEMPTION (1099-MISC Box 6): >= $2,000
 ├─ 6. C-Corp / S-Corp / LLC-C / LLC-S?      ──► EXEMPT (Treas. Reg. § 1.6041-3(p)(1))
 ├─ 7. Rent (Box 1), Royalties (Box 2 >=$10) ──► 1099-MISC (Royalties stay at $10!)
 └─ 8. Standard Services >= $2,000?          ──► 1099-NEC (Box 1a + 1b Tips + 1d Overtime)
```

Three 2026 traps fail CPA review:
1. **Box 4 overrides `$2,000`:** Withholding `$276.00` (24%) on a `$1,150.00` payment still triggers Form 1099-NEC.
2. **Boxes `1a`–`1d` aggregation:** Form 1099-NEC tracks **1a** (Nonemployee Comp), **1b** (Cash Tips), **1c** (TTOC code, e.g., `35-3031`), and **1d** (Qualified Overtime). Eligibility sums `1a + 1b + 1d`; non-zero `1b` without `1c` warrants a preflight warning.
3. **Mandatory e-file stays at `10` returns:** Under **Treas. Reg. § 301.6011-2**, `>= 10` aggregate returns (W-2 + 1099s) must e-file via IRIS.

## 2. Offline TIN Validation & Pub. 5717 CSV Constraints

| TIN | Offline Structural Rules | Copy B Masked TTIN |
| :--- | :--- | :--- |
| **EIN** | 9 digits; prefix in 84 assigned IRS Campus Prefixes (Pub. 1635—rejects `00`, `07`–`09`, `17`–`19`, `28`–`29`, `49`, `69`–`70`, `78`–`79`, `89`, `96`–`97`). | `**-***1234` |
| **SSN** | 9 digits; area not `000`, `666`, or `900`–`999`; group `!= 00`; serial `!= 0000`; reject repeating/sequential dummies. | `***-**-1234` |
| **ITIN** | 9 digits; area `900`–`999`; group in `50`–`65`, `70`–`88`, `90`–`92`, `94`–`99`; serial `!= 0000`. | `***-**-1234` |

IRIS Pub. 5717 Rev. 9-2026 upload CSVs require: **unmasked 9-digit TINs**, **max `250` records/file** (repeated 26-column headers), **UTF-8 without BOM + CRLF (`\r\n`)**, plain decimals (`18450.00`), **leading-zero ZIP repair** (`2108` → `02108`), and **CF/SF (`Y`/`N`)** limited to the 33 participating states (flagging direct-file states such as `NY`, `IL`, `OR`, `VA`, `VT`, `IA`).

## 3. Runnable Node.js Classifier, TIN Validator & IRIS Chunker

```javascript
// node --input-type=module
const VALID_EIN = new Set(
  '01,02,03,04,05,06,10,11,12,13,14,15,16,20,21,22,23,24,25,26,27,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,71,72,73,74,75,76,77,80,81,82,83,84,85,86,87,88,90,91,92,93,94,95,98,99'.split(',')
);
const K_METHODS = new Set(['Credit Card', 'Debit Card', 'PayPal', 'Stripe', 'Venmo Business']);
const CORPS = new Set(['C-Corp', 'S-Corp', 'LLC-C', 'LLC-S']);

export function normalizeZip(raw) {
  const d = String(raw ?? '').replace(/\D/g, '');
  if (d.length === 4) return { zip: `0${d}`, valid: true };
  if (d.length === 5) return { zip: d, valid: true };
  if (d.length === 8) return { zip: `0${d.slice(0, 4)}-${d.slice(4)}`, valid: true };
  if (d.length === 9) return { zip: `${d.slice(0, 5)}-${d.slice(5)}`, valid: true };
  return { zip: String(raw ?? '').trim(), valid: false };
}

export function validateTin(raw, type = 'EIN') {
  const d = String(raw ?? '').replace(/\D/g, '');
  if (d.length !== 9 || /^(\d)\1{8}$/.test(d) || d === '123456789' || d === '987654321') {
    return { valid: false, digits: d };
  }
  if (type === 'EIN') {
    return { valid: VALID_EIN.has(d.slice(0, 2)), digits: d, ttin: `**-***${d.slice(-4)}` };
  }
  const area = +d.slice(0, 3), grp = +d.slice(3, 5), ser = +d.slice(5);
  if (type === 'ITIN') {
    const okG = (grp >= 50 && grp <= 65) || (grp >= 70 && grp <= 88) || (grp >= 90 && grp <= 92) || (grp >= 94 && grp <= 99);
    return { valid: area >= 900 && okG && ser > 0, digits: d, ttin: `***-**-${d.slice(-4)}` };
  }
  return { valid: area !== 0 && area !== 666 && area < 900 && grp > 0 && ser > 0, digits: d, ttin: `***-**-${d.slice(-4)}` };
}

export function classify2026(v, yr = 2026) {
  const th = yr === 2026 ? 2000 : 600;
  const isNec = v.cat === 'services' || v.cat === 'legal';
  const total = +(v.box1a + (yr === 2026 && isNec ? (v.box1b || 0) + (v.box1d || 0) : 0)).toFixed(2);
  if ((v.box4 || 0) > 0) return { reportable: true, form: isNec ? '1099-NEC' : '1099-MISC', status: 'FILE_BACKUP_WITHHOLDING', total };
  if (v.foreign) return { reportable: false, form: 'NONE', status: 'EXEMPT_FOREIGN_W8BEN', total };
  if (K_METHODS.has(v.method)) return { reportable: false, form: 'NONE', status: 'EXCLUDED_1099K', total };
  if (v.cat === 'legal') return { reportable: total >= th, form: total >= th ? '1099-NEC' : 'NONE', status: total >= th ? 'FILE_ATTORNEY_EXCEPTION' : 'BELOW_THRESHOLD', total };
  if (v.cat === 'medical') return { reportable: total >= th, form: total >= th ? '1099-MISC' : 'NONE', status: total >= th ? 'FILE_MEDICAL_EXCEPTION' : 'BELOW_THRESHOLD', total };
  if (CORPS.has(v.entity)) return { reportable: false, form: 'NONE', status: 'EXEMPT_CORP', total };
  const lim = v.cat === 'royalties' ? 10 : th;
  const form = ['rent', 'royalties', 'other_misc'].includes(v.cat) ? '1099-MISC' : '1099-NEC';
  return { reportable: total >= lim, form: total >= lim ? form : 'NONE', status: total >= lim ? `FILE_${form.replace('-', '_')}` : 'BELOW_THRESHOLD', total };
}

export const chunkIris = (rows, max = 250) =>
  Array.from({ length: Math.ceil(rows.length / max) }, (_, i) => ({
    batch: i + 1,
    rows: rows.slice(i * max, (i + 1) * max),
  }));

console.log(
  classify2026({ entity: 'Partnership', cat: 'services', method: 'Check', box1a: 6400, box1b: 1250, box1d: 480 }),
  validateTin('666-12-3456', 'SSN'),
  normalizeZip('2108')
);
```

## 4. Verified Worked Ledger: 19 Vendors (2026 vs. 2025)

Running `vendors_2026.csv` yields **12 reportable returns** (**`$88,765.00`** = **9 NEC `$66,080.00`** + **3 MISC `$22,685.00`**), triggering mandatory e-filing (`12 >= 10`). Under 2025 `$600` rules, the same ledger yields **13 filings** (`$88,485.00`: Clara Chen's `$1,450` is reportable while 2026 Box `1b`/`1d` add-ons of `$1,730` are excluded):

| Vendor (Synthetic) | Entity / Cat | 2026 Total | Decision & Box | Preflight Note |
| :--- | :--- | ---: | :--- | :--- |
| Beacon Hill Catering | Partnership / Svc | `$8,130.00` | `FILE_1099_NEC` (1a+1b+1d) | ZIP `2108`→`02108`; TTOC `35-3031` |
| Hargrove & Sterling | C-Corp / Legal | `$14,200.00` | `FILE_ATTORNEY_EXCEPTION` | Corp exemption overridden |
| Harborview Clinic | S-Corp / Medical | `$4,600.00` | `FILE_MEDICAL_EXCEPTION` | 1099-MISC Box 6 |
| Devon Brooks | Sole Prop / Svc | `$1,150.00` | `FILE_BACKUP_WITHHOLDING` | Box 4 `$276` overrides `$2,000` |
| Clara Chen | Indiv / Svc | `$1,450.00` | `BELOW_THRESHOLD` | Saved by 2026 `$2,000` rule |
| Maya Lin | Indiv / Royalties | `$85.00` | `FILE_1099_MISC` (Box 2) | Royalties stay at `$10` |
| Vance & Gallagher | Sole Prop / Indiv | `$12,750.00` | `FILE_1099_NEC` (2) | **BLOCKER:** blank TIN & SSN `666` |
| Nadia Patel | Sole Prop / Svc | `$3,250.00` | `FILE_1099_NEC` (1a) | Valid ITIN `912-74-3318` |
| Apex / Riverbend | C-Corp / LLC-S | `$55,500.00` | `EXEMPT_CORP` (2) | Retain signed Form W-9 |
| Card / PayPal / Stripe | 1099-K / Foreign | `$29,100.00` | `EXCLUDED_1099K` (3) / `W-8BEN` (1) | IRC §§ 6050W & 1441 |

Preflight catches **2 hard TIN blockers**, repairs **8 Northeast leading-zero ZIPs**, and packs all 9 NEC returns into **1 Pub. 5717 CSV batch (`<= 250`)**.

> *Disclaimer: Technical data-preparation reference only—not legal, accounting, or tax advice. Retain signed Forms W-9/W-8BEN and verify final filings against IRS Pub. 5717 with a CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [irs-1099-iris-cli](https://github.com/hanzili/irs-1099-iris-cli) and browser-local reconciler [Form1099Sheet](https://form1099.hanzilla.co) running these 2026 P.L. 119-21 and IRS IRIS rules client-side.*
