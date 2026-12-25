"""Draw a guitar as SVG from its row in data/guitars.csv.

Units are tenths of an inch, with the bridge at (0, 0) and the neck pointing up,
so scale lengths, fret positions and fanned frets are true to each guitar.
Body outlines and paint colors are illustrations, set by the Shape and Paint columns.
"""
import itertools
import math
import random

BODIES = {
    "superstrat": "M-12-60C-19-74-29-92-43-108C-53-115-61-104-59-90C-56-75-49-63-51-46C-54-28-67-12-67 14C-67 43-42 57-4 55C36 58 65 41 64 13C63-11 48-25 47-44C46-58 53-70 55-84C55-95 46-98 38-91C28-81 20-68 12-58Z",
    "strat": "M-12-60C-20-72-28-92-42-106C-54-114-64-104-61-88C-58-72-49-62-51-46C-54-28-67-14-67 14C-67 44-40 57-2 56C38 57 66 44 65 14C64-12 48-24 47-44C46-58 55-66 56-80C56-94 44-97 35-88C26-78 20-68 12-58Z",
    "doublecut": "M-12-62C-20-72-30-90-44-98C-56-102-63-90-60-76C-57-62-50-56-51-42C-53-24-68-10-68 16C-68 46-38 60 0 60C38 60 68 46 68 16C68-10 53-24 51-42C50-56 56-62 57-76C58-90 50-98 40-92C28-84 20-70 12-62Z",
    "singlecut": "M-12-78C-24-90-44-94-56-82C-66-70-62-56-54-46C-50-38-53-28-58-18C-68-4-70 10-68 24C-64 50-34 62 0 62C36 62 66 48 68 20C69-2 54-20 48-36C44-48 54-56 56-70C56-82 46-86 38-78C30-68 22-60 12-58Z",
    "semihollow": "M-12-72C-20-82-34-96-54-94C-74-90-78-70-70-54C-64-42-60-36-64-24C-72-8-82 6-82 28C-82 62-46 78 0 78C46 78 82 62 82 28C82 6 72-8 64-24C60-36 64-42 70-54C78-70 74-90 54-94C34-96 20-82 12-72Z",
    "v": "M-12-70C-24-66-28-58-32-46C-46-2-66 44-82 84C-86 98-72 102-62 94C-44 78-24 54-10 40C-4 34 4 34 10 40C24 54 44 78 62 94C72 102 86 98 82 84C66 44 46-2 32-46C28-58 24-66 12-70Z",
    "explorer": "M-12-60L-50-62C-60-62-64-54-60-46L-44-8L-70 78C-73 90-64 96-54 91L50 58C62 54 66 44 62 34L46-14L58-88C59-100 50-104 42-96L12-56Z",
    "x": "M-11-72C-13-66-22-66-38-60C-36-46-32-34-32-20C-36 10-62 66-86 124C-58 84-24 40 6 39C32 40 52 58 70 77C62 44 38 10 34-16C36-40 54-74 69-108C48-94 28-70 18-66C13-65 12-68 11-72Z",
    "mockingbird": "M-12-60C-22-70-36-92-52-96C-60-96-62-86-58-76C-52-62-48-52-50-38C-54-20-74 4-76 30C-76 48-60 56-44 50C-26 42-12 44 0 54C18 68 46 74 70 66C62 48 54 30 50 10C46-10 46-30 52-50C58-74 66-96 74-116C54-108 26-86 12-58Z",
}
FRETS = {"strat": 22, "semihollow": 22, "explorer": 22, "x": 22, "singlecut": 22, "doublecut": 24, "mockingbird": 24}
THREE_A_SIDE = {"semihollow", "singlecut", "doublecut"}
BOARDS = {"maple": "#d9b27c", "roasted": "#a56a35", "pale moon": "#b79a72", "blue": "#2f63a8", "purple": "#6b3a9c",
          "pink": "#d4568f", "aqua": "#2f9fa0", "rosewood": "#4a2c1f", "less color": "#4b3a2e"}
ids = itertools.count()


