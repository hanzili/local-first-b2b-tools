---
title: 'Engineering a 2026 U.S. Multi-State Payroll Engine in JavaScript: 16-State Reciprocity, Convenience-of-the-Employer Double-Tax, SUTA Reset & W-2 Box 16 Math'
published: true
tags: [nodejs, payroll, tax, finance]
description: 'Deterministic 2026/2027 U.S. multi-state payroll & SUTA/FUTA engine in JavaScript: 16-jurisdiction reciprocity agreements (PA-NJ REV-419/NJ-165, VA-MD-DC, IL-WI, IN-KY-OH-MI), NY/DE/NE/PA/CT/NJ Convenience-of-the-Employer double-tax workday allocation & resident credit caps, 50-state SUTA wage bases (WA $72,800 to CA/FL $7,000), FUTA 0.6% + 1.2% CA/NY credit-reduction surcharge, mid-year relocation SUTA credit vs reset math, and W-2 Box 15/16/17 tie-out.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/49-2026-us-multi-state-payroll-reciprocity-convenience-rule-suta-reset-math.md'
---

**Remote-first payroll spreadsheets** silently bleed cash and trigger state withholding notices across five recurring multi-state errors: failing to apply **16-jurisdiction wage reciprocity agreements** (`PA-NJ REV-419 / NJ-165`, `VA-MD-DC`, `IL-WI`, `IN-KY-OH-MI`)—or mistakenly applying reciprocity to **SUTA** when reciprocity only covers W-2 state income tax withholding; overlooking **NY, DE, NE, PA** strict and **CT, NJ** retaliatory **Convenience-of-the-Employer (COTE)** rules that drag remote home-office days back into the headquarters state and trigger `$6,600–$7,500+` per-employee double taxation; forgetting the **`+1.2%` Form 940 FUTA credit-reduction surcharge** on **CA** and **NY** wages (tripling net FUTA from `0.6%` to **`1.8%`**); triggering a **non-creditable mid-year SUTA wage-base reset** during a PEO switch or subsidiary FEIN change (wasting `$1,039.20+` per relocated employee); and flagging **W-2 Box 16** state wages as "out of balance" whenever NY's mandatory `Box 16 = Box 1` rule makes `sum(Box 16)` exceed federal Box 1. Running multi-state payroll audits locally keeps employee SSNs, home addresses, and executive compensation private.

## 1. 16-Jurisdiction Reciprocity & Convenience-of-the-Employer (COTE) Allocation Math

State income tax withholding depends on three layered tests: (1) whether a **bilateral reciprocity agreement** exists between the work state and resident state *and* the employee filed the exemption certificate, (2) whether a **Convenience-of-the-Employer (COTE)** rule overrides physical-presence workday sourcing, and (3) how the **resident state tax credit** caps double taxation on remote workdays:

```text
Multi-State Income Tax Withholding & Resident Credit Equations
  PhysWorkWages    = round(W2_Wages * (WorkStateDays / (WorkStateDays + HomeRemoteDays)))
  RecipApplies     = hasReciprocity(WorkState, ResState) AND ExemptionFormFiled

  StrictCOTE       = WorkState in {NY, DE, NE, PA} AND !RecipApplies AND !BonaFideHomeOffice
                     AND (WorkState != ResState) AND (HomeRemoteDays > 0)
  RetaliatoryCOTE  = WorkState in {CT, NJ} AND ResState in {NY, DE, NE, PA}
                     AND !RecipApplies AND !BonaFideHomeOffice AND (HomeRemoteDays > 0)
  COTE_Triggered   = StrictCOTE OR RetaliatoryCOTE

  WorkTaxableWages = RecipApplies ? 0 : (COTE_Triggered ? W2_Wages : PhysWorkWages)
  WorkStateTax     = round(WorkTaxableWages * WorkEffRate)
  ResCreditCap     = RecipApplies ? 0 : min(round(PhysWorkWages * WorkEffRate),
                                            round(PhysWorkWages * ResEffRate))
  ResNetTax        = max(0, round(W2_Wages * ResEffRate) - ResCreditCap)
  DoubleTaxPenalty = (WorkStateTax + ResNetTax) - (round(PhysWorkWages * WorkEffRate) + ResNetTax)
```

