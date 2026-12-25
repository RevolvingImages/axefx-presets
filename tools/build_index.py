#!/usr/bin/env python3
"""Rebuild the home page and the guitar collection page.

site/index.html    from the preset pages in site/presets and data/guitars.csv
site/guitars.html  from data/guitars.csv

Run from anywhere after changing a preset page or the guitar list:
    python3 tools/build_index.py
"""
import colorsys
import csv
import html
import json
import re
from pathlib import Path

from draw_guitar import draw, paint_parts

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TEMPLATES = ROOT / "tools" / "templates"
SPECS = ["Finish", "Body Wood", "Top Wood", "Fretboard", "Strings", "Scale", "Tuning", "Gauge", "Neck Radius", "Bridge",
         "Configuration", "Bridge Pickup", "Neck / Middle Pickup", "Active/Passive", "Notes"]
LABELS = {"Body Wood": "Body", "Top Wood": "Top", "Gauge": "String gauge", "Neck Radius": "Fretboard radius",
          "Configuration": "Pickup layout", "Bridge Pickup": "Bridge pickup", "Neck / Middle Pickup": "Neck / middle pickup",
          "Active/Passive": "Electronics"}
HOME_ROW = 11  # guitars shown on the home page

esc = html.escape


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def find(pattern, page, path):
    match = re.search(pattern, page, re.S)
    if not match:
        raise SystemExit(f"{path.name}: could not find {pattern!r}")
    return text(match[1])


def row(label, page, path):
    return find(rf"<t[dh][^>]*>\s*(?:<strong>)?{label}(?:</strong>)?\s*</t[dh]>\s*<td[^>]*>(.*?)</td>", page, path)


def read_preset(path):
    page = path.read_text(encoding="utf-8")
    return {
        "file": path.name,
        "title": find(r"<h1[^>]*>(.*?)</h1>", page, path),
        "style": find(r"<header.*?<p>(.*?)</p>", page, path),
        "guitar": row("Guitar", page, path),
        "tuning": row("Tuning", page, path).split(" (low to high)")[0],
    }


def color_order(guitar):
    """Rainbow order by the most vivid paint color, with neutral finishes last, light to dark."""
    kind, colors, _ = paint_parts(guitar["Paint"])
    colors = colors[:1] if kind == "sparkle" else colors[:2]
    hsv = [colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))) for c in colors if len(c) == 7]
    hue, saturation, value = max(hsv, key=lambda c: c[1] * c[2])
    if saturation * value < .4 or kind in ("picasso", "flake"):
        return 1, -hsv[0][2]
    return 0, (hue + .06) % 1


def read_guitars():
    with open(ROOT / "data" / "guitars.csv", newline="", encoding="utf-8") as file:
        guitars = list(csv.DictReader(file))
    for g in guitars:
        g["name"] = f"{g['Brand']} {g['Model']}"
        g["slug"] = re.sub(r"[^a-z0-9]+", "-", f"{g['name']} {g['Style']}".lower()).strip("-")
        g["presets"] = []
    if len({g["slug"] for g in guitars}) != len(guitars):
        raise SystemExit("data/guitars.csv: two guitars share the same brand, model and style")
    return sorted(guitars, key=color_order)


def guitar_for(preset, guitars):
    """The guitar a preset names, such as "Kiesel A2 (Brown Burst)", or None if it is unclear."""
    named = preset["guitar"]
    found = [g for g in guitars if re.match(re.escape(g["name"]) + r"(?![\w-])", named)]
    if "(" in named:
        found = [g for g in found if f"({g['Style']})" in named]
    if len(found) != 1:
        print(f"Note: {preset['file']} names {named!r}, which matches {len(found)} guitars")
        return None
    return found[0]


def notes(tuning):
    return " ".join(re.findall(r"[A-G][#b]?", tuning))


def picture(g):
    if g["Photo"]:
        return f'<img src="guitars/{esc(g["Photo"])}" alt="" loading="lazy">'
    return draw(g)


