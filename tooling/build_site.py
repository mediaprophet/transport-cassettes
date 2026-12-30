#!/usr/bin/env python3
"""Zero-dependency static site builder for the Universal Modular Rear-Tray Rack
& Cartridge Ecosystem website (QualiaDB .q42 + Synth .10d + VibeScript WASM).

Extracts all 6 substantive .docx specifications/business cases and all 3 .xlsx
financial/SDG workbooks (16 sheets) using Python stdlib only, preserves every
original file untouched, copies static/WASM/ontology/CAD assets, emits .nojekyll
and data/site-manifest.json with SHA-256 digests, and runs link + size checks.

Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import posixpath
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
MAX_ASSET_BYTES = 25 * 1024 * 1024

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
S_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

# Explicit metadata for the 6 substantive .docx files + transparent archive note for empty draft
DOC_CATALOG = [
    {
        "filename": "OEM-Agnostic Modular Rear-Tray Rack, Backplane & Cartridge System Specification (Reference Implementation_ Isuzu NQS 80-175 4x4 Crew).docx",
        "slug": "rack-system-specification",
        "shortTitle": "Rack & Backplane System Specification",
        "category": "Technical ICD",
        "summary": "Core 5-layer mechanical, 48 V DC ELV active-clamping backplane, intermodal (ISO 668 / IATA ULD), safety chain (ISO 13849-1 PL d), and NHVR VSB6 regulatory specification anchored on REF-PLT-01 (Isuzu NQS 80-175 4x4 Crew).",
    },
    {
        "filename": "Universal Modular Cartridge Developer & Manufacturer Onboarding Kit Specification (PLINTH-STD-1X1 & .q42 Certification Guide).docx",
        "slug": "onboarding-kit-specification",
        "shortTitle": "PLINTH-STD-1X1 & .q42 Onboarding Kit",
        "category": "Developer Kit",
        "summary": "Reference base plinth (1,000 × 920 × 100 mm / 2U), sacrificial 48 V DC bulkhead, bare-metal Rust IOT-CRG-NODE firmware, W3C WoT CBOR-LD manifest, 48-byte NQuin .q42 ledgers, and 4-Gate bench certification guide.",
    },
    {
        "filename": "Universal Modular Rack & Cartridge Ecosystem — Commercial Business Proposition, AU R&D Incentives, Pre-Purchase Break-Even & NPV Evaluation.docx",
        "slug": "commercial-proposition-incentives",
        "shortTitle": "Commercial Proposition & AU R&DTI (Full)",
        "category": "Business Case",
        "summary": "Full commercial proposition covering OPEN-01..08 R&D work packages, late-2026 Australian 43.5% refundable R&DTI & CRC-P rules, launch bundle break-even (47 trucks Track B), and 10-year DCF / NPV / IRR scorecard.",
    },
    {
        "filename": "Universal Modular Rack & Cartridge Ecosystem — Commercial Business Proposition, AU R&D Strategy, NPV & Pre-Purchase Break-Even Evaluation.docx",
        "slug": "commercial-proposition-strategy",
        "shortTitle": "Commercial Strategy & Pre-Purchase Gate",
        "category": "Business Case",
        "summary": "Companion strategic edition detailing Track A/B/C execution comparisons, 42-vehicle launch working-capital deposit self-funding, and staged Go / No-Go commercialisation decision gates.",
    },
    {
        "filename": "Universal Modular Rack & Cartridge Ecosystem — Market Valuation, Fleet Sizing & Risk-Mitigation Business Case (Australia & Global Export).docx",
        "slug": "market-valuation-fleet-sizing",
        "shortTitle": "Market Valuation & Risk-Mitigation BCR",
        "category": "Market Model",
        "summary": "Bottom-up Australian TAM/SAM/SOM sizing anchored on BITRE (655k rigid trucks) and TIC T-Mark (30.5k new/yr), 10-year fleet & cartridge ramp (295,200 units), avoided-loss BCR matrix, and OECD export multipliers.",
    },
    {
        "filename": "Universal Modular Rack & Cartridge Ecosystem — UN SDG Expansion, Open Manufacturer Federation & Market-Multiplier Strategy.docx",
        "slug": "un-sdg-expansion-strategy",
        "shortTitle": "UN SDG Expansion & Open Federation",
        "category": "SDG & Impact",
        "summary": "Two-sided manufacturer flywheel (188 accredited builders, 603,625 pods), 4-tier onboarding (Tier M0 $0 commons to M3 OEMs), Green Treasury Bonds / ASFI Taxonomy, and humanitarian procurement LTAs.",
    },
]

EMPTY_ARCHIVE_DOC = "Universal Modular Rack & Cartridge Ecosystem — Commercial Business Proposition, AU R&D Strategy, NPV & Pre-Purchase Viability Gate.docx"

WORKBOOK_CATALOG = [
    {
        "filename": "Modular Rack & Cartridge Ecosystem — 10-Year Market Sizing, Cassette Volume & Risk-Mitigation Financial Model.xlsx",
        "shortTitle": "Market Sizing & BCR Model",
        "title": "10-Year Market Sizing, Cassette Volume & Risk-Mitigation Financial Model (AUD)",
    },
    {
        "filename": "Modular Rack & Cartridge Ecosystem — Commercial Business Proposition, AU R&DTI, Pre-Purchase Break-Even & NPV Model.xlsx",
        "shortTitle": "AU R&DTI, Break-Even & NPV",
        "title": "Commercial Business Proposition, AU R&DTI, Pre-Purchase Break-Even & NPV Model (AUD)",
    },
    {
        "filename": "Modular Rack & Cartridge Ecosystem — UN SDG Impact, Manufacturer Network-Effects & Market-Share Expansion Model.xlsx",
        "shortTitle": "UN SDG & Flywheel Model",
        "title": "UN SDG Impact, Manufacturer Network-Effects & Market-Share Expansion Model (AUD)",
    },
]

NAV_ITEMS = [
    ("index.html", "Overview"),
    ("play.html", "Sandbox"),
    ("workbench.html", "Workbench"),
    ("catalogue.html", "Catalogue"),
    ("brief.html", "Brief"),
    ("media.html", "Media"),
    ("architecture.html", "Specs"),
    ("economics.html", "Economics"),
    ("documents.html", "Docs"),
    ("qualia-lab.html", "Lab"),
]

PRESENTATION_PDF = "Universal_Modular_Truck_Architecture.pdf"
PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLWPOOKFwjw8I"

REPO_URL = "https://github.com/mediaprophet/transport-cassettes"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_text(s: str) -> str:
    # Strip Google Docs code-block private-use delimiters (U+EC02, U+EC03)
    return s.replace("\uec02", "").replace("\uec03", "").replace("\u200b", "").strip()


def slugify_id(text: str, used: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:52] or "section"
    cand = base
    n = 2
    while cand in used:
        cand = f"{base}-{n}"
        n += 1
    used.add(cand)
    return cand


def extract_docx(path: Path, meta: dict) -> dict:
    """Extract headings, paragraphs, list items, and tables from a .docx file."""
    blocks: list[dict] = []
    toc: list[dict] = []
    used_ids: set[str] = set()
    word_count = 0

    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(f"{{{W_NS}}}body")
    if body is None:
        return {**meta, "blocks": [], "toc": [], "wordCount": 0, "tableCount": 0, "sha256": sha256_file(path), "bytes": path.stat().st_size}

    table_count = 0
    for child in body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            style_el = child.find(f"./{{{W_NS}}}pPr/{{{W_NS}}}pStyle")
            style_val = style_el.attrib.get(f"{{{W_NS}}}val", "") if style_el is not None else ""
            num_pr = child.find(f"./{{{W_NS}}}pPr/{{{W_NS}}}numPr")
            raw = "".join(t.text or "" for t in child.findall(f".//{{{W_NS}}}t"))
            txt = clean_text(raw)
            if not txt:
                continue
            word_count += len(txt.split())
            if style_val == "Title":
                hid = slugify_id(txt, used_ids)
                blocks.append({"type": "h1", "id": hid, "text": txt})
                toc.append({"level": 1, "id": hid, "text": txt})
            elif style_val == "Subtitle":
                blocks.append({"type": "subtitle", "text": txt})
            elif style_val.startswith("Heading"):
                lvl = 2 if style_val.endswith("1") else (3 if style_val.endswith("2") else 4)
                hid = slugify_id(txt, used_ids)
                blocks.append({"type": f"h{lvl}", "id": hid, "text": txt})
                if lvl <= 3:
                    toc.append({"level": lvl, "id": hid, "text": txt})
            elif num_pr is not None:
                blocks.append({"type": "li", "text": txt})
            else:
                # Detect JSON/code snippets inside paragraphs
                if txt.startswith("{") or txt.startswith("}") or '"@context"' in txt or txt.startswith("qualiadb "):
                    blocks.append({"type": "code", "text": txt})
                else:
                    blocks.append({"type": "p", "text": txt})
        elif tag == "tbl":
            rows = []
            for tr in child.findall(f"./{{{W_NS}}}tr"):
                row = []
                for tc in tr.findall(f"./{{{W_NS}}}tc"):
                    cell_parts = []
                    for p in tc.findall(f".//{{{W_NS}}}p"):
                        pt = clean_text("".join(t.text or "" for t in p.findall(f".//{{{W_NS}}}t")))
                        if pt:
                            cell_parts.append(pt)
                    cell_txt = " ".join(cell_parts)
                    word_count += len(cell_txt.split())
                    row.append(cell_txt)
                if any(row):
                    rows.append(row)
            if rows:
                table_count += 1
                blocks.append({"type": "table", "rows": rows})

    return {
        **meta,
        "blocks": blocks,
        "toc": toc,
        "wordCount": word_count,
        "tableCount": table_count,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def col_ref_to_idx(ref: str) -> int:
    m = re.match(r"([A-Z]+)", ref)
    if not m:
        return 0
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def format_excel_value(val: str, cell_type: str, fmt_code: str) -> tuple[str, bool]:
    if val == "" or val is None:
        return "", False
    if cell_type in ("s", "inlineStr", "str"):
        return clean_text(val), False
    if cell_type == "b":
        return ("TRUE" if val == "1" else "FALSE"), False
    if cell_type == "e":
        # Original formula-basis note columns contained LibreOffice Err:508/509 text in 4 cells
        return f"Formula note ({val})", False
    try:
        num = float(val)
    except ValueError:
        return clean_text(val), False

    fc = fmt_code or ""
    if "%" in fc:
        dec = 2 if "0.00" in fc else 1
        return f"{num * 100:.{dec}f}%", True
    if "$" in fc:
        dec = 2 if ".00" in fc else 0
        sign = "-" if num < 0 else ""
        return f"{sign}${abs(num):,.{dec}f}", True
    if '"x"' in fc or "x" in fc.lower():
        if re.search(r'0\.0"?x', fc):
            return f"{num:.1f}x", True
    if abs(num - round(num)) < 1e-9:
        return f"{int(round(num)):,}", True
    if "0.0" in fc and "0.00" not in fc:
        return f"{num:,.1f}", True
    return f"{num:,.2f}".rstrip("0").rstrip("."), True


def extract_xlsx(path: Path, meta: dict) -> dict:
    builtin_fmts = {
        0: "General", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00",
        9: "0%", 10: "0.00%", 14: "yyyy-mm-dd", 17: "mmm-yy",
        37: "#,##0;(#,##0)", 38: "#,##0;[Red](#,##0)", 44: "$#,##0.00",
    }
    sheets_out = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in ss_root.findall(f"{{{S_NS}}}si"):
                shared.append("".join(t.text or "" for t in si.findall(f".//{{{S_NS}}}t")))

        # Styles -> numFmtCode per cellXfs index
        custom_fmts: dict[int, str] = {}
        xf_fmt_codes: list[str] = []
        if "xl/styles.xml" in names:
            st_root = ET.fromstring(z.read("xl/styles.xml"))
            for nf in st_root.findall(f".//{{{S_NS}}}numFmts/{{{S_NS}}}numFmt"):
                custom_fmts[int(nf.attrib["numFmtId"])] = nf.attrib.get("formatCode", "")
            for xf in st_root.findall(f"./{{{S_NS}}}cellXfs/{{{S_NS}}}xf"):
                nid = int(xf.attrib.get("numFmtId", "0"))
                xf_fmt_codes.append(custom_fmts.get(nid, builtin_fmts.get(nid, "")))

        rels_map: dict[str, str] = {}
        rels_root = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        for rel in rels_root:
            rid = rel.attrib.get("Id", "")
            tgt = rel.attrib.get("Target", "").lstrip("/")
            if not tgt.startswith("xl/"):
                tgt = f"xl/{tgt}"
            rels_map[rid] = tgt

        wb_root = ET.fromstring(z.read("xl/workbook.xml"))
        for sh in wb_root.findall(f".//{{{S_NS}}}sheets/{{{S_NS}}}sheet"):
            sh_name = sh.attrib.get("name", "Sheet")
            rid = sh.attrib.get(f"{{{R_NS}}}id", "")
            sh_path = rels_map.get(rid)
            if not sh_path or sh_path not in names:
                continue
            ws_root = ET.fromstring(z.read(sh_path))
            row_dicts: list[dict[int, dict]] = []
            max_col = 0
            for r_el in ws_root.findall(f".//{{{S_NS}}}sheetData/{{{S_NS}}}row"):
                cells_map: dict[int, dict] = {}
                for c_el in r_el.findall(f"{{{S_NS}}}c"):
                    ref = c_el.attrib.get("r", "A1")
                    cidx = col_ref_to_idx(ref)
                    ctype = c_el.attrib.get("t", "n")
                    s_idx = int(c_el.attrib.get("s", "0")) if c_el.attrib.get("s") else 0
                    fmt_code = xf_fmt_codes[s_idx] if s_idx < len(xf_fmt_codes) else ""
                    v_el = c_el.find(f"{{{S_NS}}}v")
                    is_el = c_el.find(f"{{{S_NS}}}is")
                    raw_val = ""
                    if ctype == "s" and v_el is not None and v_el.text is not None:
                        idx = int(v_el.text)
                        raw_val = shared[idx] if idx < len(shared) else ""
                    elif ctype == "inlineStr" and is_el is not None:
                        raw_val = "".join(t.text or "" for t in is_el.findall(f".//{{{S_NS}}}t"))
                    elif v_el is not None and v_el.text is not None:
                        raw_val = v_el.text
                    disp, is_num = format_excel_value(raw_val, ctype, fmt_code)
                    if disp != "":
                        cells_map[cidx] = {"v": disp, "isNum": is_num}
                        max_col = max(max_col, cidx + 1)
                if cells_map:
                    row_dicts.append(cells_map)
            # Trim trailing empty columns and normalize rows to rectangular arrays
            rows_out = []
            for rm in row_dicts:
                rows_out.append([rm.get(i, {"v": "", "isNum": False}) for i in range(max_col)])
            sheets_out.append({
                "name": sh_name,
                "rows": rows_out,
                "maxCols": max_col,
            })

    return {
        **meta,
        "sheets": sheets_out,
        "sheetCount": len(sheets_out),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def render_shell(title: str, active: str, body_html: str, prefix: str = "", extra_scripts: list[str] | None = None, extra_styles: list[str] | None = None, description: str = "OEM-Agnostic Universal Modular Rear-Tray Rack, 48 V DC Utility Backplane & Cartridge Ecosystem — QualiaDB (.q42), Synth (.10d) & Interactive Specification Portal") -> str:
    nav_links = []
    for href, label in NAV_ITEMS:
        cls = ' class="is-active"' if href == active else ""
        nav_links.append(f'<a href="{prefix}{href}"{cls}>{html.escape(label)}</a>')
    styles = [f'<link rel="stylesheet" href="{prefix}css/style.css">']
    for st in (extra_styles or []):
        styles.append(f'<link rel="stylesheet" href="{prefix}{st}">')
    scripts = [f'<script type="module" src="{prefix}js/app.js"></script>']
    for sc in (extra_scripts or []):
        scripts.append(f'<script type="module" src="{prefix}{sc}"></script>')
    return f"""<!doctype html>
