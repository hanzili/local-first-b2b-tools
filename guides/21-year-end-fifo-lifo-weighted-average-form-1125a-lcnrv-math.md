---
title: 'Building an Integer-Cent FIFO, LIFO & Moving Weighted-Average Inventory Valuation Engine with Landed-Cost Allocation, ASC 330 LCNRV Write-Downs & IRS Form 1125-A Tie-Out'
published: true
tags: [nodejs, accounting, tax, fintech]
description: 'Engineering spec for exact integer-cent inventory valuation in Node.js: FIFO queue vs. LIFO stack vs. Moving Weighted-Average lot layers, Value/Weight/Unit freight & tariff landed-cost allocation, LIFO Reserve tax delta, ASC 330 LCNRV write-downs, 2026 $32M IRC §263A exemption, IRS Form 1125-A tie-out, and balanced ERP JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/21-year-end-fifo-lifo-weighted-average-form-1125a-lcnrv-math.md'
---

Year-end inventory and Cost of Goods Sold (**COGS**) spreadsheets break in four places: storing unit costs as IEEE-754 floats until rounding drift breaks `BegInv + Purchases === COGS + EndInv`, expensing inbound freight and Section 301 tariffs on the P&L instead of capitalizing **landed cost** (**ASC 330-10-30-1**), missing **ASC 330-10-35** Lower of Cost and Net Realizable Value (**LCNRV**) write-downs when replacement costs exceed selling value, or misapplying **IRC §263A UNICAP** rules on **IRS Form 1125-A**. Running an exact **integer-cent** lot-layer engine locally in Node.js keeps supplier unit costs and tariff ledgers off third-party clouds while tying **Form 1125-A Line 8** to `$0.00`.

## 1. Landed-Cost Allocation & Integer-Cent Lot-Layer Math

Allocate shared ocean freight, customs brokerage, and tariffs ($L$ cents) across container SKUs by **Value** (`qty * unitFobC`), **Weight** (`qty * kg`), or **Units** (`qty`), plugging final-line cents so $\sum S_i = L$:

$$S_i = \text{round}\!\left(L \cdot \frac{w_i}{\sum_j w_j}\right), \qquad S_k = L - \sum_{i=1}^{k-1} S_i$$

Store each lot as `{ qty, totalC }` in integer cents—never rounded floats—consuming `Math.round((lot.totalC * take) / lot.qty)` on partial takes and **`lot.totalC` verbatim** on full depletion:

```text
Integer-Cent Perpetual Valuation Engine
 ├─ FIFO (Queue):       Pop lots[0] (oldest first)      -> Lower COGS / Higher EndInv in inflation
 ├─ LIFO (Stack):       Pop lots[last] (newest first)   -> Higher COGS / Lower EndInv in inflation
 ├─ Moving WAC (Pool):  outC = (qty === poolQty) ? poolC : round((poolC * qty) / poolQty)
 └─ Zero-Drift Proof:   BegInv + NetPurchases - (COGS + Shrinkage + EndInv) === $0.00
```

On a `$3,600.00` freight + tariff bill split across `200` bulky `$40` Trail Packs (`1.2 kg`) and `100` compact `$60` Stoves (`0.6 kg`), switching from **Value** to **Weight** shifts **`$822.86`** onto the packs—an **`$8.23/unit`** margin swing on the stove.

## 2. LIFO Reserve, ASC 330 LCNRV & 2026 `$32M` IRC §263A / Form 1125-A

