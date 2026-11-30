---
title: 'Engineering a 2026 US 401(k) ADP/ACP Nondiscrimination Engine in JavaScript: HCE Dollar-Leveling, SECURE 2.0 Super Catch-Up, Form 5330 Excise, Bottom-Up QNEC & IRC §416 Top-Heavy Math'
published: true
tags: [nodejs, payroll, hrtech, finance]
description: 'Deterministic 2026 US 401(k) ADP/ACP nondiscrimination and ERISA compliance engine in JavaScript: 2025/2026 HCE ($160K lookback / >5% owner + IRC §318 attribution), IRC §401(a)(17) $350K/$360K cap, 3-bracket ADP/ACP passing limits, IRS 2-step percentage-then-dollar leveling (Treas. Reg. §1.401(k)-2(b)(2)), SECURE 2.0 Age 50 ($7,500/$8,000) & Age 60-63 ($11,250) catch-up recharacterization, March 15 Form 5330 10% excise tax vs Bottom-Up QNEC vs Safe Harbor 3%/4%, IRC §416 60% Top-Heavy test, and Form 5500 100-balance IQPA audit threshold.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/54-2026-us-401k-adp-acp-nondiscrimination-testing-hce-leveling-qnec-top-heavy-math.md'
---

**In-house 401(k) compliance spreadsheets** fail IRS EPCRS audits and trigger avoidable executive refund checks and Form 5330 penalties across five recurring bugs: misclassifying **Highly Compensated Employees (HCEs)** by forgetting **IRC §318 family attribution** (an owner's spouse earning `$90,000` is an HCE!) or omitting **`$0.00`-deferral eligible NHCEs** from the ADP denominator—artificially inflating NHCE ADP by `90 bps`; forgetting to cap executive compensation at **IRC §401(a)(17)** (`$350,000` in 2025 / **`$360,000` in 2026**); refunding failed ADP excess contributions **proportionally by percentage** instead of implementing the mandatory **IRS two-step method (`Treas. Reg. §1.401(k)-2(b)(2)`)**—Step 1 percentage-leveling to size the total pool, then Step 2 **dollar-leveling** against the highest-dollar HCEs; issuing taxable 1099-R refund checks to HCEs age `50+` without first applying **SECURE 2.0 catch-up recharacterization** (`$8,000` age 50–59/64+ and **`$11,250` Age 60–63 Super Catch-Up** in 2026); and confusing the **`$160,000` HCE test** with the **IRC §416 `60%` Key Employee Top-Heavy test** or the **DOL Form 5500 `100`-account-balance IQPA audit rule**. Running 401(k) nondiscrimination engines locally keeps employee payroll censuses, owner equity tables, and account balances private.

## 1. 2025/2026 Statutory Limits, 3-Bracket ADP/ACP Passing Rules & IRS Two-Step Dollar-Leveling

Under **IRS Notice 2024-80 (2025)** and **Notice 2025-67 (2026)**, every participant's **Actual Deferral Ratio (`ADR`)** and **Actual Contribution Ratio (`ACR`)** must use compensation capped under **IRC §401(a)(17)** (`$350,000` for 2025; **`$360,000` for 2026**). For the **2026 plan year**, an employee is an **HCE (`IRC §414(q)`)** if they owned **`> 5.00%`** of the company in 2025 or 2026 (including **IRC §318** spouse/children/parents/grandparents attribution!) **OR** earned **`> $160,000`** in the **2025 lookback year** (the `$160,000` threshold also applies to 2026 earnings for 2027 testing; 2024 lookback for 2025 testing was `$155,000`). Elective deferrals cap at `$23,500` (2025) / **`$24,500` (2026)**, with catch-up limits of `$7,500` (2025) / **`$8,000` (2026)** for age `50+` and **`$11,250`** for **SECURE 2.0 Age 60–63 Super Catch-Up** *(note: SECURE 2.0 §603 requires prior-year FICA earners `> $150,000` to make 2026 catch-ups on a Roth basis)*.

```text
2026 IRC §401(k)/(m) 3-Bracket ADP/ACP Limit & IRS 2-Step Leveling (Treas. Reg. §1.401(k)-2(b)(2))
  CappedComp_i     = min(GrossComp_i, $360,000)                // $350,000 for 2025 plan year
  ADR_i            = ElectiveDeferral_i / CappedComp_i         // Exclude catch-up; INCLUDE $0-deferral eligible NHCEs!
  ADP_NHCE         = mean(ADR_i for ALL eligible NHCEs)

  3-Bracket Statutory Ceiling (Exact Closed Form):
    ADP_NHCE < 2.00%         -> Max_HCE = ADP_NHCE * 2.00
    2.00% <= ADP_NHCE <= 8%  -> Max_HCE = ADP_NHCE + 2.00%
    ADP_NHCE > 8.00%         -> Max_HCE = ADP_NHCE * 1.25
    Compact Identity         -> Max_HCE = max(ADP_NHCE * 1.25, min(ADP_NHCE * 2.00, ADP_NHCE + 0.02))

  Two-Step Excess Contribution Method (When ADP_HCE > Max_HCE):
    Step 1 (Pct-Leveling)    : Lower highest-ADR HCEs down sequentially until mean(HCE_ADR) === Max_HCE
                               TotalExcessPool = sum(OrigDeferral_i - LeveledADR_i * CappedComp_i)
    Step 2 (Dollar-Leveling) : Lower highest-DOLLAR HCE deferrals sequentially until sum(Cuts) === TotalExcessPool
    Catch-Up Rechar (§414(v)): Rechar_i = min(Step2Alloc_i, UnusedCatchUpRoom_i)   // Stays in plan tax-advantaged!
    NetTaxableRefund_i       = Step2Alloc_i - Rechar_i                             // Distribute by March 15!
```

- **Why the IRS Two-Step Method Shocks Executives (Worked Proof):** On our 10-employee 2026 census (`4` HCEs, `6` NHCEs including `E10` deferring `$0.00`), **`ADP_NHCE = 4.50%`** (dropping `E10` falsely inflates `ADP_NHCE` to **`5.40%`**!), setting the statutory passing ceiling at **`6.50%`** (`4.50% + 2.00%`). Meanwhile **`ADP_HCE = 10.72%`** (**FAIL**; note `ACP` passes cleanly at `2.75% <= 4.50%`):
  - **Step 1 (Percentage-Leveling):** Founder/CEO `E01` (`$420K` comp capped at **`$360,000`**, `$23,200` deferral) has an ADR of **`6.44%`**—*already below* the `6.50%` ceiling (`$0.00` Step 1 excess!). Owner's spouse `E04` (`$90,000` comp, `40%` §318 attribution, `$12,600` deferral -> **`14.00%` ADR**), `E03` (`13.00%`), and `E02` (`9.42%`) level down to **`6.52%`** (`mean([6.52, 6.52, 6.52, 6.44]) = 6.50%`), producing a **Total Excess Pool of `$25,951.85`**.
  - **Step 2 (Dollar-Leveling) + SECURE 2.0 Age 60–63 Super Catch-Up Rescue:** Step 2 completely ignores Step 1 percentages and chops the **highest dollar deferrals** (`E02 $24,500`, `E03 $23,400`, `E01 $23,200`) down to `$15,049.38`! Remarkably, `E04` (who caused `$6,733.33` in Step 1!) gets **`$0.00` refund**, while Founder `E01` (`$0.00` in Step 1!) gets hit with **`$8,150.61`**! Because `E01` is **Age 61**, SECURE 2.0's **`$11,250` Super Catch-Up** absorbs ALL **`$8,150.61`** (`$0.00` taxable refund—saving `$150.61` vs. regular Age 50 `$8,000` catch-up!). VP Sales `E02` (Age 54) absorbs `$8,000.00` regular catch-up, leaving **`$1,450.62`** taxable refund, while `E03` (Age 38) owes **`$8,350.62`**—cutting total taxable refunds from `$25,951.85` down to **`$9,801.24`**!

```text
2026 US 401(k) Nondiscrimination, Top-Heavy & Form 5500 Audit Pipeline
 ├─ 1. Classify:      Tag HCE (>5% + §318 or >$160K 2025) & Key (§416) -> Cap Comp @ $360,000 (§401(a)(17))
 ├─ 2. ADP/ACP Test:  Include $0-Deferral Eligible NHCEs -> 3-Bracket Limit -> 2-Step Pct-Then-Dollar Leveling
 ├─ 3. Cure & Shield: Apply Age 50 ($8K) / Age 60-63 ($11.25K) Catch-Up -> Compare 5330 10% vs QNEC vs Safe Harbor
 └─ 4. ERISA Traps:   Run §416 60% Top-Heavy Minimum (3%) & Form 5500 100-Balance (80-120 Rule) IQPA Audit Check
```

## 2. March 15 Form 5330 `10%` Excise Tax, Bottom-Up QNEC, Safe Harbor, IRC §416 Top-Heavy & Form 5500

- **Four Remediation Paths Compared (Dollar-for-Dollar):**
  1. **Timely Corrective Refunds (by March 15, 2027):** Distribute **`$9,801.24`** (plus allocable gap/earnings) to `E02`/`E03`; `$0.00` employer excise tax (`$16,150.61` stays sheltered via catch-up recharacterization).
  2. **Late Corrective Refunds (March 16 – Dec 31):** Triggers a **`10.00%` IRS Form 5330 employer excise tax** = **`$980.12`** (`10% × $9,801.24`; missing Dec 31 risks plan disqualification requiring EPCRS 1-to-1 QNEC correction).
  3. **Bottom-Up QNEC (`Treas. Reg. §1.401(k)-2(a)(6)(iv)` — `5.00%` Anti-Abuse Cap):** To pass without *any* HCE refunds (`ADP_HCE = 10.72%`), `ADP_NHCE` must rise from `4.50%` to **`8.57%`** (`10.72% / 1.25`, crossing into the `> 8%` `1.25x` bracket!). Funding the lowest-paid NHCEs first (`E10` `$40K` through `E06` `$95K`) subject to the IRS **`5.00%` per-NHCE anti-abuse cap** (greater of `5%` or `2×` representative rate) costs **`$15,968.97`** in 100%-vested employer cash.
  4. **Safe Harbor Election (Next Plan Year — Exempts ADP/ACP & Top-Heavy!):** A **`3.00%` Safe Harbor Non-Elective Contribution** costs **`$13,200.00`** (NHCE-only) or **`$39,900.00`** (all employees across `$1,330,000` capped payroll), while a **`4.00%` Basic Match** (`100%` on first `3%` + `50%` on next `2%`) caps at **`$53,200.00`** (`100%` participation)—completely eliminating ADP/ACP testing AND satisfying Top-Heavy minimums!

```text
IRC §416 60% Top-Heavy & Form 5500 100-Account-Balance IQPA Audit Formulas
  IsKeyEmployee_2026 = (OwnerPct > 5%) OR (OwnerPct > 1% AND Comp > $150K) OR (Officer AND Comp > $235K)
  TopHeavyRatio      = Sum(KeyEmployeeBalances + AddBacks) / Sum(AllActiveBalances)
  IsTopHeavy         = TopHeavyRatio > 60.00%                  // Triggers 3% minimum for ALL non-Key employees!

  Form5500_IQPA_Audit= (Balances_Jan1 >= 121) OR (Balances_Jan1 >= 100 AND FiledLargePriorYear)
  // DOL 2023+ Rule: Count ONLY participants with Account Balance > $0.00 (NOT eligible-but-$0 employees!)
```

- **IRC §416 `60.00%` Top-Heavy & Form 5500 `100`-Account-Balance IQPA Audit Cliff:** Notice that `E03` (Principal Engineer, `$180K`, non-owner, non-officer) is an **HCE** but **NOT a Key Employee** (`E01`, `E02` officer `> $235K`, and `E04` `40%` attributed owner are Key!). Key Employee balances total **`$1,185,000.00`** out of **`$1,700,000.00`** = **`69.71% > 60.00%` (TOP-HEAVY!)**, triggering a mandatory **`3.00%` minimum contribution (`$18,600.00`)** across all `$620,000.00` of non-Key capped payroll (including `E03`!). Meanwhile, under the **DOL Form 5500 participant-counting rule**, an employer with `142` eligible employees but only **`118` participants with balances `> $0.00`** stays a **Small Plan (Form 5500-SF, `$0` audit fee)** under the **80–120 Transition Rule**; crossing to **`124` balances** triggers a `$15,000–$25,000` **IQPA CPA audit** unless the plan executes a **SECURE 2.0 `<= $7,000` mandatory force-out** of `8` terminated small accounts before Jan 1 (dropping back to **`116` balances**!).

## 3. Runnable Node.js 2026 US 401(k) ADP/ACP, Leveling, QNEC & Top-Heavy Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

const COMP_CAP = 360000, HCE_LOOKBACK = 160000, KEY_OFFICER = 235000;
const maxAllowed = (nhceAvg) => Math.max(nhceAvg * 1.25, Math.min(nhceAvg * 2.00, nhceAvg + 0.02));
const avg = (arr, fn) => arr.reduce((s, x) => s + fn(x), 0) / arr.length;

const census = [
  { id: 'E01', role: 'Founder/CEO (Age 61, 40% Own)', age: 61, ownerPct: 40, officer: true, priorComp: 420000, comp: 420000, deferral: 23200, match: 9000, bal: 680000 },
  { id: 'E02', role: 'VP Sales (Age 54, Officer)', age: 54, ownerPct: 0, officer: true, priorComp: 260000, comp: 260000, deferral: 24500, match: 6500, bal: 410000 },
  { id: 'E03', role: 'Principal Eng (Age 38, HCE)', age: 38, ownerPct: 0, officer: false, priorComp: 180000, comp: 180000, deferral: 23400, match: 5400, bal: 145000 },
  { id: 'E04', role: 'Owner Spouse (Age 45, §318)', age: 45, ownerPct: 40, officer: false, priorComp: 90000, comp: 90000, deferral: 12600, match: 2700, bal: 95000 },
  { id: 'E05', role: 'Sr Analyst (NHCE)', age: 34, ownerPct: 0, officer: false, priorComp: 110000, comp: 110000, deferral: 8800, match: 3300, bal: 120000 },
  { id: 'E06', role: 'Product Mgr (NHCE)', age: 31, ownerPct: 0, officer: false, priorComp: 95000, comp: 95000, deferral: 5700, match: 2850, bal: 95000 },
  { id: 'E07', role: 'Account Exec (NHCE)', age: 29, ownerPct: 0, officer: false, priorComp: 80000, comp: 80000, deferral: 4000, match: 2400, bal: 70000 },
  { id: 'E08', role: 'Ops Lead (NHCE)', age: 36, ownerPct: 0, officer: false, priorComp: 65000, comp: 65000, deferral: 3250, match: 1950, bal: 55000 },
  { id: 'E09', role: 'Support Spec (NHCE)', age: 26, ownerPct: 0, officer: false, priorComp: 50000, comp: 50000, deferral: 1500, match: 1500, bal: 30000 },
  { id: 'E10', role: 'Warehouse (NHCE, $0 Defer)', age: 24, ownerPct: 0, officer: false, priorComp: 40000, comp: 40000, deferral: 0, match: 0, bal: 0 },
].map((e) => {
  const isHce = e.ownerPct > 5 || e.priorComp > HCE_LOOKBACK;
  const isKey = e.ownerPct > 5 || (e.ownerPct > 1 && e.comp > 150000) || (e.officer && e.comp > KEY_OFFICER);
  const cappedComp = Math.min(e.comp, COMP_CAP);
  const catchUpLimit = e.age >= 60 && e.age <= 63 ? 11250 : e.age >= 50 ? 8000 : 0;
  return { ...e, isHce, isKey, cappedComp, adr: e.deferral / cappedComp, acr: e.match / cappedComp, catchUpLimit };
});

const hces = census.filter((e) => e.isHce), nhces = census.filter((e) => !e.isHce);
const adpNhce = avg(nhces, (x) => x.adr), adpHce = avg(hces, (x) => x.adr), maxAdp = maxAllowed(adpNhce);
const acpNhce = avg(nhces, (x) => x.acr), acpHce = avg(hces, (x) => x.acr), maxAcp = maxAllowed(acpNhce);

// Step 1: Percentage-Leveling -> Total Excess Pool
const s1 = hces.map((h) => ({ ...h, lvlAdr: h.adr })).sort((a, b) => b.lvlAdr - a.lvlAdr);
let excessPts = s1.reduce((s, x) => s + x.lvlAdr, 0) - maxAdp * s1.length;
for (let k = 0; k < s1.length && excessPts > 1e-12; k++) {
  const next = k + 1 < s1.length ? s1[k + 1].lvlAdr : 0;
  const drop = Math.min(s1[k].lvlAdr - next, excessPts / (k + 1));
  for (let j = 0; j <= k; j++) s1[j].lvlAdr -= drop;
  excessPts -= drop * (k + 1);
}
let excessPool = 0;
for (const h of s1) { h.s1Excess = r2(h.deferral - r2(h.lvlAdr * h.cappedComp)); excessPool = r2(excessPool + h.s1Excess); }

// Step 2: Dollar-Leveling + SECURE 2.0 Catch-Up Recharacterization
const s2 = hces.map((h) => ({ ...h, workDef: h.deferral })).sort((a, b) => b.workDef - a.workDef);
let rem = excessPool;
for (let k = 0; k < s2.length && rem > 0.001; k++) {
  const next = k + 1 < s2.length ? s2[k + 1].workDef : 0;
  const cut = Math.min(s2[k].workDef - next, rem / (k + 1));
  for (let j = 0; j <= k; j++) s2[j].workDef -= cut;
  rem -= cut * (k + 1);
}
const cutIdx = s2.map((h, i) => (h.deferral - h.workDef > 0.0001 ? i : -1)).filter((i) => i >= 0);
let run = 0;
for (let i = 0; i < s2.length; i++) {
  const h = s2[i];
  h.alloc = h.deferral - h.workDef <= 0.0001 ? 0 : i === cutIdx[cutIdx.length - 1] ? r2(excessPool - run) : r2(h.deferral - h.workDef);
  if (i !== cutIdx[cutIdx.length - 1]) run = r2(run + h.alloc);
  h.rechar = r2(Math.min(h.alloc, h.catchUpLimit));
  h.refund = r2(h.alloc - h.rechar);
}
const totRechar = r2(s2.reduce((s, h) => s + h.rechar, 0)), totRefund = r2(s2.reduce((s, h) => s + h.refund, 0));

// Remedies: Form 5330 10% Excise vs Bottom-Up QNEC (5% anti-abuse cap) vs Safe Harbor 3%/4%
const excise5330 = r2(totRefund * 0.10);
const reqNhceAdp = adpHce > 0.10 ? adpHce / 1.25 : adpHce - 0.02;
let needPts = Math.max(0, reqNhceAdp * nhces.length - nhces.reduce((s, x) => s + x.adr, 0));
const qnec = [...nhces].sort((a, b) => a.cappedComp - b.cappedComp).map((n) => {
  const give = Math.min(0.05, needPts); needPts = Math.max(0, needPts - give);
  return { id: n.id, comp: n.cappedComp, give, amt: r2(n.cappedComp * give) };
});
const totQnec = r2(qnec.reduce((s, x) => s + x.amt, 0));
const nhceComp = nhces.reduce((s, x) => s + x.cappedComp, 0), allComp = census.reduce((s, x) => s + x.cappedComp, 0);

// IRC §416 Top-Heavy Test & Form 5500 100-Balance IQPA Check
const keyBal = census.filter((e) => e.isKey).reduce((s, e) => s + e.bal, 0);
const totBal = census.reduce((s, e) => s + e.bal, 0);
const thRatio = keyBal / totBal;
const nonKeyComp = census.filter((e) => !e.isKey).reduce((s, e) => s + e.cappedComp, 0);

console.log('ADP_ACP:', { adpNhce: pct(adpNhce), maxAdp: pct(maxAdp), adpHce: pct(adpHce), buggyNoZero: pct(avg(nhces.filter((x) => x.deferral > 0), (x) => x.adr)), acpNhce: pct(acpNhce), maxAcp: pct(maxAcp), acpHce: pct(acpHce) });
console.log('STEP1_PCT:', s1.map((h) => ({ id: h.id, adr: pct(h.adr), lvl: pct(h.lvlAdr), s1Excess: $(h.s1Excess) })), 'POOL:', $(excessPool));
console.log('STEP2_DOLLAR:', s2.map((h) => ({ id: h.id, age: h.age, def: $(h.deferral), alloc: $(h.alloc), rechar: $(h.rechar), refund: $(h.refund) })), { totRechar: $(totRechar), totRefund: $(totRefund), tieProof: $(r2(totRechar + totRefund - excessPool)) });
console.log('REMEDIES_&_TH:', { excise5330: $(excise5330), totQnec: $(totQnec), sh3Nhce: $(r2(nhceComp * 0.03)), sh3All: $(r2(allComp * 0.03)), sh4MatchMax: $(r2(allComp * 0.04)), thRatio: pct(thRatio), thMin3Pct: $(r2(nonKeyComp * 0.03)) });
```

## 4. Verified 2026 401(k) ADP/ACP, 2-Step Leveling, Remedies, Top-Heavy & Form 5500 Tie-Out

**2026 Participant Census Classification (`§401(a)(17)` `$360K` Cap, `§414(q)` `$160K` HCE, `§416` Key Employee):**

| ID | Role (`Age` / Ownership) | Capped Comp | Deferral (`ADR`) | Match (`ACR`) | Class (`HCE` / `Key`) | Catch-Up Cap | Plan Balance |
| :---: | :--- | ---: | ---: | ---: | :---: | ---: | ---: |
| **`E01`** | Founder/CEO (`61`, `40%` Owner) | **`$360,000.00`** *(Capped)* | `$23,200.00` (`6.44%`) | `$9,000.00` (`2.50%`) | **`HCE` / `KEY`** | **`$11,250.00`** | `$680,000.00` |
| **`E02`** | VP Sales (`54`, Officer `>$235K`) | `$260,000.00` | `$24,500.00` (`9.42%`) | `$6,500.00` (`2.50%`) | **`HCE` / `KEY`** | **`$8,000.00`** | `$410,000.00` |
| **`E03`** | Principal Eng (`38`, `>$160K` prior) | `$180,000.00` | `$23,400.00` (`13.00%`) | `$5,400.00` (`3.00%`) | **`HCE` / `NON-KEY`** | `$0.00` | `$145,000.00` |
| **`E04`** | Owner Spouse (`45`, `40%` §318 Attr.) | `$90,000.00` | `$12,600.00` (`14.00%`) | `$2,700.00` (`3.00%`) | **`HCE` / `KEY`** | `$0.00` | `$95,000.00` |
| **`E05–E09`** | `5` Deferring NHCEs (`$110K`–`$50K`) | `$400,000.00` | `$23,250.00` (`8%`–`3%`) | `$12,000.00` (`3.00%`) | `NHCE` / `NON-KEY` | `$0.00` | `$370,000.00` |
| **`E10`** | Warehouse Coord (`24`, `$0` Defer) | `$40,000.00` | **`$0.00` (`0.00%`)** | `$0.00` (`0.00%`) | `NHCE` / `NON-KEY` | `$0.00` | `$0.00` |
| **Test** | **ADP (`4.50%` NHCE -> `6.50%` Max)** | **`10.72%` HCE -> FAIL!** | *(No-Zero Bug: `5.40%`!)* | **ACP `2.75% <= 4.50%` PASS** | **Top-Heavy: `69.71%`** | **`>60%` YES!** | **`$1,700,000.00`** |

**IRS Two-Step Excess Contribution Leveling & SECURE 2.0 Catch-Up Recharacterization (`$0.00` Exact Pool Proof):**

| HCE | Orig ADR -> Step 1 Lvld | **Step 1 Excess (`Pct`)** | Orig Deferral (`$`) | **Step 2 Alloc (`Dollar`)** | **Catch-Up Rechar.** | **Net Taxable Refund** | Why Step 2 Flips Step 1 |
| :---: | :---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **`E02`** | `9.42%` -> `6.52%` | `$7,551.85` | **`$24,500.00`** | **`$9,450.62`** | `-$8,000.00` (Age 54) | **`$1,450.62`** | Regular `$8K` catch-up leaves `$1,450.62` |
| **`E03`** | `13.00%` -> `6.52%` | `$11,666.67` | **`$23,400.00`** | **`$8,350.62`** | `$0.00` (Age 38) | **`$8,350.62`** | Under 50 -> full taxable 1099-R refund |
| **`E01`** | **`6.44%` -> `6.44%`** | **`$0.00`** | **`$23,200.00`** | **`$8,150.61`** | **`-$8,150.61` (Age 61!)** | **`$0.00`** | **`$11.25K` Super Catch-Up saves `$150.61`!** |
| **`E04`** | `14.00%` -> `6.52%` | `$6,733.33` | `$12,600.00` | **`$0.00`** | `$0.00` | **`$0.00`** | Highest ADR (`14%`), yet `$0` Step 2 cut! |
| **Total** | **HCE Avg `= 6.50%`** | **`$25,951.85`** | `$83,700.00` | **`$25,951.85`** | **`-$16,150.61`** | **`$9,801.24`** | **`$0.00` Variance (`$16,150.61 + $9,801.24`)** |

**Remediation Cost Matrix, IRC §416 Top-Heavy Minimum & Form 5500 `100`-Balance IQPA Audit Threshold:**

| Compliance Strategy / ERISA Threshold | Cash / Tax Cost | Key Statutory Rule & Executive Outcome |
| :--- | ---: | :--- |
| **Timely Refund by March 15 (`1099-R`)** | **`$0.00` Employer Tax** | Refund `$9,801.24` to `E02`/`E03`; `$16,150.61` sheltered inside plan via catch-ups |
| **Missed March 15 -> IRS Form 5330 (`10%`)** | **`$980.12` Excise Tax** | `10% × $9,801.24` employer penalty (March 16 – Dec 31; disqualification risk past Dec 31) |
| **Bottom-Up QNEC (`5.00%` Anti-Abuse Cap)** | **`$15,968.97` Employer** | `5%` to `E10` (`$2K`), `E09` (`$2.5K`), `E08` (`$3.25K`), `E07` (`$4K`) + `4.44%` to `E06` (`$4,218.97`) -> `ADP_NHCE = 8.57%` |
| **Safe Harbor `3%` Non-Elective / `4%` Match** | **`$13,200` (NHCE) / `$39,900` (All)** | `4%` Basic Match max `$53,200.00`; exempts ADP/ACP AND satisfies Top-Heavy minimum! |
| **IRC §416 Top-Heavy (`69.71% > 60.00%`)** | **`$18,600.00` Minimum** | `3.00% × $620,000.00` non-Key capped comp (`E03` + `E05–E10`) mandatory next plan year |
| **Form 5500 IQPA Audit (`124` -> `116` Bals.)** | **`$0` vs. `$15K–$25K` Audit** | `142` eligible / `118` balances = Small Plan (80–120 Rule); `$7K` force-out of `8` termed restores Small Plan! |

> *Disclaimer: Technical educational and preparation reference for U.S. 401(k) ADP/ACP nondiscrimination testing (`IRC §401(k)/(m)`, `Treas. Reg. §1.401(k)-2`), SECURE 2.0 catch-up recharacterization, Form 5330 excise taxes, IRC §416 Top-Heavy rules, and DOL Form 5500 IQPA audit thresholds only—not ERISA attorney, Third-Party Administrator (TPA), CPA, or IRS/DOL compliance advice. Confirm allocable gain/loss calculations, prior-year vs. current-year testing elections, Top-Paid Group `20%` elections, SECURE 2.0 §603 mandatory Roth catch-up rules, and plan document language with your TPA and ERISA counsel.*

*Author disclosure: I maintain the browser-local 401(k) ADP/ACP nondiscrimination, HCE leveling, QNEC, and Top-Heavy compliance workbench [Plan401kSheet](https://plan401k.hanzilla.co), its zero-dependency MIT open-source Node.js CLI companion [plan401k-adp-acp-top-heavy-cli](https://github.com/hanzili/plan401k-adp-acp-top-heavy-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these IRC §401(a)(17) caps, 3-bracket ADP/ACP tests, IRS two-step dollar-leveling solvers, SECURE 2.0 Age 60–63 catch-up recharacterizations, and Form 5500 100-balance audit checks entirely client-side.*
