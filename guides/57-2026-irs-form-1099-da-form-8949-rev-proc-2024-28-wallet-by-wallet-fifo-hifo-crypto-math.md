---
title: 'Engineering a 2026 IRS Form 1099-DA & Form 8949 Crypto Cost-Basis Engine in JavaScript: Rev. Proc. 2024-28 Per-Wallet FIFO/HIFO/LIFO, Self-Transfers, Staking & $3,000 Loss Math'
published: true
tags: [nodejs, crypto, tax, finance]
description: 'Deterministic 2025/2026 IRS Form 1099-DA & Form 8949 digital asset tax engine in JavaScript: Treas. Reg. §1.1012-1(h) & Rev. Proc. 2024-28 Per-Wallet / Per-Account lot tracking vs outlawed Universal Pooling, FIFO vs HIFO (Specific ID) vs LIFO tax delta, tax-free self-transfer basis & holding-period preservation with gas fee disposal, Rev. Rul. 2023-14 staking Schedule 1 ordinary income, Form 8949 Part I/II Box G-L routing, 2025 non-covered missing-basis phantom tax trap, and IRC §1211(b) $3,000 capital loss carryforward.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/57-2026-irs-form-1099-da-form-8949-rev-proc-2024-28-wallet-by-wallet-fifo-hifo-crypto-math.md'
---

**Legacy cryptocurrency tax spreadsheets** fail IRS `Form 1099-DA` automated CP2000 matching and overpay tens of thousands in federal tax across five recurring engineering bugs: continuing to run **Universal (Cross-Wallet) Pooling** after **January 1, 2025**, when **IRS Final Broker Regulations (`T.D. 10000`, `Treas. Reg. §1.1012-1(h)`)** and **`Rev. Proc. 2024-28`** strictly mandated **Per-Wallet / Per-Account** lot isolation; defaulting to **Per-Wallet FIFO** instead of contemporaneous **HIFO Specific Identification**—triggering **`+$10,192.50`** in avoidable federal tax on a single `1.200 BTC` sale; treating **self-transfers between a cold wallet and an exchange** as either taxable sales or fresh acquisition dates, destroying Long-Term holding periods and ignoring the tiny taxable disposition of the **network gas fee**; accepting **2025 non-covered `Form 1099-DA`** statements (where brokers report gross proceeds in `Box 1f` and leave `Box 1g` cost basis blank) without substantiating basis on **Form 8949 `Box H`/`K`**, triggering **`$0.00`-basis phantom CP2000 tax assessments**; and misreporting **staking/airdrop rewards (`Rev. Rul. 2023-14`)** or **Schedule D `$3,000` annual capital loss carryforwards (`IRC §1211(b)`)**. Running crypto cost-basis engines locally keeps exchange API exports, wallet addresses, and full transaction ledgers private.

## 1. `Treas. Reg. §1.1012-1(h)` Per-Wallet Mandate, `Rev. Proc. 2024-28` & Form 8949 Boxes `G`–`L`

Effective **January 1, 2025**, the IRS abolished cross-wallet Universal Pooling. After completing the one-time **`Rev. Proc. 2024-28`** safe-harbor basis allocation into each distinct wallet or broker account as of `2025-01-01`, any disposal inside **Coinbase** can ONLY relieve lots currently sitting in **Coinbase**—it can never reach into a **Ledger Cold Wallet** to borrow older or higher-cost lots.

```text
2025/2026 IRS Digital Asset Lot Relief, Self-Transfer & Form 8949 Box G-L Rules
  Per-Wallet Isolation  : Dispose(Wallet_W) ONLY matches lots inside Wallet_W (NO Universal Pool!)
  Holding Period Cutoff : DaysHeld = SaleDate - AcqDate
                            <= 365 days -> Part I (Short-Term, taxed up to 37% ordinary)
                            >  365 days -> Part II (Long-Term, 0%/15%/20%; exact 365d is STILL ST!)

  Form 8949 Digital Asset Checkboxes (Matching New IRS Form 1099-DA):
    Part I (ST <=365d)  : Box G = 1099-DA WITH basis reported to IRS (2026+ Covered)
                          Box H = 1099-DA WITHOUT basis reported to IRS (2025 Non-Covered!)
                          Box I = NOT reported on 1099-DA (DEX / DeFi / Self-Custody gas)
    Part II (LT >365d)  : Box J = 1099-DA WITH basis reported to IRS (2026+ Covered)
                          Box K = 1099-DA WITHOUT basis reported to IRS (2025 Non-Covered!)
                          Box L = NOT reported on 1099-DA (DEX / DeFi / Self-Custody gas)

  Self-Transfer (Wallet A -> Wallet B) & Staking (Rev. Rul. 2023-14):
    Transferred Units   : Tax-FREE; preserves ORIGINAL AcqDate & UnitCost inside Wallet B
    Network Gas Fee     : Taxable disposal of GasQty (Proceeds = GasQty*FMV - GasQty*OrigCost -> Box I/L)
    Staking / Airdrop   : Ordinary Income (Schedule 1 Line 8z) = Qty * FMV_at_Dominion -> NEW Lot Basis!
```

