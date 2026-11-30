---
title: 'Engineering a 2026 ISO 20022 SEPA pain.001.001.09 Payment Engine in JavaScript: 36-Country IBAN MOD-97, Structured Postal Addresses, ISO 11649 RF & Integer-Cent Batch Splitting'
published: true
tags: [nodejs, fintech, sepa, payments]
description: 'Deterministic 2026 ISO 20022 SEPA Credit Transfer (pain.001.001.09) validation and XML generation engine in JavaScript: ISO 13616 36-country IBAN MOD-97-10 BigInt/chunked arithmetic, EPC 2025/2026 mandatory Structured Postal Address (<PstlAdr>) migration from pain.001.001.03, ISO 11649 RF Creditor Reference MOD-97 math, SEPA Latin transliteration, INST vs SEPA tags, SALA/SUPP <PmtInf> batch splitting, and integer-cent <CtrlSum> tie-out.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/47-2026-iso-20022-sepa-pain-001-001-09-iban-mod97-structured-address-math.md'
---

**European treasury and payroll CSV-to-XML converters** fail bank host-to-host uploads (`FF01`, `BE07`, `AM18`, `CH03`) across five silent engineering traps: running **ISO 13616 IBAN MOD-97-10** validation through standard JavaScript floating-point `Number(iban) % 97`—which overflows IEEE-754's `2^53 - 1` (`15.95`-digit) ceiling on every 22-to-31-character SEPA IBAN and falsely rejects valid accounts; shipping legacy **`pain.001.001.03`** payloads with unstructured `<AdrLine>` addresses or bare `<ReqdExctnDt>` dates as European banks enforce the **EPC 2025/2026 `pain.001.001.09` Structured Postal Address (`<PstlAdr>`) mandate**; leaking unescaped umlauts (`ä/ö/ü/ß`), `&`, or consecutive slashes `//` into creditor names; mixing **`SALA` payroll** and **`SUPP` supplier** wires (or **`INST`** SEPA Instant and **`SEPA`** standard transfers) inside a single `<PmtInf>` block—exposing executive salaries line-by-line on corporate `camt.053` statements; and summing EUR amounts with binary floats (`56446.70000000001`) so `<GrpHdr><CtrlSum>` fails schema validation. Running SEPA XML generation locally keeps employee salaries, vendor IBANs, and corporate treasury accounts private.

## 1. ISO 13616 36-Country IBAN MOD-97-10, ISO 11649 RF & SEPA Character Transliteration

Under **ISO 13616** and **ISO 7064 (MOD-97-10)**, an IBAN is valid only if its 2-letter country prefix matches the **36 core SEPA scheme country lengths** (`27` EU + `IS/LI/NO` + `AD/CH/GB/MC/SM/VA`, spanning `15` chars for `NO` to `31` chars for `MT`) and the rearranged alphanumeric integer leaves remainder **`1`** modulo **`97`**. The identical MOD-97-10 check governs **ISO 11649 `RF` Creditor References** (`<Cd>SCOR</Cd>`):

```text
ISO 13616 IBAN & ISO 11649 RF MOD-97-10 Equations (Exact BigInt / Chunked Math)
  1. Rearrange:     R = code.slice(4) + code.slice(0, 4)            // Move CCkk (or RFkk) to end
  2. Expand A..Z:   Digit(c) = charCode(c) - 55                     // A=10, B=11, ..., F=15, R=27, ..., Z=35
  3. Validate:      BigInt(Numeric(R)) % 97n === 1n                 // Or 7-digit chunked: rem = Number(rem + chunk) % 97
  4. Check Digits:  kk = pad2(98n - (BigInt(Numeric(payload + prefix + "00")) % 97n))

Why IEEE-754 Number() Breaks on Every SEPA IBAN:
  Max Safe Int = 9,007,199,254,740,991 (16 digits)
  DE89370400440532013000 -> 24 numeric digits -> Number(num) % 97 = 65 (WRONG!) vs BigInt = 1 (VALID)
  MT84MALT011000012345MTLCAST001S -> 45 numeric digits -> Number(num) % 97 = 41 (WRONG!) vs BigInt = 1 (VALID)
```

