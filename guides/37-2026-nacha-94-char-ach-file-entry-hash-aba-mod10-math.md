---
title: 'Engineering a 2026 Nacha 94-Char ACH File Engine in JavaScript: BigInt Entry Hash Overflow, ABA Mod-10 Checksum, Offset 27/22 & Same-Day $1M Cap'
published: true
tags: [nodejs, fintech, payments, banking]
description: 'Deterministic 2026 Nacha Operating Rules 94-character fixed-width ACH file engine in JavaScript: Records 1/5/6/7(05)/8/9 and Blocking Factor 10 padding, BigInt 10-digit Entry Hash modulo 10^10 avoiding IEEE-754 MAX_SAFE_INTEGER overflow, ABA routing 3-7-1 Mod-10 checksum, balanced 27/22 offsets, Same-Day $1M cap, and $0.00 prenote 23/28 verification.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/37-2026-nacha-94-char-ach-file-entry-hash-aba-mod10-math.md'
---

Commercial bank portals reject hand-rolled **`.ach`** payroll and AP batches over four byte-level defects: breaking the strict **94-character fixed-width** spec across Records `1`, `5`, `6`, `7` (`05` addenda), `8`, and `9` or omitting **Blocking Factor 10** (`9999...9999`) padding; summing the **10-digit Entry Hash** in IEEE-754 `Number` where high-volume payroll runs silently overflow `Number.MAX_SAFE_INTEGER`; trusting raw 9-digit strings without **ABA Mod-10 (`3-7-1`)** and Federal Reserve prefix checks; and mismatching **Service Class `200`/`220`/`225`**, **balanced offsets (`27`/`22`)**, **Same-Day ACH `$1,000,000`** caps, or **`$0.00` prenotes (`23`/`28`)**. Generating `.ach` files locally keeps employee bank accounts and EINs off external servers.

## 1. Strict 94-Char Records, `BigInt` Entry Hash & Blocking Factor 10

Every line in a **2026 Nacha Operating Rules** file must measure **exactly `94` printable 7-bit ASCII bytes** (`0x20–0x7E`; multi-byte UTF-8 shifts downstream column offsets and aborts ODFI ingestion). A single-batch file spans File Header (`1`, cols `04–13` Immediate Destination with leading space + 9-digit ABA), Batch Header (`5`, cols `54–63` enforcing the March 20, 2026 standardized `PAYROLL` entry description for PPD direct deposit), Entry Detail (`6`, cols `04–11` 8-digit RDFI, col `12` check digit, cols `30–39` 10-digit amount in cents, col `79` addenda indicator, cols `80–94` 15-digit trace number), optional Addenda (`7` Type `05`, cols `04–83` 80-char payment remittance plus cols `88–94` matching entry sequence), Batch Control (`8`), and File Control (`9`), padded to a multiple of `10` lines with `94` ASCII `'9'` characters:

$$\text{Blocks} = \left\lceil \frac{R_{\text{raw}}}{10} \right\rceil, \qquad R_{\text{pad}} = 10 \cdot \text{Blocks} - R_{\text{raw}}$$

The **10-digit Entry Hash** in Records `8` (cols `11–20`) and `9` (cols `22–31`) sums the **first 8 digits** (Receiving DFI ID, omitting the 9th check digit) of every Type `6` record—including balanced offsets—modulo $10^{10}$:

$$H = \left( \sum_{k=1}^{n} \text{RDFI}_{8,k} \right) \bmod 10^{10}$$

JavaScript's `Number.MAX_SAFE_INTEGER` is $2^{53}-1 = 9{,}007{,}199{,}254{,}740{,}991$. Large payroll aggregators summing unreduced `Number` totals past $2^{53}$ suffer IEEE-754 round-to-even drift, flipping the terminal hash digit and triggering ODFI rejection. Accumulating in `BigInt` (`(hash + BigInt(rdfi8)) % 10_000_000_000n`) guarantees zero precision loss.

