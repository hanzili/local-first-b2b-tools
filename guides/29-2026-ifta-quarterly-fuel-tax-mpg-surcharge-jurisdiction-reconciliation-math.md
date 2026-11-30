---
title: 'Implementing a 2026 Multi-Jurisdiction IFTA Quarterly Fuel Tax Engine in JavaScript: Fleet MPG, Dual-Line Surcharges, Non-IFTA Miles & US/CA FX Reconciliation'
published: true
tags: [nodejs, logistics, accounting, tax]
description: 'Deterministic 2026 IFTA quarterly fuel tax reconciliation spec in JavaScript: IFTA Articles of Agreement 2-decimal Fleet MPG, Taxable vs. Net Taxable Gallons, IN/KY/VA dual-line split-rate surcharges, non-IFTA/toll-exempt miles exclusion, and US/Canada km/L + CAD/USD FX reconciliation.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/29-2026-ifta-quarterly-fuel-tax-mpg-surcharge-jurisdiction-reconciliation-math.md'
---

Quarterly **IFTA** returns fail in carrier spreadsheets across five reconciliation rules: omitting **non-IFTA jurisdiction miles** (DC, AK, fuel-permit legs) or **tax-exempt toll miles** from **Pass-1 Fleet MPG**—silently depressing MPG and inflating taxable gallons across every state; offsetting **Indiana (`IN`)**, **Kentucky (`KY`)**, or **Virginia (`VA`)** surcharges with pump credits instead of emitting **two schedule lines**; breaking the `0 mi` odometer tie-out across IFTA taxable, exempt, and non-IFTA miles; misconverting Canadian **km**, **L**, and **CAD/L** rates via quarterly **IFTA, Inc.** FX; and calculating **R1230** late interest on the net return instead of **positive-balance jurisdictions only**. Running IFTA locally keeps ELD lanes, VINs, and fuel statements off third-party clouds.

## 1. Two-Pass IFTA Articles of Agreement Pipeline & Non-IFTA / Exempt Miles Rule

Per **IFTA Articles of Agreement R820 / P720**, **Pass 1** rounds **Fleet MPG** to **2 decimal places** using **100% of total fleet miles** (including exempt toll and non-IFTA legs) divided by **100% of propulsion fuel**:

$$\text{FleetMPG} = \text{round}_2\!\left(\frac{\sum_{j \in \text{IFTA}} M_{\text{total},j} + M_{\text{non-IFTA}}}{\sum_{j \in \text{IFTA}} G_{\text{paid},j} + G_{\text{non-IFTA}}}\right)$$

**Pass 2** computes per-jurisdiction **Taxable Gallons** from $M_{\text{tax},j} = M_{\text{total},j} - M_{\text{exempt},j}$ (excluding documented toll-exempt miles like Mass Pike I-90, while non-IFTA jurisdictions drop out after Pass 1), then **Net Taxable Gallons**:

$$G_{\text{tax},j} = \text{round}\!\left(\frac{M_{\text{tax},j}}{\text{FleetMPG}}\right), \qquad G_{\text{net},j} = G_{\text{tax},j} - G_{\text{paid},j}$$

```text
2026 IFTA Quarterly Reconciliation Pipeline (US Base Carrier)
 ├─ 1. Normalize:   CA km / 1.60934 -> mi | CA L / 3.78541 -> US gal | Odometer Tie = 0 mi
 ├─ 2. Pass 1 MPG:  round2(ALL Fleet Miles / ALL Fleet Gal)  [MUST include exempt & non-IFTA!]
 ├─ 3. Pass 2 Tax:  Line 1 (Base):      NetTaxableGal_j * BaseRate_j    [+/- refundable credit]
 │    └─ IN/KY/VA:  Line 2 (Surcharge): TaxableGal_j    * Surcharge_j   [NEVER offsettable!]
 └─ 4. Settlement:  NetUSD = ΣBase + ΣSur | NetCAD = NetUSD * 1.4023 | R1230: 1%/mo on >$0 jurs
```

## 2. Dual-Line Surcharges (`IN`, `KY`, `VA`), US/CA FX & R1230 Late Interest

