---
title: 'Engineering a 2026 ISO AMT Crossover Point, §83(b) & QSBS §1202 Engine in JavaScript: Form 6251 Binary Search, P.L. 119-21 $40K SALT Trap & Form 8801 MTC'
published: true
tags: [nodejs, equity, tax, finance]
description: 'Deterministic 2026 startup equity tax engine in JavaScript: Regular Tax vs Form 6251 AMT ($90,100/$140,200 exemption, P.L. 119-21 $40K SALT Line 2a add-back, $500K/$1M phase-out, 26%/28% at $244,500), binary-search exact integer ISO AMT Crossover Point (AMT===0 at N, AMT>0 at N+1), Form 8801 MTC recovery, RSU 22% withholding gap, §83(b) §7503 roll-forward, and Classic vs P.L. 119-21 $15M QSBS §1202.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/41-2026-iso-amt-crossover-point-form-6251-83b-qsbs-1202-math.md'
---

**Startup equity spreadsheets** fail across four 2026 tax bugs: approximating the **ISO AMT Crossover Point** linearly instead of running an exact integer binary search over **IRS Form 6251**—missing how **P.L. 119-21**'s expanded **`$40,000` SALT cap** creates a massive **Line 2a add-back** that collapses zero-AMT exercise room; mismodeling Form 6251's **`$500K`/`$1M`** exemption phase-out and **`26%/28%`** breakpoint (`$244,500`) alongside **Form 8801 MTC** recovery; ignoring the **`22%` supplemental withholding gap** on **RSU/NSO** vests; and missing **IRC §83(b)** `30`-day **§7503** holiday roll-forwards or **P.L. 119-21**'s tiered `3/4/5`-year **`$15M` QSBS §1202** exclusion. Modeling locally keeps 409A valuations, W-2 wages, and grant letters private.

## 1. 2026 Form 6251 AMT, P.L. 119-21 `$40K` SALT Trap & Binary-Search Crossover

Under **Rev. Proc. 2025-32** and **P.L. 119-21 (OBBBA)** for 2026, **Form 6251** builds **AMTI** from Regular Taxable Income plus **Line 2a** (SALT deducted if itemizing, or the `$16,100`/`$32,200` standard deduction) plus **Line 2i** (ISO bargain element $N(\text{FMV}_{409\text{A}} - K)$). Because P.L. 119-21 lifts the SALT cap to **`$40,000`** (`30%` phase-down above `$500K` MAGI to `$10K`), itemizers simultaneously cut Regular Tax and inflate Line 2a, compressing AMT headroom sharply.

Form 6251 subtracts the 2026 exemption (**`$90,100`** Single / **`$140,200`** MFJ), phased out above **`$500,000`** Single / **`$1,000,000`** MFJ at slope $\alpha \in \{0.25, 0.50\}$ (`25%` classic vs. `50%` OBBBA). Tentative Minimum Tax (**TMT**) taxes excess at **`26%`** up to **`$244,500`** and **`28%`** above:

$$\text{AMTI}(N) = Y_{\text{reg}} + A_{\text{2a}} + N(\text{FMV} - K), \qquad E(N) = \max\!\big(0,\; E_0 - \alpha\max(0, \text{AMTI}(N) - P_0)\big)$$

$$\text{AMT}(N) = \max\!\big(0,\; \text{TMT}(\text{AMTI}(N) - E(N)) - T_{\text{reg}}\big) \implies N^* = \max\{N \in \mathbb{Z}_{\ge 0} : \text{AMT}(N) = 0\}$$

Monotonicity in integer shares $N$ guarantees exact convergence via binary search to `AMT(N*) === $0.00` and `AMT(N* + 1) > $0.00`.

```text
2026 Startup Equity, Form 6251 AMT, §83(b) & QSBS §1202 Pipeline
 ├─ 1. Form 6251:  Regular Tax vs TMT ($90.1K/$140.2K Ex., $40K SALT Add-Back, 26%/28% @ $244.5K)
 ├─ 2. Crossover:  Exact integer binary search -> AMT(N*) === $0.00 and AMT(N* + 1) > $0.00
 ├─ 3. MTC & RSU:  Form 8801 MTC Recovery (Cushion + 26% Sale Boost) | 22% RSU Withholding Gap
 └─ 4. §83(b)/1202: 30-Day §7503 Roll-Forward | Classic ($10M/5yr) vs P.L. 119-21 ($15M 3/4/5yr)
```