def paint_parts(spec):
    kind, *colors = spec.split()
    guard = next((c[6:] for c in colors if c.startswith("guard=")), None)
    return kind, [c for c in colors if not c.startswith("guard=")], guard


def board_color(name):
    name = name.lower()
    for key in ("roasted", "pale moon", "blue", "purple", "pink", "aqua", "rosewood", "less color", "maple"):
        if key in name:
            return BOARDS[key]
    return "#211c1a"


def scales(text):
    """Treble and bass side scale lengths, in tenths of an inch."""
    values = [float(v) * 10 for v in text.split("-")]
    return values[0], values[-1]


def blobs(rng, color, count, size, opacity):
    out = []
    for _ in range(count):
        x, y, r = rng.uniform(-75, 75), rng.uniform(-115, 95), rng.uniform(*size)
        out.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{r:.1f}" ry="{r * rng.uniform(.5, 1):.1f}"/>')
    return f'<g fill="none" stroke="{color}" stroke-width="1.3" opacity="{opacity}">{"".join(out)}</g>'


def waves(rng, colors, step, width, amp, opacity=1):
    out = []
    for i, x in enumerate(range(-95, 96, step)):
        a, b = (rng.uniform(-amp, amp) for _ in range(2))
        out.append(f'<path d="M{x}-125C{x + a:.0f}-60 {x + b:.0f} 0 {x + a / 2:.0f} 105" stroke="{colors[i % len(colors)]}" '
                   f'stroke-width="{width * rng.uniform(.5, 1.5):.1f}"/>')
    return f'<g fill="none" opacity="{opacity}">{"".join(out)}</g>'


def texture(rng, kind, colors, top):
    top = top.lower()
    out = ""
    if kind == "grain":
        out += waves(rng, [colors[1]], 7, 1.6, 9, .7)
    elif kind == "swirl":
        out += waves(rng, colors[1:] + colors[:1], 11, 9, 60)
    elif kind == "spalt":
        out += waves(rng, [colors[1]], 17, 2.2, 55, .85) + blobs(rng, colors[1], 9, (4, 16), .45)
    elif kind == "flake":
        for color in colors[1:]:
            out += f'<g fill="{color}" opacity=".6">' + "".join(
                f'<ellipse cx="{rng.uniform(-70, 70):.0f}" cy="{rng.uniform(-110, 60):.0f}" rx="{rng.uniform(6, 22):.0f}" ry="{rng.uniform(5, 15):.0f}"/>'
                for _ in range(9)) + "</g>"
        out += blobs(rng, "#2a1a10", 14, (3, 14), .5)
    elif kind == "sparkle":
        for color in colors[1:] + ["#fff"]:
            dots = "".join(f"M{rng.uniform(-72, 72):.0f} {rng.uniform(-118, 60):.0f}h2" for _ in range(65))
            out += f'<path d="{dots}" stroke="{color}" stroke-width="2"/>'
    elif kind == "picasso":
        for i in range(60):
            x, y = rng.uniform(-70, 70), rng.uniform(-110, 60)
            points = " ".join(f"{x + rng.uniform(-26, 26):.0f},{y + rng.uniform(-22, 22):.0f}" for _ in range(4))
            out += f'<polygon points="{points}" fill="{colors[1 + i % (len(colors) - 1)]}" stroke="#1a1817" stroke-width="1.6"/>'
    elif kind == "mirror":
        for i in range(12):
            y, w = rng.uniform(-105, 50), rng.uniform(14, 50)
            shape = f"M0 {y:.0f}Q{w * .6:.0f} {y - 26:.0f} {w:.0f} {y + rng.uniform(-24, 24):.0f}Q{w * .4:.0f} {y + 16:.0f} 0 {y + 10:.0f}Z"
            out += f'<g fill="{colors[1 + i % 2]}"><path d="{shape}"/><path d="{shape}" transform="scale(-1 1)"/></g>'
    if "burl" in top and kind != "flake":
        out += blobs(rng, "#1a0d08", 34, (2, 11), .28) + blobs(rng, "#fff", 20, (2, 9), .16)
    if "flame" in top or "zebra" in top:
        dark, gap = (.42, 9) if "zebra" in top else (.17, 7)
        lines = "".join(f"M-90 {y}Q-45 {y + rng.uniform(-8, 8):.0f} 0 {y + 3}T90 {y}" for y in range(-122, 104, gap))
        out += f'<path d="{lines}" fill="none" stroke="#1a0b04" stroke-width="{gap * .42:.1f}" opacity="{dark}"/>'
    return out


