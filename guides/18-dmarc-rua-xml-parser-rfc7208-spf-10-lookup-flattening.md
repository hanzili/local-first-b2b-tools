---
title: 'Parsing Gzipped DMARC RUA XML Reports & Fixing RFC 7208 SPF 10-DNS-Lookup PermError Limits Locally'
published: true
tags: [nodejs, security, devops, email]
description: 'Engineering spec for local DMARC RUA (.xml.gz) parsing and RFC 7208 SPF auditing in Node.js/browser: relaxed vs. strict DKIM/SPF identifier alignment, disposition overrides, shadow-IT IP classification, recursive 10-DNS-lookup tree counting, and IPv4/IPv6 CIDR flattening.'
canonical_url: 'https://github.com/hanzili/local-first-b2b-tools/blob/main/guides/18-dmarc-rua-xml-parser-rfc7208-spf-10-lookup-flattening.md'
---

Flipping a domain from `p=none` to `p=reject` without auditing **DMARC RUA (RFC 7489)** aggregate XML reports routinely drops invoices and ERP alerts into spam—or silently breaks SPF for **every** sender when an extra `include:` pushes the root **SPF (RFC 7208)** record past **10 DNS lookups** (`PermError`). Because RUA attachments expose internal mail IPs, SaaS vendors, and daily send volumes, decompressing `.xml.gz` reports and auditing SPF trees locally in Node.js or the browser keeps mail-topology telemetry off third-party clouds.

## 1. Identifier Alignment (`r` vs. `s`), Overrides & Shadow-IT Triage

Passing raw SPF or DKIM does not pass DMARC. Under **RFC 7489 §3.1**, DMARC passes only when SPF or DKIM both **passes** AND **aligns** with `<header_from>`:

```text
DMARC Pass = SPF_Aligned OR DKIM_Aligned
 ├─ SPF_Aligned  = (spf.result === 'pass')  AND Align(header_from, spf.domain, aspf)
 ├─ DKIM_Aligned = ∃ dkim: (result === 'pass') AND Align(header_from, dkim.domain, adkim)
 └─ Align(H, A, mode):
      ├─ Relaxed ('r', default): OrgDomain(H) === OrgDomain(A)   [mail.acme.example ≡ acme.example]
      └─ Strict  ('s'):          H === A                         [exact FQDN match required]
```

Three signals inside `<record>` govern `p=reject` readiness:
1. **Relaxed vs. Strict cliff:** Transactional ESPs (SendGrid, SES) sign DKIM or bounce `Return-Path` on subdomains (`mail.acme.example`). Flipping `adkim=s; aspf=s` blindly drops those streams immediately.
2. **Disposition Overrides (`<policy_evaluated><reason><type>`):** Receivers log `forwarded`, `mailing_list`, or `local_policy` when forwarding rewrites the envelope (breaking SPF) or alters body hashes (breaking DKIM) and overrides policy.
3. **Shadow-IT vs. Spoofing:** Unaligned traffic from internal subnets or legacy ERP relays (`203.0.113.42` / `legacy-erp.local`) is **Shadow-IT** to onboard via DKIM before enforcement; unauthenticated traffic from Tor/bulletproof ASNs (`185.220.101.47`) is **spoofing** to block via `p=reject`.

## 2. RFC 7208 SPF 10-DNS-Lookup Tree & CIDR Flattening Strategy

**RFC 7208 §4.6.4** caps recursive evaluation at **10 DNS-querying mechanisms** (`include`, `a`, `mx`, `ptr`, `exists`, `redirect`) and **2 void lookups** (`NXDOMAIN`/empty)—exceeding either triggers **`PermError`**. Static `ip4:`, `ip6:`, and `all` cost **`0` lookups**; `ptr` is **deprecated (§5.5)**. Known transitive costs add up fast: Salesforce = `4`, Google Workspace = `3`, Microsoft 365 / HubSpot / Mailchimp = `2`, SendGrid / SES = `1`.

