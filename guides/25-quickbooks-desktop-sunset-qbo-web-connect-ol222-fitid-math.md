---
title: 'Fixing QuickBooks Web Connect OL-222 & OL-221 Errors: Engineering a Zero-Duplicate .QBO / OFX SGML Generator in JavaScript'
published: true
tags: [nodejs, quickbooks, accounting, fintech]
description: 'Engineering spec for diagnosing QuickBooks Web Connect OL-222/OL-221 import failures and building a local zero-duplicate .QBO (OFX 1.02 SGML) generator in Node.js: INTU.BID catalog checks, SGML leaf escaping & tag stripping, credit-card sign inversion, and SHA-256 deterministic FITID deduplication.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/25-quickbooks-desktop-sunset-qbo-web-connect-ol222-fitid-math.md'
---

As Intuit sunsets older **QuickBooks Desktop (QBD)** direct feeds and banks drop Web Connect exports, bookkeepers converting CSV or PDF statements into `.qbo` files hit **`OL-222`** (*"QuickBooks could not read the file"*) and **`OL-221` / `OLSU-1013`** (*"Unable to verify financial institution"*). Five deterministic wire-format defects trigger both errors: invalid **`<INTU.BID>`** codes absent from QuickBooks' `fidir.txt` directory; unescaped `&`, UTF-8 bytes (`—`, smart quotes, BOM), or closing leaf tags choking the **OFX 1.02 SGML** parser; wrapping credit-card `<CCSTMTRS>` inside `<BANKMSGSRSV1>`; failing to invert credit-card CSV charge signs (`+$145.00` charge vs. OFX `-145.00`); and random UUID `<FITID>`s duplicating overlapping monthly exports. Compiling `.qbo` files locally keeps bank data off cloud converters with **`0` duplicates** and **`$0.00`** balance drift.

## 1. Anatomy of `OL-222` / `OL-221` & OFX 1.02 SGML Rules

QuickBooks Web Connect requires **OFX 1.02 SGML** preceded by a 9-line header block (`OFXHEADER:100`, `DATA:OFXSGML`, `VERSION:102`, `ENCODING:USASCII`, `CHARSET:1252`) and a blank `CRLF` separator:

```text
QuickBooks .QBO (OFX 1.02 SGML) Pipeline
 ├─ 1. Bytes & SGML:  Strip BOM + NFKD fold non-ASCII -> USASCII; unclosed leaves (<NAME>ACME)
 │                    Escape & < >; clamp NAME<=32 / MEMO<=255 before emitting
 ├─ 2. BID & Schema:  Valid <INTU.BID> (3000 Bank / 2430 Chase / 10898 Amex)
 │                    Bank -> <BANKMSGSRSV1><STMTRS> | Card -> <CREDITCARDMSGSRSV1><CCSTMTRS>
 ├─ 3. Sign & Tie:    Invert Card CSV (+) charges to OFX (-) DEBIT; stamp YYYYMMDD120000 (noon)
 │                    Assert integer-cent Opening + Σ(TRNAMT) === <LEDGERBAL><BALAMT> ($0.00)
 └─ 4. SHA-256 FITID: H(acctId | YYYY-MM-DD | cents | normPayee | #occIndex)[0..24]
```

- **`OL-222` Triggers:** Legacy QBD SGML tokenizers fail on non-USASCII bytes (`0x80–0xFF`, e.g., UTF-8 `—` em-dash), bare `&` (`AT&T`), and XML closing leaf tags (`<NAME>ACME</NAME>`). Always fold to ASCII, escape `& < >`, and omit leaf closing tags.
- **`OL-221` / `OLSU-1013` Triggers:** QuickBooks validates `<INTU.BID>` in `<SONRS>` against `fidir.txt` and enforces strict envelope matching (`<CREDITCARDMSGSRSV1>` for `<CCSTMTRS>`).
- **Sign Inversion & Noon Timestamps:** Card portals typically export charges as positive (`+145.00`) and refunds negative (`-89.25`), whereas OFX `<CCSTMTRS>` requires charges negative (`DEBIT`) and refunds positive (`CREDIT`). Stamping `YYYYMMDD120000` prevents UTC timezone shifts across month-end.

