---
title: 'Designing a Zero-Dispute B2B SaaS Sales Commission Engine: Marginal Bracket Splitting, Retroactive Cliff Deltas, Recoverable Draws, 90-Day Churn Clawbacks & ASC 340-40 Capitalization'
published: true
tags: [nodejs, accounting, saas, fintech]
description: 'Engineering spec for deterministic B2B SaaS sales commissions in Node.js: integer-cent marginal bracket splitting across quota tiers, marginal vs. retroactive cliff deltas, multi-year deal multipliers, recoverable ramp draws, 90-day churn clawbacks, ASC 340-40 capitalization with 7.65% FICA burden, and balanced ERP journal entries.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/22-saas-tiered-sales-commission-marginal-accelerator-asc340-math.md'
---

Quarterly SaaS commission spreadsheets spark rep disputes and audit adjustments in five places: rating a quota-straddling deal at one flat tier instead of splitting it dollar-for-dollar across **marginal brackets**, confusing **Marginal** accelerators with **Retroactive** cliff payouts, mis-tracking **recoverable ramp draw** carryforwards vs. non-recoverable guarantees, omitting payroll and tax reversals on **90-day early churn clawbacks**, and expensing multi-year commissions (plus employer FICA) that **ASC 340-40** requires capitalizing. Running an integer-cent commission and capitalization engine locally in Node.js keeps rep compensation and CRM deal ledgers off third-party clouds while emitting balanced payroll and ERP journal entries.

## 1. Marginal Bracket Splitting, Retroactive Cliffs & Multi-Year Multipliers

Represent each quota tier as an integer-cent interval `[lo_k, hi_k)` where `lo_k = round(QuotaC * minPct_k / 100)`. When a rep at cumulative ARR `cur` closes `arrC` cents, **Marginal** mode slices the single deal sequentially across every crossed bracket, then applies the contract-term multiplier (`12m = 1.00x`, `24m = 1.10x`, `36m = 1.25x`):

$$\text{BaseComm}_{\text{marginal}} = \sum_{k} \text{round}\!\left(\text{slice}_k \cdot r_k\right), \qquad \text{DealComm} = \text{round}\!\left(\text{BaseComm} \cdot M_{\text{term}}\right)$$

```text
Quota = $200,000 | Tiers: 0-50% @ 8% | 50-100% @ 10% | 100-125% @ 15% | 125%+ @ 20%
 ├─ Marginal Split (D-102: $180K 36m deal straddling 40% -> 130%)
 │   ├─ $20K (40-50%) @ 8% = $1,600  | $100K (50-100%) @ 10% = $10,000
 │   └─ $50K (100-125%) @ 15% = $7,500 | $10K (125-130%) @ 20% = $2,000
 │      ──► Base $21,100.00 * 1.25 (36m) = $26,375.00
 ├─ Retroactive Cliff: 20% across ALL $260K = $61,000.00 (+$28,225.00 cliff spike)
 ├─ 90-Day Clawback:   daysActive <= 90 -> reverse priorComm (-$4,800) & 7.65% FICA (-$367.20)
 └─ Recoverable Draw:  offset = min(max(0, NetEarned), Draw); Carryforward = Draw - offset
```

Crossing `125.0%` by `$1` under **Retroactive** mode jumps every prior dollar straight to `20%`—creating a **`+$28,225.00`** cliff spike and quarter-end sandbagging incentive. Marginal splitting removes the cliff and yields an auditable per-slice ledger.

## 2. Recoverable Draws, 90-Day Clawbacks & ASC 340-40 Capitalization