<html lang="en-AU">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} · Modular Rack &amp; Cartridge Ecosystem</title>
  <meta name="description" content="{html.escape(description)}">
  {"".join(styles)}
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to main content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="{prefix}index.html">
        <span class="brand-mark" aria-hidden="true">3×2</span>
        <span>Modular Rack &amp; Cartridge<span class="brand-sub">OEM-Agnostic 48 V DC ICD · QualiaDB .q42</span></span>
      </a>
      <button type="button" class="nav-toggle" aria-expanded="false" aria-controls="primary-nav">Menu</button>
      <nav id="primary-nav" class="site-nav" aria-label="Primary navigation">
        {"".join(nav_links)}
      </nav>
    </div>
  </header>
  <div class="status-strip">
    <div class="status-inner">
      <span><strong>Copyright © 2026 Timothy Charles Holborn</strong> · <a href="{prefix}LICENSE">CC BY-NC-ND 4.0</a> · or <a href="{prefix}LICENSE-COMMERCIAL.md">Commercial NPV Licence</a></span>
      <a href="{prefix}qualia-lab.html" id="vault-status-pill" class="vault-pill" aria-live="polite"><span class="dot" aria-hidden="true"></span>Loading .q42 vault…</a>
    </div>
  </div>
  <main id="main-content" tabindex="-1">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <h3>Modular Rack &amp; Cartridge Ecosystem</h3>
          <p>OEM-agnostic 1,000 × 920 mm mechanical Interface Control Document (ICD), unified floating 48 V DC ELV backplane, PLINTH-STD-1X1 onboarding kit, and QualiaDB <code class="inline">.q42</code> provenance architecture.</p>
          <p style="margin-top:0.5rem;">Consistent with UDHR Article 27(2) and ICESCR Article 15(1)(a)–(c) moral and material interests of the author. Natural persons, volunteer rural fire / SES brigades, Landcare/Coastcare, and TAFE/university cohorts participate under Tier M0 Commons ($0 royalty).</p>
        </div>
        <div>
          <h3>Portal Sections</h3>
          <ul>
            <li><a href="{prefix}architecture.html">5-Layer Rack Architecture &amp; CAD</a></li>
            <li><a href="{prefix}media.html">Illustrated Deck (15 Slides) &amp; Videos</a></li>
            <li><a href="{prefix}onboarding.html">PLINTH-STD-1X1 &amp; Gate 4 SHACL</a></li>
            <li><a href="{prefix}economics.html">Business Case &amp; NPV Valuation</a></li>
            <li><a href="{prefix}sdg-impact.html">UN SDG Flywheel &amp; Blended Finance</a></li>
          </ul>
        </div>
        <div>
          <h3>Data &amp; Source</h3>
          <ul>
            <li><a href="{prefix}models.html">Excel Financial Models (3 workbooks)</a></li>
            <li><a href="{prefix}documents.html">Full Specification Library (6 docs)</a></li>
            <li><a href="{prefix}qualia-lab.html">Live QualiaDB &amp; VibeScript Lab</a></li>
            <li><a href="{REPO_URL}" rel="noopener">GitHub Repository ↗</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>Dual Licence: <a href="{prefix}LICENSE">CC BY-NC-ND 4.0 (QualiaDB verbatim)</a> · or <a href="{prefix}LICENSE-COMMERCIAL.md">Commercial NPV Licence</a> (Transport Cassettes hardware/ICD only — excludes QualiaDB/Webizen/VibeScript) · <a href="{prefix}manifest.q42.yaml">manifest.q42.yaml</a></span>
        <span>Built with QualiaDB (.q42 / WASM), VibeScript (WASM) &amp; Webizen AI Synth (.10d v2)</span>
      </div>
    </div>
  </footer>
  {"".join(scripts)}
</body>
</html>
"""


def build_index_page() -> str:
    body = """
<section class="hero">
  <div class="container hero-grid">
    <div>
      <p class="eyebrow">Australian Public Infrastructure &amp; Regional Manufacturing Standard</p>
      <h1>One Truck, Many Missions: The USB-C Standard for Commercial Fleets</h1>
      <p class="hero-lead">Australian councils, fire brigades, national parks, and rural health services spend millions on single-purpose trucks that sit idle most of the year. This open standard lets any standard truck swap between bushfire attack, flood response, mobile clinics, cold-chain harvest, and civil works in minutes &mdash; cutting upfront fleet costs while keeping manufacturing jobs in regional Australia.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="play.html">Launch 3D Sandbox (WebGPU/WebGL2)</a>
        <a class="btn btn-secondary" href="catalogue.html">218-SKU Catalogue &amp; 3D Print Studio</a>
        <a class="btn btn-secondary" href="brief.html">Read 2-Min Brief</a>
        <a class="btn btn-secondary" href="media.html">15-Slide Deck</a>
      </div>
    </div>
    <figure class="hero-visual" style="margin:0;">
      <a href="media.html" style="display:block;">
        <img src="assets/slides/slide-01.jpg" alt="Illustrated Isuzu cab-chassis truck with translucent 3x2 modular rear-tray rack and utility backplane" width="1344" height="756">
      </a>
      <figcaption class="hero-caption">
        <span>Universal 3×2 Rear-Tray Rack (Slide 1 of 15)</span>
        <span><a href="media.html" style="color:#f6c978;text-decoration:none;">Open deck →</a> · <a href="architecture.html" style="color:#b7c8d6;text-decoration:none;">CAD &amp; specs</a></span>
      </figcaption>
    </figure>
  </div>
</section>

<div class="container">
  <div class="kpi-strip" aria-label="Headline public and commercial outcomes">
    <div class="kpi-card accent-green">
      <div class="kpi-value">3.55×</div>
      <div class="kpi-label">Public Portfolio BCR</div>
      <div class="kpi-sub">$9.64M 10-yr net savings; $906.5k cheaper upfront (0.0-yr payback)</div>
    </div>
    <div class="kpi-card accent-amber">
      <div class="kpi-value">6 replace 10</div>
      <div class="kpi-label">Regional Shire Fleet</div>
      <div class="kpi-sub">6 modular trucks replace 10 single-purpose ($750k saved Day 1)</div>
    </div>
    <div class="kpi-card accent-amber">
      <div class="kpi-value">34–47 trucks</div>
      <div class="kpi-label">Anchor Launch Orders</div>
      <div class="kpi-sub">Self-funding Track B launch consortium (post 43.5% AU R&amp;DTI)</div>
    </div>
    <div class="kpi-card accent-green">
      <div class="kpi-value">$0 royalty</div>
      <div class="kpi-label">Volunteer Commons</div>
      <div class="kpi-sub">RFS/SES brigades, Landcare &amp; TAFEs under Tier M0</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-value">$20k–$30k</div>
      <div class="kpi-label">Builder Entry NRE</div>
      <div class="kpi-sub">Down from ~$1.5M for bespoke truck bodies</div>
    </div>
  </div>
</div>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Get the Gist in 3 Pictures</h2>
        <p>Why councils, emergency services, and regional manufacturers are rethinking permanently welded single-purpose trucks.</p>
      </div>
      <a class="btn btn-outline btn-sm" href="media.html">All 15 Slides &amp; Videos →</a>
    </div>
    <div class="grid-3">
      <article class="story-card">
        <a href="media.html"><img src="assets/slides/slide-02.jpg" alt="Side-by-side comparison of idle single-purpose trucks versus a single hot-swappable modular fleet depot" loading="lazy"></a>
        <div class="story-card-body">
          <div class="card-meta">1. The Problem &amp; Fix</div>
          <h3>Stop Stranding Idle Trucks</h3>
          <p>Replace fleets of single-season fire, clinic, and water trucks sitting unused with hot-swappable cartridges sharing one chassis.</p>
        </div>
      </article>
      <article class="story-card">
        <a href="media.html"><img src="assets/slides/slide-13.jpg" alt="Single-pass off-grid mission combining septic vacuum, crane CDS swap, and robotic mower" loading="lazy"></a>
        <div class="story-card-body">
          <div class="card-meta green">2. Single-Pass Efficiency</div>
          <h3>One Truck Doing the Work of Four</h3>
          <p>Combine septic vacuum, volunteer 10c CDS container pod swap, and autonomous firebreak mowing in a single remote pass.</p>
        </div>
      </article>
      <article class="story-card">
        <a href="media.html"><img src="assets/slides/slide-14.jpg" alt="Multi-OEM adapter framework spanning Isuzu, Hino, and Fuso chassis over a 25-year payload lifecycle" loading="lazy"></a>
        <div class="story-card-body">
          <div class="card-meta blue">3. Zero Brand Lock-In</div>
          <h3>25-Year Modular Asset Life</h3>
          <p>Standardised adapters bolt across Isuzu, Hino, Fuso, and European chassis &mdash; mission pods migrate when older trucks retire.</p>
        </div>
      </article>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Why Your Portfolio Cares</h2>
        <p>Grounded in verified 2025&ndash;2026 Australian baseline benchmarks (BITRE, TIC T-Mark, RoGS, NEMA, Hort Innovation, AOFM) and 7.0% real-discount public Benefit-Cost Ratios.</p>
      </div>
      <a class="btn btn-dark btn-sm" href="brief.html">Open Printable 2-Min Brief →</a>
    </div>
    <div class="grid-3">
      <div class="portfolio-card accent-amber">
        <div class="card-meta">Emergency Management</div>
        <div class="portfolio-stat">$38B/yr disaster cost</div>
        <h3>Fire, Flood &amp; Resilience</h3>
        <p>574,023 fire &amp; SES incidents/yr (RoGS 2026). Rapid-swap pods deliver $6.88B modelled 10-yr damage mitigated, with <strong>$0 royalty</strong> for volunteer brigades.</p>
      </div>
      <div class="portfolio-card">
        <div class="card-meta">Local Government &amp; Transport</div>
        <div class="portfolio-stat">2.41× BCR · 537 councils</div>
        <h3>Council &amp; Shire Fleets</h3>
        <p>6 modular trucks replace 10 single-purpose units &mdash; saving <strong>$750k upfront</strong> and $3.45M over 10 yrs. Mapped to NHVR VSB6 &amp; Aug 2026 HVNL.</p>
      </div>
      <div class="portfolio-card accent-green">
        <div class="card-meta green">Environment &amp; Parks</div>
        <div class="portfolio-stat">5.12× BCR · 715 parks</div>
        <h3>Parks &amp; 10c CDS Circularity</h3>
        <p>Off-grid campground &amp; brigade CDS circuits save <strong>$265k upfront</strong> (0.0-yr payback) across 37M ha, targeting 8.21B containers recovered over 10 yrs.</p>
      </div>
      <div class="portfolio-card accent-blue">
        <div class="card-meta blue">Health &amp; Closing the Gap</div>
        <div class="portfolio-stat">4.95× BCR · $235k cheaper</div>
        <h3>Rural &amp; Remote Outreach</h3>
        <p>Dental, primary clinical &amp; vaccine cold-chain pods deliver 78.2M consult/vaccine-hrs. Tier M1 supports First Nations &amp; regional SME fabrication hubs.</p>
      </div>
      <div class="portfolio-card accent-green">
        <div class="card-meta green">Agriculture &amp; Food Security</div>
        <div class="portfolio-stat">5.11× BCR · 0.8-yr payback</div>
        <h3>Stop On-Farm Spoilage</h3>
        <p>Australia loses $2.5B/yr (1M tonnes) in post-harvest horticulture. Point-of-harvest cold-chain pods target 1.58M tonnes of food loss avoided over 10 yrs.</p>
      </div>
      <div class="portfolio-card accent-amber">
        <div class="card-meta">Industry, Treasury &amp; Finance</div>
        <div class="portfolio-stat">43.5% R&amp;DTI · 45 bps greenium</div>
        <h3>Existing Policy Levers Only</h3>
        <p>Uses existing AU R&amp;DTI, $750k CRC-P option, and $18.7B Green Treasury Bonds / ASFI Taxonomy ($194.4M interest savings) &mdash; zero speculative megaproject required.</p>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Choose Your Depth</h2>
        <p>Jump straight to the briefing, spreadsheet, builder kit, or live technical verification tailored to your role.</p>
      </div>
    </div>
    <div class="role-grid">
      <a class="card card-link" href="brief.html">
        <div class="card-meta">Policy &amp; Parliament</div>
        <h3>2-Minute Printable Brief</h3>
        <p>BLUF summary, 3.55× taxpayer BCR table, 4 policy levers, and strict IP boundaries ready to print as PDF.</p>
      </a>
      <a class="card card-link" href="economics.html">
        <div class="card-meta green">Fleet Buyer &amp; Treasury</div>
        <h3>Economics, BCR &amp; Models</h3>
        <p>Public BCR table, live break-even &amp; NPV/rNPV explorers, plus link to all <span class="mono">16 Excel sheets</span> (<code class="inline">models.html</code>).</p>
      </a>
      <a class="card card-link" href="architecture.html">
        <div class="card-meta">SME, OEM &amp; Engineers</div>
        <h3>How It Works &amp; 3×2 Configurator</h3>
        <p>Interactive bay configurator, CAD models, dimensional SVG, plus <code class="inline">PLINTH-STD-1X1</code> builder onboarding &amp; royalties.</p>
      </a>
      <a class="card card-link" href="documents.html">
        <div class="card-meta blue">Legal &amp; Technical Audit</div>
        <h3>Full Specs, SDG &amp; WASM Lab</h3>
        <p>All 6 source Word specs, 3 Excel workbooks, SDG flywheel, dual licence exclusions, and live <code class="inline">.q42</code> QualiaDB Lab.</p>
      </a>
    </div>
  </div>
</section>
"""
    return render_shell("Overview", "index.html", body)


def build_brief_page() -> str:
    body = """
<section class="page-banner no-print" style="padding:1.5rem 0;">
  <div class="container" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:1rem;">
    <div>
      <p class="eyebrow">Parliamentary &amp; Executive Briefing Note</p>
      <h1 style="font-size:1.7rem;">Two-Minute Brief: Universal Modular Rear-Tray Standard</h1>
      <p>Plain-English briefing for Australian parliamentary staffers, ministerial advisers, council executives, and procurement officers.</p>
    </div>
    <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
      <button type="button" id="print-brief-btn" class="btn btn-primary">Print / Save as PDF</button>
      <a class="btn btn-secondary" href="media.html">View 15-Slide Deck</a>
    </div>
  </div>
</section>