def card(g):
    kinds = " ".join(filter(None, [
        "multiscale" if "Multiscale" in g["Notes"] else "", "preset" if g["presets"] else "", "custom" if g["Custom"] == "Y" else ""]))
    words = " ".join([g["name"], *(g[k] for k in ("Style", "Tuning Name", *SPECS))]).lower()
    return (f'<li data-maker="{esc(g["Brand"])}" data-strings="{g["Strings"]}" data-bridge="{esc(bridge_group(g["Bridge"]))}" '
            f'data-tuning="{esc(g["Tuning Name"])}" data-is="{kinds}" data-scale="{g["Scale"].split("-")[-1]}" data-words="{esc(words)}">'
            f'<a href="#{g["slug"]}">{picture(g)}<strong>{esc(g["name"])}</strong><span>{esc(g["Style"])}</span></a></li>')


def bridge_group(name):
    if name in ("Fixed", "Evertune"):
        return name
    return "Locking tremolo" if "Floyd" in name or "Edge" in name else "Tremolo"


def details(g):
    specs = []
    for key in SPECS:
        value = g[key]
        if key == "Tuning":
            value = f"{g['Tuning Name']}: {notes(value)}"
        elif key == "Scale":
            value += " in"
        elif key == "Gauge" and value == "Factory":
            value = "Factory set"
        if value:
            specs.append([LABELS.get(key, key), value])
    return {"name": g["name"], "style": g["Style"], "custom": g["Custom"] == "Y", "specs": specs,
            "presets": [[p["file"], p["title"], p["style"]] for p in g["presets"]],
            "photo": [g["Photo Credit"], g["Photo Source"], g["Photo Note"]] if g["Photo"] else None}


def options(values):
    return "".join(f"<option>{esc(v)}</option>" for v in sorted(set(values), key=str.casefold))


def write(name, **parts):
    page = (TEMPLATES / name).read_text(encoding="utf-8").replace("{{style}}", (TEMPLATES / "style.css").read_text(encoding="utf-8").strip())
    for key, value in parts.items():
        page = page.replace("{{" + key + "}}", str(value))
    (SITE / name).write_text(page, encoding="utf-8")


presets = sorted((read_preset(p) for p in (SITE / "presets").glob("*.html")), key=lambda p: p["title"].casefold())
guitars = read_guitars()
for p in presets:
    p["match"] = guitar_for(p, guitars)
    if p["match"]:
        p["match"]["presets"].append(p)

counts = {s: sum(g["Strings"] == s for g in guitars) for s in sorted({g["Strings"] for g in guitars}, key=int)}
write("guitars.html",
      total=len(guitars),
      cards="\n".join(card(g) for g in guitars),
      chips="".join(f'<button type="button" data-strings="{s}" aria-pressed="false">{s}-string{" bass" if s == "5" else ""} <span>{n}</span></button>' for s, n in counts.items()),
      makers=options(g["Brand"] for g in guitars),
      bridges=options(bridge_group(g["Bridge"]) for g in guitars),
      tunings=options(g["Tuning Name"] for g in guitars),
      data=json.dumps({g["slug"]: details(g) for g in guitars}, ensure_ascii=False).replace("</", "<\\/"))

step = len(guitars) / HOME_ROW
write("index.html",
      total=len(guitars),
      row="\n".join(f'<li><a href="guitars.html#{g["slug"]}" aria-label="{esc(g["name"])}, {esc(g["Style"])}">{draw(g)}</a></li>'
                    for g in (guitars[int(i * step)] for i in range(HOME_ROW))),
      presets="\n".join(
          f'<li><a href="presets/{esc(p["file"])}"><i>{draw(p["match"], crop="body") if p["match"] else ""}</i>'
          f'<div><h3>{esc(p["title"])}</h3><p>{esc(p["style"])}</p></div>'
          f'<div class="rig"><p>{esc(p["guitar"])}</p><p>{esc(p["tuning"])}</p></div></a></li>' for p in presets))
print(f"Linked {len(presets)} presets and {len(guitars)} guitars")
