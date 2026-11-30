---
title: 'Generating Valid QuickBooks .QBO (Web Connect OFX) Files Locally: INTU.BID, Deterministic FITID Deduplication & Balance Checks'
published: true
tags: [typescript, accounting, quickbooks, fintech]
description: 'How to generate QuickBooks-accepted .QBO Web Connect files in TypeScript: INTU.BID institution codes, SGML syntax traps, deterministic SHA-256 FITID deduplication, and integer-cent balance checks.'
---

If you have ever tried to import a generic bank `.ofx` file into QuickBooks Online or QuickBooks Desktop, you have probably met the dreaded **"QuickBooks is currently unable to verify the financial institution information for this download"** error (`OLSU-1013` / `OL-221`).

Although a `.qbo` (Web Connect) file looks almost identical to an OFX 1.02 SGML file, Intuit enforces several undocumented or poorly documented constraints: a recognized `<INTU.BID>` financial institution identifier, strict `<FITID>` deduplication semantics, tight field length caps, and exact message-set routing depending on whether the account is checking/savings or a credit card.

In this article, we will walk through the exact wire format of a valid `.qbo` file and build a production-grade TypeScript generator and validator that runs 100% locally with zero third-party cloud parsers.

## Why Generic OFX Files Get Rejected by QuickBooks

Standard OFX 1.02 uses SGML (not XML), preceded by an RFC-822-style key-value header block separated by a blank line. QuickBooks adds Intuit-specific tags and strict parser expectations on top of the base spec:

| Requirement | Generic OFX 1.02 | QuickBooks `.QBO` Web Connect | Failure Mode if Wrong |
| :--- | :--- | :--- | :--- |
| Header Block | `OFXHEADER:100`, `VERSION:102` | Required verbatim (`ENCODING:USASCII`) | File unreadable / parse error |
| Bank Catalog Tag | Optional `<FI>` | **Mandatory `<INTU.BID>`** inside `<SONRS>` | `OLSU-1013` institution rejected |
| Message Set | `BANKMSGSRSV1` | `BANKMSGSRSV1` (bank) vs `CREDITCARDMSGSRSV1` (card) | Wrong account type dropdown |
| Leaf Closing Tags | Optional in SGML | Unclosed leaf tags (`<NAME>ACME`) are safest | Older QBD parsers choke on stray closing tags |
| `<NAME>` Length | 32 chars | Strictly **<= 32 chars**, SGML-escaped | Truncation or parse abort on `&` |
| `<DTPOSTED>` | `YYYYMMDD` or full ISO | `YYYYMMDD120000` (noon avoids UTC day shift) | Transactions drift by ±1 day |

```text
CSV / Bank Statement Rows
   │
   ▼  Normalize dates (YYYYMMDD120000) & amounts (integer cents)
   ▼  Generate deterministic FITID = YYYYMMDD + SHA256(key)[0..12] + seq
   ▼  Verify OpeningCents + Sum(TrnAmtCents) === ClosingCents
   ▼  Emit OFXHEADER:100 + <SONRS><INTU.BID>...</SONRS> + <STMTTRN> blocks
   │
   ▼  Re-validate output (header, INTU.BID, unique FITIDs, balance)
Valid .QBO Web Connect File
```

### The `<INTU.BID>` Trap

QuickBooks validates `<INTU.BID>` against Intuit's internal `fidir.txt` financial institution directory. If `<INTU.BID>` is missing, QuickBooks rejects the import immediately. Common recognized US bank codes include `2430` (Wells Fargo), `10898` (Chase), and `3000` (a widely accepted generic checking fallback used when exporting from unsupported neo-banks or payment processors like Stripe and Wise).

### The Timezone Date-Shift Bug

Many CSV-to-QBO scripts format `<DTPOSTED>` as `20260315000000` (midnight) or append `[0:GMT]`. When QuickBooks Online imports a midnight UTC timestamp into a US Pacific (`UTC-7`) company file, **every single transaction shifts backward to March 14**, wrecking month-end reconciliations. Formatting posting timestamps at midday (`YYYYMMDD120000`) eliminates cross-timezone date drift across North America and Europe.

## Deterministic `<FITID>` Deduplication (Without Collisions)

QuickBooks uses `<FITID>` (Financial Institution Transaction ID) as a permanent idempotency key per account. Once QuickBooks imports `FITID=abc123`, any future `.qbo` file containing `abc123` will silently skip that row.

Two naive approaches fail in real bookkeeping:
1. **Row-index IDs (`202603-ROW-001`)**: If you re-export an overlapping date range (say March 15–April 15 after importing March 1–March 31), row indices shift and QuickBooks imports **every overlapping transaction twice**.
2. **Pure content hash (`SHA256(date|amount|payee)`)**: If a founder buys two identical `$4.75` coffees at the same cafe on the same day, both rows hash to the exact same `FITID`—and QuickBooks silently drops the second charge!