- **Dual-Line Split-Rate States:** `IN` (`$0.3600` base + **`$0.2500`** `IN-SUR`), `KY` (`$0.2160` + **`$0.1020`** `KY-SUR`), and `VA` (`$0.3180` + **`$0.1300`** `VA-SUR`). Even when over-fueling Indiana (`590` paid vs. `445` taxable = `-145` net gal → `-$52.20` base credit), the carrier still owes **`+$111.25`** on `IN-SUR` (`+$59.05` net IN due).
- **4Q 2026 Canadian FX (`1 USD = 1.4023 CAD` / `1 CAD = 0.7131 USD`):** Provincial rates convert via $R_{\text{USD/gal}} = \text{round}_4(R_{\text{CAD/L}} \times 3.78541 \times 0.7131)$, giving **ON (`CA$0.3038/L`) = `$0.8201/gal`** and **QC (`CA$0.2020/L`) = `$0.5453/gal`**.
- **R1230 Interest:** `1%/month` applies strictly to each **positive-balance jurisdiction** (base + surcharge netted per state); credit states (`OH`, `PA`, `MI`) never offset interest.

## 3. Runnable Node.js 2026 Multi-Jurisdiction IFTA Reconciliation Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const KM = 1.60934, LG = 3.78541, FX = { usToCa: 1.4023, caToUs: 0.7131 };
const caR = (c) => Math.round(c * LG * FX.caToUs * 10000) / 10000;
const RT = {
  OH: [0.47, 0], IN: [0.36, 0.25], KY: [0.216, 0.102], VA: [0.318, 0.13],
  PA: [0.741, 0], MA: [0.24, 0], MI: [0.494, 0], ON: [caR(0.3038), 0], QC: [caR(0.202), 0],
};

export function reconcileIfta(legs, nonIfta = { mi: 0, gal: 0 }, bug = false) {
  const n = legs.map(([c, d, ex, f, u]) => {
    const tot = u === 'km' ? r2(d / KM) : d, e = u === 'km' ? r2(ex / KM) : ex;
    return { c, tot, taxMi: r2(tot - e), paid: u === 'km' ? r2(f / LG) : f };
  });
  const iTot = r2(n.reduce((s, r) => s + r.tot, 0)), iTax = r2(n.reduce((s, r) => s + r.taxMi, 0));
  const iGal = r2(n.reduce((s, r) => s + r.paid, 0));
  const fMi = bug ? iTax : r2(iTot + nonIfta.mi), fGal = bug ? iGal : r2(iGal + nonIfta.gal);
  const mpg = r2(fMi / fGal), lines = [], byJ = {};
  for (const r of n) {
    const [b, s] = RT[r.c], tg = Math.round(r.taxMi / mpg), ng = Math.round(tg - r.paid), bt = r2(ng * b);
    lines.push({ ln: r.c, tot: r.tot, taxMi: r.taxMi, tg, paid: r.paid, ng, rt: b, tax: bt });
    const st = s > 0 ? r2(tg * s) : 0;
    if (s > 0) lines.push({ ln: `${r.c}-SUR`, tot: 0, taxMi: 0, tg, paid: 0, ng: tg, rt: s, tax: st });
    byJ[r.c] = r2(bt + st);
  }
  const base = r2(lines.filter((l) => !l.ln.endsWith('SUR')).reduce((a, l) => a + l.tax, 0));
  const sur = r2(lines.filter((l) => l.ln.endsWith('SUR')).reduce((a, l) => a + l.tax, 0));
  const net = r2(base + sur), pos = Object.values(byJ).filter((v) => v > 0);
  return { fMi, fGal, mpg, base, sur, net, cad: r2(net * FX.usToCa), posSum: r2(pos.reduce((a, b) => a + b, 0)), int1: r2(pos.reduce((a, v) => a + r2(v * 0.01), 0)), lines };
}