Because EPC SEPA rulebooks restrict XML text payloads to the **SEPA Latin character set** (`a-z A-Z 0-9 / - ? : ( ) . , ' +` and space) and forbid leading/trailing `/` or double slashes `//`, deterministic transliteration (`ä/ö/ü/ß -> ae/oe/ue/ss`, `& -> +`, diacritic folding, and strict `70`-char `<Nm>` / `35`-char `<EndToEndId>` / `140`-char `<Ustrd>` clamping) eliminates `CH03`/`FF01` parser rejections before XML serialization.

```text
2026 ISO 20022 SEPA pain.001.001.09 Validation & Generation Pipeline
 ├─ 1. Account & Ref:  36-Country IBAN Length + BigInt/Chunked MOD-97 | ISO 11649 RF -> <Strd> SCOR
 ├─ 2. EPC 2026 Addr:  Enforce Structured <PstlAdr> (<StrtNm><BldgNb><PstCd><TwnNm><Ctry>) -> Zero <AdrLine>
 ├─ 3. Rail & Batch:   Split <PmtInf> by (CategoryPurpose: SALA vs SUPP) x (Rail: INST vs SEPA)
 └─ 4. Cent Tie-Out:   Parse Decimal Strings -> Integer EUR Cents -> GrpHdr CtrlSum === sum(PmtInf CtrlSum)
```

## 2. EPC 2025/2026 `pain.001.001.03` -> `pain.001.001.09` Migration, Structured `<PstlAdr>` & Batch Splitting

- **Mandatory `pain.001.001.09` Schema Upgrades vs. Legacy `.03`:** Migrating from `urn:iso:std:iso:20022:tech:xsd:pain.001.001.03` to `urn:iso:std:iso:20022:tech:xsd:pain.001.001.09` introduces four breaking tag changes: (1) `<ReqdExctnDt>` wraps the ISO date in `<Dt>` (`<ReqdExctnDt><Dt>2026-05-15</Dt></ReqdExctnDt>`); (2) bank identifiers inside `<FinInstnId>` rename `<BIC>` to **`<BICFI>`**; (3) `<PmtId>` adds optional UUIDv4 **`<UETR>`** tracking alongside `<EndToEndId>`; and (4) **Structured Postal Addresses (`<PstlAdr>`)** replace unstructured `<AdrLine>` blocks ahead of the **November 2026 EPC retirement of pure unstructured addresses**.
- **Structured vs. Hybrid vs. Unstructured `<PstlAdr>` Rejection Traps:** Under EPC 2025/2026 rules (and EU Funds Transfer Regulation mandates for non-EEA SEPA countries like `CH`, `GB`, `MC`, `SM`, `AD`, `VA`), pure unstructured `<AdrLine>`-only blocks without `<Ctry>` and `<TwnNm>` are rejected (`BE07`/`FF01`). EPC permits a transitional **Hybrid** form (`<Ctry>` + `<TwnNm>` + at most two `<AdrLine>` elements), **strictly prohibiting** mixing `<AdrLine>` with `<StrtNm>`, `<BldgNb>`, or `<PstCd>`. Emitting **pure Structured `<PstlAdr>`** (`<StrtNm>`, `<BldgNb>`, `<PstCd>`, `<TwnNm>`, `<Ctry>`, zero `<AdrLine>`) guarantees universal acceptance.
- **`INST` vs. `SEPA` Rails & `SALA` vs. `SUPP` `<PmtInf>` Batch Splitting:** Because `<PmtTpInf>` and `<BtchBookg>` live at the `<PmtInf>` batch header, combining standard and instant transfers—or payroll and vendor invoices—into one block breaks clearing or privacy:

```text
<PmtInf> Batch Splitting & Remittance Exclusivity Rules (pain.001.001.09)
  Standard Vendor (SUPP + SEPA): <BtchBookg>false</BtchBookg> | <SvcLvl><Cd>SEPA</Cd></SvcLvl> | <CtgyPurp><Cd>SUPP</Cd></CtgyPurp>
  Instant Vendor  (SUPP + INST): <BtchBookg>false</BtchBookg> | <SvcLvl><Cd>SEPA</Cd></SvcLvl><LclInstrm><Cd>INST</Cd></LclInstrm>
  Payroll Batch   (SALA + SEPA): <BtchBookg>true</BtchBookg>  | <SvcLvl><Cd>SEPA</Cd></SvcLvl> | <CtgyPurp><Cd>SALA</Cd></CtgyPurp>
  Remittance Rule (<RmtInf>)   : Emit EITHER <Strd><CdtrRefInf> (ISO 11649 RF / SCOR) OR <Ustrd> (<=140 chars) — NEVER both!
  Control Reconciliation       : GrpHdr.NbOfTxs = sum(PmtInf.NbOfTxs)  &&  GrpHdr.CtrlSumCents = sum(PmtInf.CtrlSumCents)
```

  Setting `<BtchBookg>true</BtchBookg>` on the `SALA` block instructs the bank to post payroll as a single aggregate debit on `camt.053` statements (preserving employee salary confidentiality), while `<BtchBookg>false</BtchBookg>` on `SUPP` blocks preserves itemized vendor reconciliation.

## 3. Runnable Node.js 2026 ISO 20022 SEPA `pain.001.001.09` Engine

