---
title: 'Engineering a 3-Pass Bank-to-GL Reconciliation Engine in Node.js: Clearing-Lag Windows, Bounded Subset-Sum Stripe Matching, Divisible-by-9 Transposition Detection & $0.00 GAAP Proof'
published: true
tags: [nodejs, accounting, algorithms, fintech]
description: 'Engineering spec for deterministic month-end Bank-to-GL cash reconciliation in Node.js: 3-pass matching (exact 1-to-1, clearing-lag windows, bounded subset-sum many-to-one Stripe payouts), mod-9 transposition & 10x slide detection, >90d/>180d stale check aging, $0.00 GAAP proof, and balanced ERP adjusting JEs.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/20-month-end-bank-gl-reconciliation-subset-sum-transposition-math.md'
---

Month-end cash close stalls where `VLOOKUP` fails: **Stripe** and **Shopify** settle 2–5 GL receipts into one net payout (**many-to-one**), ACH/check clearing lags shift settlement `3–14` days, and one typo—keying **`-$2,540.00`** for **`-$2,450.00`** or sliding **`-$45.00`** to **`-$450.00`**—leaves an unexplained variance. Running an integer-cent 3-pass engine locally keeps bank feeds and GL ledgers off third-party clouds while proving **`Adjusted Bank === Adjusted Book`** to **`$0.00`**.

## 1. The 3-Pass Pipeline & Bounded Subset-Sum Math

Store bank and GL amounts as signed **integer cents** (`Math.round(amt * 100)`) and match in descending confidence order:

```text
Signed Integer-Cent Bank & GL Lines
 ├─ Pass 1 EXACT 1-TO-1:     bankC === glC AND (|daysGap| === 0 OR (exactRef AND |daysGap| <= 1))
 ├─ Pass 2 CLEARING-LAG:     sameSign AND |bankC-glC| <= tolC AND |daysGap| <= (exactRef ? 30 : 5)
 ├─ Pass 3 SUBSET-SUM (M:1): Unmatched bank deposit B > 0 vs GL receipts > 0 in [B.dt-10d, B.dt+1d]
 │                           DFS k in [2..5], desc sort + suffix-sum pruning -> Σ gl_i === B
 └─ Pass 4 MOD-9 SCANNER:    Remaining same-sign pairs where |bankC - glC| % 9 === 0
```

Descending sort plus suffix-sum pruning (`rem < 0 || rem > suf[i]`) solves bounded `k ∈ [2, 5]` payouts in `< 2 ms`.

## 2. Divisible-by-9 Proof, Check Aging & `$0.00` GAAP Proof

- **Adjacent Transposition:** Swapping digits $a, b$ at $10^{k+1}, 10^k$ yields $|\Delta| = 9|a-b|\cdot 10^k \equiv 0 \pmod{9}$ (`-$2,450` vs. `-$2,540` → `9,000 % 9 === 0`, `'45' <-> '54'`).
- **Decimal Slide (`10x`/`100x`):** Shifting $x$ to $10^m x$ yields $|\Delta| = (10^m - 1)x \equiv 0 \pmod{9}$ (`-$45` vs. `-$450` → `40,500 % 9 === 0`).
- **Aging & Proof:** Unmatched GL outflows are **Outstanding Checks** (`>90d` **`STALE_90`**, `>=180d` **`ESCHEAT_180`** unclaimed-property risk). Unmatched GL inflows are **Deposits in Transit (`+DIT`)**; unmatched bank fees, NSF returns, interest, and mod-9 fixes drive **Book Adjustments** and balanced ERP AJEs (`DR === CR` to `$0.00`).

## 3. Runnable Node.js 3-Pass Reconciler & Mod-9 Scanner

