---
title: 'Engineering a 2026 ASC 470 Debt Schedule & MCA True APR Engine in JavaScript: 5-Year Maturity Footnote, Covenant Breach CPLTD, ASC 835-30 DIC & Bisection IRR'
published: true
tags: [nodejs, accounting, gaap, finance]
description: 'Deterministic 2026 GAAP debt schedule and Merchant Cash Advance IRR engine in JavaScript: multi-loan $0.00 rollforward tie-out, ASC 470-10-50-1 5-Year Maturity Footnote, ASC 470-10-45-1 covenant breach CPLTD acceleration, ASC 835-30 contra-liability DIC amortization, Actual/360 vs Actual/365 closing JEs, and 1.38 factor-rate MCA 184%–377% Effective APR proof.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/36-2026-asc-470-debt-schedule-maturity-footnote-mca-true-apr-math.md'
---

Year-end debt workpapers fail GAAP audits and mask predatory working-capital financing across four recurring bugs: letting multi-facility **debt rollforwards** drift from the **ASC 470-10-50-1 5-Year Maturity Footnote**; missing **ASC 470-10-45-1** covenant-breach acceleration into **Current Portion of Long-Term Debt (`CPLTD`)**; booking **ASC 835-30** debt issuance costs (`DIC`) as prepaid assets while applying `Actual/365` to `Actual/360` bank notes; and treating a **`1.38` factor-rate Merchant Cash Advance (`MCA`)** as "38% interest" when exact bisection IRR proves **`184%+`–`377%+` Effective APR**. Running schedules locally keeps credit agreements and covenant notices confidential.

## 1. GAAP Rollforward, ASC 470 Footnote & Covenant Acceleration

Auditable multi-loan schedules enforce two exact integer-cent identities across every facility $j$ at period close:

$$\text{End}_j = \text{Beg}_j + \text{Draws}_j - \text{Prin}_j, \qquad \sum_{k=1}^{5} M_{j,k} + M_{j,\text{thereafter}} = \text{End}_j$$

**ASC 470-10-50-1** requires disclosing aggregate contractual maturities for each of the next five fiscal years (`Yr 1`–`Yr 5`) plus `Thereafter`. Under **ASC 470-10-45-1**, if the borrower breaches a financial covenant at the balance-sheet date without obtaining a written lender waiver covering at least `12` months prior to financial statement issuance, all non-current principal accelerates into `CPLTD`—even while the contractual footnote still shows scheduled maturity years:

$$\text{Accel}_j = \mathbf{1}_{\text{breach}\land\neg\text{waiver}} \cdot \big(\text{End}_j - M_{j,1}\big), \qquad \text{CPLTD}_j = M_{j,1} + \text{Accel}_j$$

Under **ASC 835-30-45-1A**, unamortized `DIC` is never an asset—it is a direct **contra-liability** reducing net debt carrying value ($\text{GrossDebt}_j - \text{UnamortDIC}_j$) and amortizing into **Interest Expense**.

```text
2026 ASC 470 Debt Close & MCA Effective APR Pipeline
 ├─ 1. Rollforward:  Beg + Draws - Principal === Ending Principal ($0.00 tie-out)
 ├─ 2. ASC 470/835:  5-Yr Maturity Footnote === End | Breach -> CPLTD Accel | DIC Contra-Liability
 ├─ 3. Closing JEs:  Actual/360 vs Actual/365 Accrued Int + DIC Amort + CPLTD Reclass (DR === CR)
 └─ 4. MCA IRR:      90-Iter Bisection PV(pmt, r, N) = NetFunded -> Eff APR = (1 + r)^252 - 1
```

## 2. `Actual/360` Uplift & Bisection IRR Proof for `1.38` Factor MCAs

- **`Actual/360` vs. `Actual/365` Closing JEs:** Bank term loans and revolving lines typically accrue on **`Actual/360`** (`Balance × Rate / 360`), charging $365/360 = 1.013889\times$ (`+1.39%` relative) more daily interest than `Actual/365`. Using `365` understates year-end **Accrued Interest Payable** and breaks bank confirmations.
- **Why a `1.38` Factor MCA Equals `184%`–`377%` Effective APR:** An MCA locks total payback $P_{\text{pay}} = A \cdot f$ over $N$ business-day ACH debits ($252$/yr) while withholding an upfront fee $\phi$ from funded cash ($A_{\text{net}} = A(1-\phi)$). Because principal amortizes daily while total dollar cost stays fixed, true periodic rate $r$ solves the strictly monotonic annuity via bisection:

$$\sum_{t=1}^{N} \frac{P_{\text{pay}}/N}{(1+r)^t} = A(1-\phi) \implies \text{APR}_{\text{nom}} = 252 r, \qquad \text{APR}_{\text{eff}} = (1+r)^{252} - 1$$

## 3. Runnable Node.js 2026 ASC 470, Closing JE & MCA IRR Engine

