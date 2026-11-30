---
title: 'Engineering a 2026 DMARC RUA XML, Public Suffix Alignment, DKIM-2048 & RFC 7208 SPF 10-Lookup Engine in JavaScript'
published: true
tags: [nodejs, email, security, devops]
description: 'Deterministic 2026 DMARC RUA XML and RFC 7208 SPF engine in JavaScript: Public Suffix List organizational domain extraction, adkim/aspf strict vs relaxed alignment, SRS forwarding survival with DKIM 2048-bit keys, and recursive SPF 10-DNS-lookup PermError auditing for Google/Yahoo/Microsoft bulk-sender rules.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/33-2026-dmarc-rua-xml-spf-10-lookup-dkim-2048-alignment-math.md'
---

Email authentication rollouts fail in **2026** across four deterministic bugs: extracting **RFC 7489** Organizational Domains with naive `slice(-2)` splitting (collapsing `acme.co.uk` and `evil.co.uk` to `co.uk` and falsely passing spoofs); enforcing `adkim=s` or `p=reject` without auditing **Sender Rewriting Scheme (`SRS`)** forwarding traffic that survives **only** via aligned **DKIM**; leaving **`1024-bit` RSA DKIM** selectors live under **Google, Yahoo, and Microsoft 2026 bulk-sender rules** (`>= 5,000` msgs/day); and letting SaaS `include:` chains push **RFC 7208 SPF** past **`10` DNS lookups** (`PermError`). Parsing RUA XML and SPF trees locally keeps relay IPs and mail topology off third-party clouds.

## 1. Public Suffix Organizational Domains, `adkim`/`aspf` & DKIM-2048

Under **RFC 7489 §3.1**, DMARC passes only when SPF or DKIM both **passes** and **aligns** with `<header_from>` (`H`):

$$\text{DMARC\_Pass} = \big(\text{SPF\_Pass} \land \text{Align}(H, D_{\text{spf}}, \text{aspf})\big) \;\lor\; \exists\, k:\;\big(\text{DKIM\_Pass}_k \land \text{Align}(H, D_{\text{dkim},k}, \text{adkim})\big)$$

- **Strict (`s`) vs. Relaxed (`r`):** Strict requires exact FQDN match ($H = A$). Relaxed matches **Organizational Domains** ($\text{Org}(H) = \text{Org}(A)$) via the **longest Mozilla Public Suffix List (`PSL`)** match plus one label (`mail.acme.co.uk -> acme.co.uk`, `evil.co.uk -> evil.co.uk`), preventing multi-part TLD collisions (`.co.uk`, `.com.au`, `.co.jp`).
- **SRS Forwarding & DKIM-2048:** Forwarders either break SPF IP checks or rewrite `MAIL FROM` via **SRS** (`srs.partner-relay.org`), breaking SPF alignment. Under `p=reject`, **100% of forwarded mail without aligned DKIM drops**. Under **RFC 8301** and 2026 Google/Yahoo/Microsoft enforcement, `1024-bit` RSA selectors fail modern compliance and must rotate to **`2048-bit` RSA** (or Ed25519).

```text
2026 DMARC RUA + RFC 7208 SPF Pipeline
 ├─ 1. PSL OrgDomain:  mail.acme.co.uk -> acme.co.uk | evil.co.uk -> evil.co.uk (kills slice(-2) bug)
 ├─ 2. Policy Matrix:  Relaxed (r/r) vs. Strict (s/s) vs. 2026 Bulk (requires DKIM >= 2048-bit)
 ├─ 3. SRS Forwarding: Envelope rewritten -> SPF fails alignment -> Survives p=reject ONLY via DKIM-2048
 └─ 4. SPF Tree Audit: Count include/a/mx/ptr/exists/redirect (<=10) & voids (<=2) | ip4/ip6/all = 0
```

## 2. Recursive RFC 7208 SPF `10`-DNS-Lookup & `2`-Void Counter

**RFC 7208 §4.6.4** caps recursive SPF evaluation at **`10` DNS-querying mechanisms** (`include`, `a`, `mx`, `ptr`, `exists`, `redirect`) and **`2` void lookups** (`NXDOMAIN`/empty); exceeding either triggers **`PermError`**, breaking SPF for every outbound sender:

$$L_{\text{SPF}} = \sum_{\text{tree}} \mathbf{1}\!\big[\text{mech} \in \{\texttt{include},\;\texttt{a},\;\texttt{mx},\;\texttt{ptr},\;\texttt{exists},\;\texttt{redirect}\}\big] \le 10, \qquad V_{\text{SPF}} \le 2$$

Static `ip4:`, `ip6:`, `all`, and `exp=` cost **`0` lookups**; `ptr` is deprecated (**§5.5**). Dropping redundant `a`/`mx` and offloading non-aligning ESPs (Zendesk, HubSpot) to aligned `2048-bit` DKIM cuts lookups below `10` with zero IP-drift risk.

## 3. Runnable Node.js 2026 DMARC RUA, PSL, DKIM-2048 & SPF Engine

```javascript
// node --input-type=module
const r2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const PSL = new Set(['co.uk', 'org.uk', 'gov.uk', 'com.au', 'net.au', 'co.jp', 'com.br']);
const norm = (d) => d.trim().toLowerCase().replace(/\.$/, '');
export const naiveOrg = (d) => norm(d).split('.').slice(-2).join('.');
export function pslOrg(d) {
  const p = norm(d).split('.');
  if (p.length <= 2) return p.join('.');
  const l2 = p.slice(-2).join('.');
  return PSL.has(l2) ? p.slice(-3).join('.') : l2;
}
const aln = (h, a, m = 'r') => (m === 's' ? norm(h) === norm(a) : pslOrg(h) === pslOrg(a));
const tags = (x, t) => [...x.matchAll(new RegExp(`<${t}\\b[^>]*>([\\s\\S]*?)</${t}>`, 'gi'))].map((m) => m[1].trim());
const tag = (x, t) => tags(x, t)[0] ?? '';

export function auditRua(xml, keys = {}) {
  const rows = tags(xml, 'record').map((rec) => {
    const ip = tag(rec, 'source_ip'), cnt = Number(tag(rec, 'count') || 0), hf = tag(rec, 'header_from');
    const auth = tag(rec, 'auth_results'), spf = tag(auth, 'spf');
    const spfOk = tag(spf, 'result') === 'pass', spfD = tag(spf, 'domain');
    const sR = spfOk && aln(hf, spfD, 'r'), sS = spfOk && aln(hf, spfD, 's');
    const naiveBug = spfOk && !sR && naiveOrg(hf) === naiveOrg(spfD);
    const dk = tags(auth, 'dkim').map((d) => {
      const dom = tag(d, 'domain'), sel = tag(d, 'selector'), ok = tag(d, 'result') === 'pass';
      const bits = keys[`${sel}._domainkey.${norm(dom)}`] ?? 0;
      return { ok, bits, r: ok && aln(hf, dom, 'r'), s: ok && aln(hf, dom, 's') };
    });
    const dR = dk.some((d) => d.r), dS = dk.some((d) => d.s);
    const d2048 = dk.some((d) => d.r && d.bits >= 2048), weak1024 = dk.some((d) => d.r && d.bits > 0 && d.bits < 2048);
    return { ip, cnt, sR, dR, passR: sR || dR, passS: sS || dS, pass2026: (sR || d2048) && !weak1024, weak1024, naiveBug };
  });
  const tot = rows.reduce((s, r) => s + r.cnt, 0), sum = (f) => rows.filter(f).reduce((s, r) => s + r.cnt, 0);
  return {
    tot, rel: sum((r) => r.passR), relPct: r2((sum((r) => r.passR) / tot) * 100),
    str: sum((r) => r.passS), strPct: r2((sum((r) => r.passS) / tot) * 100),
    b26: sum((r) => r.pass2026), b26Pct: r2((sum((r) => r.pass2026) / tot) * 100), rows,
  };
}

export function auditSpf(dom, dns, seen = new Set()) {
  const k = norm(dom), txt = dns[k];
  if (!txt) return { lookups: 0, voids: 1, ptr: 0, ips: 0, trace: [`${k}:VOID`] };
  if (seen.has(k)) return { lookups: 0, voids: 0, ptr: 0, ips: 0, trace: [`${k}:LOOP`] };
  seen.add(k);
  let lookups = 0, voids = 0, ptr = 0, ips = 0; const trace = [];
  for (const raw of txt.split(/\s+/).slice(1)) {
    const t = raw.replace(/^[+\-~?]/, '');
    if (/^(ip4|ip6):/i.test(t)) { ips += 1; continue; }
    if (/^(all|exp=)/i.test(t)) continue;
    if (/^(include:|redirect=)/i.test(t)) {
      const sub = auditSpf(t.split(/[:=]/)[1], dns, new Set(seen));
      lookups += 1 + sub.lookups; voids += sub.voids; ptr += sub.ptr; ips += sub.ips;
      trace.push(`${t}(+${1 + sub.lookups})`);
    } else if (/^(a|mx|ptr|exists)\b/i.test(t)) {
      lookups += 1; if (/^ptr\b/i.test(t)) ptr += 1; trace.push(`${t}(+1)`);
    }
  }
  return { dom: k, lookups, voids, ptr, ips, status: lookups > 10 || voids > 2 ? 'PERMERROR' : 'PASS', trace };
}

const RUA = `<feedback><policy_published><domain>acme.co.uk</domain><adkim>r</adkim><aspf>r</aspf></policy_published>
<record><row><source_ip>209.85.220.41</source_ip><count>12400</count></row><identifiers><header_from>acme.co.uk</header_from></identifiers><auth_results><spf><domain>acme.co.uk</domain><result>pass</result></spf><dkim><domain>acme.co.uk</domain><selector>g2048</selector><result>pass</result></dkim></auth_results></record>
<record><row><source_ip>149.72.18.90</source_ip><count>4800</count></row><identifiers><header_from>acme.co.uk</header_from></identifiers><auth_results><spf><domain>em42.sendgrid.net</domain><result>pass</result></spf><dkim><domain>mail.acme.co.uk</domain><selector>s1</selector><result>pass</result></dkim></auth_results></record>
<record><row><source_ip>198.51.100.77</source_ip><count>950</count></row><identifiers><header_from>acme.co.uk</header_from></identifiers><auth_results><spf><domain>srs.partner-relay.org</domain><result>pass</result></spf><dkim><domain>acme.co.uk</domain><selector>g2048</selector><result>pass</result></dkim></auth_results></record>
<record><row><source_ip>198.51.100.88</source_ip><count>620</count></row><identifiers><header_from>acme.co.uk</header_from></identifiers><auth_results><spf><domain>srs.partner-relay.org</domain><result>pass</result></spf></auth_results></record>
<record><row><source_ip>54.240.14.22</source_ip><count>1850</count></row><identifiers><header_from>acme.co.uk</header_from></identifiers><auth_results><spf><domain>legacy-crm.example</domain><result>pass</result></spf><dkim><domain>acme.co.uk</domain><selector>crm1024</selector><result>pass</result></dkim></auth_results></record>
<record><row><source_ip>185.220.101.47</source_ip><count>380</count></row><identifiers><header_from>acme.co.uk</header_from></identifiers><auth_results><spf><domain>evil.co.uk</domain><result>pass</result></spf></auth_results></record></feedback>`;
const KEYS = { 'g2048._domainkey.acme.co.uk': 2048, 's1._domainkey.mail.acme.co.uk': 2048, 'crm1024._domainkey.acme.co.uk': 1024 };
const DNS = {
  'acme.co.uk': 'v=spf1 a mx include:_spf.google.com include:_spf.salesforce.com include:spf.protection.outlook.com include:mail.zendesk.com include:spf.hubspot.net ip4:203.0.113.10 -all',
  'acme.co.uk.fixed': 'v=spf1 include:_spf.google.com include:_spf.salesforce.com include:spf.protection.outlook.com ip4:203.0.113.10 -all',
  '_spf.google.com': 'v=spf1 include:_netblocks.google.com include:_netblocks2.google.com ~all',
  '_netblocks.google.com': 'v=spf1 ip4:35.190.247.0/24 ~all', '_netblocks2.google.com': 'v=spf1 ip6:2001:4860:4000::/36 ~all',
  '_spf.salesforce.com': 'v=spf1 include:_spf1.salesforce.com include:_spf2.salesforce.com include:_spf3.salesforce.com ~all',
  '_spf1.salesforce.com': 'v=spf1 ip4:13.108.0.0/14 ~all', '_spf2.salesforce.com': 'v=spf1 ip4:96.43.144.0/20 ~all', '_spf3.salesforce.com': 'v=spf1 ip4:136.146.0.0/15 ~all',
  'spf.protection.outlook.com': 'v=spf1 include:spfa.protection.outlook.com ip4:40.92.0.0/15 -all', 'spfa.protection.outlook.com': 'v=spf1 ip4:52.100.0.0/14 -all',
  'mail.zendesk.com': 'v=spf1 include:mail1.zendesk.com ~all', 'mail1.zendesk.com': 'v=spf1 ip4:192.161.144.0/20 ~all',
  'spf.hubspot.net': 'v=spf1 include:spf1.hubspot.net ~all', 'spf1.hubspot.net': 'v=spf1 ip4:143.244.80.0/20 ~all',
};
console.log('RUA:', JSON.stringify(auditRua(RUA, KEYS)));
console.log('SPF_BEFORE:', auditSpf('acme.co.uk', DNS));
console.log('SPF_AFTER:', auditSpf('acme.co.uk.fixed', DNS));
```

