#!/usr/bin/env python
import html
import os
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from news_agent.accounts import authenticate, create_account, initialize_accounts_database
from news_agent.main import generate_notes
from news_agent.storage import get_briefing, list_briefings

NOTES_PATH = Path(os.getenv("NEWS_AGENT_NOTES_PATH", "notes.md"))

AUTH_COOKIE_NAME = "news_agent_session"
_AUTH_SESSIONS = {}
_AUTH_LOCK = threading.Lock()

_COUNTRY_FLAGS = [
    ("AF", "Afghanistan"), ("AL", "Albania"), ("DZ", "Algeria"), ("AS", "American Samoa"),
    ("AD", "Andorra"), ("AO", "Angola"), ("AI", "Anguilla"), ("AQ", "Antarctica"),
    ("AG", "Antigua and Barbuda"), ("AR", "Argentina"), ("AM", "Armenia"), ("AW", "Aruba"),
    ("AU", "Australia"), ("AT", "Austria"), ("AZ", "Azerbaijan"), ("BS", "Bahamas"),
    ("BH", "Bahrain"), ("BD", "Bangladesh"), ("BB", "Barbados"), ("BY", "Belarus"),
    ("BE", "Belgium"), ("BZ", "Belize"), ("BJ", "Benin"), ("BM", "Bermuda"),
    ("BT", "Bhutan"), ("BO", "Bolivia"), ("BA", "Bosnia and Herzegovina"), ("BW", "Botswana"),
    ("BR", "Brazil"), ("IO", "British Indian Ocean Territory"), ("VG", "British Virgin Islands"),
    ("BN", "Brunei"), ("BG", "Bulgaria"), ("BF", "Burkina Faso"), ("BI", "Burundi"),
    ("KH", "Cambodia"), ("CM", "Cameroon"), ("CA", "Canada"), ("CV", "Cape Verde"),
    ("KY", "Cayman Islands"), ("CF", "Central African Republic"), ("TD", "Chad"), ("CL", "Chile"),
    ("CN", "China"), ("CX", "Christmas Island"), ("CC", "Cocos Islands"), ("CO", "Colombia"),
    ("KM", "Comoros"), ("CG", "Congo - Brazzaville"), ("CD", "Congo - Kinshasa"),
    ("CK", "Cook Islands"), ("CR", "Costa Rica"), ("CI", "Côte d’Ivoire"), ("HR", "Croatia"),
    ("CU", "Cuba"), ("CW", "Curaçao"), ("CY", "Cyprus"), ("CZ", "Czechia"),
    ("DK", "Denmark"), ("DJ", "Djibouti"), ("DM", "Dominica"), ("DO", "Dominican Republic"),
    ("EC", "Ecuador"), ("EG", "Egypt"), ("SV", "El Salvador"), ("GQ", "Equatorial Guinea"),
    ("ER", "Eritrea"), ("EE", "Estonia"), ("SZ", "Eswatini"), ("ET", "Ethiopia"),
    ("FK", "Falkland Islands"), ("FO", "Faroe Islands"), ("FJ", "Fiji"), ("FI", "Finland"),
    ("FR", "France"), ("GF", "French Guiana"), ("PF", "French Polynesia"), ("GA", "Gabon"),
    ("GM", "Gambia"), ("GE", "Georgia"), ("DE", "Germany"), ("GH", "Ghana"),
    ("GI", "Gibraltar"), ("GR", "Greece"), ("GL", "Greenland"), ("GD", "Grenada"),
    ("GP", "Guadeloupe"), ("GU", "Guam"), ("GT", "Guatemala"), ("GG", "Guernsey"),
    ("GN", "Guinea"), ("GW", "Guinea-Bissau"), ("GY", "Guyana"), ("HT", "Haiti"),
    ("HN", "Honduras"), ("HK", "Hong Kong"), ("HU", "Hungary"), ("IS", "Iceland"),
    ("IN", "India"), ("ID", "Indonesia"), ("IR", "Iran"), ("IQ", "Iraq"),
    ("IE", "Ireland"), ("IM", "Isle of Man"), ("IL", "Israel"), ("IT", "Italy"),
    ("JM", "Jamaica"), ("JP", "Japan"), ("JE", "Jersey"), ("JO", "Jordan"),
    ("KZ", "Kazakhstan"), ("KE", "Kenya"), ("KI", "Kiribati"), ("XK", "Kosovo"),
    ("KW", "Kuwait"), ("KG", "Kyrgyzstan"), ("LA", "Laos"), ("LV", "Latvia"),
    ("LB", "Lebanon"), ("LS", "Lesotho"), ("LR", "Liberia"), ("LY", "Libya"),
    ("LI", "Liechtenstein"), ("LT", "Lithuania"), ("LU", "Luxembourg"), ("MO", "Macao"),
    ("MG", "Madagascar"), ("MW", "Malawi"), ("MY", "Malaysia"), ("MV", "Maldives"),
    ("ML", "Mali"), ("MT", "Malta"), ("MH", "Marshall Islands"), ("MQ", "Martinique"),
    ("MR", "Mauritania"), ("MU", "Mauritius"), ("YT", "Mayotte"), ("MX", "Mexico"),
    ("FM", "Micronesia"), ("MD", "Moldova"), ("MC", "Monaco"), ("MN", "Mongolia"),
    ("ME", "Montenegro"), ("MS", "Montserrat"), ("MA", "Morocco"), ("MZ", "Mozambique"),
    ("MM", "Myanmar"), ("NA", "Namibia"), ("NR", "Nauru"), ("NP", "Nepal"),
    ("NL", "Netherlands"), ("NC", "New Caledonia"), ("NZ", "New Zealand"), ("NI", "Nicaragua"),
    ("NE", "Niger"), ("NG", "Nigeria"), ("NU", "Niue"), ("NF", "Norfolk Island"),
    ("KP", "North Korea"), ("MK", "North Macedonia"), ("MP", "Northern Mariana Islands"),
    ("NO", "Norway"), ("OM", "Oman"), ("PK", "Pakistan"), ("PW", "Palau"),
    ("PS", "Palestine"), ("PA", "Panama"), ("PG", "Papua New Guinea"), ("PY", "Paraguay"),
    ("PE", "Peru"), ("PH", "Philippines"), ("PN", "Pitcairn Islands"), ("PL", "Poland"),
    ("PT", "Portugal"), ("PR", "Puerto Rico"), ("QA", "Qatar"), ("RE", "Réunion"),
    ("RO", "Romania"), ("RU", "Russia"), ("RW", "Rwanda"), ("WS", "Samoa"),
    ("SM", "San Marino"), ("ST", "São Tomé and Príncipe"), ("SA", "Saudi Arabia"),
    ("SN", "Senegal"), ("RS", "Serbia"), ("SC", "Seychelles"), ("SL", "Sierra Leone"),
    ("SG", "Singapore"), ("SX", "Sint Maarten"), ("SK", "Slovakia"), ("SI", "Slovenia"),
    ("SB", "Solomon Islands"), ("SO", "Somalia"), ("ZA", "South Africa"), ("KR", "South Korea"),
    ("SS", "South Sudan"), ("ES", "Spain"), ("LK", "Sri Lanka"), ("BL", "St. Barthélemy"),
    ("SH", "St. Helena"), ("KN", "St. Kitts and Nevis"), ("LC", "St. Lucia"),
    ("MF", "St. Martin"), ("PM", "St. Pierre and Miquelon"),
    ("VC", "St. Vincent and Grenadines"), ("SD", "Sudan"), ("SR", "Suriname"),
    ("SE", "Sweden"), ("CH", "Switzerland"), ("SY", "Syria"), ("TW", "Taiwan"),
    ("TJ", "Tajikistan"), ("TZ", "Tanzania"), ("TH", "Thailand"), ("TL", "Timor-Leste"),
    ("TG", "Togo"), ("TK", "Tokelau"), ("TO", "Tonga"), ("TT", "Trinidad and Tobago"),
    ("TN", "Tunisia"), ("TR", "Turkey"), ("TM", "Turkmenistan"),
    ("TC", "Turks and Caicos Islands"), ("TV", "Tuvalu"), ("UG", "Uganda"),
    ("UA", "Ukraine"), ("AE", "United Arab Emirates"), ("GB", "United Kingdom"),
    ("US", "United States"), ("UY", "Uruguay"), ("UZ", "Uzbekistan"), ("VU", "Vanuatu"),
    ("VA", "Vatican City"), ("VE", "Venezuela"), ("VN", "Vietnam"),
    ("WF", "Wallis and Futuna"), ("EH", "Western Sahara"), ("YE", "Yemen"),
    ("ZM", "Zambia"), ("ZW", "Zimbabwe"),
]