```javascript
// node --input-type=module
const toC = (d) => Math.round(d * 100), fmt = (c) => `${c < 0 ? '-' : ''}$${(Math.abs(c) / 100).toFixed(2)}`;
const days = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);

function mod9(bC, gC) {
  const d = Math.abs(bC - gC); if (!d || d % 9) return null;
  const a = String(Math.abs(bC)), b = String(Math.abs(gC));
  if (a.length === b.length) {
    const p = [...a].map((ch, i) => (ch !== b[i] ? i : -1)).filter((i) => i >= 0);
    if (p.length === 2 && p[1] === p[0] + 1 && a[p[0]] === b[p[1]] && a[p[1]] === b[p[0]])
      return { type: 'TRANSPOSITION', pat: `'${a.slice(p[0], p[0] + 2)}' <-> '${b.slice(p[0], p[0] + 2)}'` };
  }
  const hi = Math.max(Math.abs(bC), Math.abs(gC)), lo = Math.min(Math.abs(bC), Math.abs(gC));
  return lo && (hi === lo * 10 || hi === lo * 100) ? { type: 'SLIDE_10X', pat: `${hi / lo}x slide` } : { type: 'MOD9', pat: fmt(d) };
}

function subset(t, pool, minK = 2, maxK = 5) {
  const it = [...pool].sort((a, b) => b.c - a.c), suf = Array(it.length + 1).fill(0), pk = [];
  for (let i = it.length - 1; i >= 0; i--) suf[i] = suf[i + 1] + it[i].c;
  const dfs = (i, r) => {
    if (!r && pk.length >= minK) return true;
    if (i >= it.length || pk.length >= maxK || r < 0 || r > suf[i]) return false;
    pk.push(it[i]); if (dfs(i + 1, r - it[i].c)) return true;
    pk.pop(); return dfs(i + 1, r);
  };
  return dfs(0, t) ? [...pk] : null;
}

export function reconcile({ closeDate, endBank, endGL, bank, gl, win = 5, tol = 0 }) {
  const B = bank.map(([id, dt, amt, ref]) => ({ id, dt, c: toC(amt), ref, m: false }));
  const G = gl.map(([id, dt, amt, ref]) => ({ id, dt, c: toC(amt), ref, m: false }));
  const matches = [], trans = [];
  for (const b of B) {
    const g = G.find((x) => !x.m && x.c === b.c && (!days(x.dt, b.dt) || (b.ref === x.ref && Math.abs(days(x.dt, b.dt)) <= 1)));
    if (g) { b.m = g.m = true; matches.push([1, b.id, g.id, fmt(b.c)]); }
  }
  for (const b of B.filter((x) => !x.m)) {
    const g = G.filter((x) => !x.m && Math.sign(x.c) === Math.sign(b.c) && Math.abs(b.c - x.c) <= tol && Math.abs(days(x.dt, b.dt)) <= (b.ref === x.ref ? 30 : win))
      .sort((x, y) => Math.abs(b.c - x.c) - Math.abs(b.c - y.c) || Math.abs(days(x.dt, b.dt)) - Math.abs(days(y.dt, b.dt)))[0];
    if (g) { b.m = g.m = true; matches.push([2, b.id, g.id, fmt(b.c)]); }
  }
  for (const b of B.filter((x) => !x.m && x.c > 0)) {
    const h = subset(b.c, G.filter((x) => !x.m && x.c > 0 && days(x.dt, b.dt) >= -1 && days(x.dt, b.dt) <= 10));
    if (h) { b.m = true; h.forEach((x) => (x.m = true)); matches.push([3, b.id, h.map((x) => x.id).join('+'), fmt(b.c)]); }
  }
  for (const b of B.filter((x) => !x.m)) for (const g of G.filter((x) => !x.m && Math.sign(x.c) === Math.sign(b.c))) {
    const h = mod9(b.c, g.c);
    if (h && (b.ref === g.ref || Math.abs(days(g.dt, b.dt)) <= 5)) { b.m = g.m = true; trans.push({ b: b.id, g: g.id, ref: b.ref, adj: fmt(b.c - g.c), ...h, adjC: b.c - g.c }); break; }
  }
  const unB = B.filter((x) => !x.m), unG = G.filter((x) => !x.m), dit = unG.filter((x) => x.c > 0);
  const os = unG.filter((x) => x.c < 0).map((x) => { const age = days(x.dt, closeDate); return [x.id, x.ref, age, age >= 180 ? 'ESCHEAT_180' : age > 90 ? 'STALE_90' : 'NORMAL', fmt(x.c), x.c]; });
  const aB = toC(endBank) + dit.reduce((s, x) => s + x.c, 0) + os.reduce((s, x) => s + x[5], 0);
  const aG = toC(endGL) + unB.reduce((s, x) => s + x.c, 0) + trans.reduce((s, x) => s + x.adjC, 0);
  return { matches, trans, dit: dit.map((x) => [x.id, fmt(x.c)]), os, unB: unB.map((x) => [x.id, x.ref, fmt(x.c)]), proof: [fmt(aB), fmt(aG), fmt(aB - aG)] };
}

console.log(reconcile({
  closeDate: '2026-11-30', endBank: 248400, endGL: 255510.40,
  bank: [['B1','2026-11-05',18500,'ACH-901'],['B2','2026-11-12',-4200,'CHK-1160'],['B3','2026-11-18',14820,'ST-9942'],['B4','2026-11-20',-2450,'CHK-1174'],['B5','2026-11-24',-45,'POS-882'],['B6','2026-11-28',-1450,'NSF-31'],['B7','2026-11-30',-35,'FEE-11'],['B8','2026-11-30',214.8,'INT-11']],
  gl: [['G1','2026-11-05',18500,'ACH-901'],['G2','2026-11-02',-4200,'CHK-1160'],['G3','2026-11-15',6180,'INV-9104'],['G4','2026-11-16',3400,'INV-9108'],['G5','2026-11-16',5240,'INV-9101'],['G6','2026-11-19',-2540,'CHK-1174'],['G7','2026-11-24',-450,'POS-882'],['G8','2026-11-29',12630.2,'DEP-119'],['G9','2026-08-12',-1680,'CHK-1014'],['G10','2026-05-15',-865,'CHK-0942'],['G11','2026-11-26',-3750,'CHK-1182']],
}));
```