## 4. Verified 2026 DMARC Alignment, DKIM-2048 & SPF Lookup Tie-Out

**DMARC RUA Stream Matrix (`acme.co.uk`, `21,000` Messages):**

| Source IP (Stream) | Volume | SPF (`r`) | DKIM (`r`) | Relaxed (`r/r`) | Strict (`s/s`) | 2026 Bulk (`2048b`) | Audit Finding |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `209.85.220.41` (Workspace) | `12,400` | Pass | Pass (`2048b`) | **Pass** | **Pass** | **Pass** | Ready for `p=reject` |
| `149.72.18.90` (SendGrid sub) | `4,800` | Fail | Pass (`2048b`) | **Pass** | **FAIL** | **Pass** | `adkim=s` drops `4,800` msgs |
| `198.51.100.77` (SRS + DKIM) | `950` | Fail (`SRS`) | Pass (`2048b`) | **Pass** | **Pass** | **Pass** | Saved solely by DKIM-2048 |
| `198.51.100.88` (SRS no DKIM) | `620` | Fail (`SRS`) | None | **FAIL** | **FAIL** | **FAIL** | `p=reject` drops `620` forwards |
| `54.240.14.22` (Legacy CRM) | `1,850` | Fail | Pass (`1024b`) | **Pass** | **Pass** | **FAIL** | Weak `1024-bit` key (`crm1024`) |
| `185.220.101.47` (`evil.co.uk`) | `380` | **Fail (PSL)** | None | **FAIL** | **FAIL** | **FAIL** | `slice(-2)` bug caught (`naiveBug`) |
| **Total Pass Rate** | **`21,000`** | — | — | **`20,000` (`95.24%`)** | **`15,200` (`72.38%`)** | **`18,150` (`86.43%`)** | Sign SRS + rotate `1024b` |

