---
title: 'Engineering a 2026 California Labor Code Payroll Audit Engine in JavaScript: §510 Overtime/Double-Time, §226.7 Meal/Rest Premiums, Ferra v. Loews, §203 & AB 2288 PAGA Math'
published: true
tags: [nodejs, payroll, hr, california]
description: 'Deterministic 2026 California Labor Code payroll & PAGA audit engine in JavaScript: §510 daily overtime (>8h), double-time (>12h), weekly >40h non-pyramiding & 7th-consecutive-day rules, Ferra v. Loews blended Regular Rate of Pay for §226.7 meal/rest premiums (max 2 premiums/day cap), Alvarado v. Dart flat-sum bonus divisor trap, §203 30-day waiting-time penalties, and 2024 AB 2288 / SB 92 PAGA civil penalty exposure bands (15%/30% caps & $0 cure).'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/60-california-labor-code-meal-rest-overtime-paga-audit-guide.md'
---

**Generic federal FLSA payroll spreadsheets** fail California DLSE wage-and-hour audits and trigger six-figure PAGA class claims across five recurring engineering bugs: calculating **overtime and `LC §226.7` meal/rest break premiums at the base hourly wage (`$28.00/hr`)** instead of the blended **Regular Rate of Pay (`$32.00/hr`)** required by *Ferra v. Loews Hollywood Hotel* (2021)—underpaying a single 61-hour crunch week by **`-$56.00`** (`-$48.00` bonus OT + `-$8.00` meal/rest premium shortfall) and turning an `$8.00` rounding miss into a **`$7,680.00`** `LC §203` waiting-time penalty upon separation; double-counting (pyramiding) daily overtime hours against the 40-hour weekly threshold or omitting **California's 7th-consecutive-day rule (`8h @ 1.5x + >8h @ 2.0x`)** under `LC §510(a)`; paying **3 break premiums** on a 13-hour shift with two missed meal periods and one missed rest break instead of enforcing **`LC §226.7(c)`'s statutory cap of 1 meal premium + 1 rest premium (`max 2 hours/workday`)**; applying the total-hours production-bonus divisor (`61h`) to a **flat-sum attendance bonus** instead of the non-overtime-hours divisor (`40h`) mandated by *Alvarado v. Dart Container Corp.* (2018)—missing **`+$153.30`** in a single week; and modeling PAGA exposure under pre-2024 rules instead of the **2024 AB 2288 / SB 92 reform caps (`15%` proactive / `30%` 60-day post-notice / `$0` full cure)**. Running California wage-and-hour audit engines locally keeps employee timecards, payroll rosters, and PAGA settlement reserves confidential.

## 1. `LC §510` Daily/Weekly/7th-Day Overtime, *Ferra v. Loews* Regular Rate & `§226.7` Break Premium Cap

Unlike federal FLSA (which triggers `1.5x` overtime only past 40 weekly hours), **California Labor Code `§510(a)`** layers three concurrent overtime clocks—daily, weekly, and 7th-consecutive-workday—while strictly prohibiting **pyramiding** (hours already paid at daily `1.5x` or `2.0x` do NOT count toward the 40-hour straight-time weekly threshold):