<section class="section" style="padding-top:2rem;">
  <div class="container">
    <article class="brief-sheet">
      <div class="brief-meta">
        <div>
          <p class="eyebrow" style="color:var(--amber-dark);margin-bottom:0.25rem;">Briefing Note · Australia · December 2026</p>
          <h1 style="margin:0;font-size:1.55rem;line-height:1.2;color:var(--slate);">One Truck, Many Missions: Open Modular Rear-Tray Rack &amp; Cartridge Ecosystem</h1>
        </div>
        <div style="text-align:right;font-size:0.78rem;color:var(--muted);font-family:var(--font-mono);">
          Prepared for rapid policy review<br>
          Read time: ~2 minutes<br>
          Currency: AUD (ex. where noted)
        </div>
      </div>

      <h2>1. Bottom Line Up Front (BLUF)</h2>
      <div class="brief-bluf">
        <ul>
          <li><strong>The Problem:</strong> Governments, councils, fire brigades, and primary producers tie up billions in specialised single-purpose trucks that sit idle between seasons or emergencies, while Australia loses <strong>$38B/yr</strong> to natural disasters and <strong>$2.5B/yr</strong> to post-harvest food spoilage.</li>
          <li><strong>The Solution:</strong> An OEM-agnostic <strong>&ldquo;USB-C for trucks&rdquo;</strong> mechanical &amp; safe <strong>48 V DC</strong> backplane standard (<span class="mono">1,000 × 920 mm</span> bay footprint) that lets <strong>6 modular trucks replace 10 single-purpose trucks</strong> and allows volunteer brigades, TAFEs, and regional SMEs to build interoperable mission pods for <strong>$20k–$30k NRE</strong> (down from ~$1.5M).</li>
          <li><strong>The Taxpayer Case:</strong> Across six flagship public-interest deployments, the modelled portfolio delivers a <strong>3.55× Benefit-Cost Ratio (BCR)</strong>, <strong>$906,500 cheaper upfront capex</strong> than status-quo fleets (<strong>0.0-yr simple payback</strong>), and <strong>$9.64M in 10-year net present savings</strong> (7.0% real discount rate).</li>
        </ul>
      </div>

      <h2>2. Why This Matters Now (Empirical 2025–2026 Australian Baseline)</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Australian Benchmark</th><th class="num">Value</th><th>Source / Policy Relevance</th></tr></thead>
          <tbody>
            <tr><td>Registered Rigid Commercial Trucks</td><td class="num">655,000</td><td>BITRE (2025–26): 258k light + 397k heavy rigid stock</td></tr>
            <tr><td>Addressable New Rigid Cab-Chassis</td><td class="num">30,500 / yr</td><td>TIC T-Mark (2025) &gt;3.5t excluding prime movers &amp; vans</td></tr>
            <tr><td>Annual Natural Disaster Cost</td><td class="num">$38B / yr</td><td>NEMA / Deloitte (rising to $73B–$94B/yr by 2060)</td></tr>
            <tr><td>Fire &amp; SES Emergency Incidents</td><td class="num">574,023 / yr</td><td>RoGS (2026): 472,361 fire + 101,662 storm/flood events</td></tr>
            <tr><td>On-Farm Horticulture Produce Loss</td><td class="num">$2.5B / yr</td><td>Hort Innovation / AAP (Apr 2026): 1,000,000 tonnes/yr</td></tr>
            <tr><td>Local Government &amp; Protected Parks</td><td class="num">537 / 715</td><td>ALGA councils &amp; CAPAD National Parks (37M ha)</td></tr>
            <tr><td>10c CDS Container Refund Pool</td><td class="num">7.8B / yr</td><td>National CDS benchmark (~$780M/yr refund pool)</td></tr>
          </tbody>
        </table>
      </div>

      <h2>3. The Standard in Plain English</h2>
      <p>Instead of permanently welding a water tank, dental clinic, or cold-room onto a truck frame, the rear tray uses a repeatable <strong>five-layer modular frame</strong> bolted onto standard chassis rails without cutting or welding the OEM truck frame. Mission pods slide onto a central <strong>floating 48 V DC Extra-Low-Voltage spine</strong> (below the 60 V DC shock ceiling, avoiding hazardous inter-bay AC mains cables). When an old truck reaches end-of-life, the mission pods lift off and mount straight onto the replacement truck &mdash; of <em>any</em> brand.</p>
      <figure class="brief-figure">
        <img src="assets/slides/slide-03.jpg" alt="Exploded 5-layer mechanical architecture diagram showing chassis adapters, subframe, utility spine, 3x2 rack cage, and active crown" loading="lazy">
        <figcaption>Exploded 5-layer architecture (Slide 3 of 15) — see <a href="media.html">media.html</a> for the full illustrated deck and <a href="architecture.html">architecture.html</a> for the interactive 3×2 bay configurator.</figcaption>
      </figure>

      <h2>4. Public Benefit-Cost Ratios (10-Year DCF at 7.0% Real Discount Rate, AUD)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Flagship Public / Sector Deployment</th>
              <th class="num">Status-Quo Capex</th>
              <th class="num">Modular Cost</th>
              <th class="num">Upfront (Saving)</th>
              <th class="num">Payback</th>
              <th class="num">10-Yr NPV Savings</th>
              <th class="num">BCR</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>1. Off-Grid Campground + Brigade CDS (15 camps)</td><td class="num">$680,000</td><td class="num">$415,000</td><td class="num">($265,000)</td><td class="num">0.0 yrs</td><td class="num">$1,711,858</td><td class="num"><strong>5.12×</strong></td></tr>
            <tr><td>2. Regional Shire Fleet (6 modular vs 10 trucks)</td><td class="num">$3,200,000</td><td class="num">$2,450,000</td><td class="num">($750,000)</td><td class="num">0.0 yrs</td><td class="num">$3,454,079</td><td class="num"><strong>2.41×</strong></td></tr>
            <tr><td>3. Horticulture Cold-Chain Loop (1 truck + 6 pods)</td><td class="num">$180,000</td><td class="num">$395,000</td><td class="num">$215,000</td><td class="num">0.8 yrs</td><td class="num">$1,625,178</td><td class="num"><strong>5.11×</strong></td></tr>
            <tr><td>4. Rural Outreach Dental &amp; Primary Health</td><td class="num">$620,000</td><td class="num">$385,000</td><td class="num">($235,000)</td><td class="num">0.0 yrs</td><td class="num">$1,520,315</td><td class="num"><strong>4.95×</strong></td></tr>
            <tr><td>5. Sacrificial Connector &amp; R2R Seal Kit (50 trucks)</td><td class="num">&mdash;</td><td class="num">$18,500</td><td class="num">$18,500</td><td class="num">0.2 yrs</td><td class="num">$768,141</td><td class="num"><strong>42.52×</strong></td></tr>
            <tr><td>6. Warranty &amp; Custody Demarcation (100-pod pool)</td><td class="num">&mdash;</td><td class="num">$110,000</td><td class="num">$110,000</td><td class="num">1.2 yrs</td><td class="num">$557,240</td><td class="num"><strong>6.07×</strong></td></tr>
            <tr style="background:#e9f4ef;font-weight:700;"><td>Portfolio Total / Weighted BCR</td><td class="num">$4,680,000</td><td class="num">$3,773,500</td><td class="num">($906,500)</td><td class="num">0.0 yrs</td><td class="num">$9,636,812</td><td class="num"><strong>3.55×</strong></td></tr>
          </tbody>
        </table>
      </div>
      <p style="font-size:0.78rem;color:var(--muted);margin-top:0.35rem;">Source: <span class="mono">4_Risk_Mitigation_BCR</span> worksheet (available in <a href="models.html">Interactive Excel Explorer</a>). Simple Payback = 0.0 yrs when Modular Capex is lower than Status-Quo Capex.</p>

      <h2>5. Practical Policy &amp; Co-Procurement Levers (No Megaproject Required)</h2>
      <ol style="padding-left:1.3rem;">
        <li><strong>Anchor Consortium Pre-Orders (34–47 Trucks):</strong> Aggregating orders across 3–5 councils, national park authorities, and emergency agencies clears the commercial Track B break-even threshold (<strong>47 trucks</strong> at 10-pod launch, or <strong>34 trucks</strong> at 15-pod council/campground circuit, post 43.5% R&amp;DTI).</li>
        <li><strong>Standardised Heavy-Vehicle Approval Pathway:</strong> Aligns with existing <strong>NHVR VSB6</strong> (including Code R1 lifting systems) and the <strong>August 2026 HVNL</strong> framework &mdash; avoiding bespoke state-by-state truck modifications.</li>
        <li><strong>Existing Federal R&amp;D &amp; Green Finance Programs:</strong> Eligible under existing <strong>43.5% refundable AU R&amp;DTI</strong> (&lt;$20M turnover), optional <strong>$750k CRC-P</strong> collaborative grant, and Australia&rsquo;s <strong>$18.7B Green Treasury Bonds / ASFI Taxonomy</strong> (~45 bps concessional &ldquo;greenium&rdquo;, modelled $194.4M 7-yr interest savings).</li>
        <li><strong>Zero-Royalty Volunteer &amp; Education Commons:</strong> Natural persons, volunteer RFS/SES brigades, Landcare/Coastcare groups, and TAFE/university cohorts participate under <strong>Tier M0 ($0 royalty)</strong>. Regional SME and First Nations fabricators build certified pods under Tier M1 (~2% royalty).</li>
      </ol>

      <h2>6. Commercial Governance &amp; Strict IP Boundaries</h2>
      <p>Copyright &copy; 2026 Timothy Charles Holborn. The Transport Cassettes specification is available under <strong>either</strong> verbatim <a href="LICENSE">CC BY-NC-ND 4.0</a> (for evaluation, public inspection, and non-commercial use) <strong>or</strong> a separate written commercial licence priced on the reconciled 2027&ndash;2036 NPV / Stage-Gate <code class="inline">rNPV</code> model (<strong>$25.55M AUD</strong> Day-0 <code class="inline">rNPV</code>; <strong>$108.98M AUD</strong> executed Base 10-Yr NPV @ 10% WACC &mdash; see <a href="LICENSE-COMMERCIAL.md">LICENSE-COMMERCIAL.md</a>).</p>
      <p><strong>Explicit Background IP Exclusion:</strong> QualiaDB, Webizen, VibeScript, Etalon, Webizen AI Synth, Aether, Poet, Hypermedia-Production, QAP Compiler, the <code class="inline">.q42</code>/<code class="inline">.10d</code>/<code class="inline">.hmc</code>/<code class="inline">.qap</code>/<code class="inline">.qar</code> engines, and bundled demonstration WASM runtimes are <strong>explicitly excluded</strong> from any Transport Cassettes commercial licence or buyout. They remain separately owned and licensed.</p>

      <div class="no-print" style="margin-top:1.5rem;padding-top:1rem;border-top:1px solid var(--border);display:flex;flex-wrap:wrap;gap:0.55rem;">
        <a class="btn btn-dark btn-sm" href="models.html">Explore 16 Excel Sheets</a>
        <a class="btn btn-outline btn-sm" href="economics.html">Economics &amp; NPV Simulator</a>
        <a class="btn btn-outline btn-sm" href="sdg-impact.html">UN SDG Flywheel</a>
        <a class="btn btn-outline btn-sm" href="onboarding.html">SME &amp; Builder Kit</a>
        <a class="btn btn-outline btn-sm" href="documents.html">All 6 Word Specs</a>
        <a class="btn btn-outline btn-sm" href="downloads/Universal_Modular_Truck_Architecture.pdf" download>Download 15-Slide PDF</a>
      </div>
    </article>
  </div>
</section>
"""
    return render_shell("2-Min Parliamentary Brief", "brief.html", body)


def build_architecture_page() -> str:
    body = """
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">Interface Control Document · L0–L4 Mechanical &amp; Electrical Stack</p>
    <h1>Rack Architecture, 48 V DC Utility Backplane &amp; CAD Assets</h1>
    <p>Anchored on reference profile <strong style="color:#fff;">REF-PLT-01 (Isuzu NQS 80-175 4×4 Crew, 8.0 t GVM)</strong> while remaining strictly OEM-agnostic via Layer-0 chassis rail adapters and repeatable 1,070 mm bay slices.</p>
  </div>
</section>

<section class="section">
  <div class="container grid-2">
    <figure class="cad-figure">
      <img src="assets/cad/modular-rack-3x2.png" alt="3x2 modular rear-tray rack isometric diagram" width="1200" height="760">
      <figcaption>
        <span><strong>modular-rack-3x2.10d</strong> · 1,022 tris · 497 verts · CRC-32C pass</span>
        <a class="btn btn-outline btn-sm" href="assets/cad/modular-rack-3x2.10d" download>Download .10d</a>
      </figcaption>
    </figure>
    <figure class="cad-figure">
      <img src="assets/cad/plinth-std-1x1.png" alt="PLINTH-STD-1X1 universal 2U base plinth isometric diagram" width="1200" height="760">
      <figcaption>
        <span><strong>plinth-std-1x1.10d</strong> · 318 tris · 161 verts · CRC-32C pass</span>
        <a class="btn btn-outline btn-sm" href="assets/cad/plinth-std-1x1.10d" download>Download .10d</a>
      </figcaption>
    </figure>
  </div>
  <div class="container" style="margin-top:0.9rem;">
    <div class="callout slate">
      <strong>Synth Rendering Note:</strong> Both <code class="inline">.10d</code> v2 holographic containers and <code class="inline">transport-cassettes.hmc</code> (59,075 B) passed <code class="inline">synth_verify_outputs</code> (<code class="inline">crc32c_valid: true</code>, <code class="inline">strict_replay_verified: true</code>). Previews above are z-buffered isometric renders projected from the exact parametric geometry in <code class="inline">recipes/modular_rack_3x2.vibe</code>; the installed Synth native Vulkan offscreen previewer currently reports <code class="inline">EXPERIMENTAL_RAY_QUERY</code> on RTX 5070 hardware.
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Dimensional Plan Drawing — 3×2 Bay Grid &amp; Central Spine</h2>
        <p>Plan view coordinates (mm) for the 1,000 × 920 mm bay footprint, 1,070 mm longitudinal bay-slice pitch, and 220 mm floating 48 V DC ELV utility spine.</p>
      </div>
    </div>
    <div class="chart-box">
      <svg viewBox="0 0 920 340" role="img" aria-label="Dimensional plan view of the 3x2 modular rear-tray rack">
        <rect x="0" y="0" width="920" height="340" fill="#f7f9f8"/>
        <!-- Outer Deck -->
        <rect x="110" y="55" width="660" height="230" fill="#e6ecef" stroke="#10202e" stroke-width="2.5"/>
        <!-- Central Spine -->
        <rect x="122" y="156" width="636" height="28" fill="#d97706" stroke="#10202e" stroke-width="1.5"/>
        <text x="440" y="174" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700" fill="#fff">LAYER 2 · CENTRAL 48 V DC ELV UTILITY SPINE (220 mm · Y = -110 to +110 mm)</text>
        <!-- Left Bays -->
        <rect x="130" y="68" width="194" height="80" fill="#e4f3ec" stroke="#1f6f50" stroke-width="2"/>
        <text x="227" y="102" text-anchor="middle" font-family="ui-monospace, monospace" font-size="13" font-weight="700" fill="#10202e">B1-L</text>
        <text x="227" y="122" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">1,000 × 920 mm</text>
        <rect x="343" y="68" width="194" height="80" fill="#ffffff" stroke="#10202e" stroke-width="1.5" stroke-dasharray="6 3"/>
        <text x="440" y="102" text-anchor="middle" font-family="ui-monospace, monospace" font-size="13" font-weight="700" fill="#10202e">B2-L</text>
        <text x="440" y="122" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">Over-axle mid-bay</text>
        <rect x="556" y="68" width="194" height="80" fill="#e6f0fa" stroke="#1d5d9b" stroke-width="2"/>
        <text x="653" y="102" text-anchor="middle" font-family="ui-monospace, monospace" font-size="13" font-weight="700" fill="#10202e">B3-L</text>
        <text x="653" y="122" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">1,000 × 920 mm</text>
        <!-- Right Bays -->
        <rect x="130" y="192" width="194" height="80" fill="#ffffff" stroke="#10202e" stroke-width="1.5" stroke-dasharray="6 3"/>
        <text x="227" y="226" text-anchor="middle" font-family="ui-monospace, monospace" font-size="13" font-weight="700" fill="#10202e">B1-R</text>
        <text x="227" y="246" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">1,000 × 920 mm</text>
        <rect x="343" y="192" width="194" height="80" fill="#fceceb" stroke="#a63428" stroke-width="2"/>
        <text x="440" y="226" text-anchor="middle" font-family="ui-monospace, monospace" font-size="13" font-weight="700" fill="#10202e">B2-R</text>
        <text x="440" y="246" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">Over-axle mid-bay</text>
        <rect x="556" y="192" width="194" height="80" fill="#ffffff" stroke="#10202e" stroke-width="1.5" stroke-dasharray="6 3"/>
        <text x="653" y="226" text-anchor="middle" font-family="ui-monospace, monospace" font-size="13" font-weight="700" fill="#10202e">B3-R</text>
        <text x="653" y="246" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">1,000 × 920 mm</text>
        <!-- Dimension lines -->
        <line x1="110" y1="32" x2="770" y2="32" stroke="#10202e" stroke-width="1.5"/>
        <line x1="110" y1="24" x2="110" y2="48" stroke="#10202e" stroke-width="1.2"/>
        <line x1="770" y1="24" x2="770" y2="48" stroke="#10202e" stroke-width="1.2"/>
        <text x="440" y="25" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700" fill="#10202e">3,300 mm TOTAL DECK LENGTH (3 × 1,070 mm bay-slice pitch)</text>
        <line x1="802" y1="55" x2="802" y2="285" stroke="#10202e" stroke-width="1.5"/>
        <line x1="785" y1="55" x2="812" y2="55" stroke="#10202e" stroke-width="1.2"/>
        <line x1="785" y1="285" x2="812" y2="285" stroke="#10202e" stroke-width="1.2"/>
        <text x="845" y="170" text-anchor="middle" transform="rotate(90 845 170)" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700" fill="#10202e">2,160 mm WIDTH</text>
        <text x="60" y="174" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" font-weight="700" fill="#10202e">CAB ←</text>
        <text x="440" y="318" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">Bottom-center optical fiducial &amp; ZIF keep-alive datum: (500, 460, 0) mm  |  1U vertical slot pitch = 50 mm  |  24 mm hardened shear pins</text>
      </svg>
    </div>
  </div>
</section>

<section class="section">
  <div class="container grid-2">
    <div class="card">
      <div class="card-meta">Layer-0 Adapter Classes</div>
      <h3>Multi-OEM Chassis Rail Compatibility</h3>
      <div class="table-wrap" style="margin-top:0.5rem;">
        <table>
          <thead><tr><th>Class</th><th>Rail Width</th><th>Target Platforms</th></tr></thead>
          <tbody>
            <tr><td class="mono">CA-750</td><td>690–760 mm</td><td>Light urban / narrow 4×2 &amp; AWD (narrow N-Series, Canter, Daily)</td></tr>
            <tr><td class="mono">CA-850</td><td>835–865 mm</td><td>REF-PLT-01 NQS 80-175 4×4, F/FX/FY, Hino 500, Fighter (5 mm shim)</td></tr>
            <tr><td class="mono">CA-900</td><td>866–920 mm</td><td>Heavy European / off-highway 6×6 &amp; 8×8 vocational straight-rails</td></tr>
            <tr><td class="mono">CA-ISO</td><td>ISO 668</td><td>Straight-rail intermodal, container-deck &amp; defence platforms</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <div class="card-meta">Layer-2 Safety &amp; Electrical</div>
      <h3>48 V DC ELV Backplane &amp; Interlocks</h3>
      <div class="table-wrap" style="margin-top:0.5rem;">
        <table>
          <thead><tr><th>Parameter</th><th>Specification</th></tr></thead>
          <tbody>
            <tr><td>Primary Bus</td><td class="mono">51.2 V nom (44–58 V DC, &lt;60 V ELV)</td></tr>
            <tr><td>Fault Interruption</td><td class="mono">&gt;20 kA AIC + capacitive pre-charge</td></tr>
            <tr><td>Clamping Stroke</td><td class="mono">25 mm active over-center cam-clamp</td></tr>
            <tr><td>Cold-Switch Pilot</td><td class="mono">Make-last / break-first (&le;2 ms disconnect)</td></tr>
            <tr><td>Safety Loop</td><td class="mono">Dual-channel ISO 13849-1 PL d</td></tr>
            <tr><td>Regulatory Mapping</td><td>NHVR VSB6 (incl. Code R1) &amp; Aug 2026 HVNL</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
  <div class="container" style="margin-top:1.25rem;display:flex;flex-wrap:wrap;gap:0.75rem;">
    <a class="btn btn-dark" href="docs/rack-system-specification.html">Read Complete Rack System Specification →</a>
    <a class="btn btn-outline" href="onboarding.html">SME / OEM Onboarding &amp; Gate 4 SHACL →</a>
    <a class="btn btn-outline" href="assets/cad/transport-cassettes.hmc" download>Download Sealed HMC Package (59 KB)</a>
  </div>
</section>

