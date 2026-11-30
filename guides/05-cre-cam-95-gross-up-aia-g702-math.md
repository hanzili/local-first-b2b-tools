---
title: 'Implementing Commercial Lease 95% CAM Gross-Up Reconciliation & AIA G702/G703 Retainage Math Without Fragile Excel Macros'
published: true
tags: [typescript, realestate, construction, accounting]
description: 'How to implement bug-free Commercial Real Estate 95% CAM Gross-Up reconciliations (fixed vs variable pools, controllable caps, base years) and AIA G702/G703 dual retainage rollovers in TypeScript.'
---

Commercial property managers and general contractors share the same quiet operational risk: **multi-million-dollar annual reconciliations and monthly construction pay apps running on decade-old Excel workbooks.**

Two deterministic calculations drive an outsized share of disputes:
1. **Commercial Real Estate (CRE) 95% CAM Gross-Up Reconciliations**, where accidentally grossing up fixed property taxes or misapplying a controllable expense cap triggers tenant audit clawbacks.
2. **AIA G702/G703 Progress Billing & Dual Retainage Rollovers**, where an off-by-one `Previous Certificates` formula stalls a `$400,000` draw for weeks.

Both workflows belong in pure, unit-tested TypeScript using integer-cent math.

---

## Part 1: Commercial Lease 95% CAM Gross-Up Reconciliation

In multi-tenant office and retail leases, **Common Area Maintenance (CAM)** expenses are allocated by **Pro-Rata Share (`Tenant RSF / Building RSF`)**. When a 100,000 RSF building is only **70% occupied**, leases apply a **95% Gross-Up Clause**:
- **Fixed expenses** (property tax, master insurance, exterior landscaping) do not change with occupancy—**never** gross them up.
- **Variable expenses** (janitorial, trash, metered utilities, percentage management fees) scale with occupied space. Grossing variable expenses up to 95% prevents landlords from subsidizing active tenants' usage while preventing landlords from ever **grossing down** when occupancy exceeds 95%.

```text
Raw Ledger Expense
  ├── VARIABLE and actualOccupancy < grossUpTarget (95%)?
  │     YES ──► adjusted = raw * (grossUpTarget / actualOccupancy)
  │     NO  ──► adjusted = raw (never gross up fixed; never gross down!)
  ├── Apply annual cap ONLY to Controllable pool (taxes/insurance exempt)
  ├── Subtract Lease Stop (Base Year or Expense Stop)
  └── Multiply by Pro-Rata Share * Day Proration - Monthly Escrows Paid
        └── True-Up Balance Due (or Tenant Credit)
```

```typescript
export interface CamExpenseLine {
  category: string;
  amountCents: number;
  isVariable: boolean;     // janitorial/utilities/trash = true; taxes/insurance = false
  isControllable: boolean; // taxes/insurance/utilities = false (exempt from annual cap)
}

export interface CamLeaseTerms {
  tenantRsf: number;
  buildingRsf: number;
  actualOccupancyPct: number;    // e.g., 0.70
  grossUpThresholdPct: number;   // e.g., 0.95
  baseYearPoolCents?: number;
  priorYearControllableCents?: number;
  controllableCapPct?: number;   // e.g., 0.05 (5% YoY cap)
  daysOccupied: number;
  daysInYear: number;
  estimatedCamPaidCents: number;
}

export function reconcileCamLease(expenses: CamExpenseLine[], lease: CamLeaseTerms) {
  const grossUpFactor =
    lease.actualOccupancyPct > 0 && lease.actualOccupancyPct < lease.grossUpThresholdPct
      ? lease.grossUpThresholdPct / lease.actualOccupancyPct
      : 1.0;

  let rawTotalCents = 0, controllableRaw = 0, nonControllableCents = 0;
  for (const line of expenses) {
    rawTotalCents += line.amountCents;
    const adjusted = line.isVariable ? Math.round(line.amountCents * grossUpFactor) : line.amountCents;
    if (line.isControllable) controllableRaw += adjusted;
    else nonControllableCents += adjusted;
  }

  let controllableAfterCapCents = controllableRaw;
  if (lease.priorYearControllableCents !== undefined && lease.controllableCapPct !== undefined) {
    const capCeiling = Math.round(lease.priorYearControllableCents * (1 + lease.controllableCapPct));
    controllableAfterCapCents = Math.min(controllableRaw, capCeiling);
  }

  const recoverablePoolCents = Math.max(
    0,
    controllableAfterCapCents + nonControllableCents - (lease.baseYearPoolCents ?? 0)
  );
  const proRataShare = lease.tenantRsf / lease.buildingRsf;
  const tenantAnnualShareCents = Math.round(
    recoverablePoolCents * proRataShare * (lease.daysOccupied / lease.daysInYear)
  );

  return {
    rawTotalCents,
    grossedUpTotalCents: controllableRaw + nonControllableCents,
    controllableAfterCapCents,
    nonControllableCents,
    recoverablePoolCents,
    tenantAnnualShareCents,
    trueUpDueCents: tenantAnnualShareCents - lease.estimatedCamPaidCents,
  };
}
```

### Worked CAM Example (70% Occupied, 95% Clause, 5% Cap)