_COUNTRY_BY_CODE = {code: name for code, name in _COUNTRY_FLAGS}

_CATEGORIES = [
    ("all", "Top Stories"),
    ("business", "Business"),
    ("sports", "Sports"),
    ("crime", "Crime"),
    ("technology", "Technology"),
    ("politics", "Politics"),
    ("entertainment", "Entertainment"),
    ("health", "Health"),
    ("science", "Science"),
    ("world", "World"),
]
_CATEGORY_LABELS = {k: v for k, v in _CATEGORIES}


def _country_label(code: str) -> str:
    code = (code or "").strip().upper()
    if not code or code == "GLOBAL":
        return "Global"
    name = _COUNTRY_BY_CODE.get(code)
    return f"{name} ({code})" if name else code


def _category_label(category: str) -> str:
    key = (category or "all").strip().lower()
    return _CATEGORY_LABELS.get(key, "Top Stories") if key in _CATEGORY_LABELS else (category or "Top Stories").strip().title()


def _category_tabs_html(selected_category: str = "all") -> str:
    selected = (selected_category or "all").strip().lower()
    if selected not in _CATEGORY_LABELS:
        selected = "all"
    tabs = []
    for key, label in _CATEGORIES:
        active = " active" if key == selected else ""
        tabs.append(
            f'<button type="button" class="tab{active}" data-category="{html.escape(key)}">{html.escape(label)}</button>'
        )
    return "\n        ".join(tabs)