- **Strategy A — DKIM / Subdomain Offload (Preferred First):** ESPs like Mailchimp (`mcsv.net` Return-Path never aligns SPF), HubSpot, and SendGrid pass DMARC via aligned DKIM CNAMEs. Dropping their root `include:`s cuts lookups from `14` to `7/10` with zero IP-drift risk.
- **Strategy B — Automated CIDR Flattening:** Recursively expand mechanisms into deduplicated `ip4:`/`ip6:` CIDRs (`0/10` runtime lookups), split TXT strings at **`<= 255` octets** per quoted segment (**RFC 7208 §3.3**), and re-resolve on a TTL-aware cron (15–60 min) to track ESP netblock rotation.

## 3. Runnable Node.js `.xml.gz` RUA Parser & Recursive SPF Flattener

```javascript
// node --input-type=module
import zlib from 'node:zlib';

const all = (x, t) => [...x.matchAll(new RegExp(`<${t}\\b[^>]*>([\\s\\S]*?)</${t}>`, 'gi'))].map((m) => m[1].trim());
const one = (x, t) => all(x, t)[0] ?? '';
// Simplified 2-label OrgDomain; production code should apply the Mozilla Public Suffix List (PSL)
const org = (d) => d.toLowerCase().replace(/\.$/, '').split('.').slice(-2).join('.');
const aln = (h, a, m = 'r') => (m === 's' ? h.toLowerCase() === a.toLowerCase() : org(h) === org(a));

export function parseRuaGz(buf) {
  const xml = zlib.gunzipSync(buf).toString('utf8'), pub = one(xml, 'policy_published');
  const ad = one(pub, 'adkim') || 'r', as = one(pub, 'aspf') || 'r';
  const rows = all(xml, 'record').map((r) => {
    const ip = one(r, 'source_ip'), cnt = Number(one(r, 'count') || 0), hf = one(r, 'header_from');
    const ovr = one(one(one(r, 'policy_evaluated'), 'reason'), 'type') || 'none';
    const auth = one(r, 'auth_results'), spf = one(auth, 'spf'), dkims = all(auth, 'dkim');
    const spfOk = one(spf, 'result') === 'pass', spfD = one(spf, 'domain');
    const spfA = spfOk && aln(hf, spfD, as);
    const dkimA = dkims.some((b) => one(b, 'result') === 'pass' && aln(hf, one(b, 'domain'), ad));
    const strict = (spfOk && aln(hf, spfD, 's')) || dkims.some((b) => one(b, 'result') === 'pass' && aln(hf, one(b, 'domain'), 's'));
    return { ip, cnt, ovr, spfA, dkimA, pass: spfA || dkimA, strict };
  });
  const tot = rows.reduce((s, r) => s + r.cnt, 0);
  const pct = (fn) => Number(((rows.filter(fn).reduce((s, r) => s + r.cnt, 0) / tot) * 100).toFixed(2));
  return { tot, passPct: pct((r) => r.pass), strictPct: pct((r) => r.strict), spfPct: pct((r) => r.spfA), dkimPct: pct((r) => r.dkimA), rows };
}

export function auditSpf(dom, zone) {
  let lookups = 0, voids = 0;
  const cidrs = new Set(), notes = [], seen = new Set();
  (function walk(d, depth = 0) {
    if (seen.has(d) || depth > 10) return; seen.add(d);
    if (!zone[d]) { voids++; return; }
    for (const tok of zone[d].split(/\s+/).slice(1)) {
      const c = tok.replace(/^[+\-~?]/, '');
      if (c.startsWith('ip4:') || c.startsWith('ip6:')) cidrs.add(c);
      else if (/^(include|redirect)[:=]/.test(c)) { lookups++; walk(c.split(/[:=]/)[1], depth + 1); }
      else if (/^(a|mx|ptr|exists)(:|\/|$)/.test(c)) {
        lookups++; if (c.startsWith('ptr')) notes.push('DEPRECATED_PTR');
        if (c === 'mx' && zone[`MX:${d}`]) zone[`MX:${d}`].forEach((ip) => cidrs.add(ip));
      }
    }
  })(dom);
  const flat = `v=spf1 ${[...cidrs].join(' ')} ~all`;
  return { lookups, voids, status: lookups > 10 || voids > 2 ? 'PERMERROR' : 'PASS', notes, cidrs: cidrs.size, chars: flat.length, chunks: Math.ceil(flat.length / 255) };
}

const xml = `<feedback>
  <policy_published><domain>acme.example</domain><adkim>r</adkim><aspf>r</aspf><p>none</p></policy_published>
  <record><row><source_ip>209.85.220.41</source_ip><count>4280</count><policy_evaluated><disposition>none</disposition></policy_evaluated></row><identifiers><header_from>acme.example</header_from></identifiers><auth_results><dkim><domain>acme.example</domain><result>pass</result></dkim><spf><domain>acme.example</domain><result>pass</result></spf></auth_results></record>
  <record><row><source_ip>167.89.104.22</source_ip><count>3150</count><policy_evaluated><disposition>none</disposition></policy_evaluated></row><identifiers><header_from>acme.example</header_from></identifiers><auth_results><dkim><domain>mail.acme.example</domain><result>pass</result></dkim><spf><domain>em412.acme.example</domain><result>pass</result></spf></auth_results></record>
  <record><row><source_ip>198.2.132.19</source_ip><count>680</count><policy_evaluated><disposition>none</disposition></policy_evaluated></row><identifiers><header_from>acme.example</header_from></identifiers><auth_results><dkim><domain>acme.example</domain><result>pass</result></dkim><spf><domain>mcsv.net</domain><result>pass</result></spf></auth_results></record>
  <record><row><source_ip>54.174.60.88</source_ip><count>210</count><policy_evaluated><disposition>none</disposition><reason><type>forwarded</type></reason></policy_evaluated></row><identifiers><header_from>acme.example</header_from></identifiers><auth_results><dkim><domain>acme.example</domain><result>fail</result></dkim><spf><domain>bf01.hubspotemail.net</domain><result>pass</result></spf></auth_results></record>
  <record><row><source_ip>203.0.113.42</source_ip><count>120</count><policy_evaluated><disposition>none</disposition></policy_evaluated></row><identifiers><header_from>acme.example</header_from></identifiers><auth_results><dkim><domain>legacy-erp.local</domain><result>none</result></dkim><spf><domain>legacy-erp.local</domain><result>softfail</result></spf></auth_results></record>
  <record><row><source_ip>185.220.101.47</source_ip><count>230</count><policy_evaluated><disposition>none</disposition></policy_evaluated></row><identifiers><header_from>acme.example</header_from></identifiers><auth_results><spf><domain>acme.example</domain><result>fail</result></spf></auth_results></record>