For a 10,000 RSF tenant in a 100,000 RSF building (`10%` share) at `70%` occupancy (`factor = 0.95 / 0.70 = 1.357143`), `$420,000` prior-year controllable base (`5%` cap → `$441,000` ceiling), and `$105,000` paid in monthly escrows:

| Expense Category | Variable? | Controllable? | Raw Actual | After 95% Gross-Up |
| :--- | :---: | :---: | ---: | ---: |
| Property Taxes & Insurance | No | No | `$480,000` | `$480,000` *(unchanged)* |
| Common Area Utilities | Yes | No | `$140,000` | `$190,000` |
| Janitorial & Trash Removal | Yes | Yes | `$210,000` | `$285,000` |
| Landscaping & Security | No | Yes | `$180,000` | `$180,000` *(unchanged)* |
| **Total Operating Expenses** | — | — | **`$1,010,000`** | **`$1,135,000`** |

Controllable expenses (`$465,000`) cap at `$441,000` (saving `$24,000`), leaving a `$1,111,000` recoverable pool. Tenant's `10%` share (`$111,100`) minus `$105,000` paid escrows yields **`$6,100.00` true-up due**.

---

## Part 2: AIA G702 / G703 Progress Billing & Dual Retainage Rollover

Monthly commercial construction draws pair **AIA G702 (Application for Payment)** with **AIA G703 (Schedule of Values)**. Two spreadsheet bugs consistently stall architect sign-off:
1. **Conflating Work Retainage (`Line 5a`) and Stored Materials Retainage (`Line 5b`)**: Owners frequently hold separate rates on completed work (`Col D + Col E`) versus presently stored materials (`Col F`), or step retainage down from `10%` to `5%` at 50% completion.
2. **Broken Draw `#N → #N+1` Rollover**: In Draw #4, G703 `Col D` rolls forward from Draw #3's `Col D + Col E`, while G702 `Line 7` (**Less Previous Certificates for Payment**) MUST equal Draw #3's `Line 6` (**Total Earned Less Retainage**)—never `Line 8` (Current Payment Due).

```typescript
export interface G703LineInput {
  itemNo: string;
  description: string;
  scheduledValueCents: number;  // Col C
  prevCompletedCents: number;   // Col D
  thisPeriodCents: number;      // Col E
  materialsStoredCents: number; // Col F
  workRetainagePct?: number;
}

export function computeG702PayApp(params: {
  lines: G703LineInput[];
  approvedChangeOrdersCents: number;
  defaultWorkRetainagePct: number;
  defaultStoredRetainagePct: number;
  previousCertificatesCents: number; // Prior draw's Line 6
}) {
  let scheduledTotal = 0, totalCompletedAndStored = 0, workRet = 0, storedRet = 0;
  const overbilledItems: string[] = [];
  const nextDrawLines: G703LineInput[] = [];

  for (const line of params.lines) {
    const workToDate = line.prevCompletedCents + line.thisPeriodCents;
    const colG = workToDate + line.materialsStoredCents;
    if (colG > line.scheduledValueCents) overbilledItems.push(line.itemNo);

    scheduledTotal += line.scheduledValueCents;
    totalCompletedAndStored += colG;
    workRet += Math.round(workToDate * (line.workRetainagePct ?? params.defaultWorkRetainagePct));
    storedRet += Math.round(line.materialsStoredCents * params.defaultStoredRetainagePct);

    nextDrawLines.push({
      ...line,
      prevCompletedCents: workToDate,
      thisPeriodCents: 0,
    });
  }

  const line3 = scheduledTotal;
  const line1 = line3 - params.approvedChangeOrdersCents;
  const line5 = workRet + storedRet;
  const line6 = totalCompletedAndStored - line5;
  const line8 = line6 - params.previousCertificatesCents;
  const line9 = line3 - line6;

  return {
    summary: {
      line1OriginalContractCents: line1,
      line2NetChangeOrdersCents: params.approvedChangeOrdersCents,
      line3ContractSumToDateCents: line3,
      line4TotalCompletedAndStoredCents: totalCompletedAndStored,
      line5aWorkRetainageCents: workRet,
      line5bStoredRetainageCents: storedRet,
      line5TotalRetainageCents: line5,
      line6TotalEarnedLessRetainageCents: line6,
      line7LessPreviousCertificatesCents: params.previousCertificatesCents,
      line8CurrentPaymentDueCents: line8,
      line9BalanceToFinishInclRetainageCents: line9,
      overbilledItems,
    },
    nextDrawLines,
    nextPreviousCertificatesCents: line6,
  };
}
```

Emitting `nextDrawLines`, `overbilledItems`, and `nextPreviousCertificatesCents` directly from the same pure function turns Draw `#N → #N+1` into an auditable state transition—eliminating shifted `SUM()` ranges and penny drift across 18-month builds.

*Author disclosure: I maintain the MIT-licensed CLIs [cre-cam-reconciler-cli](https://github.com/hanzili/cre-cam-reconciler-cli) and [aia-g702-calc](https://github.com/hanzili/aia-g702-calc), along with browser-local tools [CAMLease](https://camlease.hanzilla.co) (95% CAM gross-up reconciliation) and [BuildPay](https://payapp.hanzilla.co) (AIA G702/G703 progress pay apps & draw rollovers).*