## 2. Occurrence-Indexed SHA-256 `<FITID>` Deduplication

QuickBooks deduplicates imports by `(Account, <FITID>)`. Random UUIDs duplicate every overlapping row, while a plain hash of `(date, amount, payee)` silently drops a legitimate second `$5.75` coffee purchased the same day. Tracking an occurrence counter $k \in \{1, 2, \dots\}$ per sorted key solves both:

$$\text{FITID}_i = \text{UPPER}\!\Big(\text{SHA256}\!\big(\text{acctId} \parallel d_i \parallel c_i \parallel \text{norm}(p_i) \parallel \texttt{\#}k_i\big)_{[0:24]}\Big)$$

Same-day identical charges get `#1` and `#2` (distinct IDs), while overlapping statement ranges reproduce identical `24`-char `<FITID>`s and skip `100%` of already-posted entries.

## 3. Runnable Node.js `OL-222`/`OL-221` Validator & Zero-Duplicate `.QBO` Engine

```javascript
// node --input-type=module
import { createHash } from 'node:crypto';

const BIDS = new Map([['3000','Wells/Bank'], ['2430','Chase/Stripe'], ['10898','Amex'], ['73012','CapOne']]);

export function diagnoseQbo(raw) {
  const e = [];
  if (!/^OFXHEADER:100\r?\nDATA:OFXSGML\r?\nVERSION:102/m.test(raw)) e.push('OL-222: Bad OFX 1.02 header');
  if (/[^\x09\x0A\x0D\x20-\x7E]/.test(raw)) e.push('OL-222: Non-USASCII byte (em-dash/BOM)');
  const bid = raw.match(/<INTU\.BID>(\d+)/)?.[1];
  if (!bid || !BIDS.has(bid)) e.push(`OL-221: Unknown <INTU.BID>${bid ?? 'MISSING'}`);
  if (/<(?:NAME|MEMO)>[^<\n]*&(?!(?:amp|lt|gt|quot|apos);)/i.test(raw)) e.push('OL-222: Raw "&" in leaf');
  if (/<CCSTMTRS>/.test(raw) && !/<CREDITCARDMSGSRSV1>/.test(raw)) e.push('OL-221: Wrong CC envelope');
  if (/<(?:TRNAMT|NAME|FITID|DTPOSTED)>[^<\n]+<\/(?:TRNAMT|NAME|FITID|DTPOSTED)>/i.test(raw)) e.push('OL-222: Closing leaf tag');
  return e;
}

const clean = (s, n) => s.normalize('NFKD').replace(/[^\x20-\x7E]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

export function buildQbo({ acctId, bid, acctType, openC, rows, inv = false }) {
  if (!BIDS.has(bid)) throw new Error(`Bad BID ${bid}`);
  const occ = new Map(); let sumC = 0;
  const txns = rows.map((r) => {
    const c = inv ? -r.c : r.c; sumC += c;
    const key = `${acctId}|${r.d}|${c}|${r.p.toUpperCase().replace(/[^A-Z0-9]/g, '')}`;
    const idx = (occ.get(key) || 0) + 1; occ.set(key, idx);
    const fitid = createHash('sha256').update(`${key}|#${idx}`).digest('hex').slice(0, 24).toUpperCase();
    const tp = c < 0 ? 'DEBIT' : 'CREDIT', dt = `${r.d.replace(/-/g, '')}120000`, name = clean(r.p, 32), memo = clean(r.p, 255);
    return { fitid, dt, c, tp, name, sgml: `<STMTTRN>\r\n<TRNTYPE>${tp}\r\n<DTPOSTED>${dt}\r\n<TRNAMT>${(c / 100).toFixed(2)}\r\n<FITID>${fitid}\r\n<NAME>${name}\r\n<MEMO>${memo}\r\n</STMTTRN>` };
  });
  const cc = acctType === 'CREDITCARD', closeC = openC + sumC;
  const hdr = 'OFXHEADER:100\r\nDATA:OFXSGML\r\nVERSION:102\r\nSECURITY:NONE\r\nENCODING:USASCII\r\nCHARSET:1252\r\nCOMPRESSION:NONE\r\nOLDFILEUID:NONE\r\nNEWFILEUID:NONE\r\n\r\n';
  const oW = cc ? `<CREDITCARDMSGSRSV1><CCSTMTTRNRS><TRNUID>1\r\n<STATUS><CODE>0\r\n<SEVERITY>INFO\r\n</STATUS><CCSTMTRS><CURDEF>USD\r\n<CCACCTFROM><ACCTID>${acctId}\r\n</CCACCTFROM>` : `<BANKMSGSRSV1><STMTTRNRS><TRNUID>1\r\n<STATUS><CODE>0\r\n<SEVERITY>INFO\r\n</STATUS><STMTRS><CURDEF>USD\r\n<BANKACCTFROM><BANKID>021000021\r\n<ACCTID>${acctId}\r\n<ACCTTYPE>CHECKING\r\n</BANKACCTFROM>`;
  const cW = cc ? '</CCSTMTRS></CCSTMTTRNRS></CREDITCARDMSGSRSV1>' : '</STMTRS></STMTTRNRS></BANKMSGSRSV1>';
  const qbo = `${hdr}<OFX>\r\n<SIGNONMSGSRSV1><SONRS><STATUS><CODE>0\r\n<SEVERITY>INFO\r\n</STATUS><DTSERVER>20261116120000\r\n<LANGUAGE>ENG\r\n<INTU.BID>${bid}\r\n</SONRS></SIGNONMSGSRSV1>\r\n${oW}\r\n<BANKTRANLIST>\r\n${txns.map((t) => t.sgml).join('\r\n')}\r\n</BANKTRANLIST>\r\n<LEDGERBAL><BALAMT>${(closeC / 100).toFixed(2)}\r\n<DTASOF>20261116120000\r\n</LEDGERBAL>${cW}\r\n</OFX>`;
  return { qbo, txns, openC, sumC, closeC };
}

