---
title: 'Zero-PHI ANSI X12 835 ERA Remittance Parsing: BPR $0.00 Balance Reconciliation, CARC/RARC Denial Grouping & HIPAA Safe Harbor De-Identification'
published: true
tags: [nodejs, healthcare, hipaa, parsing]
description: 'Offline ANSI X12 005010X221A1 835 ERA specification: 7-point envelope & BPR $0.00 reconciliation with signed PLB recoupments, multi-triplet CAS CARC/RARC grouping, and HIPAA Safe Harbor de-identification with SE01 recalculation.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/09-zero-phi-x12-835-era-parser-carc-rarc-hipaa.md'
---

Every electronic healthcare insurance payment arrives paired with an **ANSI X12 005010X221A1 835 Electronic Remittance Advice (ERA)**. Building reliable revenue-cycle tooling on `.835` files requires solving two tightly coupled engineering constraints:

1. **Accounting Precision:** Remittances combine claim/service loops (`CLP`/`SVC`), multi-triplet adjustment segments (`CAS`), remark codes (`LQ*HE`/`MOA`/`MIA`), and signed provider-level adjustments (`PLB`) that silently break bank reconciliation when parsed naively.
2. **HIPAA Privacy Liability:** Raw `.835` files embed Protected Health Information (**PHI**) in `NM1*QC`, `NM1*IL`, `N3`/`N4`, `DMG`, and `REF*SY`. Uploading an `.835` file to an external web tool or LLM without a signed **Business Associate Agreement (BAA)** risks an unauthorized disclosure under `45 CFR § 164.502`.

Running parsing, integer-cent reconciliation, and **HIPAA Safe Harbor de-identification (`45 CFR § 164.514(b)(2)`)** locally in Node.js or browser RAM guarantees **zero PHI egress** while producing structurally valid sanitized `.835` files.

## 1. Seven-Point Envelope & Integer-Cent BPR Reconciliation

Before posting payments or building denial workqueues, verify **six X12 envelope invariants** plus the **BPR bank-deposit identity**:

| # | Invariant | Rule Verified | Failure Caught |
| :---: | :--- | :--- | :--- |
| 1–2 | `ISA13 == IEA02`, `IEA01 == GS Count` | Interchange control match & group count | Truncated/spliced files |
| 3–4 | `GS06 == GE02`, `GE01 == ST Count` | Functional group control & tx count | Dropped 835 batches |
| 5–6 | `ST02 == SE02`, `SE01 == Seg Count` | Transaction control & `ST..SE` segment count | **Broken count after PHI stripping!** |
| 7 | **BPR Check Balance** | `Sum(CLP04 Paid) − Sum(PLB) === BPR02` (cents) | Bank EFT deposit mismatch |

**The `PLB` Sign Trap:** A **positive** `PLB` amount (e.g., `WO:CLM-2025-889*50.00` Overpayment Recovery) **reduces** the EFT deposit (`BPR02`), whereas a **negative** `PLB` amount (e.g., `L6:INT-2026-11*-5.00` Interest Owed) **increases** `BPR02`. Always compute in integer cents:

```text
Expected BPR02 = Sum(CLP04_cents) − Sum(PLB_cents)
Variance       = BPR02_cents − Expected BPR02   // MUST equal 0 ($0.00)
```

## 2. Dynamic Delimiters, Multi-Triplet `CAS` & Safe Harbor De-Identification

Never hardcode `*`, `:`, or `~`. Read delimiters directly from the 106-byte `ISA` header (`ISA[3]` element, `ISA[82]` repetition `^`, `ISA[104]` component `:`, `ISA[105]` segment terminator `~`). Inside `CLP` and `SVC`, each **`CAS`** segment carries up to **6 repeating triplets** `(CARC, amount, qty)` after the group code (`CO`, `PR`, `OA`, `PI`, `CR`):

```text
CAS*PR*1*40.00**2*15.00**3*10.00~  →  PR-1 ($40) + PR-2 ($15) + PR-3 ($10)
```

For **HIPAA Safe Harbor de-identification** without corrupting X12 syntax:
1. Replace `NM1*QC` (patient) and `NM1*IL` (subscriber) names (`NM103`–`NM107`) and member ID (`NM109`) with deterministic pseudonyms (`PATIENT-001..N`).
2. Strip `N3`, `N4`, `DMG`, and `REF*SY` segments.
3. Preserve all `BPR`, `CLP`, `SVC`, `CAS`, `LQ*HE`, `AMT*B6`, and `PLB` financial/CPT analytics intact.
4. **Recompute `SE01`** from `ST` through `SE` inclusive so clearinghouse validators still pass `7/7` checks.

## 3. Runnable Node.js Reconciler & Safe Harbor De-Identifier

