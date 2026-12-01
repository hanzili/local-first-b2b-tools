#!/usr/bin/env python3
"""
Deterministic, zero-dependency static-site generator for local-first-b2b-tools.

Reads:
  - data/catalog.json (74 zero-upload browser utilities + 74 MIT CLIs across 6 domains)
  - guides/01-*.md .. guides/66-*.md (66 penny-verified technical guides)

Writes:
  - docs/.nojekyll
  - docs/assets/style.css
  - docs/index.html
  - docs/guides/<slug>/index.html (66 pages)
  - docs/sitemap.xml (67 unique URLs)
  - docs/llms.txt
  - docs/robots.txt
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data" / "catalog.json"
GUIDES_DIR = ROOT / "guides"
DOCS_DIR = ROOT / "docs"

SITE_URL = "https://hanzili.github.io/local-first-b2b-tools/"
HUB_URL = "https://tools.hanzilla.co"
REPO_URL = "https://github.com/hanzili/local-first-b2b-tools"
BUILD_DATE = dt.date.today().isoformat()


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    s = re.sub(r"[\s_-]+", "-", s)
    return s or "section"


def trim_length(text: str, max_len: int) -> str:
    """Trim cleanly on a word boundary to strictly <= max_len chars."""
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= max_len:
        return clean
    cut = clean[: max_len - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    cut = cut.rstrip(" ,;:-—–(")
    return cut + "…"


def make_guide_meta_title(raw_title: str) -> str:
    """Create a descriptive <title> strictly <= 65 characters."""
    clean = re.sub(r"\s+", " ", raw_title).strip()
    suffix = " | Hanzilla"
    if len(clean) + len(suffix) <= 65:
        return clean + suffix
    if len(clean) <= 65:
        return clean
    if ":" in clean:
        head = clean.split(":", 1)[0].strip()
        if 24 <= len(head) <= 65:
            if len(head) + len(suffix) <= 65:
                return head + suffix
            return head
    return trim_length(clean, 65)


def parse_frontmatter(raw: str) -> tuple[dict, str]:
    """Parse simple YAML frontmatter without external dependencies."""
    if not raw.startswith("---"):
        return {}, raw
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}, raw
    fm_block, body = parts[1], parts[2].lstrip("\r\n")
    meta: dict = {}
    for line in fm_block.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            items = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
            meta[k] = items
        elif (v.startswith("'") and v.endswith("'")) or (v.startswith('"') and v.endswith('"')):
            meta[k] = v[1:-1]
        elif v.lower() in ("true", "false"):
            meta[k] = v.lower() == "true"
        else:
            meta[k] = v
    return meta, body


LATEX_SYMBOLS: list[tuple[str, str]] = [
    (r"\Longrightarrow", "⟹"),
    (r"\implies", "⇒"),
    (r"\qquad", "&emsp;&emsp;"),
    (r"\quad", "&emsp;"),
    (r"\notin", "∉"),
    (r"\exists", "∃"),
    (r"\equiv", "≡"),
    (r"\times", "×"),
    (r"\cdot", "·"),
    (r"\Delta", "Δ"),
    (r"\alpha", "α"),
    (r"\gamma", "γ"),
    (r"\beta", "β"),
    (r"\dots", "…"),
    (r"\land", "∧"),
    (r"\lor", "∨"),
    (r"\neg", "¬"),
    (r"\tau", "τ"),
    (r"\phi", "φ"),
    (r"\cap", "∩"),
    (r"\le", "≤"),
    (r"\ge", "≥"),
    (r"\pm", "±"),
    (r"\in", "∈"),
    (r"\mu", "μ"),
    (r"\parallel", "∥"),
    (r"\lceil", "⌈"),
    (r"\rceil", "⌉"),
    (r"\bmod", ' <span class="math-fn">mod</span> '),
    (r"\sum", '<span class="math-op">∑</span>'),
    (r"\min", '<span class="math-fn">min</span>'),
    (r"\max", '<span class="math-fn">max</span>'),
    (r"\log", '<span class="math-fn">log</span>'),
    (r"\;", "&thinsp;"),
    (r"\,", "&thinsp;"),
    (r"\!", ""),
    (r"\%", "%"),
    (r"\$", "$"),
    (r"\_", "_"),
    (r"\{", "{"),
    (r"\}", "}"),
]

MATHBB_MAP = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ"}
MATHCAL_MAP = {"Q": "𝒬", "A": "𝒜", "C": "𝒞", "S": "𝒮", "T": "𝒯", "M": "ℳ", "P": "𝒫"}


def convert_latex_to_html(expr: str) -> str:
    """Convert LaTeX math (display or inline) to clean semantic HTML."""
    s = expr.strip()

    def parse_braced(src: str, pos: int) -> tuple[str, int]:
        if pos >= len(src) or src[pos] != "{":
            return "", pos
        depth = 0
        start = pos + 1
        i = pos
        while i < len(src):
            ch = src[i]
            if ch == "\\" and i + 1 < len(src):
                i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return src[start:i], i + 1
            i += 1
        return src[start:], len(src)

    def convert(src: str) -> str:
        out: list[str] = []
        i = 0
        n = len(src)
        while i < n:
            if src.startswith(r"\begin{cases}", i):
                end_marker = r"\end{cases}"
                end_idx = src.find(end_marker, i + len(r"\begin{cases}"))
                if end_idx != -1:
                    inner = src[i + len(r"\begin{cases}") : end_idx].strip()
                    rows = [r.strip() for r in inner.split(r"\\") if r.strip()]
                    row_html = []
                    for r in rows:
                        cols = [c.strip() for c in r.split("&")]
                        if len(cols) >= 2:
                            row_html.append(
                                f'<span class="math-case-row"><span>{convert(cols[0])}</span>'
                                f'<span class="math-case-cond">{convert(cols[1])}</span></span>'
                            )
                        else:
                            row_html.append(f'<span class="math-case-row"><span>{convert(r)}</span></span>')
                    out.append(
                        '<span class="math-cases"><span class="math-brace">{</span>'
                        f'<span class="math-cases-body">{"".join(row_html)}</span></span>'
                    )
                    i = end_idx + len(end_marker)
                    continue

            if src.startswith(r"\underbrace{", i):
                top, j = parse_braced(src, i + len(r"\underbrace"))
                sub_html = ""
                if j < n and src[j] == "_":
                    if j + 1 < n and src[j + 1] == "{":
                        sub, k = parse_braced(src, j + 1)
                        sub_html = convert(sub)
                        j = k
                    elif j + 1 < n:
                        sub_html = html.escape(src[j + 1])
                        j += 2
                out.append(
                    f'<span class="math-underbrace">'
                    f'<span class="math-ub-top">{convert(top)}</span>'
                    f'<span class="math-ub-label">{sub_html}</span>'
                    f"</span>"
                )
                i = j
                continue

            if src.startswith(r"\frac{", i):
                num, j = parse_braced(src, i + 5)
                den, k = parse_braced(src, j)
                out.append(
                    f'<span class="math-frac">'
                    f'<span class="math-num">{convert(num)}</span>'
                    f'<span class="math-den">{convert(den)}</span>'
                    f"</span>"
                )
                i = k
                continue

            if src.startswith(r"\pmod", i):
                j = i + 5
                while j < n and src[j] == " ":
                    j += 1
                if j < n and src[j] == "{":
                    modv, k = parse_braced(src, j)
                    out.append(f' <span class="math-fn">(mod {convert(modv)})</span>')
                    i = k
                    continue
                elif j < n:
                    out.append(f' <span class="math-fn">(mod {html.escape(src[j])})</span>')
                    i = j + 1
                    continue

            if src.startswith(r"\text{", i):
                inner, j = parse_braced(src, i + 5)
                out.append(f'<span class="math-text">{convert(inner)}</span>')
                i = j
                continue

            if src.startswith(r"\texttt{", i):
                inner, j = parse_braced(src, i + 7)
                out.append(f'<code class="math-tt">{html.escape(inner)}</code>')
                i = j
                continue

            if src.startswith(r"\mathbf{", i):
                inner, j = parse_braced(src, i + 7)
                out.append(f"<strong>{convert(inner)}</strong>")
                i = j
                continue

            if src.startswith(r"\mathbb{", i):
                inner, j = parse_braced(src, i + 7)
                mapped = "".join(MATHBB_MAP.get(ch, ch) for ch in inner)
                out.append(f'<span class="math-bb">{html.escape(mapped)}</span>')
                i = j
                continue

            if src.startswith(r"\mathcal{", i):
                inner, j = parse_braced(src, i + 8)
                mapped = "".join(MATHCAL_MAP.get(ch, ch) for ch in inner)
                out.append(f'<span class="math-cal">{html.escape(mapped)}</span>')
                i = j
                continue

            if src.startswith(r"\overline{", i):
                inner, j = parse_braced(src, i + 9)
                out.append(f'<span class="math-over">{convert(inner)}</span>')
                i = j
                continue

            if src.startswith(r"\bar{", i):
                inner, j = parse_braced(src, i + 4)
                out.append(f'<span class="math-over">{convert(inner)}</span>')
                i = j
                continue

            # Delimiter size modifiers: \left, \right, \Big, \big
            delim_matched = False
            for prefix in (r"\left", r"\right", r"\Big", r"\big"):
                if src.startswith(prefix, i):
                    j = i + len(prefix)
                    if j < n:
                        for dcmd, dchar in ((r"\{", "{"), (r"\}", "}"), (r"\lceil", "⌈"), (r"\rceil", "⌉"), (r"\lfloor", "⌊"), (r"\rfloor", "⌋")):
                            if src.startswith(dcmd, j):
                                out.append(f'<span class="math-paren">{dchar}</span>')
                                i = j + len(dcmd)
                                delim_matched = True
                                break
                        if delim_matched:
                            break
                        if src[j] in "()[]|.":
                            if src[j] != ".":
                                out.append(f'<span class="math-paren">{html.escape(src[j])}</span>')
                            i = j + 1
                            delim_matched = True
                            break
            if delim_matched:
                continue

            # Symbol lookup (require word boundary after alphabetic commands)
            sym_matched = False
            for cmd, repl in LATEX_SYMBOLS:
                if src.startswith(cmd, i):
                    end_pos = i + len(cmd)
                    if cmd[-1].isalpha() and end_pos < n and src[end_pos].isalpha():
                        continue
                    out.append(repl)
                    i = end_pos
                    sym_matched = True
                    break
            if sym_matched:
                continue

            if src[i] == "_":
                if i + 1 < n and src[i + 1] == "{":
                    sub, j = parse_braced(src, i + 1)
                    out.append(f"<sub>{convert(sub)}</sub>")
                    i = j
                    continue
                elif i + 1 < n:
                    out.append(f"<sub>{html.escape(src[i + 1])}</sub>")
                    i += 2
                    continue

            if src[i] == "^":
                if i + 1 < n and src[i + 1] == "{":
                    sup, j = parse_braced(src, i + 1)
                    out.append(f"<sup>{convert(sup)}</sup>")
                    i = j
                    continue
                elif i + 1 < n:
                    out.append(f"<sup>{html.escape(src[i + 1])}</sup>")
                    i += 2
                    continue

            out.append(html.escape(src[i]))
            i += 1
        return "".join(out)

    return convert(s)


def render_math_expr(expr: str) -> str:
    """Render display math block."""
    rendered = convert_latex_to_html(expr)
    plain_label = re.sub(
        r'<span class="math-num">(.*?)</span><span class="math-den">(.*?)</span>',
        r"(\1) / (\2)",
        rendered,
    )
    plain_label = re.sub(r"<[^>]+>", "", plain_label).replace("&emsp;", "; ").replace("&thinsp;", " ").strip()
    return f'<div class="math-block" role="math" aria-label="{html.escape(plain_label, quote=True)}">{rendered}</div>'


def is_inline_math(content: str) -> bool:
    """Heuristically confirm $...$ is genuine inline LaTeX math, not two prose currency amounts."""
    s = content.strip()
    if not s or len(s) > 220:
        return False
    # Currency like "$2,000 ... $1,000" starts with digit and has prose words
    if re.match(r"^\d[\d,.]*\s+[a-zA-Z]", s):
        return False
    if "\\" in s or "_" in s or "^" in s:
        return True
    # Short symbolic formulas like [d_0, d_1] or P_k / A_k > 0.25 or k = 1
    if re.match(r"^[A-Za-z0-9()\[\],.\s+\-*/=<>|]+$", s) and any(op in s for op in ("=", "<", ">", "/")):
        return True
    # Single-letter math variables ($L$, $D$, $x$) or short symbolic intervals/calls ($[S, E]$, $F(L)$, $a, b$)
    if re.match(r"^[A-Za-z]$", s):
        return True
    if re.match(r"^[A-Za-z()\[\],\s]{2,12}$", s) and any(ch in s for ch in (",", "(", "[")):
        return True
    return False


def render_inline(text: str) -> str:
    """Render inline Markdown: code spans, links, inline LaTeX math, bold+italic, bold, italic."""
    placeholders: list[str] = []

    def stash(html_snippet: str) -> str:
        idx = len(placeholders)
        placeholders.append(html_snippet)
        return f"\x00PH{idx}\x00"

    # 1. Extract inline code spans first so contents are never further parsed
    def repl_code(m: re.Match) -> str:
        return stash(f"<code>{html.escape(m.group(1))}</code>")

    text = re.sub(r"`([^`]+)`", repl_code, text)

    # 2. Extract Markdown links [label](href)
    def repl_link(m: re.Match) -> str:
        label_raw = m.group(1)
        href_raw = m.group(2).strip()
        label_html = format_emphasis(html.escape(label_raw))
        href_esc = html.escape(href_raw, quote=True)
        is_ext = href_raw.startswith("http://") or href_raw.startswith("https://")
        attrs = ' target="_blank" rel="noopener noreferrer"' if is_ext else ""
        return stash(f'<a href="{href_esc}"{attrs}>{label_html}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", repl_link, text)

    # 3. Extract genuine inline LaTeX math $...$ (allowing escaped \$ inside)
    def repl_inline_math(m: re.Match) -> str:
        inner = m.group(1)
        if not is_inline_math(inner):
            return m.group(0)
        return stash(f'<span class="math-inline">{convert_latex_to_html(inner)}</span>')

    text = re.sub(r"(?<!\\)(?<!\$)\$(?!\$)((?:\\\$|[^$\n])+?)(?<!\\)\$(?!\$)", repl_inline_math, text)

    # 4. Escape remaining HTML and apply bold/italic
    escaped = html.escape(text)
    escaped = format_emphasis(escaped)

    # 5. Restore stashed placeholders (recursively in case code was inside link)
    for _ in range(4):
        if "\x00PH" not in escaped:
            break
        escaped = re.sub(
            r"\x00PH(\d+)\x00",
            lambda m: placeholders[int(m.group(1))],
            escaped,
        )
    return escaped


def format_emphasis(escaped: str) -> str:
    escaped = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", escaped)
    return escaped


def split_table_row(line: str) -> list[str]:
    """Split a GFM table row while preserving pipes inside backticks."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells: list[str] = []
    buf: list[str] = []
    in_code = False
    for ch in s:
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
        elif ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf).strip())
    return cells


