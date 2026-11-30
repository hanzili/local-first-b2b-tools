---
title: 'Engineering a 2026 ALTA Settlement Statement & IRS Form 1099-S Engine in JavaScript: Double-Entry Escrow Proof, Tax Proration, §121/§1250 & §1031 Boot'
published: true
tags: [nodejs, realestate, finance, tax]
description: 'Deterministic 2026 ALTA combined Buyer/Seller settlement statement engine in JavaScript: integer-cent double-entry escrow proof (Inflows===Outflows to $0.00), arrears vs advance property tax proration (Actual/365, Actual/366, 30/360) with closing-day ownership toggle, rent & 100% deposit transfer, payoff per-diem, Form 1099-S Box 2/6, IRC §121/§1250 guard, and §1031 boot.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/39-2026-alta-settlement-statement-property-tax-proration-1099s-math.md'
---

**ALTA Combined Settlement Statements** fail escrow reconciliation across four recurring math bugs: treating internal Buyer↔Seller adjustments (taxes, rent, security deposits) as third-party disbursements—breaking `Inflows === Outflows`; conflating **arrears vs. advance** property tax direction across **`Actual/365`**, **`Actual/366`**, and **`30/360`** or flipping **Seller-owns vs. Buyer-owns closing day**; misreporting **IRS Form 1099-S Box 2** net of commissions or populating **Box 6** on arrears closings; and letting **IRC §121 (`$250K`/`$500K`)** shield **unrecaptured §1250** depreciation or mis-netting **IRC §1031 mortgage boot**. Running closing math locally keeps wires, payoff letters, and SSNs private.

## 1. Double-Entry Escrow Proof & Property Tax Proration

An ALTA ledger pairs mirrored Buyer `(Debit, Credit)` and Seller `(Debit, Credit)` columns backed by one trust account. Each line is an **external inflow** (earnest money, new loan), an **internal Buyer↔Seller transfer** (`bDr - bCr + sDr - sCr = 0`), or a **third-party disbursement** (payoff, commissions, title, escrow, recording, transfer tax). Odd-penny `50/50` splits assign `floor(c/2)` to Buyer and `c - floor(c/2)` to Seller so zero cents vanish. Because internal transfers cancel identically, integer-cent conservation holds unconditionally:

$$\underbrace{\text{EMD} + \text{Loan} + \max(0, B_{\text{cash}}) + \max(0, -S_{\text{net}})}_{\text{Total Escrow Inflows}} - \underbrace{\left(\sum \text{Disb}_{3\text{rd}} + \max(0, S_{\text{net}}) + \max(0, -B_{\text{cash}})\right)}_{\text{Total Escrow Outflows}} = \$0.00$$

For annual property tax $T$ over $[d_0, d_1]$ closing on $d_c$, let $D_{\text{tot}} \in \{365, 366, 360\}$ and $d_{\text{incl}}$ be inclusive days from $d_0$ through $d_c$. Seller days equal $n_S = d_{\text{incl}}$ (Seller owns closing day) or $n_S = d_{\text{incl}} - 1$ (Buyer owns closing day), and $n_B = D_{\text{tot}} - n_S$. **Arrears** multiplies by $n_S$ (`Seller Dr / Buyer Cr`); **Advance** multiplies by $n_B$ (`Buyer Dr / Seller Cr`):

$$P_{\text{tax}} = \text{round}\!\left(\frac{T}{D_{\text{tot}}} \cdot n_{\text{active}}\right), \qquad n_{\text{active}} = \begin{cases} n_S & \text{arrears (S Dr / B Cr)} \\ n_B & \text{advance (B Dr / S Cr)} \end{cases}$$

```text
2026 ALTA Settlement, Proration & IRS Form 1099-S Pipeline
 ├─ 1. Prorations:  Tax (Arrears/Advance × 365/366/360 × S/B Close Day) + Rent + 100% Deposit
 ├─ 2. Payoff/Fees: Principal + Per-Diem (365 vs 360) + Wire/Release + Odd-Penny 50/50 Splits
 ├─ 3. Escrow Proof: Inflows (EMD + Loan + Buyer Cash) === Outflows (3rd Party + Seller Net)
 └─ 4. Tax Engine:  1099-S Box 2 & Box 6 | §121 ($250K/$500K) + §1250 Guard | §1031 Boot Netting
```

## 2. Rent, Payoff Per-Diem, Form 1099-S & §121/§1250/§1031 Rules