- **Recoverable vs. Non-Recoverable Ramp Draw:** Book recoverable draws (`$6,000.00`) to `1350 Employee Commission Draw Advances`. At close, `offset = min(max(0, netEarned), draw)` reduces `2150 Accrued Commissions Payable`; unpaid shortfalls (`AE-02`: `$2,000.00`) carry forward as recoverable deficits. Non-recoverable guarantees forgive shortfalls (`carry = $0.00`).
- **90-Day Early Churn Clawback:** Cancellation within `90` days reverses the prior paid commission against `2150` and credits `6100 Commission Expense` (expensed `<=12m` deals) or impairs unamortized `1450 Capitalized Contract Costs` (**ASC 340-40-35-3**), plus employer FICA (`7.65%`).
- **ASC 340-40 Capitalization + Employer FICA:** Incremental contract-acquisition costs include deal commissions **plus `7.65%` employer FICA** (`6.2%` OASDI + `1.45%` Medicare). Elect the **`<= 12m` practical expedient** (**ASC 340-40-25-4**) for annual deals; capitalize multi-year deals (`> 12m`) into `1450` and amortize over the customer benefit period (`36m`, plugging `M36`).

## 3. Runnable Node.js Commission, Clawback & ASC 340-40 Engine

```javascript
// node --input-type=module
const toC = (d) => Math.round(d * 100), fmt = (c) => `${c < 0 ? '-' : ''}$${(Math.abs(c) / 100).toFixed(2)}`;
const rC = (a, p) => Math.round((a * Math.round(p * 100)) / 10000);
const TIERS = [[0, 50, 8], [50, 100, 10], [100, 125, 15], [125, Infinity, 20]];
const mult = (m) => (m >= 36 ? 1.25 : m >= 24 ? 1.1 : 1);

export function calcRep(rep, mode = 'marginal', cfg = { fica: 7.65, benM: 36, exp: true }) {
  const qC = toC(rep.quota), tot = rep.deals.reduce((s, d) => s + toC(d.arr), 0), att = (tot / qC) * 100;
  const topR = TIERS.find(([a, b]) => att >= a && att < b)?.[2] ?? 20;
  let cum = 0, gross = 0, capB = 0, immB = 0; const rows = [];
  for (const d of rep.deals) {
    const aC = toC(d.arr), m = mult(d.termM), sl = []; let base = 0;
    if (mode === 'retroactive') { base = rC(aC, topR); sl.push([topR, fmt(aC), fmt(base)]); }
    else {
      let rem = aC, cur = cum;
      for (const [mn, mx, rt] of TIERS) {
        if (rem <= 0) break;
        const lo = Math.round(qC * mn / 100), hi = Number.isFinite(mx) ? Math.round(qC * mx / 100) : Infinity;
        if (cur >= hi) continue;
        const tk = Math.min(rem, hi - Math.max(cur, lo)), sc = rC(tk, rt);
        sl.push([rt, fmt(tk), fmt(sc)]); base += sc; cur += tk; rem -= tk;
      }
    }
    cum += aC; const cm = Math.round(base * m); gross += cm;
    if (d.termM > 12 || !cfg.exp) capB += cm; else immB += cm;
    rows.push({ id: d.id, base: fmt(base), cm: fmt(cm), sl });
  }
  const claw = (rep.claw || []).filter((c) => c.d <= 90).reduce((s, c) => s + toC(c.c), 0);
  const netE = gross - claw, drw = toC(rep.draw || 0), off = Math.min(Math.max(0, netE), drw);
  const carry = rep.recov ? drw - off : 0, pay = netE - off;
  const capF = rC(capB, cfg.fica), capT = capB + capF, am = Math.round(capT / cfg.benM);
  return { id: rep.id, mode, att: +att.toFixed(1), gross, claw, off, carry, pay, capB, capF, capT, am, immB, immF: rC(immB, cfg.fica), clawF: rC(claw, cfg.fica), rows };
}

const ae1 = { id: 'AE-01', quota: 200000, draw: 6000, recov: true, deals: [{ id: 'D-101', arr: 80000, termM: 12 }, { id: 'D-102', arr: 180000, termM: 36 }], claw: [{ id: 'D-098', c: 4800, d: 62 }] };
const ae2 = { id: 'AE-02', quota: 200000, draw: 6000, recov: true, deals: [{ id: 'D-201', arr: 50000, termM: 12 }], claw: [] };
const m1 = calcRep(ae1, 'marginal'), r1 = calcRep(ae1, 'retroactive'), m2 = calcRep(ae2, 'marginal');
console.log('D-102 Slices:', m1.rows[1].sl);
console.log('AE-01:', { marg: fmt(m1.gross), retro: fmt(r1.gross), cliff: fmt(r1.gross - m1.gross), claw: fmt(m1.claw), off: fmt(m1.off), pay: fmt(m1.pay), retroPay: fmt(r1.pay) });
console.log('ASC340:', { capB: fmt(m1.capB), capF: fmt(m1.capF), capT: fmt(m1.capT), am: fmt(m1.am), m36: fmt(m1.capT - m1.am * 35), immB: fmt(m1.immB), immF: fmt(m1.immF), clawF: fmt(m1.clawF) });
console.log('AE-02:', { gross: fmt(m2.gross), off: fmt(m2.off), carry: fmt(m2.carry), pay: fmt(m2.pay), immF: fmt(m2.immF) });
```