```javascript
// node --input-type=module
const SEPA_LEN = {
  AD: 24, AT: 20, BE: 16, BG: 22, CH: 21, CY: 28, CZ: 24, DE: 22, DK: 18, EE: 20, ES: 24, FI: 18,
  FR: 27, GB: 22, GR: 27, HR: 21, HU: 28, IE: 22, IS: 26, IT: 27, LI: 21, LT: 20, LU: 20, LV: 21,
  MC: 27, MT: 31, NL: 18, NO: 15, PL: 28, PT: 25, RO: 24, SE: 24, SI: 19, SK: 24, SM: 27, VA: 22,
};
const MAP = {
  ä: 'ae', ö: 'oe', ü: 'ue', Ä: 'Ae', Ö: 'Oe', Ü: 'Ue', ß: 'ss', é: 'e', è: 'e', ê: 'e', É: 'E',
  á: 'a', à: 'a', â: 'a', å: 'aa', ó: 'o', ô: 'o', ø: 'oe', ú: 'u', ç: 'c', ñ: 'n', ł: 'l', '&': '+',
};

const toNum = (s) => [...s].map((c) => {
  const k = c.charCodeAt(0);
  return k >= 48 && k <= 57 ? c : k >= 65 && k <= 90 ? String(k - 55) : null;
}).join('');

const mod97Chunked = (num) => {
  let rem = 0;
  for (let i = 0; i < num.length; i += 7) rem = Number(`${rem}${num.slice(i, i + 7)}`) % 97;
  return rem;
};

export function validateIban(raw) {
  const clean = raw.replace(/\s+/g, '').toUpperCase();
  const cc = clean.slice(0, 2), exp = SEPA_LEN[cc];
  if (!exp || clean.length !== exp || !/^[A-Z]{2}[0-9]{2}[A-Z0-9]+$/.test(clean)) return { iban: clean, valid: false };
  const num = toNum(clean.slice(4) + clean.slice(0, 4));
  const remBig = Number(BigInt(num) % 97n), remChunk = mod97Chunked(num), remFloat = Number(num) % 97;
  return { iban: clean, len: clean.length, numLen: num.length, remBig, remChunk, remFloat, valid: remBig === 1 && remChunk === 1 };
}

export function validateRf(raw) {
  const clean = raw.replace(/\s+/g, '').toUpperCase();
  if (!/^RF[0-9]{2}[A-Z0-9]{1,21}$/.test(clean)) return { ref: clean, valid: false };
  const rem = Number(BigInt(toNum(clean.slice(4) + clean.slice(0, 4))) % 97n);
  return { ref: clean, rem, valid: rem === 1 };
}

export const sanitizeSepa = (s, max = 70) =>
  [...s].map((c) => MAP[c] ?? c).join('')
    .replace(/[^a-zA-Z0-9/\-?:().,'+ ]/g, ' ')
    .replace(/\/{2,}/g, '/').replace(/^\/+|\/+$/g, '').replace(/\s+/g, ' ').trim().slice(0, max).trim();

export function checkPstlAdr(a) {
  const hasLine = (a.adrLine?.length || 0) > 0, hasCore = /^[A-Z]{2}$/.test(a.ctry || '') && !!a.twnNm;
  const hasStruct = !!(a.strtNm || a.pstCd || a.bldgNb);
  if (hasLine && !hasCore) return 'REJECT_UNSTRUCTURED (BE07/FF01)';
  if (hasLine && hasStruct) return 'REJECT_ILLEGAL_MIX (FF01)';
  if (hasLine && hasCore && a.adrLine.length <= 2) return 'HYBRID_WARN (EPC_HYBRID)';
  return !hasLine && hasCore && a.strtNm && a.pstCd ? 'PASS_STRUCTURED (OK)' : 'REJECT_INCOMPLETE (BE07)';
}

const toCents = (s) => { const [w, f = ''] = String(s).split('.'); return Number(w) * 100 + Number(f.padEnd(2, '0')); };
const fmtCents = (c) => `${Math.floor(c / 100)}.${String(c % 100).padStart(2, '0')}`;

const payments = [
  { id: 'E2E-2026-001', name: 'Müller & Söhne GmbH', iban: 'DE44500105175407324931', amt: '14250.10', rail: 'SEPA', purp: 'SUPP', rf: 'RF09INV20260418', addr: { strtNm: 'Maximilianstrasse', bldgNb: '18', pstCd: '80539', twnNm: 'Muenchen', ctry: 'DE' } },
  { id: 'E2E-2026-002', name: 'Atelier François SARL', iban: 'FR7630006000011234567890189', amt: '8320.20', rail: 'SEPA', purp: 'SUPP', rf: 'RF59202605019942', addr: { strtNm: 'Rue de Rivoli', bldgNb: '94', pstCd: '75001', twnNm: 'Paris', ctry: 'FR' } },
  { id: 'E2E-2026-003', name: 'Helvetia Precision AG', iban: 'CH9300762011623852957', amt: '19450.30', rail: 'INST', purp: 'SUPP', ustrd: 'Urgent CNC tooling release PO-8841', addr: { strtNm: 'Bahnhofstrasse', bldgNb: '42', pstCd: '8001', twnNm: 'Zuerich', ctry: 'CH' } },
  { id: 'E2E-2026-004', name: 'Valletta Marine Ltd', iban: 'MT84MALT011000012345MTLCAST001S', amt: '4125.15', rail: 'INST', purp: 'SUPP', ustrd: 'Port clearance settlement', addr: { strtNm: 'Republic Street', bldgNb: '12', pstCd: 'VLT 1111', twnNm: 'Valletta', ctry: 'MT' } },
  { id: 'E2E-2026-005', name: 'Lukas Weiß', iban: 'NL91ABNA0417164300', amt: '5410.40', rail: 'SEPA', purp: 'SALA', ustrd: 'Payroll May 2026', addr: { strtNm: 'Keizersgracht', bldgNb: '210', pstCd: '1016 DX', twnNm: 'Amsterdam', ctry: 'NL' } },
  { id: 'E2E-2026-006', name: 'Katrin Böhm', iban: 'AT611904300234573201', amt: '4890.55', rail: 'SEPA', purp: 'SALA', ustrd: 'Payroll May 2026', addr: { strtNm: 'Kaerntner Strasse', bldgNb: '7', pstCd: '1010', twnNm: 'Wien', ctry: 'AT' } },
];

const batches = new Map();
let floatSum = 0, grpCents = 0;
for (const p of payments) {
  if (!validateIban(p.iban).valid) throw new Error(`Bad IBAN ${p.iban}`);
  if (checkPstlAdr(p.addr) !== 'PASS_STRUCTURED (OK)') throw new Error(`Bad addr ${p.id}`);
  if (p.rf && !validateRf(p.rf).valid) throw new Error(`Bad RF ${p.rf}`);
  const cents = toCents(p.amt), key = `${p.purp}_${p.rail}`;
  floatSum += Number(p.amt); grpCents += cents;
  if (!batches.has(key)) batches.set(key, { id: `PMT-20260515-${key}`, purp: p.purp, rail: p.rail, btchBookg: p.purp === 'SALA', txs: 0, cents: 0 });
  const b = batches.get(key); b.txs += 1; b.cents += cents;
}
const batchSum = [...batches.values()].reduce((s, b) => s + b.cents, 0);

console.log('IBAN_CHECKS:', ['DE89370400440532013000', 'FR7630006000011234567890189', 'CH9300762011623852957', 'MT84MALT011000012345MTLCAST001S', 'DE89370400440532013001'].map(validateIban));
console.log('RF_CHECKS:', ['RF09INV20260418', 'RF59202605019942', 'RF09INV20260419'].map(validateRf));
console.log('SANITIZE:', sanitizeSepa('Müller & Söhne Präzisions-GmbH // Werk #4'));
console.log('BATCHES:', [...batches.values()].map((b) => ({ ...b, ctrlSum: fmtCents(b.cents) })));
console.log('RECONCILE:', { countries: Object.keys(SEPA_LEN).length, nbOfTxs: payments.length, rawFloat: String(floatSum), ctrlSum: fmtCents(grpCents), varianceCents: grpCents - batchSum });
```

