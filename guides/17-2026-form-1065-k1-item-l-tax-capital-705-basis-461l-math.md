---
title: 'Modeling 2026 IRS Form 1065 Schedule K-1 Item L Tax Capital, IRC §705 Outside Basis & 4-Tier Loss Limitation Ordering'
published: true
tags: [nodejs, tax, accounting, fintech]
description: 'Engineering spec for 2026 Form 1065 Schedule K-1 Item L tax-basis capital accounts, IRC §705 outside basis ordering, §752 debt shifts, §731(a) excess distribution gains, and 4-tier loss limits (§704(d) → §465 → §469 → 2026 Rev. Proc. 2025-32 §461(l) $256K/$512K EBL).'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/17-2026-form-1065-k1-item-l-tax-capital-705-basis-461l-math.md'
---

Partnership tax close breaks in the same place every March: preparers equate **Schedule K-1 Item L (Tax Basis Capital)** with **IRC §705 Outside Basis**, deduct losses before testing cash distributions, or leave stale 2025 **§461(l)** Excess Business Loss (EBL) caps in spreadsheets. For **Tax Year 2026** (Form 1065 due **March 15, 2027**; Form 7004 extension **September 15, 2027**; **IRC §6698** late penalty **`$255`/partner/month**), **P.L. 119-21 §70601** and **Rev. Proc. 2025-32 §4.31** lower the §461(l) EBL cap to **`$256,000` (Single) / `$512,000` (MFJ)**—down from `$313,000` / `$626,000` in 2025—and require **re-testing prior-year §461(l) carryforwards** inside the current EBL cap. Modeling basis and loss carryforwards locally keeps partner SSNs and debt schedules off third-party clouds.

## 1. Item L Tax Capital vs. IRC §705 Outside Basis & §752 Debt Shifts

Two partner ledgers run in parallel: **Item L** tracks inside tax equity (`Beg Cap + Contributions + Net Income/(Loss) - Distributions`), **can go negative**, and excludes both partnership debt and guaranteed payments (`Box 4a/4b`). **IRC §705 Outside Basis** starts at `Item L + §752 Liabilities` (Recourse + Qualified Nonrecourse + General Nonrecourse), **floors at `$0`**, and obeys strict IRS ordering (**Rev. Rul. 94-4 / Rev. Rul. 96-11**):

```text
IRC §705 Mandatory Ordering (Floors at $0.00)
 1. (+) Beg Basis + Contributions + Positive Income (incl. Box 18a Tax-Exempt) + §752(a) Debt Increase
    ──► Tentative Basis Before Distributions
 2. (-) Cash Distributions (Box 19a) + §752(b) Deemed Cash Distribution (if EndDebt < BegDebt)
    ──► Excess triggers immediate IRC §731(a) Capital Gain; basis floors at $0
 3. (-) Property Distributions (Box 19c, capped at remaining basis)
 4. (-) Nondeductible Expenses (Box 18c — applied BEFORE deductible losses)
    ──► Basis Available for Losses
 5. (-) Tier 1 (§704(d)) Allowed Losses ──► Ending Outside Basis (>= $0)
```

## 2. Strict 4-Tier Partner Loss Limitation Waterfall (`2026`)

Distributive losses clear four sequential gates; suspended amounts remain locked at their binding tier until that constraint lifts:

```text
Gross Loss + Prior §704(d)
 └─► TIER 1: §704(d) Basis   — Allowed_1 = min(Pool_1, AvailForLoss)
     └─► TIER 2: §465 At-Risk — AtRisk = max(0, AvailForLoss - EndGeneralNonrecourse) [keeps Recourse + QNR]
         └─► TIER 3: §469 Passive — Active: 100%; Passive LP: min(Pool_3, PassiveIncomeOffset)
             └─► TIER 4: 2026 §461(l) EBL — Tested = max(0, Allowed_3 + Prior_461l - OtherBizInc)
                   Disallowed = max(0, Tested - ($256K Single | $512K MFJ)) ──► §172 NOL (80% TI cap)
```