## 4. Verified Q4 2026 Payout Schedule, ASC 340-40 & Balanced ERP JEs

| Rep / Mode | Quota / Attain. | Gross Earned | 90d Clawback | Draw Offset | Draw Carry | **Net Payout** | ASC 340-40 Treatment |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **`AE-01` (Marginal)** | `$200K` (`130.0%`) | **`$32,775.00`** | `-$4,800.00` | `-$6,000.00` | `$0.00` | **`$21,975.00`** | `D-101` Exp `$6.4K`; `D-102` Cap **`$28,392.69`** |
| `AE-01` (Retroactive) | `$200K` (`130.0%`) | `$61,000.00` | `-$4,800.00` | `-$6,000.00` | `$0.00` | `$50,200.00` | **`+$28,225.00` Retroactive Cliff Delta** |
| **`AE-02` (Marginal)** | `$200K` (`25.0%`) | `$4,000.00` | `$0.00` | `-$4,000.00` | **`$2,000.00`** | **`$0.00`** | `D-201` (`12m`) Exp `$4,000.00` + `$306.00` FICA |

**Balanced Q4 Close ERP Journal Entries for `AE-01` (Marginal Mode — QBO / Xero / NetSuite):**

| JE | Debit Account | Debit | Credit Account | Credit | Audit Tie-Out |
| :---: | :--- | ---: | :--- | ---: | :--- |
| `JE-1` | `1450 Cap. Contract Costs` | `$28,392.69` | `2150 Accrued Comm` + `2160 FICA` | `$26,375.00` + `$2,017.69` | `D-102` (`36m`) + `7.65%` FICA |
| `JE-2` | `6100 Comm Exp` + `6120 Tax` | `$6,400.00` + `$489.60` | `2150 Accrued Comm` + `2160 FICA` | `$6,400.00` + `$489.60` | `D-101` (`<=12m` expedient) |
| `JE-3` | `2150 Accrued` + `2160 FICA` | `$4,800.00` + `$367.20` | `6100 Comm Exp` + `6120 Tax` | `$4,800.00` + `$367.20` | `D-098` (`62d` churn clawback) |
| `JE-4` | `2150 Accrued Comm Payable` | `$6,000.00` | `1350 Employee Draw Advances` | `$6,000.00` | Recoverable ramp draw offset |
| `JE-5` | `6110 Commission Amort.` | `$788.69` | `1450 Cap. Contract Costs` | `$788.69` | Month 1 of `36m` (`M36` `$788.54`) |
| **Sum** | **Balanced (`DR === CR`)** | **`$47,238.18`** | **Net `2150` Payable = `$21,975.00`** | **`$47,238.18`** | **Exact `$0.00` GL & Payroll Tie** |

> *Disclaimer: Technical sales-compensation and ASC 340-40 modeling reference only—not CPA, payroll-tax, employment-law, or legal advice. Verify state wage-payment and clawback rules (e.g., California Labor Code §2751), FICA OASDI caps, and ASC 340-40 benefit periods with qualified legal counsel and a CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [sales-commission-asc340-cli](https://github.com/hanzili/sales-commission-asc340-cli) and browser-local SaaS commission & ASC 340-40 workbench [SalesCommSheet](https://commissions.hanzilla.co) running these marginal bracket splits, draw/clawback ledgers, capitalization schedules, and QBO/Xero/NetSuite journal exports client-side.*