```text
California Labor Code §510(a), §226.7(c) & Regular Rate Equations
  Days 1-6 Daily Buckets   : 0–8h = Straight Time (1.0x) | >8–12h = Daily OT (1.5x) | >12h = Daily DT (2.0x)
  Weekly >40h (No Pyramid) : Only cumulative Straight-Time hours count toward 40h; ST hours >40 -> Weekly OT (1.5x)
  7th Consecutive Day Rule : If worked all 7 days of same workweek -> First 8h = 1.5x OT | Hours >8 = 2.0x DT

  Regular Rate of Pay (RROP — Nondiscretionary Production Bonus):
    BonusPerHr  = NondiscretionaryProductionBonus / TotalHoursWorked     // $244.00 / 61.0h = $4.0000/hr
    RegularRate = BaseHourlyRate + BonusPerHr                            // $28.00 + $4.00 = $32.0000/hr
    WorkWages   = (ST * RROP) + (OT * 1.5 * RROP) + (DT * 2.0 * RROP)
                = (BaseRate * TotalHrs) + ProdBonus + (0.5 * RROP * OT) + (1.0 * RROP * DT)  // Exact identity!

  Flat-Sum Attendance Bonus Trap (Alvarado v. Dart Container Corp., 2018):
    FlatBonusPerHr = FlatSumBonus / NonOvertimeHoursWorked               // $244.00 / 40.0h = $6.1000/hr!
    ExtraOT        = (OT * 1.5 * FlatBonusPerHr) + (DT * 2.0 * FlatBonusPerHr)  // 1.5x & 2.0x, NOT 0.5x & 1.0x!

  Meal & Rest Break Premiums (LC §226.7(c) & Ferra v. Loews, 2021):
    MealPremiumHrs = (MissedMeal1 || MissedMeal2) ? 1 : 0                // MAX 1 meal premium/workday!
    RestPremiumHrs = (MissedRestBreak)            ? 1 : 0                // MAX 1 rest premium/workday!
    BreakPremiumPay = (MealPremiumHrs + RestPremiumHrs) * RegularRate    // MUST use RROP ($32), NOT Base ($28)!
```

