---
title: 'Engineering a 2026 13-Week Direct Cash Flow & ABL Borrowing Base Engine in JavaScript: Zero-Drift Rollforward, >25% Cross-Aging Taint, Revolver Sweep & FCCR'
published: true
tags: [nodejs, finance, treasury, accounting]
description: 'Deterministic 2026 13-week direct cash flow and Asset-Based Lending (ABL) Borrowing Base Certificate (BBC) engine in JavaScript: zero-drift integer-cent rollforward with automatic revolver sweep/paydown at minimum cash floor, >90d ineligible AR, >25% cross-aging full-customer taint rule, 20% single-debtor concentration cap, 80%/50% advance rates, over-advance detection, and FCCR bank covenant tests.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/42-2026-13-week-direct-cash-flow-abl-borrowing-base-cross-aging-math.md'
---

**13-Week Direct Cash Flow (`TWCF`)** and **Asset-Based Lending (ABL)** workbooks trigger surprise bank over-advances across four math bugs: letting floating-point rounding drift break the weekly cash bridge (`Beg + Receipts - Disbursements + Financing !== End`); modeling an ABL **Borrowing Base Certificate (BBC)** by deducting only `> 90`-day invoices while missing the **`> 25%` cross-aging full-customer taint rule**—where one past-due invoice disqualifies `100%` of that customer's current AR; applying the **`20%` single-debtor concentration cap** to gross AR instead of the post-ineligible pool; and omitting **Fixed Charge Coverage Ratio (`FCCR`)** covenant checks against peak revolver draws. Running treasury models locally keeps AR aging ledgers, payroll runs, and credit agreements private.

## 1. ABL Borrowing Base Waterfall, `> 25%` Cross-Aging Taint & Zero-Drift Rollforward

Commercial ABL credit agreements enforce a **non-overlapping AR eligibility waterfall** in integer cents (`AR Drift === $0.00`). For each customer $k$ with total AR $A_k$ and `> 90`-day past-due AR $P_k$, the **cross-aging trigger** fires whenever $P_k / A_k > 0.25$:

$$\text{Tainted}_k = \mathbf{1}\!\left[\frac{P_k}{A_k} > 0.25\right] \implies \text{CrossAging}_k = \text{Tainted}_k \cdot \sum_{i \in k:\; \text{clean}} a_i$$

Every clean invoice of a tainted customer (`Apex Industrial`, `30.0% > 25%`) is disqualified in full, while a customer at `20.0% <= 25%` (`Beacon Logistics`) retains its clean invoices. After removing `> 90d`, Foreign, Contra, and Cross-Aging AR, the remaining pool $E_{\text{pre}}$ sets the **`20%` single-debtor cap** $C_{\max} = \text{round}(0.20\,E_{\text{pre}})$. Net Eligible AR advances at **`80%`**, paired with **`50%`** of net eligible inventory (capped at sublimit), less reserves, capped at facility limit:

$$\text{BB}_{\text{cap}} = \min\!\Big(L_{\text{fac}},\; \max\!\big(0,\; 0.80\,E_{\text{net}} + \min(0.50\,I_{\text{net}},\, S_{\text{inv}}) - R_{\text{bank}}\big)\Big), \qquad \text{Avail} = \text{BB}_{\text{cap}} - B_{\text{rev}} - \text{LC}$$

If $\text{Avail} < 0$, the borrower faces an immediate **Over-Advance**. Across Weeks `1–13`, weekly integer-cent cash conservation around minimum operating floor $F$ enforces `$0.00` bridge drift:

$$C_w^{\text{pre}} = C_{w-1} + R_w - D_w - I_w^{\text{rev}}, \qquad C_w = C_{w-1} + R_w - D_w + \text{Draw}_w - \text{Pay}_w - I_w^{\text{rev}}$$

```text
2026 13-Week Direct Cash Flow & ABL Borrowing Base Pipeline
 ├─ 1. AR Waterfall: Gross AR -> >90d -> Foreign/Contra -> >25% Cross-Aging Taint -> 20% Cap ($0 drift)
 ├─ 2. Borrowing Base: 80% Net AR + min(50% Net Inv, Sublimit) - Reserves -> Cap vs Revolver + LCs
 ├─ 3. 13W Auto-Sweep: Weekly Receipts - Disbursements - Revolver Int -> Floor Draw / Excess Paydown
 └─ 4. Bank Covenants: FCCR (>= 1.15x) | Min Liquidity Trough | Peak Funded Leverage | Over-Advance
```