## 4. Verified 2026 SEPA `pain.001.001.09` Checksum, Address & Batch Tie-Out

**ISO 13616 IBAN & ISO 11649 RF MOD-97-10 Verification (IEEE-754 Float Overflow Proof):**

| Identifier / Test Case | Chars (`Num` Digits) | `BigInt % 97n` | Chunked `% 97` | Unsafe `Number % 97` | Verdict |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`DE89370400440532013000`** (Debtor) | `22` (`24`) | **`1`** | **`1`** | **`65` (OVERFLOW)** | **VALID** (Float falsely rejects!) |
| **`FR7630006000011234567890189`** (Paris) | `27` (`29`) | **`1`** | **`1`** | **`85` (OVERFLOW)** | **VALID** (Float falsely rejects!) |
| **`CH9300762011623852957`** (Zürich, Non-EEA) | `21` (`23`) | **`1`** | **`1`** | `1` (Coincidence) | **VALID** (Needs structured `<PstlAdr>`) |
| **`MT84MALT011000012345MTLCAST001S`** (Max Len) | `31` (`45`) | **`1`** | **`1`** | **`41` (OVERFLOW)** | **VALID** (31-char ISO 13616 max) |
| **`DE89370400440532013001`** (1-Digit Typo) | `22` (`24`) | **`28`** | **`28`** | `65` (Same garbage) | **REJECT** (Caught by BigInt/Chunked) |
| **`RF09INV20260418`** / **`RF59202605019942`** | `15` / `16` | **`1`** / **`1`** | **`1`** / **`1`** | — | **VALID** (`<Strd><Cd>SCOR</Cd>`) |
| **`RF09INV20260419`** (1-Digit Typo) | `15` | **`28`** | **`28`** | — | **REJECT** (`NARR`/`FF01` prevented) |

**SEPA Character Transliteration & EPC 2026 `<PstlAdr>` Compliance Matrix:**

