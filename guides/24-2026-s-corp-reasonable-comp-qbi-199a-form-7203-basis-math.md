---
title: 'Optimizing 2026 S-Corp Reasonable W-2 Salary, §199A QBI Wage Limits & IRS Form 7203 Stock/Debt Basis in JavaScript'
published: true
tags: [nodejs, accounting, tax, fintech]
description: 'Engineering spec for 2026 S-Corp tax modeling in JavaScript: $184,500 OASDI wage cap, §199A QBI W-2 wage-limit curve ($201,750/$403,500), Solo 401(k) 25% match, 2% shareholder health insurance (Notice 2008-1), and IRS Form 7203 Part I/II direct debt basis restoration ordering.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/24-2026-s-corp-reasonable-comp-qbi-199a-form-7203-basis-math.md'
---

Naive "minimize W-2 salary" S-Corp spreadsheets break across five 2026 rules: the **`$184,500` OASDI cap**; the **§199A QBI `50%` W-2 wage limit** above **`$201,750` Single / `$403,500` MFJ**; the **`25%`-of-W-2 Solo 401(k)** match (`$72,000` §415(c) cap); **Notice 2008-1 2% health insurance** across W-2 Boxes 1/3/5; and **Form 7203** direct-debt restoration (**§1367(b)(2)(B)**). Solving these locally in Node.js exposes the true tax minimum without uploading K-1s.

## 1. Coupled 2026 OASDI Cap, Solo 401(k), Notice 2008-1 & §199A QBI Kink

Given pre-salary profit $P$, cash W-2 salary $W$, and 2% shareholder health insurance $H$:

- **Payroll & Notice 2008-1:** $H$ enters **Box 1** and deducts on **Schedule 1**, yet is **FICA-exempt (Box 3/5)**. OASDI (`12.4%` split) caps at **`$184,500`**; Medicare (`2.9%` split) is uncapped, plus `0.9%` Additional Medicare above `$200K`/`$250K`.
- **2026 Solo 401(k):** EE deferral caps at **`$24,500`** (`+$8K` 50+; `+$11.25K` 60–63), plus ER match $\min(0.25W,\;\$72{,}000 - \text{EE})$.
- **§199A QBI (`Rev. Proc. 2019-11`):** With $K_1 = P - W - \text{FICA}_{\text{ER}} - H - \text{401k}_{\text{ER}}$, $W_{\text{199A}} = W + H$, $T_{\text{low}}$ (`$201,750`/`$403,500`), $R$ (`$50K`/`$100K`), and $\phi = \text{clamp}((\text{TI} - T_{\text{low}})/R, 0, 1)$:

$$\text{QBI} = \min\!\Big(0.20\cdot \text{TI},\;\; 0.20\cdot K_1 - \phi\cdot\max\!\big(0,\; 0.20\cdot K_1 - 0.50\cdot W_{\text{199A}}\big)\Big)$$

```text
2026 S-Corp Optimization & Form 7203 Ordering
 ├─ W-2 / FICA:   Box 3 <= $184.5K | Box 5 = W | Box 1 = W + Health_2% - 401k_EE
 ├─ §199A Kink:   Below 2/7 kink (0.50*W_199A < 0.20*K1), +$1 W adds +$0.50 QBI + $0.25 401(k)
 └─ Form 7203:    1) Net Increase restores Direct Debt Basis FIRST (Reg. §1.1367-2(c))
                  2) Remaining Income -> Stock Basis -> Dist -> Nonded -> Losses
                  3) Debt Repay Gain = Repay*(Face - Basis)/Face [Guaranteed Loan = $0]
```

## 2. IRS Form 7203 Direct Debt Basis Restoration Ordering

- **Economic Outlay (`Reg. §1.1366-2(a)(2)`):** Personally guaranteed bank loans create **`$0.00` basis** until paid by the shareholder.
- **Debt First (`§1367(b)(2)(B)`):** **Net Increase** ($\max(0, \text{Inc} - \text{Dist} - \text{Nonded} - \text{CurLoss})$, excluding prior suspended losses) restores direct debt basis **before** stock basis.
- **Repayment Gain (`Reg. §1.1367-2(d)`):** Repaying $R$ on face $F$ with basis $B$ returns $R(B/F)$ tax-free and recognizes $R - R(B/F)$ gain (**LTCG** on written note; **ordinary** on open account).

