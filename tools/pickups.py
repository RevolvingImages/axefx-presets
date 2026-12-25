"""Read the pickup guide in data/pickups.md and find which guitars have each pickup."""
import html
import re

POSITIONS = ("bridge", "middle", "neck")


def plain(value):
    """A pickup name for comparing: no notes in brackets, one kind of apostrophe, lower case, single spaces."""
    return " ".join(re.sub(r"\([^)]*\)", " ", value).replace("’", "'").lower().split())


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("'", "").replace("+", " plus")).strip("-")


def inline(value):
    value = html.escape(value, quote=False)
    value = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m[2].replace(chr(34), "%22")}">{m[1]}</a>', value)


def resistance(value):
    """Figures in kΩ by position, or under "any" when one figure covers them all."""
    figures = {}
    for part in value.split("·"):
        found = re.search(r"(\d+(?:\.\d+)?)(?:–(\d+(?:\.\d+)?))?\s*kΩ", part)
        if found:
            named = [p for p in POSITIONS if p in part[:found.start()].lower()]
            for position in named or ["any"]:
                figures[position] = max(float(n) for n in found.groups() if n)
    return figures


def load(path):
    """Sections in page order: {"name", "intro", "pickups"}."""
    sections, pickup = [], None
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    for line in filter(None, map(str.strip, text.splitlines())):
        if line.startswith("### "):
            name, _, about = line[4:].partition(" — ")
            pickup = {"name": name, "about": about, "slug": slugify(name), "fields": {}, "text": [], "guitars": []}
            sections[-1]["pickups"].append(pickup)
        elif line.startswith("## "):
            sections.append({"name": line[3:], "slug": slugify(line[3:]), "intro": [], "pickups": []})
            pickup = None
        elif pickup and line.startswith("- ") and ": " in line:
            key, value = line[2:].split(": ", 1)
            pickup["fields"][key] = value
        else:
            (pickup["text"] if pickup else sections[-1]["intro"]).append(inline(line))
    for section in sections:
        for p in section["pickups"]:
            p["match"] = [plain(m) for m in p["fields"].pop("Match", p["name"]).split(";")]
            p["kohm"] = resistance(p["fields"].get("DC resistance", ""))
    return sections


def finder(sections):
    """A function giving the pickup for a name in the spreadsheet, or None. The longest match wins, so Solar+ is not Solar."""
    known = sorted(((m, p) for s in sections for p in s["pickups"] for m in p["match"]), key=lambda pair: -len(pair[0]))
    return lambda name: next((p for m, p in known if m in plain(name)), None)


def fitted(g):
    """(position, name) for every pickup in a guitar. Two names in the neck / middle column are the neck, then the middle."""
    found = [("bridge", g["Bridge Pickup"])] if g["Bridge Pickup"] else []
    found += zip(("neck", "middle"), filter(None, g["Neck / Middle Pickup"].split(" / ")))
    piezo = next((n for n in g["Notes"].split(", ") if "piezo" in n.lower()), "")
    if piezo or "piezo" in g["Configuration"].lower():
        found.append(("piezo", piezo_name(g, piezo)))
    return found


def piezo_name(g, note):
    """A piezo noted without a maker is the guitar maker's own."""
    return note if note and note.lower() != "piezo" else f"{g['Brand']} piezo"


def assign(guitars, find):
    """Add each guitar to its pickups as (guitar, positions), and report the pickups that have no entry."""
    for g in guitars:
        places = {}
        for position, name in fitted(g):
            p = find(name)
            if p:
                places.setdefault(p["slug"], (p, []))[1].append(position)
            else:
                print(f"Note: no entry in data/pickups.md for {name!r} in the {g['name']} ({g['Style']})")
        for p, positions in places.values():
            p["guitars"].append((g, positions))