</feedback>`;

const gz = zlib.gzipSync(Buffer.from(xml));
console.log('RUA bytes:', gz.length, parseRuaGz(gz));
const zone = {
  'acme.example': 'v=spf1 mx include:_spf.google.com include:_spf.salesforce.com include:spf.hubspotemail.net include:servers.mcsv.net include:sendgrid.net ptr ~all',
  'MX:acme.example': ['ip4:209.85.220.0/24'],
  '_spf.google.com': 'v=spf1 include:_netblocks.google.com include:_netblocks2.google.com ~all',
  '_netblocks.google.com': 'v=spf1 ip4:35.190.247.0/24 ip4:64.233.160.0/19 ~all',
  '_netblocks2.google.com': 'v=spf1 ip6:2001:4860:4000::/36 ip6:2404:6800:4000::/36 ~all',
  '_spf.salesforce.com': 'v=spf1 include:_spf1.sf.example include:_spf2.sf.example include:_spf3.sf.example ~all',
  '_spf1.sf.example': 'v=spf1 ip4:13.108.0.0/14 ~all', '_spf2.sf.example': 'v=spf1 ip4:136.146.0.0/15 ~all', '_spf3.sf.example': 'v=spf1 ip4:182.50.76.0/22 ~all',
  'spf.hubspotemail.net': 'v=spf1 include:spf1.hubspotemail.net ~all', 'spf1.hubspotemail.net': 'v=spf1 ip4:54.174.52.0/24 ip4:54.174.60.0/23 ~all',
  'servers.mcsv.net': 'v=spf1 include:spf1.mcsv.net ~all', 'spf1.mcsv.net': 'v=spf1 ip4:198.2.128.0/18 ip4:205.201.128.0/20 ~all',
  'sendgrid.net': 'v=spf1 ip4:167.89.0.0/17 ip4:149.72.0.0/16 ~all',
};
console.log('Root SPF:', auditSpf('acme.example', zone));
console.log('Offloaded:', auditSpf('acme.example', { ...zone, 'acme.example': 'v=spf1 include:_spf.google.com include:_spf.salesforce.com ~all' }));
```

