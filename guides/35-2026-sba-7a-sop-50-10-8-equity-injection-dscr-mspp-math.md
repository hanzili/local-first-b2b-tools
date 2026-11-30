---
title: 'Engineering a 2026 SBA 7(a) SOP 50 10 8 Underwriting Engine in JavaScript: Financed Guaranty Fee Fixed-Point, 5%+5% Equity, Global DSCR, MSPP & SBA 504'
published: true
tags: [nodejs, finance, sba, underwriting]
description: 'Deterministic FY 2026/2027 SBA 7(a) and SBA 504 acquisition underwriting engine in JavaScript: fixed-point financed guaranty fee tie-out ($0.00 Sources===Uses), SOP 50 10 8 5% cash + 5% full-standby seller note equity cap, SDE-to-CFADS Global DSCR (1.25x), +200/+300 bps Prime stress tests, algebraic MSPP, and 504 (50/40/10) interest savings.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/35-2026-sba-7a-sop-50-10-8-equity-injection-dscr-mspp-math.md'
---

**SBA 7(a)** buyout spreadsheets fail credit committee across four math bugs: computing the **FY 2026/2027 tiered upfront guaranty fee** in one pass instead of a fixed-point loop (leaving an unfinanced residual when rolled into the loan); misapplying **SBA SOP 50 10 8**'s **`10%`** equity rule by crediting partial-standby seller notes or breaching the **`5%`** cash floor; underwriting headline **SDE** instead of **CFADS** and **Global DSCR (`1.25x`)** under **`+200/+300 bps`** Prime shocks; and missing **SBA 504 (`50/40/10`)** interest savings when commercial real estate (`CRE`) anchors the deal. Underwriting locally keeps CIMs and returns private.

## 1. FY 2026/2027 Financed Guaranty Fee Fixed-Point & SOP 50 10 8 Equity

For SBA 7(a) maturities `> 12` months, the FY 2026/2027 statutory fee taxes the **guaranteed portion** $G(L) = \min(\text{round}(L\cdot\gamma), \$3.75\text{M})$ (subject to the `$5M` gross cap): `85%` guaranty at `2.00%` (`<= $150K`); `75%` guaranty at `3.00%` (`$150K–$700K`), `3.50%` (`$700K–$1M`), and `3.50%` on the first `$1M` guaranteed plus **`3.75%`** on guaranteed excess above `$1M`. Financing the fee makes $L$ depend recursively on $F(L)$, so one-pass multiplication leaves an unfinanced residual; integer-cent fixed-point iteration solves exact equilibrium:

$$L_{k+1} = L_{\text{base}} + F(L_k) \quad \text{until} \quad L_{k+1} = L_k \implies \text{Sources} - \text{Uses} = \$0.00$$

Under **SOP 50 10 8**, full buyouts require **`10%`** equity on base project cost (`Purchase + Working Capital + Inventory + Closing`). A seller note counts for **at most `50%`** of required equity (`5%` cap) **only** if on **full standby (zero P&I) for the entire SBA loan life**, preserving a hard **`5%` buyer cash floor**:

$$E_{\text{qual}} = E_{\text{cash}} + \mathbf{1}_{\text{full-life}}\cdot\min(N_{\text{standby}}, 0.50\,E_{\text{req}}), \qquad E_{\text{qual}} \ge E_{\text{req}} \;\land\; E_{\text{cash}} \ge 0.50\,E_{\text{req}}$$

```text
2026 SBA 7(a) & 504 Acquisition Underwriting Pipeline
 ├─ 1. Financed Fee:  L_{k+1} = L_base + Fee7a(L_k) -> exact $0.00 Sources === Uses tie-out
 ├─ 2. SOP 50 10 8:   10% Equity = min 5% Buyer Cash + max 5% Full-Life Standby Seller Note
 ├─ 3. Cash Flow:     SDE - Buyer Draw = Adj. EBITDA - CapEx = CFADS -> Project & Global DSCR
 └─ 4. Stress/504:    +200/+300 bps Shock | Algebraic MSPP (1.25x/1.15x) | 504 (50/40/10) Savings
```

## 2. Global DSCR Stress, Algebraic MSPP & SBA 504 (`50/40/10`) Trade-Offs

- **SDE → CFADS & Global DSCR (`1.25x`):** Banks deduct replacement operator draw and CapEx from SDE to obtain **CFADS**, then test Project DSCR ($\text{CFADS}/\text{ADS}_{\text{proj}}$) and Global DSCR ($(\text{CFADS}+\text{Outside Inc})/(\text{ADS}_{\text{proj}}+\text{Personal Debt})$) against **`1.25x`** (`1.15x` SOP floor) under **`+200/+300 bps`** Prime shocks.
- **Algebraic MSPP:** With monthly payment factor $\phi(r,n) = \frac{r(1+r)^n}{(1+r)^n - 1}$, closed-form max SBA-only principal is $L_{\max} = \frac{\text{CFADS}/(\text{DSCR}^*\cdot 12)}{\phi(r,n)}$; bisection adds piecewise financed fees, soft costs, and active seller notes to return exact **MSPP**.
- **SBA 504 (`50/40/10`) Advantage:** On CRE-anchored deals, pairing a `50%` bank 1st lien (`25`-yr) with a `40%` fixed **CDC debenture** (`+2.65%` fee) and `10%` equity eliminates Prime float and slashes 5-year interest vs. `90%` LTV 7(a) `25`-yr debt.

