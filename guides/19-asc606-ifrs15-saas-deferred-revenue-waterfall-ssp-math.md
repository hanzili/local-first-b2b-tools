---
title: 'Implementing a Zero-Drift ASC 606 & IFRS 15 SaaS Deferred Revenue Waterfall, Step-4 SSP Allocator & ASC 340-40 Commissions Engine in JavaScript'
published: true
tags: [nodejs, accounting, saas, fintech]
description: 'Engineering spec for deterministic ASC 606 & IFRS 15 SaaS revenue recognition in JavaScript: Step-4 relative SSP bundle allocation, Exact-Day vs. Whole-Month proration, Contract Asset (Unbilled AR) vs. Current/Non-Current Deferred Revenue, RPO/cRPO, $0.00 terminal plugs, ASC 340-40 commissions, and balanced ERP journal entries.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/19-asc606-ifrs15-saas-deferred-revenue-waterfall-ssp-math.md'
---

SaaS revenue close breaks in five places inside spreadsheets: booking discounted bundles at nominal invoice prices instead of **ASC 606-10-32-29 / IFRS 15 ¶74** relative Standalone Selling Price (**SSP**), conflating **Exact-Day** and **Whole-Month** proration across February, netting **Contract Assets (Unbilled AR)** against **Deferred Revenue** across customers (**ASC 606-10-45-1**), leaking cent rounding into terminal balances, or expensing multi-year commissions under **ASC 340-40**. Running the engine locally keeps pricing off third-party clouds while proving **`$0.00`** terminal tie-outs and balanced ERP journal entries.

## 1. Step-4 SSP Allocation & Exact-Day vs. Whole-Month Proration

Allocate bundled price $T$ by relative SSP, plugging final-line cents so $\sum A_i = T$:

$$A_i = \text{round}_2\!\left(T \cdot \frac{\text{SSP}_i}{\sum_j \text{SSP}_j}\right), \qquad A_k = T - \sum_{i=1}^{k-1} A_i$$

For **Over-Time** subscriptions spanning $[S, E]$ ($D$ days) with monthly overlap $d_m$ out of calendar length $L_m$:

```text
ASC 606 / IFRS 15 Waterfall & Rollforward
 ├─ Step 4 SSP:        $80K Bundle ($80K SaaS + $20K Impl) -> 80%/20% = $64K OT + $16K PIT
 ├─ Proration (m<M):   EXACT_DAY: round2(Alloc*d_m/D) | WHOLE_MONTH: round2(Alloc*(d_m/L_m)/Σw)
 ├─ Terminal Plug (M): Rev_M = Alloc - Σ_{m<M} Rev_m   [guarantees $0.00 ending balance]
 ├─ Contract Net_c:    CumBilled_c - CumRec_c (>0 DefRev Curr<=12m / NonCurr>12m | <0 Unbilled AR)
 └─ ASC 340-40 Comm:   <=12m + Expedient -> Expense Day 1 | >12m -> Capitalize / 36m Benefit
```

On a `$64,000.00` annual subscription starting `2026-01-15` (`365d`), **Exact-Day** recognizes **`$4,909.59`** in February (`28/365`) vs. **`$5,333.33`** under **Whole-Month**—a **`$423.74`** P&L swing.

## 2. Balance-Sheet Split, RPO / cRPO & ASC 340-40 Commissions

- **Non-Netting (`ASC 606-10-45-1`):** Evaluate `Net_c = CumBilled_c - CumRec_c` **per contract**; never offset one customer's Contract Asset (`1250`) against another's Deferred Revenue (`2400`).
- **Current / Non-Current & RPO (`ASC 606-10-50-13`):** With remaining scheduled revenue `RemTot` and next-12m revenue `Rem12`, set `DefCurr = min(DefRev, Rem12)`, `DefNon = DefRev - DefCurr`, `RPO = Σ RemTot`, and `cRPO = Σ Rem12`. Assert `CumRec + RPO === Total TCV` (`$0.00` variance).
- **ASC 340-40:** Apply the `<=12m` practical expedient (**ASC 340-40-25-4**) for annual deals; capitalize multi-year commissions (`1450`) and amortize over the customer benefit period (`36m`).

## 3. Runnable Node.js Zero-Drift ASC 606 / IFRS 15 Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const pD = (s) => Date.UTC(...s.split('-').map((v, i) => +v - (i === 1 ? 1 : 0)));
const dim = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();

