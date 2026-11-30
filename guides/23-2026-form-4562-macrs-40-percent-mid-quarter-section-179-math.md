---
title: 'Implementing a 2026 IRS Form 4562 Fixed Asset Depreciation Engine in JavaScript: 40% Mid-Quarter Test, $2.56M Section 179 Phase-Out, 100% Bonus & ASC 740 DTL'
published: true
tags: [nodejs, accounting, tax, fintech]
description: 'Engineering spec for deterministic 2026 IRS Form 4562 fixed asset depreciation in JavaScript: Reg. §1.168(d)-1 40% Mid-Quarter convention test, $2,560,000 Section 179 phase-out ($4.09M threshold), P.L. 119-21 100% bonus depreciation, GAAP book-vs-tax ASC 740 DTL, and IRC §1245 disposal recapture.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/23-2026-form-4562-macrs-40-percent-mid-quarter-section-179-math.md'
---

Fixed asset workbooks fail at year-end close in five ways: leaving **Section 179**, **real property**, **§197 intangibles**, or **same-year disposals** inside the **Reg. §1.168(d)-1 40% Mid-Quarter (MQ) test**; hardcoding stale **§179** caps instead of 2026's **`$2,560,000`** limit (`$4,090,000` phase-out) and **`$32,000`** heavy SUV cap; running obsolete `20%` bonus instead of **P.L. 119-21** **`100%` bonus**; omitting **disposal-year proration** before **IRC §1245 recapture**; or skipping **ASC 740 Deferred Tax Liabilities (DTL)**. Running Form 4562 locally keeps asset ledgers private and ties to `$0.00`.

## 1. 2026 `$2.56M` §179 Phase-Out, 40% Mid-Quarter Test & 100% Bonus

For 2026, **IRC §179** caps expensing at **`$2,560,000`**, phased out dollar-for-dollar above **`$4,090,000`** in eligible additions ($Q_{179}$, zero at `$6,650,000`), bounded by business income ($I_{\text{biz}}$) and the **`$32,000`** heavy SUV cap (**§179(b)(5)**):

$$L_{179} = \min\!\Big(I_{\text{biz}},\;\max\!\big(0,\;\$2{,}560{,}000 - \max(0,\;Q_{179} - \$4{,}090{,}000)\big)\Big)$$

**After** subtracting §179 (before §168(k) bonus) and **excluding** real property, §197 intangibles, and same-year disposals, evaluate **Reg. §1.168(d)-1(b)(4)**:

$$R_{Q4} = \frac{\sum_{i \in Q4 \cap \mathcal{P}} (B_i - S_{179,i})}{\sum_{i \in \mathcal{P}} (B_i - S_{179,i})} > 0.40 \;\Longrightarrow\; \text{Mid-Quarter (Tables A-2 to A-5)}$$

```text
2026 Form 4562 Waterfall
 ├─ 1. §179:   Clamp Heavy SUV <= $32K -> $2.56M cap / $4.09M phase-out / TI limit
 ├─ 2. 40% MQ: Q4_Post179 / Total_Post179 > 40% (excl. Real Prop, §197, Same-Yr Disp)
 ├─ 3. Bonus:  P.L. 119-21 100% Bonus on (Basis - §179) unless class opt-out elected
 ├─ 4. GDS:    HY (Table A-1) vs. MQ (Tables A-2..A-5); 39-Yr Real = Mid-Month
 └─ 5. Close:  Book SL vs. Tax MACRS -> ASC 740 DTL (27%) | Disposal -> §1245 / §1231
```

Electing `$220,000` of §179 on a Q4 machine drops $R_{Q4}$ from **`57.22%`** (MQ triggered, `3.57%` Q4 7-yr rate) to **`39.39%`**, restoring **Half-Year (`14.29%`)** across the register.

## 2. Disposal-Year Proration, IRC §1245 Recapture & ASC 740 DTL

- **Disposal-Year Factor (`Pub. 946`):** Multiply table recovery by **`0.50`** (**HY**) or **$(q_d - 0.5)/4$** (**MQ**: `12.5%`, `37.5%`, `62.5%`, `87.5%`).
- **IRC §1245 Recapture:** With $B_{\text{adj}} = \text{Cost} - D_{\text{accum}}$ and gain $G = \text{Proceeds} - B_{\text{adj}}$, recapture $\min(G, D_{\text{accum}})$ as **ordinary income**; only excess above original cost is **§1231** capital gain.
- **ASC 740 DTL:** Temporary difference $\Delta_{\text{temp}} = D_{\text{tax}} - D_{\text{book}}$ times combined tax rate (`21%` Fed + `6%` State = `27%`) books `DR Deferred Tax Expense / CR DTL`.

