---
title: "Engineering a 2026 ACORD 25 COI & Workers' Comp Uninsured Subcontractor Audit Engine in JavaScript: NCCI Class Codes, EMR, Schedule Credit Loss & ISO Endorsements"
published: true
tags: [nodejs, construction, insurance, compliance]
description: "Deterministic 2026 ACORD 25 COI and GC Workers' Compensation audit exposure engine in JavaScript: NCCI class codes (5403 Carpentry, 5190 Electrical, 5551 Roofing, 5022 Masonry), EMR and -15% schedule credit revocation math, ISO CG 20 10/CG 20 37/CG 24 04 endorsement gap matrix, and GL/Umbrella aggregate tower checks."
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/34-2026-acord-25-coi-workers-comp-uninsured-subcontractor-audit-math.md'
---

General contractors take five-figure **Workers' Compensation year-end audit hits** despite collecting **ACORD 25** PDFs at contract award. Four gaps drive almost every surcharge: letting sub WC policies lapse mid-job (shifting **`100%`** of gross payments into **NCCI codes** **`5551` Roofing**, **`5403` Carpentry**, **`5022` Masonry**, and **`5190` Electrical**); ignoring **Experience Modification Rate (`EMR`)** and **`-15%` Schedule Credit revocation** across the GC's entire base policy; trusting ACORD 25 checkboxes over attached **ISO `CG 20 10` / `CG 20 37` / `CG 24 04`** endorsements; and skipping **GL + Umbrella aggregate tower** and **`CG 25 03`** per-project checks. Auditing locally keeps EINs and subcontracts private.

## 1. NCCI Uninsured Sub Surcharge, EMR & Schedule Credit Loss

Without a valid, date-overlapping WC COI (or verified state exemption), auditors add **`100%` of gross sub payments** (unless itemized labor-only contracts prove a lower share) into NCCI manual rates (`5551` `$19.80`, `5403` `$9.40`, `5022` `$8.75`, `5190` `$3.60` per `$100`—illustrative rates):

$$P_{\text{man}} = \sum_{i \in \text{unins}} \frac{\text{SubPay}_i \cdot \beta_i}{100} \cdot R_{\text{NCCI}, i}, \qquad P_{\text{mod}} = P_{\text{man}} \cdot \text{EMR}$$

Stopping at $P_{\text{mod}}$ misses **Schedule Rating Credit revocation**: breaching uninsured-sub limits (`> 5%` of GC base payroll or any uninsured high-hazard `5551` Roofing sub) can strip a GC's **`-15%` Schedule Credit** (`0.85 -> 1.00`) on both the audit bill **and** the `$185,000` base modified WC policy:

$$\text{TotalAuditShock} = P_{\text{mod}} + \mathbf{1}_{\text{revoked}} \cdot \big(P_{\text{base, mod}} \cdot c_{\text{sched}}\big)$$

```text
2026 GC ACORD 25 & WC Audit Exposure Pipeline
 ├─ 1. WC Audit Base: Missing/Expired COI -> 100% Gross Pay -> NCCI (5551/5403/5022/5190)
 ├─ 2. Policy Scaling: Manual Prem * EMR (1.18) -> Revoked -15% Credit hits Sub Audit + GC Base Policy
 ├─ 3. ISO Gap Matrix: Attached CG 20 10 (Ongoing) + CG 20 37 (Completed) + CG 24 04 (Waiver)
 └─ 4. Limit Towers:   GL >= $1M/$2M + Umbrella (Std $3M/$4M; Roofing $5M/$6M) + CG 25 03 Per-Project
```

## 2. ISO Endorsement Gap Matrix & Aggregate Tower Adequacy

Because ACORD 25 *"confers no rights upon the certificate holder,"* AP pay-hold gates must verify attached endorsements and stacked limits: **`CG 20 10`** (Ongoing Operations) and **`CG 20 37`** (Completed Operations—most frequently omitted, leaving latent post-completion defects uncovered); **`CG 24 04`** (Waiver of Subrogation); and **GL `$1M/$2M` + Umbrella** stacking to `$3M/$4M` (`$5M/$6M` for `5551` Roofing) plus **`CG 25 03`** (Per-Project Aggregate) so another GC's claim cannot exhaust your sub's shared `$2M` GL aggregate.