- **LIFO Reserve & IRC §472(c):** $\text{LIFO Reserve} = \text{EndInv}_{\text{FIFO}} - \text{EndInv}_{\text{LIFO}}$ defers current tax by $\text{LIFO Reserve} \times \tau_{\text{marginal}}$, subject to **IRC §472(c)** financial-statement conformity (**IFRS IAS 2** bans LIFO).
- **ASC 330 LCNRV (`ASU 2015-11`):** Measure **FIFO** and **WAC** at $\min(\text{Cost}, \text{NRV})$ where $\text{NRV} = \text{EstPrice} - \text{SellCost}$ (`WriteDown = max(0, Cost - NRV)`). **LIFO** stays on **Lower of Cost or Market (LCM)**.
- **2026 `$32M` §263A Exemption & Form 1125-A:** Under **Rev. Proc. 2025-32**, the **2026 IRC §448(c)** 3-year average gross receipts threshold rises to **`$32,000,000`** (up from `$31M` in 2025). Exempt businesses post **Form 1125-A Line 4 = `$0.00`** and tie **Line 8 COGS** via `L1 + L2 + L3 + L4 + L5 - L7`.

## 3. Runnable Node.js Integer-Cent Inventory & Form 1125-A Engine

```javascript
// node --input-type=module
const fmt = (c) => `${c < 0 ? '-' : ''}$${(Math.abs(c) / 100).toFixed(2)}`;

export function allocLanded(lines, landedC, basis = 'VALUE') {
  const w = lines.map((l) => (basis === 'VALUE' ? l.q * l.fob : basis === 'WEIGHT' ? l.q * l.kg : l.q));
  const totW = w.reduce((a, b) => a + b, 0); let rem = landedC;
  return lines.map((l, i) => {
    const sh = i === lines.length - 1 ? rem : Math.round((landedC * w[i]) / totW); rem -= sh;
    const tot = l.q * l.fob + sh;
    return [l.sku, fmt(sh), fmt(tot), fmt(Math.round(tot / l.q))];
  });
}

export function runInv(txns, method = 'FIFO') {
  const lots = []; let beg = 0, pur = 0, cogs = 0, shr = 0, pQ = 0, pC = 0;
  for (const [tp, q, uC = 0, lC = 0] of txns) {
    if (tp === 'OPEN' || tp === 'BUY') {
      const add = q * uC + lC; if (tp === 'OPEN') beg += add; else pur += add;
      lots.push({ q, c: add }); pQ += q; pC += add;
    } else {
      let need = q, out = 0;
      if (method === 'WAC_MOVING') { out = need === pQ ? pC : Math.round((pC * need) / pQ); pQ -= need; pC -= out; }
      else while (need > 0) {
        const lot = method === 'FIFO' ? lots[0] : lots[lots.length - 1], take = Math.min(need, lot.q);
        const tc = take === lot.q ? lot.c : Math.round((lot.c * take) / lot.q);
        lot.q -= take; lot.c -= tc; out += tc; need -= take;
        if (!lot.q) method === 'FIFO' ? lots.shift() : lots.pop();
      }
      if (tp === 'SALE') cogs += out; else shr += out;
    }
  }
  const endQ = method === 'WAC_MOVING' ? pQ : lots.reduce((s, l) => s + l.q, 0);
  const endC = method === 'WAC_MOVING' ? pC : lots.reduce((s, l) => s + l.c, 0);
  return { m: method, av: beg + pur, cogs, shr, endQ, endC, tie: (beg + pur) - (cogs + shr + endC) };
}

const ship = [{ sku: 'PACK', q: 200, fob: 4000, kg: 1.2 }, { sku: 'STOVE', q: 100, fob: 6000, kg: 0.6 }];
for (const b of ['VALUE', 'WEIGHT', 'UNITS']) console.log(b, allocLanded(ship, 360000, b));

const tx = [['OPEN',100,4200,0],['BUY',200,4800,60000],['SALE',180],['BUY',150,5600,60000],['SALE',140],['SHRINK',10]];
const res = ['FIFO', 'LIFO', 'WAC_MOVING'].map((m) => runInv(tx, m)), nrvU = 6200 - 700;
console.log(res.map((r) => {
  const nrv = r.endQ * nrvU, wd = r.m === 'LIFO' ? 0 : Math.max(0, r.endC - nrv), l7 = r.endC - wd;
  return { m: r.m, av: fmt(r.av), cogs: fmt(r.cogs), shr: fmt(r.shr), end: fmt(r.endC), wd: fmt(wd), l7: fmt(l7), l8: fmt(r.av - l7), tie: fmt(r.tie) };
}));
const lifoRes = res[0].endC - res[1].endC;
console.log('LIFO Reserve:', fmt(lifoRes), '| 24% Tax Delta:', fmt(Math.round(lifoRes * 0.24)));
```

