---
title: 'Engineering a 2026 VICS 17-Digit BOL & Freight Audit Engine in JavaScript: GS1 Mod-10, 18-Tier NMFC Density, DOE Diesel FSC & Carrier Recovery Proof'
published: true
tags: [nodejs, logistics, freight, finance]
description: 'Deterministic 2026 VICS 17-digit Bill of Lading and LTL/FTL freight invoice audit engine in JavaScript: GS1 right-to-left 3-1 Modulo-10 check digit (and |a-b|=5 blind spot), PCF density across 18-tier NMFC classes (50-500), IEEE-754 guarded LTL/FTL DOE diesel FSC tables, detention overbilling, false re-class disputes, and normalized duplicate PRO recovery.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/40-2026-vics-17-digit-bol-gs1-mod10-nmfc-density-doe-fsc-audit-math.md'
---

**LTL and FTL carrier invoices** leak `3%–8%` of freight spend through four math bugs: computing the **VICS 17-digit BOL** GS1 Modulo-10 check digit left-to-right instead of **right-to-left `3-1`** (causing EDI 210 rejections); absorbing carrier re-weigh/re-class penalties without verifying **2026 18-tier NMFC PCF density (`Classes 50–500`)**; evaluating **DOE National Average Diesel Fuel Surcharge (FSC)** step tables with naive `Math.floor((doe - peg) / inc)` that drops a full step on IEEE-754 binaries like `(3.65 - 1.25) / 0.05 = 47.99999999999999`; and missing punctuated **duplicate PRO numbers**, paying twice or double-counting line variances. Auditing locally keeps tariff discounts and consignee lists private.

## 1. VICS 17-Digit GS1 Mod-10 & 2026 18-Tier NMFC Density Math

A **VICS Bill of Lading** number joins `16` data digits (GS1 Company Prefix + zero-padded shipper serial) with `1` **GS1 Modulo-10** check digit. Walking **right-to-left** (`pos 1..16`), odd positions take weight `3` and even positions take weight `1`:

$$S = \sum_{i=0}^{15} d_i \cdot w(16 - i), \qquad w(p) = \begin{cases} 3 & p \equiv 1 \pmod 2 \\ 1 & p \equiv 0 \pmod 2 \end{cases}, \qquad c = (10 - (S \bmod 10)) \bmod 10$$

Swapping adjacent digits $(a, b)$ shifts $S$ by $\pm 2(a - b)$, so GS1 Mod-10 catches **100% of single-digit typos** and every adjacent transposition **except** pairs with $|a - b| = 5$ (`0↔5`, `1↔6`, `2↔7`, `3↔8`, `4↔9`), where $2\cdot 5 \equiv 0 \pmod{10}$.

Under the **2026 18-tier NMFC density scale (`50–500`)**, pallet cube divides cubic inches by `1728` ($12^3$) and maps **PCF** downward (`50+→50`, `35→55`, `30→60`, `22.5→65`, `15→70`, `13.5→77.5`, `12→85`, `10.5→92.5`, `9→100`, `8→110`, `7→125`, `6→150`, `5→175`, `4→200`, `3→250`, `2→300`, `1→400`, `<1→500`):

$$\text{Cube}_{\text{tot}} = \frac{L \cdot W \cdot H}{1728} \cdot U, \qquad \text{PCF} = \frac{\text{Weight}_{\text{lbs}}}{\text{Cube}_{\text{tot}}}$$

```text
2026 VICS BOL & Carrier Freight Invoice Audit Pipeline
 ├─ 1. VICS BOL:   16-digit Prefix+Serial -> R-to-L 3-1 GS1 Mod-10 check digit (flags !=5 swaps)
 ├─ 2. Density:    Cube = (L*W*H/1728)*U -> PCF = Wt/Cube -> 18-Tier NMFC Class (50-500)
 ├─ 3. DOE FSC:    LTL Base% + Step%*floor((DOE-Peg+1e-9)/Inc) | FTL ((DOE-Peg)/MPG)*Miles
 └─ 4. Recovery:   Normalized PRO Dedup (100% reject) + Linehaul/FSC/Re-Class/Detention/Acc Proof
```

## 2. LTL/FTL DOE Fuel Surcharges, Detention & Recovery Proof

- **LTL `% of Linehaul` Step Table & IEEE-754 Guard:** `steps = Math.floor((doe - peg + 1e-9) / inc)` computes `BasePct + StepPct × steps`. At DOE `$3.65` (`$1.25` peg, `$0.05` step), `(3.65 - 1.25) / 0.05` equals `47.99999999999999`; `+1e-9` preserves step `48` (`39.0%`) instead of truncating to `47` (`38.5%`).
- **FTL `$/Mile` Linear Formula:** Truckload FSC pays `((DOE - BasePeg) / MPG) × Miles`, rounded once at invoice total.
- **False Re-Class & Detention Overbilling:** When verified PCF qualifies for Class `70` (`15.0` PCF) yet the carrier charges a Class `85` re-class fee (`billedClass > verifiedClass`), `100%` of the fee is recoverable. Detention bills only `max(0, WaitMin - FreeMin) / 60 × Rate/hr`.
- **Normalized Duplicate PRO Partitioning:** Canonicalizing `trim().toUpperCase().replace(/[^A-Z0-9]/g, '')` catches `pro-884 120-a` matching `PRO884120A`, setting `expected = $0.00` and `overcharge = 100%` billed without double-counting sub-variances (`TotalBilled - TotalExpected - TotalOvercharge === $0.00`).