The clean solution is a **canonical content hash combined with an intra-day occurrence counter**:

```typescript
import { createHash } from 'node:crypto';

export interface NormalizedTxn {
  postedDate: string;   // YYYYMMDD
  amountCents: number;  // signed integer cents (+credit, -debit)
  name: string;
  memo?: string;
  checkNum?: string;
  sourceFitId?: string; // preserve native bank/Stripe ID if present
}

export function assignDeterministicFitIds(txns: NormalizedTxn[]): (NormalizedTxn & { fitId: string })[] {
  // Sort stably by date -> amount -> normalized name so re-exports in different CSV row order
  // still yield identical sequence numbers for duplicate same-day transactions.
  const indexed = txns.map((t, idx) => ({ t, idx }));
  indexed.sort((a, b) =>
    a.t.postedDate.localeCompare(b.t.postedDate) ||
    a.t.amountCents - b.t.amountCents ||
    a.t.name.localeCompare(b.t.name) ||
    a.idx - b.idx
  );

  const seenCounts = new Map<string, number>();
  const usedFitIds = new Set<string>();

  return indexed.map(({ t }) => {
    if (t.sourceFitId) {
      const cleaned = t.sourceFitId.replace(/[^A-Za-z0-9._-]/g, '').slice(0, 32);
      if (cleaned && !usedFitIds.has(cleaned)) {
        usedFitIds.add(cleaned);
        return { ...t, fitId: cleaned };
      }
    }

    const canonicalKey = [
      t.postedDate,
      String(t.amountCents),
      t.name.trim().toUpperCase().replace(/\s+/g, ' '),
      (t.memo ?? '').trim().toUpperCase().replace(/\s+/g, ' '),
    ].join('|');

    const seq = (seenCounts.get(canonicalKey) ?? 0) + 1;
    seenCounts.set(canonicalKey, seq);

    const digest = createHash('sha256').update(canonicalKey).digest('hex').slice(0, 12);
    const fitId = `${t.postedDate}-${digest}-${String(seq).padStart(2, '0')}`;
    usedFitIds.add(fitId);
    return { ...t, fitId };
  });
}
```

Why does this work so well?
- Re-exporting an overlapping 30-day window generates the **exact same `FITID`** for every previously imported transaction, so QuickBooks deduplicates automatically.
- Two identical `$4.75` charges on the same day receive `-01` and `-02` suffixes, so neither is silently dropped.
- Every `FITID` stays well under QuickBooks's 32-character limit and uses only safe ASCII characters.

## Emitting Valid OFX SGML + Integer-Cent Reconciliation

Floating-point addition (`0.1 + 0.2 = 0.30000000000000004`) creates phantom penny mismatches on 500-line monthly bank statements. Keep every dollar amount in **signed integer cents** through generation and balance reconciliation, formatting to decimal strings only at serialization time:

```typescript
export interface QboAccountConfig {
  intuBid: string;       // e.g., "3000" or "2430"
  bankId: string;        // 9-digit routing number (ignored for CREDITCARD)
  accountId: string;
  accountType: 'CHECKING' | 'SAVINGS' | 'CREDITCARD';
  currency?: string;     // default "USD"
  openingCents?: number;
  closingCents?: number;
}

function escapeSgml(input: string, maxLen: number): string {
  return input
    .replace(/[\r\n\t]+/g, ' ')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .trim()
    .slice(0, maxLen);
}

function formatCents(cents: number): string {
  const sign = cents < 0 ? '-' : '';
  const abs = Math.abs(cents);
  return `${sign}${Math.floor(abs / 100)}.${String(abs % 100).padStart(2, '0')}`;
}

export function buildQboDocument(
  rawTxns: NormalizedTxn[],
  cfg: QboAccountConfig
): { qbo: string; netCents: number; reconciled: boolean | null } {
  const txns = assignDeterministicFitIds(rawTxns);
  const netCents = txns.reduce((sum, t) => sum + t.amountCents, 0);

  let reconciled: boolean | null = null;
  if (cfg.openingCents !== undefined && cfg.closingCents !== undefined) {
    reconciled = Math.abs(cfg.openingCents + netCents - cfg.closingCents) === 0;
  }

  const dates = txns.map((t) => t.postedDate).sort();
  const dtStart = dates[0] ?? '20260101';
  const dtEnd = dates[dates.length - 1] ?? dtStart;
  const ledgerCents = cfg.closingCents ?? ((cfg.openingCents ?? 0) + netCents);
  const isCard = cfg.accountType === 'CREDITCARD';

  const trnBlocks = txns
    .map((t) => {
      const trnType = t.checkNum ? 'CHECK' : t.amountCents >= 0 ? 'CREDIT' : 'DEBIT';
      const lines = [
        '<STMTTRN>',
        `<TRNTYPE>${trnType}`,
        `<DTPOSTED>${t.postedDate}120000`,
        `<TRNAMT>${formatCents(t.amountCents)}`,
        `<FITID>${t.fitId}`,
        ...(t.checkNum ? [`<CHECKNUM>${escapeSgml(t.checkNum, 12)}`] : []),
        `<NAME>${escapeSgml(t.name || 'UNKNOWN', 32)}`,
        ...(t.memo ? [`<MEMO>${escapeSgml(t.memo, 255)}`] : []),
        '</STMTTRN>',
      ];
      return lines.join('\n');
    })
    .join('\n');

  const acctBlock = isCard
    ? `<CCACCTFROM>\n<ACCTID>${escapeSgml(cfg.accountId, 22)}\n</CCACCTFROM>`
    : `<BANKACCTFROM>\n<BANKID>${escapeSgml(cfg.bankId, 9)}\n<ACCTID>${escapeSgml(cfg.accountId, 22)}\n<ACCTTYPE>${cfg.accountType}\n</BANKACCTFROM>`;

  const msgSetOpen = isCard ? '<CREDITCARDMSGSRSV1>\n<CCSTMTTRNRS>' : '<BANKMSGSRSV1>\n<STMTTRNRS>';
  const msgSetClose = isCard ? '</CCSTMTTRNRS>\n</CREDITCARDMSGSRSV1>' : '</STMTTRNRS>\n</BANKMSGSRSV1>';
  const rsOpen = isCard ? '<CCSTMTRS>' : '<STMTRS>';
  const rsClose = isCard ? '</CCSTMTRS>' : '</STMTRS>';

  const qbo = [
    'OFXHEADER:100',
    'DATA:OFXSGML',
    'VERSION:102',
    'SECURITY:NONE',
    'ENCODING:USASCII',
    'CHARSET:1252',
    'COMPRESSION:NONE',
    'OLDFILEUID:NONE',
    'NEWFILEUID:NONE',
    '',
    '<OFX>',
    '<SIGNONMSGSRSV1>',
    '<SONRS>',
    '<STATUS><CODE>0<SEVERITY>INFO</STATUS>',
    `<DTSERVER>${dtEnd}120000`,
    '<LANGUAGE>ENG',
    `<INTU.BID>${cfg.intuBid}`,
    '</SONRS>',
    '</SIGNONMSGSRSV1>',
    msgSetOpen,
    '<TRNUID>1001',
    '<STATUS><CODE>0<SEVERITY>INFO</STATUS>',
    rsOpen,
    `<CURDEF>${cfg.currency ?? 'USD'}`,
    acctBlock,
    '<BANKTRANLIST>',
    `<DTSTART>${dtStart}120000`,
    `<DTEND>${dtEnd}120000`,
    trnBlocks,
    '</BANKTRANLIST>',
    '<LEDGERBAL>',
    `<BALAMT>${formatCents(ledgerCents)}`,
    `<DTASOF>${dtEnd}120000`,
    '</LEDGERBAL>',
    rsClose,
    msgSetClose,
    '</OFX>',
    '',
  ].join('\n');

  return { qbo, netCents, reconciled };
}
```

## Pre-Import Validation Checklist

Before handing a `.qbo` file to an accountant, verify four invariants automatically:
1. **Header & Bank ID**: `OFXHEADER:100` and `<INTU.BID>` are present.
2. **Unique `FITID`s**: `uniqueFitIds.size === stmtTrnCount` across every `<STMTTRN>` block.
3. **Date & Amount Grammar**: `<DTPOSTED>` starts with 8 digits (`YYYYMMDD`) and `<TRNAMT>` is a signed decimal with zero commas.
4. **Exact Cent Reconciliation**: `openingCents + sum(trnamtCents) === closingCents`, immediately catching PDF/OCR misreads before they pollute the ledger.

*Author disclosure: I maintain the MIT-licensed CLIs [csv-to-qbo-cli](https://github.com/hanzili/csv-to-qbo-cli) and [qbo-ofx-validator](https://github.com/hanzili/qbo-ofx-validator), plus the browser-local converters [QBOConvert](https://qboconvert.hanzilla.co) (CSV to QBO) and [StatementSheet](https://statements.hanzilla.co) (bank statement PDF to reconciled QBO/Excel/Xero).*