def pickups(config, neck_y, slant, half, active):
    """Pickup rectangles, bridge first. slant is how far the bass side sits below the treble side."""
    letters = {"H + Sustainiac": "HH", "Piezo": ""}.get(config, config)
    spots = {0: [], 2: [-14, neck_y], 3: [-14, (neck_y - 14) / 2, neck_y]}[len(letters)]
    out = ""
    for letter, y in zip(letters, spots):
        tilt = math.degrees(math.atan2(-slant * (.9 if y == -14 else .4), half * 2.6))
        w, h = half * 2 + 13, 14 if letter == "H" else 7
        fill = "#131415" if active else "#1d1b1a"
        poles = "" if active else "".join(
            f'<circle cx="{x * half / 2.5:.1f}" cy="{y - (3 if letter == "H" else 0):.1f}" r="1.1"/>' for x in (-2.5, -1.5, -.5, .5, 1.5, 2.5))
        out += (f'<g transform="rotate({tilt:.1f} 0 {y:.1f})"><rect x="{-w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="2" '
                f'fill="{fill}" stroke="#000" stroke-width=".8"/><g fill="#c9ccd0">{poles}</g></g>')
    return out


def bridge(name, half, slant, headless, piezo):
    w = half * 2 + 9
    metal = 'fill="#a9afb5" stroke="#33383c" stroke-width=".8"'
    arm = f'<path d="M{half + 2:.0f} 3Q{half + 22:.0f}-4 {half + 24:.0f}-44" fill="none" stroke="#c3c8cd" stroke-width="2.4" stroke-linecap="round"/>'
    if piezo:
        return f'<path d="M-26-3Q0-7 26-3L30 7Q0 3-30 7Z" fill="#2a1b14"/>'
    if "Vibrola" in name:
        return (f'<rect x="{-w / 2:.1f}" y="-3" width="{w:.1f}" height="6" rx="2" {metal}/>'
                f'<path d="M-9 26H9L13 74H-13Z" {metal}/><rect x="-12" y="22" width="24" height="7" rx="3" {metal}/>{arm}')
    if name == "Evertune":
        return f'<rect x="{-w / 2 - 2:.1f}" y="-6" width="{w + 4:.1f}" height="19" rx="2" fill="#2b2e31" stroke="#0b0c0d"/><rect x="{-w / 2:.1f}" y="-4" width="{w:.1f}" height="6" {metal}/>'
    body = f'<polygon points="{-w / 2:.1f},{slant - 3:.1f} {w / 2:.1f},-3 {w / 2:.1f},{16 if headless else 9} {-w / 2:.1f},{slant + (16 if headless else 9):.1f}" {metal}/>'
    if any(word in name for word in ("Tremolo", "Floyd", "Edge")):
        body += arm
        if "Tremolo" not in name:
            body += f'<rect x="{-w / 2:.1f}" y="9" width="{w:.1f}" height="6" rx="1" fill="#6f767c"/>'
    return body


