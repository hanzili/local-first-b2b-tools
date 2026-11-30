---
title: 'Implementing a 2026 CBP Form 7501 Tariff, MPF ($32.71–$634.62), Ocean HMF & DDP-vs-FOB Landed Cost Engine in JavaScript'
published: true
tags: [nodejs, supplychain, fintech, ecommerce]
description: 'Deterministic 2026 US CBP Form 7501 engine in JavaScript: additive Base MFN + Section 301 List 1-4A + Section 232 + Reciprocal tariff stacking, FY2026 MPF (0.3464% clamped $32.71-$634.62), ocean-only 0.125% HMF, FOB customs value vs. CIF landed cost, and DDP vs. FOB Incoterms gross margin math.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/30-2026-cbp-section-301-reciprocal-tariff-mpf-hmf-landed-cost-math.md'
---

Import landed-cost workbooks misstate unit margins by **5–15%** across five **CBP Form 7501** bugs: compounding **Base MFN**, **Section 301 (Lists 1–4A)**, **Section 232 (Steel/Aluminum)**, and **Reciprocal** tariffs **multiplicatively** instead of **additively**; taxing **CIF value** (`FOB + freight + insurance`) instead of U.S. **FOB Transaction Value (`19 U.S.C. §1401a`)**; clamping **Merchandise Processing Fee (`MPF`, `0.3464%`)** per SKU rather than once per formal entry (`$32.71` min / `$634.62` max); charging **`0.125%` Harbor Maintenance Fee (`HMF`)** on **air** shipments (**`19 CFR 24.24`** exempts air/truck/rail); and quoting fixed **DDP** wholesale prices without modeling tariff margin compression versus **FOB Origin**. Running Form 7501 locally keeps factory BOMs and margins off third-party clouds.

## 1. Form 7501 Additive Stacking, FY2026 MPF Clamp & Ocean-Only HMF

On **CBP Form 7501**, each HTSUS line's **Entered Customs Value** $V_i = Q_i \cdot \text{FOB}_i$ excludes international freight and marine insurance. Trade-remedy layers stack **additively**:

$$D_i = V_i \cdot \big(r_{\text{MFN},i} + r_{301,i} + r_{232,i} + r_{\text{recip},i}\big)$$

- **MPF (`19 CFR 24.23`, formal `> $2,500`):** `0.3464%` of non-FTA entry value, clamped **per entry** to **`$32.71` min** (`<= $9,442.84`) and **`$634.62` max** (`>= $183,204.39`). Parameterize `[mpfMin, mpfMax]` since CBP indexes bounds annually every October 1 (`19 CFR 24.23(c)(1)(v)`).
- **HMF (`19 CFR 24.24`):** `0.125%` of total entered value for **ocean** entries (uncapped, no FTA exemption); strictly **`$0.00` for air, truck, and rail**.

```text
CBP Form 7501 -> Landed Cost & Incoterms Margin Pipeline
 ├─ 1. Customs Val: V_i = Qty_i * FOB_i   [US FOB Valuation; excl. intl freight & marine ins.]
 ├─ 2. Add. Duty:   D_i = round2(V_i*MFN) + round2(V_i*301) + round2(V_i*232) + round2(V_i*Recip)
 ├─ 3. User Fees:   MPF = clamp(NonFTA*0.003464, $32.71, $634.62) | HMF = ocean ? 0.125%*V : $0
 ├─ 4. Landed Cost: CIF_i (= V_i + Fr_i + Ins_i) + D_i + MPF_i + HMF_i + Dray_i  [$0.00 residual]
 └─ 5. DDP vs FOB:  FOB GM = (FOB-COGS)/FOB | DDP GM = (DDP-COGS-ImpCost)/DDP
```

## 2. Customs Value vs. CIF & DDP vs. FOB Gross Margin Compression

Under **Incoterms® 2020**, **FOB Origin** shifts freight, duties, MPF/HMF, and drayage to the buyer, whereas **DDP Destination** absorbs all import overhead $I_{\text{unit}}$ inside the seller's invoice price. To preserve target FOB gross margin $m_{\text{FOB}} = (\text{FOB} - C)/\text{FOB}$ when stacked tariffs jump, the seller must reprice DDP to:

$$P_{\text{DDP,req}} = \frac{C + I_{\text{unit}}}{1 - m_{\text{FOB}}}$$

