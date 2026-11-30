---
title: 'FY 2027 US Import Duty & Landed Cost Engineering: CBP MPF ($34.58–$670.86), 0.125% HMF, Section 301 Stacking & China-vs-USMCA Break-Even Math'
published: true
tags: [nodejs, supplychain, fintech, ecommerce]
description: 'Engineering spec for FY 2027 US CBP landed cost modeling: Decision 26-14 MPF ($34.58–$670.86 at 0.3464%), 0.125% Ocean HMF, additive Base MFN + Section 301/232 + Reciprocal tariff stacking, US FOB vs. CIF valuation, and exact China-vs-USMCA break-even FOB formulas.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/14-fy2027-cbp-mpf-hmf-section-301-landed-cost-tariff-math.md'
---

Import margin spreadsheets routinely miss landed costs by **3–8%** by hardcoding FY 2026 CBP fees, compounding tariffs multiplicatively instead of additively, or wrongly exempting **Ocean Harbor Maintenance Fee (HMF)** on USMCA cargo. Effective **October 1, 2026** (**CBP Decision 26-14, 91 FR 48398**), **FY 2027** formal **Merchandise Processing Fee (MPF)** bounds increase to **`$34.58` min / `$670.86` max** at **`0.3464%`**. Modeling multi-origin BOMs, **Section 301 / 232 / Reciprocal** duty stacking, and reshoring break-even quotes locally keeps sensitive factory FOB quotes and retail margins off third-party clouds.

## 1. FY 2027 CBP Fees (Decision 26-14) & Additive Duty Stacking

Unlike the EU/UK (CIF), **U.S. Customs (`19 U.S.C. § 1401a`)** assesses duties, MPF, and HMF on **FOB / Transaction Value**—excluding international freight and insurance. Duties stack **additively**:

```text
Entry Customs Value = Σ (Qty_i × FOB_i)    [US FOB Valuation — excludes freight & marine insurance]
 ├─ Stacked Duty_i  = CustomsValue_i × (BaseMFN% + Sec301% + Sec232% + Reciprocal% + AD_CVD%)
 ├─ Entry MPF (19 CFR 24.23, formal >$2,500): clamp(NonFTA_Value × 0.003464, $34.58, $670.86)
 │    └─ Binds <= $9,982.68; caps >= $193,666.28; allocate pro-rata ONLY across non-FTA-exempt SKUs
 └─ Ocean HMF (19 CFR 24.24, vessel ONLY): Total_Entered_Value × 0.00125  [NO cap; NO USMCA/FTA exemption!]
```

| CBP Fee (`19 CFR 24.23 / 24.24`) | FY 2026 | **FY 2027 (Oct 1, 2026)** | Implementation Trap |
| :--- | ---: | ---: | :--- |
| Formal MPF Min / Max (`0.3464%`) | `$33.58` / `$651.50` | **`$34.58` / `$670.86`** | Clamp per **entry**, never per SKU |
| Informal MPF (Auto / Manual / CBP) | `$2.69 / $8.06 / $12.09` | **`$2.77 / $8.30 / $12.45`** | Manual `+$4.15`; Express `$1.38`/wb |
| Ocean HMF Rate | `0.125%` | **`0.125%`** | **USMCA ocean still pays HMF** (truck = `$0`) |

## 2. Closed-Form China-vs-USMCA Break-Even FOB Equation

Instead of Excel Goal Seek, solve directly for the maximum FOB (`F_be`) an alternative origin can quote while matching China's landed unit cost (`L_CN`):

$$F_{\text{be}} = \frac{L_{\text{CN}} - \text{Logistics}_{\text{alt}}}{1 + r_{\text{duty,alt}} + r_{\text{HMF,alt}} + r_{\text{MPF,alt}}}$$

Here `r_HMF,alt = 0.00125` for ocean (`0` for truck/air) and `r_MPF,alt = 0` for FTA-originating goods (`0.003464` otherwise). Any factory quote below `F_be` improves unit margin despite a higher sticker FOB.

## 3. Runnable Node.js FY 2027 Duty Stacker & Reshoring Solver

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const CBP = { mpf: 0.003464, min: 34.58, max: 670.86, hmf: 0.00125 };
const FTA = new Set(['MX', 'CA', 'KR', 'AU', 'CL', 'CO', 'SG', 'IL', 'PA', 'PE', 'OM', 'BH', 'CR', 'DO', 'GT', 'HN', 'NI', 'SV']);

export function fees2027(entered, eligible, mode = 'ocean') {
  const raw = eligible * CBP.mpf;
  const mpf = eligible <= 0 ? 0 : raw <= CBP.min ? CBP.min : raw >= CBP.max ? CBP.max : r2(raw);
  const hmf = mode === 'ocean' ? r2(entered * CBP.hmf) : 0;
  return { mpf, hmf, totalFees: r2(mpf + hmf) };
}

export function evalEntry(skus, freight = 6450, ins = 420, dray = 1380) {
  const fob = r2(skus.reduce((a, [,, q, f]) => a + q * f, 0));
  const elig = r2(skus.reduce((a, [o, fta, q, f]) => a + (fta && FTA.has(o) ? 0 : q * f), 0));
  const fees = fees2027(fob, elig, 'ocean');
  let duty = 0, cifDuty = 0;
  for (const [,, q, f, m, s301, s232, rec] of skus) {
    const cv = r2(q * f), sh = cv / fob, rt = m + s301 + s232 + rec;
    duty = r2(duty + r2(cv * m / 100) + r2(cv * s301 / 100) + r2(cv * s232 / 100) + r2(cv * rec / 100));
    cifDuty = r2(cifDuty + r2((cv + r2(freight * sh) + r2(ins * sh)) * rt / 100));
  }
  const cbp = r2(duty + fees.totalFees);
  return { fob, elig, ...fees, duty, cbp, landed: r2(fob + cbp + freight + ins + dray), fobSavedVsCif: r2(cifDuty - duty) };
}

