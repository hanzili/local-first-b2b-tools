---
title: 'Why "Black Box" PDF Redaction Fails Discovery Audits: Implementing 180-DPI Canvas Rasterization & Metadata Inspection in TypeScript'
published: true
tags: [typescript, pdf, security, legaltech]
description: 'Drawing black rectangles over a PDF leaves underlying text, XMP metadata, and incremental revisions intact. Here is how to build true 180-DPI pixel-burn redaction and verification in TypeScript.'
---

Every few months, a high-profile court filing makes the news because someone "redacted" a PDF by drawing opaque black rectangles over sensitive paragraphs. Within minutes, a journalist presses `Ctrl+A`, `Ctrl+C`, and pastes the secret text straight into Notepad.

This is not a freak edge case. In legal e-discovery, HIPAA medical record disclosures, and M&A data rooms, **overlay redaction is the default failure mode** of preview tools, basic PDF editors, and naive `pdf-lib` scripts. Calling `page.drawRectangle({ color: rgb(0, 0, 0) })` simply appends a vector fill instruction to the page's content stream. It never deletes a single byte of the underlying text glyphs, accessibility tags, or document metadata.

In this deep dive, we will look at why PDF overlays leak data at the binary level, how to validate PII candidates beyond noisy regexes, and how to implement **true 180-DPI canvas pixel-burn redaction** and post-redaction auditing in pure TypeScript—entirely inside browser RAM or local Node.js with zero server uploads.

## Anatomy of a Failed "Black Box" PDF Redaction

A PDF is not a flat image. It is an object graph composed of cross-referenced streams, dictionaries, and incremental append logs. When you draw a black box on top of an SSN using an annotation or a vector rectangle, at least five hidden leak vectors survive intact:

```text
[ Unredacted PDF Object Graph ]
 ├── Page Content Stream: BT /F1 11 Tf (SSN: 123-45-6789) Tj ET
 │                        0 0 0 rg 72 640 110 14 re f   <-- Black box painted AFTER text!
 ├── /Annots Array:       FreeText / Highlight / Square annotations with /Contents strings
 ├── /StructTreeRoot:     Tagged PDF accessibility tree holding /ActualText copies
 ├── /Info & /Metadata:   Author, Creator, Title, XMP edit history, original filename
 └── Incremental Saves:   Prior revision before %%EOF still recoverable in raw bytes
```

Even tools attempting *content-stream rewriting* (excising specific `Tj`/`TJ` operators inside a rectangle) routinely break on kerning arrays (`[(123) -15 (-45-) 10 (6789)] TJ`), custom `ToUnicode` CMaps, nested Form XObjects (`/XObject /Form`), and scanned JPEG pages.

That is why discovery standards rely on **destructive rasterization ("pixel burn")**: render each page to a bitmap, burn solid black pixels directly over sensitive coordinates, and construct a brand-new PDF container from the flattened image bytes. Original text operators, annotations, accessibility trees, and incremental revisions cease to exist.

## Step 1: High-Precision PII Detection (Beyond Naive Regex)

Before burning pixels, combine structural regexes with deterministic checksums so reviewers aren't buried in false positives like 9-digit invoice numbers:

```typescript
const VALID_EIN_PREFIXES = new Set([
  '01','02','03','04','05','06','10','11','12','13','14','15','16',
  '20','21','22','23','24','25','26','27','30','31','32','33','34',
  '35','36','37','38','39','40','41','42','43','44','45','46','47',
  '48','50','51','52','53','54','55','56','57','58','59','60','61',
  '62','63','64','65','66','67','68','71','72','73','74','75','76',
  '77','80','81','82','83','84','85','86','87','88','90','91','92',
  '93','94','95','98','99',
]);

export function isValidSSN(raw: string): boolean {
  const d = raw.replace(/\D/g, '');
  if (d.length !== 9) return false;
  const area = Number(d.slice(0, 3)), group = Number(d.slice(3, 5)), serial = Number(d.slice(5, 9));
  if (area === 0 || area === 666 || area >= 900 || group === 0 || serial === 0) return false;
  return d !== '123456789' && d !== '987654321';
}

export function passesLuhn(raw: string): boolean {
  const d = raw.replace(/\D/g, '');
  if (d.length < 13 || d.length > 19 || /^(\d)\1+$/.test(d)) return false;
  let sum = 0, dbl = false;
  for (let i = d.length - 1; i >= 0; i--) {
    let n = d.charCodeAt(i) - 48;
    if (dbl && (n *= 2) > 9) n -= 9;
    sum += n;
    dbl = !dbl;
  }
  return sum % 10 === 0;
}

export function isValidEIN(raw: string): boolean {
  const m = raw.trim().match(/^(\d{2})-(\d{7})$/);
  return Boolean(m && VALID_EIN_PREFIXES.has(m[1]));
}
```

When extracting text from `pdfjs-dist` (`page.getTextContent()`), merge adjacent `TextItem` chunks on the same baseline (`|y1 - y2| < 2pt`) so split tokens like `123` + `-45-6789` resolve to a single bounding box.

## Step 2: 180-DPI Canvas Pixel-Burn Rasterization

PDF coordinates use **points** (72 DPI, origin bottom-left); HTML Canvas uses **pixels** (origin top-left). Why **180 DPI** (`scale = 2.5`)? Compare trade-offs on US Letter (`612 × 792 pt`):

| Raster DPI | Scale | Canvas Pixels | Visual Quality | Typical JPEG / Page |
| :--- | :--- | :--- | :--- | :--- |
| 96 DPI | `1.33x` | `816 × 1056` | Blurry 8pt footnotes | ~90 KB |
| **180 DPI** | **`2.50x`** | **`1530 × 1980`** | **Crisp legal print & OCR-ready** | **~220 KB** |
| 300 DPI | `4.17x` | `2550 × 3300` | 4x browser RAM pressure | ~680 KB |

```typescript
import { PDFDocument, rgb, StandardFonts } from 'pdf-lib';
import type { PDFDocumentProxy } from 'pdfjs-dist';

export interface RedactionBox {
  pageIndex: number;
  x: number; y: number; width: number; height: number; // PDF points (bottom-left)
  label?: string;
}

export async function burnRedactionsToCleanPdf(
  pdfJsDoc: PDFDocumentProxy,
  boxes: RedactionBox[],
  options: { dpi?: number; batesPrefix?: string; batesStart?: number } = {}
): Promise<Uint8Array> {
  const scale = (options.dpi ?? 180) / 72;
  const cleanPdf = await PDFDocument.create();
  const helvetica = await cleanPdf.embedFont(StandardFonts.HelveticaBold);

  // Wipe standard Info metadata fields
  cleanPdf.setTitle(''); cleanPdf.setAuthor(''); cleanPdf.setSubject('');
  cleanPdf.setKeywords([]); cleanPdf.setProducer(''); cleanPdf.setCreator('');

  for (let i = 0; i < pdfJsDoc.numPages; i++) {
    const page = await pdfJsDoc.getPage(i + 1);
    const baseVp = page.getViewport({ scale: 1.0 });
    const renderVp = page.getViewport({ scale });

    const canvas = document.createElement('canvas');
    canvas.width = Math.round(renderVp.width);
    canvas.height = Math.round(renderVp.height);
    const ctx = canvas.getContext('2d', { alpha: false })!;

    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    await page.render({ canvasContext: ctx, viewport: renderVp }).promise;

    const pad = 2 * scale;
    for (const box of boxes.filter((b) => b.pageIndex === i)) {
      const pxX = box.x * scale - pad;
      const pxY = (baseVp.height - (box.y + box.height)) * scale - pad;
      const pxW = box.width * scale + pad * 2;
      const pxH = box.height * scale + pad * 2;
      ctx.fillStyle = '#000000';
      ctx.fillRect(pxX, pxY, pxW, pxH);
      if (box.label) {
        ctx.fillStyle = '#ffffff';
        ctx.font = `bold ${Math.max(10, Math.min(18, pxH * 0.45))}px sans-serif`;
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(box.label, pxX + pxW / 2, pxY + pxH / 2, pxW - 6);
      }
    }

    const blob = await new Promise<Blob>((res, rej) =>
      canvas.toBlob((b) => (b ? res(b) : rej(new Error('Encode failed'))), 'image/jpeg', 0.9)
    );
    const img = await cleanPdf.embedJpg(new Uint8Array(await blob.arrayBuffer()));
    const outPage = cleanPdf.addPage([baseVp.width, baseVp.height]);
    outPage.drawImage(img, { x: 0, y: 0, width: baseVp.width, height: baseVp.height });

    if (options.batesPrefix) {
      const stamp = `${options.batesPrefix}${String((options.batesStart ?? 1) + i).padStart(6, '0')}`;
      outPage.drawText(stamp, { x: baseVp.width - 135, y: 18, size: 9, font: helvetica, color: rgb(0.1, 0.1, 0.1) });
    }
    canvas.width = 0; canvas.height = 0; // Release GPU backing store immediately
  }
  return cleanPdf.save({ useObjectStreams: false });
}
```