- **Why Self-Transfer Preservation & Gas Disposals Matter:** When a taxpayer moves `0.500 BTC` from **Ledger Cold Wallet** (`2.000 BTC` acquired `2023-03-10` @ `$22,000/BTC`) to **Coinbase** on `2025-12-01` paying a `0.001 BTC` miner gas fee (BTC FMV `$95,000/BTC`), the `0.001 BTC` gas spend realizes **`$95.00 - $22.00 = $73.00`** of Long-Term gain (`997` days -> **Form 8949 Part II `Box L`**, non-1099-DA), while the arriving **`0.499 BTC`** enters Coinbase carrying its original **`2023-03-10`** acquisition date and **`$10,978.00`** cost basis (`$22,000/BTC`) intact—zero tax on the transfer and zero reset of its Long-Term holding period.
- **2025 Non-Covered `Form 1099-DA` Phantom Tax Trap (`+$37,248.00` Exposure):** For **2025 dispositions**, centralized brokers issue **Form 1099-DA** with `Box 1f` (gross proceeds) populated and `Box 1g` (cost basis) **blank** (mandatory broker basis reporting begins **January 1, 2026** for newly acquired covered lots). On a `1.200 BTC` sale yielding **`$117,300.00`** net proceeds (`$117,600.00` gross less `$300.00` fee) with **`$116,400.00`** true HIFO basis (**`$900.00`** net gain, **`$288.00`** tax at `32%`), failing to report substantiated basis on **Form 8949 `Box H`/`K`** causes IRS automated CP2000 matching to default basis to **`$0.00`** and Short-Term treatment—assessing **`$37,536.00`** phantom tax (**`+$37,248.00` overpayment**)!

```text
2026 IRS Form 1099-DA & Form 8949 Per-Wallet Tax Pipeline
 ├─ 1. Wallet Ledger:  Isolate lots per wallet/broker per Treas. Reg. §1.1012-1(h) & Rev. Proc. 2024-28
 ├─ 2. Non-Trade Events: Preserve self-transfer date/basis (tax gas fee); book staking FMV to Sched 1 + new lot
 ├─ 3. Relief Engine:  Compare Per-Wallet FIFO vs LIFO vs HIFO (Specific ID) -> Route Form 8949 Boxes G-L
 └─ 4. Schedule D:     Net ST/LT gains & losses -> Enforce IRC §1211(b) $3,000 cap & carryforward
```

## 2. Per-Wallet FIFO vs. LIFO vs. HIFO Tax Delta, Staking & `$3,000` Capital Loss Carryforward