<section class="section" id="bay-configurator">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Interactive 3×2 Modular Bay Configurator</h2>
        <p>Click any bay slot (<span class="mono">B1-L</span> to <span class="mono">B3-R</span>) to assign a certified cartridge SKU. Computes live dry/wet mass, 48 V DC electrical draw, longitudinal/lateral centre-of-gravity offset, and W3C WoT JSON-LD / N3 manifest.</p>
      </div>
      <div class="chip-row" style="margin:0;">
        <button type="button" class="btn btn-outline btn-sm" data-preset="resilience">Disaster Resilience</button>
        <button type="button" class="btn btn-outline btn-sm" data-preset="outreach">Remote Health</button>
        <button type="button" class="btn btn-outline btn-sm" data-preset="council">Council Works</button>
      </div>
    </div>

    <div class="configurator-grid">
      <div>
        <div class="rack-diagram">
          <div class="rack-header">
            <span>CAB ← FORWARD (-X)</span>
            <span>REF-PLT-01 · 3,300 × 2,160 mm</span>
            <span>AFT (+X) →</span>
          </div>
          <div id="cfg-rack-grid" class="rack-rows"></div>
        </div>
        <div class="stat-grid" style="margin-top:0.9rem;">
          <div class="stat-tile"><div class="k">Bays Filled</div><div class="v" id="cfg-filled">—</div></div>
          <div class="stat-tile"><div class="k">Dry Mass</div><div class="v" id="cfg-dry">—</div></div>
          <div class="stat-tile"><div class="k">Wet Max Mass</div><div class="v" id="cfg-wet">—</div></div>
          <div class="stat-tile"><div class="k">48 V DC Load</div><div class="v" id="cfg-power">—</div></div>
          <div class="stat-tile" style="grid-column:span 2;"><div class="k">Payload CG Offset <span id="cfg-balance-badge" class="badge badge-green" style="margin-left:0.4rem;">—</span></div><div class="v" id="cfg-cg">—</div></div>
        </div>
      </div>

      <div class="card">
        <label class="field-label" for="cfg-sku-select">Assign cartridge to bay <span id="cfg-selected-bay" class="badge badge-amber">B1-L</span></label>
        <select id="cfg-sku-select"></select>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-top:0.9rem;gap:0.5rem;flex-wrap:wrap;">
          <div class="chip-row" style="margin:0;">
            <button type="button" class="tab-btn is-active" data-manifest-mode="jsonld">JSON-LD WoT</button>
            <button type="button" class="tab-btn" data-manifest-mode="n3">N3 Graph</button>
          </div>
          <button type="button" id="cfg-copy-btn" class="btn btn-outline btn-sm">Copy manifest</button>
        </div>
        <pre id="cfg-manifest" style="max-height:265px;overflow:auto;"></pre>
      </div>
    </div>
  </div>
</section>
"""
    return render_shell("Architecture & CAD", "architecture.html", body, extra_scripts=["js/configurator.js"])


def build_onboarding_page() -> str:
    body = """
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">Developer &amp; Manufacturer Onboarding Kit · PLINTH-STD-1X1</p>
    <h1>Build, Certify &amp; Attest Compatible Cartridges</h1>
    <p>Decoupling the standardised lower base plinth (<span class="mono">1,000 × 920 × 100 mm / 2U</span>) and sacrificial 48 V DC bulkhead lowers bespoke body NRE from <strong style="color:#fff;">~$1.5M AUD</strong> to <strong style="color:#fff;">~$20k–$30k AUD</strong>.</p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Four-Tier Manufacturer &amp; Commons Participation</h2>
        <p>Preserving the author's moral and material interests under <span class="mono">CC BY-NC-ND 4.0</span> while keeping non-commercial community and emergency fabrication royalty-free.</p>
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Tier</th><th>Participant Group</th><th class="num">Royalty</th><th>Key Pathway &amp; Terms</th></tr></thead>
        <tbody>
          <tr><td><span class="badge badge-green">Tier M0</span></td><td>Community Commons, Volunteer RFS/SES Brigades, Landcare/Coastcare, TAFE/Universities</td><td class="num">$0 (0%)</td><td>CC BY-NC-ND 4.0 + Commons Exemption (ICESCR Art. 15); scratch-build via open <span class="mono">JIG-PLN-1X1</span></td></tr>
          <tr><td><span class="badge badge-blue">Tier M1</span></td><td>Regional SME &amp; First Nations Certified Fabricators</td><td class="num">~2.0%</td><td>Flat onboarding kit + commercial royalty; drop-on CMM-verified plinth assembly</td></tr>
          <tr><td><span class="badge badge-amber">Tier M2</span></td><td>Domain-Specialist Equipment OEMs (pumps, dialysis, cold-chain)</td><td class="num">2.5%–3.0%</td><td>Turnkey mission cartridges with <span class="mono">IOT-CRG-NODE</span> &amp; SHACL certification</td></tr>
          <tr><td><span class="badge">Tier M3</span></td><td>Commercial Cab-Chassis OEMs &amp; Heavy Body Builders</td><td class="num">3.0%–4.0%</td><td>Rack/spine integration, native infotainment &amp; factory warranty attribution</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Four-Gate Bench Certification Protocol</h2>
        <p>Every newly assembled cartridge completes three physical bench gates plus Gate 4 cryptographic &amp; semantic verification prior to dispatch.</p>
      </div>
    </div>
    <div class="grid-2">
      <div class="card">
        <div class="card-meta">Gate 1 · Mechanical</div>
        <h3>Jig &amp; Mass/CG Audit (<span class="mono">JIG-PLN-1X1</span>)</h3>
        <p>4-pin 24 mm floor seating with zero bind, 25 mm active cam-clamp draw-in stroke, calibrated 4-cell tare/CG audit (<span class="mono">|CG_offset| &le; 40 mm</span> for rotary-wing <span class="mono">AIR-HEL-*</span>), and 1.5–3.0 kN break-away shear studs.</p>
      </div>
      <div class="card">
        <div class="card-meta">Gate 2 · Electrical</div>
        <h3>48 V DC Isolation &amp; Cold-Switch</h3>
        <p>500 V DC insulation test exceeding <strong>5.0 M&Omega; dry</strong> (1.0 M&Omega; damp), PE structural bond &lt;0.1 &Omega;, pre-charge inrush verification, and &le;2 ms Make-Last / Break-First pilot disconnect.</p>
      </div>
      <div class="card">
        <div class="card-meta green">Gate 3 · WoT Physics</div>
        <h3>Probity-by-Physics Self-Test</h3>
        <p><span class="mono">runSealIntegrityCheck</span> (&le;15 Pa/min decay), onboard insulation check, and 15-min hydrostatic/pneumatic hold (6 bar water / 10 bar air, &lt;0.5% drop, zero drip in 5 mL drain).</p>
      </div>
      <div class="card">
        <div class="card-meta blue">Gate 4 · QualiaDB</div>
        <h3><span class="mono">verify-graph</span> &amp; SHACL / N3Logic</h3>
        <p>Strict RDFC verification against <span class="mono">cartridge-shapes.ttl</span>: confirms adhesive-free seals, zero proprietary parts-pairing DRM, offline service manual manifest, and warranty domain bindings.</p>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Live Gate 4 QualiaDB SHACL Validator (In-Browser WASM)</h2>
        <p>Runs real <code class="inline">validate_shacl_json_wasm</code> directly inside your browser — toggle between the compliant <code class="inline">SDG-WTR-ATM</code> payload and a non-compliant DRM/overload payload or edit any triple.</p>
      </div>
      <span id="shacl-ttl-status" class="badge badge-blue">Compiling cartridge-shapes.ttl…</span>
    </div>
    <div class="lab-panel">
      <div class="chip-row" style="margin-top:0;">
        <button type="button" class="btn btn-green btn-sm" data-shacl-preset="pass">Load PASS: SDG-WTR-ATM</button>
        <button type="button" class="btn btn-outline btn-sm" data-shacl-preset="fail">Load FAIL: DRM &amp; Mass Violations</button>
        <button type="button" class="btn btn-dark btn-sm" id="shacl-run-btn">Run Gate 4 Validation</button>
      </div>
      <label class="field-label" for="shacl-input">Cartridge N3 Manifest Payload</label>
      <textarea id="shacl-input" class="code-input" spellcheck="false"></textarea>
      <div id="shacl-output" style="margin-top:0.9rem;"></div>
    </div>
    <div style="margin-top:1.1rem;display:flex;flex-wrap:wrap;gap:0.75rem;">
      <a class="btn btn-dark" href="docs/onboarding-kit-specification.html">Read Full Onboarding Kit Specification →</a>
      <a class="btn btn-outline" href="sdg-impact.html">UN SDG Flywheel &amp; Tiers →</a>
      <a class="btn btn-outline" href="ontology/cartridge-shapes.ttl" download>Download cartridge-shapes.ttl</a>
    </div>
  </div>
</section>
"""
    return render_shell("Onboarding & SHACL", "onboarding.html", body, extra_scripts=["js/qualia-lab.js"])


def build_economics_page() -> str:
    body = """
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">Public Benefit-Cost Ratios · Commercial Business Proposition (AUD)</p>
    <h1>Economics, Taxpayer BCR, AU R&amp;DTI &amp; NPV</h1>
    <p>Combining public-interest 10-year Benefit-Cost Ratios (7.0% real discount rate) with commercial Track A/B/C/C+ break-even and Day-0 Stage-Gate <code class="inline">rNPV</code> valuation under December 2026 ATO rules.</p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Public Risk-Mitigation Benefit-Cost Ratios (7.0% Real Discount Rate)</h2>
        <p>Exact figures from the <span class="mono">4_Risk_Mitigation_BCR</span> worksheet across six flagship Australian deployments.</p>
      </div>
      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
        <a class="btn btn-outline btn-sm" href="brief.html">2-Min Parliamentary Brief →</a>
        <a class="btn btn-outline btn-sm" href="sdg-impact.html">UN SDG Flywheel →</a>
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Flagship Deployment</th>
            <th class="num">Status-Quo Capex</th>
            <th class="num">Modular Cost</th>
            <th class="num">Upfront (Saving)</th>
            <th class="num">Payback</th>
            <th class="num">10-Yr NPV Savings</th>
            <th class="num">BCR</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>1. Off-Grid Campground + Brigade CDS (15 camps)</td><td class="num">$680,000</td><td class="num">$415,000</td><td class="num">($265,000)</td><td class="num">0.0 yrs</td><td class="num">$1,711,858</td><td class="num"><strong>5.12×</strong></td></tr>
          <tr><td>2. Regional Shire Fleet (6 modular vs 10 trucks)</td><td class="num">$3,200,000</td><td class="num">$2,450,000</td><td class="num">($750,000)</td><td class="num">0.0 yrs</td><td class="num">$3,454,079</td><td class="num"><strong>2.41×</strong></td></tr>
          <tr><td>3. Horticulture Cold-Chain Loop (1 truck + 6 pods)</td><td class="num">$180,000</td><td class="num">$395,000</td><td class="num">$215,000</td><td class="num">0.8 yrs</td><td class="num">$1,625,178</td><td class="num"><strong>5.11×</strong></td></tr>
          <tr><td>4. Rural Outreach Dental &amp; Primary Health</td><td class="num">$620,000</td><td class="num">$385,000</td><td class="num">($235,000)</td><td class="num">0.0 yrs</td><td class="num">$1,520,315</td><td class="num"><strong>4.95×</strong></td></tr>
          <tr><td>5. Sacrificial Connector &amp; R2R Seal Kit (50 trucks)</td><td class="num">&mdash;</td><td class="num">$18,500</td><td class="num">$18,500</td><td class="num">0.2 yrs</td><td class="num">$768,141</td><td class="num"><strong>42.52×</strong></td></tr>
          <tr><td>6. Warranty &amp; Custody Demarcation (100-pod pool)</td><td class="num">&mdash;</td><td class="num">$110,000</td><td class="num">$110,000</td><td class="num">1.2 yrs</td><td class="num">$557,240</td><td class="num"><strong>6.07×</strong></td></tr>
          <tr style="background:#e9f4ef;font-weight:700;"><td>Portfolio Total / Weighted BCR</td><td class="num">$4,680,000</td><td class="num">$3,773,500</td><td class="num">($906,500)</td><td class="num">0.0 yrs</td><td class="num">$9,636,812</td><td class="num"><strong>3.55×</strong></td></tr>
        </tbody>
      </table>
    </div>
  </div>
</section>

<section class="section" id="econ-simulator">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Live VibeScript WASM Break-Even Simulator</h2>
        <p>Adjust commercial execution track, average pods per launch truck, pre-ordered fleet size, and the 43.5% refundable AU R&amp;DTI cash offset. Every surplus figure is compiled and evaluated live by <code class="inline">vibe_wasm</code> (<code class="inline">CompiledCell</code>).</p>
      </div>
      <span id="sim-vibe-badge" class="badge badge-amber">Loading VibeScript WASM…</span>
    </div>

    <div class="grid-2" style="align-items:start;">
      <div class="lab-panel">
        <label class="field-label" for="sim-track">Execution Track</label>
        <select id="sim-track">
          <option value="trackB" selected>Track B — Turnkey Co-Manufacturing JV (Recommended)</option>
          <option value="trackC">Track C — Full In-House Scale Facility</option>
          <option value="trackCPlus">Track C+ — Full Scale + $750k CRC-P Grant</option>
          <option value="trackA">Track A — Pure Asset-Light IP Steward</option>
        </select>

        <div style="margin-top:1rem;">
          <label class="field-label" for="sim-pods">Launch Bundle Density: <span id="sim-pods-val" class="mono">10 pods/truck</span></label>
          <input type="range" id="sim-pods" min="6" max="18" step="1" value="10">
        </div>

        <div style="margin-top:1rem;">
          <label class="field-label" for="sim-trucks">Pre-Ordered Fleet Size: <span id="sim-trucks-val" class="mono">47 trucks</span></label>
          <input type="range" id="sim-trucks" min="10" max="250" step="1" value="47">
        </div>

        <label style="display:flex;align-items:center;gap:0.5rem;margin-top:1rem;font-size:0.86rem;font-weight:600;cursor:pointer;">
          <input type="checkbox" id="sim-rdti" checked style="width:auto;">
          Apply 43.5% Refundable AU R&amp;DTI Offset (&lt;$20M turnover)
        </label>

        <div style="margin-top:1rem;">
          <div style="font-size:0.74rem;font-weight:700;text-transform:uppercase;color:var(--muted);margin-bottom:0.25rem;">Live VibeScript CompiledCell Expression</div>
          <pre id="sim-vibe-expr" style="margin:0;"></pre>
        </div>
      </div>

      <div>
        <div class="stat-grid" style="margin-bottom:1rem;">
          <div class="stat-tile"><div class="k">Contribution Margin / Truck</div><div class="v" id="sim-cm">—</div></div>
          <div class="stat-tile"><div class="k">Net Capital + 18m OH</div><div class="v" id="sim-cap">—</div></div>
          <div class="stat-tile"><div class="k">Break-Even Threshold</div><div class="v" id="sim-be">—</div></div>
          <div class="stat-tile"><div class="k">Total Modular Revenue</div><div class="v" id="sim-rev">—</div></div>
          <div class="stat-tile" style="grid-column:span 2;"><div class="k">Net Cash Surplus / (Shortfall)</div><div class="v" id="sim-surplus" style="font-size:1.35rem;">—</div></div>
        </div>
        <div id="sim-chart" class="chart-box"></div>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Verified Master Break-Even Matrix &amp; 10-Year DCF Scenarios</h2>
        <p>Exact figures extracted from the Commercial Business Proposition &amp; AU R&amp;DTI Excel model (AUD, 10.0% WACC).</p>
      </div>
    </div>
    <div class="grid-2">
      <div class="table-wrap">
        <table>
          <thead><tr><th>Launch Bundle</th><th class="num">Rev / Truck</th><th class="num">Track B (Net)</th><th class="num">Track C+</th><th class="num">Track A (Net)</th></tr></thead>
          <tbody>
            <tr><td>6-Pod Single-Fill (1.0×)</td><td class="num">$178,500</td><td class="num">69</td><td class="num">84</td><td class="num">295</td></tr>
            <tr><td><strong>10-Pod Standard Launch (1.67×)</strong></td><td class="num"><strong>$264,500</strong></td><td class="num"><strong>47</strong></td><td class="num"><strong>57</strong></td><td class="num"><strong>209</strong></td></tr>
            <tr><td>15-Pod Council Circuit (2.5×)</td><td class="num">$372,000</td><td class="num">34</td><td class="num">41</td><td class="num">153</td></tr>
            <tr><td>18-Pod Multi-Season Pool (3.0×)</td><td class="num">$436,500</td><td class="num">29</td><td class="num">35</td><td class="num">132</td></tr>
          </tbody>
        </table>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>10-Year Scenario (10% WACC)</th><th class="num">Trucks / Pods</th><th class="num">NPV (AUD)</th><th class="num">IRR</th><th class="num">Payback</th></tr></thead>
          <tbody>
            <tr><td>Conservative Niche</td><td class="num">7,850 / 131,399</td><td class="num">$39.42M</td><td class="num">63.5%</td><td class="num">3.63 yr</td></tr>
            <tr><td><strong>Vocational Base Case</strong></td><td class="num"><strong>16,400 / 295,200</strong></td><td class="num"><strong>$109.95M</strong></td><td class="num"><strong>112.2%</strong></td><td class="num"><strong>2.10 yr</strong></td></tr>
            <tr><td>UN SDG Open Expansion</td><td class="num">26,400 / 603,625</td><td class="num">$230.26M</td><td class="num">149.6%</td><td class="num">1.54 yr</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div style="margin-top:1.1rem;display:flex;flex-wrap:wrap;gap:0.75rem;">
      <a class="btn btn-dark" href="docs/commercial-proposition-incentives.html">Read Full Commercial Proposition →</a>
      <a class="btn btn-outline" href="docs/market-valuation-fleet-sizing.html">Market Valuation &amp; BCR →</a>
      <a class="btn btn-outline" href="models.html">Explore All Excel Sheets →</a>
    </div>
  </div>
</section>

