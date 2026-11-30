---
title: 'Building a Zero-Upload AP 3-Way Match, Fuzzy Duplicate & Benford’s Law Audit Engine in Node.js'
published: true
tags: [nodejs, accounting, security, fintech]
description: 'Engineering spec for local AP controls in Node.js: PO/GRN/Invoice 3-way match tolerance bands, 3-pass duplicate invoice normalization (-R, leading zeros, transposed digits), split-PO threshold evasion clustering, and Benford’s Law Chi-Square & Nigrini MAD forensics.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/16-ap-three-way-match-duplicate-invoice-benfords-law-math.md'
---

Accounts Payable (AP) leakage slips through gaps between Purchase Orders (PO), warehouse Goods Receipt Notes (GRN), and vendor invoices. ERP duplicate checks catch identical invoice strings, yet pay **`INV-004402-R`** three days after **`INV-4402`**, miss transposed digits (**`INV-7824`** vs. **`INV-7842`**), and ignore three `$9K` consulting bills spaced 48 hours apart to evade a `$10,000` VP approval cap. Running 3-way matching, fuzzy deduplication, split-PO clustering, and **Benford's Law** digit forensics locally in Node.js keeps vendor banking files and unit pricing off third-party clouds.

## 1. 3-Way Match Precedence, 3-Pass Duplicates & Split-PO Clustering

Evaluate incoming invoices in strict order—running **duplicate blocking first** so a re-billed invoice never enters partial-payment logic:

```text
Incoming Invoice
 ├─ 1. 3-Pass Duplicate Gate (vendor normalized: strip Inc/LLC/Corp/Co)
 │    ├─ Pass 1 EXACT_DUPLICATE:     normId(a) === normId(b) [uppercase, strip punct & leading 0s]
 │    ├─ Pass 2 FUZZY_INVOICE_ID:    <=1% amt diff AND (canonRoot match [strip INV/-R/O→0] OR Lev <= 2)
 │    └─ Pass 3 SAME_VENDOR_WINDOW:  exact amount (<= $0.01) within ±14d under different invoice IDs
 ├─ 2. PO & Aggregated GRN Sum       ──► NO_PO_EXCEPTION / MISSING_RECEIPT_HOLD (block 100%)
 ├─ 3. Quantity Gate: BilledQty > Σ(GRN Qty) × (1 + qtyTol%) ──► QTY_OVERBILL_HOLD (block unreceived)
 ├─ 4. Price Gate: Var$ > 0 AND Var% > priceTol% AND Var$ > priceTol$ ──► PRICE_VARIANCE_HOLD
 └─ 5. Within All Bands              ──► AUTO_APPROVE (100%)
```

Two controls cut false positives: (1) **aggregate partial GRNs by `PO` (or `PO::SKU`)** before comparing quantities (`60 + 40 = 100` received), and (2) enforce **dual price tolerance (`> 2.0%` AND `> $50.00`)** so small dollar drift auto-approves while material price hikes hold. For **Split-PO approval-threshold evasion**, filter per-vendor invoices inside the **80%–99.99% band** (`$8,000 <= amt < $10,000`) and sweep a **7-day sliding window**; any cluster of `>= 2` invoices summing above `$10,000` flags deliberate cap evasion.

## 2. Benford's Law First-Digit Forensics (`χ²` & Nigrini `MAD`)

Natural AP ledgers follow **Newcomb–Benford's Law**, where leading digit `d ∈ {1..9}` occurs with probability:

$$P(d) = \log_{10}\!\left(1 + \frac{1}{d}\right)$$

Expected frequencies drop from **`30.10%`** (`d=1`) to **`4.58%`** (`d=9`). Threshold evasion below `$10,000` spikes digits `8` and `9`. Test conformity with:
- **Per-digit `Z`-stat (continuity-corrected):** `max(0, |obsP - expP| - 1/(2N)) / sqrt(expP(1 - expP) / N)` (`>= 1.96` flags at `α = 0.05`).
- **Pearson Chi-Square (`df = 8`):** `χ² = Σ (Obs_d - Exp_d)² / Exp_d`, critical **`15.507`** (`α = 0.05`) / **`20.090`** (`α = 0.01`).
- **Nigrini Mean Absolute Deviation (`MAD`):** `MAD = (1/9) Σ |obsP_d - expP_d|` (sample-size-invariant): **`<= 0.0060`** Close, **`<= 0.0120`** Acceptable, **`<= 0.0150`** Marginally Acceptable, **`> 0.0150`** **Nonconforming**.