- **16 U.S. Reciprocity Jurisdictions (15 States + DC):** `DC` (`D-4A` exempts all non-DC commuters; reciprocal with `MD`/`VA`), `PA-NJ` (`REV-419` / `NJ-165`), `VA-MD-DC` (`VA-4` / `MW507` / `D-4A`), `IL-WI` (`IL-W-5-NR` / `W-220`), `IN-KY-OH-MI` (`WH-47` / `42A809` / `IT 4NR` / `MI-W4`), plus `IA` (`44-016`), `MN` (`MWR`), `MT` (`MW-4`), `ND` (`NDW-R`), and `WV` (`WV/IT-104`). (Separately, `AZ` provides Form `WEC` withholding relief for `CA/IN/OR/VA` residents via reverse tax credit rather than bilateral wage reciprocity.) Reciprocity applies **solely to W-2 wages**—never to **SUTA**, which follows the uniform 4-factor localization cascade (`Localized -> Base of Operations -> Direction & Control -> Residence`).
- **The COTE Double-Tax Trap (`NY/DE/NE/PA` Strict & `CT/NJ` Retaliatory):** Under **NY TSB-M-06(5)I**, an out-of-state remote employee assigned to a NY office owes NY tax on **100%** of remote home-office days unless the home office qualifies as a *bona fide employer office*. When a **MA resident** (`5.00%` flat tax) works `60` days in Manhattan and `180` remote days in Boston (`$160,000.00` wages, `6.25%` NY effective rate), NY taxes **`$160,000.00`** (`$10,000.00`), while MA's physical-presence credit (`Schedule OJC`, 830 CMR 62.5A.1) caps the credit to the `60 / 240 = 25.00%` (`$40,000.00`) physically worked in NY (`min($2,500.00, $2,000.00) = $2,000.00`). Combined state tax jumps to **`$16,000.00`** (`10.00%` effective)—a **`+$7,500.00`** uncredited double-tax hit! Under **NJ P.L. 2023, c. 125** and **Conn. Gen. Stat. §12-711(b)(2)(C)**, NJ and CT retaliate in kind against residents of strict COTE states: a **NY resident** working `180` days from home in NY for a **NJ** employer (`5.50%` NJ / `6.25%` NY) triggers NJ retaliatory COTE, creating **`$16,600.00`** total tax (`10.38%` effective) and a **`+$6,600.00`** double-tax surcharge.

```text
2026 Multi-State Payroll Withholding, SUTA/FUTA & W-2 Audit Pipeline
 ├─ 1. Income Tax:   Check 16-State Reciprocity Form -> Test Strict/Retaliatory COTE -> Cap Credit
 ├─ 2. SUTA Base:    50-State Wage Caps (WA $72.8K .. CA/FL $7K) -> Apply Same-FEIN Prior Credit
 ├─ 3. FUTA Form 940: $7,000 Cap @ 0.6% Base + 1.2% CA/NY Credit Reduction (1.8% = $126/Emp)
 └─ 4. W-2 Tie-Out:  Reconcile Box 1 vs Sum(Box 16) (Flag Expected NY Box 1 = Box 16 Overlap)
```

## 2. 2026/2027 SUTA Wage Bases, FUTA `+1.2%` Credit Reduction & Relocation Reset Math