| 2026 Statutory Lever | 2025 Reference | **2026 Rule** | Filing Impact |
| :--- | ---: | ---: | :--- |
| §461(l) EBL Cap (Single / MFJ) | `$313,000` / `$626,000` | **`$256,000` / `$512,000`** | Cuts active-partner deduction cap by `$57K`/`$114K` |
| Prior §461(l) Carryforward | Excluded (pure NOL) | **Re-tested in Tier 4** | **P.L. 119-21 §70601** adds prior EBL back to Form 461 |
| Box 20 Code AJ Alert / §6698 | `>$156.5K` / `$245` | **`>$128,000` / `$255`** | 50% Single EBL trigger; `$255`/partner/mo late penalty |

## 3. Runnable Node.js 2026 K-1 Tax Capital, §705 & 4-Tier Loss Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const EBL = { single: 256000, mfj: 512000 };

export function evalPartner2026(p) {
  const netInc = r2((p.b1 || 0) + (p.b2 || 0) + (p.b5 || 0) - (p.s179 || 0) + (p.ex || 0) - (p.nd || 0));
  const endCap = r2(p.begCap + (p.con || 0) + netInc - (p.cash || 0) - (p.prop || 0));
  const begD = r2((p.bRec || 0) + (p.bQnr || 0) + (p.bNr || 0)), endD = r2((p.eRec || 0) + (p.eQnr || 0) + (p.eNr || 0));
  const dDebt = r2(endD - begD), begBas = p.begBas ?? Math.max(0, p.begCap + begD);
  const pos = r2(Math.max(0, p.b1 || 0) + Math.max(0, p.b2 || 0) + Math.max(0, p.b5 || 0) + Math.max(0, p.ex || 0));
  const tent = r2(begBas + (p.con || 0) + pos + Math.max(0, dDebt));
  const cDist = r2((p.cash || 0) + Math.max(0, -dDebt));
  const gain731a = cDist > tent ? r2(cDist - tent) : 0;
  const afterC = r2(Math.max(0, tent - cDist)), afterD = r2(Math.max(0, afterC - Math.min(afterC, p.prop || 0)));
  const avail = r2(Math.max(0, afterD - Math.min(afterD, p.nd || 0)));

  const loss = r2(Math.abs(Math.min(0, p.b1 || 0)) + Math.abs(Math.min(0, p.b2 || 0)) + (p.s179 || 0));
  const t1Pool = r2(loss + (p.c704 || 0)), t1 = r2(Math.min(t1Pool, avail)), t1S = r2(t1Pool - t1), endBas = r2(avail - t1);
  const atRisk = r2(Math.max(0, avail - (p.eNr || 0))), t2Pool = r2(t1 + (p.c465 || 0)), t2 = r2(Math.min(t2Pool, atRisk)), t2S = r2(t2Pool - t2);
  const t3Pool = r2(t2 + (p.c469 || 0)), passOff = p.act ? t3Pool : r2((p.oPass || 0) + Math.max(0, p.b2 || 0));
  const t3 = r2(Math.min(t3Pool, passOff)), t3S = r2(t3Pool - t3);
  const tested = r2(Math.max(0, t3 + (p.p461 || 0) - (p.oBiz || 0)));
  const t4Dis = r2(Math.max(0, tested - EBL[p.st])), netDed = r2(Math.max(0, t3 - Math.min(t3, t4Dis)));
  return { id: p.id, endCap, dDebt, tent, gain731a, avail, endBas, t1S, t2S, t3S, t4Dis, netDed, aj: t3 > 128000 || t4Dis > 0 };
}