## 3. Runnable Node.js 2026 S-Corp Optimizer & Form 7203 Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const C = {
  ssCap: 184_500, std: 32_200, qLow: 403_500, qRng: 100_000, addl: 250_000, ee401: 24_500, cap401: 72_000,
  br: [[24_800,0.10],[100_800,0.12],[211_400,0.22],[403_550,0.24],[512_450,0.32],[768_700,0.35],[Infinity,0.37]],
};
const fTax = (ti) => { let t = 0, p = 0; for (const [l, r] of C.br) { if (ti <= p) break; t += (Math.min(ti, l) - p) * r; p = l; } return r2(t); };

export function evalSCorp(p, w, h = 18_000) {
  const ss = Math.min(w, C.ssCap), erF = r2(ss * 0.062 + w * 0.0145);
  const eeF = r2(erF + Math.max(0, w - C.addl) * 0.009);
  const ee4 = Math.min(C.ee401, w), er4 = Math.min(r2(w * 0.25), C.cap401 - ee4);
  const k1 = r2(p - w - erF - h - er4), box1 = r2(w + h - ee4);
  const tiPre = Math.max(0, r2(box1 + k1 - h - C.std));
  const tQbi = r2(Math.max(0, k1) * 0.20), wLim = r2((w + h) * 0.50);
  const phi = Math.max(0, Math.min(1, (tiPre - C.qLow) / C.qRng));
  const qbi = r2(Math.min(tQbi - phi * Math.max(0, tQbi - wLim), tiPre * 0.20));
  const fed = fTax(Math.max(0, r2(tiPre - qbi)));
  return { w, erF, totF: r2(erF + eeF), k401: r2(ee4 + er4), k1, qbi, fed, tot: r2(erF + eeF + fed) };
}

export function evalSchedC(p, h = 18_000) {
  const se = r2(p * 0.9235), ss = r2(Math.min(se, C.ssCap) * 0.124), md = r2(se * 0.029);
  const addl = r2(Math.max(0, se - C.addl) * 0.009), hSe = r2((ss + md) * 0.5);
  const k401 = r2(C.ee401 + Math.min(r2((p - hSe) * 0.20), C.cap401 - C.ee401));
  const qBase = r2(p - hSe - h - k401), tiPre = Math.max(0, r2(qBase - C.std));
  const phi = Math.max(0, Math.min(1, (tiPre - C.qLow) / C.qRng));
  const qbi = r2(Math.min(r2(qBase * 0.20) * (1 - phi), tiPre * 0.20));
  const seTax = r2(ss + md + addl), fed = fTax(Math.max(0, r2(tiPre - qbi)));
  return { seTax, k401, tiPre, qbi, fed, tot: r2(seTax + fed) };
}

export function run7203({ begS, inc, dist, non, loss, d, guar }) {
  const ni = Math.max(0, r2(inc - dist - non - loss)), rest = Math.min(r2(d.face - d.beg), ni);
  const sPre = r2(begS + r2(inc - rest)), dApp = Math.min(dist, sPre), sPostD = r2(sPre - dApp);
  const sPostN = r2(sPostD - Math.min(non, sPostD)), lS = Math.min(loss, sPostN), endS = r2(sPostN - lS);
  const dPre = r2(d.beg + rest), ntRep = r2(dPre * (d.rep / d.face)), rGain = r2(d.rep - ntRep);
  const dPost = r2(dPre - ntRep), lD = Math.min(r2(loss - lS), dPost);
  return { ni, rest, incToS: r2(inc - rest), exDist: r2(dist - dApp), endS, dPre, ntRep, rGain, endD: r2(dPost - lD), endF: r2(d.face - d.rep), guar };
}

