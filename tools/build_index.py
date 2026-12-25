#!/usr/bin/env python3
"""Rebuild the home page, the guitar collection page and the pickup guide.

site/index.html    from the preset pages in site/presets and the guitar list
site/guitars.html  from the guitar list: data/guitars.csv and data/looks.csv
site/pickups.html  from data/pickups.md and the guitar list

Run from anywhere after changing a preset page, the guitar list or the pickup guide:
    python3 tools/build_index.py
"""
import colorsys
import html
import json
import re
from pathlib import Path

import pickups
from draw_guitar import draw, paint_parts
from guitars import load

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


def webp_size(path):
    """Width and height attributes for a WebP with transparency, so the page doesn't jump while photos load."""
    head = path.read_bytes()[:30]
    if head[8:16] != b"WEBPVP8X":
        return ""
    width, height = (int.from_bytes(head[i:i + 3], "little") + 1 for i in (24, 27))
    return f' width="{width}" height="{height}"'


def picture(g, crop=None):
    if g["Photo"]:
        return f'<img src="guitars/{esc(g["Photo"])}"{webp_size(SITE / "guitars" / g["Photo"])} alt="" loading="lazy">'
    return draw(g, crop=crop)


def card(g):
    kinds = " ".join(filter(None, [
        "multiscale" if "Multiscale" in g["Notes"] else "", "preset" if g["presets"] else "", "custom" if g["Custom"] == "Y" else ""]))
    words = " ".join([g["name"], *(g[k] for k in ("Style", "Tuning Name", *SPECS))]).lower()
    return (f'<li data-maker="{esc(g["Brand"])}" data-strings="{g["strings"]}" data-bridge="{esc(bridge_group(g["Bridge"]))}" '
            f'data-tuning="{esc(g["Tuning Name"])}" data-is="{kinds}" data-scale="{g["scale"][1]:g}" data-words="{esc(words)}">'
            f'<a href="#{g["slug"]}">{picture(g)}<strong>{esc(g["name"])}</strong><span>{esc(g["Style"])}</span></a></li>')


def bridge_group(name):
    if name in ("Fixed", "Evertune"):
        return name
    if "Floyd" in name or "Edge" in name:
        return "Locking tremolo"
    return "Tremolo" if any(word in name for word in ("Trem", "Vibr", "Bigsby")) else name


def linked(key, value, g):
    """A spec that names pickups becomes [text, pickup] pairs, so the page can link to the pickup guide."""
    if key == "Configuration":
        parts, names, between = [value], [f"{g['Brand']} {value}"] if value.lower() == "piezo" else [""], ""
    elif key in ("Bridge Pickup", "Neck / Middle Pickup"):
        parts = names = value.split(" / ")
        between = " / "
    elif key == "Notes":
        parts, between = value.split(", "), ", "
        names = [pickups.piezo_name(g, part) if "piezo" in part.lower() else "" for part in parts]
    else:
        return value
    found = [pickup_for(name) if name else None for name in names]
    if not any(found):
        return value
    return [[(between if i else "") + part, p["slug"] if p else ""] for i, (part, p) in enumerate(zip(parts, found))]


def details(g):
    specs = []
    for key in SPECS:
        value = g[key]
        if key == "Tuning":
            value = ": ".join(filter(None, [g["Tuning Name"], notes(value)]))
        elif key == "Scale":
            value += " in" if value else ""
        elif key == "Gauge" and value == "Factory":
            value = "Factory set"
        if value:
            specs.append([LABELS.get(key, key), linked(key, value, g)])
    return {"name": g["name"], "style": g["Style"], "custom": g["Custom"] == "Y", "specs": specs,
            "presets": [[p["file"], p["title"], p["style"]] for p in g["presets"]],
            "photo": [g["Photo Credit"], g["Photo Source"], g["Photo Note"]] if g["Photo"] and g["Photo Credit"] else None}


def options(values):
    return "".join(f"<option>{esc(v)}</option>" for v in sorted(set(filter(None, values)), key=str.casefold))


def write(name, **parts):
    page = (TEMPLATES / name).read_text(encoding="utf-8").replace("{{style}}", (TEMPLATES / "style.css").read_text(encoding="utf-8").strip())
    for key, value in parts.items():
        page = page.replace("{{" + key + "}}", str(value))
    (SITE / name).write_text(page, encoding="utf-8")


def ladder(sections):
    """One row per pickup with a DC resistance, hottest first, showing the positions the guitars use."""
    rows = []
    for p in (p for s in sections for p in s["pickups"]):
        used = {place for _, places in p["guitars"] for place in places}
        value = {place: p["kohm"].get(place, p["kohm"].get("any")) for place in used}
        bridge = value.get("bridge")
        others = sorted({value[k] for k in ("neck", "middle") if value.get(k)}, reverse=True)
        if bridge or others:
            rows.append((max([bridge or 0, *others]), p, bridge, others))
    for _, p, bridge, others in sorted(rows, key=lambda r: (-r[0], r[1]["name"])):
        marks = [*(("dot o", n) for n in others), *([("dot", bridge)] if bridge else [])]
        low, high = min(n for _, n in marks), max(n for _, n in marks)
        line = f'<i style="left:{across(low)};right:{across(high, right=True)}"></i>' if high > low else ""
        dots = "".join(f'<span class="{c}" style="left:{across(n)}"></span>' for c, n in marks)
        spoken = ", ".join(filter(None, [f"bridge {bridge:g} kΩ" if bridge else "",
                                         f"neck or middle {' and '.join(f'{n:g}' for n in others)} kΩ" if others else ""]))
        shown = " / ".join(str(n) for n in [*([bridge] if bridge else []), *others])
        yield (f'<li><a class="rung" href="#{p["slug"]}"><span><b>{esc(p["name"])}</b> {esc(p["maker"])}</span>'
               f'<span class="plot" aria-hidden="true">{line}{dots}</span>'
               f'<span class="v" aria-label="{spoken}">{shown} kΩ</span></a></li>')