## 2. Form 8801 MTC, RSU `22%` Gap, §83(b) §7503 & QSBS §1202

- **Form 8801 MTC Recovery:** ISO AMT generates a credit carryforward recovered up to `RegularTax - TMT` annually. A **Qualifying Disposition** (`> 2` yrs from grant, `> 1` yr from exercise) creates a negative AMT basis adjustment unlocking `~26% × BargainElement` of extra recovery room.
- **RSU/NSO `22%` Gap & 2026 FICA:** Employers withhold flat **`22%`** up to `$1M` YTD supplemental wages (`37%` above) while stacked W-2 + vest income hits `32%–35%` brackets. OASDI (`6.2%`) caps at **`$184,500`**, while Medicare (`1.45%`) and Additional Medicare (`0.9% > $200K/$250K`) stay uncapped.
- **IRC §83(b) §7503 Roll-Forward:** If Day `30` after transfer lands on Saturday, Sunday, or a federal holiday, **§7503** rolls the statutory deadline to the next business day.
- **Classic vs. P.L. 119-21 QSBS §1202:** Pre-`2025-07-05` stock uses a `5`-year cliff (`$10M` / `$50M` gross assets). Post-`2025-07-04` stock lifts caps to **`$15M`** / `$75M` with **`50%` (`3` yr)**, **`75%` (`4` yr)**, and **`100%` (`5` yr)** tiers—while non-conforming **California** still taxes `100%` at `13.3%`.

## 3. Runnable Node.js 2026 ISO AMT, §83(b) & QSBS Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n+Number.EPSILON)*100)/100;
const $ = (n) => `$${r2(n).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})}`;

const STD={single:16100,mfj:32200}, AMT_EX={single:90100,mfj:140200}, AMT_PO={single:5e5,mfj:1e6}, NIIT={single:2e5,mfj:25e4};
const ORD={single:[[12400,.1],[50400,.12],[105700,.22],[201775,.24],[256225,.32],[640600,.35],[Infinity,.37]],mfj:[[24800,.1],[100800,.12],[211400,.22],[403550,.24],[512450,.32],[768700,.35],[Infinity,.37]]};
const LTCG={single:[49450,545500],mfj:[98900,613700]};

const ordTax = (inc,st) => { let p=0,t=0; for (const [u,r] of ORD[st]) { if (inc<=p) break; t+=(Math.min(inc,u)-p)*r; p=u; } return r2(t); };
const ltcgTax = (b,g,st) => { if (g<=0) return 0; const [z,f]=LTCG[st], z0=Math.min(g,Math.max(0,z-b)), rm=g-z0, f15=Math.min(rm,Math.max(0,f-Math.max(b,z))); return r2(f15*.15+Math.max(0,rm-f15)*.2); };

export function calc2026(p, bargain=0) {
  const agi=r2(p.w2+(p.ltcg||0)), saltCap=Math.max(1e4,r2(4e4-Math.max(0,agi-5e5)*.3));
  const saltDed=Math.min(p.saltPaid,saltCap), item=r2(saltDed+p.otherItem), std=STD[p.st];
  const useItem=p.mode==='std'?false:item>std, regTaxable=Math.max(0,r2(agi-(useItem?item:std)));
  const regTax=ordTax(regTaxable,p.st), addBack=useItem?saltDed:std, amti=r2(regTaxable+addBack+bargain);
  const exRed=Math.min(AMT_EX[p.st],r2(Math.max(0,amti-AMT_PO[p.st])*(p.obbba50?.5:.25)));
  const exAllow=Math.max(0,r2(AMT_EX[p.st]-exRed)), amtEx=Math.max(0,r2(amti-exAllow));
  const tmt=r2(amtEx<=244500?amtEx*.26:244500*.26+(amtEx-244500)*.28);
  return { agi, addBack, regTaxable, regTax, amti, exAllow, tmt, amt:Math.max(0,r2(tmt-regTax)) };
}
export function solveCrossover(p, strike, fmv, vested) {
  const sp=r2(fmv-strike), f=(n)=>calc2026(p,r2(n*sp));
  let lo=0, hi=Math.max(vested,1000); while (f(hi).amt<=0) { lo=hi; hi*=2; }
  while (lo<hi) { const m=Math.floor((lo+hi+1)/2); if (f(m).amt<=0) lo=m; else hi=m-1; }
  return { n:lo, atN:f(lo), atN1:f(lo+1) };
}