```text
2026 Nacha 94-Character .ach File Pipeline
 ├─ 1. ABA Guard:    3*(d0+d3+d6) + 7*(d1+d4+d7) + 1*(d2+d5+d8) === 0 (mod 10) + Fed Prefix
 ├─ 2. Records 1-7:  1(Hdr) -> 5(Batch/Svc) -> 6(Detail) + 705(Addenda) [+ Offset 27/22]
 ├─ 3. Controls 8-9: BigInt Entry Hash mod 10^10 | 12-digit Debit/Credit Cents | Block Count
 └─ 4. Rules & Pad:  Same-Day <= $1,000,000.00 | Prenote 23/28 === $0.00 | Pad '9'x94 to mod 10
```

## 2. ABA Mod-10 (`3-7-1`), Balanced Offsets (`27`/`22`), Same-Day & Prenotes

- **ABA Mod-10 + Fed Prefix:** Valid 9-digit routing numbers satisfy $3(d_0+d_3+d_6)+7(d_1+d_4+d_7)+(d_2+d_5+d_8) \equiv 0 \pmod{10}$ **and** carry an assigned 2-digit Federal Reserve prefix (`00–12`, `21–32`, `61–72`, or `80`). Mod-10 alone misses spoofed prefixes like `451000028` whose weighted sum equals `70`.
- **Balanced (`200`) vs. Unbalanced (`220`/`225`):** Unbalanced ODFI profiles (Chase Access, SVB) accept `220` (Credits Only) or `225` (Debits Only). Balanced profiles (BofA CashPro, Wells CEO) require an explicit offsetting Type `6` row—`27` Checking Debit vs. net credits or `22` Checking Credit vs. net debits—switching Service Class to `200` so `Debits === Credits` and updating Entry Count, Entry Hash, and padding lines.
- **Same-Day `$1M` Cap & `$0.00` Prenotes (`23`/`28`):** Same-Day ACH rejects any entry `> $1,000,000.00` (`100_000_000` cents). Zero-dollar prenotes map `22 → 23` and `27 → 28`, enforce `$0.00`, and suppress offsets since `Debits === Credits === $0.00`.

## 3. Runnable Node.js 2026 Nacha 94-Char ACH & ABA Engine