export function breakEven(baseFob, qty, retail, scs) {
  const rows = scs.map(([o, mode, fta, prem, log, rt]) => {
    const uFob = r2(baseFob * (1 + prem / 100)), mf = fees2027(r2(uFob * qty), fta ? 0 : r2(uFob * qty), mode);
    const uL = r2(uFob + r2(uFob * rt / 100) + r2(mf.mpf / qty) + r2(mf.hmf / qty) + log);
    return { o, mode, fta, log, rt, uFob, uL, gm: r2(((retail - uL) / retail) * 100) };
  });
  const cnL = rows[0].uL;
  return rows.map((r) => {
    const be = r2((cnL - r.log) / (1 + r.rt / 100 + (r.mode === 'ocean' ? CBP.hmf : 0) + (r.fta ? 0 : CBP.mpf)));
    return { o: r.o, uFob: r.uFob, uL: r.uL, saveU: r2(cnL - r.uL), saveShip: r2((cnL - r.uL) * qty), be, bePrem: r2(((be - baseFob) / baseFob) * 100), gm: r.gm };
  });
}

// [origin, fta, qty, fob, mfn%, sec301%, sec232%, recip%]
const skus = [
  ['CN',0,800,18,0,25,0,10], ['CN',0,200,72,3.4,25,0,10], ['CN',0,1000,9.2,2.5,25,25,10], ['CN',0,150,84,0,25,25,10],
  ['VN',0,600,14.5,16.5,0,0,10], ['VN',0,400,21,20,0,0,10], ['VN',0,180,45,0,0,0,10], ['MX',1,300,32,0,0,0,0],
  ['MX',1,500,16,0,0,0,0], ['IN',0,500,12.4,19.7,0,0,10], ['TW',0,250,36,2.7,0,0,10], ['DE',0,125,78.4,2,0,0,10],
];
console.log('Entry:', evalEntry(skus));
console.log('Reshoring:', breakEven(18, 2000, 69, [
  ['CN','ocean',0,0,2.85,37.5], ['VN','ocean',0,10,3.1,12.5], ['MX','truck',1,18,1.95,0], ['IN','ocean',0,12,3.45,12.5],
]));
```

## 4. Verified Worked Shipment (`$118,400` FOB) & 4-Country Break-Even Table

Evaluating the 12-SKU ocean consolidation (`$118,400.00` FOB across 6 origins + `$8,250.00` freight/insurance/drayage) proves how USMCA MPF exemptions, ocean HMF, and FOB valuation interact:

| Origin (SKUs) | FOB Value | Stacked Duties | Alloc. MPF | Ocean HMF | Statutory Note |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **`CN`** (4) | `$50,600.00` | `$23,879.60` | `$175.28` | `$63.25` | Sec. 301 + Sec. 232 + Reciprocal |
| **`VN`** (3) | `$25,200.00` | `$5,635.50` | `$87.30` | `$31.51` | MFN + `10%` Recip (no Sec. 301) |
| **`MX`** (2) | `$17,600.00` | **`$0.00`** | **`$0.00`** | **`$22.00`** | Saves `$60.97` MPF; ocean still pays HMF |
| `DE`/`TW`/`IN` (3) | `$25,000.00` | `$4,160.40` | `$86.61` | `$31.25` | MFN + `10%` Reciprocal |
| **Total (12)** | **`$118,400.00`** | **`$33,675.50`** | **`$349.17`** | **`$148.00`** | **CBP `$34,172.67` · Landed `$160,822.67`** |

US FOB valuation saves **`$1,953.98`** versus CIF (`$118,400 + $6,870` freight/insurance).

| Origin (`$18` CN Base, `2K` u, `$69` Retail) | FOB | Rate | Unit Landed | Savings (`2K` u) | Break-Even FOB | Gross Margin |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **China** (Ocean) | `$18.00` | `37.5%` | **`$27.68`** | `$0` | `$18.00` (`+0.0%`) | `59.88%` |
| **Vietnam** (Ocean) | `$19.80` | `12.5%` | **`$25.47`** | `$4,420` | `$21.76` (`+20.89%`) | `63.09%` |
| **Mexico** (USMCA Truck) | `$21.24` | **`0.0%`** | **`$23.19`** | **`$8,980`** | **`$25.73` (`+42.94%`)** | **`66.39%`** |
| **India** (Ocean) | `$20.16` | `12.5%` | **`$26.23`** | `$2,900` | `$21.45` (`+19.17%`) | `61.99%` |

Even at an **`18%` factory premium**, USMCA truck sourcing saves **`$4.49/unit` (`$8,980`/shipment)** and beats China up to **`$25.73` FOB (`+42.94%`)**.

> *Disclaimer: Technical landed-cost modeling reference only—not customs brokerage, legal, or trade-compliance advice. Tariff proclamations, HTSUS classifications, Section 301/232 exclusions, AD/CVD orders, and USMCA Rules of Origin certificates change frequently; verify final CBP Form 7501 entries with a licensed U.S. Customs Broker.*

*Author disclosure: I maintain the zero-upload FY 2027 duty & reshoring simulator [TariffSheet](https://tariff.hanzilla.co) and international trade document generator [ExportDocs](https://exportdocs.hanzilla.co) running these CBP MPF, HMF, and landed-cost formulas client-side.*