const broken = 'OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\n<OFX><SONRS><INTU.BID>999999</SONRS><BANKMSGSRSV1><CCSTMTRS><NAME>AT&T — Fiber</NAME></CCSTMTRS></BANKMSGSRSV1></OFX>';
const bA = [{ d:'2026-10-28', p:'AT&T — Fiber Internet', c:14500 }, { d:'2026-11-02', p:'STARBUCKS #4192', c:575 }, { d:'2026-11-02', p:'STARBUCKS #4192', c:575 }, { d:'2026-11-04', p:'AWS CLOUD SERVICES', c:42050 }];
const bB = [{ d:'2026-11-02', p:'STARBUCKS #4192', c:575 }, { d:'2026-11-02', p:'STARBUCKS #4192', c:575 }, { d:'2026-11-04', p:'AWS CLOUD SERVICES', c:42050 }, { d:'2026-11-09', p:'HOME DEPOT #0614 (REFUND)', c:-8925 }, { d:'2026-11-12', p:'FEDEX OFFICE & PRINT', c:6400 }];
const qA = buildQbo({ acctId:'371449635311004', bid:'10898', acctType:'CREDITCARD', openC:-100000, rows:bA, inv:true });
const qB = buildQbo({ acctId:'371449635311004', bid:'10898', acctType:'CREDITCARD', openC:-114500, rows:bB, inv:true });
const seen = new Set(qA.txns.map((t) => t.fitid)), add = qB.txns.filter((t) => !seen.has(t.fitid));
console.log('BROKEN:', diagnoseQbo(broken));
console.log('VALID:', diagnoseQbo(qA.qbo).length, diagnoseQbo(qB.qbo).length);
console.log('A:', qA.txns.map((t) => [t.dt, t.c, t.tp, t.fitid, t.name]));
console.log('B:', qB.txns.map((t) => [t.dt, t.c, t.tp, t.fitid, seen.has(t.fitid), t.name]));
console.log('TIE:', { aClose: qA.closeC/100, bClose: qB.closeC/100, skip: bB.length - add.length, post: add.length, ledger: (qA.closeC + add.reduce((s, t) => s + t.c, 0))/100, drift: (qA.closeC + add.reduce((s, t) => s + t.c, 0)) - qB.closeC });
```

## 4. Verified `OL-222`/`OL-221` Audit & Overlapping Card Reconciliation

**Broken Export Audit (`5` Faults Caught Locally):** Non-USASCII UTF-8 em-dash (`—`), unknown `<INTU.BID>999999`, bare `&` in `<NAME>`, `<CCSTMTRS>` inside `<BANKMSGSRSV1>`, and closing leaf tag `</NAME>`. Both generated `.qbo` batches return **`0` errors**.

**Overlapping Amex Card Exports (`INTU.BID=10898`, `inv=true`):**

| Batch | `<DTPOSTED>` | Raw CSV | `<TRNAMT>` / Type | Sanitized `<NAME>` | SHA-256 `<FITID>` | QuickBooks Action |
| :---: | :---: | ---: | ---: | :--- | :--- | :--- |
| **A** | `20261028120000` | `+$145.00` | `-$145.00` (`DEBIT`) | `AT&amp;T Fiber Internet` | `250128F5077E9073827B56CB` | **Post** (`#1`) |
| **A** | `20261102120000` | `+$5.75` | `-$5.75` (`DEBIT`) | `STARBUCKS #4192` | `4CFAA2F241B3B5521EAC793E` | **Post** (`#1`) |
| **A** | `20261102120000` | `+$5.75` | `-$5.75` (`DEBIT`) | `STARBUCKS #4192` | `42A3FEE617FAF5446C2E1CE4` | **Post** (`#2`) |
| **A** | `20261104120000` | `+$420.50` | `-$420.50` (`DEBIT`) | `AWS CLOUD SERVICES` | `537A1349C6E98A1D79569E95` | **Post** (`#1`) |
| **B** | `20261102`–`1104` | `3` rows | `-$432.00` | Overlap (`#1`,`#2`,`AWS`) | Identical `3` `<FITID>`s | **Skip (`3` dups)** |
| **B** | `20261109120000` | `-$89.25` | **`+$89.25`** (`CREDIT`) | `HOME DEPOT #0614 (REFUND)` | `045FDA168B9B86B03DAD699B` | **Post** (refund) |
| **B** | `20261112120000` | `+$64.00` | `-$64.00` (`DEBIT`) | `FEDEX OFFICE &amp; PRINT` | `362F7C40022FFA6A1CB2A39F` | **Post** (charge) |

- **Running-Balance Proof:** Batch A (`-$1,000.00` open + `-$577.00` net = **`-$1,577.00`**) + Batch B net-new (`+$89.25 - $64.00 = +$25.25`) = **`-$1,551.75`**, matching Batch B `<LEDGERBAL>` (`-$1,145.00 - $406.75 = -$1,551.75`) with **`$0.00` drift** and **`0` duplicates**. For bank PDF statements, running local PDF table extraction with running-balance checks before `.qbo` compilation catches dropped rows prior to import.

> *Disclaimer: Technical QuickBooks Web Connect (`.qbo` / OFX 1.02 SGML) format engineering reference only—not affiliated with or endorsed by Intuit Inc., and not accounting or audit advice. Back up your QuickBooks company file and reconcile ending balances against official bank statements after import.*

*Author disclosure: I maintain the zero-dependency MIT CLI [csv-to-qbo-cli](https://github.com/hanzili/csv-to-qbo-cli) and browser-local accounting tools [BookBridge](https://qboconvert.hanzilla.co) (CSV-to-QBO Web Connect & validator) and [StatementSheet](https://statements.hanzilla.co) (local PDF bank statement to CSV/Excel/QBO extractor) running these pipelines client-side.*