## 3. Runnable Node.js 2026 VICS BOL & Freight Audit Engine

```javascript
// node --input-type=module
const r2 = (v) => Math.round((v+Number.EPSILON)*100)/100, r4 = (v) => Math.round((v+Number.EPSILON)*1e4)/1e4;
const $ = (v) => `$${r2(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})}`;
const normPro = (p) => p.trim().toUpperCase().replace(/[^A-Z0-9]/g,'');

const NMFC = [[50,50],[35,55],[30,60],[22.5,65],[15,70],[13.5,77.5],[12,85],[10.5,92.5],[9,100],[8,110],[7,125],[6,150],[5,175],[4,200],[3,250],[2,300],[1,400],[0,500]];
export const nmfcClass = (pcf) => (NMFC.find(([m])=>pcf>=m)??[0,500])[1];
export function gs1Check(b) {
  let s=0; for (let i=0;i<b.length;i++) s+=(b.charCodeAt(i)-48)*((b.length-i)%2===1?3:1);
  return { sum:s, check:(10-(s%10))%10 };
}
export const genVics = (pre,ser) => { const b16=(pre+ser.padStart(16-pre.length,'0')).slice(0,16), g=gs1Check(b16); return { bol:b16+g.check, ...g }; };
export const valVics = (raw) => { const c=raw.replace(/[\s-]/g,''); if (!/^\d{17}$/.test(c)) return { valid:false }; const exp=gs1Check(c.slice(0,16)).check, act=+c[16]; return { valid:exp===act, exp, act }; };
export const cubePcf = (u,l,w,h,wt) => { const c=(l*w*h)/1728, totC=c*u, pcf=totC>0?wt/totC:0; return { totC:r4(totC), pcf:r4(pcf), cls:nmfcClass(pcf) }; };
export const ltlFsc = (lh,doe,peg,inc,bP,sP) => { const naive=Math.floor((doe-peg)/inc), steps=Math.floor((doe-peg+1e-9)/inc), pct=r4(bP+sP*steps); return { naive, steps, pct, fsc:r2(lh*pct/100) }; };
export const ftlFsc = (mi,doe,peg,mpg) => { const pm=(doe-peg)/mpg; return { pm:r4(pm), fsc:r2(pm*mi) }; };
export const detFee = (w,f,rt) => { const m=Math.max(0,Math.round(w-f)); return { m, fee:r2((m/60)*rt) }; };

const bol=genVics('0841295','402918'), typoSwap=bol.bol.slice(0,14)+'81'+bol.bol[16];
const blind=genVics('0841295','402949'), blindMut=blind.bol.slice(0,14)+'94'+blind.bol[16];
const ieee=ltlFsc(1280,3.65,1.25,0.05,15,0.5);

const batch = [
  { id:'INV-101', pro:'PRO884120A', mode:'LTL', u:3, l:48, w:40, h:48, wt:2400, bCls:85, qLh:1280, bLh:1365, doe:3.65, peg:1.25, inc:0.05, bP:15, sP:0.5, bFsc:575.5, bRc:185, wait:105, free:120, dRt:80, bDet:0, bAcc:95, aAcc:0 },
  { id:'INV-102', pro:'FRT-551902', mode:'FTL', mi:740, qLh:2450, bLh:2450, doe:3.85, peg:1.25, mpg:6, bFsc:370, bRc:0, wait:165, free:120, dRt:80, bDet:240, bAcc:75, aAcc:75 },
  { id:'INV-103', pro:'pro-884 120-a', mode:'LTL', u:3, l:48, w:40, h:48, wt:2400, bCls:85, qLh:1280, bLh:1365, doe:3.65, peg:1.25, inc:0.05, bP:15, sP:0.5, bFsc:575.5, bRc:185, wait:105, free:120, dRt:80, bDet:0, bAcc:95, aAcc:0 },
];
const seen=new Map();
const audited = batch.map((x) => {
  const k=normPro(x.pro), dupOf=seen.get(k)??null; if (!dupOf) seen.set(k,x.id);
  const billed=r2(x.bLh+x.bFsc+x.bDet+x.bRc+x.bAcc);
  if (dupOf) return { id:x.id, status:'DUPLICATE', dupOf, billed, expected:0, over:billed };
  const dens=x.mode==='LTL'?cubePcf(x.u,x.l,x.w,x.h,x.wt):null;
  const fsc=x.mode==='LTL'?ltlFsc(x.qLh,x.doe,x.peg,x.inc,x.bP,x.sP):ftlFsc(x.mi,x.doe,x.peg,x.mpg);
  const det=detFee(x.wait,x.free,x.dRt), lhOv=Math.max(0,r2(x.bLh-x.qLh)), fscOv=Math.max(0,r2(x.bFsc-fsc.fsc));
  const rcOv=x.mode==='LTL'&&x.bRc>0&&x.bCls>dens.cls?r2(x.bRc):0;
  const detOv=Math.max(0,r2(x.bDet-det.fee)), accOv=Math.max(0,r2(x.bAcc-x.aAcc));
  const expected=r2(x.qLh+fsc.fsc+det.fee+(rcOv>0?0:x.bRc)+x.aAcc), over=r2(lhOv+fscOv+rcOv+detOv+accOv);
  return { id:x.id, mode:x.mode, dens, fsc, det, lhOv, fscOv, rcOv, detOv, accOv, billed, expected, over };
});
const totB=r2(audited.reduce((s,r)=>s+r.billed,0)), totE=r2(audited.reduce((s,r)=>s+r.expected,0)), totO=r2(audited.reduce((s,r)=>s+r.over,0));
console.log('VICS:', { bol, validOrig:valVics(bol.bol), typoSwap, validTypo:valVics(typoSwap), blind:blind.bol, blindMut, validBlind:valVics(blindMut) });
console.log('IEEE_STEP:', { rawDiv:(3.65-1.25)/0.05, ...ieee });
console.log('AUDIT:', audited);
console.log('SUMMARY:', { totB:$(totB), totE:$(totE), totO:$(totO), diff:$(r2(totB-totE-totO)), recovPct:r2((totO/totB)*100) });
```

