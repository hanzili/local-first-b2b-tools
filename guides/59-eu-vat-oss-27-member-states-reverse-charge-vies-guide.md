---
title: 'Engineering a 2026 EU VAT OSS, 27-Member-State Rate & B2B Reverse Charge (Art. 196) Engine in JavaScript: €10,000 Threshold, VIES & EC Sales List Math'
published: true
tags: [nodejs, accounting, tax, eu]
description: 'Deterministic 2026 EU VAT One-Stop Shop (OSS) & B2B Reverse Charge (Art. 196) engine in JavaScript: all 27 Member State standard & reduced rates (incl. Estonia 24%, Finland 25.5%, Slovakia 23%, Romania 21%), €10,000 cross-border B2C threshold cliff (Art. 59c), tax-inclusive VAT extraction (Gross * r / (1 + r)), VIES prefix validation (Greece EL vs GR), EC Sales List (ESL) tie-out, quarterly Union OSS return summary, and balanced €0.00 GL clearing journal entries.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/59-eu-vat-oss-27-member-states-reverse-charge-vies-guide.md'
---

**Cross-border EU SaaS and e-commerce VAT spreadsheets** fail European Union One-Stop Shop (`Union OSS`) audits, national tax office reconciliations, and VIES/EC Sales List cross-checks across five recurring engineering bugs: computing VAT from tax-inclusive B2C checkout prices via **`Gross * r`** instead of **`Gross * r / (1 + r)`**—overstating quarterly VAT liability by **`+€9,141.50`** on `€255,350.00` of EU consumer receipts; shipping stale 2023/2024 EU rate tables that miss **Finland's `25.5%`** (effective Sep 1, 2024), **Slovakia's `23%`** (Jan 1, 2025), **Estonia's `24%`** (Jul 1, 2025), and **Romania's `21%`** (Aug 1, 2025)—creating **`-€1,405.94`** in silent out-of-pocket under-remittance per `€98,700.00` of sales; mismeasuring the **`€10,000.00` EU-wide B2C distance-selling/TBE threshold (`Art. 59c`)** by counting B2B reverse-charge invoices inside the threshold or assuming destination VAT starts next year instead of **immediately on the crossing invoice**; applying **`0%` B2B Reverse Charge (`Art. 196`)** to customers who fail real-time **VIES VAT-ID validation** (or hardcoding `GR` instead of Greece's statutory VIES prefix **`EL`**); and attempting to **deduct domestic input VAT on the quarterly Union OSS return** (which is legally prohibited—input VAT can only be reclaimed on the domestic VAT return or via an EU 8th Directive refund claim). Running EU VAT OSS engines locally keeps customer billing ledgers, VAT IDs, and country-level revenue splits private.

## 1. All 27 EU Member States (2026 Rates), `€10,000` Union OSS Threshold & Tax-Inclusive Extraction

Under the **EU VAT Directive (`2006/112/EC`)**, an EU-established SaaS or e-commerce seller (e.g., an Irish company whose **Member State of Identification (`MSID`)** is Ireland at `23%`) may apply its home-country VAT rate to cross-border EU B2C sales only while its **annual EU-wide cross-border B2C net (VAT-exclusive) turnover**—combining TBE (telecommunications, broadcasting, and electronically supplied services) and intra-EU distance sales of goods—remains **`<= €10,000.00`** in both the current and preceding calendar year (`Art. 59c`). The instant a B2C order pushes cumulative cross-border net B2C sales above `€10,000.00`, **destination-country VAT (`Member State of Consumption`, `MSCON`)** applies **on that exact crossing transaction**.

```text
2026 EU-27 Standard & Reduced VAT Rate Schedule (Directive 2006/112/EC)
  Lowest / Highest      : LU = 17% (8%)  |  HU = 27% (5%, 18%)  [Unweighted EU-27 Avg: 21.9%]
  Recent Rate Hikes (!) : FI = 25.5% (Sep 2024; red 10%/13.5% Jan 2026) | EE = 24% (Jul 2025; red 9%/13%)
                          SK = 23%   (Jan 2025; red 5%/19%)             | RO = 21% (Aug 2025; red 11%)
                          LT = 21%   (red 5%/12% Jan 2026)
  Core OSS Markets (8)  : DE = 19% (7%)  | FR = 20% (5.5%/10%) | ES = 21% (10%) | IT = 22% (5%/10%)
                          NL = 21% (9%)  | PL = 23% (5%/8%)    | SE = 25% (6%/12%) | HU = 27% (5%/18%)
  Remaining 14 States   : AT = 20% | BE = 21% | BG = 20% | HR = 25% | CY = 19% | CZ = 21% | DK = 25%
                          GR (VIES: EL!) = 24% | IE = 23% | LV = 21% | MT = 18% | PT = 23% | SI = 22%

Tax-Inclusive B2C Checkout VAT Extraction & Art. 59c Threshold Formulas
  CORRECT Extraction    : Net = round2(Gross / (1 + r))
                          VAT = round2(Gross - Net)   // Identical to Gross * r / (1 + r), €0.00 drift!
  WRONG Naive Formula   : VAT_Bug = round2(Gross * r) // Overstates VAT by Gross * r^2 / (1 + r)!

  Art. 59c €10,000 Annual Cross-Border B2C Threshold:
    ThresholdBase       = sum(CrossBorder_EU_B2C_Net_Excl_VAT)  // EXCLUDES domestic & B2B Art. 196!
    If ThresholdBase > €10,000.00 -> Destination MSCON rate applies IMMEDIATELY on crossing invoice!
```

- **Tax-Inclusive Extraction Bug (`+€9,141.50` Overpayment):** Consumer checkout pages in Europe display **VAT-inclusive gross prices** (e.g., `€59,500.00` gross German SaaS receipts at `19%`). Dividing by `1.19` yields **`€50,000.00` net** and **`€9,500.00` VAT**. Applying the naive `€59,500.00 * 19%` formula computes `€11,305.00`—overstating German VAT by **`+€1,805.00`** alone, and overstating total Q3 OSS VAT across 8 Member States by **`+€9,141.50`** (`€52,491.50` vs. **`€43,350.00`**)!
- **2025/2026 EU Standard Rate-Hike Trap (`-€1,405.94` Out-of-Pocket Shortfall):** Because B2C prices are fixed tax-inclusive at checkout, failing to update `FI` (`24% -> 25.5%`), `EE` (`22% -> 24%`), `SK` (`20% -> 23%`), and `RO` (`19% -> 21%`) forces the seller to absorb the rate gap out of gross margin upon audit: across `€25,100` (`FI`), `€24,800` (`EE`), `€24,600` (`SK`), and `€24,200` (`RO`), stale tables under-remit **`€241.94 + €327.87 + €500.00 + €336.13 = €1,405.94`**, plus national late-payment interest.
- **Immediate Crossing Invoice Rule (`Art. 59c`):** Suppose our Irish seller (`IE` `23%`) invoices `€4,200.00` B2C into `DE` (`INV-101`), `€4,400.00` B2C into `FR` (`INV-102`, cumulative B2C = `€8,600.00`), and `€18,000.00` B2B Reverse Charge into `NL` (`INV-103`). Because B2B reverse-charge supplies are **excluded** from the `€10,000` test, cumulative B2C remains `€8,600.00` (`IE` origin rate still holds). When `INV-104` bills `€2,400.00` B2C into `ES`, cumulative cross-border B2C jumps to **`€11,000.00 > €10,000.00`**, triggering **Spanish `21%` destination VAT immediately on `INV-104`** and requiring Union OSS registration (or local registrations) going forward.

```text
2026 EU VAT OSS, VIES Reverse Charge & EC Sales List Compliance Pipeline
 ├─ 1. Customer Class:  Validate buyer VAT ID via VIES (map GR -> EL!) -> Valid B2B vs Fallback B2C
 ├─ 2. Regime Router:   B2B Valid -> 0% Art. 196 RC + EC Sales List | Domestic -> Home VAT3 Return
 ├─ 3. OSS Extraction:  Cross-border B2C > €10K -> Extract Net & VAT by MSCON (Std vs Reduced tier)
 └─ 4. File & Clear:    Emit Quarterly Union OSS + Domestic VAT3 (Input VAT here!) -> €0.00 GL JE
```

## 2. B2B Reverse Charge (`Art. 196`), VIES Prefix Traps (`EL` vs. `GR`), EC Sales List & Non-Deductible OSS Input VAT

- **B2B Reverse Charge (`Art. 44` & `Art. 196`, Directive `2006/112/EC`):** For cross-border intra-EU B2B services (such as SaaS, cloud hosting, and consulting), the place of supply shifts to the **customer's Member State of establishment (`Art. 44`)**, and the liability to account for VAT shifts to the business buyer under the **Reverse Charge mechanism (`Art. 196`)**. The supplier issues a **`0%` VAT invoice** bearing (a) the supplier's VAT ID, (b) the buyer's **VIES-validated VAT ID**, and (c) the mandatory statutory legend `"Reverse charge — Art. 196 EU VAT Directive"`, then reports the net invoice value on its periodic **EC Sales List (`ESL` / Recapitulative Statement)**.
- **Strict VIES Verification & Greece `EL` Prefix Bug:**

```text
B2B Reverse Charge (Art. 196) & Quarterly Filing Segregation Rules
  Valid VIES B2B Invoice  : Output VAT = €0.00 | Report Net on EC Sales List (ESL) under buyer VAT ID
  Greece ISO vs VIES Rule : Country ISO-2 = 'GR' | Statutory EU VAT / VIES Prefix = 'EL' (9 digits)!
  Invalid / Missing VIES  : ZERO-RATING DISALLOWED! Treat as B2C -> Charge MSCON VAT & report on OSS!

  Three Separate Returns (NEVER Co-Mingle!):
    1. Quarterly Union OSS Return (Due end of month after quarter: Apr 30 / Jul 31 / Oct 31 / Jan 31):
         -> Cross-border EU B2C supplies ONLY (grouped by MSCON + Standard/Reduced rate)
         -> Input VAT deduction = STRICTLY €0.00 (Not permitted on OSS!)
    2. Domestic VAT Return (e.g. Irish VAT3):
         -> Domestic B2C & B2B sales + ALL Domestic Input VAT deductions
    3. EC Sales List (ESL / VIES Statement):
         -> Cross-border EU B2B Art. 196 services & Art. 138 goods by customer VAT ID (Net value only)
```

- **Why Unverified B2B Customers Trigger Immediate OSS Liability:** In our worked Q3 ledger, four EU business clients pass VIES validation (`DE298765432` `€62,000.00`, `FR44812345678` `€41,500.00`, **`EL094123456`** Greece `€24,000.00`, and `PL5213001234` `€17,500.00`), tying out to an exact **`€145,000.00` EC Sales List (`ESL`)**. However, a fifth buyer (`Unverified Milan Srl`, `IT00000000000`, `€10,000.00` net) **fails VIES lookup**. If the seller zero-rates that invoice anyway, Italian tax authorities can assess the seller directly for **`€2,200.00`** (`22%`) plus penalties. Re-routing the unverified invoice into the Q3 Union OSS return (`+€10,000.00` net, `+€2,200.00` Italian VAT, `€12,200.00` gross) eliminates audit exposure completely.
- **Zero Input VAT on OSS vs. Domestic Return Recovery:** Our Irish seller paid **`€6,450.00`** in deductible Irish input VAT on servers, legal fees, and office rent. Deducting `€6,450.00` against the `€45,550.00` Union OSS return is **illegal** and rejected by every EU Member State portal. Instead, the seller remits the full **`€45,550.00`** via the Union OSS return to Irish Revenue (`MSID`, which distributes each country's share automatically) and offsets the `€6,450.00` input VAT exclusively against its **`€9,200.00`** domestic Irish output VAT (`€40,000.00 * 23%`) on its domestic **`VAT3` return**, paying **`€2,750.00`** net domestic VAT—for **`€48,300.00`** combined cash outflow.

## 3. Runnable Node.js 2026 EU-27 VAT OSS, VIES & EC Sales List Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const eur = (n) => `${n < 0 ? '-' : ''}€${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n, d = 1) => `${(n * 100).toFixed(d)}%`;

// 1. All 27 EU Member States (2026 Standard & Reduced Rates; VIES Prefix incl. Greece EL!)
export const EU_27_RATES = {
  AT: { name: 'Austria',     vies: 'AT', std: 0.20,  red: [0.10, 0.13] },
  BE: { name: 'Belgium',     vies: 'BE', std: 0.21,  red: [0.06, 0.12] },
  BG: { name: 'Bulgaria',    vies: 'BG', std: 0.20,  red: [0.09] },
  HR: { name: 'Croatia',     vies: 'HR', std: 0.25,  red: [0.05, 0.13] },
  CY: { name: 'Cyprus',      vies: 'CY', std: 0.19,  red: [0.05, 0.09] },
  CZ: { name: 'Czechia',     vies: 'CZ', std: 0.21,  red: [0.12] },
  DK: { name: 'Denmark',     vies: 'DK', std: 0.25,  red: [] },
  EE: { name: 'Estonia',     vies: 'EE', std: 0.24,  red: [0.09, 0.13] },  // 22% -> 24% Jul 1, 2025
  FI: { name: 'Finland',     vies: 'FI', std: 0.255, red: [0.10, 0.135] }, // 24% -> 25.5% Sep 1, 2024
  FR: { name: 'France',      vies: 'FR', std: 0.20,  red: [0.055, 0.10] },
  DE: { name: 'Germany',     vies: 'DE', std: 0.19,  red: [0.07] },
  GR: { name: 'Greece',      vies: 'EL', std: 0.24,  red: [0.06, 0.13] },  // VIES uses EL, not GR!
  HU: { name: 'Hungary',     vies: 'HU', std: 0.27,  red: [0.05, 0.18] },  // Highest EU standard rate
  IE: { name: 'Ireland',     vies: 'IE', std: 0.23,  red: [0.09, 0.135] },
  IT: { name: 'Italy',       vies: 'IT', std: 0.22,  red: [0.05, 0.10] },
  LV: { name: 'Latvia',      vies: 'LV', std: 0.21,  red: [0.05, 0.12] },
  LT: { name: 'Lithuania',   vies: 'LT', std: 0.21,  red: [0.05, 0.12] },  // 9% -> 12% Jan 1, 2026
  LU: { name: 'Luxembourg',  vies: 'LU', std: 0.17,  red: [0.08] },        // Lowest EU standard rate
  MT: { name: 'Malta',       vies: 'MT', std: 0.18,  red: [0.05, 0.07] },
  NL: { name: 'Netherlands', vies: 'NL', std: 0.21,  red: [0.09] },
  PL: { name: 'Poland',      vies: 'PL', std: 0.23,  red: [0.05, 0.08] },
  PT: { name: 'Portugal',    vies: 'PT', std: 0.23,  red: [0.06, 0.13] },
  RO: { name: 'Romania',     vies: 'RO', std: 0.21,  red: [0.11] },        // 19% -> 21% Aug 1, 2025
  SK: { name: 'Slovakia',    vies: 'SK', std: 0.23,  red: [0.05, 0.19] },  // 20% -> 23% Jan 1, 2025
  SI: { name: 'Slovenia',    vies: 'SI', std: 0.22,  red: [0.05, 0.095] },
  ES: { name: 'Spain',       vies: 'ES', std: 0.21,  red: [0.10] },
  SE: { name: 'Sweden',      vies: 'SE', std: 0.25,  red: [0.06, 0.12] },
};

// 2. Exact Tax-Inclusive VAT Extraction vs. Naive Gross * r Bug
export function extractVat(gross, rate) {
  const net = r2(gross / (1 + rate));
  const vat = r2(gross - net); // Exact Gross * r / (1 + r) with €0.00 rounding drift
  const naiveBugVat = r2(gross * rate);
  return { gross: r2(gross), net, vat, naiveBugVat, overstatement: r2(naiveBugVat - vat) };
}

// 3. Art. 59c €10,000 Cross-Border B2C Threshold Evaluator (Excludes B2B Reverse Charge!)
export function evalOssThreshold(txns, msid = 'IE') {
  let cumB2cNet = 0;
  return txns.map((t) => {
    if (t.type === 'B2B_RC') {
      return { ...t, cumB2cNet, regime: 'EXCLUDED_B2B_ART196 (0% RC + ESL)' };
    }
    cumB2cNet = r2(cumB2cNet + t.net);
    const crossed = cumB2cNet > 10000;
    const rate = crossed ? EU_27_RATES[t.mscon].std : EU_27_RATES[msid].std;
    return { ...t, cumB2cNet, regime: crossed ? `OSS_DESTINATION_${t.mscon} (${pct(rate, 0)})` : `ORIGIN_${msid} (${pct(rate, 0)})` };
  });
}

// 4. Quarterly Union OSS Return + B2B Reverse Charge ESL + Domestic VAT3 Engine
export function runEuVatQuarter({ ossB2cLines, b2bInvoices, domNet, domRate = 0.23, domInputVat }) {
  let ossGross = 0, ossNet = 0, ossVat = 0, naiveVat = 0;
  const ossRows = ossB2cLines.map((l) => {
    const ex = extractVat(l.gross, l.rate);
    ossGross = r2(ossGross + ex.gross);
    ossNet = r2(ossNet + ex.net);
    ossVat = r2(ossVat + ex.vat);
    naiveVat = r2(naiveVat + ex.naiveBugVat);
    return { ...l, ...ex };
  });

  let eslTotal = 0, fallbackOssNet = 0, fallbackOssVat = 0;
  const b2bRows = b2bInvoices.map((b) => {
    const prefixOk = b.vatId.startsWith(EU_27_RATES[b.ms].vies);
    const qualifiedRc = b.viesValid && prefixOk;
    if (qualifiedRc) {
      eslTotal = r2(eslTotal + b.net);
      return { ...b, status: 'ART_196_RC_0%_ESL', vat: 0 };
    }
    const rate = EU_27_RATES[b.ms].std;
    const vat = r2(b.net * rate);
    fallbackOssNet = r2(fallbackOssNet + b.net);
    fallbackOssVat = r2(fallbackOssVat + vat);
    return { ...b, status: `FAILED_VIES_FALLBACK_OSS_${b.ms}`, vat };
  });

  const finalOssNet = r2(ossNet + fallbackOssNet);
  const finalOssVat = r2(ossVat + fallbackOssVat);
  const finalOssGross = r2(ossGross + fallbackOssNet + fallbackOssVat);
  const domOutVat = r2(domNet * domRate);
  const domNetPayable = r2(domOutVat - domInputVat);

  const glLines = [
    { acct: 'DR Output VAT Control — Union OSS (8 MSCON + Failed VIES IT)', dr: finalOssVat, cr: 0 },
    { acct: 'DR Output VAT Control — Domestic IE VAT3 (23%)',               dr: domOutVat, cr: 0 },
    { acct: 'CR Input VAT Recoverable Control — Domestic IE VAT3 Only',     dr: 0, cr: domInputVat },
    { acct: 'CR Union OSS VAT Payable — Irish Revenue (MSID Remittance)',   dr: 0, cr: finalOssVat },
    { acct: 'CR Domestic VAT3 Payable — Irish Revenue',                     dr: 0, cr: domNetPayable },
  ];
  const dr = r2(glLines.reduce((s, x) => s + x.dr, 0));
  const cr = r2(glLines.reduce((s, x) => s + x.cr, 0));

  return {
    ossRows, b2bRows, ossNet, ossVat, naiveOverstatement: r2(naiveVat - ossVat),
    eslTotal, fallbackOssNet, fallbackOssVat, finalOssNet, finalOssVat, finalOssGross,
    domOutVat, domInputVat, domNetPayable, totalCashRemit: r2(finalOssVat + domNetPayable),
    glCheck: { dr, cr, variance: r2(dr - cr) },
  };
}

// Execute worked Q3 2026 Irish MSID example across DE, FR, ES, IT, NL, PL, SE, HU
const thresholdLog = evalOssThreshold([
  { id: 'INV-101', mscon: 'DE', type: 'B2C',    net: 4200 },
  { id: 'INV-102', mscon: 'FR', type: 'B2C',    net: 4400 },
  { id: 'INV-103', mscon: 'NL', type: 'B2B_RC', net: 18000 },
  { id: 'INV-104', mscon: 'ES', type: 'B2C',    net: 2400 },
]);

const q3 = runEuVatQuarter({
  ossB2cLines: [
    { mscon: 'DE', tier: 'Standard (19%)', rate: 0.19, gross: 59500.00 },
    { mscon: 'DE', tier: 'Reduced (7%)',   rate: 0.07, gross: 10700.00 },
    { mscon: 'FR', tier: 'Standard (20%)', rate: 0.20, gross: 48000.00 },
    { mscon: 'ES', tier: 'Standard (21%)', rate: 0.21, gross: 36300.00 },
    { mscon: 'IT', tier: 'Standard (22%)', rate: 0.22, gross: 30500.00 },
    { mscon: 'NL', tier: 'Standard (21%)', rate: 0.21, gross: 24200.00 },
    { mscon: 'PL', tier: 'Standard (23%)', rate: 0.23, gross: 18450.00 },
    { mscon: 'SE', tier: 'Standard (25%)', rate: 0.25, gross: 15000.00 },
    { mscon: 'HU', tier: 'Standard (27%)', rate: 0.27, gross: 12700.00 },
  ],
  b2bInvoices: [
    { buyer: 'Munich Cloud GmbH',    vatId: 'DE298765432',   ms: 'DE', viesValid: true,  net: 62000.00 },
    { buyer: 'Atelier Lyon SAS',     vatId: 'FR44812345678', ms: 'FR', viesValid: true,  net: 41500.00 },
    { buyer: 'Aegean Digital AE',    vatId: 'EL094123456',   ms: 'GR', viesValid: true,  net: 24000.00 },
    { buyer: 'Warsaw Retail Sp.',    vatId: 'PL5213001234',  ms: 'PL', viesValid: true,  net: 17500.00 },
    { buyer: 'Unverified Milan Srl', vatId: 'IT00000000000', ms: 'IT', viesValid: false, net: 10000.00 },
  ],
  domNet: 40000.00,
  domInputVat: 6450.00,
});

// 2025/2026 Rate-Hike Under-Remittance Audit Check (FI 25.5%, EE 24%, SK 23%, RO 21%)
const hikeAudit = [
  { ms: 'FI', oldR: 0.24, newR: 0.255, gross: 25100 },
  { ms: 'EE', oldR: 0.22, newR: 0.24,  gross: 24800 },
  { ms: 'SK', oldR: 0.20, newR: 0.23,  gross: 24600 },
  { ms: 'RO', oldR: 0.19, newR: 0.21,  gross: 24200 },
].map((h) => {
  const oldVat = extractVat(h.gross, h.oldR).vat;
  const newVat = extractVat(h.gross, h.newR).vat;
  return { ms: h.ms, shortfall: r2(newVat - oldVat) };
});

console.log('EU_STATES:', Object.keys(EU_27_RATES).length);
console.log('THRESHOLD_CROSS:', thresholdLog.map((x) => `${x.id}:${eur(x.cumB2cNet)}->${x.regime}`));
console.log('Q3_SUMMARY:', {
  ossBaseNet: eur(q3.ossNet), ossBaseVat: eur(q3.ossVat), naiveBugOverpay: eur(q3.naiveOverstatement),
  finalOssNet: eur(q3.finalOssNet), finalOssVat: eur(q3.finalOssVat),
  eslTotal: eur(q3.eslTotal), domVat3Payable: eur(q3.domNetPayable), totalCash: eur(q3.totalCashRemit),
  glProof: { dr: eur(q3.glCheck.dr), cr: eur(q3.glCheck.cr), variance: eur(q3.glCheck.variance) },
  rateHikeShortfall: eur(r2(hikeAudit.reduce((s, x) => s + x.shortfall, 0))),
});
```

## 4. Verified 2026 Quarterly Union OSS Return, EC Sales List & `€0.00` GL Clearing Tie-Out

**Quarterly Union OSS Return Breakdown (`MSID: Ireland` -> `8 Member States of Consumption`, Tax-Inclusive B2C Extraction):**

| Member State (`MSCON`) | Rate Tier | Tax-Inclusive Gross | **Extracted Net (`Gross / (1+r)`)** | **Exact OSS VAT Due** | Naive `Gross * r` Bug | **Overpayment Prevented** |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **Germany (`DE`)** | Standard `19%` | `€59,500.00` | **`€50,000.00`** | **`€9,500.00`** | `€11,305.00` | `+€1,805.00` |
| **Germany (`DE`)** | Reduced `7%` (E-Books) | `€10,700.00` | **`€10,000.00`** | **`€700.00`** | `€749.00` | `+€49.00` |
| **France (`FR`)** | Standard `20%` | `€48,000.00` | **`€40,000.00`** | **`€8,000.00`** | `€9,600.00` | `+€1,600.00` |
| **Spain (`ES`)** | Standard `21%` | `€36,300.00` | **`€30,000.00`** | **`€6,300.00`** | `€7,623.00` | `+€1,323.00` |
| **Italy (`IT`)** | Standard `22%` | `€30,500.00` | **`€25,000.00`** | **`€5,500.00`** | `€6,710.00` | `+€1,210.00` |
| **Netherlands (`NL`)** | Standard `21%` | `€24,200.00` | **`€20,000.00`** | **`€4,200.00`** | `€5,082.00` | `+€882.00` |
| **Poland (`PL`)** | Standard `23%` | `€18,450.00` | **`€15,000.00`** | **`€3,450.00`** | `€4,243.50` | `+€793.50` |
| **Sweden (`SE`)** | Standard `25%` | `€15,000.00` | **`€12,000.00`** | **`€3,000.00`** | `€3,750.00` | `+€750.00` |
| **Hungary (`HU`)** | Standard `27%` | `€12,700.00` | **`€10,000.00`** | **`€2,700.00`** | `€3,429.00` | `+€729.00` |
| **Subtotal: B2C Checkout OSS** | `9` Return Lines | **`€255,350.00`** | **`€212,000.00`** | **`€43,350.00`** | `€52,491.50` | **`+€9,141.50`** |
| **Italy (`IT`) — Failed VIES B2B** | Fallback `22%` | `€12,200.00` | **`€10,000.00`** | **`€2,200.00`** | — | Prevents IT audit assessment |
| **Final Q3 Union OSS Return Total** | **All `MSCON` Due** | **`€267,550.00`** | **`€222,000.00`** | **`€45,550.00`** | — | **Zero Input VAT Deducted!** |

**B2B Intra-EU Reverse Charge (`Art. 196`) EC Sales List (`ESL`) & 2025/2026 Rate-Hike Audit Check:**

| Counterparty / Audit Check | VIES VAT ID / Old -> 2026 Rate | Net / Gross Value | Filing Route / Statutory Treatment | **VAT / Shortfall Impact** |
| :--- | :---: | ---: | :--- | ---: |
| **Munich Cloud GmbH (`DE`)** | `DE298765432` (`VALID`) | `€62,000.00` net | `Art. 196` Reverse Charge (`0%`) -> **EC Sales List** | **`€0.00`** output VAT |
| **Atelier Lyon SAS (`FR`)** | `FR44812345678` (`VALID`) | `€41,500.00` net | `Art. 196` Reverse Charge (`0%`) -> **EC Sales List** | **`€0.00`** output VAT |
| **Aegean Digital AE (`GR`)** | **`EL094123456`** (`VALID`) | `€24,000.00` net | `Art. 196` RC (`EL` prefix, NOT `GR`!) -> **EC Sales List** | **`€0.00`** output VAT |
| **Warsaw Retail Sp. (`PL`)** | `PL5213001234` (`VALID`) | `€17,500.00` net | `Art. 196` Reverse Charge (`0%`) -> **EC Sales List** | **`€0.00`** output VAT |
| **Total Q3 EC Sales List (`ESL`)** | `4` Verified EU VAT IDs | **`€145,000.00`** net | Ties `€0.00` variance to zero-rated B2B revenue GL | **`€0.00`** output VAT |
| **Unverified Milan Srl (`IT`)** | `IT00000000000` (`INVALID`) | `€10,000.00` net | **Fallback B2C -> Added to Q3 Union OSS (`IT 22%`)** | **`€2,200.00`** OSS VAT |
| **Rate-Hike Trap: `FI`/`EE`/`SK`/`RO`** | `24->25.5%`, `22->24%`, `20->23%`, `19->21%` | `€98,700.00` gross | Stale 2024 table remits `€17,294.06` vs **`€18,700.00`** | **`-€1,405.94`** shortfall! |

- **Balanced `€0.00` Period-End Combined Union OSS + Domestic `VAT3` GL Clearing Journal Entry:**
  - `DR Output VAT Control — Union OSS (8 MSCON + Failed VIES IT) €45,550.00`
  - `DR Output VAT Control — Domestic IE VAT3 (23% on €40,000.00) €9,200.00`
  - `CR Input VAT Recoverable Control — Domestic IE VAT3 Only €6,450.00` *(Strictly excluded from OSS!)*
  - `CR Union OSS VAT Payable — Irish Revenue (MSID Remittance) €45,550.00`
  - `CR Domestic VAT3 Payable — Irish Revenue €2,750.00` (`€9,200.00 - €6,450.00`)
  - **Audit Proof:** **Total DR `€54,750.00` = Total CR `€54,750.00` (`€0.00` Variance)**; combined cash remittance = **`€48,300.00`** (`€45,550.00` Union OSS + `€2,750.00` Domestic `VAT3`), with **`€145,000.00`** reconciled separately to the Q3 EC Sales List (`ESL`).

> *Disclaimer: Technical educational and preparation reference for EU VAT One-Stop Shop (`Union OSS`), EU-27 standard/reduced VAT rates under Directive `2006/112/EC`, the `€10,000` `Art. 59c` cross-border B2C threshold, `Art. 196` B2B reverse charge, VIES validation, and EC Sales List (`ESL`) reconciliation only—not European chartered tax advisor, VAT attorney, or Member State tax authority filing advice. Confirm Non-Union OSS vs. IOSS (`<= €150` imported consignments), local warehousing VAT registrations (which disqualify distance-selling OSS simplification for domestic stock transfers), two-piece B2C location evidence (`Implementing Regulation 282/2011`), and reduced-rate product classifications with a qualified EU indirect-tax specialist before filing.*

*Author disclosure: I maintain the browser-local EU-27 VAT OSS, `€10,000` threshold, VIES reverse-charge, and EC Sales List reconciliation workbench [EuVatOssSheet](https://euvat.hanzilla.co), its zero-dependency MIT open-source Node.js CLI companion [eu-vat-oss-vies-reverse-charge-cli](https://github.com/hanzili/eu-vat-oss-vies-reverse-charge-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these 27-Member-State rate lookups, tax-inclusive VAT extractions, VIES prefix validations, quarterly OSS schedules, and `€0.00` balanced GL clearing JEs entirely client-side.*