export function allocSSP(tx, ls) {
  const tot = r2(ls.reduce((s, l) => s + l.ssp, 0)); let rem = tx;
  return ls.map((l, i) => {
    const alloc = i === ls.length - 1 ? r2(rem) : r2((tx * l.ssp) / tot);
    rem = r2(rem - alloc); return { ...l, alloc };
  });
}

export function waterfall(cs, m = 'EXACT_DAY') {
  const ms = []; for (let y = 2026; y <= 2027; y++) for (let mo = 1; mo <= 12; mo++) ms.push(`${y}-${String(mo).padStart(2, '0')}`);
  return { ms, perC: cs.map((c) => {
    const s = pD(c.s), e = pD(c.e), tD = Math.round((e - s) / 864e5) + 1, act = [];
    for (const k of ms) {
      const [y, mo] = k.split('-').map(Number);
      const oS = Math.max(s, Date.UTC(y, mo - 1, 1)), oE = Math.min(e, Date.UTC(y, mo - 1, dim(y, mo)));
      if (oS <= oE) act.push({ k, ov: Math.round((oE - oS) / 864e5) + 1, d: dim(y, mo) });
    }
    const tW = act.reduce((a, b) => a + b.ov / b.d, 0); let rem = c.ot, cB = 0, cR = 0; const rows = {};
    act.forEach((a, i) => {
      const ot = i === act.length - 1 ? r2(rem) : m === 'EXACT_DAY' ? r2((c.ot * a.ov) / tD) : r2(c.ot * (a.ov / a.d) / tW);
      rem = r2(rem - ot); const rec = r2(ot + (a.k === c.pitM ? c.pit : 0)), bill = c.b[a.k] || 0;
      cB = r2(cB + bill); cR = r2(cR + rec); const net = r2(cB - cR);
      rows[a.k] = { ot, rec, def: net > 0 ? net : 0, unb: net < 0 ? r2(-net) : 0 };
    });
    return { ...c, act, rows };
  }) };
}

export function snap(wf, asOf) {
  const i = wf.ms.indexOf(asOf), n12 = new Set(wf.ms.slice(i + 1, i + 13));
  let dC = 0, dN = 0, unb = 0, rpo = 0, crpo = 0, cR = 0, cB = 0;
  for (const c of wf.perC) {
    let r = 0, b = 0, rem = 0, r12 = 0;
    for (const a of c.act) {
      const x = c.rows[a.k];
      if (a.k <= asOf) { r = r2(r + x.rec); b = r2(b + (c.b[a.k] || 0)); }
      else { rem = r2(rem + x.rec); if (n12.has(a.k)) r12 = r2(r12 + x.rec); }
    }
    const net = r2(b - r);
    if (net > 0) { const cur = r2(Math.min(net, r12)); dC = r2(dC + cur); dN = r2(dN + r2(net - cur)); }
    else if (net < 0) unb = r2(unb + r2(-net));
    rpo = r2(rpo + rem); crpo = r2(crpo + r12); cR = r2(cR + r); cB = r2(cB + b);
  }
  return { asOf, cB, cR, defTot: r2(dC + dN), dC, dN, unb, rpo, crpo, backlog: r2(rpo - r2(dC + dN)) };
}