- **2026/2027 Benchmark SUTA Wage Bases & FUTA Credit-Reduction Surcharge:** High-cap indexed states tower over the `$7,000.00` federal floor—notably **`WA $72,800`**, **`ID $55,300`**, **`OR $54,300`**, and **`NJ $43,300`**, compared to mid-tier **`MA $15,000`**, **`NY $12,800`**, **`PA $10,000`**, **`TX $9,000`**, and floor states **`CA $7,000`** and **`FL $7,000`**. On the federal side, gross FUTA is `6.0%` on the first `$7,000.00` of wages minus the `5.4%` timely SUTA credit = **`0.6%`** (**`$42.00`** per capped employee). However, when states carry unpaid federal Title XII UI loans—as modeled for **CA** and **NY** at a **`+1.2%` credit-reduction surcharge**—the net FUTA rate triples to **`1.8%`** (**`$126.00`** per employee, **`+$84.00`** extra on Form 940 Schedule A, or **`+$4,200.00`** in unexpected January cash tax per 50 employees).
- **Mid-Year Relocation SUTA Wage Credit vs. Non-Creditable Double-SUTA Reset:**

```text
Mid-Year Interstate Relocation SUTA & FUTA Equations (State A -> State B)
  TaxableSUTA_A        = min(Wages_A, Base_A)
  SameFEIN_RemCap_B    = max(0, Base_B - TaxableSUTA_A)              // Interstate wage-base credit
  SameFEIN_SUTA_B      = round(min(Wages_B, SameFEIN_RemCap_B) * Rate_B)
  Reset_SUTA_B         = round(min(Wages_B, Base_B) * Rate_B)        // PEO/FEIN change or payroll bug
  DoubleSUTA_Penalty   = Reset_SUTA_B - SameFEIN_SUTA_B

  SameFEIN_FUTA_B      = round(min(Wages_B, max(0, $7,000 - min(Wages_A, $7,000))) * FUTA_Rate_B)
  Reset_FUTA_B         = round(min(Wages_B, $7,000) * FUTA_Rate_B)   // Hard $7K reset on new FEIN
```

  Moving a `$120,000.00` employee mid-year (`$60K` in `NJ` at `3.40%`, `$60K` in `OR` at `2.40%`) under the **same FEIN** credits NJ's `$43,300.00` taxable base against OR's `$54,300.00` cap, leaving only `$11,000.00` taxable in OR (`$264.00`, total **`$1,736.20`**). If a mid-year **PEO migration, subsidiary transfer, or misconfigured payroll export** wipes prior-state YTD wage credits, OR re-taxes the full `$54,300.00` (`$1,303.20`, total **`$2,775.40`**)—a **`+$1,039.20`** pure double-SUTA waste on one employee (plus **`+$42.00`** extra FUTA, or **`+$126.00`** extra FUTA when resetting into a `+1.2%` credit-reduction state like `WA -> NY`!).

## 3. Runnable Node.js 2026 Multi-State Payroll, COTE & SUTA Reset Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const $ = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const pct = (n) => `${(n * 100).toFixed(2)}%`;

// 16 U.S. reciprocity jurisdictions (15 states + DC): workState -> { resState: exemptionForm }
const RECIPROCITY = {
  DC: { ALL_NON_DC: 'D-4A' },
  IL: { IA: 'IL-W-5-NR', KY: 'IL-W-5-NR', MI: 'IL-W-5-NR', WI: 'IL-W-5-NR' },
  IN: { KY: 'WH-47', MI: 'WH-47', OH: 'WH-47', PA: 'WH-47', WI: 'WH-47' },
  IA: { IL: '44-016' },
  KY: { IL: '42A809', IN: '42A809', MI: '42A809', OH: '42A809', VA: '42A809', WV: '42A809', WI: '42A809' },
  MD: { DC: 'MW507', PA: 'MW507', VA: 'MW507', WV: 'MW507' },
  MI: { IL: 'MI-W4', IN: 'MI-W4', KY: 'MI-W4', MN: 'MI-W4', OH: 'MI-W4', WI: 'MI-W4' },
  MN: { MI: 'MWR', ND: 'MWR' },
  MT: { ND: 'MW-4' },
  NJ: { PA: 'NJ-165' },
  ND: { MN: 'NDW-R', MT: 'NDW-R' },
  OH: { IN: 'IT 4NR', KY: 'IT 4NR', MI: 'IT 4NR', PA: 'IT 4NR', WV: 'IT 4NR' },
  PA: { IN: 'REV-419', MD: 'REV-419', NJ: 'REV-419', OH: 'REV-419', VA: 'REV-419', WV: 'REV-419' },
  VA: { DC: 'VA-4', KY: 'VA-4', MD: 'VA-4', PA: 'VA-4', WV: 'VA-4' },
  WV: { KY: 'WV/IT-104', MD: 'WV/IT-104', OH: 'WV/IT-104', PA: 'WV/IT-104', VA: 'WV/IT-104' },
  WI: { IL: 'W-220', IN: 'W-220', KY: 'W-220', MI: 'W-220' },
};

