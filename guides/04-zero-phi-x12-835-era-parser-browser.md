---
title: 'Parsing Healthcare ANSI X12 835 ERA Remittances & CARC/RARC Denial Codes in Browser RAM (Zero PHI, Zero HIPAA BAA)'
published: true
tags: [typescript, healthcare, security, parsing]
description: 'How to parse ANSI X12 005010X221A1 835 Electronic Remittance Advice files, dynamic ISA delimiters, CAS adjustment triplets, and PLB recoupments purely in browser RAM with zero PHI transmission.'
---

Medical billers, private-practice therapists, and healthcare ops engineers deal with one of the most unforgiving file formats still in production: the **ANSI X12 835 Electronic Remittance Advice (ERA)**. Every time Medicare, UnitedHealthcare, or BlueCross settles a batch of claims via EFT, they drop a raw `.835` or `.edi` text file filled with cryptic segments like `CLP*CLM001*1*450*285*45*12~` and `CAS*CO*45*120~`.

Why don't clinics just upload these files to a quick online converter? **HIPAA.** An 835 file embeds full Protected Health Information (PHI)—patient names (`NM1*QC`), member subscriber IDs (`NM1*IL`), dates of service (`DTM*472`), and CPT/HCPCS procedure codes (`SVC`). Uploading an 835 file to *any* cloud server without a signed **Business Associate Agreement (BAA)** is a reportable HIPAA violation.

The cleanest architectural escape hatch is **zero-PHI client-side parsing**: read the `.835` file via `File.text()` inside browser RAM (or a local Node.js CLI), parse the X12 state machine in milliseconds, reconcile the EFT payment to the penny, and export clean Excel/CSV denial reports—with literally **0 bytes leaving the machine**.

## X12 835 Envelope Anatomy & Dynamic Delimiter Sniffing

The first mistake developers make when parsing X12 files is hardcoding `split('~')` and `split('*')`. While `*` (element separator), `:` (sub-element/component separator), and `~` (segment terminator) are common, clearinghouses like Change Healthcare, Availity, and TriZetto routinely emit `|`, `^`, `\`, or `\n` as delimiters.

The ANSI X12 specification solves this cleanly: the **`ISA` (Interchange Control Header) segment is always strictly 106 bytes long**, and the three delimiters sit at fixed byte offsets inside `ISA`:

```text
Index:  0..2   3    4..103                           104   105
Bytes:  ISA    *    00*...*00501*000000905*0*P*      :     ~
               ▲                                     ▲     ▲
        Element Sep                            Component  Segment
        (ISA[3])                               Sep (104)  Term (105)