## 3. Runnable Node.js AP Control & Benford Forensics Engine

```javascript
// node --input-type=module
const r2 = n => Math.round((n + Number.EPSILON) * 100) / 100;
const nV = s => s.toLowerCase().replace(/\b(inc|llc|corp|ltd|co)\b\.?/g,'').replace(/[^a-z0-9]/g,'');
const nId = s => s.toUpperCase().replace(/[^A-Z0-9]/g,'').replace(/^0+/,'');
const canon = s => nId(s).replace(/^(INV|BILL)/,'').replace(/(REV|DUP|R1|R|A)$/,'').replace(/O/g,'0').replace(/[IL]/g,'1').replace(/^0+/,'');
const days = (a,b) => Math.round(Math.abs(Date.parse(b)-Date.parse(a))/864e5);
const lev = (a,b) => {
  const dp = Array.from({length:a.length+1},(_,i)=>Array.from({length:b.length+1},(_,j)=>!i?j:!j?i:0));
  for (let i=1;i<=a.length;i++) for (let j=1;j<=b.length;j++)
    dp[i][j] = a[i-1]===b[j-1] ? dp[i-1][j-1] : 1+Math.min(dp[i-1][j],dp[i][j-1],dp[i-1][j-1]);
  return dp[a.length][b.length];
};

export function auditAP(pos, grns, invs, c={pPct:2,pDol:50,qPct:0,dupD:14,levMax:2,cap:10000,flr:0.8,sD:7}) {
  const srt = [...invs].sort((a,b)=>Date.parse(a[4])-Date.parse(b[4])), dupM = new Map(), dups = [];
  for (let i=0;i<srt.length;i++) for (let j=i+1;j<srt.length;j++) {
    const a=srt[i], b=srt[j]; if (dupM.has(b[0])||nV(a[2])!==nV(b[2])) continue;
    const n1=nId(a[1]), n2=nId(b[1]), gap=days(a[4],b[4]), diff=Math.abs(a[7]-b[7]), d=lev(n1,n2);
    const kind = n1===n2 ? 'EXACT_DUPLICATE'
      : (((canon(a[1]).length>=3&&canon(a[1])===canon(b[1]))||(d>0&&d<=c.levMax&&Math.min(n1.length,n2.length)>=4))&&diff/a[7]<=0.01) ? 'FUZZY_INVOICE_ID'
      : (diff<=0.01&&gap<=c.dupD) ? 'SAME_VENDOR_AMOUNT_WINDOW' : null;
    if (kind) { const f={kind,a:a[1],b:b[1],gap,d,blk:b[7]}; dups.push(f); dupM.set(b[0],f); }
  }
  const poM = new Map(pos.map(p=>[p[0],p])), grnQ = new Map();
  for (const [po,q] of grns) grnQ.set(po,(grnQ.get(po)||0)+q);
  const match = invs.map(([id,n,,po,,q,p,a]) => {
    const r=poM.get(po), rcv=grnQ.get(po)||0;
    if (dupM.has(id)) return {n,st:'DUPLICATE_BLOCK',app:0,blk:a};
    if (!r) return {n,st:'NO_PO_EXCEPTION',app:0,blk:a};
    if (rcv<=0) return {n,st:'MISSING_RECEIPT_HOLD',app:0,blk:a};
    if (q>rcv*(1+c.qPct/100)+1e-6) { const blk=r2((q-rcv)*p); return {n,st:'QTY_OVERBILL_HOLD',app:r2(a-blk),blk}; }
    const pv=r2((p-r[2])*q), pp=r2(((p-r[2])/r[2])*100);
    if (pv>0&&pp>c.pPct&&pv>c.pDol) return {n,st:'PRICE_VARIANCE_HOLD',app:r2(a-pv),blk:pv};
    return {n,st:'AUTO_APPROVE',app:a,blk:0};
  });
  const byV = new Map(), splits = [];
  for (const x of srt) if (x[7]>=c.cap*c.flr&&x[7]<c.cap) { const k=nV(x[2]); byV.set(k,[...(byV.get(k)||[]),x]); }
  for (const [,ls] of byV) for (let i=0;i<ls.length;) {
    const cl=[ls[i]]; let j=i+1; while (j<ls.length&&days(ls[i][4],ls[j][4])<=c.sD) cl.push(ls[j++]);
    const sum=r2(cl.reduce((s,x)=>s+x[7],0));
    if (cl.length>=2&&sum>c.cap) { splits.push({v:cl[0][2],cnt:cl.length,span:days(cl[0][4],cl.at(-1)[4]),sum,over:r2(sum-c.cap)}); i=j; } else i++;
  }
  const tot = {billed:r2(invs.reduce((s,x)=>s+x[7],0)),app:r2(match.reduce((s,x)=>s+x.app,0)),blk:r2(match.reduce((s,x)=>s+x.blk,0))};
  return {tot,match,dups,splits};
}

export function benford(amts) {
  const cnt=Array(10).fill(0); let n=0, chi2=0, madS=0;
  for (const a of amts) { const d=Number(Math.abs(a).toFixed(2).replace(/^0+/,'').replace('.','')[0]); if (d>=1&&d<=9){cnt[d]++;n++;} }
  const rows = Array.from({length:9},(_,i)=>{
    const d=i+1, ep=Math.log10(1+1/d), ec=n*ep, oc=cnt[d], op=oc/n, cc=Math.pow(oc-ec,2)/ec;
    const z=Math.max(0,Math.abs(op-ep)-1/(2*n))/Math.sqrt((ep*(1-ep))/n);
    chi2+=cc; madS+=Math.abs(op-ep);
    return {d,oc,opPct:r2(op*100),ec:r2(ec),epPct:r2(ep*100),dev:r2((op-ep)*100),z:r2(z),cc:r2(cc)};
  });
  const mad=Number((madS/9).toFixed(4));
  return {n,chi2:r2(chi2),mad,status:mad>0.015?'Nonconforming':mad>0.012?'Marginal':mad>0.006?'Acceptable':'Close',rows};
}

// [po,qty,price] / [id,num,vendor,po,date,qty,price,amt]
const pos = [['PO-101',100,42],['PO-102',50,120],['PO-103',200,25],['PO-104',80,65],['PO-105',40,90]];
const grns = [['PO-101',60],['PO-101',40],['PO-102',50],['PO-103',170],['PO-104',80]];
const invs = [
  [1,'INV-4402','Apex Industrial LLC','PO-101','2026-10-02',100,42.6,4260],
  [2,'INV-004402-R','Apex Industrial, Inc.','PO-101','2026-10-05',100,42.6,4260],
  [3,'INV-7824','Kestrel Precision Co','PO-102','2026-10-03',50,128,6400],
  [4,'INV-7842','Kestrel Precision','PO-102','2026-10-09',50,128,6400],
  [5,'BILL-910','Vanguard Packaging','PO-103','2026-10-04',200,25,5000],
  [6,'INV-5510','Northstar Logistics','PO-104','2026-10-06',80,65,5200],
  [7,'inv5510','Northstar Logistics LLC','PO-104','2026-10-10',80,65,5200],
  [8,'NS-OCT-99','Northstar Logistics','PO-104','2026-10-15',80,65,5200],
  [9,'INV-6200','Summit Fasteners','PO-105','2026-10-08',40,90,3600],
  [10,'CONS-881','Meridian Advisory','','2026-10-10',1,9450,9450],
  [11,'CONS-884','Meridian Advisory LLC','','2026-10-12',1,9200,9200],
  [12,'CONS-889','Meridian Advisory','','2026-10-15',1,8850,8850],
];
console.log('AP:', auditAP(pos,grns,invs));
console.log('Benford:', benford([1120,1245,1380,1410,1520,1640,1730,1850,1920,1180,1290,1475,1610,1890,1340,2150,2340,2480,2610,2790,2850,2210,2540,2910,3120,3350,3580,3790,3240,3610,4180,4390,4620,4850,4260,5140,5420,5780,5290,6150,6480,6820,7190,7540,8120,8450,8690,8850,8910,8940,9120,9200,9380,9450,9610,9720,9810,9880,9920,9950]));
```

