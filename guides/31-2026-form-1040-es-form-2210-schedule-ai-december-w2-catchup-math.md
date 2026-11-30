---
title: 'Engineering a 2026 Form 1040-ES & Form 2210 Schedule AI Engine in JavaScript: §6654 Safe Harbor, Lumpy Q4 Annualization, Dec W-2 Catch-Up & CA FTB'
published: true
tags: [nodejs, tax, accounting, finance]
description: 'Deterministic 2026 Form 1040-ES and Form 2210 Schedule AI engine in JavaScript: IRC §6654 100%/110% vs 90% safe harbor, 4-period annualization multipliers (x4.0/x2.4/x1.5/x1.0), §6654(g)(1) December W-2/IRA withholding retroactive catch-up proof, and California FTB 30%/40%/0%/30% + $1M AGI trap.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/31-2026-form-1040-es-form-2210-schedule-ai-december-w2-catchup-math.md'
---

Quarterly tax sheets overcharge consultants and S-Corp owners with lumpy Q4 income across four bugs: flat `25%` **Form 1040-ES** vouchers instead of **Form 2210 Schedule AI** annualization (`×4.0 / ×2.4 / ×1.5 / ×1.0`); misapplying **IRC §6654** `100%` vs. `110%` safe harbor (`>$150K` AGI); remitting a Jan 15 `1040-ES` lump sum instead of **IRC §6654(g)(1)** December W-2/IRA withholding; and missing **California FTB**'s **`30%/40%/0%/30%`** schedule and **`$1M` CA AGI** cliff. Running locally keeps returns and W-4 schedules private.

## 1. IRC §6654 Safe Harbor & Form 2210 Schedule AI Multipliers

Under **IRC §6654(d)(1)(B)**, Required Annual Payment (`RAP`) is the lesser of **`90%`** of 2026 tax or the **prior-year safe harbor** (`100%` of 2025 tax if 2025 AGI `<= $150K`, else **`110%`**; `$75K` MFS). **Form 2210 Part III** (Regular) requires `25%` on `Apr 15`, `Jun 15`, `Sep 15, 2026`, and `Jan 15, 2027`, charging **IRC §6621** daily simple interest (`7.0%` parameterized) on shortfalls. **Schedule AI** annualizes cumulative income over `3`, `5`, `8`, and `12` months:

$$\text{ATI}_p = \text{CumTI}_p \cdot f_p,\; f = [4.0, 2.4, 1.5, 1.0], \qquad L_{20,p} = \text{Tax}_{2026}(\text{ATI}_p)\cdot \alpha_p,\; \alpha = [0.225, 0.45, 0.675, 0.90]$$

Lines 21–25 cap each period at $\text{Req}_p = \min(\max(0, L_{20,p} - \sum_{i<p}\text{Req}_i),\; \text{Reg}_p + \text{Carry}_{p-1})$.

```text
2026 Federal + CA Quarterly Tax Pipeline
 ├─ 1. Safe Harbor: RAP = min(90% * Tax2026, (AGI2025 > $150K ? 110% : 100%) * Tax2025)
 ├─ 2. Schedule AI: 3m (x4.0 @ 22.5%) | 5m (x2.4 @ 45%) | 8m (x1.5 @ 67.5%) | 12m (x1.0 @ 90%)
 ├─ 3. §6654(g)(1): 1040-ES credits on pay date vs. Dec W-2/IRA withholding = 25% x 4 quarters
 └─ 4. CA FTB Rule: 30% Apr 15 | 40% Jun 15 | 0% Sep 15 | 30% Jan 15 (CA AGI >= $1M voids 110% SH)
```

## 2. §6654(g)(1) Dec W-2/IRA Catch-Up & CA FTB `$1M` Trap

- **IRC §6654(g)(1) Withholding Proof:** `1040-ES` payments credit only on settlement date—so a Jan 15 lump sum leaves Q1–Q3 underpaid for `61`/`92`/`122` days. Tax withheld on a **December W-2** (bonus / W-4 Line 4(c)) or **December Form 1099-R** IRA distribution (60-day indirect rollover eligible once per 12 months) is statutorily deemed paid **`25%` per quarter**, erasing Q1–Q3 Regular penalties without Schedule AI.
- **California FTB (`Cal. R&TC §19136` / `§19136.3`):** California front-loads **`70%`** by June 15 (`30%/40%/0%/30%`). Reaching **`>= $1,000,000`** current-year CA AGI (`>= $500K` MFS) voids the `110%` prior-year safe harbor, mandating `90%` of current-year tax unless annualized on **FTB Form 5805** or withheld via CA payroll.