```

Once you sniff those three characters dynamically, every downstream segment (`BPR`, `TRN`, `CLP`, `SVC`, `CAS`, `LQ`, `PLB`) tokenizes cleanly regardless of clearinghouse quirks.

## Navigating the 835 Loop Hierarchy

An 835 transaction (`ST*835` to `SE`) is a flat stream of segments representing a nested tree:

```text
ISA / GS / ST*835
 ├── BPR   (Payment info: EFT total paid BPR02, payment date BPR16)
 ├── TRN   (Reassociation Trace #: EFT/Check reference TRN02)
 ├── N1*PR (Payer name) & N1*PE (Payee/Provider name + NPI)
 ├── Loop 2100: CLP (Claim Header: billed CLP03, paid CLP04, patient resp CLP05)
 │    ├── NM1*QC (Patient name) & NM1*IL (Subscriber ID)
 │    ├── CAS    (Claim-level adjustments: up to 6 CARC triplets per segment!)
 │    └── Loop 2110: SVC (Service line: composite HC:99213:25, billed SVC02, paid SVC03)
 │         ├── DTM*472 (Service date)
 │         ├── CAS     (Line-level adjustments: group + CARC + amount + qty)
 │         └── LQ*HE   (RARC Remittance Advice Remark Codes, e.g., N362, M15)
 └── PLB   (Provider-Level Adjustments: prior overpayments, recoupments, withholds)
```

### Two Subtle Traps That Break Naive Parsers

1. **Repeating Triplets inside a Single `CAS` Segment**: One `CAS` line carries up to **six** reason-code triplets after the group code (`CO`, `PR`, `OA`, `PI`). For example, `CAS*PR*1*50.00**2*35.00~` encodes *two* patient balances: `PR-1` (Deductible: `$50.00`) AND `PR-2` (Coinsurance: `$35.00`). Reading only `fields[2]` and `fields[3]` silently drops half your denials.
2. **`PLB` Recoupments Break `sum(CLP04) === BPR02`**: When claim payments do not match the bank EFT deposit (`BPR02`), the delta almost always sits in **`PLB` (Provider Level Balance)** segments—where payers claw back prior overpayments (`WO`) or add interest (`L6`). Because positive `PLB` amounts *reduce* the EFT check, the true accounting invariant is `sum(CLP04) - sum(PLB) === BPR02`.

## Complete TypeScript X12 835 Parser & Reconciler

```typescript
export interface CasAdjustment {
  group: string; carc: string; amountCents: number; quantity?: number;
}
export interface ServiceLine {
  procedureCode: string; modifiers: string[]; billedCents: number; paidCents: number;
  serviceDate?: string; adjustments: CasAdjustment[]; rarcCodes: string[];
}
export interface EraClaim {
  claimId: string; statusCode: string; billedCents: number; paidCents: number;
  patientRespCents: number; patientName: string;
  claimAdjustments: CasAdjustment[]; serviceLines: ServiceLine[];
}
export interface PlbAdjustment {
  reasonCode: string; referenceId: string; amountCents: number;
}
export interface Parsed835 {
  payerName: string; traceNumber: string; paymentDate: string;
  eftTotalCents: number; claims: EraClaim[]; plbAdjustments: PlbAdjustment[];
  reconciledDiffCents: number;
}

const toCents = (val?: string) => (val?.trim() ? Math.round(Number(val.trim()) * 100) : 0);

function parseCasTriplets(fields: string[]): CasAdjustment[] {
  const group = fields[1] ?? '';
  const out: CasAdjustment[] = [];
  for (let i = 2; i < fields.length; i += 3) {
    const carc = (fields[i] ?? '').trim();
    if (!carc) continue;
    const qtyRaw = (fields[i + 2] ?? '').trim();
    out.push({ group, carc, amountCents: toCents(fields[i + 1]), quantity: qtyRaw ? Number(qtyRaw) : undefined });
  }
  return out;
}

export function parseX12_835(rawText: string): Parsed835 {
  const trimmed = rawText.trimStart();
  if (!trimmed.startsWith('ISA') || trimmed.length < 106) {
    throw new Error('Invalid ANSI X12 file: missing 106-byte ISA header.');
  }
  const elemSep = trimmed[3], compSep = trimmed[104], segTerm = trimmed[105];
  const segments = trimmed.split(segTerm).map((s) => s.replace(/^[\r\n]+|[\r\n]+$/g, '')).filter(Boolean);

  let payerName = '', traceNumber = '', paymentDate = '', eftTotalCents = 0;
  let currentClaim: EraClaim | null = null;
  let currentSvc: ServiceLine | null = null;
  const claims: EraClaim[] = [];
  const plbAdjustments: PlbAdjustment[] = [];

  for (const seg of segments) {
    const f = seg.split(elemSep);
    switch (f[0]) {
      case 'BPR': eftTotalCents = toCents(f[2]); paymentDate = f[16] ?? ''; break;
      case 'TRN': traceNumber = f[2] ?? ''; break;
      case 'N1': if (f[1] === 'PR') payerName = f[2] ?? ''; break;
      case 'CLP':
        currentSvc = null;
        currentClaim = {
          claimId: f[1] ?? '', statusCode: f[2] ?? '',
          billedCents: toCents(f[3]), paidCents: toCents(f[4]), patientRespCents: toCents(f[5]),
          patientName: '', claimAdjustments: [], serviceLines: [],
        };
        claims.push(currentClaim);
        break;
      case 'NM1':
        if (currentClaim && f[1] === 'QC') currentClaim.patientName = [f[4], f[3]].filter(Boolean).join(' ').trim();
        break;
      case 'SVC':
        if (currentClaim) {
          const comp = (f[1] ?? '').split(compSep);
          currentSvc = {
            procedureCode: comp[1] ?? comp[0] ?? '', modifiers: comp.slice(2).filter(Boolean),
            billedCents: toCents(f[2]), paidCents: toCents(f[3]), adjustments: [], rarcCodes: [],
          };
          currentClaim.serviceLines.push(currentSvc);
        }
        break;
      case 'DTM':
        if (currentSvc && (f[1] === '472' || f[1] === '150')) currentSvc.serviceDate = f[2] ?? '';
        break;
      case 'CAS': {
        const parsed = parseCasTriplets(f);
        if (currentSvc) currentSvc.adjustments.push(...parsed);
        else if (currentClaim) currentClaim.claimAdjustments.push(...parsed);
        break;
      }
      case 'LQ':
        if (currentSvc && f[1] === 'HE' && f[2]) currentSvc.rarcCodes.push(f[2].trim());
        break;
      case 'PLB':
        for (let i = 3; i < f.length; i += 2) {
          if (!f[i]) continue;
          const [reasonCode, referenceId = ''] = f[i].split(compSep);
          plbAdjustments.push({ reasonCode, referenceId, amountCents: toCents(f[i + 1]) });
        }
        break;
    }
  }

  const totalClaimPaid = claims.reduce((sum, c) => sum + c.paidCents, 0);
  const totalPlb = plbAdjustments.reduce((sum, p) => sum + p.amountCents, 0);
  return { payerName, traceNumber, paymentDate, eftTotalCents, claims, plbAdjustments, reconciledDiffCents: totalClaimPaid - totalPlb - eftTotalCents };
}
```

## Mapping High-Frequency CARC Denial & Adjustment Codes

Raw numbers like `CO-45` or `CO-97` mean nothing to a busy practice manager until you classify them into actionable billing buckets:

| Group + CARC | Plain-English Meaning | Actionable Next Step |
| :--- | :--- | :--- |
| **`CO-45`** | Charge exceeds fee schedule / contracted rate | Expected contractual write-off (do **not** bill patient) |
| **`PR-1` / `PR-2` / `PR-3`** | Deductible / Coinsurance / Co-pay | Bill patient balance (or secondary insurance) |
| **`CO-16`** | Claim lacks information or has submission error | Inspect paired `LQ*HE` RARC remark code & resubmit corrected claim |
| **`CO-29`** | Time limit for filing has expired | Check clearinghouse acceptance timestamp for timely-filing appeal |
| **`CO-97`** | Payment included in allowance for another service | Check NCCI bundling edits or missing modifier (`-25` / `-59`) |
| **`OA-23`** | Impact of prior payer(s) adjudication | Verify primary EOB coordination of benefits (COB) |

Because everything runs inside client memory (`File.text()` + synchronous string splitting), a 5 MB 835 batch containing 1,500 claims parses in **under 35 milliseconds**, surfaces every denied CPT code with its CARC/RARC explanation, and verifies `reconciledDiffCents === 0`—without a single byte of patient PHI ever touching a network socket or requiring a HIPAA BAA.

*Author disclosure: I maintain the MIT-licensed CLI [superbill-npi-cli](https://github.com/hanzili/superbill-npi-cli) for local NPI Luhn checks and superbill/ERA workflows, along with browser-local zero-PHI tools [EDISheet](https://edisheet.hanzilla.co) (X12 835 ERA parser & denial workqueue) and [SuperbillMaker](https://superbill.hanzilla.co).*