## 4. Verified Worked RUA Report (`8,670` Messages) & SPF Remediation Table

Decompressing the **`429`-byte** `.xml.gz` payload evaluates **`8,670`** messages (`93.54%` Relaxed DMARC Pass, `85.70%` SPF Aligned, `93.54%` DKIM Aligned; Strict mode drops pass rate to **`57.21%`** because SendGrid signs on a subdomain):

| Source IP | Attribution | Vol. | SPF (`r`) | DKIM (`r`) | DMARC (`r`/`s`) | Action / Override |
| :--- | :--- | ---: | :---: | :---: | :---: | :--- |
| `209.85.220.41` | Google Workspace | `4,280` | Pass | Pass | **Pass / Pass** | Compliant corporate mail |
| `167.89.104.22` | SendGrid (Subdomain) | `3,150` | Pass | Pass | **Pass / FAIL** | Subdomain `mail.acme.example` fails `s` |
| `198.2.132.19` | Mailchimp | `680` | Fail | Pass | **Pass / Pass** | `mcsv.net` fails SPF; DKIM passes |
| `54.174.60.88` | HubSpot (Forwarded) | `210` | Fail | Fail | **Fail / Fail** | `<reason>forwarded</reason>` override |
| `203.0.113.42` | **Shadow-IT ERP** | `120` | Fail | Fail | **Fail / Fail** | Onboard DKIM before `p=reject` |
| `185.220.101.47` | **Spoof Risk** | `230` | Fail | Fail | **Fail / Fail** | Unauthenticated spoof; block via `p=reject` |

| SPF Configuration (`acme.example`) | DNS Lookups | Status | Hygiene / Ops Note | Flattened CIDRs | TXT Length / Chunks |
| :--- | :---: | :---: | :--- | :---: | :---: |
| **Original Root SPF** | **`14 / 10`** | **`PERMERROR`** | Flags `DEPRECATED_PTR` | `14` (`12` IPv4 + `2` IPv6) | `289` chars (**`2` chunks**) |
| **Offloaded (DKIM/Subdomain)** | **`7 / 10`** | **`PASS`** | Zero IP-drift maintenance | `7` (`5` IPv4 + `2` IPv6) | `155` chars (`1` chunk) |
| **Fully Flattened (Automated)** | **`0 / 10`** | **`PASS`** | Requires TTL refresh cron | `14` (`12` IPv4 + `2` IPv6) | `289` chars (`2` chunks) |

> *Disclaimer: Technical email-authentication and DNS engineering reference only—not information-security, compliance, or legal advice. Always phase DMARC enforcement (`p=quarantine; pct=10` → `100` → `p=reject`), validate Public Suffix List boundaries, and monitor automated SPF flattening TTLs before modifying production DNS zones.*

*Author disclosure: I maintain the zero-dependency MIT CLI [dmarc-rua-spf-cli](https://github.com/hanzili/dmarc-rua-spf-cli) and browser-local DMARC RUA & SPF analyzer [DMARCLens](https://dmarc.hanzilla.co) running these `.xml.gz` alignment audits, `p=reject` readiness scores, and RFC 7208 SPF lookup checks client-side.*