```javascript
// node --input-type=module
const MOD = 10_000_000_000n;
const pL = (s, n) => String(s).toUpperCase().replace(/[^\x20-\x7E]/g, '').padEnd(n, ' ').slice(0, n);
const pZ = (v, n) => String(v).replace(/\D/g, '').padStart(n, '0').slice(-n);
const pImm = (s) => (/^\d{9}$/.test(s) ? ` ${s}` : pL(s, 10));

export function validateAba(rtn) {
  if (!/^\d{9}$/.test(rtn)) return { rtn, valid: false, fedOk: false, sum: 0, mod10: null, exp: null };
  const p2 = Number(rtn.slice(0, 2)), fedOk = p2 <= 12 || (p2 >= 21 && p2 <= 32) || (p2 >= 61 && p2 <= 72) || p2 === 80;
  const d = [...rtn].map(Number), sum = 3 * (d[0] + d[3] + d[6]) + 7 * (d[1] + d[4] + d[7]) + (d[2] + d[5] + d[8]);
  return { rtn, valid: fedOk && sum % 10 === 0, fedOk, sum, mod10: sum % 10, exp: (10 - ((sum - d[8]) % 10)) % 10, got: d[8] };
}

export function buildNacha(cfg, rows) {
  const errs=[], entries=[]; let dr=0n, cr=0n, seq=1;
  for (const r of rows) {
    const tx=cfg.prenote?(r.tx==='27'?'28':'23'):r.tx, isPre=tx==='23'||tx==='28', amt=isPre?0:Math.round(r.amt*100);
    if (!validateAba(r.rtn).valid) errs.push(`BAD_ABA:${r.rtn}`);
    if (!isPre&&amt<=0) errs.push(`ZERO_LIVE:${r.id}`);
    if (cfg.sameDay&&amt>100_000_000) errs.push(`SAME_DAY_CAP:${r.id}`);
    if (tx==='22'||tx==='23') cr+=BigInt(amt); else dr+=BigInt(amt);
    entries.push({...r,tx,amt,trace:`${cfg.odfi8}${pZ(seq++,7)}`});
  }
  if (cfg.balanced&&!cfg.prenote&&cr!==dr) {
    const needDr=cr>dr, offAmt=Number(needDr?cr-dr:dr-cr), tx=needDr?'27':'22';
    if (needDr) dr+=BigInt(offAmt); else cr+=BigInt(offAmt);
    entries.push({tx,rtn:cfg.offRtn,acct:cfg.offAcct,amt:offAmt,id:'BALANCINGOFFSET',name:cfg.coName,trace:`${cfg.odfi8}${pZ(seq++,7)}`});
  }
  const hasCr=entries.some((e)=>e.tx==='22'||e.tx==='23'), hasDr=entries.some((e)=>e.tx==='27'||e.tx==='28');
  const svc=hasCr&&hasDr?'200':hasCr?'220':'225';

  const r1=`101${pImm(cfg.destRtn)}${pImm(cfg.origId)}${cfg.date}${cfg.time}A094101${pL(cfg.destName,23)}${pL(cfg.coName,23)}${' '.repeat(8)}`;
  const r5=`5${svc}${pL(cfg.coName,16)}${' '.repeat(20)}${pL(cfg.coId,10)}${pL(cfg.sec,3)}${pL(cfg.desc,10)}${' '.repeat(6)}${cfg.effDate}   1${cfg.odfi8}0000001`;
  let hash=0n, eaCnt=0; const det=[];
  for (const e of entries) {
    const rdfi8=e.rtn.slice(0,8), hasAdd=Boolean(e.addenda);
    hash=(hash+BigInt(rdfi8))%MOD;
    det.push(`6${e.tx}${rdfi8}${e.rtn[8]}${pL(e.acct,17)}${pZ(e.amt,10)}${pL(e.id,15)}${pL(e.name,22)}  ${hasAdd?'1':'0'}${e.trace}`);
    eaCnt++;
    if (hasAdd) { det.push(`705${pL(e.addenda,80)}0001${e.trace.slice(-7)}`); eaCnt++; }
  }
  const hashStr=hash.toString().padStart(10,'0');
  const r8=`8${svc}${pZ(eaCnt,6)}${hashStr}${pZ(dr,12)}${pZ(cr,12)}${pL(cfg.coId,10)}${' '.repeat(25)}${cfg.odfi8}0000001`;
  const rawLen=4+det.length, blocks=Math.ceil(rawLen/10), padCnt=blocks*10-rawLen;
  const r9=`9000001${pZ(blocks,6)}${pZ(eaCnt,8)}${hashStr}${pZ(dr,12)}${pZ(cr,12)}${' '.repeat(39)}`;
  const lines=[r1,r5,...det,r8,r9,...Array(padCnt).fill('9'.repeat(94))];
  return {svc,eaCnt,hashStr,dr:Number(dr)/100,cr:Number(cr)/100,rawLen,blocks,padCnt,totalLines:lines.length,all94:lines.every((l)=>l.length===94),errs};
}

const bigN=750_000_001n, rdfiOdd=12_100_025n;
const exactBigHash=((bigN*rdfiOdd)%MOD).toString().padStart(10,'0');
const floatCorruptHash=String((Number(bigN)*Number(rdfiOdd))%1e10).padStart(10,'0');

const cfgBase={destRtn:'021000021',origId:'1123456789',destName:'JPMORGAN CHASE BANK',coName:'ACME ROBOTICS',
  coId:'1123456789',sec:'PPD',desc:'PAYROLL',date:'261201',time:'0930',effDate:'261202',odfi8:'02100002',offRtn:'021000021',offAcct:'8800123456'};
const rows=[
  {tx:'22',rtn:'021000021',acct:'400192837',amt:4850.25,id:'EMP001',name:'ALICE CHEN',addenda:'RMR*IV*PR-2026-24**4850.25\\'},
  {tx:'22',rtn:'121000248',acct:'998120341',amt:6210.50,id:'EMP002',name:'MARCUS VANCE'},
  {tx:'22',rtn:'026009593',acct:'774209182',amt:5400.00,id:'EMP003',name:'PRIYA PATEL'},
];

console.log('ABA:',['021000021','021000022','121000284','451000028'].map(validateAba));
console.log('OVERFLOW:',{maxSafe:Number.MAX_SAFE_INTEGER,exactProduct:String(bigN*rdfiOdd),exactBigHash,floatCorruptHash});
console.log('UNBAL:',buildNacha({...cfgBase,balanced:false,prenote:false,sameDay:true},rows));
console.log('BAL:',buildNacha({...cfgBase,balanced:true,prenote:false,sameDay:true},rows));
console.log('PRE:',buildNacha({...cfgBase,balanced:true,prenote:true,sameDay:false},rows));
console.log('CAP_FAIL:',buildNacha({...cfgBase,balanced:false,prenote:false,sameDay:true},[{tx:'22',rtn:'021000021',acct:'111222333',amt:1_050_000,id:'VND99',name:'APEX SUPPLY'}]).errs);
```

