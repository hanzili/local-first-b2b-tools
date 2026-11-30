---
title: "Automating ACORD 25 Subcontractor COI Audits: ISO CG 20 10/20 37/24 04 Checks, Pay-Hold Gates & NCCI Workers' Comp Penalty Math"
published: true
tags: [nodejs, construction, compliance, automation]
description: 'Engineering spec for offline ACORD 25 subcontractor COI auditing: 4-policy expiration tracking, ISO CG 20 10/20 37/24 04/20 01 endorsement enforcement, draw pay-hold gates, NCCI Workers Comp retroactive audit penalty math, and RFC 5545 .ics alerts.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/13-acord-25-coi-compliance-iso-endorsements-wc-audit-math.md'
---

General contractors lose five figures at annual Workers' Compensation audits despite keeping a "green" COI spreadsheet. Two design bugs cause almost every failure: collapsing **four separate policy expiration dates** (GL, Auto, WC, Umbrella) into one column, and trusting **ACORD 25 Description-of-Operations text** instead of attached **ISO endorsement forms** (`CG 20 10`, `CG 20 37`, `CG 24 04`, `CG 20 01`). Because ACORD 25 explicitly *"confers no rights upon the certificate holder,"* AP draw gates must enforce deterministic policy, endorsement, and W-9/license checks locally before cutting progress checks—keeping subcontractor EINs and contract schedules off third-party clouds.

## 1. The 4-Policy State Machine, ISO Endorsements & Pay-Hold Gates