## 3. Runnable Node.js 2026 Form 1040-ES, Schedule AI & CA FTB Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const BR = [[12_400,.10],[50_400,.12],[105_700,.22],[201_775,.24],[256_225,.32],[640_600,.35],[Infinity,.37]];
const MULT = [4.0, 2.4, 1.5, 1.0], PCT = [0.225, 0.45, 0.675, 0.90], DAYS = [61, 92, 122, 90];

export function fedTax2026(ti) {
  let t = 0, p = 0;
  for (const [c, r] of BR) { if (ti <= p) break; t += (Math.min(ti, c) - p) * r; p = c; }
  return r2(t);
}

export function safeHarbor({ currTax, priorTax, priorAgi, mfs = false }) {
  const priorPct = priorAgi > (mfs ? 75_000 : 150_000) ? 1.10 : 1.00;
  const priorSH = r2(priorTax * priorPct), curr90 = r2(currTax * 0.90), rap = Math.min(curr90, priorSH);
  const q = r2(rap / 4);
  return { priorPct, priorSH, curr90, rap, regReqs: [q, q, q, r2(rap - 3 * q)] };
}

export function scheduleAI(cumTI, regReqs) {
  let cum = 0, carry = 0;
  return cumTI.map((ti, i) => {
    const ati = r2(ti * MULT[i]), annTax = fedTax2026(ati), l20 = r2(annTax * PCT[i]);
    const l21 = r2(Math.max(0, l20 - cum)), l24 = r2(regReqs[i] + carry), req = Math.min(l21, l24);
    carry = r2(l24 - req); cum = r2(cum + req);
    return { q: i + 1, mult: MULT[i], ati, annTax, l20, req };
  });
}

export function underpayPenalty(reqs, est, whTotal = 0, rate = 0.07) {
  const whQ = r2(whTotal / 4); // IRC §6654(g)(1): 25% deemed paid each quarter
  let cReq = 0, cPaid = 0, totalPen = 0;
  const rows = reqs.map((req, i) => {
    const wh = i < 3 ? whQ : r2(whTotal - 3 * whQ);
    cReq = r2(cReq + req); cPaid = r2(cPaid + est[i] + wh);
    const short = r2(Math.max(0, cReq - cPaid)), pen = r2(short * rate * (DAYS[i] / 365));
    totalPen = r2(totalPen + pen);
    return { q: i + 1, req, paid: r2(est[i] + wh), short, days: DAYS[i], pen };
  });
  return { rows, totalPen };
}

export function caFtb({ caTax, caPriorTax, caPriorAgi, caCurrAgi, mfs = false }) {
  const trap1M = caCurrAgi >= (mfs ? 500_000 : 1_000_000);
  const priorSH = r2(caPriorTax * (caPriorAgi > (mfs ? 75_000 : 150_000) ? 1.10 : 1.00));
  const curr90 = r2(caTax * 0.90), rap = trap1M ? curr90 : Math.min(curr90, priorSH);
  return { trap1M, priorSH, curr90, rap, qtrs: [0.30, 0.40, 0.00, 0.30].map((w) => r2(rap * w)) };
}

