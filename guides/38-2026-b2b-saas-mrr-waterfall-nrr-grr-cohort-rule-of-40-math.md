---
title: 'Engineering a 2026 B2B SaaS MRR Waterfall & Cohort Retention Engine in JavaScript: $0.00 Bridge, True Per-Customer GRR, HHI, Rule of 40 & GM-Adjusted LTV:CAC'
published: true
tags: [nodejs, saas, analytics, finance]
description: 'Deterministic 2026 B2B SaaS MRR/ARR waterfall and investor diligence engine in JavaScript: zero-drift integer-cent MRR bridge, why naive cohort GRR hides churn vs per-customer Month-0 capped GRR (<= 100%), TTM NRR/GRR, Quick Ratio, Top-10 concentration & HHI, Magic Number, Burn Multiple, Rule of 40, and GM-adjusted LTV:CAC & CAC payback.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/38-2026-b2b-saas-mrr-waterfall-nrr-grr-cohort-rule-of-40-math.md'
---

Series A/B data rooms and PE quality-of-earnings (`QoE`) reviews reject founder SaaS models over four recurring math bugs: floating-point **MRR waterfalls** that fail to tie out to `$0.00` across `New`, `Expansion`, `Reactivation`, `Contraction`, and `Churn`; computing **Gross Revenue Retention (`GRR`)** at the aggregate cohort level—hiding logo churn behind Enterprise upsells—instead of capping each customer at Month-0 MRR; overlooking **Top-10 customer concentration** and **Herfindahl-Hirschman Index (`HHI`)** fragility; and omitting **Gross Margin** from **LTV:CAC** and **CAC Payback** while misaligning **SaaS Magic Number** and **Burn Multiple**. Running ledgers locally keeps Stripe exports and customer pricing confidential.

## 1. Zero-Drift Integer-Cent MRR Bridge & Per-Customer Capped GRR

Operating strictly in integer cents guarantees an exact `$0.00` monthly bridge across every active customer $i$ moving from prior MRR $m_{i,t-1}$ to current MRR $m_{i,t}$:

$$\text{End}_t = \text{Beg}_t + \text{New}_t + \text{Exp}_t + \text{React}_t - \text{Contr}_t - \text{Churn}_t \implies \text{Drift}_t = \$0.00$$

Tracking a persistent `everActive` set separates genuine **New** logos ($m_{i,t-1}=0,\; i \notin \text{everActive}$) from **Reactivations** ($m_{i,t-1}=0,\; i \in \text{everActive}$). The subtlest diligence error occurs in cohort **GRR**. Naive spreadsheets compute $\min\!\big(100\%,\; \sum_i m_{i,t} / \sum_i m_{i,0}\big)$, letting Enterprise upsells cancel out SMB churn and falsely print `100.0%` GRR. True institutional **GRR** caps **every account individually** at its Month-0 starting MRR:

$$\text{NRR}_t = \frac{\sum_{i \in C} m_{i,t}}{\sum_{i \in C} m_{i,0}}, \qquad \text{GRR}_{\text{true},t} = \frac{\sum_{i \in C} \min(m_{i,t},\; m_{i,0})}{\sum_{i \in C} m_{i,0}} \le 100\%$$

```text
2026 B2B SaaS Investor Diligence & Unit Economics Pipeline
 ├─ 1. MRR Bridge:   Integer-Cent Beg + New + Exp + React - Contr - Churn === End ($0.00 drift)
 ├─ 2. Cohort Math:  TTM NRR vs Per-Account min(MRR_t, MRR_0) Capped GRR | Quick Ratio
 ├─ 3. Fragility:    Top-1 / Top-5 / Top-10 Concentration % + HHI = sum((share_i * 100)^2)
 └─ 4. VC Ratios:    Rule of 40 | Magic Number | Burn Multiple | GM-Adjusted LTV:CAC & Payback
```

## 2. Concentration (`HHI`), Quick Ratio, Rule of 40 & GM-Adjusted LTV:CAC

- **Quick Ratio & Concentration (`HHI`):** **SaaS Quick Ratio** $= (\text{New}+\text{Exp}+\text{React})/(\text{Contr}+\text{Churn})$ quantifies growth efficiency (`>= 4.0x` top quartile). PE/VC diligence flags Top-1 `> 15%` or Top-10 `> 45%`, measured continuously by $\text{HHI} = \sum_i (100\,s_i)^2 \in (0,\, 10{,}000]$.
- **Rule of 40, Magic Number & Burn Multiple:** **Rule of 40** sums YoY ARR growth `%` and FCF margin `%` (`>= 40%` top quartile). **SaaS Magic Number** divides Q4 Net New ARR by **prior-quarter** Q3 S&M (`>= 1.0x` efficient); **Burn Multiple** divides Q4 Net Burn by Q4 Net New ARR (`<= 1.0x` best-in-class).
- **GM-Adjusted LTV:CAC & Payback:** Dividing raw `ARPA` by monthly gross churn ignores hosting, support, and inference COGS. Scaling by Gross Margin $\mu$ prevents overstating LTV by $(1/\mu - 1)$:

$$\text{LTV}_{\text{GM}} = \frac{\text{ARPA} \cdot \mu}{\max(\bar{c}_{\text{gross}},\; 0.005)}, \qquad \text{Payback}_{\text{mo}} = \frac{\text{CAC}}{\text{ARPA} \cdot \mu}$$

## 3. Runnable Node.js 2026 B2B SaaS Waterfall, Cohort & VC Metrics Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (c) => `$${(c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const months = ['2025-12','2026-01','2026-02','2026-03','2026-04','2026-05','2026-06','2026-07','2026-08','2026-09','2026-10','2026-11','2026-12'];
const accts = [
  { id: 'C01', m: [18000,18000,18000,20000,20000,20000,22000,22000,22000,24000,24000,24000,26000] },
  { id: 'C02', m: [12000,12000,12000,12000,14000,14000,14000,14000,16000,16000,16000,16000,18000] },
  { id: 'C03', m: [8000,8000,8000,8000,8000,8000,9500,9500,9500,9500,9500,9500,11000] },
  { id: 'C04', m: [6000,6000,6000,6000,6000,4500,4500,4500,4500,4500,4500,4500,4500] },
  { id: 'C05', m: [5000,5000,5000,0,0,0,0,0,0,0,0,0,0] },
  { id: 'C06', m: [4500,4500,4500,4500,4500,4500,4500,4500,4500,4500,3500,3500,3500] },
  { id: 'C07', m: [3500,3500,0,0,0,0,3500,3500,3500,3500,3500,3500,3500] },
  { id: 'C08', m: [3000,3000,3000,3000,3000,3000,3000,3000,3000,0,0,0,0] },
  { id: 'C09', m: [0,0,0,0,10000,10000,10000,10000,10000,10000,12000,12000,12000] },
  { id: 'C10', m: [0,0,0,0,0,0,5500,5500,5500,5500,5500,5500,6500] },
  { id: 'C11', m: [0,0,0,0,0,0,0,0,0,0,5000,5000,5000] },
  { id: 'C12', m: [0,0,0,0,0,0,0,0,0,0,0,4500,4500] },
  { id: 'C13', m: [0,0,0,0,0,0,0,0,0,0,0,0,4000] },
  { id: 'C14', m: [0,0,0,0,0,0,0,0,0,0,0,0,3500] },
];

const ever = new Set(), prev = new Map();
const wf = months.map((m, i) => {
  let beg = 0, nw = 0, exp = 0, rea = 0, con = 0, chu = 0, end = 0, nL = 0;
  for (const a of accts) {
    const p = prev.get(a.id) || 0, cur = Math.round(a.m[i] * 100);
    beg += p; end += cur;
    if (p === 0 && cur > 0) { if (!ever.has(a.id)) { nw += cur; nL++; ever.add(a.id); } else rea += cur; }
    else if (p > 0 && cur === 0) chu += p;
    else if (cur > p) exp += cur - p;
    else if (cur < p) con += p - cur;
    prev.set(a.id, cur);
  }
  return { m, beg, nw, exp, rea, con, chu, end, drift: end - (beg + nw + exp + rea - con - chu), nL };
});

const coh = accts.filter((a) => a.m[0] > 0);
const baseC = coh.reduce((s, a) => s + a.m[0] * 100, 0), endNrrC = coh.reduce((s, a) => s + a.m[12] * 100, 0);
const endGrrC = coh.reduce((s, a) => s + Math.min(a.m[12], a.m[0]) * 100, 0);
const ttmNrr = r2((endNrrC / baseC) * 100), trueGrr = r2((endGrrC / baseC) * 100), naiveGrr = Math.min(100, ttmNrr);

const post = wf.slice(1), sum = (k) => post.reduce((s, x) => s + x[k], 0);
const quickRatio = r2((sum('nw') + sum('exp') + sum('rea')) / (sum('con') + sum('chu')));
const avgChurn = post.reduce((s, x) => s + (x.con + x.chu) / x.beg, 0) / post.length;

const act = accts.map((a) => ({ id: a.id, c: a.m[12] * 100 })).filter((a) => a.c > 0).sort((a, b) => b.c - a.c);
const endMrr = wf[12].end, endArr = endMrr * 12;
const topN = (n) => r2((act.slice(0, n).reduce((s, x) => s + x.c, 0) / endMrr) * 100);
const hhi = Math.round(act.reduce((s, x) => s + ((x.c / endMrr) * 100) ** 2, 0));

const q4Arr = (wf[12].end - wf[9].end) * 12, q4Logos = wf.slice(-3).reduce((s, x) => s + x.nL, 0);
const smC=24e6, burnC=28.5e6, gm=0.82, fcf=-18.0;
const yoy=r2(((wf[12].end-wf[0].end)/wf[0].end)*100), r40=r2(yoy+fcf);
const magic=r2(q4Arr/smC), burnMult=r2(burnC/q4Arr);
const arpa=Math.round(endMrr/act.length), cac=Math.round(smC/q4Logos), gmArpa=Math.round(arpa*gm);
const denom=Math.max(avgChurn,0.005), gmLtv=Math.round(gmArpa/denom), rawLtv=Math.round(arpa/denom);