- **Rent & `100%` Security Deposit:** Collected closing-month rent prorates `(Rent / DaysInMonth) × BuyerDays` (`Seller Dr / Buyer Cr`). Security deposits never prorate—**`100%`** transfers internally (`Seller Dr / Buyer Cr`, zero third-party disbursement).
- **Payoff Per-Diem (`365` vs. `360`):** Daily interest `Principal × Rate / DayBasis` charges `+1.39%` more on `Actual/360` commercial notes than `Actual/365` residential notes across wire-cushion days.
- **Form 1099-S Box 2 & Box 6:** **Box 2** reports gross contract price before commissions or payoffs. **Box 6** (`Buyer's Part of Real Estate Tax`) reports Buyer reimbursement **only** on **advance** tax closings (`$0.00` in arrears).
- **IRC §121 + §1250 Guard & §1031 Boot:** Under **§121(d)(6)**, `$250K`/`$500K` exclusions cannot shelter **unrecaptured §1250 depreciation** (`min(RealizedGain, PriorDepr)`). Under **§1031**, net mortgage boot equals `max(0, RawDebtRelief - ExtraCashContributed)`—extra replacement cash offsets debt reduction, whereas cash boot received is always recognized (`min(RealizedGain, CashBoot + MortgageBoot)`).

## 3. Runnable Node.js 2026 ALTA, Proration & 1099-S Engine

```javascript
// node --input-type=module
const $ = (c) => `${c<0?'-':''}$${(Math.abs(c)/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})}`;
const ms = (s) => { const [y,m,d]=s.split('-').map(Number); return Date.UTC(y,m-1,d); };
const actD = (a,b) => Math.max(0, Math.round((ms(b)-ms(a))/864e5)+1);
const d360 = (a,b) => { const [y1,m1,d1]=a.split('-').map(Number),[y2,m2,d2]=b.split('-').map(Number); return Math.max(0,(y2-y1)*360+(m2-m1)*30+(Math.min(30,d2)-Math.min(30,d1))+1); };

export function prorateTax(amtC, close, s0, s1, mode, conv, own) {
  const tot = conv==='30/360'?d360(s0,s1):conv==='Actual/366'?366:365;
  const incl = conv==='30/360'?d360(s0,close):actD(s0,close);
  const sD = Math.min(tot, Math.max(0, own==='seller'?incl:incl-1)), bD = tot-sD;
  return { conv, own, mode, sD, bD, amt: Math.round((amtC/tot)*(mode==='arrears'?sD:bD)) };
}

const tax=984000, cl='2026-06-15', p0='2026-01-01', p1='2026-12-31';
const matrix = [['Actual/365','seller','arrears'],['Actual/365','buyer','arrears'],['Actual/365','seller','advance'],['Actual/366','seller','arrears'],['30/360','seller','arrears'],['30/360','buyer','advance']]
  .map(([c,o,m]) => { const r=prorateTax(tax,cl,p0,p1,m,c,o); return { ...r, fmt:$(r.amt) }; });

const price=685e5, emd=25e5, loan=51375000, conc=5e5, taxP=prorateTax(tax,cl,p0,p1,'arrears','Actual/365','seller');
const rentP=Math.round((42e4/30)*15), secDep=6e5, payP=31245000, rate=0.06125, pDays=18;
const int365=Math.round((payP*rate/365)*pDays), int360=Math.round((payP*rate/360)*pDays), payTot=payP+int365+4500+6500;
const listC=Math.round(price*0.025), buyC=Math.round(price*0.025), ownT=215e3, lndT=112500;
const escB=Math.floor(195001/2), escS=195001-escB, recF=28500, xfer=Math.round(price*0.007);

const lines = [
  ['int',price,0,0,price], ['in',0,emd,0,0], ['in',0,loan,0,0], ['int',0,conc,conc,0],
  ['int',0,taxP.amt,taxP.amt,0], ['int',0,rentP,rentP,0], ['int',0,secDep,secDep,0],
  ['tp',0,0,payTot,0], ['tp',0,0,listC+buyC,0], ['tp',lndT,0,ownT,0], ['tp',escB,0,escS,0], ['tp',recF,0,0,0], ['tp',0,0,xfer,0],
];
const sum = (i) => lines.reduce((a,r)=>a+r[i],0);
const bDr=sum(1), bCr=sum(2), sDr=sum(3), sCr=sum(4), bCash=bDr-bCr, sNet=sCr-sDr;
const tpDisb=lines.filter((r)=>r[0]==='tp').reduce((a,r)=>a+(r[1]-r[2])+(r[3]-r[4]),0);
const inf=emd+loan+Math.max(0,bCash)+Math.max(0,-sNet), out=tpDisb+Math.max(0,sNet)+Math.max(0,-bCash);

const sellExp=listC+buyC+conc+ownT+escS+xfer, adjB=34e6+35e5-78e5, realAmt=price-sellExp, gain=realAmt-adjB;
const u1250=Math.min(Math.max(0,gain),78e5), elig121=Math.max(0,gain-u1250);
const exS=Math.min(elig121,25e6), exM=Math.min(elig121,50e6);
const boot1031 = (rP,rD,cB) => {
  const relief=Math.max(0,payP-rD), exCash=Math.max(0,Math.max(0,rP-rD)-Math.max(0,sNet-cB));
  const mBoot=Math.max(0,relief-exCash), rec=Math.min(gain,cB+mBoot);
  return { relief:$(relief), exCash:$(exCash), mBoot:$(mBoot), rec:$(rec), def:$(gain-rec) };
};

console.log('MATRIX:', matrix);
console.log('ALTA:', { bDr:$(bDr), bCr:$(bCr), bCash:$(bCash), sDr:$(sDr), sCr:$(sCr), sNet:$(sNet), tpDisb:$(tpDisb), inf:$(inf), out:$(out), diff:$(inf-out), escB:$(escB), escS:$(escS) });
console.log('PAYOFF:', { int365:$(int365), int360:$(int360), basisDiff:$(int360-int365), payTot:$(payTot), rentP:$(rentP) });
console.log('1099S:', { box2:$(price), box6Arr:$(0), box6Adv:$(matrix[2].amt), sellExp:$(sellExp), adjB:$(adjB), realAmt:$(realAmt), gain:$(gain), u1250:$(u1250), taxS:$(gain-exS), exM:$(exM), taxM:$(gain-exM) });
console.log('1031:', { tradeDown:boot1031(56e6,25e6,25e5), cashOffset:boot1031(72e6,28e6,0) });
```

