# Local-First B2B Tools — 35 Zero-Upload Browser Utilities & MIT CLIs

> **35 zero-upload browser-local B2B utilities** paired 1:1 with **35 zero-dependency MIT open-source CLIs** and **18 math-verified technical guides** — built on the principle that sensitive bank statements, IRS 1099/941/1065/Schedule E tax workpapers, ASC 842 leases, ASC 606 revenue schedules, AP invoice ledgers, HIPAA superbills, ASC X12 835 remittances, DMARC/SPF telemetry, startup cap tables, commercial leases, legal discovery exhibits, and factory BOMs should **never be uploaded to a third-party cloud server**.

- **Interactive Web Suite:** **[tools.hanzilla.co](https://tools.hanzilla.co)**
- **GitHub Pages Documentation & Guides Portal:** **[hanzili.github.io/local-first-b2b-tools/](https://hanzili.github.io/local-first-b2b-tools/)**

---

## Why Local-First?

| Concern | Typical Cloud Converter | Hanzilla Local-First Suite |
| :--- | :--- | :--- |
| **File Privacy (HIPAA / NDA / PII / Tax / Legal)** | Uploads PDFs, `.msg` emails, `.835` ERAs, `.xml.gz` DMARC reports, CSVs, JSONL, and HAR traces to remote servers | **100% client-side execution** in the browser or offline CLI |
| **Speed & Batch Size** | Upload/download bottlenecks & server timeouts | Instant local parsing with WebAssembly & pure JS/TS |
| **Auditability** | Opaque server-side processing | Deterministic SHA-256 manifests, `$0.00` tie-outs & open-source MIT companion CLIs |
| **Account Friction** | Mandatory signup wall before testing | Try live in browser with zero signup |

---

## Complete 35-Tool Directory (Browser App + Open-Source MIT CLI)

### Accounting & Tax Close (11 Tools)
| # | Browser App | What It Solves | Open-Source MIT Companion CLI |
|---:|---|---|---|
| 1 | **[StatementSheet](https://statements.hanzilla.co)** | Convert PDF bank statements from 90+ global banks to reconciled Excel, CSV, QBO & Xero locally | [`qbo-ofx-validator`](https://github.com/hanzili/qbo-ofx-validator) |
| 2 | **[BookBridge](https://qboconvert.hanzilla.co)** | CSV/Excel ↔ QuickBooks `.qbo`/`.iif`/`.ofx`, IRS Pub 946 MACRS depreciation, 13-week cash flow & NACHA ACH validation | [`csv-to-qbo-cli`](https://github.com/hanzili/csv-to-qbo-cli) |
| 3 | **[PayOpsSheet](https://payops.hanzilla.co)** | FLSA/CA overtime timesheets, tiered sales commissions, PTO accrual liability, employer payroll burden & severance | [`payroll-ops-cli`](https://github.com/hanzili/payroll-ops-cli) |
| 4 | **[CapSheet](https://capsheet.hanzilla.co)** | Stacked YC Post-Money SAFEs, iterative Series A option pool shuffle, liquidation waterfalls, 83(b)/QSBS tax & SaaS runway | [`yc-safe-captable-cli`](https://github.com/hanzili/yc-safe-captable-cli) |
| 5 | **[Form1099Sheet](https://form1099.hanzilla.co)** | Offline 2026 P.L. 119-21 (`$2,000` threshold) 1099-NEC/MISC vendor classifier, EIN/SSN/ITIN validation, TTIN masking & IRS IRIS Pub. 5717 Rev. 9-2026 CSV batches | [`irs-1099-iris-cli`](https://github.com/hanzili/irs-1099-iris-cli) |
| 6 | **[NexusSheet](https://nexus.hanzilla.co)** | Late-2026 US 51-jurisdiction economic sales tax nexus scanner (Shopify/Stripe/WooCommerce/Amazon CSVs), IL HB 2755 & KY HB 757 deregistration checks & SaaS taxability matrix | [`us-sales-tax-nexus-cli`](https://github.com/hanzili/us-sales-tax-nexus-cli) |
| 7 | **[Form941Sheet](https://form941.hanzilla.co)** | 2026 IRS Form 941-to-W-2/W-3 `$0.00` reconciliation (`$184,500` OASDI cap, `$200K` Addl Medicare, P.L. 119-21 `$7,500` Dep Care) & CA 1.5% FUTA credit reduction (`$147`/CA employee) | [`irs-941-w2-futa-cli`](https://github.com/hanzili/irs-941-w2-futa-cli) |
| 8 | **[ScheduleESheet](https://schedulee.hanzilla.co)** | 2026 IRS Schedule E landlord workpapers, 27.5/39-yr MACRS & P.L. 119-21 100%/20% bonus depreciation, `72.5¢`/`76.0¢` split-year mileage & §199A QBI / §469 PAL limits | [`schedule-e-macrs-cli`](https://github.com/hanzili/schedule-e-macrs-cli) |
| 9 | **[ASC842Sheet](https://asc842.hanzilla.co)** | FASB ASC 842 (Operating & Finance) & IFRS 16 lease liability/ROU amortization, 5-criteria classification, 5-year maturity footnotes & balanced QBO/Xero/NetSuite JEs | [`asc842-ifrs16-lease-cli`](https://github.com/hanzili/asc842-ifrs16-lease-cli) |
| 10 | **[K1PartnerSheet](https://k1sheet.hanzilla.co)** | 2026 IRS Form 1065 / Schedule K-1 Item L Tax Basis Capital tie-outs, IRC §705 Outside Basis, 4-tier loss limits (§704(d)/§465/§469/2026 §461(l) `$256K`/`$512K` EBL) & Box 20 Code Z/AJ | [`partnership-k1-basis-cli`](https://github.com/hanzili/partnership-k1-basis-cli) |
| 11 | **[RevRecSheet](https://revrec.hanzilla.co)** | ASC 606 & IFRS 15 SaaS deferred revenue waterfalls, Contract Assets, RPO/cRPO disclosures, Step-4 SSP allocation, ASC 340-40 commissions & balanced QBO/Xero/NetSuite JEs | [`asc606-revrec-waterfall-cli`](https://github.com/hanzili/asc606-revrec-waterfall-cli) |

### Audit & Forensics (3 Tools)
| # | Browser App | What It Solves | Open-Source MIT Companion CLI |
|---:|---|---|---|
| 12 | **[ThreeWayAP](https://apmatch.hanzilla.co)** | Offline AP 3-Way Match (PO/GRN/Invoice), 3-pass exact & fuzzy duplicate invoice detection, Split-PO threshold evasion & Benford's Law Chi-Square / Nigrini MAD forensics | [`ap-3way-match-benford-cli`](https://github.com/hanzili/ap-3way-match-benford-cli) |
| 13 | **[COICheck](https://coicheck.hanzilla.co)** | ACORD 25 subcontractor COI 4-policy compliance auditing, ISO `CG 20 10`/`20 37`/`24 04`/`20 01` endorsement draw gates, NCCI Workers' Comp audit exposure & RFC 5545 `.ics` renewal alerts | [`acord25-coi-tracker-cli`](https://github.com/hanzili/acord25-coi-tracker-cli) |
| 14 | **[ProbateSheet](https://probate.hanzilla.co)** | Double-entry fiduciary estate accounting (Schedules A–F with `$0.00` variance check), 50-state statutory probate fees & per stirpes distribution splits | [`probate-accounting-cli`](https://github.com/hanzili/probate-accounting-cli) |

### Trade & Supply Chain (8 Tools)
| # | Browser App | What It Solves | Open-Source MIT Companion CLI |
|---:|---|---|---|
| 15 | **[TariffSheet](https://tariff.hanzilla.co)** | FY 2027 US CBP MPF (`$34.58–$670.86` at `0.3464%`) & `0.125%` Ocean HMF, 5-layer Section 301/232/Reciprocal duty stacking, FTA exemptions, BOM landed cost & reshoring break-even FOB | [`cbp-tariff-mpf-cli`](https://github.com/hanzili/cbp-tariff-mpf-cli) |
| 16 | **[ExportDocs](https://exportdocs.hanzilla.co)** | 6-in-1 international trade docs (PO, Proforma, Commercial Invoice, Packing List, BOL, Certificate of Origin) + Incoterms 2020 & CIF customs calculator | [`trade-customs-calc`](https://github.com/hanzili/trade-customs-calc) |
| 17 | **[FreightPack](https://pallet.hanzilla.co)** | Isometric 3D palletization (`Ti×Hi`), 20ft/40ft container loading, pallet weight distribution & 18-tier NMFC LTL freight class calculator | [`pallet-nmfc-calc`](https://github.com/hanzili/pallet-nmfc-calc) |
| 18 | **[TechPackSheet](https://techpack.hanzilla.co)** | Interactive flat-sketch callout canvas, multi-level BOM FOB rollups, graded POM specs, ANSI/ASQ Z1.4 AQL 2.5 QC & bilingual EN/CN factory Excel | [`bom-landed-cost-cli`](https://github.com/hanzili/bom-landed-cost-cli) |
| 19 | **[LabelBatch](https://labelbatch.hanzilla.co)** | Bulk CSV Code128/FNSKU/GS1-128 Avery & 4×6 thermal PDFs, batch QR/vCard & pure-JS offline Zebra ZPL II viewer | [`zpl-barcode-cli`](https://github.com/hanzili/zpl-barcode-cli) |
| 20 | **[MarginRadar](https://sellerfee.hanzilla.co)** | 2026 seller fee calculator across 20+ marketplaces (eBay, TikTok Shop, Etsy, FBA, Whatnot, StockX, Depop) + 5,000-SKU bulk repricer | [`marketplace-fee-cli`](https://github.com/hanzili/marketplace-fee-cli) |
| 21 | **[AdMarginSheet](https://admargin.hanzilla.co)** | DTC CPM, Break-Even ROAS & CPM×CVR heatmap, Blended MER, CM1/CM2/CM3 contribution P&L & Meta/Google/TikTok CSV ad grader | [`dtc-ad-margin-cli`](https://github.com/hanzili/dtc-ad-margin-cli) |
| 22 | **[IFTASheet](https://ifta.hanzilla.co)** | 4Q 2026 IFTA quarterly fuel tax calculator (58 US/Canada jurisdictions, KY/IN/VA surcharges, FX), ELD & fuel-card CSV auditor & net-of-tax fuel-stop optimizer | [`ifta-fuel-tax-cli`](https://github.com/hanzili/ifta-fuel-tax-cli) |

### Real Estate & Construction (6 Tools)
| # | Browser App | What It Solves | Open-Source MIT Companion CLI |
|---:|---|---|---|
| 23 | **[RentRollSheet](https://rentroll.hanzilla.co)** | Clean multifamily & commercial rent rolls with live Occupancy, GPR, NOI, Cap Rate, DSCR & lender-ready formula Excel/PDF exports | [`rentroll-noi-calc`](https://github.com/hanzili/rentroll-noi-calc) |
| 24 | **[DealSheet](https://dealcalc.hanzilla.co)** | Mortgage recast, seller financing/balloon notes, BRRRR/flip, commercial DSCR stress tests, hard money & 1031 exchange underwriting | [`re-deal-underwriter-cli`](https://github.com/hanzili/re-deal-underwriter-cli) |
| 25 | **[LeaseAbstract](https://camlease.hanzilla.co)** | Commercial lease abstract studio, 95% occupancy gross-up CAM reconciliation, controllable caps, 10-year NNN vs. Gross NPV & prorated rent | [`cre-cam-reconciler-cli`](https://github.com/hanzili/cre-cam-reconciler-cli) |
| 26 | **[BuildPay](https://payapp.hanzilla.co)** | AIA-style G702/G703 construction progress pay applications, retainage tracking, next-draw rollover & 20-state lien waivers | [`aia-g702-calc`](https://github.com/hanzili/aia-g702-calc) |
| 27 | **[BidTakeoff](https://bidtakeoff.hanzilla.co)** | CSI MasterFormat construction estimates, concrete/drywall/roofing/lumber material takeoffs & 3-bid subcontractor leveling | [`construction-takeoff-cli`](https://github.com/hanzili/construction-takeoff-cli) |
| 28 | **[ScopeCraft](https://sowcraft.hanzilla.co)** | Executive SOW, RFP response, MSA, Retainer, Change Order & SOP builder exporting white-label PDF & editable Word `.docx` | [`sow-docx-generator-cli`](https://github.com/hanzili/sow-docx-generator-cli) |

### Legal, Medical & DevOps Privacy (7 Tools)
| # | Browser App | What It Solves | Open-Source MIT Companion CLI |
|---:|---|---|---|
| 29 | **[MailToPDF](https://mailpdf.hanzilla.co)** | Convert Outlook `.msg`, `.eml` & `.mbox` files into Bates-numbered court exhibit PDF binders + SHA-256 audit index | [`eml-bates-pdf`](https://github.com/hanzili/eml-bates-pdf) |
| 30 | **[RedactLocal](https://redact.hanzilla.co)** | True 180-DPI pixel-burn PDF PII redaction (no reversible black boxes), XMP metadata scrubbing & batch Bates stamping | [`pdf-pii-bates-cli`](https://github.com/hanzili/pdf-pii-bates-cli) |
| 31 | **[SuperbillLocal](https://superbill.hanzilla.co)** | Zero-PHI out-of-network Superbills & No Surprises Act Good Faith Estimates (GFE) PDFs with NPI/CPT/ICD-10 validation (no BAA needed) | [`superbill-npi-cli`](https://github.com/hanzili/superbill-npi-cli) |
| 32 | **[EDISheet](https://edisheet.hanzilla.co)** | Zero-PHI ASC X12 835 Healthcare ERA remittance parser, `$0.00` BPR check reconciliation, CARC/RARC denial analytics & HIPAA Safe Harbor de-identification | [`x12-835-era-cli`](https://github.com/hanzili/x12-835-era-cli) |
| 33 | **[HARLens](https://harlens.hanzilla.co)** | Inspect HTTP `.har` traces offline, auto-redact JWTs/cookies/API keys, export sanitized cURL & CSV | [`har-sanitizer`](https://github.com/hanzili/har-sanitizer) |
| 34 | **[JSONSheet](https://jsonsheet.hanzilla.co)** | Flatten nested JSONL/NDJSON/JSON to RFC-4180 CSV & Excel locally with PII redaction/SHA-256 hashing and PostgreSQL/BigQuery/Snowflake DDL inference | [`jsonl-flatten-pii-cli`](https://github.com/hanzili/jsonl-flatten-pii-cli) |
| 35 | **[DMARCLens](https://dmarc.hanzilla.co)** | Offline DMARC RUA `.xml`/`.gz` report analyzer, RFC 7208 SPF 10-DNS-lookup tree auditor & CIDR flattener, and DMARC/MTA-STS/TLS-RPT/BIMI DNS generator | [`dmarc-rua-spf-cli`](https://github.com/hanzili/dmarc-rua-spf-cli) |

---

## Technical Engineering & Compliance Guides (18 Math-Verified Specs)

Read formatted HTML versions on **[hanzili.github.io/local-first-b2b-tools/#guides](https://hanzili.github.io/local-first-b2b-tools/#guides)** or view the raw Markdown specs below:

- [01 — Why "Black Box" PDF Redaction Fails Discovery Audits: 180-DPI Canvas Rasterization & Metadata Inspection](./guides/01-pdf-pixel-burn-redaction-browser.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/01-pdf-pixel-burn-redaction-browser/))
- [02 — Generating Valid QuickBooks `.QBO` (Web Connect OFX) Files Locally: `INTU.BID`, Deterministic `FITID` & Balance Checks](./guides/02-qbo-ofx-sgml-deterministic-fitid.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/02-qbo-ofx-sgml-deterministic-fitid/))
- [03 — Solving Stacked YC Post-Money SAFEs & the Series A Option Pool Shuffle in Pure TypeScript](./guides/03-yc-post-money-safe-option-pool-shuffle.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/03-yc-post-money-safe-option-pool-shuffle/))
- [04 — Parsing Healthcare ANSI X12 835 ERA Remittances & CARC/RARC Denial Codes in Browser RAM (Zero PHI)](./guides/04-zero-phi-x12-835-era-parser-browser.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/04-zero-phi-x12-835-era-parser-browser/))
- [05 — Implementing Commercial Lease 95% CAM Gross-Up Reconciliation & AIA G702/G703 Retainage Math](./guides/05-cre-cam-95-gross-up-aia-g702-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/05-cre-cam-95-gross-up-aia-g702-math/))
- [06 — 2026 IRS 1099-NEC/MISC `$2,000` Threshold (P.L. 119-21), Box 1a–1d & IRIS Pub. 5717 250-Record CSV Validation Spec](./guides/06-2026-irs-1099-2000-threshold-iris-csv-spec.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/06-2026-irs-1099-2000-threshold-iris-csv-spec/))
- [07 — Late-2026 US Economic Nexus Engineering: Illinois HB 2755 & Kentucky HB 757 200-Transaction Repeals, Marketplace Facilitators & NY/CT AND-Rules](./guides/07-2026-us-sales-tax-nexus-il-ky-200-tx-repeal-engine.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/07-2026-us-sales-tax-nexus-il-ky-200-tx-repeal-engine/))
- [08 — 4Q 2026 IFTA Fuel Tax Math: Fleet MPG, KY/IN/VA Non-Offsettable Surcharges, and Net-of-Tax Diesel Pump Optimization](./guides/08-4q-2026-ifta-fuel-tax-surcharges-diesel-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/08-4q-2026-ifta-fuel-tax-surcharges-diesel-math/))
- [09 — Zero-PHI ANSI X12 835 ERA Remittance Parsing: BPR `$0.00` Balance Reconciliation, CARC/RARC Denial Grouping & HIPAA Safe Harbor De-Identification](./guides/09-zero-phi-x12-835-era-parser-carc-rarc-hipaa.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/09-zero-phi-x12-835-era-parser-carc-rarc-hipaa/))
- [10 — Post-Money YC SAFE Stacking & Iterative Option Pool Shuffle Math: Exact Fixed-Point Formulas & Worked Series A Cap Table](./guides/10-yc-post-money-safe-iterative-option-pool-shuffle-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/10-yc-post-money-safe-iterative-option-pool-shuffle-math/))
- [11 — 2026 IRS Form 941-to-W-2/W-3 Reconciliation & California 1.5% FUTA Credit Reduction (`$184,500` OASDI, `$147/CA Employee`)](./guides/11-2026-irs-form-941-w2-reconciliation-california-futa.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/11-2026-irs-form-941-w2-reconciliation-california-futa/))
- [12 — 2026 IRS Schedule E Landlord Tax Math: 27.5-Yr MACRS, P.L. 119-21 100% Bonus Depreciation & `72.5¢`/`76.0¢` Split-Year Mileage](./guides/12-2026-schedule-e-macrs-100-bonus-depreciation-split-mileage.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/12-2026-schedule-e-macrs-100-bonus-depreciation-split-mileage/))
- [13 — Automating ACORD 25 Subcontractor COI Audits: ISO `CG 20 10`/`20 37`/`24 04` Checks, Pay-Hold Gates & NCCI Workers' Comp Penalty Math](./guides/13-acord-25-coi-compliance-iso-endorsements-wc-audit-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/13-acord-25-coi-compliance-iso-endorsements-wc-audit-math/))
- [14 — FY 2027 US Import Duty & Landed Cost Engineering: CBP MPF (`$34.58–$670.86`), `0.125%` HMF, Section 301 Stacking & China-vs-USMCA Break-Even Math](./guides/14-fy2027-cbp-mpf-hmf-section-301-landed-cost-tariff-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/14-fy2027-cbp-mpf-hmf-section-301-landed-cost-tariff-math/))
- [15 — Implementing a Zero-Drift ASC 842 & IFRS 16 Lease Liability & ROU Asset Amortization Engine in JavaScript](./guides/15-asc842-ifrs16-lease-rou-amortization-schedule-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/15-asc842-ifrs16-lease-rou-amortization-schedule-math/))
- [16 — Building a Zero-Upload AP 3-Way Match, Fuzzy Duplicate & Benford's Law Audit Engine in Node.js](./guides/16-ap-three-way-match-duplicate-invoice-benfords-law-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/16-ap-three-way-match-duplicate-invoice-benfords-law-math/))
- [17 — Modeling 2026 IRS Form 1065 Schedule K-1 Item L Tax Capital, IRC §705 Outside Basis & 4-Tier Loss Limitation Ordering](./guides/17-2026-form-1065-k1-item-l-tax-capital-705-basis-461l-math.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/17-2026-form-1065-k1-item-l-tax-capital-705-basis-461l-math/))
- [18 — Parsing Gzipped DMARC RUA XML Reports & Fixing RFC 7208 SPF 10-DNS-Lookup PermError Limits Locally](./guides/18-dmarc-rua-xml-parser-rfc7208-spf-10-lookup-flattening.md) ([HTML](https://hanzili.github.io/local-first-b2b-tools/guides/18-dmarc-rua-xml-parser-rfc7208-spf-10-lookup-flattening/))

---

## Rebuilding the Static Documentation Site (`docs/`)

The GitHub Pages site at **[hanzili.github.io/local-first-b2b-tools/](https://hanzili.github.io/local-first-b2b-tools/)** is generated deterministically with zero external dependencies from `data/catalog.json` and `guides/*.md`:

```bash
python3 scripts/build_docs.py
```

---

## License

All companion CLIs and documentation in this index are released under the **MIT License**. Contributions, bug reports, and edge-case test fixtures are welcome in each individual repository.