const STRICT_COTE = new Set(['NY', 'DE', 'NE', 'PA']);
const RETALIATORY_COTE = new Set(['CT', 'NJ']);
const SUTA_BASE = { WA: 72800, ID: 55300, OR: 54300, NJ: 43300, MA: 15000, NY: 12800, PA: 10000, TX: 9000, CA: 7000, FL: 7000 };
const FUTA_CAP = 7000, FUTA_BASE_RATE = 0.006, FUTA_CR_STATES = { CA: 0.012, NY: 0.012 };

export function resolveWithholding({ name, wages, res, work, resRate, workRate, workDays, homeDays, bonaFideHomeOffice = false, formFiled = true }) {
  const totDays = workDays + homeDays;
  const recipForm = RECIPROCITY[work]?.[res] || (work === 'DC' && res !== 'DC' ? 'D-4A' : null);
  const recipApplies = Boolean(recipForm && formFiled);
  const strictCote = STRICT_COTE.has(work) && !recipApplies && !bonaFideHomeOffice && work !== res && homeDays > 0;
  const retalCote = RETALIATORY_COTE.has(work) && STRICT_COTE.has(res) && !recipApplies && !bonaFideHomeOffice && homeDays > 0;
  const coteTriggered = strictCote || retalCote;

  const physWorkWages = r2(wages * (workDays / totDays));
  const workTaxableWages = recipApplies ? 0 : coteTriggered ? wages : physWorkWages;
  const workTax = r2(workTaxableWages * workRate);

  const resGrossTax = r2(wages * resRate);
  const resCredit = recipApplies ? 0 : r2(Math.min(r2(physWorkWages * workRate), r2(physWorkWages * resRate)));
  const resNetTax = Math.max(0, r2(resGrossTax - resCredit));
  const totalTax = r2(workTax + resNetTax);
  const noCoteTotal = r2((recipApplies ? 0 : r2(physWorkWages * workRate)) + resNetTax);

  return {
    name, recipForm, recipApplies, coteTriggered, workTaxableWages, workTax, resCredit, resNetTax,
    totalTax, doubleTaxPenalty: r2(totalTax - noCoteTotal), effRate: totalTax / wages,
  };
}

export function calcRelocationSutaFuta({ label, stateA, wagesA, rateA, stateB, wagesB, rateB }) {
  const baseA = SUTA_BASE[stateA], baseB = SUTA_BASE[stateB];
  const taxWagesA = Math.min(wagesA, baseA), sutaA = r2(taxWagesA * rateA);
  const taxWagesB_credit = Math.min(wagesB, Math.max(0, baseB - taxWagesA)), sutaB_credit = r2(taxWagesB_credit * rateB);
  const taxWagesB_reset = Math.min(wagesB, baseB), sutaB_reset = r2(taxWagesB_reset * rateB);
  const sutaCreditTot = r2(sutaA + sutaB_credit), sutaResetTot = r2(sutaA + sutaB_reset);

  const futaRateA = FUTA_BASE_RATE + (FUTA_CR_STATES[stateA] || 0);
  const futaRateB = FUTA_BASE_RATE + (FUTA_CR_STATES[stateB] || 0);
  const futaWagesA = Math.min(wagesA, FUTA_CAP), futaA = r2(futaWagesA * futaRateA);
  const futaB_same = r2(Math.min(wagesB, Math.max(0, FUTA_CAP - futaWagesA)) * futaRateB);
  const futaB_reset = r2(Math.min(wagesB, FUTA_CAP) * futaRateB);

  return {
    label, taxWagesA, sutaA, taxWagesB_credit, sutaB_credit, sutaCreditTot,
    taxWagesB_reset, sutaB_reset, sutaResetTot, sutaPenalty: r2(sutaResetTot - sutaCreditTot),
    futaSameTot: r2(futaA + futaB_same), futaResetTot: r2(futaA + futaB_reset),
    futaResetPenalty: r2(r2(futaA + futaB_reset) - r2(futaA + futaB_same)),
  };
}