- **How All Four Lot-Relief Engines Diverge on the Exact Same `1.200 BTC` Coinbase Sale (`2026-03-20`):**
  Suppose Coinbase holds four isolated lots: `L1->XFER` (`0.499 BTC`, `2023-03-10` @ `$22,000`), `C1` (`0.800 BTC`, `2024-02-15` @ `$52,000`), `C2` (`0.600 BTC`, `2025-01-20` @ `$104,000` — Long-Term at `424` days!), and `C3` (`0.800 BTC`, `2025-11-10` @ `$90,000` — Short-Term at `130` days), while Ledger retains `1.500 BTC` (`2023-03-10` @ `$22,000`). Selling `1.200 BTC` on Coinbase for `$117,300.00` net (`$97,750/BTC` net, assuming `32%` ST / `15%` LT federal rates):
  - **Per-Wallet FIFO (IRS Default):** Relieves `0.499 BTC` (`L1->XFER`) + `0.701 BTC` (`C1`) -> `$47,430.00` basis -> **`$69,870.00` LT gain** -> **`$10,480.50` tax**.
  - **Per-Wallet LIFO:** Relieves `0.800 BTC` (`C3`, ST `+$6,200.00`) + `0.400 BTC` (`C2`, LT `-$2,500.00`) -> `$113,600.00` basis -> **`$3,700.00` net ST gain** -> **`$1,184.00` tax** (`-$9,296.50` vs FIFO).
  - **Per-Wallet HIFO (Contemporaneous Specific ID):** Relieves `0.600 BTC` (`C2`, LT `-$3,750.00`) + `0.600 BTC` (`C3`, ST `+$4,650.00`) -> `$116,400.00` basis -> **`$900.00` net ST gain** -> **`$288.00` tax** (**saves `$10,192.50` vs Per-Wallet FIFO**!).
  - **Legacy Universal FIFO (Illegal post-2025):** Improperly pulls `1.200 BTC` straight from Ledger (`2023-03-10` @ `$22,000`) -> `$26,400.00` basis -> **`$90,900.00` LT gain** -> **`$13,635.00` tax** (**`+$3,154.50` audit distortion** vs Per-Wallet FIFO!).
- **Staking Ordinary Income & `$3,000` Annual Capital Loss Carryforward (`IRC §1211(b)` / `§1212(b)`):** Receiving `4.000 ETH` in staking rewards at `$3,500/ETH` generates **`$14,000.00`** of **Schedule 1 Line 8z ordinary income** AND creates a **`$14,000.00` cost-basis lot**. If that `4.000 ETH` is later liquidated at `$2,000/ETH` (`-$6,000.00` ST loss) alongside `-$9,400.00` in altcoin losses and the `+$900.00` HIFO BTC net gain, total Schedule D net capital loss equals **`-$14,500.00`**. Under `IRC §1211(b)`, the taxpayer deducts **`-$3,000.00`** (`-$1,500.00` MFS) against current-year ordinary income (reducing net taxable staking income from `$14,000.00` to `$11,000.00`) and carries forward **`-$11,500.00`** indefinitely.

## 3. Runnable Node.js 2026 IRS `Form 1099-DA` & `Form 8949` Per-Wallet Crypto Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const usd = (n) => `${n < 0 ? '-' : ''}$${Math.abs(r2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const daysBetween = (d1, d2) => Math.round((new Date(`${d2}T00:00:00Z`) - new Date(`${d1}T00:00:00Z`)) / 86400000);

// 1. Form 8949 Digital Asset Box G-L Router (Part I <=365d ST, Part II >365d LT)
export function routeForm8949Box(daysHeld, reported1099DA, basisReportedToIrs) {
  const isLongTerm = daysHeld > 365; // Exact 365 days is STILL Short-Term under IRC §1222!
  const part = isLongTerm ? 'Part II (LT)' : 'Part I (ST)';
  const box = !reported1099DA
    ? (isLongTerm ? 'Box L' : 'Box I')
    : basisReportedToIrs
      ? (isLongTerm ? 'Box J' : 'Box G')
      : (isLongTerm ? 'Box K' : 'Box H');
  return { isLongTerm, part, box };
}

// 2. Tax-Free Self-Transfer with Network Gas Fee Disposal (Preserves Original Date & Basis)
export function executeSelfTransfer({ fromLot, transferQty, gasQty, gasFmvPerUnit, transferDate }) {
  const deliveredQty = Number((transferQty - gasQty).toFixed(6));
  const gasProceeds = r2(gasQty * gasFmvPerUnit);
  const gasBasis = r2(gasQty * fromLot.unitCost);
  const gasGain = r2(gasProceeds - gasBasis);
  const gasDays = daysBetween(fromLot.acqDate, transferDate);
  const gasRoute = routeForm8949Box(gasDays, false, false);
  const arrivedLot = {
    id: `${fromLot.id}->XFER`,
    wallet: 'Coinbase',
    acqDate: fromLot.acqDate,   // Original date preserved
    unitCost: fromLot.unitCost, // Original cost basis preserved
    qty: deliveredQty,
    basis: r2(deliveredQty * fromLot.unitCost),
  };
  return {
    deliveredQty, arrivedLot,
    gasDisposal: { qty: gasQty, proceeds: gasProceeds, basis: gasBasis, gain: gasGain, days: gasDays, ...gasRoute },
    remainingSourceQty: Number((fromLot.qty - transferQty).toFixed(6)),
  };
}