def headstock(count, half, nut_bass, nut_treble, shape, headless, color):
    if headless:
        return f'<polygon points="{-half:.1f},{nut_bass:.1f} {half:.1f},{nut_treble:.1f} {half:.1f},{nut_treble - 11:.1f} {-half:.1f},{nut_bass - 11:.1f}" fill="#2a2d30"/>', nut_bass - 11
    top = min(nut_bass, nut_treble)
    posts, pegs = "", ""
    if shape in THREE_A_SIDE:
        left = (count + 1) // 2
        path = f"M{-half:.1f} {nut_bass:.1f}L{-half - 7:.1f} {top - 16:.1f}L{-half - 5:.1f} {top - 62:.1f}Q0 {top - 74:.1f} {half + 5:.1f} {top - 62:.1f}L{half + 7:.1f} {top - 16:.1f}L{half:.1f} {nut_treble:.1f}Z"
        for side, number in ((-1, left), (1, count - left)):
            for i in range(number):
                y = top - 18 - i * 40 / max(number - 1, 1)
                posts += f'<circle cx="{side * (half + 1):.1f}" cy="{y:.1f}" r="2"/>'
                pegs += f'<rect x="{side * (half + 11) - 4:.1f}" y="{y - 3:.1f}" width="8" height="6" rx="2.5"/>'
        reach = top - 72
    else:
        path = f"M{-half:.1f} {nut_bass:.1f}L{-half - 8:.1f} {top - 12:.1f}L{-half + 1:.1f} {top - 76:.1f}Q{-half + 6:.1f} {top - 80:.1f} {-half + 10:.1f} {top - 72:.1f}L{half + 4:.1f} {top - 22:.1f}L{half:.1f} {nut_treble:.1f}Z"
        for i in range(count):
            t = i / max(count - 1, 1)
            x, y = -half - 4 + 7.5 * t, top - 17 - 50 * t
            posts += f'<circle cx="{x + 3:.1f}" cy="{y:.1f}" r="1.9"/>'
            pegs += f'<rect x="{x - 10:.1f}" y="{y - 2.6:.1f}" width="8" height="5.2" rx="2.4"/>'
        reach = top - 80
    return f'<g fill="#b4babf">{pegs}</g><path d="{path}" fill="{color}" stroke="#fff" stroke-opacity=".35" stroke-width=".9"/><g fill="#d5d9dc">{posts}</g>', reach