const scenarios = [
  resolveWithholding({ name: 'Emp A (MA remote -> NY HQ, COTE)', wages: 160000, res: 'MA', work: 'NY', resRate: 0.05, workRate: 0.0625, workDays: 60, homeDays: 180 }),
  resolveWithholding({ name: 'Emp B (NY remote -> NJ HQ, Retal.)', wages: 160000, res: 'NY', work: 'NJ', resRate: 0.0625, workRate: 0.055, workDays: 60, homeDays: 180 }),
  resolveWithholding({ name: 'Emp C (NJ res -> PA office, Recip.)', wages: 110000, res: 'NJ', work: 'PA', resRate: 0.045, workRate: 0.0307, workDays: 240, homeDays: 0 }),
  resolveWithholding({ name: 'Emp D (NJ res -> NY office, No Recip.)', wages: 140000, res: 'NJ', work: 'NY', resRate: 0.05, workRate: 0.06, workDays: 240, homeDays: 0 }),
];

const relocs = [
  calcRelocationSutaFuta({ label: 'CA -> WA ($40K/$80K)', stateA: 'CA', wagesA: 40000, rateA: 0.034, stateB: 'WA', wagesB: 80000, rateB: 0.025 }),
  calcRelocationSutaFuta({ label: 'NJ -> OR ($60K/$60K)', stateA: 'NJ', wagesA: 60000, rateA: 0.034, stateB: 'OR', wagesB: 60000, rateB: 0.024 }),
  calcRelocationSutaFuta({ label: 'WA -> NY ($80K/$40K)', stateA: 'WA', wagesA: 80000, rateA: 0.025, stateB: 'NY', wagesB: 40000, rateB: 0.041 }),
  calcRelocationSutaFuta({ label: 'FL -> ID ($50K/$70K)', stateA: 'FL', wagesA: 50000, rateA: 0.027, stateB: 'ID', wagesB: 70000, rateB: 0.018 }),
];

const w2Roster = [
  { emp: 'Emp A (MA / NY COTE)', box1: 160000, states: [{ st: 'NY', box16: 160000, box17: 10000 }, { st: 'MA', box16: 160000, box17: 6000 }] },
  { emp: 'Emp C (NJ / PA REV-419)', box1: 110000, states: [{ st: 'PA', box16: 0, box17: 0 }, { st: 'NJ', box16: 110000, box17: 4950 }] },
  { emp: 'Emp D (NJ / NY Commuter)', box1: 140000, states: [{ st: 'NY', box16: 140000, box17: 8400 }, { st: 'NJ', box16: 140000, box17: 0 }] },
  { emp: 'Emp E (NJ -> OR Jul 1 Move)', box1: 120000, states: [{ st: 'NJ', box16: 60000, box17: 2700 }, { st: 'OR', box16: 60000, box17: 4800 }] },
];

const totBox1 = r2(w2Roster.reduce((s, e) => s + e.box1, 0));
const totBox16 = r2(w2Roster.reduce((s, e) => s + e.states.reduce((a, b) => a + b.box16, 0), 0));
const totBox17 = r2(w2Roster.reduce((s, e) => s + e.states.reduce((a, b) => a + b.box17, 0), 0));