## 2. Revolver Auto-Sweep, Cross-Aging Cliff & FCCR Covenants

- **Automatic Revolver Sweep / Paydown:** Weekly interest accrues as `round(BegRevolver × Rate / 52)`. When pre-sweep cash falls below the `$150,000.00` floor, the engine draws `min(Floor - PreSweep, LineCap - BegRevolver - LCs)`; surplus cash automatically pays down active revolver principal.
- **Discontinuous Cross-Aging Over-Advance Cliff:** One `$12,000` invoice slipping past Day `90` pushes `Beacon Logistics` from `20.0%` to `25.7% > 25%`—disqualifying `$156,000` of current AR, shrinking $E_{\text{pre}}$ so the `20%` cap tightens from `$183,600` to `$150,000` (capping both `Meridian` and `Harbor` for `$180,000.00` total!), slashing the Borrowing Base by **`$169,280.00`** and throwing Peak Week 7 into a **`$56,682.80` Over-Advance**.
- **FCCR Bank Covenant:** Lenders test `(TTM EBITDA - Unfunded CapEx - Cash Taxes - Distributions) / (TTM Interest + Scheduled Principal)` against `>= 1.15x`, alongside **Minimum Liquidity** (`Ending Cash + Unused ABL`) and **Peak Leverage** (`(Term Debt + Peak Revolver) / TTM EBITDA`).

## 3. Runnable Node.js 2026 13-Week Cash Flow & ABL Engine