console.log([
  { id: 'P1-GP-Single', st: 'single', act: true, begCap: 420000, bRec: 180000, eRec: 200000, b1: -340000, nd: 4000, p461: 45000, oBiz: 20000 },
  { id: 'P2-LP-Passive', st: 'mfj', act: false, begCap: 90000, bNr: 160000, eNr: 160000, b2: -180000, oPass: 35000 },
  { id: 'P3-LP-731a', st: 'mfj', act: true, begCap: 50000, bRec: 100000, eRec: 40000, cash: 120000, b1: -45000 },
  { id: 'P4-GP-QNR', st: 'mfj', act: true, begCap: 150000, bQnr: 300000, eQnr: 350000, b2: -220000, b4a: 95000, cash: 60000 },
].map(evalPartner2026));
```

## 4. Verified Worked 4-Partner 2026 Ledger

| Partner (Status) | Item L End Cap | §752 `Δ` | Tentative Basis | §731(a) Gain | Avail. for Loss | End §705 Basis |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `P1-GP-Single` (Active, Single) | `$76,000` | `+$20,000` | `$620,000` | `$0` | `$616,000` | `$276,000` |
| `P2-LP-Passive` (Passive, MFJ) | **`-$90,000`** | `$0` | `$250,000` | `$0` | `$250,000` | `$70,000` |
| `P3-LP-731a` (Active, MFJ) | **`-$115,000`** | **`-$60,000`** | `$150,000` | **`$30,000`** | **`$0`** | **`$0`** |
| `P4-GP-QNR` (Active, MFJ) | **`-$130,000`** | `+$50,000` | `$500,000` | `$0` | `$440,000` | `$220,000` |

| Partner | Gross Loss | `§704(d)` Susp. | `§465` Susp. | `§469` Susp. | `§461(l)` EBL | **Net Deductible** | Box 20 AJ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `P1-GP-Single` | `$340,000` | `$0` | `$0` | `$0` | **`$109,000`** | **`$231,000`** | `true` |
| `P2-LP-Passive` | `$180,000` | `$0` | **`$90,000`** | **`$55,000`** | `$0` | **`$35,000`** | `false` |
| `P3-LP-731a` | `$45,000` | **`$45,000`** | `$0` | `$0` | `$0` | **`$0`** | `false` |
| `P4-GP-QNR` | `$220,000` | `$0` | `$0` | `$0` | `$0` | **`$220,000`** | `true` |

**Four statutory traps verified:**
1. **`P1-GP-Single` (P.L. 119-21 §70601):** Re-testing `$45K` prior §461(l) carryforward yields `$340K+$45K-$20K=$365K` vs. `$256K` Single—disallowing **`$109,000`** into a §172 NOL (vs. `$7,000` in 2025, a `$102,000` swing).
2. **`P2-LP-Passive` (General Nonrecourse):** `$160K` nonrecourse debt passes §705 Tier 1 (`$250K`), yet is excluded from §465 At-Risk (`$90K`) → suspends **`$90K`** in Tier 2 and **`$55K`** above `$35K` passive income in Tier 3.
3. **`P3-LP-731a` (§752(b) gain):** `-$60K` recourse paydown + `$120K` cash = `$180K` deemed cash vs. `$150K` tentative basis → **`$30,000` §731(a) capital gain** and full **`$45,000`** Tier 1 suspension.
4. **`P4-GP-QNR` (QNR & Guaranteed Payments):** Real-estate QNR (`$350K`) counts for **both** §705 and §465 (`§465(b)(6)`), clearing **`$220,000`** despite `-$130K` tax capital; `$95K` `Box 4a` guaranteed payment stays outside Item L and flows to `Box 4a/4c` and `Box 14A` SE earnings.

> *Disclaimer: Technical partnership-basis and loss-limitation modeling reference only—not tax preparation, CPA, legal, or investment advice. Actual Form 1065, K-1, Form 6198, Form 8582, and Form 461 filings depend on partnership special allocations (§704(b)), §754/§743(b) adjustments, real-estate professional elections (§469(c)(7)), and state conformity; verify all returns with a qualified CPA or tax attorney.*

*Author disclosure: I maintain the zero-dependency MIT CLI [partnership-k1-basis-cli](https://github.com/hanzili/partnership-k1-basis-cli) and browser-local partnership K-1 basis tool [K1PartnerSheet](https://k1sheet.hanzilla.co) running these 2026 Item L, §705, and 4-tier loss limitation calculations client-side.*