def _render_inline(text: str) -> str:
    s = html.escape(text)
    code_spans = []

    def stash_code(match):
        code_spans.append(f"<code>{match.group(1)}</code>")
        return f"@@CODESPAN{len(code_spans)-1}@@"

    s = re.sub(r"`([^`]+)`", stash_code, s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"__([^_]+)__", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"(?<!_)_([^_\n]+)_(?!_)", r"<em>\1</em>", s)
    for i, span in enumerate(code_spans):
        s = s.replace(f"@@CODESPAN{i}@@", span)
    return s


def _render_markdown(md: str) -> str:
    if not md:
        return '<p class="empty">No notes.md generated yet.</p>'

    lines = md.replace("\r\n", "\n").split("\n")
    out = []
    i = 0
    in_ul = False
    in_ol = False
    paragraph = []

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def flush_paragraph():
        if paragraph:
            text = " ".join(p.strip() for p in paragraph if p.strip())
            if text:
                close_lists()
                out.append(f"<p>{_render_inline(text)}</p>")
            paragraph.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_paragraph()
            close_lists()
            fence_lang = stripped[3:].strip()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            code_text = "\n".join(code_lines)
            code = html.escape(code_text)
            if fence_lang.lower() == "mermaid":
                out.append(f'<pre class="mermaid">{code}</pre>')
                out.append(
                    f'<details class="mermaid-source"><summary>Mermaid source</summary>'
                    f'<pre><code class="language-mermaid">{code}</code></pre></details>'
                )
            else:
                class_attr = f' class="language-{html.escape(fence_lang)}"' if fence_lang else ""
                out.append(f"<pre><code{class_attr}>{code}</code></pre>")
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            flush_paragraph()
            close_lists()
            level = len(heading.group(1))
            out.append(f"<h{level}>{_render_inline(heading.group(2).strip())}</h{level}>")
            i += 1
            continue

        ul_match = re.match(r"^[-*+]\s+(.*)$", stripped)
        ol_match = re.match(r"^\d+\.\s+(.*)$", stripped)
        if ul_match:
            flush_paragraph()
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_render_inline(ul_match.group(1).strip())}</li>")
            i += 1
            continue
        if ol_match:
            flush_paragraph()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{_render_inline(ol_match.group(1).strip())}</li>")
            i += 1
            continue

        if not stripped:
            flush_paragraph()
            close_lists()
            i += 1
            continue

        close_lists()
        paragraph.append(stripped)
        i += 1

    flush_paragraph()
    close_lists()
    return "\n".join(out)


def _country_options_html(selected_country: str = "") -> str:
    selected = (selected_country or "GLOBAL").strip().upper() or "GLOBAL"
    options = ['<option value="GLOBAL">Global (all countries)</option>']
    for code, name in _COUNTRY_FLAGS:
        sel = " selected" if code == selected else ""
        options.append(
            f'<option value="{html.escape(code)}"{sel}>{html.escape(name)} ({html.escape(code)})</option>'
        )
    return "\n        ".join(options)


def _history_panel_html(selected_id: str = "", username: str = "") -> str:
    items = list_briefings(limit=25, username=username)
    if not items:
        return '<div class="panel history-panel"><h2>Saved briefings</h2><p class="empty">No saved briefings yet. Generate one to build your history.</p></div>'
    rows = []
    for item in items:
        bid = html.escape(str(item.get("id", "")))
        topic = html.escape(str(item.get("topic", "(no topic)")))
        country = html.escape(str(item.get("country", "Global")))
        category = html.escape(str(item.get("category", "Top Stories")))
        ts = html.escape(str(item.get("timestamp", "")))
        selected = " selected" if item.get("id") == selected_id else ""
        rows.append(
            f'<li class="history-item{selected}">'
            f'<div class="history-main"><a href="/history/view?id={bid}"><strong>{topic}</strong></a>'
            f'<div class="history-meta">{category} &middot; {country} &middot; {ts}</div></div>'
            f'<div class="history-actions"><a href="/history/download?id={bid}">Download</a></div>'
            f'</li>'
        )
    return (
        '<div class="panel history-panel"><h2>Saved briefings</h2>'
        '<p class="hint">Previously generated briefings are saved locally and can be viewed or downloaded.</p>'
        '<ul class="history-list">' + "".join(rows) + '</ul></div>'
    )