## 4. Verified Worked AP Batch (`$73,020` Billed) & 60-Invoice Benford Audit

Running the 12-invoice batch (`$73,020.00` billed) blocks **`$53,310.00`** and approves **`$19,710.00`** (`$9,460.00` clean auto-approve + `$10,250.00` clean partial portion):

| Invoice | Status | Approved | Blocked | Root Cause |
| :--- | :--- | ---: | ---: | :--- |
| `INV-4402` | `AUTO_APPROVE` | `$4,260.00` | `$0.00` | `+1.43%` within `2%` tol.; 2 GRNs = `100u` |
| `INV-004402-R` | `DUPLICATE_BLOCK` | `$0.00` | **`$4,260.00`** | Pass 2 root `4402` (`3d` gap) |
| `INV-7824` | `PRICE_VARIANCE_HOLD` | `$6,000.00` | **`$400.00`** | `$128` vs `$120` PO (`+6.67%`, `+$400 > $50`) |
| `INV-7842` | `DUPLICATE_BLOCK` | `$0.00` | **`$6,400.00`** | Pass 2 transposed (`Lev = 2`) |
| `BILL-910` | `QTY_OVERBILL_HOLD` | `$4,250.00` | **`$750.00`** | `200u` billed vs `170u` received (`+30u × $25`) |
| `INV-5510` | `AUTO_APPROVE` | `$5,200.00` | `$0.00` | Exact PO/GRN/Invoice match |
| `inv5510` | `DUPLICATE_BLOCK` | `$0.00` | **`$5,200.00`** | Pass 1 `EXACT_DUPLICATE` (`4d`) |
| `NS-OCT-99` | `DUPLICATE_BLOCK` | `$0.00` | **`$5,200.00`** | Pass 3 same vendor + `$5,200` (`9d <= 14d`) |
| `INV-6200` | `MISSING_RECEIPT_HOLD` | `$0.00` | **`$3,600.00`** | Zero GRN received on `PO-105` |
| `CONS-881/884/889` | `NO_PO_EXCEPTION` + **Split** | `$0.00` | **`$27,500.00`** | 3 bills in `5d` (`+$17,500` over `$10K`) |