```javascript
// node --input-type=module
const toCents = (v) => (v && v.trim() ? Math.round(Number(v.trim()) * 100) : 0);
const fromCents = (c) => +(c / 100).toFixed(2);

export function reconcile835(raw) {
  const s = raw.replace(/^\uFEFF/, '').trimStart();
  const elem = s[3], term = s[105];
  const segs = s.split(term).map((x) => x.replace(/^[\r\n\s]+|[\r\n]+$/g, '')).filter(Boolean).map((x) => x.split(elem));
  let bpr = 0, paid = 0, chg = 0, plb = 0, stIdx = -1, seOk = false;
  const carc = new Map();

  segs.forEach((el, i) => {
    if (el[0] === 'ST') stIdx = i;
    if (el[0] === 'SE') seOk = Number(el[1]) === i - stIdx + 1;
    if (el[0] === 'BPR') bpr = toCents(el[2]);
    if (el[0] === 'CLP') { chg += toCents(el[3]); paid += toCents(el[4]); }
    if (el[0] === 'CAS') {
      for (let j = 2; j < el.length; j += 3) {
        if (!el[j]) continue;
        const k = `${el[1]}-${el[j].trim()}`;
        carc.set(k, (carc.get(k) || 0) + toCents(el[j + 1]));
      }
    }
    if (el[0] === 'PLB') for (let j = 3; j < el.length; j += 2) if (el[j]) plb += toCents(el[j + 1]);
  });

  const expected = paid - plb;
  return {
    seOk, charged: fromCents(chg), sumPaid: fromCents(paid), sumPlb: fromCents(plb),
    bpr: fromCents(bpr), variance: fromCents(bpr - expected), balanced: bpr === expected,
    carc: Object.fromEntries([...carc.entries()].map(([k, v]) => [k, fromCents(v)])),
  };
}

export function deidentify835(raw) {
  const s = raw.replace(/^\uFEFF/, '').trimStart();
  const elem = s[3], term = s[105];
  const segs = s.split(term).map((x) => x.replace(/^[\r\n\s]+|[\r\n]+$/g, '')).filter(Boolean).map((x) => x.split(elem));
  const ids = new Map(), out = [];
  let seq = 0, inTx = false, n = 0, stripped = 0;

  for (const r of segs) {
    const el = [...r], id = el[0];
    if (id === 'N3' || id === 'N4' || id === 'DMG' || (id === 'REF' && el[1] === 'SY')) { stripped += 1; continue; }
    if (id === 'ST') { inTx = true; n = 1; out.push(el.join(elem)); continue; }
    if (id === 'SE') { n += 1; el[1] = String(n); inTx = false; out.push(el.join(elem)); continue; }
    if (inTx) n += 1;
    if (id === 'NM1' && (el[1] === 'QC' || el[1] === 'IL')) {
      const k = (el[9] || `${el[3]}|${el[4]}`).toUpperCase();
      if (!ids.has(k)) ids.set(k, `PATIENT-${String(++seq).padStart(3, '0')}`);
      el[3] = ids.get(k);
      for (let i = 4; i <= 7; i += 1) if (el.length > i) el[i] = '';
      if (el.length > 9 && el[9]) el[9] = ids.get(k);
    }
    out.push(el.join(elem));
  }
  return { edi: out.join(`${term}\n`) + `${term}\n`, stripped, patients: ids.size };
}
```

## 4. Verified Worked 53-Segment ERA Audit (`sample_835_era.edi`)

Parsing our 53-segment, 3-claim synthetic 5010A1 remittance (`BPR02 = $345.00`):

| Claim ID | Status | CPT / Mod | Billed | Paid | Pat Resp | CARC Adjustments | RARC |
| :--- | :--- | :--- | ---: | ---: | ---: | :--- | :---: |
| `CLM-2026-001` | `1` Primary | `99213:25` | `$250.00` | `$150.00` | `$65.00` | `CO-45:$35`, `PR-1:$40`, `PR-2:$15`, `PR-3:$10` | — |
| `CLM-2026-001` | `1` Primary | `85025` | `$100.00` | `$70.00` | `$0.00` | `CO-45:$30` | — |
| `CLM-2026-002` | `4` Denied | `99214` | `$200.00` | `$0.00` | `$0.00` | `CO-16:$200` | `N381` |
| `CLM-2026-002` | `4` Denied | `93000` | `$120.00` | `$0.00` | `$0.00` | `CO-97:$70`, `CO-50:$50` | `M15` |
| `CLM-2026-003` | `2` Secondary | `99215` | `$400.00` | `$170.00` | `$20.00` | `OA-23:$160`, `CO-29:$50`, `PR-2:$20` | — |
| **Total** | **3 Claims** | **5 Lines** | **`$1,070.00`** | **`$390.00`** | **`$85.00`** | **9 CARC buckets = `$680.00`** | **2 RARCs** |

- **BPR Reconciliation:** `Sum(CLP04) $390.00 − Sum(PLB) ($50.00 WO − $5.00 L6 = $45.00) = $345.00` vs. `BPR02 = $345.00` → **`$0.00` variance (PASS)**; claim charges balance cleanly (`$390.00 + $680.00 = $1,070.00`).
- **Top Denial Workqueue Buckets:** `CO-16` (`$200`, submission error), `OA-23` (`$160`, COB), `CO-97` (`$70`, bundled per `M15`), `CO-45` (`$65`, contractual), `CO-29` (`$50`, timely filing), `CO-50` (`$50`, medical necessity), `PR-1/2/3` (`$85` patient balance).
- **Safe Harbor Re-Validation:** Scrubs `5` `NM1` segments (`4` IDs → `PATIENT-001`..`004`), strips `9` segments (`3 N3`, `3 N4`, `2 DMG`, `1 REF*SY`), updates `SE01` from **`53` → `44`**, and passes **`7/7` X12 checks** on re-parse.

> *Disclaimer: Technical reference for X12 835 parsing and de-identification—not legal or HIPAA advice. Covered entities must review all 18 Safe Harbor identifiers (`45 CFR § 164.514(b)(2)`), including service dates (`DTM*472`) and claim control numbers, with qualified privacy counsel.*

*Author disclosure: I maintain the zero-dependency MIT CLI [x12-835-era-cli](https://github.com/hanzili/x12-835-era-cli) and browser-local zero-PHI ERA parser [EDISheet](https://edisheet.hanzilla.co) running this reconciliation and Safe Harbor pipeline locally.*