console.log('WITHHOLDING:', scenarios.map((s) => ({
  name: s.name, recip: s.recipApplies ? s.recipForm : 'NONE', cote: s.coteTriggered,
  workTax: $(s.workTax), resCredit: $(s.resCredit), resNet: $(s.resNetTax),
  totalTax: $(s.totalTax), doubleTax: $(s.doubleTaxPenalty), eff: pct(s.effRate),
})));
console.log('RELOCATIONS:', relocs.map((r) => ({
  label: r.label, sutaA: $(r.sutaA), sutaB_cred: $(r.sutaB_credit), totCred: $(r.sutaCreditTot),
  sutaB_rst: $(r.sutaB_reset), totReset: $(r.sutaResetTot), sutaPen: $(r.sutaPenalty),
  futaSame: $(r.futaSameTot), futaReset: $(r.futaResetTot), futaPen: $(r.futaResetPenalty),
})));
console.log('W2_TIEOUT:', { totBox1: $(totBox1), totBox16: $(totBox16), ratio: pct(totBox16 / totBox1), overlap: $(totBox16 - totBox1), totBox17: $(totBox17) });
```

## 4. Verified 2026 Multi-State Withholding, SUTA Reset & W-2 Box 16 Tie-Out

**Reciprocity vs. Strict/Retaliatory Convenience-of-the-Employer (COTE) Withholding Matrix (`240` Annual Workdays):**

| Employee Scenario | Rule / Form | Work-State Tax | Resident Credit | Net Res. Tax | **Combined Tax** | **Double-Tax Hit** | Eff. Rate |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Emp A (`MA` Remote -> `NY` HQ, `60/180`d, `$160K`)** | **NY Strict COTE** | `$10,000.00` | `$2,000.00` | `$6,000.00` | **`$16,000.00`** | **`+$7,500.00`** | **`10.00%`** |
| **Emp B (`NY` Remote -> `NJ` HQ, `60/180`d, `$160K`)** | **NJ Retal. COTE** | `$8,800.00` | `$2,200.00` | `$7,800.00` | **`$16,600.00`** | **`+$6,600.00`** | **`10.38%`** |
| **Emp C (`NJ` Res. -> `PA` Office, `240/0`d, `$110K`)** | **Recip. `REV-419`** | **`$0.00`** | `$0.00` | `$4,950.00` | **`$4,950.00`** | **`$0.00`** | `4.50%` |
| **Emp D (`NJ` Res. -> `NY` Office, `240/0`d, `$140K`)** | No Reciprocity | `$8,400.00` | `$7,000.00` | **`$0.00`** | **`$8,400.00`** | **`$0.00`** | `6.00%` |

**Mid-Year Relocation SUTA Interstate Credit vs. Non-Creditable FEIN/PEO Reset (`$120,000.00` Annual Wages):**

| Relocation (`State A -> State B`) | State A SUTA | State B SUTA (Credit) | **Same-FEIN SUTA** | State B SUTA (Reset) | **Reset SUTA** | **Avoidable SUTA Waste** | FUTA Same vs. Reset (`Delta`) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **`CA` (`$7K`) -> `WA` (`$72.8K`)** (`$40K/$80K`) | `$238.00` | `$1,645.00` | **`$1,883.00`** | `$1,820.00` | `$2,058.00` | **`+$175.00`** | `$126.00` vs. `$168.00` (`+$42.00`) |
| **`NJ` (`$43.3K`) -> `OR` (`$54.3K`)** (`$60K/$60K`) | `$1,472.20` | `$264.00` | **`$1,736.20`** | `$1,303.20` | `$2,775.40` | **`+$1,039.20`** | `$42.00` vs. `$84.00` (`+$42.00`) |
| **`WA` (`$72.8K`) -> `NY` (`$12.8K`)** (`$80K/$40K`) | `$1,820.00` | **`$0.00`** | **`$1,820.00`** | `$524.80` | `$2,344.80` | **`+$524.80`** | `$42.00` vs. `$168.00` (**`+$126.00`**) |
| **`FL` (`$7K`) -> `ID` (`$55.3K`)** (`$50K/$70K`) | `$189.00` | `$869.40` | **`$1,058.40`** | `$995.40` | `$1,184.40` | **`+$126.00`** | `$42.00` vs. `$84.00` (`+$42.00`) |

- **CA/NY FUTA Credit-Reduction Cash Impact (`Form 940 Schedule A`):** Standard net FUTA is **`$42.00`** (`0.6% * $7,000.00`); adding the **`+1.2%`** CA/NY credit-reduction surcharge (`+$84.00`) pushes per-employee FUTA to **`$126.00`** (`1.8%`)—a **`+$4,200.00`** unbudgeted January Form 940 payment across 50 CA/NY employees.

**Year-End Form W-2 Box 15 / Box 16 / Box 17 Multi-State Tie-Out (`4` Employees):**

| Employee | Federal Box 1 | Box 15 State 1 (`Box 16` / `Box 17`) | Box 15 State 2 (`Box 16` / `Box 17`) | Sum Box 16 vs. Box 1 | Audit Status |
| :--- | ---: | :--- | :--- | ---: | :--- |
| **Emp A (`MA` / `NY` COTE)** | `$160,000.00` | `NY`: `$160,000.00` / `$10,000.00` | `MA`: `$160,000.00` / `$6,000.00` | **`+$160,000.00`** | **EXPECTED** (`NY Box 16 = Box 1`) |
| **Emp C (`NJ` / `PA` `REV-419`)** | `$110,000.00` | `PA`: `$0.00` / `$0.00` | `NJ`: `$110,000.00` / `$4,950.00` | `$0.00` | **EXACT TIE-OUT** (`Reciprocity`) |
| **Emp D (`NJ` / `NY` Commuter)** | `$140,000.00` | `NY`: `$140,000.00` / `$8,400.00` | `NJ`: `$140,000.00` / `$0.00` | **`+$140,000.00`** | **EXPECTED** (`NY` + Res. Report) |
| **Emp E (`NJ` -> `OR` Jul 1)** | `$120,000.00` | `NJ`: `$60,000.00` / `$2,700.00` | `OR`: `$60,000.00` / `$4,800.00` | `$0.00` | **EXACT TIE-OUT** (`Split Residency`) |
| **W-3 / State Roster Total** | **`$530,000.00`** | **Total State Box 16: `$830,000.00`** | **Total State Box 17: `$36,850.00`** | **`+$300,000.00` (`156.60%`)** | **RECONCILED** (`$300K` NY Overlap) |

> *Disclaimer: Technical educational and preparation reference for U.S. multi-state payroll withholding reciprocity, Convenience-of-the-Employer sourcing, SUTA/FUTA wage-base rules, and W-2 Box 15/16/17 tie-outs only—not CPA, tax, legal, or licensed payroll-provider advice. Verify live state SUTA taxable wage bases, DOL final annual Form 940 FUTA credit-reduction certifications, local municipal taxes (e.g., NYC/PA EIT/OH RITA), and state-specific interstate SUTA credit exceptions (such as LA/MN or PEO successor rules) with your payroll provider and qualified employment tax advisor.*

*Author disclosure: I maintain the browser-local multi-state payroll compliance workbench [MultiStatePayrollSheet](https://multistate.hanzilla.co), its zero-dependency MIT Node.js CLI companion [multistate-w2-reciprocity-suta-cli](https://github.com/hanzili/multistate-w2-reciprocity-suta-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these 16-state reciprocity checks, Convenience-of-the-Employer workday allocations, 50-state SUTA/FUTA reset calculations, and W-2 Box 15–17 reconciliations client-side.*