<section class="section" id="npv-valuation">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Day-0 Idea rNPV, Commercial Licensing Basis &amp; Stage-Gate Valuation</h2>
        <p>This ecosystem is licensed under <strong>either</strong> verbatim <a href="LICENSE">CC BY-NC-ND 4.0</a> (matching <code class="inline">mediaprophet/qualiaDB/LICENSE</code>) <strong>or</strong> a separate written commercial licence / buyout anchored on the reconciled 2027–2036 post-tax cash-flow NPV and Day-0 Stage-Gate <code class="inline">rNPV</code> model (<a href="LICENSE-COMMERCIAL.md">LICENSE-COMMERCIAL.md</a>).</p>
      </div>
      <a class="btn btn-outline btn-sm" href="LICENSE-COMMERCIAL.md">View Commercial Terms</a>
    </div>

    <div class="callout" style="margin-bottom:1.25rem;">
      <strong>Explicit Background &amp; Platform IP Exclusion:</strong> Any commercial licence, option, OEM agreement, or buyout priced on the Transport Cassettes NPV / Stage-Gate <code class="inline">rNPV</code> valuation applies <strong>solely to the Transport Cassettes mechanical, electrical, and cartridge interface specifications</strong> (1,000 × 920 mm 3×2 rack, <code class="inline">PLINTH-STD-1X1</code>, Layer 0–4 48 V DC backplane). <strong>QualiaDB, Webizen, VibeScript, Etalon, Webizen AI Synth, Aether, Poet, Hypermedia-Production, QAP Compiler</strong>, the <code class="inline">.q42</code>/<code class="inline">NQuin48</code>/<code class="inline">.10d</code>/<code class="inline">.hmc</code>/<code class="inline">.qap</code>/<code class="inline">.qar</code> container and runtime architectures, and the bundled WASM/JS runtimes are <strong>explicitly excluded</strong>, remain separately owned and governed under their own <code class="inline">CC BY-NC-ND 4.0</code> licences, and require separate commercial agreements. Any <code class="inline">.q42</code> telemetry/ESG subscription line in the model represents downstream per-pod runtime service fees, not a sale or transfer of QualiaDB, Webizen, or VibeScript.
    </div>

    <div class="table-wrap" style="margin-bottom:1.25rem;">
      <table>
        <thead>
          <tr>
            <th>Valuation Lens &amp; Discount Method</th>
            <th class="num">Conservative AU (7,850 Trucks)</th>
            <th class="num">Base Vocational AU (16,400 Trucks)</th>
            <th class="num">UN SDG Federation (26,400 Trucks)</th>
            <th class="num">Probability-Weighted EV</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>A. Day-0 Pre-Prototype &ldquo;Idea&rdquo; rNPV</strong><br><span style="font-size:0.76rem;color:var(--muted);">Staged Gates: 75% × 65% × 55% = 26.8% launch prob @ 10% WACC, 10-Yr only</span></td>
            <td class="num">$10,908,287</td>
            <td class="num">$28,172,970</td>
            <td class="num">$56,737,484</td>
            <td class="num"><strong>$25,551,771 AUD</strong></td>
          </tr>
          <tr>
            <td><strong>B. Venture-Discounted Idea NPV (30.0% VC WACC)</strong><br><span style="font-size:0.76rem;color:var(--muted);">100% single-path cash flows, 10-Yr only</span></td>
            <td class="num">$12,670,000</td>
            <td class="num"><strong>$33,694,318 AUD</strong></td>
            <td class="num">$65,200,000</td>
            <td class="num">~$30.0M AUD</td>
          </tr>
          <tr>
            <td><strong>C. Executed 10-Year Operating NPV (10.0% WACC)</strong><br><span style="font-size:0.76rem;color:var(--muted);">Years 0–10 only; assumes zero residual value after 2036</span></td>
            <td class="num"><strong>$44,593,313 AUD</strong><br><span style="font-size:0.72rem;color:var(--muted);">80.5% IRR</span></td>
            <td class="num"><strong>$108,983,775 AUD</strong><br><span style="font-size:0.72rem;color:var(--muted);">126.8% IRR</span></td>
            <td class="num"><strong>$215,517,865 AUD</strong><br><span style="font-size:0.72rem;color:var(--muted);">161.1% IRR</span></td>
            <td class="num">$98,826,389 AUD</td>
          </tr>
          <tr>
            <td><strong>D. Executed Full Enterprise NPV (10.0% WACC + TV)</strong><br><span style="font-size:0.76rem;color:var(--muted);">Adds conservative g = 2.5% perpetuity growth after Year 10</span></td>
            <td class="num">$150,780,000 AUD<br><span style="font-size:0.72rem;color:var(--muted);">+$106.18M PV(TV)</span></td>
            <td class="num"><strong>$381,690,000 AUD</strong><br><span style="font-size:0.72rem;color:var(--muted);">+$272.70M PV(TV)</span></td>
            <td class="num">$805,250,000 AUD<br><span style="font-size:0.72rem;color:var(--muted);">+$589.73M PV(TV)</span></td>
            <td class="num">$352,850,000 AUD</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div id="rnpv-explorer" class="grid-2" style="align-items:start;">
      <div class="lab-panel">
        <h3 style="margin-top:0;font-size:1.05rem;">Interactive Stage-Gate Valuation Explorer</h3>
        <div style="margin-top:0.8rem;">
          <label class="field-label" for="rnpv-wacc">Discount Rate (WACC): <span id="rnpv-wacc-val" class="mono">10.0%</span></label>
          <input type="range" id="rnpv-wacc" min="8.5" max="35.0" step="0.5" value="10.0">
        </div>
        <div style="margin-top:0.8rem;">
          <label class="field-label" for="rnpv-p0">Gate 0 Pass Prob (CAD + ≥60 LOIs): <span id="rnpv-p0-val" class="mono">75%</span></label>
          <input type="range" id="rnpv-p0" min="20" max="100" step="5" value="75">
        </div>
        <div style="margin-top:0.8rem;">
          <label class="field-label" for="rnpv-p1">Gate 1 Pass Prob (2 Mules + 48V/.q42): <span id="rnpv-p1-val" class="mono">65%</span></label>
          <input type="range" id="rnpv-p1" min="20" max="100" step="5" value="65">
        </div>
        <div style="margin-top:0.8rem;">
          <label class="field-label" for="rnpv-p2">Gate 2 Pass Prob (42 Binding Orders): <span id="rnpv-p2-val" class="mono">55%</span></label>
          <input type="range" id="rnpv-p2" min="20" max="100" step="5" value="55">
        </div>
        <label style="display:flex;align-items:center;gap:0.5rem;margin-top:0.9rem;font-size:0.86rem;font-weight:600;cursor:pointer;">
          <input type="checkbox" id="rnpv-tv" style="width:auto;">
          Include post-Year-10 Perpetuity Terminal Value (g = 2.5%)
        </label>
        <div class="stat-grid" style="margin-top:0.95rem;">
          <div class="stat-tile"><div class="k">Launch Prob (P0×P1×P2)</div><div class="v" id="rnpv-pl">—</div></div>
          <div class="stat-tile"><div class="k">Expected Staged R&amp;D PV</div><div class="v" id="rnpv-rd-pv">—</div></div>
          <div class="stat-tile"><div class="k">Gate 0 Step-Up</div><div class="v" id="rnpv-g0-delta" style="color:var(--green);">—</div></div>
          <div class="stat-tile"><div class="k">Gate 1 Step-Up</div><div class="v" id="rnpv-g1-delta" style="color:var(--green);">—</div></div>
          <div class="stat-tile"><div class="k">Gate 2 Step-Up</div><div class="v" id="rnpv-g2-delta" style="color:var(--green);">—</div></div>
        </div>
      </div>

      <div>
        <div class="stat-grid" style="margin-bottom:1rem;">
          <div class="stat-tile"><div class="k">Day-0 Idea rNPV (Today)</div><div class="v" id="rnpv-day0" style="font-size:1.3rem;color:var(--amber-dark);">—</div></div>
          <div class="stat-tile"><div class="k">Executed Base Case NPV</div><div class="v" id="rnpv-base-exec" style="font-size:1.3rem;color:var(--green);">—</div></div>
        </div>
        <div id="rnpv-chart" class="chart-box"></div>
      </div>
    </div>

    <div class="grid-2" style="margin-top:1.25rem;">
      <div class="callout slate">
        <strong>1. Protect Day-0 Equity Before Gate 0:</strong> Clearing <code class="inline">OPEN-01</code> (NQS 80-175 Crew CAD/weighbridge check) and securing ≥60 non-binding LOIs for $350,000 lifts modelled <code class="inline">rNPV</code> by <strong>+$8.98M (+35.2%)</strong> before raising external hardware R&amp;D capital.
      </div>
      <div class="callout green">
        <strong>2. Separate Operating NPV from Terminal Value:</strong> Use the 10-year operating NPV (<strong>$108.98M</strong> Base / <strong>$25.55M</strong> Day-0 <code class="inline">rNPV</code>) in OEM royalty negotiations; reserve post-Year-10 Terminal Value (<strong>+$272.70M</strong> PV at 10% WACC) for long-term equity / buyout valuation.
      </div>
    </div>
  </div>
</section>
"""
    return render_shell("Economics & Break-Even", "economics.html", body, extra_scripts=["js/simulator.js"])


def build_sdg_page() -> str:
    years = ["Y1", "Y2", "Y3", "Y4", "Y5", "Y6", "Y7", "Y8", "Y9", "Y10"]
    base_gmv = [52.34, 122.28, 253.48, 419.93, 621.73, 806.64, 992.05, 1177.97, 1329.49, 1429.08]
    sdg_gmv = [69.79, 183.44, 407.24, 715.75, 1125.10, 1551.93, 1994.76, 2426.04, 2800.19, 3083.60]
    W, H, pl, pr, pt, pb = 820, 290, 68, 24, 24, 42
    max_v = 3200
    step_x = (W - pl - pr) / len(years)
    bars_svg = []
    for i, yr in enumerate(years):
        cx = pl + i * step_x + step_x / 2
        bw = step_x * 0.34
        bh1 = (base_gmv[i] / max_v) * (H - pt - pb)
        bh2 = (sdg_gmv[i] / max_v) * (H - pt - pb)
        bars_svg.append(f'<rect x="{cx - bw - 1:.1f}" y="{H - pb - bh1:.1f}" width="{bw:.1f}" height="{bh1:.1f}" rx="2" fill="#4f6b82"/>')
        bars_svg.append(f'<rect x="{cx + 1:.1f}" y="{H - pb - bh2:.1f}" width="{bw:.1f}" height="{bh2:.1f}" rx="2" fill="#1f6f50"/>')
        bars_svg.append(f'<text x="{cx:.1f}" y="{H - pb + 18}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="11" fill="#435666">{yr}</text>')
    grid_svg = []
    for v in (0, 800, 1600, 2400, 3200):
        y = H - pb - (v / max_v) * (H - pt - pb)
        grid_svg.append(f'<line x1="{pl}" y1="{y:.1f}" x2="{W - pr}" y2="{y:.1f}" stroke="#dbe3e8" stroke-dasharray="4 4"/>')
        grid_svg.append(f'<text x="{pl - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="ui-monospace, monospace" font-size="10.5" fill="#435666">${v}M</text>')

    body = f"""
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">UN Sustainable Development Goals · Two-Sided Open Manufacturer Flywheel</p>
    <h1>SDG Impact, Green Finance &amp; Market-Multiplier Strategy</h1>
    <p>Turning an open mechanical &amp; <code class="inline">.q42</code> interface into a multi-sided flywheel across 188 accredited builders, doubling 10-year cassette volume (+104.5%) and expanding the Tier M0 volunteer/community commons share from 15% to 20%.</p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="kpi-strip" style="margin-top:0;">
      <div class="kpi-card accent-green"><div class="kpi-value">+61.0%</div><div class="kpi-label">Equipped Fleet Uplift</div><div class="kpi-sub">26,400 vs 16,400 trucks (10-yr)</div></div>
      <div class="kpi-card accent-green"><div class="kpi-value">+104.5%</div><div class="kpi-label">Cassette Volume Uplift</div><div class="kpi-sub">603,625 vs 295,200 pods</div></div>
      <div class="kpi-card accent-amber"><div class="kpi-value">$14.36B</div><div class="kpi-label">SDG Ecosystem GMV</div><div class="kpi-sub">vs $7.20B baseline (+99.3%)</div></div>
      <div class="kpi-card"><div class="kpi-value">$781.15M</div><div class="kpi-label">IP &amp; .q42 ESG Revenue</div><div class="kpi-sub">vs $427.12M baseline (+82.9%)</div></div>
      <div class="kpi-card accent-green"><div class="kpi-value">45 bps</div><div class="kpi-label">Green-Bond Spread</div><div class="kpi-sub">5.80% vs 6.25% fleet debt</div></div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>10-Year Ecosystem GMV: Baseline vs. SDG Open Expansion (AUD)</h2>
        <p>Source: <span class="mono">3_Baseline_vs_SDG_Expansion</span> worksheet from the UN SDG Impact &amp; Flywheel Excel model.</p>
      </div>
      <div style="display:flex;gap:1rem;font-size:0.8rem;font-weight:600;">
        <span><span style="display:inline-block;width:12px;height:12px;background:#4f6b82;border-radius:2px;vertical-align:middle;margin-right:4px;"></span>Baseline ($7.20B)</span>
        <span><span style="display:inline-block;width:12px;height:12px;background:#1f6f50;border-radius:2px;vertical-align:middle;margin-right:4px;"></span>SDG Expansion ($14.36B)</span>
      </div>
    </div>
    <div class="chart-box">
      <svg viewBox="0 0 {W} {H}" role="img" aria-label="10-year comparison bar chart of baseline versus SDG expansion GMV">
        {"".join(grid_svg)}
        {"".join(bars_svg)}
      </svg>
    </div>
    <div class="callout slate" style="margin-top:0.85rem;">
      <strong>Model Calibration Note:</strong> The UN SDG Excel workbook models <code class="inline">.q42</code> ESG/ASFI-Taxonomy SaaS subscriptions at <strong>$288 AUD/pod/yr</strong> (68% commercial attach); an earlier paragraph in the companion SDG Word document cites $180 AUD/pod/yr. Both original files are preserved unmodified for transparent audit.
    </div>
  </div>
</section>

<section class="section">
  <div class="container grid-2">
    <div class="card">
      <div class="card-meta green">Blended Finance Pathways</div>
      <h3>Capital &amp; Humanitarian Channels</h3>
      <ul style="padding-left:1.2rem;font-size:0.9rem;color:var(--slate-soft);">
        <li><strong>Australian Green Treasury Bonds &amp; ASFI Taxonomy:</strong> $18.7B AUD on issue (Dec 2026); 6 environmental objectives + First Nations engagement unlocking ~45 bps concessional debt spread.</li>
        <li><strong>Indo-Pacific &amp; SIDS Resilience Hubs:</strong> Pre-positioned DFAT / ADB / World Bank modular hubs responding to 23.1% global ODA contraction (2025).</li>
        <li><strong>First Nations Ranger &amp; Remote Infrastructure:</strong> Tier M1 regional SME fabrication and country-management cartridge pools.</li>
        <li><strong>UN Humanitarian LTAs:</strong> UNOPS, UNICEF ($5.68B/yr supply procurement, 2025), WFP, and UNHCR multi-role cold-chain/WASH skids.</li>
      </ul>
    </div>
    <div class="card">
      <div class="card-meta">Cartridge Family Mix (Base Case)</div>
      <h3>Six Functional Families = 100%</h3>
      <div class="table-wrap" style="margin-top:0.5rem;">
        <table>
          <thead><tr><th>Family</th><th>Prefixes</th><th class="num">Mix</th></tr></thead>
          <tbody>
            <tr><td>Campground, Septic &amp; CDS Pods</td><td class="mono">CMP-*, TNK-WST-*</td><td class="num">24.0%</td></tr>
            <tr><td>Cold-Chain &amp; Air/Sea Intermodal</td><td class="mono">CLD-*, INT-*</td><td class="num">22.0%</td></tr>
            <tr><td>Baffled Water, Fuel &amp; 48V Plinths</td><td class="mono">TNK-*, PWR-*</td><td class="num">20.0%</td></tr>
            <tr><td>Bushfire, SES Flood &amp; Forestry</td><td class="mono">FIR-*, FOR-*, MAR-FLD</td><td class="num">14.0%</td></tr>
            <tr><td>Municipal Civil, Grid, Mining &amp; Trades</td><td class="mono">RD-*, PIP-*, GRD-*, WRK-*</td><td class="num">12.0%</td></tr>
            <tr><td>Clinical, Dental, Volatile &amp; Edge</td><td class="mono">MED-*, VOL-*, COM-*, CIV-*</td><td class="num">8.0%</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
  <div class="container" style="margin-top:1.1rem;">
    <a class="btn btn-green" href="docs/un-sdg-expansion-strategy.html">Read Full UN SDG Expansion Strategy →</a>
  </div>
</section>
"""
    return render_shell("UN SDG Impact", "sdg-impact.html", body)


def build_models_page() -> str:
    body = """
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">3 Original Excel Workbooks · 16 Worksheets Extracted</p>
    <h1>Interactive Financial &amp; Impact Model Explorer</h1>
    <p>Switch between all three <code class="inline">.xlsx</code> workbooks, browse every worksheet with cached Excel values and AUD/percentage formatting, filter rows live, or download the unmodified source files.</p>
  </div>
</section>

