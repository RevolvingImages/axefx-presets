#!/usr/bin/env python3
"""Rebuild site/index.html from the preset pages in site/presets.

Run from anywhere after adding, changing or removing a preset page:
    python3 tools/build_index.py
"""
import html
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Axe-Fx III Presets</title>
<meta name="description" content="Guitar tone presets for the Fractal Audio Axe-Fx III, with block settings, scenes and signal chains.">
<style>
:root{{color-scheme:light dark;--pg:#e9edef;--ink:#1b2428;--mut:#55646b;--ln:#c3cdd1;--hi:#dbe2e5;--lk:#1c5f86;--sel:#ffc02e;--f:Bahnschrift,"DIN Alternate","Roboto Condensed","Segoe UI",sans-serif}}
@media(prefers-color-scheme:dark){{:root{{--pg:#161c1f;--ink:#dfe6e8;--mut:#9dacb2;--ln:#39464c;--hi:#28333a;--lk:#86c4e8}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--pg);color:var(--ink);font:16px/1.5 "Segoe UI",system-ui,sans-serif}}
.in{{max-width:1180px;margin:0 auto;padding:36px 20px 70px}}
h1{{font:600 clamp(32px,5vw,54px)/1.05 var(--f);margin:0 0 8px;text-wrap:balance}}
header p{{margin:0 0 28px;color:var(--mut);font-size:18px;max-width:65ch}}
ul{{list-style:none;margin:0;padding:0;border-top:1px solid var(--ln)}}
li{{border-bottom:1px solid var(--ln)}}
li a{{display:grid;grid-template-columns:5fr 4fr;gap:2px 32px;padding:16px 12px;color:inherit;text-decoration:none}}
li a:hover{{background:var(--hi)}}
a:focus-visible{{outline:3px solid var(--sel);outline-offset:-3px}}
h2{{font:600 23px/1.2 var(--f);margin:0 0 3px;color:var(--lk)}}
li p{{margin:0}}
.rig{{color:var(--mut);font-size:15px}}
@media(max-width:700px){{li a{{grid-template-columns:1fr;gap:6px;padding:16px 4px}}}}
</style></head><body><div class="in">
<header><h1>Axe-Fx III Presets</h1><p>Each page has a clickable signal chain, the settings for every block, and the scenes.</p></header>
<main><ul>
{items}
</ul></main>
</div></body></html>
"""

ITEM = """<li><a href="presets/{file}"><div><h2>{title}</h2><p>{style}</p></div><div class="rig"><p>{guitar}</p><p>{tuning}</p></div></a></li>"""


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def find(pattern, page, path):
    match = re.search(pattern, page, re.S)
    if not match:
        raise SystemExit(f"{path.name}: could not find {pattern!r}")
    return text(match[1])


def row(label, page, path):
    return find(rf"<t[dh][^>]*>\s*(?:<strong>)?{label}(?:</strong>)?\s*</t[dh]>\s*<td[^>]*>(.*?)</td>", page, path)


def read(path):
    page = path.read_text(encoding="utf-8")
    return {
        "file": path.name,
        "title": find(r"<h1[^>]*>(.*?)</h1>", page, path),
        "style": find(r"<header.*?<p>(.*?)</p>", page, path),
        "guitar": row("Guitar", page, path),
        "tuning": row("Tuning", page, path).split(" (low to high)")[0],
    }


presets = sorted((read(p) for p in (SITE / "presets").glob("*.html")), key=lambda p: p["title"].casefold())
items = "\n".join(ITEM.format(**{k: html.escape(v) for k, v in p.items()}) for p in presets)
(SITE / "index.html").write_text(PAGE.format(items=items), encoding="utf-8")
print(f"Linked {len(presets)} presets")