def draw(g, crop=None):
    """Return an <svg> for one guitar. crop="body" shows only the body."""
    uid = f"g{next(ids)}"
    rng = random.Random(g["slug"])
    shape, outline = g["Shape"], BODIES[g["Shape"]]
    kind, colors, guard = paint_parts(g["Paint"])
    strings = int(g["Strings"])
    courses = 6 if strings == 12 else strings
    pitch = 3.9 if "Bass" in g["Notes"] else 2.9
    nut, end = courses * pitch / 2, courses * pitch / 2 * 1.32
    treble, bass = scales(g["Scale"])
    headless = "Headless" in g["Notes"] or g["Model"] == "Vader"
    count = FRETS.get(shape, 24)
    offset = (bass - treble) * 2 ** (-7 / 12) if bass != treble else 0  # frets square up near the 7th

    def fret(n):
        k = 2 ** (-n / 12)
        return offset - bass * k, -treble * k

    def half_at(n):
        return nut + (end - nut) * (1 - 2 ** (-n / 12)) / (1 - 2 ** (-count / 12))

    base, last = colors[0], colors[-1]
    if kind in ("burst",):
        stops = f'<radialGradient id="{uid}p" gradientUnits="userSpaceOnUse" cx="0" cy="-8" r="92"><stop offset=".25" stop-color="{base}"/><stop offset=".9" stop-color="{last}"/></radialGradient>'
    elif kind in ("fade", "shift"):
        x2, y2 = (0, 60) if kind == "fade" else (60, 40)
        stops = f'<linearGradient id="{uid}p" gradientUnits="userSpaceOnUse" x1="{-x2}" y1="-105" x2="{x2}" y2="{y2}"><stop offset=".12" stop-color="{base}"/><stop offset=".88" stop-color="{last}"/></linearGradient>'
    else:
        stops = ""
    fill = f"url(#{uid}p)" if stops else base

    wood = board_color(g["Fretboard"])
    b0, t0 = fret(0)
    b1, t1 = fret(count + .5)
    lines = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(-half_at(n), fret(n)[0], half_at(n), fret(n)[1]) for n in range(1, count + 1))
    dots = ""
    for n in (3, 5, 7, 9, 12, 15, 17, 19, 21):
        y = (sum(fret(n)) + sum(fret(n - 1))) / 4
        dots += "".join(f'<circle cx="{x}" cy="{y:.1f}" r="1.3"/>' for x in ((-4, 4) if n == 12 else (0,)))
    wires = ""
    for i in range(courses):
        t = i / (courses - 1) * 2 - 1
        ys, yn = offset * (1 - t) / 2, b0 + (t0 - b0) * (t + 1) / 2
        for dx in ((-.8, .8) if strings == 12 else (0,)):
            wires += f"M{t * (nut - 1.6) + dx:.1f} {yn:.1f}L{t * (end - .4) + dx:.1f} {ys:.1f}"
    head_color = {"solid": base, "sparkle": base}.get(kind, last if kind == "burst" else base)
    head, top = headstock(strings, nut, b0, t0, shape, headless, head_color)

    extras = ""
    if guard and shape == "strat":
        extras = f'<path d="M-14-62C-30-72-40-84-48-92C-52-80-44-62-44-46C-46-28-40-14-26-10L-24 10L22 10C30 28 48 38 54 26C56 8 42-10 40-34C40-50 44-62 46-76C34-74 24-66 14-60Z" fill="{guard}" stroke="#fff" stroke-width="1"/>'
    if shape == "semihollow":
        hole = 'M50-20C44-24 42-16 47-13C54-8 50 14 54 26C58 34 64 30 61 24C57 20 60-10 50-20Z'
        extras += f'<g fill="#17110d"><path d="{hole}"/><path d="{hole}" transform="scale(-1 1)"/></g>'
        extras += f'<path d="M14-62L34-40L30 2L18 2Z" fill="{guard}"/>'
    knob_spots = {"v": [(34, 38), (45, 56)], "explorer": [(34, 32), (48, 38)], "x": [(28, 4), (36, 26)], "semihollow": [(40, 40), (58, 46), (34, 58), (52, 62)],
                  "mockingbird": [(32, 30), (46, 44)]}.get(shape, [(37, 22), (45, 6)])
    if g["Configuration"] == "Piezo":
        knob_spots = []
    knobs = "".join(f'<circle cx="{x}" cy="{y}" r="4.6" fill="#1c1e20" stroke="#8f979d" stroke-width="1.1"/>' for x, y in knob_spots)

    bottom = max({"v": 104, "explorer": 98, "x": 128, "semihollow": 82, "mockingbird": 74}.get(shape, 66), offset + 30)
    x, y, w, h = (-88, -126, 176, bottom + 128) if crop == "body" else (-88, top - 4, 176, bottom - top + 6)
    active = g["Active/Passive"] == "Active"
    return (
        f'<svg viewBox="{x:.0f} {y:.0f} {w:.0f} {h:.0f}" aria-hidden="true" style="aspect-ratio:{w:.0f}/{h:.0f}">'
        f'<defs>{stops}<clipPath id="{uid}c"><path d="{outline}"/></clipPath></defs>'
        f'<path d="{outline}" transform="translate(5 7)" opacity=".38"/>'
        f'<path d="{outline}" fill="{fill}"/>'
        f'<g clip-path="url(#{uid}c)">{texture(rng, kind, colors, g["Top Wood"])}'
        f'<path d="{outline}" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="7" transform="translate(-2 -3)"/>'
        + ("" if "BVD" in g["Model"] or guard else f'<path d="{outline}" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="9" transform="translate(3 4)"/>')
        + f'</g><path d="{outline}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.1"/>{extras}'
        f'{head}<polygon points="{-nut:.1f},{b0:.1f} {nut:.1f},{t0:.1f} {end:.1f},{t1:.1f} {-end:.1f},{b1:.1f}" fill="{wood}" stroke="#000" stroke-width=".7"/>'
        f'<path d="{lines}" stroke="#c9cdd0" stroke-width=".9" opacity=".85"/><g fill="#efeee8" opacity=".9">{dots}</g>'
        f'<path d="M{-nut:.1f} {b0:.1f}L{nut:.1f} {t0:.1f}" stroke="#efeee8" stroke-width="2"/>'
        f'{pickups(g["Configuration"], b1 / 2 + t1 / 2 + 11, offset, end, active)}'
        f'{bridge(g["Bridge"], end, offset, headless, g["Configuration"] == "Piezo")}{knobs}'
        f'<path d="{wires}" stroke="#e8ebed" stroke-width=".55"/></svg>'
    )