Subcontractors frequently carry staggered carrier renewals (e.g., active GL in April while Workers' Comp lapses in November). Every vendor row must clear four independent gates:

```text
Draw Gate Audit (asOf = 2026-11-30, alertDays = 30)
 ├─ 1. Four Policies: GL ($1M/$2M) | Auto ($1M) | WC EL ($1M or verified state exemption) | Umbrella ($2M)
 ├─ 2. Attached ISO Forms: CG 20 10 (AI Ongoing) + CG 20 37 (AI Completed) + CG 24 04 (Waiver) + CG 20 01 (P&NC)
 ├─ 3. Draw Docs: Signed Form W-9 + Active State Trade License + Exact Certificate Holder Match
 └─ 4. Verdict:
       ├─ Any expired/missing/low limit, unverified WC exemption, missing ISO, or missing doc ─► PAY_HOLD (exit 1)
       ├─ Zero blockers, >= 1 policy expires within 30 days                                   ─► EXPIRING_30D
       └─ All 4 policies > 30d + all ISO forms + all draw gates verified                      ─► PASS
```

Watch the **sole-proprietor WC trap**: an `"Exempt"` checkbox without a **verified state exemption certificate** on file is billed identically to an uninsured subcontractor at WC audit and must hard-block as `PAY_HOLD`.

## 2. NCCI Retroactive WC Penalty Math & RFC 5545 `.ics` Folding

When a GC's Workers' Comp insurer discovers an uninsured, expired, or unverified-exemption subcontractor during policy-year audit, it adds that vendor's payments onto the GC's payroll at the trade's **NCCI manual rate**:

```text
EstimatedPenalty = (SubcontractAmount × CostBasisPct / 100) / 100 × NcciRatePer100 × EMR
```

Without itemized labor/material invoices, carriers routinely audit **`100%` of total subcontract value**. Documented labor splits (e.g., `80%`) shrink the base, while an elevated **EMR (`1.15`)** scales every penalty dollar:

| Trade Class (NCCI) | Rate / `$100` | `$50K` Sub @ `100%` / `1.00` EMR | `$50K` Sub @ `80%` / `1.15` EMR |
| :--- | ---: | ---: | ---: |
| Roofing (`5551`) / Demolition (`5701`) | `$18.50` / `$16.40` | **`$9,250.00`** / **`$8,200.00`** | `$8,510.00` / `$7,544.00` |
| Steel (`5040`) / Framing (`5645`) | `$14.80` / `$11.20` | **`$7,400.00`** / **`$5,600.00`** | `$6,808.00` / `$5,152.00` |
| Concrete (`5221`) / Electrical (`5190`) | `$7.80` / `$3.40` | `$3,900.00` / `$1,700.00` | `$3,588.00` / `$1,564.00` |

To catch renewals before AP holds fire, export **RFC 5545 `.ics`** calendars (CRLF `\r\n`, 75-octet folding) with **`-P30D`** and **`-P7D`** `VALARM` triggers on all four policy dates per subcontractor.

## 3. Runnable Node.js ACORD 25 Pay-Hold & WC Exposure Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const NCCI = { Roofing: ['5551', 18.5], Demolition: ['5701', 16.4], Framing: ['5645', 11.2], Concrete: ['5221', 7.8] };
const diffD = (exp, asOf) => Math.round((Date.parse(`${exp}T00:00:00Z`) - Date.parse(`${asOf}T00:00:00Z`)) / 86400000);

export function auditSub(v, asOf = '2026-11-30', win = 30) {
  const holds = [], warns = [];
  let wcExpd = false;
  for (const [k, exp, lim, min] of [['GL', v.glExp, v.glOcc, 1e6], ['Auto', v.autoExp, v.autoLim, 1e6], ['Umb', v.umbExp, v.umbLim, 2e6]]) {
    const d = exp ? diffD(exp, asOf) : null;
    if (d === null) holds.push(`${k} MISSING`);
    else if (d < 0) holds.push(`${k} EXP ${-d}d`);
    else if (d <= win) warns.push(`${k} ${d}d`);
    if (lim < min) holds.push(`${k} < $${min / 1e6}M`);
  }
  if (v.wcExempt) { if (!v.wcVerified) { holds.push('WC EXEMPT_UNVERIFIED'); wcExpd = true; } }
  else if (!v.wcExp) { holds.push('WC MISSING'); wcExpd = true; }
  else { const d = diffD(v.wcExp, asOf); if (d < 0) { holds.push(`WC EXP ${-d}d`); wcExpd = true; } else if (d <= win) warns.push(`WC ${d}d`); }
  for (const f of ['cg2010', 'cg2037', 'cg2404', 'cg2001', 'w9', 'lic', 'holder']) if (!v[f]) holds.push(`No ${f}`);
  return { name: v.name, trade: v.trade, amt: v.amt, status: holds.length ? 'PAY_HOLD' : warns.length ? 'EXPIRING_30D' : 'PASS', wcExpd, notes: holds.length ? holds : warns };
}

export function wcCalc(list, emr = 1, basisPct = 100) {
  const rows = list.filter((s) => s.wcExpd).map((s) => {
    const [code, rate] = NCCI[s.trade] || ['5606', 5.5];
    const basis = r2(s.amt * basisPct / 100);
    return { name: s.name, code, basis, penalty: r2((basis / 100) * rate * emr) };
  });
  return { rows, total: r2(rows.reduce((a, r) => a + r.penalty, 0)) };
}

const ok = { glExp: '2027-04-24', glOcc: 1e6, autoExp: '2027-03-20', autoLim: 1e6, umbExp: '2027-04-24', umbLim: 2e6, cg2010: 1, cg2037: 1, cg2404: 1, cg2001: 1, w9: 1, lic: 1, holder: 1 };
const res = [
  { ...ok, name: 'BlueLine Framing', trade: 'Framing', amt: 76000, wcExempt: 1, wcVerified: 0 },
  { ...ok, name: 'Summit Roofing', trade: 'Roofing', amt: 42500, wcExp: '2026-11-16', cg2037: 0 },
  { ...ok, name: 'Titan Demo', trade: 'Demolition', amt: 38000, wcExp: '', umbLim: 1e6 },
  { ...ok, name: 'Ironclad Concrete', trade: 'Concrete', amt: 62000, glExp: '2026-12-11', wcExp: '2027-04-15' },
  { ...ok, name: 'SoloCraft Millwork', trade: 'General', amt: 24000, wcExempt: 1, wcVerified: 1 },
].map((v) => auditSub(v));
console.log(res.map(({ name, status, notes }) => ({ name, status, notes })));
console.log('1.00/100%:', wcCalc(res, 1.0, 100), '\n1.15/80%:', wcCalc(res, 1.15, 80));
```

## 4. Verified Worked Audit: 16-Subcontractor GC Register (`$895,000`)

Running `acord25-coi-tracker-cli` as of **`2026-11-30`** yields **`6 PASS`**, **`3 EXPIRING_30D`**, and **`7 PAY_HOLD`**—blocking **`$401,500`** of `$895,000` draw volume (3 missing ISO forms, 3 missing draw gates, 3 exposed WC subs):

| Subcontractor | Status | Blocking / Warning Findings (`2026-11-30`) |
| :--- | :---: | :--- |
| Summit Ridge Roofing LLC | **`PAY_HOLD`** | WC expired 14d (`2026-11-16`); missing `CG 20 37` |
| Apex Structural Steel | **`PAY_HOLD`** | All 4 policies active (`2027-05-01`); missing `CG 20 37` & `CG 20 01` |
| BlueLine Commercial Framing | **`PAY_HOLD`** | Unverified WC exemption (`EXEMPT_UNVERIFIED`) |
| Titan Demolition & Wrecking | **`PAY_HOLD`** | Missing WC policy/exp; Umbrella `$1M` vs. `$2M` req |
| ClearView Glazing | **`PAY_HOLD`** | Missing `CG 24 04` Waiver; Cert Holder mismatch |
| Metro Drywall / GreenScape | **`PAY_HOLD`** (2) | GL `$500K/$1M` + no W-9; Auto exp 5d + no Trade License |
| Ironclad / Copperhead / Keystone | `EXPIRING_30D` (3) | GL in `11d`, Auto in `22d`, WC in `6d` (`2026-12-06`) |
| SoloCraft Millwork + 5 Trades | `PASS` (6) | Verified WC exemption (`EXEMPT OK`) & all 4 ISO forms |

| Exposed WC Sub (3 of 16) | NCCI / Rate | Subcontract | Penalty (`1.00 / 100%`) | Penalty (`1.15 / 80%`) |
| :--- | :---: | ---: | ---: | ---: |
| BlueLine Commercial Framing | `5645` / `$11.20` | `$76,000.00` | **`$8,512.00`** | `$7,831.04` |
| Summit Ridge Roofing LLC | `5551` / `$18.50` | `$42,500.00` | **`$7,862.50`** | `$7,233.50` |
| Titan Demolition & Wrecking | `5701` / `$16.40` | `$38,000.00` | **`$6,232.00`** | `$5,733.44` |
| **Total WC Audit Exposure** | — | **`$156,500.00`** | **`$22,606.50`** | **`$20,797.98`** |

> *Disclaimer: Informational screening and math reference only—not legal, insurance brokerage, coverage determination, or underwriting advice. An ACORD 25 confers no rights; confirm actual policy wording, ISO endorsements, independent state rating bureau rates (CA WCIRB, NY CIRB, PA PCRB), and exemption validity with a licensed broker or construction attorney.*

*Author disclosure: I maintain the zero-dependency MIT CLI [acord25-coi-tracker-cli](https://github.com/hanzili/acord25-coi-tracker-cli) and browser-local COI tracker [COICheck](https://coicheck.hanzilla.co) running these ACORD 25, ISO endorsement, and NCCI WC audit checks client-side.*