## 4. Verified Month-End Close (`2026-11-30`) & Balanced Adjusting JEs

| Pass / Diagnostic | Bank | GL | Amt / Adj | Audit Evidence |
| :--- | :--- | :--- | ---: | :--- |
| **Pass 1 (Exact)** | `B1` | `G1` | `+$18,500.00` | Exact amount + same-day ACH |
| **Pass 2 (Window)** | `B2` | `G2` | `-$4,200.00` | `10d` lag, `CHK-1160` (`<=30d`) |
| **Pass 3 (Subset)** | `B3` | `G3+G5+G4` | **`+$14,820.00`** | `$6,180+$5,240+$3,400` Stripe (`$0.00`) |
| **Mod-9 `TRANSP.`** | `B4` (`-$2,450`) | `G6` (`-$2,540`) | **`+$90.00`** | `CHK-1174`: `9,000%9=0`, `'45'<->'54'` |
| **Mod-9 `SLIDE`** | `B5` (`-$45`) | `G7` (`-$450`) | **`+$405.00`** | `POS-882`: `40,500%9=0`, `10x` slide |
| **Check Aging** | — | `G9`/`G10`/`G11` | `-$6,295.00` | `110d` `STALE_90`, `199d` `ESCHEAT_180`, `4d` |

| Bank Proof | Amount | Book Proof (`1010`) | Amount | Balanced AJEs (QBO/Xero/NetSuite) |
| :--- | ---: | :--- | ---: | :--- |
| End Bank | `$248,400.00` | Unadj. GL | `$255,510.40` | `AJE-1` DR `1010` `$214.80`/CR `7010` `$214.80` |
| (+) DIT (`G8`) | `+$12,630.20` | (+) Int. (`B8`) | `+$214.80` | `AJE-2` DR `6420` `$35.00`/CR `1010` `$35.00` |
| (-) O/S (`3`) | `-$6,295.00` | (-) Fee (`B7`) | `-$35.00` | `AJE-3` DR `1200` `$1,450.00`/CR `1010` `$1,450.00` |
| Bank Errors | `$0.00` | (-) NSF (`B6`) | `-$1,450.00` | `AJE-4` DR `1010` `$90.00`/CR `2000` `$90.00` |
| | | (+) Mod-9 | `+$495.00` | `AJE-5` DR `1010` `$405.00`/CR `6310` `$405.00` |
| **Adj. Bank** | **`$254,735.20`** | **Adj. Book** | **`$254,735.20`** | **DR `$2,194.80` === CR `$2,194.80` (Net `-$775.20`)** |
| **Variance** | **`$0.00`** | **Status** | **PASS (`$0.00`)** | **Post-AJE GL `1010` = `$254,735.20`** |

> *Disclaimer: Technical cash-reconciliation reference only—not CPA, audit, tax, or legal advice. Verify state escheatment dormancy periods, NSF collectibility, and adjusting journal mappings with a qualified CPA or controller.*

*Author disclosure: I maintain the zero-dependency MIT CLI [bank-gl-reconciler-cli](https://github.com/hanzili/bank-gl-reconciler-cli) and browser-local tool [BankRecSheet](https://bankrec.hanzilla.co) running these 3-pass matches, bounded subset-sum batch payouts, mod-9 transposition scans, and QBO/Xero/NetSuite AJE exports client-side.*