const prof={st:'single',w2:225e3,saltPaid:42e3,otherItem:18e3,obbba50:false};
const cxItem=solveCrossover(prof,2.5,18.5,25e3), cxStd=solveCrossover({...prof,mode:'std'},2.5,18.5,25e3);
const full25=calc2026(prof,25e3*16), full50=calc2026({...prof,obbba50:true},25e3*16);

const ex15=calc2026(prof,15e3*16), base0=calc2026(prof,0), cush=Math.max(0,r2(base0.regTax-base0.tmt));
let rem=ex15.amt, mtc=[];
for (let y=1;y<=4&&rem>.01;y++) { const rm=r2(cush+(y===2?24e4*.26:0)), rec=Math.min(rem,rm); mtc.push({yr:2026+y,beg:$(rem),rm:$(rm),rec:$(rec),end:$(rem-rec)}); rem=r2(rem-rec); }

const rsu=18e4, incFed=r2(calc2026({...prof,w2:225e3+rsu},0).regTax-base0.regTax), supp22=r2(rsu*.22);
const oasdi=r2(Math.min(rsu,Math.max(0,184500-225e3))*.062), med=r2(rsu*.0145), addMed=r2(rsu*.009);

const hols=new Set(['2026-01-01','2026-01-19','2026-02-16','2026-05-25','2026-06-19','2026-07-03','2026-09-07','2026-10-12','2026-11-11','2026-11-26','2026-12-25']);
const roll83b = (ymd) => {
  const [y,m,d]=ymd.split('-').map(Number), raw=new Date(Date.UTC(y,m-1,d+30)), a=new Date(raw);
  while (a.getUTCDay()===0||a.getUTCDay()===6||hols.has(a.toISOString().slice(0,10))) a.setUTCDate(a.getUTCDate()+1);
  return { t:ymd, raw30:raw.toISOString().slice(0,10), dl:a.toISOString().slice(0,10) };
};
const qsbs = (post,yrs,g=18e6,b=1e5) => {
  const tier=post?(yrs>=5?1:yrs>=4?.75:yrs>=3?.5:0):(yrs>=5?1:0), cap=Math.max(post?15e6:1e7,b*10);
  const excl=r2(Math.min(g,cap)*tier), tg=r2(g-excl);
  const ft=(x)=>r2(ltcgTax(base0.regTaxable,x,'single')+Math.min(x,Math.max(0,base0.agi+x-NIIT.single))*.038);
  const noQ=ft(g), wQ=ft(tg);
  return { reg:post?'P.L.119-21':'Classic', yrs, pct:tier*100, excl:$(excl), tg:$(tg), wQ:$(wQ), sav:$(noQ-wQ), ca:$(g*.133) };
};