## 4. Verified 2026 ALTA, Proration & 1099-S Tie-Out

**Property Tax Proration Matrix (`$9,840.00` Annual Tax, `2026-01-01`–`2026-12-31`, Closing `2026-06-15`):**

| Convention | Owner | Mode | S / B Days | Amount | Ledger Direction |
| :--- | :--- | :--- | :---: | ---: | :--- |
| **`Actual/365`** | Seller | Arrears | `166` / `199` | **`$4,475.18`** | Seller Dr / Buyer Cr |
| **`Actual/365`** | Buyer | Arrears | `165` / `200` | **`$4,448.22`** | Seller Dr / Buyer Cr (`-$26.96`) |
| **`Actual/365`** | Seller | Advance | `166` / `199` | **`$5,364.82`** | Buyer Dr / Seller Cr (**1099-S Box 6**) |
| **`Actual/366`** | Seller | Arrears | `166` / `200` | **`$4,462.95`** | Seller Dr / Buyer Cr (`-$12.23`) |
| **`30/360`** | Seller | Arrears | `165` / `195` | **`$4,510.00`** | Seller Dr / Buyer Cr (`+$34.82`) |
| **`30/360`** | Buyer | Advance | `164` / `196` | **`$5,357.33`** | Buyer Dr / Seller Cr |

**Double-Entry Escrow & Tax Tie-Out (`$685,000.00` Sale, `$1,950.01` Split `$975.00`/`$975.01`, `$2,100.00` Rent + `$6,000.00` Deposit):**

| Check | Components | Output | Proof / Rule |
| :--- | :--- | ---: | :--- |
| **Buyer Cash / Seller Net** | B: `$687,385.00` Dr − `$556,325.18` Cr; S: `$685,000.00` Cr − `$373,248.96` Dr | **`$131,059.82` / `$311,751.04`** | Net wire in / out |
| **Escrow Proof** | Inflows `$669,809.82` vs. Outflows (`$358,058.78` 3rd-party + `$311,751.04` Net) | **`$0.00` diff** | **Exact conservation** |
| **Payoff (`18`d @ `6.125%`)** | `$312,450.00`: `$943.77` (`365`) vs. `$956.88` (`360`, `+$13.11`) + `$110` fees | **`$313,503.77`** | Servicer payoff |
| **1099-S / Realized Gain** | Box 2 `$685,000.00` − `$47,170.01` Exp = `$637,829.99` − `$297,000.00` Basis | **`$340,829.99`** | Box 6: `$0.00` / `$5,364.82` |
| **IRC §121 + §1250 Guard** | `$78,000.00` §1250 non-excludable; MFJ excludes `$262,829.99` | **`$90,829.99` (S) / `$78,000.00` (MFJ)** | §1250 stays taxable |
| **§1031 Trade-Down** | `$560K` Rep / `$250K` Debt / `$25K` Cash (`$62,450.00` relief − `$23,248.96` cash) | **`$64,201.04` boot** | `$39,201.04` Mtg; `$276,628.95` def. |
| **§1031 Cash Offset** | `$720K` Rep / `$280K` Debt / `$0` Cash (`$32,450.00` relief vs. `$128,248.96` cash) | **`$0.00` boot** | **`$340,829.99`** (`100%`) def. |

> *Disclaimer: Technical ALTA settlement accounting, tax proration, and IRS Form 1099-S/§121/§1031 engineering reference only—not CPA, legal, title, escrow, or qualified-intermediary advice. Verify local county tax proration customs, payoff quotes, and §1031 exchange documentation with licensed title counsel and a CPA.*

*Author disclosure: I maintain the zero-dependency MIT CLI [alta-closing-proration-1099s-cli](https://github.com/hanzili/alta-closing-proration-1099s-cli) and browser-local workbench [ClosingSheet](https://closing.hanzilla.co) running these ALTA double-entry proofs, proration matrices, 1099-S worksheets, and §1031 boot calculations client-side.*