// 3. Per-Wallet Lot Relief Engine (FIFO vs LIFO vs HIFO vs Outlawed Universal Pooling)
export function disposeLots({ method, walletLots, allWalletLots, sellQty, grossProceeds, sellFee, sellDate, taxYear, reported1099DA = true }) {
  const netProceeds = r2(grossProceeds - sellFee);
  const netUnitPrice = netProceeds / sellQty;
  const basisReportedToIrs = reported1099DA && taxYear >= 2026; // 2025 1099-DA = Box H/K (blank Box 1g)
  const pool = (method === 'UNIVERSAL_FIFO' ? allWalletLots : walletLots).map((l) => ({ ...l }));

  if (method === 'FIFO' || method === 'UNIVERSAL_FIFO') pool.sort((a, b) => a.acqDate.localeCompare(b.acqDate));
  else if (method === 'LIFO') pool.sort((a, b) => b.acqDate.localeCompare(a.acqDate));
  else if (method === 'HIFO') pool.sort((a, b) => b.unitCost - a.unitCost || a.acqDate.localeCompare(b.acqDate));

  let rem = sellQty, stGain = 0, ltGain = 0, totalBasis = 0;
  const rows = [];
  for (const lot of pool) {
    if (rem <= 1e-9) break;
    const take = Math.min(rem, lot.qty);
    const proceeds = r2(take * netUnitPrice);
    const basis = r2(take * lot.unitCost);
    const gain = r2(proceeds - basis);
    const days = daysBetween(lot.acqDate, sellDate);
    const route = routeForm8949Box(days, reported1099DA, basisReportedToIrs);
    if (route.isLongTerm) ltGain = r2(ltGain + gain);
    else stGain = r2(stGain + gain);
    totalBasis = r2(totalBasis + basis);
    rows.push({ lotId: lot.id, wallet: lot.wallet, acqDate: lot.acqDate, qty: Number(take.toFixed(3)), days, box: route.box, proceeds, basis, gain });
    rem = Number((rem - take).toFixed(6));
  }
  const netGain = r2(stGain + ltGain);
  const fedTax = stGain >= 0 && ltGain >= 0
    ? r2(stGain * 0.32 + ltGain * 0.15)
    : (stGain >= 0 && ltGain < 0)
      ? (netGain > 0 ? r2(netGain * 0.32) : 0)
      : (stGain < 0 && ltGain >= 0)
        ? (netGain > 0 ? r2(netGain * 0.15) : 0)
        : 0;
  return { method, netProceeds, totalBasis, stGain, ltGain, netGain, fedTax, rows };
}

// 4. IRC §1211(b) / §1212(b) $3,000 Annual Capital Loss Cap & Carryforward
export function evalLossCarryforward({ stNet, ltNet, filingStatus = 'SINGLE' }) {
  const netCap = r2(stNet + ltNet);
  const capLimit = filingStatus === 'MFS' ? 1500 : 3000;
  if (netCap >= 0) return { netCap, currentYearDeduction: 0, carryforward: 0 };
  const absLoss = Math.abs(netCap);
  const currentYearDeduction = Math.min(absLoss, capLimit);
  return { netCap, currentYearDeduction: -currentYearDeduction, carryforward: -r2(absLoss - currentYearDeduction) };
}

const ledgerLot = { id: 'L1', wallet: 'Ledger', acqDate: '2023-03-10', qty: 2.000, unitCost: 22000 };
const xfer = executeSelfTransfer({ fromLot: ledgerLot, transferQty: 0.500, gasQty: 0.001, gasFmvPerUnit: 95000, transferDate: '2025-12-01' });

const coinbaseLots = [
  xfer.arrivedLot,
  { id: 'C1', wallet: 'Coinbase', acqDate: '2024-02-15', qty: 0.800, unitCost: 52000 },
  { id: 'C2', wallet: 'Coinbase', acqDate: '2025-01-20', qty: 0.600, unitCost: 104000 },
  { id: 'C3', wallet: 'Coinbase', acqDate: '2025-11-10', qty: 0.800, unitCost: 90000 },
];
const allLots = [{ ...ledgerLot, qty: xfer.remainingSourceQty }, ...coinbaseLots];