| Input Rule / Edge Case | Sanitized / Evaluated Output | Clearing Status |
| :--- | :--- | :--- |
| **`Müller & Söhne Präzisions-GmbH // Werk #4`** | `Mueller + Soehne Praezisions-GmbH / Werk 4` | **PASS** (Umlauts folded, `//` collapsed, `#` stripped) |
| **`François Côté — Café Étoile (Zürich)`** | `Francois Cote Cafe Etoile (Zuerich)` | **PASS** (Diacritics + em-dash stripped to EPC Latin) |
| **`Büßer Straße 14a @ Lager`** | `Buesser Strasse 14a Lager` | **PASS** (`ü -> ue`, `ß -> ss`, `@` removed) |
| **Structured `<PstlAdr>`** (`<StrtNm><BldgNb><PstCd><TwnNm><Ctry>`) | Pure ISO 20022 `pain.001.001.09` block | **PASS_STRUCTURED (`OK`)** |
| **EPC Hybrid** (`<Ctry>` + `<TwnNm>` + `<=2 <AdrLine>`) | Transitional EPC format (no `<StrtNm>`/`<PstCd>`) | **HYBRID_WARN** (Prefer pure structured) |
| **Unstructured (`<AdrLine>` only)** / **Illegal Mixed** | Missing `<Ctry>`+`<TwnNm>` or mixing `<StrtNm>`+`<AdrLine>` | **REJECT (`BE07` / `FF01`)** |

**Multi-Batch `<PmtInf>` Split & Integer-Cent `<GrpHdr>` Reconciliation (`6` Payments across `6` SEPA Countries):**

| `<PmtInfId>` Batch Block | `<CtgyPurp>` | Rail (`<LclInstrm>`) | `<BtchBookg>` | `<NbOfTxs>` | `<CtrlSum>` (EUR) | Remittance & Privacy Behavior |
| :--- | :---: | :---: | :---: | :---: | ---: | :--- |
| **`PMT-20260515-SUPP_SEPA`** | `SUPP` | `SEPA` (Standard) | `false` | `2` | `€22,570.30` | `DE` (`€14,250.10`, `RF09...`) + `FR` (`€8,320.20`, `RF59...`) via `<Strd>` |
| **`PMT-20260515-SUPP_INST`** | `SUPP` | **`INST`** (Instant) | `false` | `2` | `€23,575.45` | `CH` (`€19,450.30`) + `MT` (`€4,125.15`) via `<LclInstrm><Cd>INST</Cd>` |
| **`PMT-20260515-SALA_SEPA`** | **`SALA`** | `SEPA` (Standard) | **`true`** | `2` | `€10,300.95` | `NL` (`€5,410.40`) + `AT` (`€4,890.55`) lump-sum debit on `camt.053` |
| **`<GrpHdr>` Control Total** | — | — | — | **`6`** | **`€56,446.70`** | **Exact `€0.00` Variance** (vs. raw JS float `56446.70000000001`!) |

> *Disclaimer: Technical educational and preparation reference for ISO 20022 SEPA Credit Transfer (`pain.001.001.09`), ISO 13616 IBAN checksums, ISO 11649 RF references, and EPC formatting rules only—not banking, payment-service-provider, legal, audit, or CPA advice. Verify bank-specific XSD implementation guidelines, SEPA Instant transaction caps, Verification of Payee (VoP) requirements, and cut-off times directly with your financial institution before submitting live payment files.*

*Author disclosure: I maintain the browser-local ISO 20022 SEPA XML validator and batch generator [SepaPain001Sheet](https://sepa.hanzilla.co), its zero-dependency MIT open-source Node.js CLI companion [sepa-pain001-iban-xml-cli](https://github.com/hanzili/sepa-pain001-iban-xml-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these 36-country IBAN MOD-97 checks, structured `<PstlAdr>` migrations, ISO 11649 RF validations, `SALA`/`SUPP`/`INST` batch splits, and integer-cent `<CtrlSum>` tie-outs entirely client-side.*