## 4. Verified 2026 VICS BOL, FSC & Freight Recovery Tie-Out

**VICS 17-Digit GS1 Mod-10 & IEEE-754 Step-Boundary Proofs:**

| Check | Input | Output | Finding |
| :--- | :--- | :--- | :--- |
| **Valid VICS BOL** | Prefix `0841295` + Serial `402918` (`sum = 123`) | **`08412950004029187`** (`check = 7`) | `valid: true` (`exp === act === 7`) |
| **Caught Swap (`18→81`)** | `08412950004029817` (`\|1−8\| = 7 ≠ 5`) | `valid: false` (`exp = 1`, `act = 7`) | Rejected pre-EDI |
| **Blind Spot (`49→94`)** | `08412950004029491` → `08412950004029941` | `valid: true` (`exp === act === 1`) | `\|4−9\| = 5` requires scan |
| **IEEE-754 LTL FSC** | DOE `$3.65`, Peg `$1.25`, `$0.05` step (`$1,280` LH) | **`48` steps → `39%` = `$499.20`** | Naive `floor` drops to `47` (`47.99999999999999`) |

**Carrier Freight Audit Batch (`3` Invoices, `TotalBilled − TotalExpected − TotalOvercharge === $0.00`):**

| Invoice / PRO | Mode | Variance Breakdown | Billed | Expected | **Recoverable** |
| :--- | :---: | :--- | ---: | ---: | ---: |
| **`INV-101` (`PRO884120A`)** | LTL | `$85.00` LH + `$76.30` FSC (`39%`=`$499.20`) + `$185.00` False Class `85` (`15.0` PCF = Class `70`, `160` cu ft) + `$95.00` unauth. liftgate | `$2,220.50` | `$1,779.20` | **`$441.30`** |
| **`INV-102` (`FRT-551902`)** | FTL | `$49.33` FSC (`$0.4333/mi × 740` mi = `$320.67` vs. `$370.00`) + `$180.00` Detention (`45` min @ `$80/hr` = `$60.00` vs. `$240.00`) | `$3,135.00` | `$2,905.67` | **`$229.33`** |
| **`INV-103` (`pro-884 120-a`)** | LTL | **Normalized Duplicate PRO** matching `INV-101` (`100%` rejected, zero double-count) | `$2,220.50` | `$0.00` | **`$2,220.50`** |
| **Batch Total (`$0.00` Diff)** | All | **`38.16%`** total carrier recovery across `3` invoices | **`$7,576.00`** | **`$4,684.87`** | **`$2,891.13`** |

> *Disclaimer: Technical VICS BOL, GS1 Modulo-10, NMFC density, and DOE diesel FSC engineering reference only—not transportation legal, freight brokerage, hazmat compliance, or CPA advice. Confirm carrier-specific NMFC item exceptions, tariff rules, and 180-day 49 U.S.C. §13710(a)(3)(B) billing-dispute deadlines against executed carrier contracts.*

*Author disclosure: I maintain the zero-dependency MIT CLI [vics-bol-freight-fsc-audit-cli](https://github.com/hanzili/vics-bol-freight-fsc-audit-cli) and browser-local workbench [BillOfLadingSheet](https://bolsheet.hanzilla.co) running these VICS 17-digit check digits, 18-tier NMFC density lookups, DOE FSC tables, and carrier overcharge audits client-side.*