## 3. Runnable Node.js 2026 ACORD 25 & WC Audit Exposure Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const NCCI = {
  '5551': { t: 'Roofing', r: 19.80, hi: true }, '5403': { t: 'Carpentry', r: 9.40, hi: false },
  '5022': { t: 'Masonry', r: 8.75, hi: false }, '5190': { t: 'Electrical', r: 3.60, hi: false },
};
const dTo = (e, a) => Math.round((Date.parse(`${e}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86400000);

export function auditGc({ subs, asOf, emr, baseMod, basePay, credit = 0.15, thr = 0.05 }) {
  let uPay = 0, manSub = 0;
  const rows = subs.map((s) => {
    const c = NCCI[s.ncci], d = s.wcExp ? dTo(s.wcExp, asOf) : null;
    const unins = !s.exOk && (d === null || d < 0);
    const base = unins ? r2(s.paid * s.basis) : 0, man = r2((base / 100) * c.r), mod = r2(man * emr);
    if (unins) { uPay = r2(uPay + base); manSub = r2(manSub + man); }
    const iso = [['CG 20 10', s.c10], ['CG 20 37', s.c37], ['CG 24 04', s.c04]].filter(([, ok]) => !ok).map(([k]) => k);
    const mO = c.hi ? 5e6 : 3e6, mA = c.hi ? 6e6 : 4e6, occ = s.glO + s.uO, agg = s.glA + s.uA;
    const lim = [];
    if (s.glO < 1e6) lim.push('GL_OCC<1M'); if (s.glA < 2e6) lim.push('GL_AGG<2M');
    if (occ < mO) lim.push(`OCC<${mO / 1e6}M`); if (agg < mA) lim.push(`AGG<${mA / 1e6}M`);
    if (!s.c2503) lim.push('NO_CG2503');
    return { name: s.name, ncci: s.ncci, rate: c.r, paid: s.paid, unins, base, man, mod, iso, lim, gate: unins || iso.length || lim.length ? 'PAY_HOLD' : 'PASS' };
  });
  const subMod = r2(manSub * emr), uPct = r2((uPay / basePay) * 100);
  const rev = (uPay / basePay) > thr || rows.some((r) => r.unins && NCCI[r.ncci].hi);
  const retained = r2(subMod * (1 - credit)), lostBase = rev ? r2(baseMod * credit) : 0;
  const labor60 = r2(rows.reduce((a, r) => a + (r.unins ? r2(((r.paid * 0.60) / 100) * r.rate * emr) : 0), 0));
  return { rows, uPay, uPct, manSub, subMod, rev, retained, lostBase, totalShock: r2(subMod + lostBase), labor60, splitSaved: r2(subMod - labor60) };
}

const subs = [
  { name: 'Apex Roofing LLC', ncci: '5551', paid: 145_000, basis: 1, wcExp: '2026-09-30', exOk: 0, glO: 1e6, glA: 2e6, uO: 2e6, uA: 2e6, c10: 1, c37: 0, c04: 0, c2503: 0 },
  { name: 'Timberline Carpentry', ncci: '5403', paid: 110_000, basis: 1, wcExp: null, exOk: 0, glO: 1e6, glA: 2e6, uO: 2e6, uA: 2e6, c10: 1, c37: 0, c04: 1, c2503: 1 },
  { name: 'StoneCrest Masonry', ncci: '5022', paid: 88_000, basis: 1, wcExp: '2026-10-15', exOk: 0, glO: 1e6, glA: 1e6, uO: 1e6, uA: 1e6, c10: 0, c37: 0, c04: 1, c2503: 0 },
  { name: 'VoltLine Electric', ncci: '5190', paid: 95_000, basis: 1, wcExp: null, exOk: 0, glO: 1e6, glA: 2e6, uO: 2e6, uA: 2e6, c10: 1, c37: 1, c04: 0, c2503: 0 },
  { name: 'Summit Electrical Co', ncci: '5190', paid: 120_000, basis: 1, wcExp: '2027-06-30', exOk: 0, glO: 1e6, glA: 2e6, uO: 3e6, uA: 3e6, c10: 1, c37: 1, c04: 1, c2503: 1 },
];
console.log(JSON.stringify(auditGc({ subs, asOf: '2026-11-30', emr: 1.18, baseMod: 185_000, basePay: 1_500_000 }), null, 2));
```

## 4. Verified 2026 GC Workers' Comp Audit & Endorsement Tie-Out

**Subcontractor Audit & ISO/Tower Matrix (`asOf = 2026-11-30`, `EMR = 1.18`, `GC Base Payroll = $1.5M`, `Base Mod Prem = $185K`):**

| Subcontractor (`NCCI` / Rate) | Gross Paid | Audit Base | Manual Prem | Mod Prem (`×1.18`) | Missing ISO | Limit / `CG 25 03` Gaps | Gate |
| :--- | ---: | ---: | ---: | ---: | :--- | :--- | :---: |
| **Apex Roofing** (`5551` / `$19.80`) | `$145,000.00` | `$145,000.00` | `$28,710.00` | **`$33,877.80`** | `CG 20 37`, `CG 24 04` | `OCC<5M`, `AGG<6M`, `NO_CG2503` | `PAY_HOLD` |
| **Timberline Carp.** (`5403` / `$9.40`) | `$110,000.00` | `$110,000.00` | `$10,340.00` | **`$12,201.20`** | `CG 20 37` | None (`$3M/$4M` + `CG 25 03`) | `PAY_HOLD` |
| **StoneCrest Mas.** (`5022` / `$8.75`) | `$88,000.00` | `$88,000.00` | `$7,700.00` | **`$9,086.00`** | `CG 20 10`, `CG 20 37` | `GL_AGG<2M`, `OCC<3M`, `AGG<4M`, `NO_CG2503` | `PAY_HOLD` |
| **VoltLine Elec.** (`5190` / `$3.60`) | `$95,000.00` | `$95,000.00` | `$3,420.00` | **`$4,035.60`** | `CG 24 04` | `NO_CG2503` | `PAY_HOLD` |
| **Summit Elec.** (`5190` / `$3.60`) | `$120,000.00` | `$0.00` | `$0.00` | `$0.00` | None | None (`$4M/$5M` + `CG 25 03`) | **`PASS`** |
| **Portfolio Total** | **`$558,000.00`** | **`$438,000.00`** | **`$50,170.00`** | **`$59,200.60`** | — | `4 PAY_HOLD / 1 PASS` | — |

- **EMR & Schedule Credit Revocation:** Four lapsed/missing COIs shift **`$438,000.00`** (`29.20%` of GC base payroll) into NCCI classes, producing `$50,170.00` manual and **`$59,200.60`** modified premium (`1.18` EMR). Retaining the `-15%` schedule credit (`0.85`) bills `$50,320.51`; stripping it (`0.85 -> 1.00`) jumps sub audit to **`$59,200.60`** (`+$8,880.09`) *plus* **`$27,750.00`** lost schedule credit on the `$185,000` base policy—an **`$86,950.60`** total audit shock.
- **Labor-Split Mitigation:** Documenting a **`60%` labor-only split** reduces modified sub surcharge from `$59,200.60` to **`$35,520.36`** (saving **`$23,680.24`**), while pre-draw `PAY_HOLD` gates prevent the `$86,950.60` hit entirely.

> *Disclaimer: Technical ACORD 25, NCCI Workers' Compensation, and ISO endorsement engineering reference only—not insurance brokerage, CPA, or legal advice. Verify state bureau WC manual rates, statutory labor/material splits, EMR factors, and carrier endorsement editions with a licensed broker and construction attorney.*

*Author disclosure: I maintain the zero-dependency MIT CLI [acord25-coi-tracker-cli](https://github.com/hanzili/acord25-coi-tracker-cli) and browser-local compliance tracker [COICheck](https://coicheck.hanzilla.co) running these ACORD 25, NCCI Workers' Comp audit, ISO endorsement, and aggregate limit checks client-side.*