const sc = evalSchedC(650_000, 18_000);
console.log('SCHED C:', sc);
console.log('SWEEP:', [90_000, 120_000, 150_000, 165_000, 184_500, 210_000].map((w) => {
  const r = evalSCorp(650_000, w, 18_000); return { ...r, save: r2(sc.tot - r.tot) };
}));
console.log('F7203:', run7203({ begS: 15_000, inc: 75_000, dist: 50_000, non: 5_000, loss: 0, d: { face: 100_000, beg: 60_000, rep: 30_000 }, guar: 250_000 }));
```

## 4. Verified 2026 Salary Sweep (`$650K` MFJ), Form 7203 Rollforward & JE

**Non-SSTB S-Corp vs. Schedule C (`$650,000` Profit, MFJ, `$18,000` 2% Health, Under-50 Solo 401(k)):**

| Strategy / W-2 Cash | FICA / SE | Solo 401(k) | K-1 Box 1 | §199A QBI | Fed Tax | **Total Tax** | **vs. Sched C** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Schedule C** (`$0` W-2) | `$43,438.46` | `$72,000.00` | — | **`$0.00`** | `$115,362.24` | `$158,800.70` | `$0.00` |
| S-Corp `$90,000` | `$13,770.00` | `$47,000.00` | `$512,615.00` | `$54,000.00` | `$110,324.80` | `$124,094.80` | `-$34,705.90` |
| S-Corp `$120,000` | `$18,360.00` | `$54,500.00` | `$472,820.00` | `$69,000.00` | `$102,390.40` | `$120,750.40` | `-$38,050.30` |
| **S-Corp `$150,000`** | **`$22,950.00`** | **`$62,000.00`** | **`$433,025.00`** | **`$84,000.00`** | **`$94,456.00`** | **`$117,406.00`** | **`-$41,394.70`** |
| S-Corp `$165,000` | `$25,245.00` | `$65,750.00` | `$413,127.50` | `$82,625.50` | `$93,328.64` | `$118,573.64` | `-$40,227.06` |
| S-Corp `$184,500` (Cap) | `$28,228.50` | `$70,625.00` | `$387,260.75` | `$77,452.15` | `$92,946.75` | `$121,175.25` | `-$37,625.45` |
| S-Corp `$210,000` | `$28,968.00` | `$72,000.00` | `$360,016.00` | `$72,003.20` | `$94,132.10` | `$123,100.10` | `-$35,700.60` |

Raising W-2 salary from `$90,000` to **`$150,000`** lowers total tax by **`$6,688.80`** while adding `$15,000.00` in Solo 401(k) contributions and strengthening reasonable-comp defensibility.

**Form 7203 Rollforward (`$15K` Stock, `$100K` Direct Note w/ `$60K` Basis, `$250K` Guaranteed Loan Excluded, `$75K` Inc, `$50K` Dist, `$5K` Nonded, `$30K` Repay):**

| Form 7203 Line | Part I Stock | Part II Direct Note | Statutory Outcome |
| :--- | ---: | ---: | :--- |
| Beginning Basis (`$100K` Face) | `$15,000.00` | `$60,000.00` | Guaranteed `$250K` bank loan = **`$0.00`** |
| **Debt Restoration First** | `+$55,000.00` | **`+$20,000.00`** | `NI = $20K` restores debt before stock |
| Dist. / Nondeductible | `-$50K` / `-$5K` | `$0.00` | `$0.00` excess distribution gain |
| `$30K` Principal Repayment | `$0.00` | `-$24,000.00` | `$30K × ($80K/$100K)` tax-free; **`$6,000.00` LTCG** |
| **Ending Basis (`$70K` Face)** | **`$15,000.00`** | **`$56,000.00`** | `$14,000.00` remaining reduction |

- **Balanced Annual Payroll/Health/401(k) JE (`$150K`):** DR `6010 Wages` `$150,000.00`, DR `6020 ER FICA` `$11,475.00`, DR `6030 2% Health` `$18,000.00`, DR `6040 401k Match` `$37,500.00` / CR `2110 FICA Pay` `$22,950.00`, CR `2120 401k Pay` `$62,000.00`, CR `1010 Cash` `$132,025.00` (**DR `$216,975.00` === CR `$216,975.00`**, Box 1 `$143,500.00`, Box 3/5 `$150,000.00`).

> *Disclaimer: Technical S-Corp tax modeling reference only—not CPA, tax, or legal advice. Verify reasonable compensation studies (Rev. Rul. 74-44), §199A SSTB rules, state S-Corp taxes, and Form 7203 elections with a qualified CPA or tax attorney.*

*Author disclosure: I maintain the zero-dependency MIT CLI [scorp-reasonable-comp-7203-cli](https://github.com/hanzili/scorp-reasonable-comp-7203-cli) and browser-local tool [SCorpCompSheet](https://scorp.hanzilla.co) running these 2026 S-Corp salary sweeps, §199A QBI curves, Solo 401(k) limits, and Form 7203 basis rollforwards client-side.*