## 3. Runnable Node.js 2026 Form 4562, 40% MQ, §1245 & ASC 740 Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const HY = { '5_YR': [20, 32, 19.2, 11.52, 11.52, 5.76], '7_YR': [14.29, 24.49, 17.49, 12.49, 8.93, 8.92, 8.93, 4.46] };
const MQ1 = { 1: { '5_YR': 35, '7_YR': 25 }, 2: { '5_YR': 25, '7_YR': 17.85 }, 3: { '5_YR': 15, '7_YR': 10.71 }, 4: { '5_YR': 5, '7_YR': 3.57 } };
const MM39 = [2.461, 2.247, 2.033, 1.819, 1.605, 1.391, 1.177, 0.963, 0.749, 0.535, 0.321, 0.107];
const CFG = { s179Max: 2_560_000, phase: 4_090_000, suvCap: 32_000, bonus: 1, rate: 0.27 };

export function run4562(assets, bizInc = 1_500_000) {
  const elig = assets.filter((a) => !a.real).reduce((s, a) => s + r2(a.cost * a.bus), 0);
  const lim = Math.max(0, r2(CFG.s179Max - Math.max(0, r2(elig - CFG.phase))));
  let rem = Math.min(lim, bizInc);
  const pre = assets.map((a) => {
    const basis = r2(a.cost * a.bus), req = a.suv ? Math.min(a.s179 || 0, CFG.suvCap) : (a.s179 || 0);
    const s179 = a.real ? 0 : Math.min(req, basis, rem); rem = r2(rem - s179);
    const mo = +a.pis.split('-')[1];
    return { ...a, s179, post: r2(basis - s179), mo, q: Math.ceil(mo / 3) };
  });
  const pool = pre.filter((a) => !a.real && !a.sameYrDisp);
  const mqTot = r2(pool.reduce((s, a) => s + a.post, 0)), mqQ4 = r2(pool.filter((a) => a.q === 4).reduce((s, a) => s + a.post, 0));
  const q4 = mqTot > 0 ? mqQ4 / mqTot : 0, conv = q4 > 0.4 ? 'MQ' : 'HY';
  const rows = pre.map((a) => {
    const bonus = a.real || a.noBonus ? 0 : r2(a.post * CFG.bonus);
    const pct = a.real ? MM39[a.mo - 1] : conv === 'MQ' ? MQ1[a.q][a.cls] : HY[a.cls][0];
    const macrs = r2(r2(a.post - bonus) * (pct / 100)), totTax = r2(a.s179 + bonus + macrs);
    const book = r2((a.cost / a.life) * ((13 - a.mo) / 12));
    return { id: a.id, s179: a.s179, bonus, macrs, totTax, book, diff: r2(totTax - book), pct };
  });
  const sum = (k) => r2(rows.reduce((s, r) => s + r[k], 0)), diff = sum('diff');
  return { elig, lim, q4Pct: r2(q4 * 100), conv, rows, tot: { s179: sum('s179'), bonus: sum('bonus'), macrs: sum('macrs'), tax: sum('totTax'), book: sum('book'), diff, dtl: r2(diff * CFG.rate) } };
}

export function dispose1245(cost, cls, yr, conv, q, proc) {
  const rs = HY[cls]; let acc = 0;
  for (let i = 0; i < yr; i++) acc = r2(acc + r2(cost * (rs[i] / 100)));
  const yDepr = r2(cost * (rs[yr] / 100) * (conv === 'HY' ? 0.5 : (q - 0.5) / 4));
  const totAcc = r2(acc + yDepr), adj = r2(cost - totAcc), gain = r2(proc - adj);
  const s1245 = gain > 0 ? Math.min(gain, totAcc) : 0;
  return { acc, yDepr, totAcc, adj, gain, s1245, s1231: gain > 0 ? r2(gain - s1245) : gain };
}

