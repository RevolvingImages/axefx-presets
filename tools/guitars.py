"""Read the guitar list, tidy it, and fill in what is needed to draw each guitar.

data/guitars.csv  comes from the spreadsheet and is replaced on every update
data/looks.csv    is edited by hand: body shape, paint and photo for a guitar, matched by brand, model and style

A guitar with no row in looks.csv gets a shape and paint guessed from its model, finish and top wood.
"""
import csv
import re

SHEET_COLUMNS = ["Brand", "Model", "Custom", "Style", "Finish", "Body Wood", "Top Wood", "Fretboard", "Strings", "Scale", "Tuning",
                 "Tuning Name", "Gauge", "Bridge", "Neck Radius", "Configuration", "Bridge Pickup", "Neck / Middle Pickup",
                 "Active/Passive", "Notes"]
LOOK_COLUMNS = ["Shape", "Paint", "Photo", "Photo Credit", "Photo Source", "Photo Note"]
EMPTY = {"n/a", "na", "unknown", "none", "-", "?", "tbd"}
SPELLING = [(r"\bSeymore\b", "Seymour"), (r"\bKieth\b", "Keith"), (r"sustaniac", "Sustainiac"), (r"\bMultiscale Headless\b", "Multiscale, Headless")]

# The first pattern found in "brand model" wins.
SHAPES = [
    (r"\bes-?3[3-9]\d|semi-?hollow|casino|dot\b|sheraton", "semihollow"),
    (r"explorer|\bex\b", "explorer"),
    (r"solar xf?\d", "x"),
    (r"flying v|ultra-?v|\bv\d?\b|\bv-\d|rhoads", "v"),
    (r"mockingbird", "mockingbird"),
    (r"les paul|\blp\b|single ?cut|\bscb\b|\bac2\b|telecaster|\btele\b|eclipse|\bec-\d", "singlecut"),
    (r"stratocaster|\bstrat\b|delos", "strat"),
    (r"\bprs\b|\bsg\b|stormbender|kiesel k\b", "doublecut"),
]
COLORS = {
    "hot pink": "#ff2a93", "pink": "#f0509f", "magenta": "#d0217f", "purple": "#7a35c0", "violet": "#7a35c0", "indigo": "#3a2f9e",
    "navy": "#15254f", "teal": "#168c8c", "turquoise": "#22b5b0", "aqua": "#35bdbd", "tropic": "#19b7b4", "blue": "#2466c9",
    "lime": "#8fd12f", "green": "#26924a", "emerald": "#12804c", "yellow": "#f3cf2e", "gold": "#c9a040", "honey": "#e6a740",
    "amber": "#e09a2b", "orange": "#f27a1a", "crimson": "#a5132f", "red": "#c41a1f", "cherry": "#9c1622", "burgundy": "#5f1226",
    "brown": "#7d4a24", "walnut": "#5b3a24", "tobacco": "#8a5424", "copper": "#b06a3a", "natural": "#d9b981", "silver": "#b9c0c6",
    "grey": "#8f959a", "gray": "#8f959a", "charcoal": "#3c4044", "black": "#1b1c1f", "onyx": "#1b1c1f", "white": "#f0eee7",
    "cream": "#eadfbd", "ivory": "#efe7cf", "sunburst": "#e0922c", "fire": "#e8541a", "night": "#2f3f7c", "cali": "#d9a45a",
}


def clean(value):
    value = " ".join((value or "").split())
    if value.lower() in EMPTY:
        return ""
    for pattern, right in SPELLING:
        value = re.sub(pattern, right, value, flags=re.I)
    return value


def darker(color, amount=.3):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * amount):02x}" for i in (1, 3, 5))


def guess_shape(g):
    name = f"{g['Brand']} {g['Model']}".lower()
    return next((shape for pattern, shape in SHAPES if re.search(pattern, name)), "superstrat")


def guess_paint(g):
    style, top = g["Style"].lower(), g["Top Wood"].lower()
    words = re.findall("|".join(rf"\b{name}\b" for name in sorted(COLORS, key=len, reverse=True)), style)
    colors = list(dict.fromkeys(COLORS[word] for word in words))
    if "sparkle" in style:
        return f"sparkle {colors[0] if colors else '#7d8791'} #ff5d73 #ffd24a #46d17f #4aa8ff #c06bff"
    if not colors:
        colors = [COLORS["natural"]] if top or not style else ["#8d979d"]
    first, last = colors[0], colors[-1] if len(colors) > 1 else darker(colors[0])
    if "swirl" in style:
        return " ".join(["swirl", first, last, *colors[2:]])
    if "burst" in style:
        return f"burst {first} {last}"
    if "fade" in style or len(colors) > 1:
        return f"fade {first} {last}"
    if "spalted" in top:
        return f"spalt {first} #35261a"
    if "raw" in g["Finish"].lower() or "open pore" in style:
        return f"grain {first} {last}"
    return f"solid {first}"


def number_of_strings(g):
    found = re.search(r"\d+", g["Strings"]) or re.search(r"\b(\d+)\b", g["Tuning Name"])
    count = int(found[0]) if found else len(re.findall(r"[A-G]", g["Tuning"]))
    return count if 4 <= count <= 12 else 6


def prepare(g, look):
    """Turn one spreadsheet row into a guitar that the pages can show and draw."""
    g = {key: clean(g.get(key)) for key in SHEET_COLUMNS}
    g["Custom"] = "Y" if g["Custom"].upper().startswith("Y") else "N"
    g["strings"] = number_of_strings(g)
    g["bass"] = "bass" in f"{g['Notes']} {g['Model']}".lower()
    lengths = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", g["Scale"])]
    lengths = [n for n in lengths if 20 <= n <= 40][:2]
    g["scale"] = (min(lengths), max(lengths)) if lengths else ((34, 34) if g["bass"] else (25.5, 25.5))
    if re.fullmatch(r"H\s*sustainiac", g["Configuration"], re.I):
        g["Configuration"] = "H + Sustainiac"
    layout = g["Configuration"].upper()
    g["pickups"] = "" if "PIEZO" in layout else "HH" if "+" in layout else re.sub(r"[^HS]", "", layout)[:3] or "HH"
    look = look or {}
    g.update({key: clean(look.get(key)) for key in LOOK_COLUMNS})
    g["Shape"] = g["Shape"] or guess_shape(g)
    g["Paint"] = g["Paint"] or guess_paint(g)
    g["name"] = f"{g['Brand']} {g['Model']}".strip()
    return g


def key(row):
    return tuple(clean(row.get(name)).lower() for name in ("Brand", "Model", "Style"))


def load(folder):
    def rows(name):
        with open(folder / name, newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    looks = {key(row): row for row in rows("looks.csv")}
    guitars, used = [], set()
    for row in rows("guitars.csv"):
        g = prepare(row, looks.get(key(row)))
        base = re.sub(r"[^a-z0-9]+", "-", f"{g['name']} {g['Style']}".lower()).strip("-") or "guitar"
        slug, n = base, 2
        while slug in used:
            slug, n = f"{base}-{n}", n + 1
        used.add(slug)
        g["slug"], g["presets"] = slug, []
        guitars.append(g)
    return guitars