## 3. Runnable Node.js 2026 SBA 7(a) & 504 Underwriting Engine

```javascript
// node --input-type=module
const $ = (c) => `$${(c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pmt = (p, rPct, n) => { const r = rPct / 100 / 12, f = (1 + r) ** n; return p > 0 && n > 0 ? Math.round((p * r * f) / (f - 1)) : 0; };

export function fee7a(gC) {
  const gPct = gC <= 15e6 ? 0.85 : 0.75, gty = Math.min(Math.round(gC * gPct), 375e6);
  const fee = gC <= 15e6 ? Math.round(gty * 0.02) : gC <= 70e6 ? Math.round(gty * 0.03)
    : gC <= 100e6 ? Math.round(gty * 0.035)
    : Math.round(Math.min(gty, 100e6) * 0.035) + Math.round(Math.max(0, gty - 100e6) * 0.0375);
  return { gC, gty, fee };
}
export function solveFee(baseC) {
  let g = baseC, it = 0;
  for (; it < 16; it++) { const t = fee7a(g), nx = baseC + t.fee; if (nx === g) return { ...t, it }; g = nx; }
  return { ...fee7a(g), it };
}
const int5y = (p, rPct, n) => {
  const mPmt = pmt(p, rPct, n), r = rPct / 100 / 12; let b = p, tot = 0;
  for (let m = 0; m < Math.min(60, n); m++) { const i = Math.round(b * r); b -= Math.min(b, Math.max(0, mPmt - i)); tot += i; }
  return tot;
};

const baseCost=200e6, cashEq=10e6, standby=10e6, actS=10e6, baseLoan=baseCost-cashEq-standby-actS;
const naive=fee7a(baseLoan), sol=solveFee(baseLoan), naiveRes=fee7a(baseLoan+naive.fee).fee-naive.fee;
const uses=baseCost+sol.fee, srcs=sol.gC+cashEq+standby+actS;

const sop = (cash, stby, full) => {
  const req=Math.round(baseCost*0.1), cap=Math.round(req*0.5), qS=full?Math.min(stby,cap):0, qual=cash+qS;
  return {qual:$(qual),cashShort:$(Math.max(0,cap-cash)),eqShort:$(Math.max(0,req-qual)),pass:qual>=req&&cash>=cap};
};

const sde=56e6, draw=12e6, capex=2.5e6, ebitda=sde-draw, cfads=ebitda-capex;
const rate=10.25, term=120, sbaAds=pmt(sol.gC,rate,term)*12, selAds=pmt(actS,6,60)*12, projAds=sbaAds+selAds;
const outInc=4.5e6, pDebt=5.4e6;
const stress = [['Base (10.25%)',0,0],['+200 bps (12.25%)',200,0],['+300 bps (13.25%)',300,0],['+200 bps & -10% CFADS',200,-10]]
  .map(([sc,bps,drp]) => {
    const ads=pmt(sol.gC,rate+bps/100,term)*12+selAds, c=Math.round(cfads*(1+drp/100));
    return {sc,ads:$(ads),pDscr:+(c/ads).toFixed(2),gDscr:+((c+outInc)/(ads+pDebt)).toFixed(2)};
  });

const rM=rate/100/12, fac=(rM*(1+rM)**term)/((1+rM)**term-1), algMax125=Math.round((cfads/1.25/12)/fac);
const mspp = (tgt) => {
  let lo=0, hi=500e6;
  for (let i=0; i<42; i++) {
    const mid=Math.round((lo+hi)/2), bC=mid+20e6, eq=Math.round(bC*0.1), aS=Math.round(mid*(actS/180e6));
    const ads=pmt(solveFee(bC-eq-aS).gC,rate,term)*12+pmt(aS,6,60)*12;
    if (cfads/ads>=tgt) lo=mid; else hi=mid;
  }
  return Math.round(lo/1e5)*1e5;
};

const bank50=125e6, cdc40=100e6, cdcFee=Math.round(cdc40*0.0265), cdcG=cdc40+cdcFee;
const ads504=(pmt(bank50,7.25,300)+pmt(cdcG,6.35,300))*12, int504=int5y(bank50,7.25,300)+int5y(cdcG,6.35,300);
const cre7a=solveFee(225e6), ads7a=pmt(cre7a.gC,9.75,300)*12, int7a=int5y(cre7a.gC,9.75,300);

console.log('FEE:',{baseLoan:$(baseLoan),naiveFee:$(naive.fee),naiveRes:$(naiveRes),gross:$(sol.gC),gty:$(sol.gty),fee:$(sol.fee),it:sol.it,uses:$(uses),srcs:$(srcs),var:$(srcs-uses)});
console.log('SOP:',{pass:sop(cashEq,standby,true),noFull:sop(cashEq,standby,false),lowCash:sop(6e6,14e6,true)});
console.log('DSCR:',{ebitda:$(ebitda),cfads:$(cfads),sbaAds:$(sbaAds),selAds:$(selAds),projAds:$(projAds),stress});
console.log('MSPP:',{algMax125:$(algMax125),mspp125:$(mspp(1.25)),mspp115:$(mspp(1.15))});
console.log('504:',{bank50:$(bank50),cdcG:$(cdcG),cdcFee:$(cdcFee),ads504:$(ads504),int504:$(int504),sba7aG:$(cre7a.gC),sba7aFee:$(cre7a.fee),ads7a:$(ads7a),int7a:$(int7a),annSav:$(ads7a-ads504),fiveYrSav:$(int7a-int504)});
```

## 4. Verified 2026 SBA 7(a) & 504 Tie-Out

**Financed Fee & SOP 50 10 8 Equity (`$2,000,000.00` Base Cost, `$1,700,000.00` Base Loan):**

| Check | Naive / Trap | Fixed-Point / Compliant | Variance / Status |
| :--- | ---: | ---: | :--- |
| **FY 2026/2027 Fee** | `$45,312.50` (1-pass) | **`$46,623.79`** (`5` iters, `$1,309,967.84` gty) | Misses **`$1,274.41`** residual |
| **Gross Loan / Tie-Out** | Unbalanced | **`$1,746,623.79`** (`$2,046,623.79` Uses===Srcs) | **`$0.00`** variance |
| **`5%` Cash + `5%` Full Standby** | — | **`$200,000.00`** qualifying (`$100K` + `$100K`) | **PASS** (`$0.00` short) |
| **Partial Standby (2-Yr)** | `$100,000.00` qual. | Disallows `$100,000.00` note | **FAIL (`$100,000.00` short)** |
| **`$60K` Cash + `$140K` Stby** | `$160,000.00` qual. | Standby capped at `$100,000.00` (`5%`) | **FAIL (`$40,000.00` cash short)** |

**CFADS (`$560K` SDE − `$120K` Draw = `$440K` EBITDA − `$25K` CapEx = `$415,000.00`; Base ADS `$279,890.88` SBA + `$23,199.36` Seller = `$303,090.24`):**

| Scenario | Project ADS | Project DSCR | Global DSCR (`+$45K`/`+$54K`) | Gate (`1.25x` / `1.15x`) |
| :--- | ---: | :---: | :---: | :--- |
| **Base (`10.25%`)** | `$303,090.24` | **`1.37x`** | **`1.29x`** | Bankable (`>= 1.25x`) |
| **`+200 bps` (`12.25%`)** | `$326,943.96` | `1.27x` | **`1.21x`** | Breaches `1.25x` Global |
| **`+300 bps` (`13.25%`)** | `$339,245.16` | `1.22x` | **`1.17x`** | Breaches `1.25x` both |
| **`+200 bps` & `-10%` CFADS** | `$326,943.96` | **`1.14x`** | **`1.10x`** | **Breaches `1.15x` SOP floor** |

- **Algebraic MSPP:** Closed-form max SBA-only principal at `1.25x` is **`$2,071,804.21`**; full capital-structure MSPP with financed fees and active seller debt is **`$1,990,000.00`** (`1.25x`) and **`$2,180,000.00`** (`1.15x`) vs. `$1,800,000.00` asking price.
- **SBA 504 (`50/40/10`) vs. 7(a) (`$2.5M` CRE, `25`-Yr):** `$1,250,000.00` bank 1st lien (`7.25%`) + `$1,026,500.00` CDC debenture (`6.35%`, `$26,500.00` fee) yields **`$190,442.28`/yr** ADS vs. **`$247,294.92`/yr** on 7(a) (`$2,312,540.19` gross at `9.75%`, `$62,540.19` fee)—saving **`$56,852.64`/yr** and **`$350,018.71`** in 5-year interest (`$746,561.50` vs. `$1,096,580.21`).

> *Disclaimer: Technical SBA 7(a), SOP 50 10 8, and SBA 504 engineering reference only—not CPA, legal, brokerage, or lending advice. Verify SBA fee notices, SOP lender overlays, and Prime/CDC rates with an SBA Preferred Lender and M&A counsel.*

*Author disclosure: I maintain the zero-dependency MIT CLI [sba7a-504-dscr-underwriter-cli](https://github.com/hanzili/sba7a-504-dscr-underwriter-cli) and browser-local workbench [SBA7aSheet](https://sba7a.hanzilla.co) running these FY 2026/2027 guaranty fee, SOP 50 10 8 equity, Global DSCR, MSPP, and SBA 504 models client-side.*