console.log('CX_ITEM:',{n:cxItem.n,sp:$(cxItem.n*16),reg:$(cxItem.atN.regTax),tmt:$(cxItem.atN.tmt),amtN:$(cxItem.atN.amt),amtN1:$(cxItem.atN1.amt)});
console.log('CX_STD:',{n:cxStd.n,sp:$(cxStd.n*16),reg:$(cxStd.atN.regTax),tmt:$(cxStd.atN.tmt),amtN:$(cxStd.atN.amt),amtN1:$(cxStd.atN1.amt)});
console.log('FULL25K:',{amti:$(full25.amti),ex25:$(full25.exAllow),amt25:$(full25.amt),ex50:$(full50.exAllow),amt50:$(full50.amt),delta:$(full50.amt-full25.amt)});
console.log('MTC15K:',{amt15k:$(ex15.amt),cush:$(cush),mtc});
console.log('RSU:',{incFed:$(incFed),supp22:$(supp22),gap:$(incFed-supp22),oasdi:$(oasdi),med:$(med),addMed:$(addMed)});
console.log('SEC83B:',[roll83b('2026-06-04'),roll83b('2026-08-08')]);
console.log('QSBS:',[qsbs(false,3.5),qsbs(false,5.1),qsbs(true,3.5),qsbs(true,4.2),qsbs(true,5.1)]);
```

## 4. Verified 2026 ISO AMT, RSU, §83(b) & QSBS Tie-Out

**Form 6251 ISO AMT Crossover (`$225K` W-2, Single, `$16.00/sh` Spread, `25,000` Vested ISOs):**

| Scenario | Line 2a Add-Back | Crossover `N*` | Spread | Reg Tax vs. TMT | AMT at `N*` / `N*+1` |
| :--- | ---: | :---: | ---: | :--- | :--- |
| **Itemized (`$40K` SALT + `$18K`)** | **`$40,000.00`** | **`549` sh** | `$8,784.00` | `$32,678.00` vs. `$32,677.84` | **`$0.00`** / **`$4.00`** |
| **Standard (`$16,100`)** | `$16,100.00` | **`1,978` sh** | `$31,648.00` | `$43,304.00` vs. `$43,302.48` | **`$0.00`** / **`$2.64`** |
| **Full `25K` (`25%` vs. `50%` PO)** | `$40,000.00` | AMTI `$607,000.00` | `$400,000.00` | Ex. `$63,350.00` vs. `$36,600.00` | **`$114,654.00`** vs. **`$122,144.00`** (`+$7,490.00`) |

- **Form 8801 MTC (`15K` ISOs, `$240K` Spread):** Exercise creates **`$62,364.00`** AMT credit; `2027` recovers **`$2,284.00`** (ending **`$60,080.00`**), and `2028` qualifying sale opens **`$64,684.00`** room to recover the entire **`$60,080.00`** to **`$0.00`**.
- **RSU `22%` Gap (`$180K` Vest on `$225K` W-2):** Flat `22%` withholds **`$39,600.00`** vs. **`$57,541.25`** incremental federal tax—a **`$17,941.25`** gap (`$0.00` OASDI, `$2,610.00` Medicare, `$1,620.00` Add. Medicare).
- **IRC §83(b) §7503 Roll-Forward:** `2026-06-04` (`Day 30 = 2026-07-04` Sat) → **`2026-07-06`** (Mon); `2026-08-08` (`Day 30 = 2026-09-07` Labor Day) → **`2026-09-08`** (Tue).

**Classic (`$10M`) vs. P.L. 119-21 (`$15M`) QSBS §1202 (`$18M` Gain, `$100K` Basis, Single):**

| Regime & Hold | Tier | Excluded Gain | Taxable Gain | Federal Tax | **Fed. Saved** | CA Tax (`13.3%`) |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **Classic (`3.5` yrs)** | `0%` | `$0.00` | `$18,000,000.00` | `$4,265,075.00` | `$0.00` | `$2,394,000.00` |
| **Classic (`5.1` yrs)** | `100%` | `$10,000,000.00` | `$8,000,000.00` | `$1,885,075.00` | **`$2,380,000.00`** | `$2,394,000.00` |
| **P.L. 119-21 (`3.5` yrs)** | `50%` | `$7,500,000.00` | `$10,500,000.00` | `$2,480,075.00` | **`$1,785,000.00`** | `$2,394,000.00` |
| **P.L. 119-21 (`4.2` yrs)** | `75%` | `$11,250,000.00` | `$6,750,000.00` | `$1,587,575.00` | **`$2,677,500.00`** | `$2,394,000.00` |
| **P.L. 119-21 (`5.1` yrs)** | `100%` | `$15,000,000.00` | `$3,000,000.00` | `$695,075.00` | **`$3,570,000.00`** | `$2,394,000.00` |

> *Disclaimer: Technical 2026 Form 6251 AMT, Form 8801 MTC, IRC §83(b), and QSBS §1202 engineering reference only—not CPA, tax, legal, or financial advice. Verify final IRS 2026 forms, state QSBS conformity, and Certified Mail §83(b) filing deadlines with a qualified tax advisor.*

*Author disclosure: I maintain the zero-dependency MIT CLI [iso-amt-crossover-83b-qsbs-cli](https://github.com/hanzili/iso-amt-crossover-83b-qsbs-cli) and browser-local workbench [EquityGrantSheet](https://equitygrant.hanzilla.co) running these 2026 Form 6251 binary-search crossovers, Form 8801 MTC schedules, §83(b) deadlines, and QSBS §1202 models client-side.*