<section class="section" id="models-explorer">
  <div class="container">
    <div id="wb-tabs" class="tab-bar" role="tablist" aria-label="Workbooks"></div>
    <div id="sheet-tabs" class="tab-bar" role="tablist" aria-label="Worksheets"></div>
    <div style="display:flex;flex-wrap:wrap;gap:0.75rem;align-items:center;justify-content:space-between;margin-bottom:0.85rem;">
      <div id="sheet-meta" style="font-size:0.86rem;color:var(--slate-soft);"></div>
      <div style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;">
        <input type="search" id="sheet-filter" placeholder="Filter rows…" style="width:210px;">
        <a id="wb-download" class="btn btn-outline btn-sm" href="#" download>Download .xlsx</a>
      </div>
    </div>
    <div id="sheet-table"><p class="mono">Loading workbook data…</p></div>
  </div>
</section>
"""
    return render_shell("Financial Models", "models.html", body, extra_scripts=["js/models-explorer.js"])


def build_documents_page(docs: list[dict]) -> str:
    cards = []
    for d in docs:
        cards.append(f"""
        <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div class="card-meta blue">{html.escape(d["category"])} · {d["wordCount"]:,} words · {d["tableCount"]} tables</div>
            <h3><a href="docs/{d["slug"]}.html" style="text-decoration:none;color:var(--slate);">{html.escape(d["shortTitle"])}</a></h3>
            <p>{html.escape(d["summary"])}</p>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:0.5rem;margin-top:0.75rem;padding-top:0.75rem;border-top:1px solid var(--border);">
            <a class="btn btn-dark btn-sm" href="docs/{d["slug"]}.html">Read online →</a>
            <a class="btn btn-outline btn-sm" href="downloads/{html.escape(d["filename"], quote=True)}" download>Download .docx</a>
          </div>
        </div>""")

    body = f"""
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">Source Specification Archive · 6 Substantive Editions</p>
    <h1>Document Library</h1>
    <p>Every specification and business case has been extracted from its unmodified <code class="inline">.docx</code> source into a clean, searchable HTML reader with sticky navigation and table preservation.</p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="grid-2">
      {"".join(cards)}
    </div>
    <div class="callout slate" style="margin-top:1.4rem;">
      <strong>Archive Transparency Note:</strong> The repository root also preserves an earlier 221 KB draft file (<span class="mono">{html.escape(EMPTY_ARCHIVE_DOC)}</span>) whose XML body contains 0 paragraphs (embedded fonts only). It is retained untouched in version control for completeness and excluded from the reader library above so no blank page is served.
      <div style="display:flex;gap:0.75rem;flex-wrap:wrap;margin-top:0.2rem;">
        <a class="btn btn-dark btn-sm" href="models.html">Open Excel Explorer (16 Sheets) →</a>
        <a class="btn btn-outline btn-sm" href="brief.html">Read 2-Min Parliamentary Brief →</a>
        <a class="btn btn-outline btn-sm" href="media.html">Open 15-Slide Deck &amp; Videos →</a>
        <a class="btn btn-outline btn-sm" href="downloads/Universal_Modular_Truck_Architecture.pdf" download>Download Presentation PDF (17.2 MB)</a>
      </div>
    </div>
  </div>
</section>
"""
    return render_shell("Documents", "documents.html", body)


def build_media_page() -> str:
    body = f"""
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">Illustrated Architecture Deck · Exploratory Video Series</p>
    <h1>Slides &amp; Videos</h1>
    <p>Browse the 15-slide illustrated architecture presentation (<code class="inline">{PRESENTATION_PDF}</code>) and the companion <code class="inline">transport-foundations</code> YouTube playlist.</p>
  </div>
</section>

<section class="section" id="deck-viewer">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Illustrated Architecture Deck (15 Slides)</h2>
        <p>Use the arrow buttons, keyboard <span class="mono">←</span> / <span class="mono">→</span> keys, or click any thumbnail below to jump straight to a slide.</p>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:0.5rem;">
        <a class="btn btn-dark btn-sm" href="downloads/{PRESENTATION_PDF}" download>Download PDF (17.2 MB)</a>
      </div>
    </div>

    <div class="deck-stage">
      <div class="deck-frame">
        <img id="deck-img" src="assets/slides/slide-01.jpg" alt="Slide 1 of 15: Universal Modular Rear-Tray Rack &amp; Cartridge System">
      </div>
      <div class="deck-bar">
        <div class="deck-info">
          <h3 id="deck-title">1. Universal Modular Rear-Tray Rack &amp; Cartridge System</h3>
          <p id="deck-caption">OEM-agnostic architecture for civics, emergency, and industrial infrastructure.</p>
        </div>
        <div class="deck-controls">
          <button type="button" id="deck-prev" class="btn btn-outline btn-sm">← Prev</button>
          <span id="deck-count" class="badge">1 / 15</span>
          <button type="button" id="deck-next" class="btn btn-dark btn-sm">Next →</button>
          <a id="deck-full-link" class="btn btn-outline btn-sm" href="assets/slides/slide-01.jpg" target="_blank" rel="noopener">Full size ↗</a>
        </div>
      </div>
    </div>

    <div id="deck-thumbs" class="deck-thumbs" aria-label="Slide thumbnails"></div>
    <p style="font-size:0.78rem;color:var(--muted);margin-top:0.75rem;">
      Note: Illustrated slides are conceptual visual aids (copyright &copy; 2026 Timothy Charles Holborn; note that any depiction of QualiaDB / <code class="inline">.q42</code> remains separately owned and excluded from Transport Cassettes NPV commercial licensing — see <a href="LICENSE-COMMERCIAL.md">LICENSE-COMMERCIAL.md</a>).
    </p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <h2>Exploratory Video Series (<code>transport-foundations</code>)</h2>
        <p>Early conceptual explainers linked from the unlisted YouTube playlist.</p>
      </div>
      <a class="btn btn-outline btn-sm" href="{PLAYLIST_URL}" target="_blank" rel="noopener">Open Full Playlist on YouTube ↗</a>
    </div>

    <div class="callout" style="margin-bottom:1.25rem;">
      <strong>Draft / Early-Stage Caveat:</strong> These videos are early exploratory conceptual outputs and may contain rough or inaccurate AI-generated phrasing/details. Treat the written ICD specifications (<a href="documents.html">Documents</a>), Excel financial models (<a href="models.html">Models</a>), and sealed <code class="inline">.q42</code> ontology (<a href="qualia-lab.html">QualiaDB Lab</a>) as authoritative. Three of the four videos currently have external embedding disabled in YouTube Studio, so they are linked cleanly as watch cards below.
    </div>

    <div style="margin-bottom:1.5rem;">
      <h3 style="margin:0 0 0.5rem;font-size:1.05rem;">Featured Embed — The Hardware Microservice: Deconstructing the Universal Modular Cassette</h3>
      <div class="video-embed">
        <iframe src="https://www.youtube-nocookie.com/embed/iP8-JicINuE" title="The Hardware Microservice Deconstructing the Universal Modular Cassette" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen loading="lazy"></iframe>
      </div>
      <p style="font-size:0.8rem;color:var(--slate-soft);margin:0.45rem 0 0;">
        <a href="https://www.youtube.com/watch?v=iP8-JicINuE&amp;list=PLWPOOKFwjw8I" target="_blank" rel="noopener">Watch directly on YouTube ↗</a> · Unlisted draft video
      </p>
    </div>

    <div class="grid-3">
      <div class="video-card">
        <img src="https://i.ytimg.com/vi/HyYyvhelD7E/hqdefault.jpg" alt="Thumbnail for The Server Rack of the Streets" loading="lazy">
        <div class="video-card-body">
          <div>
            <span class="badge badge-amber">Draft · Embed disabled on YouTube</span>
            <h3>The Server Rack of the Streets</h3>
          </div>
          <a class="btn btn-outline btn-sm" href="https://www.youtube.com/watch?v=HyYyvhelD7E&amp;list=PLWPOOKFwjw8I" target="_blank" rel="noopener">Watch on YouTube ↗</a>
        </div>
      </div>
      <div class="video-card">
        <img src="https://i.ytimg.com/vi/Hhn2Z-t-xx0/hqdefault.jpg" alt="Thumbnail for The Architecture of Adaptability" loading="lazy">
        <div class="video-card-body">
          <div>
            <span class="badge badge-amber">Draft · Embed disabled on YouTube</span>
            <h3>The Architecture of Adaptability</h3>
          </div>
          <a class="btn btn-outline btn-sm" href="https://www.youtube.com/watch?v=Hhn2Z-t-xx0&amp;list=PLWPOOKFwjw8I" target="_blank" rel="noopener">Watch on YouTube ↗</a>
        </div>
      </div>
      <div class="video-card">
        <img src="https://i.ytimg.com/vi/BFG738H9GVM/hqdefault.jpg" alt="Thumbnail for Engineering the Torsional Disconnect: Abstracting Chassis Flex" loading="lazy">
        <div class="video-card-body">
          <div>
            <span class="badge badge-amber">Draft · Embed disabled on YouTube</span>
            <h3>Engineering the Torsional Disconnect: Abstracting Chassis Flex</h3>
          </div>
          <a class="btn btn-outline btn-sm" href="https://www.youtube.com/watch?v=BFG738H9GVM&amp;list=PLWPOOKFwjw8I" target="_blank" rel="noopener">Watch on YouTube ↗</a>
        </div>
      </div>
    </div>
  </div>
</section>
"""
    return render_shell("Slides & Videos", "media.html", body, extra_scripts=["js/deck-viewer.js"])


def build_doc_reader_page(doc: dict) -> str:
    toc_items = [
        f'<li class="lvl-{t["level"]}"><a href="#{html.escape(t["id"])}">{html.escape(t["text"])}</a></li>'
        for t in doc["toc"]
    ]
    parts = []
    in_list = False
    for b in doc["blocks"]:
        bt = b["type"]
        if bt != "li" and in_list:
            parts.append("</ul>")
            in_list = False
        if bt == "h1":
            parts.append(f'<h1 id="{html.escape(b["id"])}">{html.escape(b["text"])}</h1>')
        elif bt == "subtitle":
            parts.append(f'<p style="font-size:1.05rem;color:var(--slate-soft);font-weight:500;">{html.escape(b["text"])}</p>')
        elif bt in ("h2", "h3", "h4"):
            parts.append(f'<{bt} id="{html.escape(b["id"])}">{html.escape(b["text"])}</{bt}>')
        elif bt == "li":
            if not in_list:
                parts.append("<ul>")
                in_list = True
            parts.append(f'<li>{html.escape(b["text"])}</li>')
        elif bt == "code":
            parts.append(f'<pre><code>{html.escape(b["text"])}</code></pre>')
        elif bt == "table":
            rows = b["rows"]
            head = "".join(f"<th>{html.escape(c)}</th>" for c in rows[0])
            body_rows = "".join(
                "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>"
                for r in rows[1:]
            )
            parts.append(f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body_rows}</tbody></table></div>')
        else:
            parts.append(f'<p>{html.escape(b["text"])}</p>')
    if in_list:
        parts.append("</ul>")

    body = f"""
<section class="page-banner" style="padding:1.35rem 0;">
  <div class="container">
    <p class="eyebrow"><a href="../documents.html" style="color:#f6c978;text-decoration:none;">← Document Library</a> · {html.escape(doc["category"])}</p>
    <h1 style="font-size:1.5rem;">{html.escape(doc["shortTitle"])}</h1>
    <div style="display:flex;flex-wrap:wrap;gap:0.75rem;align-items:center;margin-top:0.6rem;font-size:0.8rem;color:#c8d7e3;">
      <span>{doc["wordCount"]:,} words</span>
      <span>·</span>
      <span>{doc["tableCount"]} tables</span>
      <span>·</span>
      <span class="mono">SHA-256 {doc["sha256"][:16]}…</span>
      <a class="btn btn-primary btn-sm" href="../downloads/{html.escape(doc["filename"], quote=True)}" download>Download original .docx</a>
    </div>
  </div>
</section>
<section class="section" style="padding-top:1.75rem;">
  <div class="container reader-layout">
    <aside class="reader-toc" aria-label="Document table of contents">
      <h2>On this page</h2>
      <ul>{"".join(toc_items)}</ul>
    </aside>
    <article class="doc-article" id="doc-article">
      {"".join(parts)}
    </article>
  </div>
</section>
"""
    return render_shell(doc["shortTitle"], "documents.html", body, prefix="../")


def build_catalogue_page() -> str:
    body = """
<main class="cat-page">
  <section class="cat-hero">
    <div>
      <p class="eyebrow" style="color:#f6c978;margin:0 0 0.35rem;">Pure QualiaDB .10d v2 / .hmc / .q42 · Certified .3mf Print Packages</p>
      <h1>Complete 218-SKU Modular Cassette Catalogue &amp; 3D Print Studio</h1>
      <p>Every hardware, chassis, UN SDG expansion, and developer-kit SKU across all 11 original source documents — enriched with <code class="inline">PLINTH-STD-1X1</code> datums, <code class="inline">SKL2</code> articulation rigs, orthographic HLR SVG engineering blueprints, and DFM-certified <strong>1:24 &amp; 1:20 3D-printable .3mf Core</strong> packages (plus instant in-browser binary <code class="inline">.stl</code> export).</p>
    </div>
    <div class="cat-kpi-grid">
      <div class="cat-kpi"><div class="v" id="kpi-skus">218</div><div class="k">Unique Bespoke SKUs</div></div>
      <div class="cat-kpi"><div class="v" id="kpi-art">218</div><div class="k">SKL2 Articulated Rigs</div></div>
      <div class="cat-kpi"><div class="v" id="kpi-prof">28</div><div class="k">CAD Morphologies</div></div>
      <div class="cat-kpi"><div class="v" id="kpi-3mf">218</div><div class="k">FFF-Certified .3mf Kits</div></div>
    </div>
  </section>

  <section aria-label="Curated Starter 3D Print Kits" style="margin-bottom:0.6rem;">
    <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:0.5rem;flex-wrap:wrap;gap:0.5rem;">
      <h2 style="margin:0;font-size:1.05rem;">Ready-to-Slice Starter 3D Print Kits (1:24 Scale · 220×220 mm Bed)</h2>
      <span id="q42-badge" style="font-size:0.75rem;color:#87f5be;">● Loading QualiaDB .q42 vault…</span>
    </div>
    <div id="kits-strip" class="kits-strip"></div>
  </section>

  <section class="cat-controls" aria-label="Catalogue Search and Filters">
    <div class="cat-ctrl-row">
      <input type="search" id="cat-search" placeholder="Search 218 SKUs (e.g. FIR-PMP, SDG, dialysis, septic, crane, battery)…">
      <select id="cat-coupler" aria-label="Filter by coupler tier">
        <option value="ALL">All Coupler Tiers (U1–U3)</option>
        <option value="TierU1_DryPowerData">Tier U1 · Dry Power/Data</option>
        <option value="TierU2_SanitaryThermalWet">Tier U2 · Sanitary/Thermal Wet</option>
        <option value="TierU3_HighFlowProcess">Tier U3 · High-Flow Process</option>
      </select>
      <label style="display:flex;align-items:center;gap:0.35rem;font-size:0.78rem;color:#c9d8e7;cursor:pointer;">
        <input type="checkbox" id="cat-hero-only"> Hero SKUs only
      </label>
      <span id="cat-showing" style="font-size:0.76rem;color:#9fb4c8;margin-left:auto;">Loading…</span>
    </div>
    <div id="cat-family-chips" class="cat-chips"></div>
  </section>

  <section id="cat-grid" class="cat-grid" aria-label="218 SKU Catalogue Grid"></section>
</main>

<div id="cat-modal-backdrop" class="cat-modal-backdrop is-hidden" role="dialog" aria-modal="true" aria-labelledby="cat-modal-title">
  <div class="cat-modal">
    <div class="cat-modal-left">
      <div class="cat-stage-bar">
        <span id="cat-backend-pill" style="font-size:0.72rem;background:#144d38;color:#a7f3d0;padding:2px 8px;border-radius:4px;font-weight:700;">Renderer: Booting…</span>
        <span style="font-size:0.72rem;color:#9fb4c8;">Pure .10d v2 · 0 GLB</span>
        <button type="button" class="cat-btn" id="cat-switch-backend" style="margin-left:auto;">Switch to WebGL2</button>
      </div>
      <div id="cat-canvas-host" class="cat-stage-canvas"></div>
      <div class="cat-anim-bar">
        <button type="button" class="cat-btn primary" data-anim="stow">Stow</button>
        <button type="button" class="cat-btn" data-anim="deploy">Deploy</button>
        <button type="button" class="cat-btn" data-anim="operate">Operate</button>
        <button type="button" class="cat-btn" data-anim="exploded">Exploded</button>
        <button type="button" class="cat-btn" data-anim="datum">Plinth Datum</button>
        <input type="range" id="cat-anim-scrub" min="0" max="100" value="0" aria-label="Scrub articulated joint travel">
      </div>
    </div>
    <div class="cat-modal-right">
      <div class="cat-modal-hdr">
        <div>
          <h2 id="cat-modal-title">SKU Inspector</h2>
          <div id="cat-modal-sub" style="font-size:0.74rem;color:#9fb4c8;margin-top:0.15rem;"></div>
        </div>
        <button type="button" class="cat-btn" id="cat-modal-close" aria-label="Close inspector">✕ Close</button>
      </div>
      <div class="cat-modal-tabs" role="tablist">
        <button type="button" class="cat-tab is-active" data-tab="spec">Specs &amp; SHACL</button>
        <button type="button" class="cat-tab" data-tab="blueprint">HLR Blueprint</button>
        <button type="button" class="cat-tab" data-tab="print">3D Print (.3mf / .stl)</button>
      </div>
      <div id="cat-tab-body" class="cat-tab-body"></div>
    </div>
  </div>