console.log('WF:',{start:$(wf[0].end),end:$(endMrr),arr:$(endArr),drift:$(Math.max(...wf.map((x)=>Math.abs(x.drift)))),
  fy:{nw:$(sum('nw')),exp:$(sum('exp')),rea:$(sum('rea')),con:$(sum('con')),chu:$(sum('chu'))},
  q4:wf.slice(-3).map((x)=>({m:x.m,beg:$(x.beg),nw:$(x.nw),exp:$(x.exp),con:$(x.con),end:$(x.end),drift:$(x.drift)}))});
console.log('RET:',{base:$(baseC),endNrr:$(endNrrC),endGrr:$(endGrrC),ttmNrr,trueGrr,naiveGrr,hiddenPts:r2(naiveGrr-trueGrr),quickRatio,avgChurnPct:r2(avgChurn*100)});
console.log('CONC:',{logos:act.length,top1:topN(1),top5:topN(5),top10:topN(10),hhi});
console.log('UNIT:',{yoy,r40,q4Arr:$(q4Arr),q4Logos,magic,burnMult,arpa:$(arpa),cac:$(cac),gmArpa:$(gmArpa),gmLtv:$(gmLtv),rawLtv:$(rawLtv),ltvCac:r2(gmLtv/cac),payback:r2(cac/gmArpa)});
```

## 4. Verified 2026 SaaS Waterfall, Cohort & Investor Diligence Tie-Out

**FY 2026 Integer-Cent MRR/ARR Waterfall (`Max Drift: $0.00`):**

| Period | Beg. MRR | New | Expansion | Reactiv. | Contraction | Churn | Ending MRR | Drift |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **2026-10** | `$77,500.00` | `$5,000.00` | `$2,000.00` | `$0.00` | `$1,000.00` | `$0.00` | `$83,500.00` | **`$0.00`** |
| **2026-11** | `$83,500.00` | `$4,500.00` | `$0.00` | `$0.00` | `$0.00` | `$0.00` | `$88,000.00` | **`$0.00`** |
| **2026-12** | `$88,000.00` | `$7,500.00` | `$6,500.00` | `$0.00` | `$0.00` | `$0.00` | **`$102,000.00`** | **`$0.00`** |
| **FY 2026** | **`$60,000.00`** | **`$32,500.00`** | **`$20,000.00`** | **`$3,500.00`** | **`$2,500.00`** | **`$11,500.00`** | **`$102,000.00`** | **`$0.00`** |

- **Naive vs. True Per-Customer GRR (`2025-12` Cohort, `$60,000.00` Base):** Ending cohort MRR reaches `$66,500.00` (**TTM NRR = `110.83%`**). Naive cohort GRR caps `$66,500.00 / $60,000.00` at **`100.00%`**, masking `$10,500.00` of churn and contraction behind `$17,000.00` of upsells. Per-customer Month-0 capping yields `$49,500.00 / $60,000.00` = **`82.50%` True TTM GRR**—exposing **`17.50` pts** of hidden churn.
- **Concentration & HHI (`12` Logos, `$1,224,000.00` ARR):** Top-1 **`25.49%`** (`> 15%` single-account risk flag), Top-5 **`72.06%`**, Top-10 **`93.14%`**, **`HHI = 1,370`**.

| Metric | Inputs | Output | Benchmark |
| :--- | :--- | ---: | :--- |
| **Quick Ratio** | `($32.5K + $20K + $3.5K) / ($2.5K + $11.5K)` | **`4.00x`** | Top Quartile (`>= 4.0x`) |
| **Rule of 40** | `70.00%` YoY Growth + `(-18.00%)` FCF | **`52.00%`** | Top Quartile (`>= 40%`) |
| **Magic Number** | `$294,000.00` Q4 Net New ARR / `$240K` Q3 S&M | **`1.23x`** | Efficient (`>= 1.0x`) |
| **Burn Multiple** | `$285,000.00` Q4 Burn / `$294,000.00` ARR | **`0.97x`** | Best-in-Class (`<= 1.0x`) |
| **GM LTV:CAC / Payback** | `$8,500.00` ARPA × `82%` (`$6,970.00`) / `1.84%` vs. `$60K` CAC | **`6.31x` / `8.61` mo** | `$378,719.52` LTV (vs. `$461,853.07` raw) |

> *Disclaimer: Technical B2B SaaS MRR/ARR waterfall, cohort retention, and unit economics engineering reference only—not CPA, ASC 606 GAAP revenue recognition, valuation, or investment advice. Reconcile MRR bridges against audited ASC 606 revenue with a qualified CPA or QoE advisor.*

*Author disclosure: I maintain the zero-dependency MIT CLI [saas-mrr-cohort-nrr-cli](https://github.com/hanzili/saas-mrr-cohort-nrr-cli) and browser-local workbench [SaaSMetricsSheet](https://saasmetrics.hanzilla.co) running these integer-cent MRR waterfalls, per-customer capped GRR cohorts, HHI concentration, and Rule of 40 models client-side.*