def across(kohm, right=False):
    """Where a DC resistance falls on the chart, which runs from 2 to 20 kΩ."""
    share = min(max((kohm - 2) / 18, 0), 1) * 100
    return f"{100 - share if right else share:.4g}%"


def entry(p):
    facts = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in p["fields"].items())
    has = "".join(f'<li><a href="guitars.html#{g["slug"]}">{picture(g, crop="body")}<span><strong>{esc(g["name"])}</strong>'
                  f'<span>{esc(g["Style"])}{"" if places == ["piezo"] else ", " + " and ".join(places)}</span></span></a></li>'
                  for g, places in p["guitars"])
    about = f'<p class="about">{esc(p["about"])}</p>' if p["about"] else ""
    return (f'<article class="pickup" id="{p["slug"]}"><div><h3>{esc(p["name"])}</h3>{about}<dl class="facts">{facts}</dl>'
            f'<h4>Fitted to</h4><ul class="has">{has}</ul></div>'
            f'<div class="words">{"".join(f"<p>{t}</p>" for t in p["text"])}</div></article>')


presets = sorted((read_preset(p) for p in (SITE / "presets").glob("*.html")), key=lambda p: p["title"].casefold())
guitars = sorted(load(ROOT / "data"), key=color_order)
for p in presets:
    p["match"] = guitar_for(p, guitars)
    if p["match"]:
        p["match"]["presets"].append(p)

guide = pickups.load(ROOT / "data" / "pickups.md")
pickup_for = pickups.finder(guide)
pickups.assign(sorted(guitars, key=lambda g: (g["name"].casefold(), g["Style"].casefold())), pickup_for)
for section in guide:
    section["pickups"] = [dict(p, maker="" if section["name"] in (p["name"].split()[0], "Everything else") else section["name"])
                          for p in section["pickups"] if p["guitars"]]
guide = [section for section in guide if section["pickups"]]
total_pickups = sum(len(section["pickups"]) for section in guide)

counts = {s: sum(g["strings"] == s for g in guitars) for s in sorted({g["strings"] for g in guitars})}
basses = {s for s in counts if all(g["bass"] for g in guitars if g["strings"] == s)}
write("guitars.html",
      total=len(guitars),
      cards="\n".join(card(g) for g in guitars),
      chips="".join(f'<button type="button" data-strings="{s}" aria-pressed="false">{s}-string{" bass" if s in basses else ""} <span>{n}</span></button>' for s, n in counts.items()),
      makers=options(g["Brand"] for g in guitars),
      bridges=options(bridge_group(g["Bridge"]) for g in guitars),
      tunings=options(g["Tuning Name"] for g in guitars),
      data=json.dumps({g["slug"]: details(g) for g in guitars}, ensure_ascii=False).replace("</", "<\\/"))

row = [g for g in guitars if g["Photo"]]
if len(row) < HOME_ROW:
    row = guitars
shown = min(HOME_ROW, len(row))
step = len(row) / shown
write("index.html",
      total=len(guitars),
      row="\n".join(f'<li><a href="guitars.html#{g["slug"]}" aria-label="{esc(g["name"])}, {esc(g["Style"])}">{picture(g)}</a></li>'
                    for g in (row[int(i * step)] for i in range(shown))),
      presets="\n".join(
          f'<li><a href="presets/{esc(p["file"])}"><i>{picture(p["match"], crop="body") if p["match"] else ""}</i>'
          f'<div><h3>{esc(p["title"])}</h3><p>{esc(p["style"])}</p></div>'
          f'<div class="rig"><p>{esc(p["guitar"])}</p><p>{esc(p["tuning"])}</p></div></a></li>' for p in presets))

bands = [("Vintage", "under 8 kΩ", 2), ("Medium", "8–11", 8), ("Hot", "11–14", 11), ("Very hot", "14–17", 14), ("Extreme", "over 17", 17)]
write("pickups.html",
      total=total_pickups,
      **{f"at{n}": across(n) for n in (8, 11, 14, 17)},
      bands="".join(f'<span style="left:{across(start)}">{name}<small>{limits}</small></span>' for name, limits, start in bands),
      ladder="\n".join(ladder(guide)),
      makers="".join(f'<a href="#{s["slug"]}">{esc(s["name"])}</a>' for s in guide),
      sections="\n".join(f'<section class="in maker" id="{s["slug"]}"><h2>{esc(s["name"])}</h2>{"".join(f"<p>{t}</p>" for t in s["intro"])}\n'
                         + "\n".join(entry(p) for p in s["pickups"]) + "</section>" for s in guide))
print(f"Linked {len(presets)} presets, {len(guitars)} guitars and {total_pickups} pickups")