const legs = [
  ['OH',3420,0,560,'mi'], ['IN',2880,0,590,'mi'], ['KY',2140,0,280,'mi'], ['VA',1960,0,240,'mi'],
  ['PA',2510,0,440,'mi'], ['MA',1480,310,165,'mi'], ['MI',1820,0,295,'mi'],
  ['ON',2414.01,0,757.08,'km'], ['QC',1287.47,0,378.54,'km'],
];
const ok = reconcileIfta(legs, { mi: 620, gal: 85 }, false), bg = reconcileIfta(legs, { mi: 620, gal: 85 }, true);
console.log('CA_RATES:', { ON: RT.ON[0], QC: RT.QC[0] });
console.log('OK:', { fMi: ok.fMi, fGal: ok.fGal, mpg: ok.mpg, base: ok.base, sur: ok.sur, net: ok.net, cad: ok.cad, posSum: ok.posSum, int1: ok.int1 });
console.log('BUG:', { fMi: bg.fMi, fGal: bg.fGal, mpg: bg.mpg, net: bg.net, err: r2(bg.net - ok.net) });
console.table(ok.lines);
```

## 4. Verified 9-Jurisdiction Dual-Line & US/CA Reconciliation Tie-Out

**Pass-1 Fleet Tie-Out (`19,130` Odometer Mi = `18,200` IFTA Taxable + `310` MA Exempt + `620` Non-IFTA; `2,955` Gal = `2,870` + `85` → `6.47 MPG`):**

| Line | Total Mi | Tax. Mi | Tax. Gal | Paid Gal | Net Gal | Rate (`$/gal`) | **Tax / (Credit)** |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `OH` | `3,420` | `3,420` | `529` | `560` | `-31` | `$0.4700` | `-$14.57` |
| **`IN` / `IN-SUR`** | `2,880` | `2,880` | `445` | `590` | `-145` / `+445` | `$0.3600` / `$0.2500` | `-$52.20` / **`+$111.25`** |
| `KY` / **`KY-SUR`** | `2,140` | `2,140` | `331` | `280` | `+51` / `+331` | `$0.2160` / `$0.1020` | `+$11.02` / **`+$33.76`** |
| `VA` / **`VA-SUR`** | `1,960` | `1,960` | `303` | `240` | `+63` / `+303` | `$0.3180` / `$0.1300` | `+$20.03` / **`+$39.39`** |
| `PA` / `MI` | `4,330` | `4,330` | `669` | `735` | `-66` | `$0.741` / `$0.494` | `-$38.53` / `-$6.92` |
| `MA` (`310` ex.) | `1,480` | `1,170` | `181` | `165` | `+16` | `$0.2400` | `+$3.84` |
| **`ON`** (`2,414.01 km`) | `1,500` | `1,500` | `232` | `200` | `+32` | **`$0.8201`** | **`+$26.24`** |
| **`QC`** (`1,287.47 km`) | `800` | `800` | `124` | `100` | `+24` | **`$0.5453`** | **`+$13.09`** |
| **IFTA Total** | **`18,510`** | **`18,200`** | **`2,814`** | **`2,870`** | **`-56` base** | — | **`+$146.40`** (`CA$205.30`) |

- **Audit Checks:** Base tax nets to **`-$38.00`**, yet **`+$184.40`** in `IN`/`KY`/`VA` surcharges flips the return to **`+$146.40` USD** (`CA$205.30`). Dropping exempt/non-IFTA miles out of Pass-1 MPG drops Fleet MPG from `6.47` to `6.34`, overstating tax to **`$176.56`** (**`+$30.16`** error). Under **R1230**, 1-month late interest applies `1%` to the **`$206.42`** positive-jurisdiction sum = **`$2.06`** (not `$1.46`).

> *Disclaimer: Technical IFTA fuel-tax reconciliation reference only—not tax, legal, or motor-carrier compliance advice. Confirm quarterly IFTA, Inc. rate/FX tables, toll-exempt documentation rules, and separate weight-distance taxes (KYU, NY HUT, OR, NM, CT) with your base jurisdiction.*

*Author disclosure: I maintain the zero-dependency MIT CLI [ifta-fuel-tax-cli](https://github.com/hanzili/ifta-fuel-tax-cli) and browser-local calculator & ELD auditor [IFTASheet](https://ifta.hanzilla.co) running these 2026 multi-jurisdiction IFTA schedules, dual-line surcharges, and US/Canada FX reconciliations client-side.*