## 3. Runnable Node.js CBP Form 7501, MPF/HMF & DDP-vs-FOB Margin Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const CBP = { r: 0.003464, min: 32.71, max: 634.62, hmf: 0.00125 };

const alloc = (tot, ws) => {
  const s = ws.reduce((a, b) => a + b, 0); let rem = tot;
  return ws.map((w, i) => (i === ws.length - 1 ? r2(rem) : (() => { const v = r2(tot * w / s); rem = r2(rem - v); return v; })()));
};

export function mpfHmf(val, mode = 'ocean', fta = false) {
  const raw = val * CBP.r;
  const mpf = fta || val <= 0 ? 0 : raw < CBP.min ? CBP.min : raw > CBP.max ? CBP.max : r2(raw);
  const clamp = fta ? 'FTA' : raw < CBP.min ? 'MIN' : raw > CBP.max ? 'MAX' : 'LIN';
  const hmf = mode === 'ocean' ? r2(val * CBP.hmf) : 0;
  return { val, mode, clamp, mpf, hmf, tot: r2(mpf + hmf) };
}

export function run7501(lines, { mode = 'ocean', fr = 0, ins = 0, dray = 0 }) {
  const cvs = lines.map((l) => r2(l[1] * l[2])), totV = r2(cvs.reduce((a, b) => a + b, 0));
  const f = mpfHmf(totV, mode), fA = alloc(fr, cvs), iA = alloc(ins, cvs), dA = alloc(dray, cvs);
  const mA = alloc(f.mpf, cvs), hA = alloc(f.hmf, cvs);
  const rows = lines.map(([sku, q, , m, s3, s2, rc], i) => {
    const cv = cvs[i], cif = r2(cv + fA[i] + iA[i]), sr = r2(m + s3 + s2 + rc);
    const duty = r2(r2(cv * m / 100) + r2(cv * s3 / 100) + r2(cv * s2 / 100) + r2(cv * rc / 100));
    const mr = ((1 + m / 100) * (1 + s3 / 100) * (1 + s2 / 100) * (1 + rc / 100) - 1) * 100;
    const landed = r2(cif + duty + mA[i] + hA[i] + dA[i]);
    return { sku, cv, cif, sr, duty, mErr: r2(r2(cv * mr / 100) - duty), cErr: r2(r2(cif * sr / 100) - duty), mpf: mA[i], hmf: hA[i], landed, uL: r2(landed / q) };
  });
  const sum = (k) => r2(rows.reduce((s, r) => s + r[k], 0));
  return { mode, totV, cif: r2(totV + fr + ins), f, duty: sum('duty'), mErr: sum('mErr'), cErr: sum('cErr'), cbp: r2(sum('duty') + f.tot), landed: sum('landed'), rows };
}

export function ddpMargin(q, cogs, fob, ddp, fr, ins, dray, sr) {
  const cv = r2(q * fob), f = mpfHmf(cv, 'ocean'), duty = r2(cv * sr / 100);
  const imp = r2(fr + ins + dray + duty + f.tot), bc = r2(q * cogs);
  const fobGp = r2(cv - bc), fobGm = r2(fobGp / cv * 100);
  const ddpRev = r2(q * ddp), ddpCost = r2(bc + imp), ddpGp = r2(ddpRev - ddpCost), ddpGm = r2(ddpGp / ddpRev * 100);
  return { duty, fees: f.tot, imp, impU: r2(imp / q), fobGp, fobGm, ddpGp, ddpGm, bps: Math.round((ddpGm - fobGm) * 100), reqDdp: r2((ddpCost / (1 - fobGm / 100)) / q) };
}

