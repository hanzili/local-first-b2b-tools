---
title: 'Modeling AIA G702/G703 Progress Billing, 10%→5% Retainage Step-Downs & ASC 606 Construction WIP Overbilling/Underbilling in JavaScript'
published: true
tags: [nodejs, construction, accounting, fintech]
description: 'Engineering spec for construction accounting in JavaScript: integer-cent AIA G702/G703 continuation sheets, 50%-complete retainage step-downs (10% to 5%), stored materials rollover, ASC 606 cost-to-cost WIP Overbilling (BIE) vs. Underbilling (CIEB), and balanced contractor journal entries.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/26-construction-aia-g702-g703-retainage-wip-overbilling-math.md'
---

Construction job-costing workbooks break at the seam between **field progress billing** and **GAAP month-end close**: double-billing **stored materials** when equipment moves from the laydown yard into installed work on an **AIA G703**; conflating the two legal variants of a **50%-complete `10% → 5%` retainage step-down** (a flat `5%` cumulative cap vs. a retroactive `5%` rate cut releasing cash immediately); inflating **ASC 606 Percentage-of-Completion** profit by keeping **uninstalled stored materials** inside the cost-to-cost ratio (**ASC 606-10-55-21(b)**); or netting one job's **Overbilling liability** against another job's **Underbilling asset** (**ASC 606-10-45-1**). Running both schedules in integer-cent Node.js keeps bid/SOV data local while proving `$0.00` journal tie-outs.

## 1. Integer-Cent AIA G702/G703 Rollover & `10% → 5%` Retainage Clauses

Each **G703** line $i$ tracks Previous Work ($D_i$), This Period Installed ($E_i$), and Materials Presently Stored ($F_i$, excluded from $D_i, E_i$), with $G_i = D_i + E_i + F_i$ summing to **G702 Line 4** ($L_4$). When Draw #4 installs `$50,000` of switchgear billed in Column F on Draw #3, `$50,000` enters $E_i$ while $F_i$ drops to `$0`, so gross current-draw billing is $\Delta L_4 = \sum E_i + \sum F_i - \sum F_{i,\text{prev}}$—preventing a `$50,000` double-bill.

```text
AIA G702/G703 Pay App -> ASC 606 WIP Close Pipeline
 ├─ G702 L1-L4:  OrigSum (L1) + NetCO (L2) = SumToDate (L3) | TotComp&Stored (L4 = ΣG)
 ├─ Retainage:   FLAT_10: 10%*(Work+Stored)
 │               CAP_50_ZERO_AFTER: min(10%*L4, 5%*L3)  [0% withheld past 50% complete]
 │               STEPDOWN_5_RETRO:  5%*L4 at >=50%      [immediate negative ΔRet release]
 ├─ Due & Tie:   L6 = L4 - L5 | L8 = L6 - L7 (Prev Certs) | Proof: L8 + ΔRet === GrossDraw
 └─ ASC 606 WIP: Exclude Uninstalled Stored ($S) from Cost-to-Cost % -> Add $S at 0% margin
                 Billed > Earned -> BIE Liab (2350) | Earned > Billed -> CIEB Asset (1260)
```

Once completion ($L_4 / L_3$) crosses `50%`, **`CAP_50_ZERO_AFTER`** caps cumulative retainage at `5% × L3` (`0%` held thereafter), whereas **`STEPDOWN_5_RETRO`** cuts cumulative retainage to `5% × L4`, producing $\Delta R < 0$ and releasing previously withheld retainage into **Line 8 Current Payment Due**.

## 2. ASC 606 Cost-to-Cost WIP Overbilling (BIE) vs. Underbilling (CIEB)

Under **ASC 606-10-55-21(b)**, exclude significant **uninstalled stored materials** ($S$) from the cost-to-cost fraction and recognize $S$ at **zero gross margin** until installed:

$$p = \min\!\left(1,\;\frac{C_{\text{incurred}} - S}{C_{\text{est}} - S}\right), \qquad \text{Rev}_{\text{earned}} = \text{round}\!\Big((P_{\text{contract}} - S)\cdot p\Big) + S$$