Notice the `canvas.width = 0; canvas.height = 0;` cleanup at the end of each loop iteration. Without explicitly releasing the backing store, Chromium and WebKit retain multi-megabyte GPU textures across pages, causing out-of-memory crashes on 150-page exhibits.

## Step 3: Post-Redaction Binary & Metadata Verification

Never ship a redacted PDF without an automated verification pass. Even on a freshly generated PDF, run a lightweight binary audit before releasing the file:

```typescript
export interface PdfAuditReport {
  hasExtractablePii: boolean;
  hasXmpMetadata: boolean;
  hasAnnotations: boolean;
  eofRevisionCount: number;
  passed: boolean;
}

export function auditRedactedPdfBytes(
  pdfBytes: Uint8Array,
  forbiddenTokens: string[]
): PdfAuditReport {
  const latin1 = new TextDecoder('latin1').decode(pdfBytes);
  const eofRevisionCount = (latin1.match(/%%EOF/g) ?? []).length;
  const hasXmpMetadata = /\/Type\s*\/Metadata|x:xmpmeta/i.test(latin1);
  const hasAnnotations = /\/Annots\s*\[/.test(latin1);
  const hasExtractablePii = forbiddenTokens.some(
    (tok) => tok.length >= 4 && latin1.includes(tok)
  );

  return {
    hasExtractablePii,
    hasXmpMetadata,
    hasAnnotations,
    eofRevisionCount,
    passed: !hasExtractablePii && !hasXmpMetadata && !hasAnnotations && eofRevisionCount === 1,
  };
}
```

A clean pixel-burned output yields `eofRevisionCount === 1`, `hasXmpMetadata === false`, `hasAnnotations === false`, and zero matches for redacted strings in raw bytes or `pdfjs-dist` text extraction.

## Key Takeaways

1. **Skip vector overlays**: black boxes over text streams fail `Ctrl+A` and discovery audits.
2. **Validate candidates**: SSA rules, Luhn mod-10, and IRS EIN prefixes cut false positives.
3. **Burn at 180 DPI & rebuild**: flattening eliminates `TJ` splits, annotations, XMP history, and prior `%%EOF` revisions.
4. **Audit raw bytes**: assert zero leaked tokens, zero metadata streams, and one `%%EOF` trailer.

*Author disclosure: I maintain the open-source MIT CLI [pdf-pii-bates-cli](https://github.com/hanzili/pdf-pii-bates-cli) for local PII scanning, PDF metadata inspection, and Bates manifests, along with [RedactSheet](https://redact.hanzilla.co), a browser-local 180-DPI pixel-burn PDF redaction tool.*