## 4. Verified 2026 Schedule, Form 1125-A & Balanced ERP JEs

| Basis (`$3,600.00` Shared) | `PACK` (`200u`, `$40` FOB, `1.2kg`) | `PACK` / Unit | `STOVE` (`100u`, `$60` FOB, `0.6kg`) | `STOVE` / Unit | Drift |
| :--- | ---: | ---: | ---: | ---: | :---: |
| **`VALUE`** (`$8K/$6K`) | `$2,057.14` (`$10,057.14`) | `$50.29` | `$1,542.86` (`$7,542.86`) | `$75.43` | **`$0.00`** |
| **`WEIGHT`** (`240/60kg`) | `$2,880.00` (`$10,880.00`) | `$54.40` | `$720.00` (`$6,720.00`) | `$67.20` | **`$0.00`** |
| **`UNITS`** (`200/100`) | `$2,400.00` (`$10,400.00`) | `$52.00` | `$1,200.00` (`$7,200.00`) | `$72.00` | **`$0.00`** |

**2026 SKU Rollforward (`120` ending units; Year-End NRV = `$55.00/u` = `$6,600.00`; `$4.85M` avg receipts → 2026 `$32M` §263A Exempt, Line 4 = `$0.00`):**

| Method | Goods Avail. (`L6`) | Sales COGS | Shrink | Pre-LCNRV End | LCNRV | **1125-A L7** | **1125-A L8** | Proof |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **FIFO** | `$23,400.00` | `$15,600.00` | `$600.00` | `$7,200.00` | **`$600.00`** | **`$6,600.00`** | **`$16,800.00`** | **`$0.00`** |
| **LIFO** | `$23,400.00` | `$17,580.00` | `$600.00` | **`$5,220.00`** | `$0.00` (LCM) | **`$5,220.00`** | **`$18,180.00`** | **`$0.00`** |
| **Moving WAC** | `$23,400.00` | `$16,293.33` | `$546.67` | `$6,560.00` | `$0.00` | **`$6,560.00`** | **`$16,840.00`** | **`$0.00`** |

- **LIFO Reserve & Tax Delta:** `$7,200.00 - $5,220.00 = $1,980.00` → **`$475.20`** tax deferral at `24%` (under **IRC §472(c)** conformity).
- **Balanced Year-End FIFO Adjusting JEs (QBO / Xero / NetSuite):** `JE-1` DR `5000 COGS` **`$15,600.00`** / CR `1200 Inventory` **`$15,600.00`**; `JE-2` DR `5110 Shrinkage` **`$600.00`** / CR `1200 Inventory` **`$600.00`**; `JE-3` DR `5120 LCNRV Write-Down` **`$600.00`** / CR `1290 LCNRV Allowance` **`$600.00`** (**Total DR `$16,800.00` === CR `$16,800.00`**, exact Form 1125-A Line 8 tie-out).

> *Disclaimer: Technical inventory-costing and tax-schedule modeling reference only—not CPA, audit, tax, or legal advice. Verify IRC §472 LIFO elections (Form 970), §448(c)/§263A aggregation rules, ASC 330 LCNRV/LCM definitions, and state tax nexus with a qualified CPA or tax advisor.*

*Author disclosure: I maintain the zero-dependency MIT CLI [fifo-lifo-cogs-1125a-cli](https://github.com/hanzili/fifo-lifo-cogs-1125a-cli) and browser-local inventory valuation tool [COGSSheet](https://cogssheet.hanzilla.co) running these integer-cent FIFO/LIFO/WAC lot layers, landed-cost allocations, Form 1125-A tie-outs, and QBO/Xero/NetSuite journal exports client-side.*