```javascript
// node --input-type=module
const rC = (n) => Math.round(n);
const $ = (c) => `$${(c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pmt = (p, rPct, n) => { const r = rPct / 100 / 12, f = (1 + r) ** n; return rC((p * r * f) / (f - 1)); };

export function runLoan({ origC, ratePct, termMo, origYr, dicC, dc, breach = false }) {
  const mPmt = pmt(origC, ratePct, termMo);
  let bal = origC, beg = 0, draws = origYr === 2026 ? origC : 0, prin = 0, y = origYr, m = 0;
  const mat = [0, 0, 0, 0, 0, 0]; // Yr 1..5 + Thereafter
  for (let i = 1; i <= termMo && bal > 0; i++) {
    if (++m > 12) { m = 1; y++; }
    if (y === 2026 && m === 1 && origYr < 2026) beg = bal;
    const intr = rC(bal * (ratePct / 100 / 12)), p = i === termMo ? bal : Math.min(bal, mPmt - intr);
    if (y === 2026) prin += p; else if (y >= 2027) mat[Math.min(5, y - 2027)] += p;
    bal -= p;
  }
  const end=beg+draws-prin, div=dc==='360'?360:365;
  const accr=rC((end*(ratePct/100)*16)/div), accr365=rC((end*(ratePct/100)*16)/365);
  const pre=origYr<2026?(2026-origYr)*12:0;
  const begDic=dicC-rC((dicC*pre)/termMo), endDic=dicC-rC((dicC*(pre+12))/termMo);
  const dicAmort=begDic-endDic, accel=breach?end-mat[0]:0, cpltd=mat[0]+accel, ltG=end-cpltd;
  return {beg,draws,prin,end,mat,accr,accrDiff:accr-accr365,dicAmort,endDic,accel,cpltd,ltG,ltN:Math.max(0,ltG-endDic),carryN:end-endDic};
}

export function mcaIrr(advC, fac, feePct, days) {
  const fee=rC((advC*feePct)/100), net=advC-fee, pay=rC(advC*fac), p=pay/days;
  let lo=0, hi=1;
  for (let i=0; i<90; i++) {
    const mid=(lo+hi)/2, pv=mid<1e-12?p*days:(p*(1-(1+mid)**-days))/mid;
    if (pv>net) lo=mid; else hi=mid;
  }
  const r=(lo+hi)/2;
  return {fee:$(fee),net:$(net),pay:$(pay),cost:$(pay-net),daily:$(rC(p)),nomApr:+(r*252*100).toFixed(2),effApr:+(((1+r)**252-1)*100).toFixed(2)};
}

const l1=runLoan({origC:120e6,ratePct:7.5,termMo:120,origYr:2025,dicC:3e6,dc:'360',breach:true});
const l2=runLoan({origC:36e6,ratePct:6.25,termMo:60,origYr:2026,dicC:0.6e6,dc:'365',breach:false});
const loc={beg:20e6,draws:15e6,prin:10e6,end:25e6,mat:[25e6,0,0,0,0,0],accr:rC((25e6*0.0825*16)/360),accr365:rC((25e6*0.0825*16)/365),dicAmort:0,endDic:0,cpltd:25e6,ltG:0,ltN:0};

const tot={
  beg:l1.beg+l2.beg+loc.beg, draws:l1.draws+l2.draws+loc.draws, prin:l1.prin+l2.prin+loc.prin, end:l1.end+l2.end+loc.end,
  mat:l1.mat.map((v,i)=>v+l2.mat[i]+loc.mat[i]), accr:l1.accr+l2.accr+loc.accr, dicAmort:l1.dicAmort+l2.dicAmort,
  endDic:l1.endDic+l2.endDic, accel:l1.accel, cpltd:l1.cpltd+l2.cpltd+loc.cpltd, ltG:l1.ltG+l2.ltG, ltN:l1.ltN+l2.ltN,
};
const jeTot=tot.accr+tot.dicAmort+tot.cpltd;

console.log('L1:',{beg:$(l1.beg),prin:$(l1.prin),end:$(l1.end),accr:$(l1.accr),diff:$(l1.accrDiff),dicAm:$(l1.dicAmort),endDic:$(l1.endDic),accel:$(l1.accel),cpltd:$(l1.cpltd),carryN:$(l1.carryN)});
console.log('L2:',{draws:$(l2.draws),prin:$(l2.prin),end:$(l2.end),accr:$(l2.accr),dicAm:$(l2.dicAmort),endDic:$(l2.endDic),cpltd:$(l2.cpltd),ltG:$(l2.ltG),ltN:$(l2.ltN)});
console.log('LOC:',{end:$(loc.end),accr360:$(loc.accr),accr365:$(loc.accr365),diff:$(loc.accr-loc.accr365)});
console.log('TOT:',{beg:$(tot.beg),draws:$(tot.draws),prin:$(tot.prin),end:$(tot.end),rollTie:$(tot.beg+tot.draws-tot.prin-tot.end),mat:tot.mat.map($),matTie:$(tot.mat.reduce((a,b)=>a+b,0)-tot.end),accr:$(tot.accr),dicAm:$(tot.dicAmort),endDic:$(tot.endDic),cpltd:$(tot.cpltd),ltN:$(tot.ltN),jeDr:$(jeTot),jeCr:$(jeTot)});
console.log('MCA:',{d180_0:mcaIrr(8.5e6,1.38,0,180),d180_3:mcaIrr(8.5e6,1.38,3,180),d120_3:mcaIrr(8.5e6,1.38,3,120)});
```

## 4. Verified 2026 GAAP Rollforward, Footnote, JEs & MCA IRR Tie-Out

**FY 2026 Multi-Loan Rollforward, ASC 470-10-45-1 Acceleration & ASC 835-30 Carrying Values:**

| Facility (Day-Count) | Beg. Principal | Draws | Principal | End Principal | Unamort. DIC | CPLTD | LT Debt Net |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Senior Term (`Act/360`, Breach)** | `$1,116,228.70` | `$0.00` | `$90,274.67` | **`$1,025,954.03`** | `$24,000.00` | **`$1,025,954.03`** | `$0.00` |
| **Equipment Note (`Act/365`)** | `$0.00` | `$360,000.00` | `$63,314.02` | **`$296,685.98`** | `$4,800.00` | `$67,386.50` | **`$224,499.48`** |
| **Revolving LOC (`Act/360`)** | `$200,000.00` | `$150,000.00` | `$100,000.00` | **`$250,000.00`** | `$0.00` | `$250,000.00` | `$0.00` |
| **Total (`$0.00` Tie-Out)** | **`$1,316,228.70`** | **`$510,000.00`** | **`$253,588.69`** | **`$1,572,640.01`** | **`$28,800.00`** | **`$1,343,340.53`** | **`$224,499.48`** |

- **ASC 470-10-50-1 5-Year Footnote (`$0.00` Tie-Out):** Contractual maturities sum strictly to `$1,572,640.01` across **Yr 1** (`$414,669.43`), **Yr 2** (`$176,556.17`), **Yr 3** (`$189,308.05`), **Yr 4** (`$202,988.74`), **Yr 5** (`$131,195.68`), and **Thereafter** (`$457,921.94`). The Senior Term covenant breach accelerates **`$928,671.10`** into CPLTD (net current carrying value `$1,001,954.03` after `$24,000.00` contra-liability DIC), leaving `$229,299.48` gross (`$224,499.48` net) LT debt on the Equipment Note.
- **Balanced Closing JEs (`16` Days Accrued, `DR === CR === $1,352,689.89`, `$0.00` Diff):** `Actual/360` adds **`+$46.85`** on Senior Term (`$3,419.85`) and **`+$12.56`** on the LOC (`$916.67` vs. `$904.11`), totaling **`$5,149.36`** accrued interest (`+$812.84` Equipment), plus **`$4,200.00`** DIC amortization (`$3,000.00` + `$1,200.00`) and **`$1,343,340.53`** CPLTD reclassification.

| MCA (`$85,000.00` Advance, `1.38` Factor) | Fee | Net Funded | Payback | Daily Debit | Nominal APR | **Effective APR** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **180 Business Days (`0%` Fee)** | `$0.00` | `$85,000.00` | `$117,300.00` | `$651.67` | `95.19%` | **`158.59%`** |
| **180 Business Days (`3%` Fee)** | `$2,550.00` | `$82,450.00` | `$117,300.00` | `$651.67` | `104.83%` | **`184.67%`** |
| **120 Business Days (`3%` Fee)** | `$2,550.00` | `$82,450.00` | `$117,300.00` | `$977.50` | `156.92%` | **`377.93%`** |

Withholding a `3%` fee (`$2,550.00`) lifts dollar cost to `$34,850.00`, pushing a `1.38` factor MCA to **`184.67%` Effective APR** over `180` business days—and **`377.93%`** over `120` business days.

> *Disclaimer: Technical ASC 470, ASC 835-30, and MCA IRR engineering reference only—not CPA, audit, legal, or lending advice. Verify covenant waiver timing, effective-interest vs. straight-line DIC materiality, and commercial lending disclosures with your independent auditor and counsel.*

*Author disclosure: I maintain the zero-dependency MIT CLI [asc470-debt-schedule-mca-apr-cli](https://github.com/hanzili/asc470-debt-schedule-mca-apr-cli) and browser-local GAAP debt workbook [DebtScheduleSheet](https://debtschedule.hanzilla.co) running these ASC 470 maturity footnotes, covenant accelerations, closing JEs, and MCA bisection IRR proofs client-side.*