const base = [
  { id: 'SRV-01', cls: '5_YR',  pis: '2026-02-10', cost: 120_000, bus: 1, s179: 0,      noBonus: false, life: 5 },
  { id: 'CNC-02', cls: '7_YR',  pis: '2026-05-15', cost: 200_000, bus: 1, s179: 0,      noBonus: true,  life: 7 },
  { id: 'ROB-03', cls: '7_YR',  pis: '2026-10-20', cost: 360_000, bus: 1, s179: 0,      noBonus: true,  life: 7 },
  { id: 'SUV-04', cls: '5_YR',  pis: '2026-11-05', cost: 100_000, bus: 1, s179: 50_000, noBonus: true,  suv: true, life: 5 },
  { id: 'WH-05',  cls: '39_YR', pis: '2026-04-01', cost: 950_000, bus: 1, real: true,   life: 39 },
];
const rB = run4562(base), rO = run4562(base.map((a) => (a.id === 'ROB-03' ? { ...a, s179: 220_000 } : a)));
const ph = run4562([{ id: 'L99', cls: '7_YR', pis: '2026-03-01', cost: 4_650_000, bus: 1, s179: 2_560_000, noBonus: true, life: 7 }], 5_000_000);
console.log('BASE:', rB.q4Pct, rB.conv, rB.tot, rB.rows);
console.log('OPT:', rO.q4Pct, rO.conv, rO.tot, rO.rows);
console.log('PHASE:', { elig: ph.elig, lim: ph.lim, s179: ph.tot.s179 });
console.log('DISP:', dispose1245(120_000, '5_YR', 2, 'HY', 3, 95_000));
```

## 4. Verified 2026 Form 4562 Schedule, MQ Shift, §1245 Disposal & Balanced JEs

**5-Asset 2026 Register (`$1,730,000` Capex; `WH-05` Excluded from 40% Test; `SUV-04` `$50K` Request Clamped to `$32K`):**

| Asset (`PIS` / Class) | Cost | Base (`57.22%` **MQ**) | Opt (`39.39%` **HY**, `+$220K` §179) | Book SL | Opt Diff |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `SRV-01` (`02-10`, `5_YR`, Bonus) | `$120,000.00` | `$120,000.00` (`$120K` Bon) | `$120,000.00` (`$120K` Bon) | `$22,000.00` | `$98,000.00` |
| `CNC-02` (`05-15`, `7_YR`, OptOut) | `$200,000.00` | `$35,700.00` (`17.85%` Q2) | `$28,580.00` (`14.29%` HY) | `$19,047.62` | `$9,532.38` |
| `ROB-03` (`10-20`, `7_YR`, OptOut) | `$360,000.00` | `$12,852.00` (`3.57%` Q4) | **`$240,006.00`** (`$220K`+`14.29%`) | `$12,857.14` | `$227,148.86` |
| `SUV-04` (`11-05`, `5_YR`, SUV) | `$100,000.00` | `$35,400.00` (`$32K`+`5%`) | **`$45,600.00`** (`$32K`+`20%`) | `$3,333.33` | `$42,266.67` |
| `WH-05` (`04-01`, `39_YR`, Real) | `$950,000.00` | `$17,280.50` (`1.819%` MM) | `$17,280.50` (`1.819%` MM) | `$18,269.23` | `-$988.73` |
| **Form 4562 Line 22 Total** | **`$1,730,000.00`** | **`$221,232.50`** (`DTL $39,345.80`) | **`$451,466.50`** (**`DTL $101,508.98`**) | **`$75,507.32`** | **`$375,959.18`** |

- **2026 §179 Phase-Out (`$4,650,000`):** `$560,000.00` over `$4,090,000` reduces the `$2,560,000` cap to **`$2,000,000.00`**.
- **§1245 Disposal (`$120K` 5-Yr HY, 2024 → Q3 2026, Sold `$95K`):** Prior **`$62,400.00`** + 2026 disposal (`19.2% × 0.5`) **`$11,520.00`** = **`$73,920.00`** → Adj. Basis **`$46,080.00`** → Gain **`$48,920.00`** (**§1245 Ordinary**, `$0.00` §1231).
- **Balanced JEs (Opt, `27%`):** `JE-1` DR `6400 Depr` **`$75,507.32`** / CR `1790 Accum` **`$75,507.32`**; `JE-2` DR `8200 Def Tax` **`$101,508.98`** / CR `2710 DTL` **`$101,508.98`** (**DR `$177,016.30` === CR `$177,016.30`**, `$0.00`).

> *Disclaimer: Technical depreciation and tax-provision engineering reference only—not CPA, tax, audit, or legal advice. Verify state conformity to P.L. 119-21 bonus/§179 limits, IRC §280F listed-property rules, and bonus opt-outs with a qualified CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [form4562-macrs-depreciation-cli](https://github.com/hanzili/form4562-macrs-depreciation-cli) and browser-local tool [FixedAssetSheet](https://depreciation.hanzilla.co) running these 2026 Form 4562 schedules, 40% Mid-Quarter tests, ASC 740 DTL rollforwards, and ERP journal exports client-side.*