const methods = ['FIFO', 'LIFO', 'HIFO', 'UNIVERSAL_FIFO'].map((method) =>
  disposeLots({ method, walletLots: coinbaseLots, allWalletLots: allLots, sellQty: 1.200, grossProceeds: 117600, sellFee: 300, sellDate: '2026-03-20', taxYear: 2026 })
);

const trap2025Hifo = disposeLots({ method: 'HIFO', walletLots: coinbaseLots, allWalletLots: allLots, sellQty: 1.200, grossProceeds: 117600, sellFee: 300, sellDate: '2025-12-20', taxYear: 2025 });
const trap2025Fifo = disposeLots({ method: 'FIFO', walletLots: coinbaseLots, allWalletLots: allLots, sellQty: 1.200, grossProceeds: 117600, sellFee: 300, sellDate: '2025-12-20', taxYear: 2025 });
const phantomZeroBasisTax = r2(trap2025Hifo.netProceeds * 0.32);

const stakingIncome = r2(4.000 * 3500);
const ethLoss = r2(4.000 * 2000 - stakingIncome);
const altLoss = -9400.00;
const schedDLoss = evalLossCarryforward({ stNet: r2(ethLoss + altLoss + 4650), ltNet: -3750 });

console.log('SELF_TRANSFER:', { arrivedQty: xfer.deliveredQty, preservedDate: xfer.arrivedLot.acqDate, basis: usd(xfer.arrivedLot.basis), gasGain: usd(xfer.gasDisposal.gain), gasBox: xfer.gasDisposal.box });
console.log('METHODS_2026:', methods.map((m) => ({ method: m.method, basis: usd(m.totalBasis), st: usd(m.stGain), lt: usd(m.ltGain), net: usd(m.netGain), tax: usd(m.fedTax), boxes: m.rows.map((r) => `${r.lotId}:${r.box}`).join(', ') })));
console.log('TRAP_2025_1099DA:', { hifoBoxes: trap2025Hifo.rows.map((r) => `${r.lotId}:${r.box}`).join(', '), fifoBoxes: trap2025Fifo.rows.map((r) => `${r.lotId}:${r.box}`).join(', '), trueTax: usd(trap2025Hifo.fedTax), phantomTax: usd(phantomZeroBasisTax), overpay: usd(r2(phantomZeroBasisTax - trap2025Hifo.fedTax)) });
console.log('STAKING_LOSS_CF:', { stakingIncome: usd(stakingIncome), ethLoss: usd(ethLoss), altLoss: usd(altLoss), netCap: usd(schedDLoss.netCap), ded2026: usd(schedDLoss.currentYearDeduction), carryforward: usd(schedDLoss.carryforward), tieProof: usd(r2(schedDLoss.netCap - schedDLoss.currentYearDeduction - schedDLoss.carryforward)) });
```

## 4. Verified 2025/2026 IRS `Form 1099-DA`, Per-Wallet FIFO/HIFO/LIFO & Schedule D Tie-Out

**Per-Wallet Lot-Relief Tax Matrix (`1.200 BTC` Coinbase Sale on `2026-03-20`, `$117,300.00` Net Proceeds; `32%` ST / `15%` LT):**

| Lot-Relief Methodology | Lots Consumed (Form 8949 Boxes) | **Cost Basis** | **ST Gain/(Loss)** | **LT Gain/(Loss)** | **Net Cap Gain** | **Federal Tax** | **Tax Delta vs. Per-Wallet FIFO** |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Per-Wallet FIFO** (IRS Default) | `0.499 L1->XFER (J)` + `0.701 C1 (J)` | `$47,430.00` | `$0.00` | `$69,870.00` | **`$69,870.00`** | **`$10,480.50`** | `$0.00` (Baseline) |
| **Per-Wallet LIFO** (Specific ID) | `0.800 C3 (G)` + `0.400 C2 (J)` | `$113,600.00` | `$6,200.00` | `-$2,500.00` | **`$3,700.00`** | **`$1,184.00`** | **`-$9,296.50` (SAVING)** |
| **Per-Wallet HIFO** (Specific ID) | `0.600 C2 (J)` + `0.600 C3 (G)` | `$116,400.00` | `$4,650.00` | `-$3,750.00` | **`$900.00`** | **`$288.00`** | **`-$10,192.50` (MAX SAVING)** |
| **Legacy Universal FIFO** *(ILLEGAL!)* | `1.200 L1 Ledger (J)` *(cross-wallet!)* | `$26,400.00` | `$0.00` | `$90,900.00` | **`$90,900.00`** | **`$13,635.00`** | **`+$3,154.50` (INVALID AUDIT!)** |

**Non-Trade Events, 2025 Form 1099-DA Missing-Basis Phantom Trap & `$3,000` Capital Loss Carryforward Proof:**

| Compliance Event / Tax Scenario | Form & Box Routing | Reported Income / Proceeds | Substantiated Basis | **Taxable Gain / (Loss)** | **Key IRS Rule & Dollar Impact** |
| :--- | :---: | ---: | ---: | ---: | :--- |
| **Self-Transfer (`0.500 BTC` Ledger->CB)** | Non-Taxable (`0.499` Arrived) | `$0.00` (Transfer) | **`$10,978.00` Preserved** | **`$0.00`** | Preserves `2023-03-10` LT acquisition date inside Coinbase |
| **Network Gas Fee (`0.001 BTC` @ `$95K`)** | **Form 8949 Pt II `Box L`** | `$95.00` | `$22.00` (`L1` orig) | **`+$73.00` LT** | Self-custody gas = non-1099-DA disposal (`997` days) |
| **2025 Non-Covered 1099-DA (HIFO Filed)** | **Form 8949 Pt I `Box H`** | `$117,300.00` | **`$116,400.00`** | **`+$900.00` ST** | `2025-12-20` sale -> **`$288.00` tax** (FIFO LT uses **`Box K`**!) |
| **2025 Non-Covered 1099-DA (`$0` Trap!)** | IRS CP2000 Default (`Box H`) | `$117,300.00` | **`$0.00` (Blank `1g`!)** | **`+$117,300.00` ST** | **`$37,536.00` phantom tax** (**`+$37,248.00` overpayment!**) |
| **Staking Reward (`4.000 ETH` @ `$3,500`)** | **Schedule 1 Line `8z`** | **`$14,000.00` Ord.** | **`$14,000.00` New Lot** | **`$14,000.00` Ord.** | `Rev. Rul. 2023-14`: FMV at dominion sets new lot cost basis |
| **Schedule D `$3,000` Loss Carryforward** | **Schedule D Line `21`** | `-$6,000` ETH `-$9,400` Alt `+$900` BTC | **`-$14,500.00` Net Loss** | **`-$3,000.00` Deducted** | **`-$11,500.00` indefinite carryforward** (`$0.00` tie variance!) |

> *Disclaimer: Technical educational and preparation reference for U.S. IRS `Form 1099-DA`, `Form 8949` (`Boxes G`–`L`), `Treas. Reg. §1.1012-1(h)` Per-Wallet accounting, `Rev. Proc. 2024-28` safe-harbor transitions, `Rev. Rul. 2023-14` staking income, and `IRC §1211(b)` capital loss carryforwards only—not CPA, tax attorney, or IRS filing advice. Confirm contemporaneous Specific Identification record rules, broker-level standing orders, `3.8%` Net Investment Income Tax (`Form 8960`), DeFi protocol token-wrapping taxability, and state conformity with a qualified digital-asset CPA before filing.*

*Author disclosure: I maintain the browser-local crypto cost-basis engine and IRS Form 1099-DA / Form 8949 reconciliation workbench [CryptoCostBasisSheet](https://cryptobasis.hanzilla.co), its zero-dependency MIT open-source Node.js CLI [irs-1099da-8949-crypto-basis-cli](https://github.com/hanzili/irs-1099da-8949-crypto-basis-cli), and the local-first B2B finance toolkit at [tools.hanzilla.co](https://tools.hanzilla.co), running these `Treas. Reg. §1.1012-1(h)` Per-Wallet FIFO/LIFO/HIFO engines, self-transfer basis/date preservations, `Form 8949 Box G`–`L` routings, 2025 missing-basis CP2000 audits, and `$3,000` Schedule D carryforward tie-outs entirely locally.*