</div>
"""
    return render_shell(
        "Complete 218-SKU Catalogue & 3D Print Studio",
        "catalogue.html",
        body,
        extra_styles=["css/catalogue.css"],
        extra_scripts=["js/catalogue.js"],
        description="Complete 218-SKU Transport Cassettes catalogue with bespoke .10d v2 models, SKL2 animations, HLR SVG blueprints, and DFM-certified 1:24 / 1:20 3D-printable .3mf and binary .stl downloads.",
    )


def build_workbench_page() -> str:
    body = """
<section class="wb-shell" aria-label="PLINTH-STD-1X1 Custom Cartridge Workbench">
  <div class="wb-header">
    <div>
      <p class="eyebrow" style="color:#7dd3fc;">SPINE &amp; SLICE · Rust/WASM 4-Gate Certification</p>
      <h1>PLINTH-STD-1X1 Custom Cartridge Workbench</h1>
      <p style="margin:0;color:#9fb4c8;font-size:0.9rem;">Assemble modular hardware atop the 1,000 × 920 mm plinth, verify JIG-PLN-1X1 alignment, 500 V DC megohmmeter isolation (&gt;5 MΩ), pneumatic decay (&lt;=15 Pa/min), and .q42 SHACL seal — then mint straight to OPFS and export 1:24 .3mf.</p>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <a class="wb-btn" href="play.html">← Back to Sandbox</a>
      <a class="wb-btn" href="catalogue.html">218-SKU Catalogue</a>
    </div>
  </div>

  <div class="wb-grid">
    <div class="wb-card">
      <h2>1. Cartridge Envelope &amp; Hardware</h2>
      <div class="wb-field"><label for="wb-sku">Unique SKU</label><input type="text" id="wb-sku" value="CUS-RES-01"></div>
      <div class="wb-field"><label for="wb-title">Title</label><input type="text" id="wb-title" value="Community Resilience Micro-Utility Pod"></div>
      <div class="wb-field"><label for="wb-family">Family</label><input type="text" id="wb-family" value="Energy &amp; Comms"></div>
      <div class="wb-field"><label for="wb-height-u">Height (Rack U, 4–28)</label><input type="number" id="wb-height-u" value="14" min="4" max="28"></div>
      <div class="wb-field">
        <label for="wb-material">Enclosure Material</label>
        <select id="wb-material">
          <option value="marine-5083">5083 Marine Alloy (118 kg tare)</option>
          <option value="composite-cfrp">CFRP Composite (86 kg tare)</option>
          <option value="steel-ht540">HT540 High-Tensile Steel (165 kg tare)</option>
        </select>
      </div>
      <div class="wb-field"><label for="wb-mohm">500 V DC Megohmmeter (MΩ, &gt;5.0)</label><input type="number" id="wb-mohm" value="42" step="0.5" min="0"></div>
      <div class="wb-field"><label for="wb-decay">Pneumatic Decay (Pa/min, &lt;=15.0)</label><input type="number" id="wb-decay" value="6.5" step="0.5" min="0"></div>
      <label class="wb-check"><input type="checkbox" id="wb-ip68" checked> BLK-PRI-IP68 Utility Bulkhead seated</label>
      <label class="wb-check"><input type="checkbox" id="wb-sac" checked> INT-SAC-ELC Sacrificial Shear Plate intact</label>
      <label class="wb-check"><input type="checkbox" id="wb-led" checked> IP67 Tri-State Status LED installed</label>
      <hr style="border:0;border-top:1px solid #243952;margin:10px 0;">
      <h2>2. Add Internal Sub-Assemblies</h2>
      <div style="display:flex;gap:6px;">
        <select id="wb-part-preset" style="flex:1;background:#0b1420;color:#fff;border:1px solid #2b4464;border-radius:6px;padding:5px;font-size:0.78rem;"></select>
        <button type="button" class="wb-btn" id="wb-add-part">Add</button>
      </div>
      <div id="wb-parts-list" class="wb-parts-list"></div>
    </div>

    <div class="wb-card">
      <h2>Live Plinth Preview &amp; JIG-PLN-1X1 Footprint</h2>
      <div class="wb-canvas-wrap">
        <canvas id="wb-canvas" width="640" height="360"></canvas>
      </div>
      <div id="wb-portal-status" style="font-size:0.74rem;color:#93c5fd;margin-top:6px;">Initialising preview…</div>
      <div class="wb-blueprint" id="wb-blueprint-svg"></div>
    </div>

    <div class="wb-card">
      <h2>3. Four-Gate Technical Certification</h2>
      <div id="wb-gates"></div>
      <div class="wb-corners" id="wb-corners"></div>
      <div id="wb-nquin" style="font-family:monospace;font-size:0.72rem;color:#93c5fd;word-break:break-all;"></div>
      <div class="wb-actions">
        <button type="button" class="wb-btn" id="wb-run-cert">Re-Run 4-Gate Check</button>
        <button type="button" class="wb-btn primary" id="wb-mint-btn">Mint to OPFS</button>
        <button type="button" class="wb-btn" id="wb-export-3mf">Export .3mf</button>
      </div>
      <div id="wb-status" class="wb-status"></div>
      <hr style="border:0;border-top:1px solid #243952;margin:12px 0;">
      <h2>Minted Custom SKUs (Local OPFS)</h2>
      <div id="wb-saved-list" class="wb-saved-list"></div>
    </div>
  </div>
</section>
"""
    return render_shell(
        "PLINTH-STD-1X1 Custom Cartridge Workbench",
        "workbench.html",
        body,
        extra_styles=["css/workbench.css"],
        extra_scripts=["js/workbench.js"],
        description="Build, balance, test, and certify custom 1,000 × 920 mm modular cartridges through Gates 1–4 with live Rust/WASM checks, OPFS minting, and 1:24 .3mf export.",
    )


def build_play_page() -> str:
    body = """
<div class="ss-toolbar" aria-label="SPINE & SLICE Simulation Controls">
  <button type="button" class="hud-btn" id="ss-mode-toggle">Mode: Digital Twin</button>
  <button type="button" class="hud-btn" id="ss-assist-toggle" data-assist="assisted">Assisted</button>
  <select id="ss-biome-select" aria-label="Biome">
    <option value="coastal">Biome: Coastal &amp; Port</option>
    <option value="metro">Biome: Metro Infrastructure</option>
    <option value="alpine">Biome: Alpine High Country</option>
    <option value="outback">Biome: Outback 47 °C</option>
    <option value="archipelago">Biome: Archipelago Disaster</option>
  </select>
  <select id="ss-weather-select" aria-label="Weather">
    <option value="clear">Clear</option>
    <option value="rain">Rain</option>
    <option value="ice">Alpine Ice</option>
    <option value="duststorm">Bull-Dust</option>
    <option value="cyclone">Cyclone</option>
  </select>
  <select id="ss-host-select" aria-label="Intermodal Host"></select>
  <button type="button" class="hud-btn is-muted" id="ss-audio-toggle">Audio: Off</button>
  <button type="button" class="hud-btn" id="ss-cvd-toggle">CVD Safe</button>
  <button type="button" class="hud-btn" id="ss-text-scale">Text+</button>
  <button type="button" class="hud-btn" id="ss-open-inspect">.q42 Inspect &amp; Manuals</button>
  <a class="hud-btn" href="workbench.html" style="text-decoration:none;">Workbench</a>
</div>
<div class="game-shell" aria-label="Interactive 3D Transport Cassettes Sandbox">
  <!-- LEFT PANEL: Fleet, 218+ SKUs, 12 Missions, Ops & Co-Op -->
  <aside class="game-panel" aria-label="Trucks, Cassettes, Missions and Ops">
    <div class="game-tabs" role="tablist">
      <button type="button" class="game-tab is-active" data-left-tab="fleet" role="tab">Fleet</button>
      <button type="button" class="game-tab" data-left-tab="warehouse" role="tab">218+ SKUs</button>
      <button type="button" class="game-tab" data-left-tab="jobs" role="tab">Missions (12)</button>
      <button type="button" class="game-tab" data-left-tab="ops" role="tab">Ops &amp; Co-Op</button>
    </div>

    <div class="game-panel-body" data-left-pane="fleet" style="display:flex;">
      <div>
        <strong style="font-size:0.74rem;color:#f6c978;text-transform:uppercase;">Select Cab &amp; Rack Class (6)</strong>
        <div id="truck-list" style="display:flex;flex-direction:column;gap:0.35rem;margin-top:0.35rem;"></div>
      </div>
      <div>
        <strong style="font-size:0.74rem;color:#f6c978;text-transform:uppercase;">Layer-4 Crown &amp; Handling</strong>
        <div id="crown-list" style="display:flex;flex-direction:column;gap:0.3rem;margin-top:0.35rem;"></div>
      </div>
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.3rem;">
          <strong style="font-size:0.74rem;color:#f6c978;text-transform:uppercase;">Rack Bays</strong>
          <button type="button" class="hud-btn" id="btn-clear-bays">Clear All</button>
        </div>
        <div id="bay-grid" class="bay-grid"></div>
      </div>
    </div>

    <div class="game-panel-body" data-left-pane="warehouse" style="display:none;">
      <input type="search" id="sku-search" class="game-input" placeholder="Search 218 SKUs (e.g. FIR, SDG, septic, water)…">
      <select id="sku-family-filter" class="game-select" aria-label="Filter by family">
        <option value="ALL">All 9 Families</option>
      </select>
      <label class="game-toggle">
        <span>Hero Showcase Cassettes only</span>
        <input type="checkbox" id="sku-hero-only" checked>
      </label>
      <div id="sku-count-label" style="font-size:0.68rem;color:#8aa3ba;"></div>
      <div id="sku-list" class="sku-list"></div>
      <div style="margin-top:0.4rem;">
        <strong style="font-size:0.7rem;color:#86efac;">Custom Workbench SKUs (OPFS)</strong>
        <div id="ss-custom-skus"></div>
      </div>
    </div>

    <div class="game-panel-body" data-left-pane="jobs" style="display:none;">
      <strong style="font-size:0.72rem;color:#f6c978;text-transform:uppercase;">12 Multi-Modal Chains &amp; Contracts</strong>
      <div id="ss-missions-12" style="display:flex;flex-direction:column;gap:0.38rem;"></div>
      <strong style="font-size:0.7rem;color:#9fb4c8;margin-top:0.4rem;">Interactive 3D Site Missions</strong>
      <div id="job-list" style="display:flex;flex-direction:column;gap:0.38rem;"></div>
    </div>

    <div class="game-panel-body" data-left-pane="ops" style="display:none;">
      <div>
        <strong style="font-size:0.72rem;color:#f6c978;text-transform:uppercase;">Driving &amp; Terrain Helpers</strong>
        <label class="game-toggle" style="margin-top:0.3rem;"><span>Diff Lock</span><input type="checkbox" id="ss-diff-lock"></label>
        <div style="font-size:0.7rem;margin-top:0.3rem;">Tyre Pressure: <strong id="ss-tyre-val">320 kPa</strong></div>
        <input type="range" id="ss-tyre-kpa" min="120" max="420" value="320" style="width:100%;">
      </div>
      <div>
        <strong style="font-size:0.72rem;color:#f6c978;text-transform:uppercase;">Field Servicing &amp; Recovery</strong>
        <div style="display:flex;flex-wrap:wrap;gap:0.3rem;margin-top:0.3rem;">
          <button type="button" class="hud-btn" data-service-action="simulate_bogged">Test Bogged 18°</button>
          <button type="button" class="hud-btn" data-service-action="relief_cam_bolt">19mm Cam Bolt</button>
          <button type="button" class="hud-btn" data-service-action="winch_extract">25 kN Winch</button>
          <button type="button" class="hud-btn" data-service-action="simulate_shear_fault">Test Shear Fault</button>
          <button type="button" class="hud-btn" data-service-action="swap_sac_plate">17mm SAC Swap</button>
          <button type="button" class="hud-btn" data-service-action="replace_seal">RPR-SEL-SIL</button>
          <button type="button" class="hud-btn" data-service-action="replace_anode">Zinc Anode</button>
          <button type="button" class="hud-btn" data-service-action="purge_dust">Purge Dust</button>
          <button type="button" class="hud-btn" data-service-action="cip_wash">80 °C CIP</button>
          <button type="button" class="hud-btn" data-service-action="earth_static_wand">Static Wand</button>
          <button type="button" class="hud-btn" data-service-action="toggle_rf_inhibit">RF-Inhibit</button>
          <button type="button" class="hud-btn" data-service-action="refuel_recharge">Refuel/Charge</button>
        </div>
      </div>
      <div>
        <strong style="font-size:0.72rem;color:#f6c978;text-transform:uppercase;">Depot Upgrades</strong>
        <div id="ss-ops-upgrades" style="display:flex;flex-direction:column;gap:0.25rem;margin-top:0.3rem;"></div>
      </div>
      <div>
        <strong style="font-size:0.72rem;color:#f6c978;text-transform:uppercase;">V2V Convoy Mesh (2–4 Players)</strong>
        <div id="ss-v2v-peers" style="font-size:0.68rem;color:#93c5fd;margin:0.25rem 0;"></div>
        <div style="display:flex;gap:0.3rem;flex-wrap:wrap;">
          <button type="button" class="hud-btn" id="ss-v2v-share">Offer 2.5 kW 48V</button>
          <button type="button" class="hud-btn" id="ss-save-campaign">Save OPFS</button>
        </div>
      </div>
    </div>
  </aside>

  <!-- CENTER: Full-bleed QualiaPortal WebGPU / WebGL2 3D Canvas -->
  <section class="game-viewport" aria-label="QualiaPortal 3D Viewport">
    <div id="game-canvas-host">
      <canvas id="qualia-game-canvas"></canvas>
    </div>

    <div class="hud-top-bar">
      <div class="hud-group">
        <span class="hud-pill ok" id="hud-backend-pill">Renderer: Booting…</span>
        <span class="hud-pill" title="Zero GLB files — pure QualiaDB .10d v2, .hmc, and .q42 containers">Pure .10d v2 · 0 GLB</span>
        <span class="hud-pill ok" id="hud-gate-pill">Rules A–AJ: Checking…</span>
      </div>
      <div class="hud-group">
        <button type="button" class="hud-btn is-active" data-env-btn="warehouse">Warehouse</button>
        <button type="button" class="hud-btn" data-env-btn="port">Port</button>
        <button type="button" class="hud-btn" data-env-btn="campground">Campground</button>
        <button type="button" class="hud-btn" data-env-btn="fireground">Fire / Outback</button>
        <button type="button" class="hud-btn" id="hud-backend-toggle">Switch to WebGL2</button>
      </div>
    </div>

    <div id="ss-ortho-overlay"></div>

    <div class="hud-bottom-bar">
      <div class="hud-toast" id="hud-toast">Loading QualiaPortal + SPINE &amp; SLICE Rust/WASM engines…</div>
      <div style="display:flex;flex-direction:column;align-items:flex-end;gap:0.35rem;pointer-events:auto;">
        <div class="hud-group">
          <button type="button" class="hud-btn is-active" data-cam-mode="orbit">Trail 3P</button>
          <button type="button" class="hud-btn" data-cam-mode="chase">Cab 1P</button>
          <button type="button" class="hud-btn" data-cam-mode="crane">Walkaround</button>
          <button type="button" class="hud-btn" data-cam-mode="ortho">Ortho Spine</button>
          <button type="button" class="hud-btn" data-cam-mode="uav">UAV Map</button>
        </div>
        <div class="drive-pad" aria-label="On-screen driving controls">
          <span></span>
          <button type="button" data-drive-key="KeyW" title="Forward (W)">▲</button>
          <span></span>
          <button type="button" data-drive-key="KeyA" title="Steer Left (A)">◀</button>
          <button type="button" data-drive-key="KeyS" title="Reverse (S)">▼</button>
          <button type="button" data-drive-key="KeyD" title="Steer Right (D)">▶</button>
        </div>
      </div>
    </div>

    <div class="game-loading" id="game-loading">
      <strong style="font-size:1.05rem;color:#f6c978;">Booting SPINE &amp; SLICE 3D Simulator</strong>
      <p id="game-loading-msg" style="margin:0;color:#b7c8d6;font-size:0.84rem;">Initialising QualiaPortal WebGPU / WebGL2 + Rust/WASM physics…</p>
    </div>
  </section>

  <!-- RIGHT PANEL: Live SpineSliceSim Physics, Rules A–AJ Sentinel & A* Cycler -->
  <aside class="game-panel" aria-label="Live Telemetry and Rules A-AJ Compliance">
    <div class="game-panel-head">
      <h2>SPINE &amp; SLICE Telemetry</h2>
      <span style="font-size:0.65rem;color:#8aa3ba;">Rust/WASM</span>
    </div>
    <div class="game-panel-body">
      <div id="ss-sim-metrics"></div>
      <div style="border-top:1px solid #243b53;padding-top:0.45rem;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.25rem;">
          <strong style="font-size:0.7rem;color:#f6c978;">Rules A–AJ Sentinel (36)</strong>
          <span id="ss-rules-summary" style="font-size:0.64rem;color:#8aa3ba;"></span>
        </div>
        <div id="ss-rules-list" class="ss-rules-list"></div>
        <div style="display:flex;gap:0.3rem;margin-top:0.35rem;flex-wrap:wrap;">
          <button type="button" class="hud-btn" id="ss-run-cycler">Run A* Cycler</button>
          <span id="ss-cycler-out" style="font-size:0.64rem;color:#93c5fd;"></span>
        </div>
      </div>
      <div id="telemetry-body" style="border-top:1px solid #243b53;padding-top:0.45rem;"></div>
    </div>
  </aside>