console.log('CLAMPS:', [mpfHmf(6e3), mpfHmf(85e3), mpfHmf(260e3), mpfHmf(260e3, 'air')]);
const skus = [['AL-FRAME',1500,28,5,25,25,10], ['PCB-CTRL',2000,19.5,0,25,0,10], ['TEX-CASE',3000,8.5,12,7.5,0,10], ['ST-BRKT',4000,6.25,2.5,25,25,10]];
const oc = run7501(skus, { mode:'ocean', fr:5200, ins:420, dray:1480 }), ar = run7501(skus, { mode:'air', fr:14800, ins:420, dray:650 });
console.log('OCEAN:', { totV: oc.totV, cif: oc.cif, f: oc.f, duty: oc.duty, mErr: oc.mErr, cErr: oc.cErr, cbp: oc.cbp, landed: oc.landed });
console.table(oc.rows);
console.log('AIR:', { f: ar.f, cbp: ar.cbp, landed: ar.landed });
console.log('DDP65:', ddpMargin(1500, 18, 28, 48, 1664.12, 134.41, 473.63, 65));
console.log('DDP30:', ddpMargin(1500, 18, 28, 48, 1664.12, 134.41, 473.63, 30));
```

## 4. Verified Form 7501 Entry, MPF Clamps, Ocean vs. Air & DDP Margin Tie-Out

- **MPF Clamps & Air HMF Exemption:** `$6K` ocean → **`MIN` `$32.71`** + `$7.50` HMF (`$40.21`); `$85K` ocean → **`LIN` `$294.44`** + `$106.25` HMF (`$400.69`); `$260K` ocean → **`MAX` `$634.62`** + `$325.00` HMF (`$959.62`); `$260K` air → **`$634.62`** + **`$0.00` HMF** (`$634.62`).

**4-SKU Ocean Entry (`$131,500.00` FOB, `$137,120.00` CIF, `$5,200` Freight, `$420` Ins., `$1,480` Broker/Dray):**

| SKU (Qty) | Entered FOB | CIF Value | Stack % | **Add. Duty** | MPF / HMF | **Landed** | **Unit Landed** |
| :--- | ---: | ---: | :---: | ---: | ---: | ---: | ---: |
| `AL-FRAME` (1,500) | `$42,000.00` | `$43,794.98` | `65.0%` | **`$27,300.00`** | `$145.49` / `$52.50` | **`$71,765.67`** | **`$47.84`** |
| `PCB-CTRL` (2,000) | `$39,000.00` | `$40,666.77` | `35.0%` | **`$13,650.00`** | `$135.10` / `$48.75` | **`$54,939.56`** | **`$27.47`** |
| `TEX-CASE` (3,000) | `$25,500.00` | `$26,589.81` | `29.5%` | **`$7,522.50`** | `$88.33` / `$31.88` | **`$34,519.52`** | **`$11.51`** |
| `ST-BRKT` (4,000) | `$25,000.00` | `$26,068.44` | `62.5%` | **`$15,625.00`** | `$86.60` / `$31.25` | **`$42,092.65`** | **`$10.52`** |
| **Total** | **`$131,500.00`** | **`$137,120.00`** | — | **`$64,097.50`** | **`$455.52` / `$164.38`** | **`$203,317.40`** | **CBP `$64,717.40`** |

- **Bug Impact & Air Mode:** Multiplicative stacking overstates duty by **`+$11,639.55`** (`+$6,496.88` on `AL-FRAME`); taxing CIF overstates duty by **`+$2,739.38`**. Air mode (`$14,800` freight, `$650` broker) drops HMF to **`$0.00`** (`CBP $64,553.02`, landed **`$211,923.02`**).
- **DDP vs. FOB (`AL-FRAME`, `1,500` u, `$18` COGS, `$28` FOB, `$48` DDP):** At `30%` duty (`$15,070.15` import = `$10.05/u`), FOB holds **`35.71%`** GM (`$15,000.00`) vs. DDP **`41.57%`** (`$29,929.85`, `+586 bps`). At `65%` duty (`$29,770.15` = **`$19.85/u`**), fixed DDP collapses to **`21.15%` GM** (`$15,229.85`, **`-1,456 bps`** vs. FOB), requiring **`$58.87/unit`** DDP to defend `35.71%` margin.

> *Disclaimer: Technical CBP Form 7501 landed-cost and Incoterms reference only—not customs brokerage, trade-law, or accounting advice. Verify HTSUS classifications, Section 301/232/reciprocal proclamations, annual Oct 1 MPF CPI updates, and AD/CVD orders with a licensed U.S. Customs Broker.*

*Author disclosure: I maintain the zero-dependency MIT CLI [cbp-tariff-mpf-cli](https://github.com/hanzili/cbp-tariff-mpf-cli) and browser-local trade tools [TariffSheet](https://tariff.hanzilla.co) and [ExportDocs](https://exportdocs.hanzilla.co) running these CBP Form 7501 stacking, MPF/HMF, and DDP-vs-FOB margin calculations client-side.*