def is_table_separator(line: str) -> bool:
    s = line.strip()
    if "|" not in s:
        return False
    cells = split_table_row(s)
    if not cells:
        return False
    return all(bool(re.match(r"^:?-{2,}:?$", c)) for c in cells)


def parse_table_alignments(sep_line: str) -> list[str]:
    aligns: list[str] = []
    for c in split_table_row(sep_line):
        if c.startswith(":") and c.endswith(":"):
            aligns.append("center")
        elif c.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    return aligns


def markdown_to_html(md: str) -> str:
    """Convert Markdown body to clean semantic HTML5."""
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)
    used_ids: set[str] = set()

    def unique_id(text: str) -> str:
        base = slugify(text)
        cid = base
        k = 2
        while cid in used_ids:
            cid = f"{base}-{k}"
            k += 1
        used_ids.add(cid)
        return cid

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip().split()[0] if len(stripped) > 3 else ""
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            code_text = html.escape("\n".join(code_lines))
            lang_attr = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            label = f'<div class="code-lang">{html.escape(lang)}</div>' if lang else ""
            out.append(f'<div class="code-wrap">{label}<pre><code{lang_attr}>{code_text}</code></pre></div>')
            continue

        # Display math block $$...$$
        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                expr = stripped[2:-2]
                i += 1
            else:
                math_lines = [stripped[2:]]
                i += 1
                while i < n and "$$" not in lines[i]:
                    math_lines.append(lines[i])
                    i += 1
                if i < n:
                    end_part = lines[i].split("$$", 1)[0]
                    math_lines.append(end_part)
                    i += 1
                expr = "\n".join(math_lines)
            out.append(render_math_expr(expr))
            continue

        # Horizontal rule
        if re.match(r"^([-*_])\1{2,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Headings (# through ####)
        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            level = len(hm.group(1))
            tag_level = max(2, level)
            heading_raw = hm.group(2).strip()
            hid = unique_id(re.sub(r"[`*_]", "", heading_raw))
            out.append(f'<h{tag_level} id="{hid}">{render_inline(heading_raw)}</h{tag_level}>')
            i += 1
            continue

        # GFM Table
        if "|" in stripped and i + 1 < n and is_table_separator(lines[i + 1]):
            headers = split_table_row(lines[i])
            aligns = parse_table_alignments(lines[i + 1])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1

            def align_style(idx: int) -> str:
                al = aligns[idx] if idx < len(aligns) else "left"
                return f' style="text-align:{al}"' if al != "left" else ""

            thead = "".join(
                f"<th{align_style(idx)}>{render_inline(cell)}</th>"
                for idx, cell in enumerate(headers)
            )
            tbody_rows = []
            for row in rows:
                tds = "".join(
                    f"<td{align_style(idx)}>{render_inline(row[idx] if idx < len(row) else '')}</td>"
                    for idx in range(len(headers))
                )
                tbody_rows.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead>'
                f'<tbody>{"".join(tbody_rows)}</tbody></table></div>'
            )
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            inner_html = markdown_to_html("\n".join(bq_lines))
            out.append(f"<blockquote>{inner_html}</blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n:
                cur = lines[i].strip()
                um = re.match(r"^[-*]\s+(.*)$", cur)
                if um:
                    items.append(um.group(1))
                    i += 1
                elif lines[i].startswith("  ") and cur and items:
                    items[-1] += " " + cur
                    i += 1
                else:
                    break
            lis = "".join(f"<li>{render_inline(item)}</li>" for item in items)
            out.append(f"<ul>{lis}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n:
                cur = lines[i].strip()
                om = re.match(r"^\d+\.\s+(.*)$", cur)
                if om:
                    items.append(om.group(1))
                    i += 1
                elif lines[i].startswith("  ") and cur and items:
                    items[-1] += " " + cur
                    i += 1
                else:
                    break
            lis = "".join(f"<li>{render_inline(item)}</li>" for item in items)
            out.append(f"<ol>{lis}</ol>")
            continue

        # Paragraph
        para_lines: list[str] = []
        while i < n:
            cur = lines[i].strip()
            if not cur:
                break
            if (
                cur.startswith("```")
                or cur.startswith("$$")
                or cur.startswith(">")
                or re.match(r"^#{1,4}\s+", cur)
                or re.match(r"^([-*_])\1{2,}$", cur)
                or re.match(r"^[-*]\s+", cur)
                or re.match(r"^\d+\.\s+", cur)
                or ("|" in cur and i + 1 < n and is_table_separator(lines[i + 1]))
            ):
                break
            para_lines.append(cur)
            i += 1
        out.append(f"<p>{render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)


STYLE_CSS = """/* Local-First B2B Tools — High-Contrast Technical Documentation Stylesheet */
:root {
  --bg: #ffffff;
  --surface: #f8fafc;
  --surface-alt: #f1f5f9;
  --ink: #0f172a;
  --ink-soft: #1e293b;
  --muted: #475569;
  --border: #cbd5e1;
  --border-subtle: #e2e8f0;
  --accent: #0f766e;
  --accent-dark: #0d5f59;
  --accent-bg: #f0fdfa;
  --accent-border: #99f6e4;
  --code-bg: #0f172a;
  --code-ink: #f8fafc;
  --inline-code-bg: #f1f5f9;
  --inline-code-ink: #0f172a;
  --radius: 10px;
}

*, *::before, *::after {
  box-sizing: border-box;
}

html {
  -webkit-text-size-adjust: 100%;
  scroll-behavior: smooth;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 16px;
  line-height: 1.65;
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
}

a {
  color: var(--accent-dark);
  text-decoration: underline;
  text-underline-offset: 3px;
  text-decoration-thickness: 1.5px;
}

a:hover {
  color: #064e3b;
}

.site-header {
  border-bottom: 1px solid var(--border-subtle);
  background: var(--surface);
}

.header-inner, .page-wrap, .site-footer-inner {
  max-width: 1080px;
  margin: 0 auto;
  padding-left: clamp(16px, 3vw, 28px);
  padding-right: clamp(16px, 3vw, 28px);
}

.article-wrap {
  max-width: 860px;
  margin: 0 auto;
  padding: clamp(24px, 4vw, 44px) clamp(16px, 3vw, 28px) 64px;
}

.header-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 14px;
  padding-bottom: 14px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-weight: 700;
  font-size: 15px;
  color: var(--ink);
  text-decoration: none;
  letter-spacing: -0.01em;
}

.brand-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--ink);
  color: #ffffff;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  font-weight: 600;
}

.top-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 14px;
  font-weight: 500;
}

.top-nav a {
  color: var(--ink-soft);
  text-decoration: none;
}

.top-nav a:hover {
  color: var(--accent-dark);
  text-decoration: underline;
}

.page-wrap {
  padding-top: clamp(28px, 4vw, 48px);
  padding-bottom: 72px;
}

.hero {
  padding-bottom: 28px;
  border-bottom: 1px solid var(--border-subtle);
  margin-bottom: 32px;
}

.kicker {
  display: inline-block;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--accent-dark);
  background: var(--accent-bg);
  border: 1px solid var(--accent-border);
  padding: 3px 10px;
  border-radius: 999px;
  margin-bottom: 12px;
}

h1 {
  margin: 0 0 14px;
  font-size: clamp(1.75rem, 3.6vw, 2.45rem);
  line-height: 1.18;
  letter-spacing: -0.025em;
  color: var(--ink);
}

.lead {
  margin: 0 0 20px;
  font-size: 1.0625rem;
  color: var(--ink-soft);
  max-width: 78ch;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 20px;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 16px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  border: 1px solid transparent;
}

.btn-primary {
  background: var(--accent-dark);
  color: #ffffff;
}

.btn-primary:hover {
  background: #064e3b;
  color: #ffffff;
}

.btn-secondary {
  background: var(--bg);
  color: var(--ink);
  border-color: var(--border);
}

.btn-secondary:hover {
  background: var(--surface);
  color: var(--ink);
}

.stats-bar {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 12px;
  margin-top: 20px;
}

.stat-card {
  background: var(--surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius);
  padding: 12px 14px;
}

.stat-value {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 1.3rem;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: var(--muted);
  margin-top: 2px;
}

.jump-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0 0 30px;
}

.pill {
  display: inline-block;
  padding: 5px 12px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--ink-soft);
  font-size: 13.5px;
  font-weight: 500;
  text-decoration: none;
}

.pill:hover {
  background: var(--accent-bg);
  border-color: var(--accent);
  color: var(--accent-dark);
}

h2 {
  margin: 38px 0 12px;
  font-size: clamp(1.3rem, 2.4vw, 1.6rem);
  line-height: 1.28;
  letter-spacing: -0.015em;
  color: var(--ink);
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-subtle);
}

h3 {
  margin: 26px 0 10px;
  font-size: 1.125rem;
  line-height: 1.35;
  color: var(--ink);
}

.section-desc {
  margin: 0 0 14px;
  color: var(--muted);
  font-size: 15px;
}

/* Responsive Tables */
.table-wrap {
  width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  margin: 16px 0 26px;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius);
  background: var(--bg);
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14.5px;
  min-width: 560px;
}

thead th {
  background: var(--surface);
  color: var(--ink);
  font-weight: 600;
  text-align: left;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
}

tbody td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-subtle);
  vertical-align: top;
  color: var(--ink-soft);
}

tbody tr:last-child td {
  border-bottom: none;
}

tbody tr:hover td {
  background: #f8fafc;
}

.col-num {
  width: 44px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  color: var(--muted);
  font-size: 13px;
}

.col-app {
  white-space: nowrap;
  font-weight: 600;
}

.col-cli {
  white-space: nowrap;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 13px;
}

/* Guides Grid */
.guides-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
  margin-top: 16px;
}

.guide-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius);
  padding: 16px 18px;
  background: var(--bg);
  transition: border-color 0.15s ease;
}

.guide-card:hover {
  border-color: var(--accent);
}

.guide-num {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  font-weight: 700;
  color: var(--accent-dark);
  margin-bottom: 6px;
}

.guide-card h3 {
  margin: 0 0 8px;
  font-size: 1rem;
  line-height: 1.38;
}

.guide-card h3 a {
  color: var(--ink);
  text-decoration: none;
}

.guide-card h3 a:hover {
  color: var(--accent-dark);
  text-decoration: underline;
}

.guide-desc {
  margin: 0 0 12px;
  font-size: 13.75px;
  color: var(--muted);
  line-height: 1.5;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: auto;
}

.tag {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 11.5px;
  padding: 2px 7px;
  border-radius: 5px;
  background: var(--surface-alt);
  color: var(--ink-soft);
}

/* Tool CTA Banner on Guide Pages */
.tool-cta {
  margin: 20px 0 28px;
  padding: 16px 18px;
  background: var(--accent-bg);
  border: 1px solid var(--accent-border);
  border-radius: var(--radius);
}

.tool-cta-label {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--accent-dark);
  margin-bottom: 6px;
}

.tool-cta-desc {
  margin: 0 0 12px;
  font-size: 14.5px;
  color: var(--ink-soft);
}

.tool-cta-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* Article Typography */
.breadcrumbs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 13.5px;
  color: var(--muted);
  margin-bottom: 18px;
}

.breadcrumbs a {
  color: var(--accent-dark);
}

.article-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin: 12px 0 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-subtle);
  font-size: 13.5px;
  color: var(--muted);
}

.article-body p {
  margin: 0 0 16px;
  color: var(--ink-soft);
}

.article-body ul, .article-body ol {
  margin: 0 0 18px;
  padding-left: 24px;
  color: var(--ink-soft);
}

.article-body li {
  margin-bottom: 7px;
}

.article-body code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.875em;
  background: var(--inline-code-bg);
  color: var(--inline-code-ink);
  padding: 2px 5px;
  border-radius: 4px;
}

.code-wrap {
  margin: 18px 0 22px;
  border-radius: var(--radius);
  overflow: hidden;
  border: 1px solid #1e293b;
  background: var(--code-bg);
}

.code-lang {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 11.5px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #cbd5e1;
  background: #1e293b;
  padding: 5px 14px;
}

.code-wrap pre {
  margin: 0;
  padding: 14px 16px;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 13.25px;
  line-height: 1.55;
  color: var(--code-ink);
}

.code-wrap pre code {
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: inherit;
}

.math-block {
  margin: 18px 0 22px;
  padding: 14px 18px;
  background: var(--surface);
  border: 1px solid var(--border-subtle);
  border-left: 3px solid var(--accent);
  border-radius: 6px;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  font-family: "Cambria Math", "STIX Two Math", Georgia, serif;
  font-size: 1.04rem;
  color: var(--ink);
  text-align: center;
  white-space: nowrap;
}

.math-inline {
  font-family: "Cambria Math", "STIX Two Math", Georgia, serif;
  font-size: 0.98em;
  color: var(--ink);
}

.math-frac {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  vertical-align: middle;
  margin: 0 4px;
  font-size: 0.94em;
}

.math-num {
  border-bottom: 1.5px solid var(--ink);
  padding: 0 4px 2px;
}

.math-den {
  padding: 2px 4px 0;
}

.math-text, .math-fn {
  font-style: normal;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif;
  font-size: 0.92em;
}

.math-op {
  font-size: 1.15em;
  vertical-align: middle;
}

.math-over {
  text-decoration: overline;
}

.math-paren {
  font-size: 1.25em;
  vertical-align: middle;
}

.math-cases {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  vertical-align: middle;
  text-align: left;
}

.math-brace {
  font-size: 2.1em;
  line-height: 1;
  font-weight: 300;
}

.math-cases-body {
  display: inline-flex;
  flex-direction: column;
  gap: 3px;
}

.math-case-row {
  display: flex;
  gap: 14px;
  justify-content: space-between;
}

.math-case-cond {
  color: var(--muted);
  font-size: 0.9em;
}

.math-underbrace {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  vertical-align: middle;
  margin: 0 3px;
}

.math-ub-top {
  border-bottom: 1.5px solid var(--accent);
  padding: 0 4px 2px;
}

.math-ub-label {
  font-size: 0.78em;
  color: var(--muted);
  padding-top: 2px;
}

blockquote {
  margin: 20px 0;
  padding: 12px 16px;
  border-left: 4px solid var(--accent);
  background: var(--surface);
  border-radius: 0 8px 8px 0;
  color: var(--ink-soft);
}

blockquote p:last-child {
  margin-bottom: 0;
}

hr {
  border: none;
  border-top: 1px solid var(--border-subtle);
  margin: 28px 0;
}

.pager {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
  margin-top: 40px;
  padding-top: 24px;
  border-top: 1px solid var(--border-subtle);
}

.pager-link {
  display: block;
  padding: 12px 14px;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius);
  text-decoration: none;
  background: var(--surface);
}

.pager-link:hover {
  border-color: var(--accent);
}

.pager-dir {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.pager-title {
  display: block;
  margin-top: 3px;
  font-size: 14px;
  font-weight: 600;
  color: var(--ink);
}

.site-footer {
  border-top: 1px solid var(--border-subtle);
  background: var(--surface);
  padding: 24px 0;
  font-size: 13.5px;
  color: var(--muted);
}

.site-footer-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}


/* Top 8 Cash-Cow Flagships Hero Strip */
.flagships-box {
  margin: 24px 0 32px;
  padding: 22px 22px 24px;
  background: linear-gradient(180deg, #ffffff 0%, #f0fdfa 100%);
  border: 1.5px solid var(--accent-border);
  border-radius: 12px;
}

.flagships-box h2 {
  margin: 6px 0 6px;
  font-size: 1.45rem;
  color: var(--ink);
  border: none;
  padding: 0;
}

.flagships-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.flagship-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
  padding: 14px 15px;
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius);
  text-decoration: none;
  color: inherit;
  transition: border-color 0.15s ease, transform 0.15s ease;
}

.flagship-card:hover {
  border-color: var(--accent);
  transform: translateY(-1px);
}

.flagship-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 11px;
  color: var(--muted);
}

.flagship-rank {
  color: var(--accent-dark);
  font-weight: 700;
  background: var(--accent-bg);
  border: 1px solid var(--accent-border);
  padding: 1px 6px;
  border-radius: 4px;
}

.flagship-card h3 {
  margin: 4px 0 4px;
  font-size: 1rem;
  color: var(--ink);
}

.flagship-card p {
  margin: 0;
  font-size: 13.25px;
  color: var(--muted);
  line-height: 1.45;
}

.flagship-cta {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--accent-dark);
  padding-top: 8px;
  border-top: 1px solid var(--border-subtle);
}

@media (max-width: 640px) {
  .guides-grid {
    grid-template-columns: 1fr;
  }
}
"""


def render_shell(
    *,
    title: str,
    description: str,
    canonical: str,
    json_ld: dict,
    css_href: str,
    body_html: str,
    tool_count: int,
    guide_count: int,
    og_type: str = "website",
) -> str:
    assert len(title) <= 65, f"<title> exceeds 65 chars ({len(title)}): {title}"
    assert len(description) <= 160, f"<meta description> exceeds 160 chars ({len(description)}): {description}"
    ld_str = json.dumps(json_ld, ensure_ascii=False, separators=(",", ":"))
    ld_str = ld_str.replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}" />
  <link rel="canonical" href="{html.escape(canonical, quote=True)}" />
  <meta property="og:type" content="{html.escape(og_type, quote=True)}" />
  <meta property="og:title" content="{html.escape(title, quote=True)}" />
  <meta property="og:description" content="{html.escape(description, quote=True)}" />
  <meta property="og:url" content="{html.escape(canonical, quote=True)}" />
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="{html.escape(title, quote=True)}" />
  <meta name="twitter:description" content="{html.escape(description, quote=True)}" />
  <link rel="stylesheet" href="{html.escape(css_href, quote=True)}" />
  <script type="application/ld+json">{ld_str}</script>
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="{SITE_URL}">
        <span class="brand-badge">MIT</span>
        <span>Local-First B2B Tools</span>
      </a>
      <nav class="top-nav" aria-label="Primary">
        <a href="{SITE_URL}#tools">{tool_count} Browser Tools</a>
        <a href="{SITE_URL}#guides">{guide_count} Technical Guides</a>
        <a href="{HUB_URL}" target="_blank" rel="noopener noreferrer">tools.hanzilla.co</a>
        <a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub</a>
      </nav>
    </div>
  </header>
{body_html}
  <footer class="site-footer">
    <div class="site-footer-inner">
      <span>MIT Open-Source Companion CLIs &amp; Zero-Upload Browser Utilities &middot; <a href="{HUB_URL}" target="_blank" rel="noopener noreferrer">tools.hanzilla.co</a></span>
      <span><a href="{SITE_URL}">Directory</a> &middot; <a href="{SITE_URL}sitemap.xml">Sitemap</a> &middot; <a href="{SITE_URL}llms.txt">llms.txt</a> &middot; <a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">Source on GitHub</a></span>
    </div>
  </footer>
</body>
</html>
"""


def build_cta_box(related_tools: list[dict], tool_count: int = 80) -> str:
    """Render a prominent live browser utility + MIT CLI CTA card on guide pages."""
    if not related_tools:
        return (
            '<aside class="tool-cta" aria-label="Interactive Suite">'
            '<div class="tool-cta-label">Zero-Upload Browser Suite</div>'
            f'<p class="tool-cta-desc">Run all {tool_count} browser-local B2B utilities offline with zero file uploads.</p>'
            f'<div class="tool-cta-actions"><a class="btn btn-primary" href="{HUB_URL}" target="_blank" rel="noopener noreferrer">Launch Hanzilla Suite (tools.hanzilla.co) &rarr;</a></div>'
            "</aside>"
        )
    primary = related_tools[0]
    btns = []
    for t in related_tools:
        btns.append(
            f'<a class="btn btn-primary" href="{html.escape(t["url"], quote=True)}" target="_blank" rel="noopener noreferrer">'
            f'Launch {html.escape(t["name"])} ({html.escape(t["url"].replace("https://", ""))}) &rarr;</a>'
        )
        btns.append(
            f'<a class="btn btn-secondary" href="{html.escape(t["cli_url"], quote=True)}" target="_blank" rel="noopener noreferrer">'
            f'MIT CLI: {html.escape(t["cli_name"])}</a>'
        )
    btns.append(
        f'<a class="btn btn-secondary" href="{HUB_URL}" target="_blank" rel="noopener noreferrer">All {tool_count} Tools (tools.hanzilla.co)</a>'
    )
    return (
        '<aside class="tool-cta" aria-label="Companion Browser Utility &amp; MIT CLI">'
        '<div class="tool-cta-label">Run This Spec 100% Locally &middot; Zero File Uploads</div>'
        f'<p class="tool-cta-desc"><strong>{html.escape(primary["name"])}:</strong> {html.escape(primary["summary"])}.</p>'
        f'<div class="tool-cta-actions">{"".join(btns)}</div>'
        "</aside>"
    )


def build_site() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    domains = catalog["domains"]
    all_tools = [t for d in domains for t in d["tools"]]
    tool_by_url = {t["url"].rstrip("/"): t for t in all_tools}

    guide_files = sorted(GUIDES_DIR.glob("[0-9][0-9]-*.md"))
    if len(all_tools) != 80:
        raise RuntimeError(f"Expected 80 tools in {CATALOG_PATH}, found {len(all_tools)}")
    if len(tool_by_url) != 80:
        raise RuntimeError(f"Expected 80 unique tool URLs, found {len(tool_by_url)}")
    if len(guide_files) != 66:
        raise RuntimeError(f"Expected 66 guides in {GUIDES_DIR}, found {len(guide_files)}")

    # Parse all 66 guides
    guides: list[dict] = []
    for gf in guide_files:
        slug = gf.stem
        num = slug.split("-", 1)[0]
        raw = gf.read_text(encoding="utf-8")
        meta, body_md = parse_frontmatter(raw)
        title = meta.get("title") or slug.replace("-", " ").title()
        desc = meta.get("description") or ""
        tags = meta.get("tags") or []
        word_count = len(re.findall(r"\S+", body_md))
        read_min = max(2, round(word_count / 210))
        body_html = markdown_to_html(body_md)

        # Verify no unconverted LaTeX outside <code>/<pre> blocks
        stripped_code = re.sub(r"<pre>.*?</pre>", "", body_html, flags=re.S)
        stripped_code = re.sub(r"<code[^>]*>.*?</code>", "", stripped_code, flags=re.S)
        bad_latex = re.findall(r"\\(?:text|frac|times|cdot|sum|min|max|implies|begin|end|underbrace|mathbf|mathbb|mathcal|overline|pmod|bmod|left|right|Big|big|Delta|alpha|beta|gamma|le|ge|pm|sqrt)\b", stripped_code)
        if bad_latex:
            raise RuntimeError(f"Unconverted LaTeX detected in {slug}: {sorted(set(bad_latex))}")

        # Match related live tools referenced in this guide
        found_urls = re.findall(r"https://[a-z0-9-]+\.hanzilla\.co", body_md)
        related_tools: list[dict] = []
        seen_urls: set[str] = set()
        for u in found_urls:
            u_norm = u.rstrip("/")
            if u_norm in tool_by_url and u_norm not in seen_urls:
                seen_urls.add(u_norm)
                related_tools.append(tool_by_url[u_norm])

        guides.append(
            {
                "num": num,
                "slug": slug,
                "filename": gf.name,
                "title": title,
                "meta_title": make_guide_meta_title(title),
                "description": desc,
                "meta_description": trim_length(desc, 160),
                "tags": tags,
                "word_count": word_count,
                "read_min": read_min,
                "body_html": body_html,
                "related_tools": related_tools,
                "url": f"{SITE_URL}guides/{slug}/",
                "github_md_url": f"{REPO_URL}/blob/main/guides/{gf.name}",
            }
        )

    # Reset docs/ cleanly
    if DOCS_DIR.exists():
        shutil.rmtree(DOCS_DIR)
    (DOCS_DIR / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "guides").mkdir(parents=True, exist_ok=True)

    # .nojekyll & CSS
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")
    (DOCS_DIR / "assets" / "style.css").write_text(STYLE_CSS, encoding="utf-8")

    # Build index.html
    jump_links = [
        f'<a class="pill" href="#{d["id"]}">{html.escape(d["name"])} ({len(d["tools"])})</a>'
        for d in domains
    ]
    jump_links.append(f'<a class="pill" href="#guides">Technical Guides ({len(guides)})</a>')

    domain_sections: list[str] = []
    for d in domains:
        rows_html = []
        for t in d["tools"]:
            rows_html.append(
                "<tr>"
                f'<td class="col-num">{t["num"]}</td>'
                f'<td class="col-app"><a href="{html.escape(t["url"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(t["name"])}</a></td>'
                f"<td>{html.escape(t['summary'])}</td>"
                f'<td class="col-cli"><a href="{html.escape(t["cli_url"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(t["cli_name"])}</a></td>'
                "</tr>"
            )
        domain_sections.append(
            f'<section id="{d["id"]}">'
            f'<h2>{html.escape(d["name"])} ({len(d["tools"])})</h2>'
            f'<p class="section-desc">{html.escape(d["description"])}</p>'
            '<div class="table-wrap"><table>'
            '<thead><tr><th>#</th><th>Browser Utility (Zero Upload)</th><th>What It Solves</th><th>MIT Companion CLI</th></tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody>'
            "</table></div></section>"
        )

    guide_cards = []
    for g in guides:
        tag_html = "".join(f'<span class="tag">{html.escape(tag)}</span>' for tag in g["tags"])
        guide_cards.append(
            '<article class="guide-card">'
            "<div>"
            f'<div class="guide-num">GUIDE {html.escape(g["num"])} &middot; {g["read_min"]} MIN READ</div>'
            f'<h3><a href="./guides/{html.escape(g["slug"], quote=True)}/">{html.escape(g["title"])}</a></h3>'
            f'<p class="guide-desc">{html.escape(trim_length(g["description"], 180))}</p>'
            "</div>"
            f'<div class="tag-list">{tag_html}</div>'
            "</article>"
        )

    index_body = f"""  <main class="page-wrap">
    <section class="hero">
      <span class="kicker">100% Client-Side &middot; Zero File Uploads &middot; MIT Licensed CLIs</span>
      <h1>Local-First B2B Tools &amp; Engineering Specs</h1>
      <p class="lead">Directory of <strong>{len(all_tools)} Local-First B2B Tools</strong> (zero-upload browser utilities) paired 1:1 with <strong>{len(all_tools)} zero-dependency MIT CLIs</strong> and <strong>{len(guides)} penny-verified technical guides</strong> across accounting, global tax close (US/UK/EU/CA/AU/SG &amp; ASC 740/IAS 12), corporate treasury, loan covenants &amp; ABL, IP licensing royalties, startup equity, AP forensics, global trade &amp; freight, commercial real estate, construction, legal discovery, healthcare EDI, and DevOps privacy.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="{HUB_URL}" target="_blank" rel="noopener noreferrer">Launch Interactive Suite (tools.hanzilla.co) &rarr;</a>
        <a class="btn btn-secondary" href="{REPO_URL}" target="_blank" rel="noopener noreferrer">Browse Repository on GitHub</a>
      </div>
      <div class="stats-bar">
        <div class="stat-card"><div class="stat-value">{len(all_tools)}</div><div class="stat-label">Local-First B2B Tools</div></div>
        <div class="stat-card"><div class="stat-value">75</div><div class="stat-label">Public MIT CLIs</div></div>
        <div class="stat-card"><div class="stat-value">{len(guides)}</div><div class="stat-label">Penny-Verified Guides</div></div>
        <div class="stat-card"><div class="stat-value">0 bytes</div><div class="stat-label">Uploaded to Any Cloud</div></div>
      </div>
    </section>

    <section id="top-flagships" class="flagships-box" aria-labelledby="flagships-heading">
      <span class="kicker">Start Here &middot; Highest-Demand Zero-Upload Workbenches</span>
      <h2 id="flagships-heading">Most Popular Ready-to-Use Tools (Top 8 Flagships)</h2>
      <p class="section-desc" style="margin-bottom:0">Open any flagship tool directly in browser RAM &mdash; zero file uploads, zero login walls, deterministic $0.00 proof.</p>
      <div class="flagships-grid">
        <a class="flagship-card" href="https://statements.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#1</span><span>statements.hanzilla.co</span></div>
            <h3>StatementSheet</h3>
            <p>Bank Statement PDF &rarr; Excel, CSV &amp; QuickBooks QBO (90+ global banks).</p>
          </div>
          <div class="flagship-cta">Open Bank Statement PDF &rarr; Excel/QBO &rarr;</div>
        </a>
        <a class="flagship-card" href="https://qboconvert.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#2</span><span>qboconvert.hanzilla.co</span></div>
            <h3>BookBridge</h3>
            <p>CSV/Excel &rarr; QuickBooks QBO, IIF &amp; OFX with OL-222 FITID repair.</p>
          </div>
          <div class="flagship-cta">Open CSV/Excel &rarr; QBO/IIF &rarr;</div>
        </a>
        <a class="flagship-card" href="https://superbill.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#3</span><span>superbill.hanzilla.co</span></div>
            <h3>SuperbillLocal</h3>
            <p>HIPAA-safe browser-local Superbill PDFs &amp; No Surprises Act GFEs.</p>
          </div>
          <div class="flagship-cta">Open HIPAA-Safe Superbill PDF &rarr;</div>
        </a>
        <a class="flagship-card" href="https://rentroll.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#4</span><span>rentroll.hanzilla.co</span></div>
            <h3>RentRollSheet</h3>
            <p>CRE &amp; multifamily Rent Roll PDF/Excel analyzer (NOI, Cap Rate, DSCR).</p>
          </div>
          <div class="flagship-cta">Open CRE Rent Roll Analyzer &rarr;</div>
        </a>
        <a class="flagship-card" href="https://asc842.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#5</span><span>asc842.hanzilla.co</span></div>
            <h3>ASC842Sheet</h3>
            <p>ASC 842 &amp; IFRS 16 lease ROU/liability schedules, 5-yr footnotes &amp; JEs.</p>
          </div>
          <div class="flagship-cta">Open ASC 842 / IFRS 16 Lease &rarr;</div>
        </a>
        <a class="flagship-card" href="https://cashflow13.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#6</span><span>cashflow13.hanzilla.co</span></div>
            <h3>CashFlow13Week</h3>
            <p>13-Week direct treasury cash flow forecast, revolver sweep &amp; ABL BBC.</p>
          </div>
          <div class="flagship-cta">Open 13-Week Treasury Cash Flow &rarr;</div>
        </a>
        <a class="flagship-card" href="https://capsheet.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#7</span><span>capsheet.hanzilla.co</span></div>
            <h3>CapSheet</h3>
            <p>Startup Cap Table, stacked YC post-money SAFE dilution &amp; exit waterfall.</p>
          </div>
          <div class="flagship-cta">Open Cap Table &amp; SAFE Waterfall &rarr;</div>
        </a>
        <a class="flagship-card" href="https://costseg.hanzilla.co" target="_blank" rel="noopener noreferrer">
          <div>
            <div class="flagship-meta"><span class="flagship-rank">#8</span><span>costseg.hanzilla.co</span></div>
            <h3>CostSegSheet</h3>
            <p>IRS Cost Segregation MACRS feasibility &amp; Form 3115 &sect;481(a) catch-up.</p>
          </div>
          <div class="flagship-cta">Open IRS Cost Segregation &rarr;</div>
        </a>
      </div>
    </section>

    <div id="tools" class="jump-pills" aria-label="Jump to domain">
      {"".join(jump_links)}
    </div>

    {"".join(domain_sections)}

    <section id="guides">
      <h2>Penny-Verified Technical &amp; Compliance Guides (01&ndash;{len(guides):02d})</h2>
      <p class="section-desc">Reference architectures, runnable Node.js/TypeScript verification code, and exact worked tie-out tables for browser-local B2B engineering.</p>
      <div class="guides-grid">
        {"".join(guide_cards)}
      </div>
    </section>
  </main>"""

    index_title = "Local-First B2B Tools — 80 Zero-Upload Web Apps & MIT CLIs"
    index_desc = "80 Local-First B2B Tools (Bank PDF->QBO, Superbill, Rent Roll, ASC 842, 13-Wk Cash, Cap Table, Cost Seg), 75 MIT CLIs & 66 penny-verified technical guides."
    index_json_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": index_title,
        "description": trim_length(index_desc, 160),
        "url": SITE_URL,
        "isPartOf": {"@type": "WebSite", "name": "Hanzilla Tools", "url": HUB_URL},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(all_tools),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": t["num"],
                    "name": t["name"],
                    "url": t["url"],
                    "description": t["summary"],
                }
                for t in all_tools
            ],
        },
        "hasPart": [
            {
                "@type": "TechArticle",
                "headline": g["title"],
                "url": g["url"],
            }
            for g in guides
        ],
    }

    index_html = render_shell(
        title=index_title,
        description=trim_length(index_desc, 160),
        canonical=SITE_URL,
        json_ld=index_json_ld,
        css_href="./assets/style.css",
        body_html=index_body,
        tool_count=len(all_tools),
        guide_count=len(guides),
        og_type="website",
    )
    (DOCS_DIR / "index.html").write_text(index_html, encoding="utf-8")

    # Build 66 guide pages
    for idx, g in enumerate(guides):
        prev_g = guides[idx - 1] if idx > 0 else None
        next_g = guides[idx + 1] if idx + 1 < len(guides) else None

        pager_items = []
        if prev_g:
            pager_items.append(
                f'<a class="pager-link" href="../{html.escape(prev_g["slug"], quote=True)}/">'
                f'<span class="pager-dir">&larr; Previous Guide ({prev_g["num"]})</span>'
                f'<span class="pager-title">{html.escape(trim_length(prev_g["title"], 78))}</span>'
                "</a>"
            )
        if next_g:
            pager_items.append(
                f'<a class="pager-link" href="../{html.escape(next_g["slug"], quote=True)}/">'
                f'<span class="pager-dir">Next Guide ({next_g["num"]}) &rarr;</span>'
                f'<span class="pager-title">{html.escape(trim_length(next_g["title"], 78))}</span>'
                "</a>"
            )

        tags_html = "".join(f'<span class="tag">{html.escape(tag)}</span>' for tag in g["tags"])
        cta_html = build_cta_box(g["related_tools"], len(all_tools))

        article_body = f"""  <main class="article-wrap">
    <nav class="breadcrumbs" aria-label="Breadcrumb">
      <a href="{SITE_URL}">Local-First B2B Tools</a>
      <span aria-hidden="true">/</span>
      <a href="{SITE_URL}#guides">Guides</a>
      <span aria-hidden="true">/</span>
      <span>Guide {html.escape(g["num"])}</span>
      <span aria-hidden="true">&middot;</span>
      <a href="{HUB_URL}" target="_blank" rel="noopener noreferrer">Hanzilla Suite &nearr;</a>
    </nav>

    <article>
      <header>
        <h1>{html.escape(g["title"])}</h1>
        <div class="article-meta">
          <span>Guide {html.escape(g["num"])} of {len(guides)}</span>
          <span>&middot;</span>
          <span>{g["read_min"]} min read</span>
          <span>&middot;</span>
          <a href="{html.escape(g["github_md_url"], quote=True)}" target="_blank" rel="noopener noreferrer">View Markdown on GitHub</a>
          <div class="tag-list">{tags_html}</div>
        </div>
      </header>

      {cta_html}

      <div class="article-body">
        {g["body_html"]}
      </div>

      {cta_html}
    </article>

    <nav class="pager" aria-label="Guide navigation">
      {"".join(pager_items)}
    </nav>
  </main>"""

        guide_json_ld = {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": g["title"],
            "description": g["meta_description"],
            "url": g["url"],
            "mainEntityOfPage": {"@type": "WebPage", "@id": g["url"]},
            "datePublished": BUILD_DATE,
            "dateModified": BUILD_DATE,
            "keywords": ", ".join(g["tags"]),
            "author": {"@type": "Person", "name": "Hanzi Li", "url": "https://github.com/hanzili"},
            "publisher": {"@type": "Organization", "name": "Hanzilla Tools", "url": HUB_URL},
            "isPartOf": {"@type": "CollectionPage", "name": index_title, "url": SITE_URL},
        }

        page_html = render_shell(
            title=g["meta_title"],
            description=g["meta_description"],
            canonical=g["url"],
            json_ld=guide_json_ld,
            css_href="../../assets/style.css",
            body_html=article_body,
            tool_count=len(all_tools),
            guide_count=len(guides),
            og_type="article",
        )
        g_dir = DOCS_DIR / "guides" / g["slug"]
        g_dir.mkdir(parents=True, exist_ok=True)
        (g_dir / "index.html").write_text(page_html, encoding="utf-8")

    # Build sitemap.xml (67 unique URLs: 1 home + 66 guides)
    sitemap_urls = [(SITE_URL, "1.0")] + [(g["url"], "0.8") for g in guides]
    assert len(set(u for u, _ in sitemap_urls)) == 67, f"Expected 67 unique sitemap URLs, got {len(set(u for u, _ in sitemap_urls))}"
    url_entries = "\n".join(
        f"  <url>\n    <loc>{html.escape(u)}</loc>\n    <lastmod>{BUILD_DATE}</lastmod>\n    <priority>{prio}</priority>\n  </url>"
        for u, prio in sitemap_urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_entries}\n"
        "</urlset>\n"
    )
    (DOCS_DIR / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    # Build llms.txt (AI-readable index of all 74 tools, 74 MIT CLIs, and 66 guides)
    llms_lines = [
        f"# Local-First B2B Tools — {len(all_tools)} Zero-Upload Web Apps, 75 Public MIT CLIs & {len(guides)} Penny-Verified Technical Guides",
        "",
        f"> Authority Hub indexing {len(all_tools)} Local-First B2B Tools (100% browser-local, 0 bytes uploaded), {len(all_tools)} zero-dependency MIT open-source companion CLIs, and {len(guides)} penny-verified technical guides with runnable JavaScript/TypeScript tie-out proofs across US/UK/EU/CA/AU/SG tax close, ASC 740/IAS 12 deferred tax provisions, corporate treasury & commercial loan covenants, IP licensing royalties, startup equity, AP forensics, global trade & freight, commercial real estate, construction, legal discovery, healthcare EDI, and DevOps privacy.",
        "",
        "## Core Links",
        f"- [Authority Hub & {len(guides)} Technical Guides Portal]({SITE_URL}): Static documentation directory and all {len(guides)} penny-verified HTML engineering guides.",
        f"- [Interactive Browser Suite (All {len(all_tools)} Live Tools)]({HUB_URL}/): Launch all {len(all_tools)} zero-upload client-side B2B utilities.",
        f"- [Master GitHub Repository ({len(all_tools)} MIT CLIs)]({REPO_URL}): Index repository with Markdown guides and catalog metadata.",
        f"- [XML Sitemap ({len(sitemap_urls)} URLs)]({SITE_URL}sitemap.xml): Machine-readable sitemap covering the hub home page plus all {len(guides)} technical guides.",
        "",
        "## Most Popular Ready-to-Use Tools (Top 8 Flagships)",
        "- [StatementSheet](https://statements.hanzilla.co): Bank Statement PDF to Excel, CSV & QuickBooks QBO.",
        "- [BookBridge](https://qboconvert.hanzilla.co): CSV/Excel to QuickBooks QBO, IIF & OFX with OL-222 FITID repair.",
        "- [SuperbillLocal](https://superbill.hanzilla.co): HIPAA-safe browser-local Superbill PDFs & No Surprises Act GFEs.",
        "- [RentRollSheet](https://rentroll.hanzilla.co): CRE & multifamily Rent Roll PDF/Excel analyzer (NOI, Cap Rate, DSCR).",
        "- [ASC842Sheet](https://asc842.hanzilla.co): ASC 842 & IFRS 16 lease accounting ROU/liability schedules & footnotes.",
        "- [CashFlow13Week](https://cashflow13.hanzilla.co): 13-Week direct treasury cash flow forecast, revolver sweep & ABL BBC.",
        "- [CapSheet](https://capsheet.hanzilla.co): Startup Cap Table, stacked YC post-money SAFE dilution & exit waterfall.",
        "- [CostSegSheet](https://costseg.hanzilla.co): IRS Cost Segregation MACRS feasibility & Form 3115 §481(a) catch-up.",
        "",
    ]
    for d in domains:
        llms_lines.append(f"## {d['name']} ({len(d['tools'])} Tools)")
        for t in d["tools"]:
            llms_lines.append(
                f"- [{t['name']}]({t['url']}): {t['summary']} | MIT CLI: [{t['cli_name']}]({t['cli_url']})"
            )
        llms_lines.append("")
    llms_lines.append(f"## {len(guides)} Penny-Verified Technical Guides")
    for g in guides:
        llms_lines.append(f"- [Guide {g['num']} — {g['title']}]({g['url']}): {g['description']}")
    llms_lines.append("")
    (DOCS_DIR / "llms.txt").write_text("\n".join(llms_lines), encoding="utf-8")

    # Build robots.txt
    robots_txt = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n"
    (DOCS_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8")

    print(
        f"Built docs/ successfully: {len(all_tools)} tools, {len(guides)} guides, "
        f"{len(sitemap_urls)} sitemap URLs, plus llms.txt."
    )


if __name__ == "__main__":
    build_site()