- **Worked 13-Hour Crunch Day (`Day 4`) & 7-Consecutive-Day Workweek (`61.0` Total Hours):** Consider a non-exempt California technician paid **`$28.00/hr` base** plus a **`$244.00` nondiscretionary production bonus** across a 7-consecutive-day workweek: Mon `8h`, Tue `8h`, Wed `8h`, **Thu `13h`** (`8h ST + 4h Daily OT + 1h Daily DT`), Fri `8h` (cumulative straight time hits exactly `40.0h`), **Sat `6h`** (because straight time is already at `40.0h`, all `6.0h` become Weekly OT at `1.5x` without pyramiding Thu's `5h` of daily OT/DT), and **Sun `10h`** (7th consecutive day: `8.0h @ 1.5x + 2.0h @ 2.0x`). Total buckets = **`40.0h ST` + `18.0h OT` + `3.0h DT` = `61.0h`**.
- **Exact *Ferra v. Loews* Regular Rate & Break Premium Cap:** Dividing the `$244.00` production bonus by `61.0` total hours adds **`$4.00/hr`**, raising the blended **Regular Rate of Pay (`RROP`)** from `$28.00/hr` to **`$32.00/hr`**. On Day 4 (`13h`), the employee missed BOTH the 1st meal period (due before the end of hour 5) and the 2nd meal period (due before the end of hour 10—unwaivable past 12 hours), plus an afternoon rest break. Under `LC §226.7(c)` and *United Parcel Service v. Superior Court* (2011), missing two meal periods on the same day yields **1 meal premium** (not 2), plus **1 rest premium** = **`2` premium hours total** (statutory daily max). Paying those `2` hours at `$32.00/hr` equals **`$64.00`** (`$32.00` meal + `$32.00` rest), bringing total gross weekly compensation to **`$2,400.00`** (`$2,336.00` work wages + `$64.00` break premiums).
- **The `$56.00` Base-Rate Payroll Bug & *Alvarado* Flat-Sum Trap:** A legacy payroll system that pays overtime and break premiums at the `$28.00` base rate pays `$2,288.00` work wages (`-$48.00` bonus-OT shortfall) plus `$56.00` break premiums (`-$8.00` *Ferra* shortfall) = `$2,344.00` (**`-$56.00` total underpayment**). Worse, if that exact `$244.00` were a **flat-sum weekend attendance bonus** (independent of output/hours), *Alvarado v. Dart Container* mandates dividing by **non-overtime hours (`40.0h`)** (`$6.10/hr`) and multiplying by `1.5x` (`18h * $9.15 = $164.70`) and `2.0x` (`3h * $12.20 = $36.60`), lifting total work wages to **`$2,489.30`** (**`+$153.30`** higher than the production-bonus method!).

```text
2026 California Wage-and-Hour & PAGA Compliance Pipeline
 ├─ 1. Bucket Hours:    Split Daily (>8h OT, >12h DT) -> Weekly >40h ST (no pyramid) -> 7th Day (8h OT, >8h DT)
 ├─ 2. Blended RROP:    Production Bonus / TotalHrs vs Flat-Sum Bonus / Non-OT Hrs (Alvarado) -> RROP
 ├─ 3. §226.7 & §203:   Cap breaks at 1 meal + 1 rest/day @ RROP (Ferra); project 30-day §203 waiting time
 └─ 4. AB 2288 PAGA:    Quantify Uncapped ($100/$200) vs 30% Post-Notice vs 15% Proactive vs $0 Cure
```

## 2. `LC §203` Waiting-Time Penalties (*Naranjo*) & 2024 AB 2288 / SB 92 PAGA Exposure Bands

- **`LC §203` Waiting-Time Penalties (`30` Calendar Days Max):** Under *Naranjo v. Spectrum Security Services, Inc.* (2022), unpaid `§226.7` meal and rest break premiums are **wages**—meaning a willful failure to pay that `$8.00` *Ferra* shortfall (or `$56.00` total weekly underpayment) at termination triggers `LC §203` waiting-time penalties equal to **one full day's wages per calendar day late, capped at `30` calendar days**. At an 8-hour regular daily schedule (`8h * $32.00 RROP = $256.00/day`), the 30-day `§203` penalty is **`$7,680.00`** (`137x` the `$56.00` underlying underpayment!). Computing `§203` at the `$28.00` base rate (`$224.00/day * 30 = $6,720.00`) understates litigation reserve by **`-$960.00` per terminated employee**.
- **2024 PAGA Reform (`AB 2288` & `SB 92`, `LC §§2699, 2699.3`):** Effective for LWDA PAGA notices filed on or after **June 19, 2024** (expanded cure procedures effective **October 1, 2024**), California overhauled PAGA penalty scaling and penalty distribution:

```text
2024 AB 2288 / SB 92 PAGA Civil Penalty Equations (LC §§2699 & 2699.3)
  Employee-Pay-Periods (EPP) = Headcount * PayPeriodsIn1YrSOL   // 50 emps * 26 biweekly PP = 1,300 EPP
  Default Civil Penalty      = EPP * $100.00                    // $130,000.00 (65% LWDA / 35% Employees!)
  Malicious / Repeat Finding = EPP * $200.00                    // Only after court/agency finding or malice!
  Isolated Violation Cap     = min(PP, 4) * Headcount * $50.00  // <= 30 days or <= 4 consecutive pay periods
  Weekly Payroll Equalizer   = 50% reduction on weekly pay-period counts (matches biweekly exposure!)

  "All Reasonable Steps" & Cure Reduction Tiers (LC §2699(g), (h), (j)):
    Post-Notice 60-Day Compliance (§2699(h)) : 30% of Default Penalty   // -$91,000.00 savings!
    Proactive Pre-Notice Steps   (§2699(g)) : 15% of Default Penalty   // -$110,500.00 savings!
    Cure WITHOUT All Reasonable Steps       : $15.00 * EPP             // Plus 3-yr back wages + 7% interest
    All Reasonable Steps + Full Cure (§2699j): $0.00 Civil Penalty!     // Complete civil penalty elimination
```

- **Why Periodic Payroll Audits Pay for Themselves `5x`–`10x` Under AB 2288:** On a **50-employee** non-exempt California workforce paid biweekly (`26` pay periods/year = **`1,300` employee-pay-periods**), an uncapped `$100` PAGA claim creates **`$130,000.00`** in civil penalty exposure (**`$84,500.00`** LWDA `65%` share + **`$45,500.00`** employees `35%` share—raised from `25%` under AB 2288), or **`$260,000.00`** if malicious/repeat-finding triggers `$200`. Documenting proactive **"all reasonable steps"** *before* receiving a PAGA notice or personnel-file request (periodic payroll audits, written compliant policies, supervisor training, and corrective action) slashes maximum civil penalties by **`85%`** to **`$19,500.00`** (`15%` cap)—and combining all reasonable steps with a formal statutory **cure** (3-year back wages + `7%` statutory interest + reasonable fees) eliminates the civil penalty entirely to **`$0.00`**.

## 3. Runnable Node.js 2026 California Wage, *Ferra v. Loews*, `§203` & PAGA Audit Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const r4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;
const usd = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// 1. California LC §510 Daily/Weekly/7th-Day Hour Classifier + §226.7 Break Premium Cap
export function auditCaWorkweek({ baseRate, prodBonus, days }) {
  let cumSt = 0;
  const worked7Consec = days.length === 7 && days.every((d) => d.hrs > 0);
  const dailyRows = days.map((d, idx) => {
    let st = 0, ot = 0, dt = 0;
    if (idx === 6 && worked7Consec) {
      // LC §510(a): 7th consecutive workday in same workweek -> first 8h @ 1.5x, >8h @ 2.0x
      ot = Math.min(d.hrs, 8);
      dt = Math.max(0, d.hrs - 8);
    } else {
      const dailySt = Math.min(d.hrs, 8);
      const dailyOt = Math.max(0, Math.min(d.hrs, 12) - 8);
      const dailyDt = Math.max(0, d.hrs - 12);
      // No pyramiding: only straight-time hours accrue toward 40h weekly cap
      const remWeeklySt = Math.max(0, 40 - cumSt);
      st = Math.min(dailySt, remWeeklySt);
      ot = dailyOt + (dailySt - st);
      dt = dailyDt;
      cumSt += st;
    }
    // LC §226.7(c): max 1 meal premium + max 1 rest premium = max 2 premiums/workday
    const mealPremHrs = (d.missedMeal1 || d.missedMeal2) ? 1 : 0;
    const restPremHrs = d.missedRest ? 1 : 0;
    return { ...d, st, ot, dt, mealPremHrs, restPremHrs, totalPremHrs: mealPremHrs + restPremHrs };
  });

  const totHrs = dailyRows.reduce((s, d) => s + d.hrs, 0);
  const totSt  = dailyRows.reduce((s, d) => s + d.st, 0);
  const totOt  = dailyRows.reduce((s, d) => s + d.ot, 0);
  const totDt  = dailyRows.reduce((s, d) => s + d.dt, 0);
  const totMealPrem = dailyRows.reduce((s, d) => s + d.mealPremHrs, 0);
  const totRestPrem = dailyRows.reduce((s, d) => s + d.restPremHrs, 0);

  // Nondiscretionary production bonus -> Regular Rate of Pay (Ferra v. Loews)
  const bonusPerHr = r4(prodBonus / totHrs);
  const rrop = r4(baseRate + bonusPerHr);
  const stPay = r2(totSt * rrop);
  const otPay = r2(totOt * rrop * 1.5);
  const dtPay = r2(totDt * rrop * 2.0);
  const workWages = r2(stPay + otPay + dtPay);
  const mealPremPay = r2(totMealPrem * rrop);
  const restPremPay = r2(totRestPrem * rrop);
  const totalPremPay = r2(mealPremPay + restPremPay);
  const grossPay = r2(workWages + totalPremPay);

  // Legacy base-rate payroll bug comparison
  const bugWorkWages = r2(totSt * baseRate + totOt * baseRate * 1.5 + totDt * baseRate * 2.0 + prodBonus);
  const bugPremPay = r2((totMealPrem + totRestPrem) * baseRate);
  const bugGrossPay = r2(bugWorkWages + bugPremPay);

  // Alvarado v. Dart Container (2018) flat-sum attendance bonus comparison (divisor = non-OT hours!)
  const alvaradoPerHr = r4(prodBonus / totSt);
  const alvaradoOtExtra = r2(totOt * alvaradoPerHr * 1.5);
  const alvaradoDtExtra = r2(totDt * alvaradoPerHr * 2.0);
  const alvaradoWorkWages = r2(bugWorkWages + alvaradoOtExtra + alvaradoDtExtra);

  // LC §203 Waiting-Time Penalty (30 calendar days max at 8h regular daily wage)
  const dailyWageRrop = r2(8 * rrop);
  const sec203Max30 = r2(dailyWageRrop * 30);
  const sec203BugBase30 = r2(8 * baseRate * 30);

  return {
    dailyRows, totHrs, totSt, totOt, totDt, bonusPerHr, rrop,
    stPay, otPay, dtPay, workWages, mealPremPay, restPremPay, totalPremPay, grossPay,
    bugWorkWages, bugPremPay, bugGrossPay,
    otBonusShortfall: r2(workWages - bugWorkWages),
    ferraShortfall: r2(totalPremPay - bugPremPay),
    weeklyUnderpay: r2(grossPay - bugGrossPay),
    alvaradoPerHr, alvaradoOtExtra, alvaradoDtExtra, alvaradoWorkWages,
    alvaradoDiffVsProd: r2(alvaradoWorkWages - workWages),
    dailyWageRrop, sec203Max30, sec203BugBase30,
  };
}

// 2. 2024 AB 2288 / SB 92 PAGA Civil Penalty Exposure Bands (LC §§2699 & 2699.3)
export function evalPagaBands({ employees, payPeriodsPerYr, isWeekly = false }) {
  const effectivePP = isWeekly ? payPeriodsPerYr * 0.5 : payPeriodsPerYr; // Weekly 50% statutory reduction
  const epp = employees * effectivePP;
  const base100 = r2(epp * 100);
  return {
    epp,
    uncappedDefault: { total: base100, lwda65: r2(base100 * 0.65), emp35: r2(base100 * 0.35) },
    malicious200: r2(epp * 200),
    isolated4PP: r2(employees * Math.min(effectivePP, 4) * 50),
    postNotice30Pct: r2(base100 * 0.30),
    proactive15Pct: r2(base100 * 0.15),
    cureNoSteps15PerEpp: r2(epp * 15),
    cureWithSteps: 0.00,
  };
}

const audit = auditCaWorkweek({
  baseRate: 28.00,
  prodBonus: 244.00,
  days: [
    { day: 'Mon (Day 1)', hrs: 8,  missedMeal1: false, missedMeal2: false, missedRest: false },
    { day: 'Tue (Day 2)', hrs: 8,  missedMeal1: false, missedMeal2: false, missedRest: false },
    { day: 'Wed (Day 3)', hrs: 8,  missedMeal1: false, missedMeal2: false, missedRest: false },
    { day: 'Thu (Day 4)', hrs: 13, missedMeal1: true,  missedMeal2: true,  missedRest: true  },
    { day: 'Fri (Day 5)', hrs: 8,  missedMeal1: false, missedMeal2: false, missedRest: false },
    { day: 'Sat (Day 6)', hrs: 6,  missedMeal1: false, missedMeal2: false, missedRest: false },
    { day: 'Sun (Day 7)', hrs: 10, missedMeal1: false, missedMeal2: false, missedRest: false },
  ],
});

const paga = evalPagaBands({ employees: 50, payPeriodsPerYr: 26, isWeekly: false });

console.log('CA_WEEKLY:', {
  hrs: `${audit.totHrs}h (ST:${audit.totSt} OT:${audit.totOt} DT:${audit.totDt})`,
  rrop: `${usd(audit.rrop)}/hr (Base ${usd(28)} + Bonus ${usd(audit.bonusPerHr)})`,
  correctGross: usd(audit.grossPay), baseRateBug: usd(audit.bugGrossPay),
  shortfall: `${usd(audit.weeklyUnderpay)} (OT:${usd(audit.otBonusShortfall)} + Ferra:${usd(audit.ferraShortfall)})`,
  alvaradoFlatSumWork: `${usd(audit.alvaradoWorkWages)} (+${usd(audit.alvaradoDiffVsProd)} vs Prod)`,
  sec203Max30: `${usd(audit.sec203Max30)} (Bug @ Base: ${usd(audit.sec203BugBase30)})`,
});
console.log('PAGA_AB2288:', {
  epp: paga.epp,
  default100: `${usd(paga.uncappedDefault.total)} (LWDA 65%: ${usd(paga.uncappedDefault.lwda65)} | Emp 35%: ${usd(paga.uncappedDefault.emp35)})`,
  malicious200: usd(paga.malicious200), isolated4PP: usd(paga.isolated4PP),
  postNotice30: usd(paga.postNotice30Pct), proactive15: usd(paga.proactive15Pct),
  cureNoSteps: usd(paga.cureNoSteps15PerEpp), cureWithSteps: usd(paga.cureWithSteps),
});
```

## 4. Verified 2026 California Payroll Reconciliation, `§203` Penalty & AB 2288 PAGA Exposure Tie-Out

**7-Consecutive-Day Workweek Hour Classification & Day-by-Day Pay Breakdown (`$28.00` Base + `$244.00` Prod. Bonus -> `$32.00` RROP):**

| Workday | Total Hrs | `1.0x` ST | `1.5x` OT | `2.0x` DT | `§226.7` Break Premiums | Statutory Rule Fired | **Exact Daily Earnings** |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | ---: |
| **Mon–Wed (Days 1–3)** | `24.0h` | `24.0h` | `0.0h` | `0.0h` | `0h` | `8.0h/day` standard shifts (`$256.00/day`) | `$768.00` |
| **Thu (Day 4 — 13h)** | `13.0h` | `8.0h` | `4.0h` | `1.0h` | **`2h` (`1` Meal + `1` Rest)** | Daily `>8h`/`>12h`; 2 missed meals capped at `1` + `1` rest @ `$32` | **`$576.00`** |
| **Fri (Day 5)** | `8.0h` | `8.0h` | `0.0h` | `0.0h` | `0h` | Cumulative ST reaches exactly `40.0h` cap | `$256.00` |
| **Sat (Day 6)** | `6.0h` | `0.0h` | `6.0h` | `0.0h` | `0h` | Weekly `>40.0h` ST cap (`No Pyramiding!`) -> all `6h` @ `1.5x` | `$288.00` |
| **Sun (Day 7 — 7th Day)** | `10.0h` | `0.0h` | `8.0h` | `2.0h` | `0h` | `LC §510(a)` 7th-Consecutive-Day: `8h @ 1.5x` + `2h @ 2.0x` | `$512.00` |
| **Weekly Total** | **`61.0h`** | **`40.0h`** | **`18.0h`** | **`3.0h`** | **`2h` (`$64.00`)** | `$1,280.00` ST + `$864.00` OT + `$192.00` DT + `$64.00` Prems | **`$2,400.00`** |

**Payroll Bug Impact, *Alvarado* Flat-Sum Sensitivity & `LC §203` Waiting-Time Escalation:**

| Audit Comparison / Penalty Component | Correct California Rule | Legacy / Base-Rate Bug | **Dollar Variance / Exposure** |
| :--- | ---: | ---: | ---: |
| **Work Wages (`40h` ST / `18h` OT / `3h` DT + `$244` Bonus)** | **`$2,336.00`** (`$32.00` RROP) | `$2,288.00` (`$28.00` OT/DT) | **`-$48.00`** bonus-OT underpayment |
| **Meal & Rest Break Premiums (`2h` Cap, *Ferra v. Loews*)** | **`$64.00`** (`2h * $32.00`) | `$56.00` (`2h * $28.00`) | **`-$8.00`** *Ferra* premium shortfall |
| **Total Weekly Gross Pay (Production Bonus)** | **`$2,400.00`** | `$2,344.00` | **`-$56.00`** total weekly underpayment |
| **If `$244` Were a Flat-Sum Bonus (*Alvarado v. Dart*)** | **`$2,489.30`** (`$6.10/hr` on `40h`) | `$2,336.00` (`$4.00/hr` on `61h`) | **`+$153.30`** work-wage delta! |
| **`LC §203` 30-Day Waiting-Time Penalty (`8h/day * 30d`)** | **`$7,680.00`** (`$256.00/day`) | `$6,720.00` (`$224.00/day`) | **`$960.00`** reserve understatement |

**2024 AB 2288 / SB 92 PAGA Civil Penalty Exposure Bands (`50` Non-Exempt Employees × `26` Biweekly Pay Periods = `1,300` EPP):**

| AB 2288 / SB 92 Statutory Tier (`LC §§2699 & 2699.3`) | Penalty Formula | **Total Civil Penalty** | LWDA `65%` / Emp `35%` Split | **Reduction vs. Default** |
| :--- | :---: | ---: | :---: | ---: |
| **Malicious / Fraudulent / Prior 5-Yr Finding** | `$200.00 * 1,300` EPP | **`$260,000.00`** | `$169,000.00` / `$91,000.00` | `+$130,000.00` (`200%`) |
| **Default Uncapped PAGA Penalty** | `$100.00 * 1,300` EPP | **`$130,000.00`** | **`$84,500.00` / `$45,500.00`** | Baseline (`100%`) |
| **Post-Notice 60-Day "All Reasonable Steps" (`§2699(h)`)** | `30%` of Default | **`$39,000.00`** | `$25,350.00` / `$13,650.00` | **`-$91,000.00` (`-70%`)** |
| **Proactive Pre-Notice "All Reasonable Steps" (`§2699(g)`)** | `15%` of Default | **`$19,500.00`** | `$12,675.00` / `$6,825.00` | **`-$110,500.00` (`-85%`)** |
| **Formal Cure *Without* All Reasonable Steps (`§2699(j)`)** | `$15.00 * 1,300` EPP | **`$19,500.00`** | `$12,675.00` / `$6,825.00` | **`-$110,500.00` (`-85%`)** |
| **Isolated Nonrecurring Event (`<= 4` PP / `30` Days)** | `$50.00 * 50 * 4` PP | **`$10,000.00`** | `$6,500.00` / `$3,500.00` | **`-$120,000.00` (`-92.3%`)** |
| **"All Reasonable Steps" + Full Statutory Cure (`§2699(j)`)** | `$0` + Back Wages + `7%` Int. | **`$0.00`** | `$0.00` / `$0.00` | **`-$130,000.00` (`-100%`)** |

> *Disclaimer: Technical educational and payroll audit reference for California Labor Code `§510`, `§226.7`, `§203`, *Ferra v. Loews*, *Alvarado v. Dart Container*, *Naranjo*, and 2024 AB 2288 / SB 92 PAGA (`§§2699, 2699.3`) calculation mechanics only—not California employment law, litigation defense, DLSE hearing, or CPA advice. Confirm industry-specific IWC Wage Orders, Alternative Workweek Schedules (`AWS`), valid meal-period waivers (`<= 6h` first meal; `<= 12h` second meal if first taken), small-employer (`<100`) LWDA cure petitions vs. large-employer (`>=100`) Early Evaluation Conferences, and local city minimum-wage ordinances with qualified California employment counsel before taking payroll or litigation action.*

*Author disclosure: I maintain the browser-local California Labor Code overtime, *Ferra v. Loews* regular-rate, meal/rest break premium, `§203` waiting-time, and AB 2288 PAGA audit workbench [CaWageAuditSheet](https://cawage.hanzilla.co), its zero-dependency MIT Node.js CLI companion [ca-labor-code-meal-overtime-paga-cli](https://github.com/hanzili/ca-labor-code-meal-overtime-paga-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these `§510` non-pyramiding clocks, `§226.7` daily caps, *Alvarado* flat-sum checks, and PAGA cure exposure bands entirely client-side.*