- **SPF 10-Lookup Audit:** `acme.co.uk` hits **`15/10` DNS lookups (`PERMERROR`)** (`a` `+1`, `mx` `+1`, Google `+3`, Salesforce `+4`, M365 `+2`, Zendesk `+2`, HubSpot `+2`; `10` static `ip4`/`ip6` prefixes cost `0`). Removing redundant `a`/`mx` and moving Zendesk + HubSpot to DKIM-only drops `acme.co.uk.fixed` to **`9/10` lookups (`PASS`)**, `0` voids, and `8` CIDRs—clearing Google, Yahoo, and Microsoft 2026 bulk-sender gates.

> *Disclaimer: Technical RFC 7489, RFC 7208, and email deliverability engineering reference only—not legal, compliance, or cybersecurity consulting advice. Validate live DNS TXT records, full Mozilla Public Suffix List data, and DKIM selector rotation in staging before enforcing `p=reject`.*

*Author disclosure: I maintain the zero-dependency MIT CLI [dmarc-rua-spf-cli](https://github.com/hanzili/dmarc-rua-spf-cli) and browser-local mail auditor [DMARCLens](https://dmarc.hanzilla.co) running these DMARC RUA XML, Public Suffix alignment, DKIM-2048, and RFC 7208 SPF 10-lookup checks client-side.*