def _page(
    topic: str = "",
    country: str = "GLOBAL",
    category: str = "all",
    status: str = "",
    notes: str = "",
    error: str = "",
    viewed_entry: dict | None = None,
    username: str = "",
) -> bytes:
    topic_escaped = html.escape(topic)
    country_options = _country_options_html(country)
    category_key = (category or "all").strip().lower()
    if category_key not in _CATEGORY_LABELS:
        category_key = "all"
    category_tabs = _category_tabs_html(category_key)
    status_html = f'<p class="status">{html.escape(status)}</p>' if status else ""
    error_html = f'<pre class="error">{html.escape(error)}</pre>' if error else ""
    notes_source = html.escape(notes) if notes else ""
    preview_html = _render_markdown(notes or "")
    viewed_meta_html = ""
    download_href = "/notes.md"
    download_label = "Download notes.md"
    if viewed_entry:
        bid = html.escape(str(viewed_entry.get("id", "")))
        vtopic = html.escape(str(viewed_entry.get("topic", "")))
        vcountry = html.escape(str(viewed_entry.get("country", "Global")))
        vcategory = html.escape(str(viewed_entry.get("category", "Top Stories")))
        vts = html.escape(str(viewed_entry.get("timestamp", "")))
        download_href = f"/history/download?id={bid}"
        download_label = "Download this briefing"
        viewed_meta_html = (
            f'<div class="view-meta"><a href="/">&larr; Back to latest</a>'
            f'<p><strong>Saved briefing:</strong> {vtopic}</p>'
            f'<p class="hint">{vcategory} &middot; {vcountry} &middot; {vts}</p></div>'
        )
    download_html = (
        f'<p><a href="{download_href}" download>Download: {html.escape(download_label)}</a></p>'
        if notes
        else ""
    )
    history_html = _history_panel_html(
        selected_id=str(viewed_entry.get("id", "")) if viewed_entry else "",
        username=username,
    )
    logo_svg = """
    <svg class="logo" width="44" height="44" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="logoBg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#2563eb"/>
          <stop offset="100%" stop-color="#06b6d4"/>
        </linearGradient>
      </defs>
      <rect x="4" y="4" width="56" height="56" rx="14" fill="url(#logoBg)"/>
      <rect x="17" y="18" width="22" height="28" rx="3" fill="#ffffff" opacity="0.96"/>
      <rect x="21" y="24" width="14" height="2.5" rx="1.25" fill="#2563eb"/>
      <rect x="21" y="29" width="14" height="2.5" rx="1.25" fill="#93c5fd"/>
      <rect x="21" y="34" width="10" height="2.5" rx="1.25" fill="#93c5fd"/>
      <circle cx="41" cy="41" r="7" fill="#0f172a" opacity="0.18"/>
      <circle cx="41" cy="41" r="6" fill="none" stroke="#ffffff" stroke-width="3"/>
      <line x1="45.2" y1="45.2" x2="49.5" y2="49.5" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/>
    </svg>
    """
    body = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>News Agent - World News Platform</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 0;
      line-height: 1.5;
      color: #1f2328;
      background:
        radial-gradient(circle at top left, rgba(37, 99, 235, 0.18), transparent 28%),
        radial-gradient(circle at top right, rgba(6, 182, 212, 0.16), transparent 24%),
        linear-gradient(180deg, #eef4ff 0%, #f7fafc 45%, #eef2f7 100%);
      min-height: 100vh;
    }}
    .page {{ padding: 36px 24px; box-sizing: border-box; }}
    .container {{
      max-width: 980px;
      width: 100%;
      margin: 0 auto;
      background: rgba(255, 255, 255, 0.92);
      backdrop-filter: blur(4px);
      border: 1px solid rgba(208, 215, 222, 0.8);
      border-radius: 16px;
      box-shadow: 0 12px 40px rgba(15, 23, 42, 0.08);
      padding: 24px;
      box-sizing: border-box;
    }}
    .header {{ display: flex; align-items: center; gap: 14px; margin-bottom: 8px; }}
    .logo {{ flex: 0 0 auto; display: block; }}
    .brand h1 {{ margin: 0; font-size: 1.8rem; line-height: 1.1; }}
    .brand p {{ margin: 4px 0 0; }}
    .logout-link {{ margin-left: auto; font-size: 14px; }}
    .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0 8px; }}
    .tab {{
      padding: 8px 14px;
      font-size: 14px;
      font-weight: 500;
      border-radius: 999px;
      border: 1px solid #cfd8e3;
      background: #fff;
      color: #334155;
      cursor: pointer;
      box-shadow: none;
    }}
    .tab:hover {{ background: #f8fafc; border-color: #94a3b8; }}
    .tab.active {{
      color: #fff;
      border-color: transparent;
      background: linear-gradient(135deg, #2563eb, #0891b2);
      box-shadow: 0 4px 12px rgba(37, 99, 235, 0.2);
    }}
    .channels-section {{ margin: 12px 0 8px; }}
    .channels-title {{ font-size: 13px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: #475569; margin-bottom: 8px; }}
    .channels-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }}
    .channel-card {{ border-radius: 12px; overflow: hidden; box-shadow: 0 4px 14px rgba(15, 23, 42, 0.08); transition: transform 0.15s ease, box-shadow 0.15s ease; }}
    .channel-card:hover {{ transform: translateY(-1px); box-shadow: 0 8px 18px rgba(15, 23, 42, 0.12); }}
    .channel-logo {{ display: block; width: 100%; height: auto; }}
    form {{ display: flex; gap: 8px; margin: 16px 0; flex-wrap: wrap; }}
    input[type=text] {{ flex: 1; min-width: 260px; padding: 10px 12px; font-size: 16px; border: 1px solid #cfd8e3; border-radius: 8px; background: #fff; }}
    select {{ min-width: 240px; padding: 10px 12px; font-size: 16px; border: 1px solid #cfd8e3; border-radius: 8px; background: #fff; }}
    button.submit-btn {{
      padding: 10px 16px;
      font-size: 16px;
      cursor: pointer;
      border: none;
      border-radius: 8px;
      color: #fff;
      background: linear-gradient(135deg, #2563eb, #0891b2);
      box-shadow: 0 4px 12px rgba(37, 99, 235, 0.2);
    }}
    button.submit-btn:disabled {{ opacity: 0.7; cursor: default; }}
    .status {{ color: #0a7a43; background: #ecfdf3; border: 1px solid #b7ebc6; padding: 10px 12px; border-radius: 8px; }}
    .error {{ color: #b00020; background: #fff5f5; padding: 12px; border: 1px solid #f2caca; border-radius: 8px; white-space: pre-wrap; }}
    .hint {{ color: #555; font-size: 14px; }}
    .panel {{ border: 1px solid #d0d7de; border-radius: 10px; padding: 16px; margin: 16px 0; background: #fff; }}
    .preview h1, .preview h2, .preview h3 {{ margin-top: 1.2em; margin-bottom: 0.5em; }}
    .preview h2 {{ border-bottom: 1px solid #d8dee4; padding-bottom: 0.2em; }}
    .preview p {{ margin: 0.6em 0; }}
    .preview ul, .preview ol {{ margin: 0.6em 0 0.6em 1.4em; }}
    .preview li {{ margin: 0.25em 0; }}
    .preview pre {{ background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 6px; padding: 12px; overflow-x: auto; }}
    .preview code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.95em; }}
    .preview :not(pre) > code {{ background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 4px; padding: 0.1em 0.3em; }}
    .preview pre.mermaid {{ background: #fff; border: 1px solid #d0d7de; border-radius: 6px; padding: 12px; overflow-x: auto; text-align: center; }}
    .preview pre.mermaid svg {{ max-width: 100%; height: auto; }}
    .preview .mermaid-source {{ margin-top: 8px; }}
    .preview .mermaid-source > pre {{ margin-top: 8px; }}
    .preview a {{ color: #0969da; }}
    .empty {{ color: #666; font-style: italic; }}
    .history-panel h2 {{ margin-top: 0; }}
    .history-list {{ list-style: none; margin: 8px 0 0; padding: 0; }}
    .history-item {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; padding: 10px 0; border-top: 1px solid #e5e7eb; }}
    .history-item:first-child {{ border-top: none; }}
    .history-item.selected {{ background: #f8fafc; margin: 0 -8px; padding: 10px 8px; border-radius: 8px; }}
    .history-meta {{ font-size: 13px; color: #64748b; margin-top: 2px; }}
    .history-actions a {{ font-size: 14px; white-space: nowrap; }}
    .view-meta {{ margin: 8px 0 12px; }}
    details {{ margin: 16px 0; }}
    summary {{ cursor: pointer; font-weight: 500; }}
    textarea {{ width: 100%; min-height: 320px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; padding: 12px; box-sizing: border-box; border: 1px solid #d0d7de; border-radius: 8px; background: #fff; }}
    @media (max-width: 700px) {{
      .page {{ padding: 20px 12px; }}
      .container {{ padding: 16px; }}
      select {{ min-width: 100%; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <div class="container">
      <div class="header">
        {logo_svg}
        <div class="brand">
          <h1>News Agent</h1>
          <p class="hint">Global, web-search-backed, cited briefings saved to <code>notes.md</code>.</p>
        </div>
        <a class="logout-link" href="/logout">Log out</a>
      </div>
      <p class="hint">Select a category, enter a topic, and choose a country to get local news or keep Global for worldwide coverage.</p>
      <div class="tabs" role="tablist" aria-label="News categories">
        {category_tabs}
      </div>
      <form method="post" action="/generate">
        <input type="hidden" name="category" id="category-input" value="{html.escape(category_key)}" />
        <input type="text" name="topic" id="topic-input" placeholder="e.g. latest business news, market trends" value="{topic_escaped}" required />
        <select name="country" aria-label="Country">
          {country_options}
        </select>
        <button type="submit" class="submit-btn">Generate briefing</button>
      </form>
      {status_html}
      {error_html}
      {history_html}
      {download_html}
      {viewed_meta_html}
      <h2>Briefing preview</h2>
      <div class="panel preview">{preview_html}</div>
      <details>
        <summary>Raw markdown</summary>
        <textarea readonly placeholder="Generated markdown will appear here...">{notes_source}</textarea>
      </details>
    </div>
  </div>
  <script>
    const form = document.querySelector('form[action="/generate"]');
    const categoryInput = document.getElementById('category-input');
    const topicInput = document.getElementById('topic-input');
    const tabs = document.querySelectorAll('.tab[data-category]');
    const placeholders = {{
      all: 'e.g. top headlines today',
      business: 'e.g. markets, companies, economy updates',
      sports: 'e.g. match results, leagues, tournaments',
      crime: 'e.g. investigations, public safety updates',
      technology: 'e.g. AI, startups, gadgets, cybersecurity',
      politics: 'e.g. elections, policy, government updates',
      entertainment: 'e.g. movies, music, celebrities',
      health: 'e.g. public health, medicine, wellness',
      science: 'e.g. research, space, climate discoveries',
      world: 'e.g. international affairs, global developments'
    }};
    function setActiveCategory(cat) {{
      tabs.forEach(t => t.classList.toggle('active', t.dataset.category === cat));
      if (categoryInput) categoryInput.value = cat;
      if (topicInput) topicInput.placeholder = placeholders[cat] || placeholders.all;
    }}
    tabs.forEach(tab => {{
      tab.addEventListener('click', () => setActiveCategory(tab.dataset.category || 'all'));
    }});
    setActiveCategory((categoryInput && categoryInput.value) || 'all');
    if (form) {{
      form.addEventListener('submit', () => {{
        const btn = form.querySelector('button.submit-btn');
        if (btn) {{ btn.disabled = true; btn.textContent = 'Generating...'; }}
      }});
    }}
  </script>
  <script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
  <script>
    if (window.mermaid) {{
      mermaid.initialize({{ startOnLoad: true, securityLevel: 'strict' }});
    }}
  </script>
</body>
</html>"""
    return body.encode("utf-8")


def _login_page(error: str = "", username: str = "") -> bytes:
  error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""
  username_escaped = html.escape(username)
  body = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Login - News Agent</title>
  <style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    margin: 0;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    background:
      radial-gradient(circle at top left, rgba(37, 99, 235, 0.18), transparent 28%),
      radial-gradient(circle at top right, rgba(6, 182, 212, 0.16), transparent 24%),
      linear-gradient(180deg, #eef4ff 0%, #f7fafc 45%, #eef2f7 100%);
    color: #1f2328;
  }}
  .card {{
    width: 100%;
    max-width: 420px;
    background: rgba(255,255,255,0.92);
    border: 1px solid rgba(208,215,222,0.8);
    border-radius: 16px;
    box-shadow: 0 12px 40px rgba(15,23,42,0.08);
    padding: 28px;
    margin: 24px;
  }}
  h1 {{ margin: 0 0 8px; font-size: 1.6rem; }}
  p {{ margin: 0 0 16px; color: #555; }}
  label {{ display: block; font-weight: 500; margin: 12px 0 6px; }}
  input {{
    width: 100%;
    box-sizing: border-box;
    padding: 10px 12px;
    font-size: 16px;
    border: 1px solid #cfd8e3;
    border-radius: 8px;
  }}
  button {{
    margin-top: 18px;
    width: 100%;
    padding: 10px 16px;
    font-size: 16px;
    cursor: pointer;
    border: none;
    border-radius: 8px;
    color: #fff;
    background: linear-gradient(135deg, #2563eb, #0891b2);
  }}
  .error {{ color: #b00020; background: #fff5f5; padding: 10px 12px; border: 1px solid #f2caca; border-radius: 8px; margin-bottom: 12px; }}
  .note {{ font-size: 13px; color: #666; margin-top: 14px; }}
  code {{ background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 4px; padding: 0.1em 0.3em; }}
  </style>
</head>
<body>
  <div class="card">
  <h1>News Agent Login</h1>
  <p>Sign in to access the world news briefing UI.</p>
  {error_html}
  <form method="post" action="/login">
    <label for="username">Username</label>
    <input id="username" name="username" type="text" value="{username_escaped}" autocomplete="username" required />
    <label for="password">Password</label>
    <input id="password" name="password" type="password" autocomplete="current-password" required />
    <button type="submit">Log in</button>
  </form>
  <p class="note">New to News Agent? <a href="/signup">Create a local account</a>.</p>
  </div>
</body>
</html>"""
  return body.encode("utf-8")


def _signup_page(error: str = "", username: str = "", email: str = "") -> bytes:
  error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""
  body = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Create Account - News Agent</title>
  <style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    margin: 0;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(180deg, #eef4ff 0%, #f7fafc 45%, #eef2f7 100%);
    color: #1f2328;
  }}
  .card {{
    width: 100%;
    max-width: 420px;
    background: #fff;
    border: 1px solid #d0d7de;
    border-radius: 16px;
    box-shadow: 0 12px 40px rgba(15,23,42,0.08);
    padding: 28px;
    margin: 24px;
  }}
  h1 {{ margin: 0 0 8px; }}
  p {{ color: #555; }}
  label {{ display: block; font-weight: 500; margin: 12px 0 6px; }}
  input {{
    width: 100%;
    box-sizing: border-box;
    padding: 10px 12px;
    font-size: 16px;
    border: 1px solid #cfd8e3;
    border-radius: 8px;
  }}
  button {{
    margin-top: 18px;
    width: 100%;
    padding: 10px 16px;
    font-size: 16px;
    cursor: pointer;
    border: none;
    border-radius: 8px;
    color: #fff;
    background: linear-gradient(135deg, #2563eb, #0891b2);
  }}
  .error {{ color: #b00020; background: #fff5f5; padding: 10px 12px; border: 1px solid #f2caca; border-radius: 8px; }}
  .note {{ font-size: 13px; }}
  </style>
</head>
<body>
  <div class="card">
  <h1>Create Account</h1>
  <p>Registration is stored locally in this computer's SQLite database.</p>
  {error_html}
  <form method="post" action="/signup">
    <label for="username">Username</label>
    <input id="username" name="username" type="text" value="{html.escape(username)}" autocomplete="username" minlength="3" maxlength="32" required />
    <label for="email">Email</label>
    <input id="email" name="email" type="email" value="{html.escape(email)}" autocomplete="email" required />
    <label for="password">Password</label>
    <input id="password" name="password" type="password" autocomplete="new-password" minlength="8" required />
    <label for="confirm_password">Confirm password</label>
    <input id="confirm_password" name="confirm_password" type="password" autocomplete="new-password" minlength="8" required />
    <button type="submit">Create account</button>
  </form>
  <p class="note"><a href="/login">Back to login</a></p>
  </div>
</body>
</html>"""
  return body.encode("utf-8")


class NewsAgentHandler(BaseHTTPRequestHandler):
    server_version = "NewsAgentUI/1.0"

    def _parse_cookies(self):
        header = self.headers.get("Cookie", "")
        cookies = {}
        for part in header.split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                cookies[k.strip()] = v.strip()
        return cookies

    def _is_authenticated(self):
        token = self._parse_cookies().get(AUTH_COOKIE_NAME, "")
        if not token:
            return False
        with _AUTH_LOCK:
            return token in _AUTH_SESSIONS

    def _current_username(self):
        token = self._parse_cookies().get(AUTH_COOKIE_NAME, "")
        if not token:
            return ""
        with _AUTH_LOCK:
            return _AUTH_SESSIONS.get(token, "")

    def _redirect(self, location, extra_headers=None):
        self.send_response(302)
        self.send_header("Location", location)
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/login":
            if self._is_authenticated():
                self._redirect("/")
                return
            self._send_html(_login_page())
            return

        if path == "/signup":
            if self._is_authenticated():
                self._redirect("/")
                return
            self._send_html(_signup_page())
            return

        if path == "/logout":
            token = self._parse_cookies().get(AUTH_COOKIE_NAME, "")
            if token:
                with _AUTH_LOCK:
                    _AUTH_SESSIONS.pop(token, None)
            self._redirect("/login", extra_headers=[("Set-Cookie", f"{AUTH_COOKIE_NAME}=; HttpOnly; Path=/; Max-Age=0")])
            return

        if not self._is_authenticated():
            self._redirect("/login")
            return

        if path in ("/", "/index.html"):
            category = (params.get("category", ["all"])[0] or "all").strip().lower()
            country = (params.get("country", ["GLOBAL"])[0] or "GLOBAL").strip().upper()
            username = self._current_username()
            items = list_briefings(limit=1, username=username)
            notes = ""
            if items:
                _, notes = get_briefing(items[0]["id"], username=username)
            self._send_html(
                _page(
                    category=category,
                    country=country,
                    notes=notes,
                    username=username,
                )
            )
            return

        if path == "/notes.md":
            username = self._current_username()
            items = list_briefings(limit=1, username=username)
            if not items:
                self.send_error(404, "notes.md not found")
                return
            _, notes = get_briefing(items[0]["id"], username=username)
            data = (notes or "").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Disposition", 'attachment; filename="notes.md"')
            self.end_headers()
            self.wfile.write(data)
            return

        if path == "/history/view":
            bid = (params.get("id", [""])[0] or "").strip()
            username = self._current_username()
            entry, notes = get_briefing(bid, username=username)
            if not entry:
                self.send_error(404, "Saved briefing not found")
                return
            topic = str(entry.get("topic", ""))
            country = "GLOBAL"
            # Try to map stored country label back to code for dropdown when possible
            cval = str(entry.get("country", "Global"))
            if cval.upper() == "GLOBAL" or cval == "Global":
                country = "GLOBAL"
            else:
                # label may be "Name (CC)" or code
                m = re.search(r"\(([A-Z]{2})\)\s*$", cval)
                if m:
                    country = m.group(1)
                elif cval in _COUNTRY_BY_CODE:
                    country = cval
            cat_label = str(entry.get("category", "Top Stories"))
            cat_key = "all"
            for k, v in _CATEGORIES:
                if v.lower() == cat_label.lower() or k == cat_label.lower():
                    cat_key = k
                    break
            self._send_html(
                _page(
                    topic=topic,
                    country=country,
                    category=cat_key,
                    status=f'Showing saved briefing: "{topic}" ({cat_label}, {cval}).',
                    notes=notes or "",
                    viewed_entry=entry,
                    username=username,
                )
            )
            return

        if path == "/history/download":
            bid = (params.get("id", [""])[0] or "").strip()
            username = self._current_username()
            entry, notes = get_briefing(bid, username=username)
            if not entry:
                self.send_error(404, "Saved briefing not found")
                return
            data = (notes or "").encode("utf-8")
            filename = f"{(entry.get('id') or 'briefing')}.md"
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_error(404, "Not found")

    def do_POST(self):
        if self.path == "/signup":
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                length = 0
            body = self.rfile.read(length).decode("utf-8", errors="replace")
            params = parse_qs(body)
            username = (params.get("username", [""])[0] or "").strip()
            email = (params.get("email", [""])[0] or "").strip()
            password = params.get("password", [""])[0] or ""
            confirm_password = params.get("confirm_password", [""])[0] or ""
            if password != confirm_password:
                self._send_html(_signup_page(error="Passwords do not match.", username=username, email=email), status=400)
                return
            created, message = create_account(username, email, password)
            if not created:
                self._send_html(_signup_page(error=message, username=username, email=email), status=409 if "already" in message.lower() else 400)
                return
            self._redirect("/login")
            return

        if self.path == "/login":
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                length = 0
            body = self.rfile.read(length).decode("utf-8", errors="replace")
            params = parse_qs(body)
            username = (params.get("username", [""])[0] or "").strip()
            password = params.get("password", [""])[0] or ""
            account = authenticate(username, password)
            if account is not None:
                token = secrets.token_urlsafe(32)
                with _AUTH_LOCK:
                    _AUTH_SESSIONS[token] = str(account["username"])
                cookie = f"{AUTH_COOKIE_NAME}={token}; HttpOnly; Path=/; SameSite=Lax"
                self._redirect("/", extra_headers=[("Set-Cookie", cookie)])
                return
            self._send_html(_login_page(error="Invalid username or password.", username=username), status=401)
            return

        if not self._is_authenticated():
            self._redirect("/login")
            return

        if self.path != "/generate":
            self.send_error(404, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        params = parse_qs(body)
        topic = (params.get("topic", [""])[0] or "").strip()
        country_code = (params.get("country", ["GLOBAL"])[0] or "GLOBAL").strip().upper()
        country_label = _country_label(country_code)
        category = (params.get("category", ["all"])[0] or "all").strip().lower()
        if category not in _CATEGORY_LABELS:
            category = "all"
        category_label = _category_label(category)

        if not topic:
            username = self._current_username()
            self._send_html(
                _page(
                    topic=topic,
                    country=country_code,
                    category=category,
                    error="A topic is required.",
                    username=username,
                ),
                status=400,
            )
            return

        try:
            username = self._current_username()
            generate_notes(
                topic,
                output_path=NOTES_PATH,
                country=country_label,
                category=category_label,
                username=username,
            )
            notes = NOTES_PATH.read_text(encoding="utf-8") if NOTES_PATH.exists() else ""
            self._send_html(
                _page(
                    topic=topic,
                    country=country_code,
                    category=category,
                    status=f'Briefing generated for "{topic}" in {category_label} ({country_label}) and saved to notes.md.',
                    notes=notes,
                    username=username,
                )
            )
        except Exception as e:
            username = self._current_username()
            existing = NOTES_PATH.read_text(encoding="utf-8") if NOTES_PATH.exists() else ""
            self._send_html(
                _page(
                    topic=topic,
                    country=country_code,
                    category=category,
                    notes=existing,
                    error=str(e),
                    username=username,
                ),
                status=500,
            )

    def log_message(self, format, *args):
        # Keep UI output concise; uncomment for request logs.
        return

    def _send_html(self, content: bytes, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def run_server(host: str | None = None, port: int = 8000):
    initialize_accounts_database()
    host = host or os.getenv("NEWS_AGENT_HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), NewsAgentHandler)
    print(f"News Agent UI running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