```javascript
// node --input-type=module
const $ = (c) => `${c<0?'-':''}$${(Math.abs(c)/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})}`;

export function computeBbc(invs, cfg) {
  const byC=new Map();
  for (const x of invs) { const k=x.c.toLowerCase(); if (!byC.has(k)) byC.set(k,{n:x.c,l:[]}); byC.get(k).l.push(x); }
  let gross=0, pd=0, cross=0, fgn=0, con=0, pre=0; const rows=[];
  for (const g of byC.values()) {
    const tot=g.l.reduce((s,x)=>s+x.a,0), rawPd=g.l.filter((x)=>x.d>cfg.dLim).reduce((s,x)=>s+x.a,0);
    const taint=tot>0&&(rawPd/tot)*100>cfg.xPct;
    let cPd=0,cF=0,cC=0,cX=0,cE=0;
    for (const x of g.l) { if (x.d>cfg.dLim) cPd+=x.a; else if (x.f) cF+=x.a; else if (x.k) cC+=x.a; else if (taint) cX+=x.a; else cE+=x.a; }
    gross+=tot; pd+=cPd; fgn+=cF; con+=cC; cross+=cX; pre+=cE; rows.push({n:g.n,cE});
  }
  const capLim=Math.round(pre*cfg.cPct/100); let conc=0, netAr=0;
  for (const r of rows) { const ex=r.cE>capLim?r.cE-capLim:0; conc+=ex; netAr+=r.cE-ex; }
  const arDrift=gross-(pd+fgn+con+cross+conc+netAr), arAv=Math.round(netAr*cfg.arAdv/100);
  const invAv=Math.min(Math.round((cfg.gInv-cfg.iInv)*cfg.invAdv/100),cfg.invSub);
  const lineCap=Math.min(Math.max(0,arAv+invAv-cfg.res),cfg.facLim), excess=lineCap-cfg.rev-cfg.lc;
  return { gross, pd, fgn, con, cross, pre, capLim, conc, netAr, arDrift, arAv, invAv, lineCap, excess, overAdv:excess<0?-excess:0 };
}

export function run13W(startC, revBal, cap, lc, floor, rt, arW, apW, r) {
  let cash=startC, unfun=startC, rev=revBal, maxD=0, tR=0, tD=0, tDr=0, tP=0, tI=0, lowL=Infinity, lowW=1, pkR=revBal, pkW=1;
  const wks=[];
  for (let w=1;w<=13;w++) {
    const beg=cash, bRev=rev, rec=(arW[w-1]||0)+r.cs;
    const disb=(w%2===1?r.pay:0)+(apW[w-1]||0)+(w%4===1?r.rent:0)+(w%4===3?r.tax:0)+(w%4===0?r.debt:0)+r.po+r.opex;
    const nocf=rec-disb, intC=bRev>0?Math.round((bRev*(rt/100))/52):0;
    unfun+=nocf-intC; const pre=beg+nocf-intC; let draw=0, pay=0;
    if (pre<floor) draw=Math.min(floor-pre,Math.max(0,cap-bRev-lc));
    else if (pre>floor&&bRev>0) pay=Math.min(pre-floor,bRev);
    const end=beg+nocf+draw-pay-intC; rev=bRev+draw-pay;
    maxD=Math.max(maxD,Math.abs(end-(beg+rec-disb+draw-pay-intC)));
    const liq=end+Math.max(0,cap-rev-lc); if (liq<lowL) { lowL=liq; lowW=w; } if (rev>pkR) { pkR=rev; pkW=w; }
    tR+=rec; tD+=disb; tDr+=draw; tP+=pay; tI+=intC;
    wks.push({w,rec,disb,draw,pay,intC,end,unfun,rev,liq}); cash=end;
  }
  return { wks, tR, tD, nocf:tR-tD, tDr, tP, tI, endC:cash, endR:rev, lowL, lowW, pkR, pkW, maxD };
}

const invs = [
  {c:'Apex',a:108e5,d:96},{c:'Apex',a:252e5,d:28},{c:'Meridian',a:320e5,d:35},{c:'Nordic',a:140e5,d:40,f:1},
  {c:'Summit',a:80e5,d:22,k:1},{c:'Summit',a:120e5,d:18},{c:'Beacon',a:42e5,d:95},{c:'Beacon',a:168e5,d:30},
  {c:'Harbor',a:160e5,d:25},{c:'Crestline',a:150e5,d:15},
];
const cfg={dLim:90,xPct:25,cPct:20,arAdv:80,gInv:68e6,iInv:12e6,invAdv:50,invSub:30e6,res:45e5,facLim:120e6,rev:58e6,lc:5e6};
const bbc=computeBbc(invs,cfg);
const arW=[145e5,95e5,110e5,85e5,130e5,90e5,105e5,125e5,160e5,145e5,155e5,170e5,180e5];
const apW=[42e5,38e5,55e5,48e5,40e5,52e5,44e5,39e5,35e5,36e5,38e5,34e5,32e5];
const cf=run13W(18e6,cfg.rev,bbc.lineCap,cfg.lc,15e6,9.5,arW,apW,{cs:25e5,pay:82e5,rent:24e5,tax:18e5,debt:22e5,po:34e5,opex:12e5});

const stressInvs=invs.map((x,i)=>i===6?{...x,a:54e5}:i===7?{...x,a:156e5}:x);
const bbcS=computeBbc(stressInvs,{...cfg,rev:cf.pkR});
const fccr=(eb)=>{ const n=eb-11e6-145e5-6e6, d=58e6; return {eb:$(eb),n:$(n),r:+(n/d).toFixed(2),c:$(Math.round(n-1.15*d)),st:n/d>=1.15?'PASS':'BREACH'}; };

console.log('BBC:',{gross:$(bbc.gross),pd:$(bbc.pd),fgn:$(bbc.fgn),con:$(bbc.con),cross:$(bbc.cross),capLim:$(bbc.capLim),conc:$(bbc.conc),netAr:$(bbc.netAr),drift:$(bbc.arDrift),arAv:$(bbc.arAv),invAv:$(bbc.invAv),lineCap:$(bbc.lineCap),excess:$(bbc.excess)});
console.log('BBC_STRESS:',{cross:$(bbcS.cross),capLim:$(bbcS.capLim),conc:$(bbcS.conc),netAr:$(bbcS.netAr),lineCap:$(bbcS.lineCap),drop:$(bbc.lineCap-bbcS.lineCap),excess:$(bbcS.excess),overAdv:$(bbcS.overAdv)});
console.log('CF13:',{tR:$(cf.tR),tD:$(cf.tD),nocf:$(cf.nocf),tDr:$(cf.tDr),tP:$(cf.tP),tI:$(cf.tI),endC:$(cf.endC),endR:$(cf.endR),lowL:$(cf.lowL),lowW:cf.lowW,pkR:$(cf.pkR),pkW:cf.pkW,maxD:$(cf.maxD)});
console.log('CF_KEY:',[0,2,6,7,12].map((i)=>{const x=cf.wks[i]; return {w:x.w,rec:$(x.rec),disb:$(x.disb),draw:$(x.draw),pay:$(x.pay),intC:$(x.intC),end:$(x.end),unfun:$(x.unfun),rev:$(x.rev),liq:$(x.liq)};}));
console.log('COV:',{base:fccr(104e6),stress:fccr(97e6),peakLev:+((165e6+cf.pkR)/104e6).toFixed(2)});
```