const ssp = allocSSP(80000, [{ n: 'SaaS', ssp: 80000 }, { n: 'Impl', ssp: 20000 }]);
const pf = [
  { id: 'C-101', s: '2026-01-15', e: '2027-01-14', ot: ssp[0].alloc, pit: ssp[1].alloc, pitM: '2026-01', b: { '2026-01': 80000 } },
  { id: 'C-102', s: '2026-01-01', e: '2027-12-31', ot: 120000, pit: 0, b: { '2026-01': 120000 } },
  { id: 'C-103', s: '2026-01-01', e: '2026-12-31', ot: 36000, pit: 0, b: { '2026-06': 18000, '2026-12': 18000 } },
];
const ex = waterfall(pf, 'EXACT_DAY'), wh = waterfall(pf, 'WHOLE_MONTH');
console.log('SSP:', ssp);
console.log('C-101:', ['2026-01','2026-02','2026-03','2026-06','2027-01'].map((k) => [k, ex.perC[0].rows[k].ot, wh.perC[0].rows[k].ot, ex.perC[0].rows[k].def]));
console.log('C-102/103:', ['2026-01','2026-03','2026-06','2026-12','2027-12'].map((k) => [k, ex.perC[1].rows[k]?.rec ?? 0, ex.perC[2].rows[k]?.rec ?? 0, ex.perC[2].rows[k]?.unb ?? 0, ex.perC[2].rows[k]?.def ?? 0]));
console.log('Snap:', [snap(ex, '2026-03'), snap(wh, '2026-03'), snap(ex, '2027-12')]);
```

## 4. Verified Worked 3-Contract Portfolio (`$236K` TCV)

`C-101` (`12m`, `$80K`: `$64K` OT + `$16K` PIT; `$6.4K` comm expensed `<=12m`), `C-102` (`24m`, `$120K`; `$14.4K` comm capitalized at `$400/mo` over `36m`), `C-103` (`12m`, `$36K`, billed `$18K` Jun/Dec → Q1 **Contract Asset**).

| Period | `C-101` Exact | `C-101` Whole | `C-101` DefRev | `C-102` Rec | `C-103` Rec | `C-103` Unbilled |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `2026-01` | `$2,980.82`+`$16K` | `$2,924.73`+`$16K` | `$61,019.18` | `$5,095.89` | `$3,057.53` | `$3,057.53` |
| `2026-02` | `$4,909.59` | `$5,333.33` | `$56,109.59` | `$4,602.74` | `$2,761.64` | `$5,819.17` |
| `2026-03` | `$5,435.62` | `$5,333.33` | **`$50,673.97`** | `$5,095.89` | `$3,057.53` | **`$8,876.70`** |
| `2026-06` | `$5,260.27` | `$5,333.33` | `$34,717.81` | `$4,931.51` | `$2,958.90` | **`$0.00`** (`$147.97` Def) |
| Terminal | `$2,454.79` (`27-01`) | `$2,408.64` (`27-01`) | **`$0.00`** | `$5,095.87` (`27-12`) | `$3,057.58` (`26-12`) | **`$0.00`** |

| `2026-03-31` Close | **Exact-Day** | **Whole-Month** | `2026-01` Balanced ERP JEs (QBO/Xero/NetSuite) |
| :--- | ---: | ---: | :--- |
| Billed / Rec. | `$200,000.00`/`$52,997.25` | `$200,000.00`/`$53,591.39` | `JE-1` DR `1200 AR` `$200K` / CR `2400 DefRev` `$200K` |
| **DefRev Total** | **`$155,879.45`** | **`$155,408.61`** | `JE-2` DR `2400` `$24,076.71` / CR `4000` `$8,076.71`+`4100` `$16K` |
| Curr./Non-Curr. | `$110,673.98`/`$45,205.47` | `$110,408.61`/`$45,000.00` | `JE-3` DR `1250 Unbilled` `$3,057.53` / CR `4000` `$3,057.53` |
| **Contract Asset** | **`$8,876.70`** | **`$9,000.00`** | `JE-4` DR `6100 Comm` `$6,400` / CR `2150` `$6,400` |
| **RPO / cRPO** | **`$183,002.75`/`$137,797.28`** | `$182,408.61`/`$137,408.61` | `JE-5` DR `1450 CapComm` `$14,400` / CR `2150` `$14,400` |
| Unbilled Backlog | `$27,123.30` | `$27,000.00` | `JE-6` DR `6110 Amort` `$400` / CR `1450` `$400` |
| **`2027-12` End** | **`$0.00`/`$0.00`** | **`$0.00`/`$0.00`** | **DR `$248,334.24` === CR `$248,334.24` (`$0.00`)** |

> *Disclaimer: Technical revenue-accounting reference only—not CPA, audit, tax, or legal advice. Verify performance obligations (ASC 606-10-25-14), SSP ranges, modifications, and ASC 340-40 benefit periods with a qualified CPA or auditor.*

*Author disclosure: I maintain the zero-dependency MIT CLI [asc606-revrec-waterfall-cli](https://github.com/hanzili/asc606-revrec-waterfall-cli) and browser-local tool [RevRecSheet](https://revrec.hanzilla.co) running these ASC 606 / IFRS 15 waterfalls, SSP allocations, RPO/cRPO rollforwards, and QBO/Xero/NetSuite journal exports client-side.*