const cumTI = [18_000, 38_000, 72_000, 420_000], currTax = fedTax2026(cumTI[3]);
const sh = safeHarbor({ currTax, priorTax: 118_000, priorAgi: 310_000 });
const ai = scheduleAI(cumTI, sh.regReqs), est = [2_400, 4_400, 5_800, r2(sh.rap - 12_600)];
const penReg = underpayPenalty(sh.regReqs, est, 0), penAI = underpayPenalty(ai.map((x) => x.req), est, 0);
const penJan15 = underpayPenalty(sh.regReqs, [0, 0, 0, sh.rap], 0), penDecW2 = underpayPenalty(sh.regReqs, [0, 0, 0, 0], sh.rap);
const caStd = caFtb({ caTax: 48_000, caPriorTax: 32_000, caPriorAgi: 280_000, caCurrAgi: 450_000 });
const caTrap = caFtb({ caTax: 126_000, caPriorTax: 32_000, caPriorAgi: 280_000, caCurrAgi: 1_150_000 });
console.log('SH:', { currTax, ...sh });
console.log('AI:', ai);
console.log('REG:', penReg, 'AI_PEN:', penAI.totalPen, 'AI_SAVED:', r2(penReg.totalPen - penAI.totalPen));
console.log('JAN15:', penJan15.totalPen, 'DEC_W2:', penDecW2.totalPen, 'W2_SAVED:', r2(penJan15.totalPen - penDecW2.totalPen));
console.log('CA_STD:', caStd, 'CA_TRAP:', caTrap);
```

## 4. Verified 2026 Federal & California Tie-Out

**Federal Safe Harbor (`2025 AGI $310K` → `110%` SH `$129,800.00`; `2026 TI $420K` → Tax `$115,769.25` → `90%` `$104,192.33` = `RAP`):**

| Period (Cum. TI) | Mult. | Ann. TI | Ann. Tax | Sched. AI Req. | Regular Req. | Lumpy `1040-ES` | Reg. Shortfall / Pen (`7%`) |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **P1** Jan–Mar (`$18K`) | `×4.0` | `$72,000.00` | `$10,552.00` | **`$2,374.20`** | `$26,048.08` | `$2,400.00` | `$23,648.08` / **`$276.65`** (`61d`) |
| **P2** Jan–May (`$38K`) | `×2.4` | `$91,200.00` | `$14,776.00` | **`$4,275.00`** | `$26,048.08` | `$4,400.00` | `$45,296.16` / **`$799.20`** (`92d`) |
| **P3** Jan–Aug (`$72K`) | `×1.5` | `$108,000.00` | `$18,518.00` | **`$5,850.45`** | `$26,048.08` | `$5,800.00` | `$65,544.24` / **`$1,533.56`** (`122d`) |
| **P4** Jan–Dec (`$420K`) | `×1.0` | `$420,000.00` | `$115,769.25` | **`$91,692.68`** | `$26,048.09` | `$91,592.33` | `$0.00` / `$0.00` (`90d`) |
| **Full-Year Total** | — | — | — | **`$104,192.33`** | **`$104,192.33`** | **`$104,192.33`** | **Regular Pen: `$2,609.41`** |

- **Schedule AI vs. Dec W-2 Catch-Up:** On identical lumpy payments, **Schedule AI** drops the penalty from **`$2,609.41`** to **`$0.00`** (saving **`$2,609.41`**). Paying `$104,192.33` as a single Jan 15 `1040-ES` lump sum incurs **`$3,052.27`**, whereas withholding `$104,192.33` in December via **§6654(g)(1)** W-2/IRA withholding drops the penalty to **`$0.00`** (saving **`$3,052.27`**).

| California FTB (`Prior Tax $32K`, `Prior AGI $280K`) | `$1M` Trap | `RAP` | Q1 (`30%`) | Q2 (`40%`) | Q3 (`0%`) | Q4 (`30%`) |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| **Standard** (`$450K` CA AGI / `$48K` Tax) | No (`110%` SH) | **`$35,200.00`** | `$10,560.00` | `$14,080.00` | `$0.00` | `$10,560.00` |
| **`$1M` Event** (`$1.15M` CA AGI / `$126K` Tax) | **Yes (`90%` Curr)** | **`$113,400.00`** | **`$34,020.00`** | **`$45,360.00`** | `$0.00` | **`$34,020.00`** |

Crossing `$1,000,000` CA AGI adds **`+$78,200.00`** to California `RAP` and demands **`$79,380.00`** by June 15 unless annualized on **FTB Form 5805** or withheld via payroll.

> *Disclaimer: Technical Form 1040-ES, Form 2210, and California FTB engineering reference only—not CPA, tax, or legal advice. Verify IRS §6621 interest rates, SE/NIIT additions, IRA 60-day rollover rules, and FTB Form 5805 annualization with a qualified CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [form1040es-2210-quarterly-tax-cli](https://github.com/hanzili/form1040es-2210-quarterly-tax-cli) and browser-local estimator [QuarterlyTaxSheet](https://quarterlytax.hanzilla.co) running these 2026 IRC §6654, Schedule AI, December W-2 catch-up, and California FTB rules client-side.*