</div>
"""
    return render_shell(
        "SPINE & SLICE — Modular Civics & Fleet Logistics 3D Simulator",
        "play.html",
        body,
        extra_styles=["css/game.css"],
        extra_scripts=["js/game-sandbox.js", "js/spine-slice-bridge.js"],
        description="Interactive pure-QualiaDB (.10d v2 / .q42) WebGPU & WebGL2 multi-physics simulation game: 6 vehicle classes, 11 intermodal hosts, 5 biomes, 36 formal SHACL Rules A–AJ, A* cycler, 12 multi-modal missions, and PLINTH-STD-1X1 workbench.",
    )


def build_qualia_lab_page() -> str:
    body = """
<section class="page-banner">
  <div class="container">
    <p class="eyebrow">Client-Side Static WASM · Zero Backend Required</p>
    <h1>QualiaDB (.q42) &amp; VibeScript Interactive Lab</h1>
    <p>Live verification directly in your browser using <code class="inline">qualia_webcivics_bg.wasm</code>, <code class="inline">vibe_wasm_bg.wasm</code>, and <code class="inline">vfs.js</code> reading the sealed <code class="inline">data/transport-cassettes.q42</code> v4 vault (364 NQuin48 triples, 447 lexicon terms).</p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="callout" style="margin-bottom:1.25rem;">
      <strong>Separate Platform IP Notice:</strong> The <strong>QualiaDB, Webizen, VibeScript, Etalon, Webizen AI Synth, Aether, Poet, Hypermedia-Production, and QAP Compiler</strong> engines, the <code class="inline">.q42</code>/<code class="inline">.10d</code>/<code class="inline">.hmc</code>/<code class="inline">.qap</code>/<code class="inline">.qar</code> architectures, and the bundled WASM/JS runtimes powering this lab (<code class="inline">site/pkg/webcivics/</code>, <code class="inline">site/pkg/vibe/</code>, <code class="inline">site/js/vendor/</code>) are <strong>explicitly excluded</strong> from any Transport Cassettes NPV / commercial licensing or buyout scope. They remain separately owned by Timothy Charles Holborn under independent <code class="inline">CC BY-NC-ND 4.0</code> licences and require separate written commercial agreements. See <a href="LICENSE-COMMERCIAL.md">LICENSE-COMMERCIAL.md</a>.
    </div>
    <div class="lab-panel">
      <div class="section-head" style="margin-bottom:0.8rem;">
        <div>
          <h2 style="font-size:1.25rem;">1. Sealed .q42 Vault Telemetry &amp; Cryptographic Digests</h2>
          <p>Decoded client-side via <code class="inline">vfs.js</code> (<code class="inline">parseQ42Header</code> + <code class="inline">flattenUnifiedVolumeQuins</code>) and hashed in WASM (<code class="inline">crypto_blake3</code>, <code class="inline">crypto_sha256</code>).</p>
        </div>
      </div>
      <div id="vault-stats" class="stat-grid">
        <div class="stat-tile"><div class="k">Status</div><div class="v">Loading .q42…</div></div>
      </div>
      <div style="margin-top:0.85rem;">
        <div style="font-size:0.74rem;font-weight:700;text-transform:uppercase;color:var(--muted);">Sample Packed 48-Byte NQuin Records (<code class="inline">sample_packed_quins_wasm</code>)</div>
        <pre id="q-quin-sample" style="margin-top:0.3rem;">Loading…</pre>
      </div>
    </div>

    <div class="lab-panel">
      <div class="section-head" style="margin-bottom:0.8rem;">
        <div>
          <h2 style="font-size:1.25rem;">2. QualiaDB Webizen VM Query Runner</h2>
          <p>Compiles your triple pattern via <code class="inline">compile_query_to_json</code> and executes <code class="inline">execute_ntriples_query</code> across all 364 packed 48-byte NQuins in browser memory, reporting exact VM cycles and lexicon lookups.</p>
        </div>
      </div>
      <div class="chip-row" style="margin-top:0;">
        <button type="button" class="btn btn-outline btn-sm" data-query-preset="crg:SDG-WTR-ATM ?p ?o">crg:SDG-WTR-ATM (15 hits)</button>
        <button type="button" class="btn btn-outline btn-sm" data-query-preset="rck:ModularRackStandard ?p ?o">rck:ModularRackStandard</button>
        <button type="button" class="btn btn-outline btn-sm" data-query-preset="econ:Day0IdeaRNPV ?p ?o">econ:Day0IdeaRNPV</button>
        <button type="button" class="btn btn-outline btn-sm" data-query-preset="econ:BaseCase10Yr ?p ?o">econ:BaseCase10Yr</button>
        <button type="button" class="btn btn-outline btn-sm" data-query-preset="sdg:TierM0 ?p ?o">sdg:TierM0</button>
      </div>
      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
        <input type="text" id="q-input" value="crg:SDG-WTR-ATM ?p ?o" style="flex:1;min-width:220px;font-family:var(--font-mono);">
        <button type="button" class="btn btn-dark" id="q-run-btn">Run Query</button>
      </div>
      <div id="q-output" style="margin-top:0.85rem;"></div>
      <details style="margin-top:0.6rem;">
        <summary style="cursor:pointer;font-size:0.82rem;font-weight:600;color:var(--slate-soft);">Inspect compiled Webizen VM bytecode</summary>
        <pre id="q-compile"></pre>
      </details>
    </div>

    <div class="lab-panel">
      <div class="section-head" style="margin-bottom:0.8rem;">
        <div>
          <h2 style="font-size:1.25rem;">3. Gate 4 Cartridge SHACL Validator</h2>
          <p>Runs <code class="inline">validate_shacl_json_wasm</code> against the 7 Gate 4 certification constraints derived from <code class="inline">ontology/cartridge-shapes.ttl</code>.</p>
        </div>
        <span id="shacl-ttl-status" class="badge badge-blue">Compiling cartridge-shapes.ttl…</span>
      </div>
      <div class="chip-row" style="margin-top:0;">
        <button type="button" class="btn btn-green btn-sm" data-shacl-preset="pass">PASS: SDG-WTR-ATM</button>
        <button type="button" class="btn btn-outline btn-sm" data-shacl-preset="fail">FAIL: 5 Violations</button>
        <button type="button" class="btn btn-dark btn-sm" id="shacl-run-btn">Validate</button>
      </div>
      <textarea id="shacl-input" class="code-input" spellcheck="false"></textarea>
      <div id="shacl-output" style="margin-top:0.85rem;"></div>
    </div>

    <div class="lab-panel">
      <div class="section-head" style="margin-bottom:0.8rem;">
        <div>
          <h2 style="font-size:1.25rem;">4. VibeScript <code class="inline">CompiledCell</code> Evaluator</h2>
          <p>Checks, compiles to VBC1 bytecode, executes, and disassembles live rack &amp; financial formulas using <code class="inline">vibe_wasm_bg.wasm</code>.</p>
        </div>
      </div>
      <div class="chip-row" style="margin-top:0;">
        <button type="button" class="btn btn-outline btn-sm" data-vibe-preset="= 47 * 87196 - (4300000 - 1035300 + 780000)">Track B 47-truck surplus</button>
        <button type="button" class="btn btn-outline btn-sm" data-vibe-preset="= 3 * 1070 + 90">Rack deck length (mm)</button>
        <button type="button" class="btn btn-outline btn-sm" data-vibe-preset="= 16400 * 18">Base 10-yr cassettes</button>
        <button type="button" class="btn btn-outline btn-sm" data-vibe-preset="= 26400 * 48000">SDG rack GMV (AUD)</button>
      </div>
      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
        <input type="text" id="vibe-cell-input" value="= 47 * 87196 - (4300000 - 1035300 + 780000)" style="flex:1;min-width:240px;font-family:var(--font-mono);">
        <button type="button" class="btn btn-dark" id="vibe-run-btn">Compile &amp; Run</button>
      </div>
      <div id="vibe-output" style="margin-top:0.75rem;font-size:0.95rem;"></div>
      <pre id="vibe-disasm" style="margin-top:0.65rem;"></pre>
    </div>

    <div class="lab-panel">
      <h2 style="font-size:1.25rem;margin-top:0;">5. Download Machine-Readable Artefacts</h2>
      <div class="chip-row">
        <a class="btn btn-dark btn-sm" href="data/transport-cassettes.q42" download>data/transport-cassettes.q42</a>
        <a class="btn btn-outline btn-sm" href="ontology/transport-cassettes.n3" download>ontology/transport-cassettes.n3</a>
        <a class="btn btn-outline btn-sm" href="ontology/cartridge-shapes.ttl" download>ontology/cartridge-shapes.ttl</a>
        <a class="btn btn-outline btn-sm" href="manifest.q42.yaml" download>manifest.q42.yaml</a>
        <a class="btn btn-outline btn-sm" href="assets/cad/modular-rack-3x2.10d" download>modular-rack-3x2.10d</a>
        <a class="btn btn-outline btn-sm" href="assets/cad/plinth-std-1x1.10d" download>plinth-std-1x1.10d</a>
        <a class="btn btn-outline btn-sm" href="data/site-manifest.json" download>data/site-manifest.json</a>
      </div>
    </div>
  </div>
</section>
"""
    return render_shell("QualiaDB Lab", "qualia-lab.html", body, extra_scripts=["js/qualia-lab.js"])


def verify_output_bundle(out: Path) -> None:
    """Verify every relative href/src points to a real file and all assets < 25 MiB."""
    errors = []
    oversize = []
    for p in out.rglob("*"):
        if p.is_file():
            sz = p.stat().st_size
            if sz > MAX_ASSET_BYTES:
                oversize.append((str(p.relative_to(out)), sz))
    for html_file in out.rglob("*.html"):
        text = html_file.read_text(encoding="utf-8")
        for m in re.finditer(r'(?:href|src)="([^"]+)"', text):
            raw = html.unescape(m.group(1))
            if not raw or raw.startswith(("#", "http://", "https://", "mailto:", "data:")):
                continue
            parsed = urlparse(raw)
            rel = unquote(parsed.path)
            if not rel:
                continue
            target = (html_file.parent / rel).resolve()
            if not target.exists():
                errors.append(f"{html_file.relative_to(out)} -> missing {raw}")
    out_resolved = out.resolve()
    for js_file in (out / "js").glob("*.js"):
        js_text = js_file.read_text(encoding="utf-8")
        for m in re.finditer(r"new URL\(\s*['\"]([^'\"]+)['\"]\s*,\s*import\.meta\.url\s*\)", js_text):
            rel = m.group(1)
            target = (js_file.parent / rel).resolve()
            if not target.is_relative_to(out_resolved):
                errors.append(f"{js_file.relative_to(out)} -> escapes site root: {rel}")
            elif not target.exists():
                errors.append(f"{js_file.relative_to(out)} -> missing {rel}")
    if oversize:
        raise RuntimeError(f"Assets over 25 MiB limit: {oversize}")
    if errors:
        raise RuntimeError(f"Broken relative links ({len(errors)}):\n  " + "\n  ".join(errors[:20]))


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / "docs").mkdir()
    (OUT / "downloads").mkdir()
    (OUT / "data").mkdir()

    # 1. Extract all 6 substantive .docx documents
    docs_out = []
    for meta in DOC_CATALOG:
        src = ROOT / meta["filename"]
        if not src.exists():
            raise FileNotFoundError(f"Missing source docx: {src}")
        doc = extract_docx(src, meta)
        docs_out.append(doc)
        shutil.copy2(src, OUT / "downloads" / meta["filename"])

    # 2. Extract all 3 .xlsx workbooks (16 worksheets)
    workbooks_out = []
    for meta in WORKBOOK_CATALOG:
        src = ROOT / meta["filename"]
        if not src.exists():
            raise FileNotFoundError(f"Missing source xlsx: {src}")
        wb = extract_xlsx(src, meta)
        workbooks_out.append(wb)
        shutil.copy2(src, OUT / "downloads" / meta["filename"])

    # Write extracted JSON datasets (both into repo data/ for inspection & _site/data/)
    docs_json = {
        "schema": "transport-cassettes.documents/v1",
        "count": len(docs_out),
        "emptyArchiveDraft": EMPTY_ARCHIVE_DOC,
        "documents": [{k: v for k, v in d.items() if k != "blocks"} for d in docs_out],
    }
    models_json = {
        "schema": "transport-cassettes.models/v1",
        "workbookCount": len(workbooks_out),
        "sheetCount": sum(w["sheetCount"] for w in workbooks_out),
        "workbooks": workbooks_out,
    }
    (ROOT / "data" / "documents.json").write_text(json.dumps(docs_json, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "data" / "models.json").write_text(json.dumps(models_json, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. Copy static site files, WASM runtime, ontology, CAD, data, manifest, LICENSE
    shutil.copytree(ROOT / "site" / "css", OUT / "css")
    shutil.copytree(ROOT / "site" / "js", OUT / "js")
    shutil.copytree(ROOT / "site" / "pkg", OUT / "pkg")
    shutil.copytree(ROOT / "ontology", OUT / "ontology")
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if (ROOT / "specs").exists():
        shutil.copytree(ROOT / "specs", OUT / "specs", dirs_exist_ok=True)
    shutil.copytree(ROOT / "data", OUT / "data", dirs_exist_ok=True)
    shutil.copy2(ROOT / "manifest.q42.yaml", OUT / "manifest.q42.yaml")
    shutil.copy2(ROOT / "LICENSE", OUT / "LICENSE")
    shutil.copy2(ROOT / "LICENSE-COMMERCIAL.md", OUT / "LICENSE-COMMERCIAL.md")
    if (ROOT / PRESENTATION_PDF).exists():
        shutil.copy2(ROOT / PRESENTATION_PDF, OUT / "downloads" / PRESENTATION_PDF)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    # 4. Generate all HTML pages
    (OUT / "index.html").write_text(build_index_page(), encoding="utf-8")
    (OUT / "play.html").write_text(build_play_page(), encoding="utf-8")
    (OUT / "workbench.html").write_text(build_workbench_page(), encoding="utf-8")
    (OUT / "catalogue.html").write_text(build_catalogue_page(), encoding="utf-8")
    (OUT / "brief.html").write_text(build_brief_page(), encoding="utf-8")
    (OUT / "architecture.html").write_text(build_architecture_page(), encoding="utf-8")
    (OUT / "media.html").write_text(build_media_page(), encoding="utf-8")
    (OUT / "onboarding.html").write_text(build_onboarding_page(), encoding="utf-8")
    (OUT / "economics.html").write_text(build_economics_page(), encoding="utf-8")
    (OUT / "sdg-impact.html").write_text(build_sdg_page(), encoding="utf-8")
    (OUT / "models.html").write_text(build_models_page(), encoding="utf-8")
    (OUT / "documents.html").write_text(build_documents_page(docs_out), encoding="utf-8")
    (OUT / "qualia-lab.html").write_text(build_qualia_lab_page(), encoding="utf-8")
    for doc in docs_out:
        (OUT / "docs" / f"{doc['slug']}.html").write_text(build_doc_reader_page(doc), encoding="utf-8")

    # 5. Write data/site-manifest.json with SHA-256 digests of sealed artefacts
    manifest_files = [
        "data/transport-cassettes.q42",
        "data/game-catalog.q42",
        "data/game-catalog.json",
        "data/print-manifest.json",
        "data/verification-ledger.json",
        "specs/catalog-218-specs.json",
        "assets/game/asset-manifest.json",
        "ontology/transport-cassettes.n3",
        "ontology/cartridge-shapes.ttl",
        "manifest.q42.yaml",
        "assets/cad/modular-rack-3x2.10d",
        "assets/cad/plinth-std-1x1.10d",
        "assets/cad/transport-cassettes.hmc",
        "assets/cad/modular-rack-3x2.png",
        "assets/cad/plinth-std-1x1.png",
        f"downloads/{PRESENTATION_PDF}",
    ]
    site_manifest = {
        "schema": "transport-cassettes.site-manifest/v1",
        "copyright": "Copyright (c) 2026 Timothy Charles Holborn",
        "license": "CC-BY-NC-ND-4.0",
        "commonsTier": "Tier-M0",
        "documentCount": len(docs_out),
        "workbookCount": len(workbooks_out),
        "worksheetCount": sum(w["sheetCount"] for w in workbooks_out),
        "artifacts": {
            rel: {"bytes": (OUT / rel).stat().st_size, "sha256": sha256_file(OUT / rel)}
            for rel in manifest_files if (OUT / rel).exists()
        },
    }
    (OUT / "data" / "site-manifest.json").write_text(json.dumps(site_manifest, indent=2), encoding="utf-8")

    # 6. Verify links & file sizes
    verify_output_bundle(OUT)
    glb_hits = list(OUT.rglob("*.glb"))
    if glb_hits:
        raise RuntimeError(f"Forbidden .glb file(s) found in _site: {glb_hits}")
    total_files = sum(1 for p in OUT.rglob("*") if p.is_file())
    total_mb = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / (1024 * 1024)
    if total_mb >= 250.0:
        raise RuntimeError(f"Site bundle {total_mb:.2f} MiB exceeds 250 MiB budget!")
    print(f"OK: built {total_files} files ({total_mb:.2f} MiB) in {OUT}")
    print(f"  docs: {len(docs_out)} | workbooks: {len(workbooks_out)} ({site_manifest['worksheetCount']} sheets)")
    print("  link check: PASS | zero-GLB check: PASS | size check (<25 MiB/file, <250 MiB total): PASS")


if __name__ == "__main__":
    build()