## 4. Verified 2026 Nacha `.ach` File, `BigInt` Hash & ABA Tie-Out

**ABA Routing Mod-10 (`3-7-1`) & Federal Reserve Prefix Matrix:**

| Candidate Routing | Fed Prefix | Sum (`3-7-1`) | `mod 10` | Exp / Got | Verdict |
| :--- | :---: | ---: | :---: | :---: | :--- |
| **`021000021`** (JPMorgan Chase) | Yes (`02`) | `30` | `0` | `1` / `1` | **PASS** |
| **`021000022`** (1-Digit Typo) | Yes (`02`) | `31` | `1` | `1` / `2` | **REJECT** (Mod-10 fail) |
| **`121000284`** (Swap `48→84`) | Yes (`12`) | `84` | `4` | `0` / `4` | **REJECT** (Transposition) |
| **`451000028`** (Mod-10 Spoof) | **No (`45`)** | `70` | `0` | `8` / `8` | **REJECT** (Invalid Fed prefix) |

**Generated 94-Char `.ach` Batch Modes (`3` Credits + `1` Addenda `05`, `all94 === true`):**

| File Mode | Svc | Entry/Add | 10-Digit Entry Hash | Debits | Credits | Raw / Pad / Lines |
| :--- | :---: | :---: | :---: | ---: | ---: | :---: |
| **Unbalanced PPD** | `220` | `4` | **`0016800985`** | `$0.00` | `$16,460.75` | `8` / `2` / `10` (`1` block) |
| **Balanced (`27` Offset)** | `200` | `5` | **`0018900987`** | **`$16,460.75`** | **`$16,460.75`** | `9` / `1` / `10` (`1` block) |
| **Prenote (`22→23`)** | `220` | `4` | **`0016800985`** | `$0.00` | `$0.00` | `8` / `2` / `10` (`1` block) |

- **`BigInt` Entry Hash Overflow Proof:** `750,000,001 × 12,100,025 = 9,075,018,762,100,025` exceeds `Number.MAX_SAFE_INTEGER` (`9,007,199,254,740,991`). Exact `BigInt` mod $10^{10}$ yields **`8762100025`**, whereas IEEE-754 `Number` silently corrupts the terminal digit to **`8762100024`**.
- **Same-Day `$1M` Guard:** `$1,050,000.00` (`VND99`) with `sameDay: true` trips **`SAME_DAY_CAP:VND99`** against the `$1,000,000.00` per-entry limit.

> *Disclaimer: Technical Nacha 94-character ACH formatting and ABA validation engineering reference only—not banking, treasury, legal, or compliance advice. Confirm ODFI balanced-offset profiles, Immediate Origin formatting, and 2026 Nacha Operating Rules fraud-monitoring obligations with your originating bank before releasing live funds.*

*Author disclosure: I maintain the zero-dependency MIT CLI [nacha-ach-file-generator-cli](https://github.com/hanzili/nacha-ach-file-generator-cli) and browser-local `.ach` generator [ACHBatchSheet](https://achbatch.hanzilla.co) running these 94-byte Nacha builders, `BigInt` Entry Hash checks, and ABA Mod-10 guards client-side.*