## 4. Verified 2026 13-Week Cash Flow, ABL BBC & FCCR Tie-Out

**ABL Borrowing Base Waterfall (`$1,540,000.00` Gross AR, `AR Reconciliation Drift === $0.00`):**

| BBC Waterfall Step | Baseline | Stress (`Beacon +$12K >90d`) | Mechanics |
| :--- | ---: | ---: | :--- |
| **Past Due `> 90d` / Foreign / Contra** | `$150K` / `$140K` / `$80K` | `$162K` / `$140K` / `$80K` | Non-overlapping exclusions |
| **`> 25%` Cross-Aging Taint** | **`$252,000.00`** (`Apex` `30.0%`) | **`$408,000.00`** (`+Beacon` `25.7%`) | `100%` customer current AR |
| **`20%` Concentration Cap** | **`$136,400.00`** (cap `$183,600.00`) | **`$180,000.00`** (cap `$150,000.00`) | Caps `Meridian` (`$170K`) + `Harbor` (`$10K`) |
| **Net Eligible AR (`× 80%`)** | `$781,600.00` → **`$625,280.00`** | `$570,000.00` → **`$456,000.00`** | `-$169,280.00` Borrowing Base hit |
| **Line Cap (`+$280K` Inv − `$45K` Res)** | **`$860,280.00`** | **`$691,000.00`** | `50% × $560K` net inventory |
| **Excess Availability / Over-Advance** | **`+$230,280.00`** (`$580K` Rev + `$50K` LC) | **`-$56,682.80` OVER-ADVANCE** | At Peak W7 Rev. (`$697,682.80` + `$50K` LC) |

**Zero-Drift 13-Week Rollforward (`$180K` Start, `$150K` Floor, `maxDrift === $0.00`; 13W Totals: `$2,020,000.00` Rec − `$1,921,000.00` Disb = `+$99,000.00` NOCF; Draws `$181,624.88`, Paydowns `$296,277.42`, Interest `$14,347.46`):**

| Wk | Receipts | Disb. | Draw / (Pay) | Interest | End Cash | Unfunded | Revolver | **Total Liq.** |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **W1** | `$170,000.00` | `$194,000.00` | `($4,940.38)` | `$1,059.62` | `$150,000.00` | `$154,940.38` | `$575,059.62` | `$385,220.38` |
| **W3** | `$135,000.00` | `$201,000.00` | `+$66,986.74` | `$986.74` | `$150,000.00` | `$122,903.05` | `$607,096.95` | `$353,183.05` |
| **W7** | `$130,000.00` | `$190,000.00` | `+$61,162.87` | `$1,162.87` | `$150,000.00` | `$32,317.20` | **`$697,682.80`** | **`$262,597.20`** |
| **W8** | `$150,000.00` | `$107,000.00` | `($41,725.39)` | `$1,274.61` | `$150,000.00` | `$74,042.59` | `$655,957.41` | `$304,322.59` |
| **W13** | `$205,000.00` | `$184,000.00` | `($20,113.10)` | `$886.90` | `$150,000.00` | `$264,652.54` | **`$465,347.46`** | `$494,932.54` |

- **Bank Covenant Suite (`$580K` Fixed Charges, `$1.65M` Term Debt):** Base `$1,040,000.00` EBITDA yields `$725,000.00` numerator = **`1.25x` (`+$58,000.00` cushion, PASS)** and **`2.26x`** Peak Leverage; stressed `$970,000.00` EBITDA drops numerator to `$655,000.00` = **`1.13x` (`-$12,000.00` shortfall, BREACH)**.

> *Disclaimer: Technical 13-week direct cash flow, ABL Borrowing Base Certificate, and bank covenant engineering reference only—not CPA, treasury advisory, legal, or commercial lending advice. Verify credit-agreement definitions of Eligible Accounts, cross-aging thresholds, dilution reserves, and FCCR add-backs with your ABL lender and counsel.*

*Author disclosure: I maintain the zero-dependency MIT CLI [cashflow-13week-abl-bbc-cli](https://github.com/hanzili/cashflow-13week-abl-bbc-cli) and browser-local treasury workbench [CashFlow13Week](https://cashflow13.hanzilla.co) alongside the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these zero-drift 13-week rollforwards, >25% cross-aging ABL borrowing bases, and FCCR covenant tests client-side.*