Evaluate $\text{Rev}_{\text{earned}} - L_4$ **per contract** (never netting across jobs per **ASC 606-10-45-1**):
- **Overbilling (`BIE` Liability `2350`):** $L_4 > \text{Rev}_{\text{earned}}$ → defer excess billing (`DR 4010 / CR 2350`).
- **Underbilling (`CIEB` Asset `1260`):** $\text{Rev}_{\text{earned}} > L_4$ → accrue unbilled revenue (`DR 1260 / CR 4010`).
- **Loss Contract (`ASC 605-35`):** If $C_{\text{est}} > P_{\text{contract}}$, accrue `100%` of the remaining projected loss immediately.

## 3. Runnable Node.js AIA G702/G703, Retainage Step-Down & ASC 606 WIP Engine

```javascript
// node --input-type=module
const fmt = (c) => `${c < 0 ? '-' : ''}$${(Math.abs(c) / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export function runG702({ origC, cosC, prevCertC, lines, pol = 'FLAT_10', sRate = 0.10 }) {
  const l3 = origC + cosC.reduce((a, b) => a + b, 0);
  const workC = lines.reduce((s, l) => s + l.p + l.t, 0), stC = lines.reduce((s, l) => s + l.s, 0);
  const l4 = workC + stC, pct = l4 / l3;
  let r5a = 0, r5b = 0;
  if (pol === 'FLAT_10') { r5a = Math.round(workC * 0.10); r5b = Math.round(stC * sRate); }
  else if (pol === 'CAP_50_ZERO_AFTER') {
    const cap = Math.round(l3 * 0.05), a = Math.round(workC * 0.10), b = Math.round(stC * sRate);
    if (a + b <= cap) { r5a = a; r5b = b; } else { r5b = Math.min(b, cap); r5a = Math.max(0, cap - r5b); }
  } else { const r = pct >= 0.50 ? 0.05 : 0.10; r5a = Math.round(workC * r); r5b = Math.round(stC * r); }
  const l5 = r5a + r5b, l6 = l4 - l5, l8 = l6 - prevCertC, l9 = l3 - l6;
  const gross = lines.reduce((s, l) => s + l.t, 0) + stC - lines.reduce((s, l) => s + l.ps, 0);
  const dRet = l5 - ((l4 - gross) - prevCertC);
  return { pol, l3, l4, pct: Math.round(pct * 10000) / 100, r5a, r5b, l5, l6, l8, l9, gross, dRet, tie: l8 + dRet - gross };
}

export function runWip({ priceC, estC, incC, uninstC, billedC }) {
  const pct = Math.min(1, (incC - uninstC) / (estC - uninstC));
  const earnedC = Math.round((priceC - uninstC) * pct) + uninstC, v = earnedC - billedC;
  return { pct: Math.round(pct * 10000) / 100, earnedC, billedC, gpC: earnedC - incC, ciebC: v > 0 ? v : 0, bieC: v < 0 ? -v : 0 };
}

const d4 = {
  origC: 120_000_000, cosC: [6_500_000, -1_500_000], prevCertC: 54_000_000,
  lines: [
    { id: '01', sc: 30_000_000, p: 27_000_000, t: 3_000_000,  s: 0,         ps: 0 },
    { id: '02', sc: 35_000_000, p: 20_000_000, t: 10_000_000, s: 0,         ps: 0 },
    { id: '03', sc: 30_000_000, p: 8_000_000,  t: 12_000_000, s: 0,         ps: 5_000_000 },
    { id: '04', sc: 25_000_000, p: 0,          t: 5_000_000,  s: 4_000_000, ps: 0 },
    { id: '05', sc: 5_000_000,  p: 0,          t: 2_500_000,  s: 0,         ps: 0 },
  ],
};
for (const pol of ['FLAT_10', 'CAP_50_ZERO_AFTER', 'STEPDOWN_5_RETRO']) {
  const r = runG702({ ...d4, pol });
  console.log(pol, { l4: fmt(r.l4), pct: r.pct, r5a: fmt(r.r5a), r5b: fmt(r.r5b), l5: fmt(r.l5), l6: fmt(r.l6), l8: fmt(r.l8), l9: fmt(r.l9), gross: fmt(r.gross), dRet: fmt(r.dRet), tie: r.tie });
}
const wA = runWip({ priceC: 125_000_000, estC: 100_000_000, incC: 68_800_000, uninstC: 4_000_000, billedC: 91_500_000 });
const wB = runWip({ priceC: 80_000_000,  estC: 64_000_000,  incC: 48_000_000, uninstC: 0,         billedC: 52_000_000 });
console.log('WIP A:', { pct: wA.pct, earned: fmt(wA.earnedC), gp: fmt(wA.gpC), bie: fmt(wA.bieC) });
console.log('WIP B:', { pct: wB.pct, earned: fmt(wB.earnedC), gp: fmt(wB.gpC), cieb: fmt(wB.ciebC) });
```

## 4. Verified Draw #4 Retainage Comparison, ASC 606 WIP & Balanced JEs

**Draw #4 Pay App (`$1,250,000` Contract Sum, `$915,000.00` Line 4 = `73.20%`, `$540,000.00` Prev Certs, `$315,000.00` Gross Draw after `$50K` Switchgear Stored Rollover):**

| Retainage Clause | `5a` Work | `5b` Stored | Line 5 Ret. | Line 6 Net | **Line 8 Due** | **$\Delta$ Ret.** | Line 9 Bal. | Tie |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **`FLAT_10`** (`10%`) | `$87,500.00` | `$4,000.00` | `$91,500.00` | `$823,500.00` | **`$283,500.00`** | `+$31,500.00` | `$426,500.00` | `$0.00` |
| **`CAP_50_ZERO_AFTER`** | `$58,500.00` | `$4,000.00` | `$62,500.00` | `$852,500.00` | **`$312,500.00`** | `+$2,500.00` | `$397,500.00` | `$0.00` |
| **`STEPDOWN_5_RETRO`** | `$43,750.00` | `$2,000.00` | `$45,750.00` | `$869,250.00` | **`$329,250.00`** | **`-$14,250.00`** | `$380,750.00` | `$0.00` |

**2-Job Month-End ASC 606 WIP Schedule (Non-Netted per `ASC 606-10-45-1`):**

| Contract | Price | Est. Cost | Incurred (Stored) | Cost % | **Earned Rev.** | Billed (`L4`) | Gross Profit | **BIE (`2350`)** | **CIEB (`1260`)** |
| :--- | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| **Job A (Draw #4)** | `$1,250,000.00` | `$1,000,000.00` | `$688,000.00` (`$40K`) | `67.50%` | **`$856,750.00`** | `$915,000.00` | `$168,750.00` | **`$58,250.00`** | `$0.00` |
| **Job B (TI Build)** | `$800,000.00` | `$640,000.00` | `$480,000.00` (`$0`) | `75.00%` | **`$600,000.00`** | `$520,000.00` | `$120,000.00` | `$0.00` | **`$80,000.00`** |

- **Balanced Contractor JEs (Job A `STEPDOWN_5_RETRO` Draw #4 + Cumulative WIP Adjustments):**
  - `JE-1` (Draw #4 w/ Retainage Release): DR `1200 Progress AR` **`$329,250.00`** / CR `4010 Progress Billings` **`$315,000.00`**, CR `1210 Retainage Receivable` **`$14,250.00`**.
  - `JE-2` (Job A Overbilling): DR `4010 Construction Revenue` **`$58,250.00`** / CR `2350 BIE Liability` **`$58,250.00`**.
  - `JE-3` (Job B Underbilling): DR `1260 CIEB Asset` **`$80,000.00`** / CR `4010 Construction Revenue` **`$80,000.00`** (**Total DR `$467,500.00` === CR `$467,500.00`**, `$0.00` drift).

> *Disclaimer: Technical construction progress-billing and WIP accounting reference only—not CPA, audit, surety, or legal advice. "AIA", "G702", and "G703" are registered trademarks of The American Institute of Architects; verify state prompt-pay retainage statutes, lien waivers, and ASC 606 contract-combination rules with a construction CPA or counsel.*

*Author disclosure: I maintain the zero-dependency MIT CLI [aia-g702-calc](https://github.com/hanzili/aia-g702-calc) and browser-local construction suite [BuildPay](https://payapp.hanzilla.co) (AIA-style G702/G703 progress billing & lien waivers) and [BidTakeoff](https://bidtakeoff.hanzilla.co) (CSI bid takeoff & leveling) running these schedules client-side.*