**60-Invoice Benford Audit (`χ² = 24.14 > 20.090` at `α = 0.01`, Nigrini `MAD = 0.0377` — `Nonconforming`):**

| Digit | Obs. | Obs. `%` | Exp. | Exp. `%` | Var. `%` | `Z` | `χ²` |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `1` | `15` | `25.00%` | `18.06` | `30.10%` | `-5.10%` | `0.72` | `0.52` |
| `2` | `9` | `15.00%` | `10.57` | `17.61%` | `-2.61%` | `0.36` | `0.23` |
| `3` | `6` | `10.00%` | `7.50` | `12.49%` | `-2.49%` | `0.39` | `0.30` |
| `4` | `5` | `8.33%` | `5.81` | `9.69%` | `-1.36%` | `0.14` | `0.11` |
| `5` | `4` | `6.67%` | `4.75` | `7.92%` | `-1.25%` | `0.12` | `0.12` |
| `6` | `3` | `5.00%` | `4.02` | `6.69%` | `-1.69%` | `0.27` | `0.26` |
| `7` | `2` | `3.33%` | `3.48` | `5.80%` | `-2.47%` | `0.54` | `0.63` |
| **`8`** | **`6`** | **`10.00%`** | `3.07` | `5.12%` | **`+4.88%`** | `1.42` | `2.80` |
| **`9`** | **`10`** | **`16.67%`** | `2.75` | `4.58%` | **`+12.09%`** | **`4.17`** | **`19.17`** |

Digit `9` alone drives **`19.17`** of the `24.14` Chi-Square score (`Z = 4.17`), isolating the `$9,000–$9,999` threshold-evasion cluster immediately.

> *Disclaimer: Technical internal-control and forensic data-analysis reference only—not CPA, external audit, fraud-examination, or legal advice. Statistical Benford's Law anomalies and fuzzy duplicate flags indicate items for human review, not proof of fraud; confirm all payment holds against vendor statements and internal audit procedures.*

*Author disclosure: I maintain the zero-dependency MIT CLI [ap-3way-match-benford-cli](https://github.com/hanzili/ap-3way-match-benford-cli) and browser-local AP audit workspace [ThreeWayAP](https://apmatch.hanzilla.co) running these 3-way match, 3-pass duplicate, split-PO, and Benford's Law checks client-side.*
