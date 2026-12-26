#!/usr/bin/env python3
"""Draw the profile header: a hooded figure at a laptop while a name is decoded.

The figure is a small 3D mesh with flat facets, shaded from the light of the
screen in front of it, so it belongs with the stealth aircraft further down.

Usage: header.py output.svg [phone]
"""
import math
import random
import sys

from kit import BG, GAP, GLYPHS, INK, MUTED, NEON, channels, mix, move, n, night, path, screen, spell, word_width

PROMPT, COMMAND = "mehaan@kali:~$", "whoami"
NAME = ("MEHAAN", "MINOCHA")
AGE = 13
ROLES = ("CYBERSECURITY", "SOFTWARE", "EMBEDDED SYSTEMS")
TAGLINE = ("Learning how systems work,", "and how to secure them.")
NOISE = "017FX4#/"


# ---- the figure ------------------------------------------------------------
# Right half only, as (x, y, z); z points at the viewer. The left half mirrors it.
OPENING = [(0, -97, 44), (25, -86, 47), (44, -60, 46), (53, -27, 42), (51, 6, 40), (41, 35, 41), (23, 55, 45), (0, 63, 48)]
FOLD = [(0, -121, 20), (35, -108, 23), (62, -74, 20), (74, -31, 14), (72, 10, 12), (60, 45, 17), (35, 72, 32), (0, 85, 42)]
EDGE = [(0, -140, -14), (43, -125, -15), (76, -84, -20), (90, -34, -28), (87, 14, -28), (84, 56, -12), (52, 92, 34), (0, 108, 47)]
B, C, D, E_, F = (120, 72, -16), (155, 97, -18), (178, 142, -10), (190, 204, 6), (194, 280, 18)
P1, P2, P3 = (113, 118, 24), (124, 184, 36), (128, 280, 42)
K1, K2, K3 = (66, 130, 52), (72, 194, 58), (76, 280, 58)
G, H_ = (0, 172, 60), (0, 280, 62)


def hood():
    faces = []
    for outer, inner in ((EDGE, FOLD), (FOLD, OPENING)):
        for i in range(len(outer) - 1):
            a, b, c, d = outer[i], outer[i + 1], inner[i + 1], inner[i]
            faces += [(a, b, c), (a, c, d)] if i % 2 else [(a, b, d), (b, c, d)]
    return faces


def shoulders():
    c5, c6, c7 = EDGE[5:]
    return [(c6, G, c7), (c6, K1, G), (K1, K2, G), (G, K2, H_), (H_, K2, K3), (c5, K1, c6), (c5, P1, K1), (c5, B, P1),
            (B, C, P1), (C, D, P1), (P1, D, P2), (P1, K2, K1), (P1, P2, K2), (D, E_, P2), (P2, E_, P3), (P3, E_, F), (P2, K3, K2), (P2, P3, K3)]


def add(color, extra, k):
    return "#" + "".join(f"{min(255, round(a + b * k)):02x}" for a, b in zip(channels(color), channels(extra)))


def lit(face):
    """Flat shading: the laptop in front and below, and a thin rim from the globe behind."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = face
    u, v = (bx - ax, by - ay, bz - az), (cx - ax, cy - ay, cz - az)
    normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    size = math.sqrt(sum(k * k for k in normal)) or 1
    normal = tuple(k / size * (1 if normal[2] >= 0 else -1) for k in normal)
    mid = ((ax + bx + cx) / 3, (ay + by + cy) / 3, (az + bz + cz) / 3)
    ray = (0 - mid[0], 104 - mid[1], 118 - mid[2])
    far = math.sqrt(sum(k * k for k in ray))
    key = max(0, sum(p * q for p, q in zip(normal, ray)) / far) * min(1, (92 / far) ** 1.7)
    rim = max(0, normal[0] * math.copysign(0.86, mid[0]) - normal[1] * 0.55 - 0.18) ** 1.6
    return add(add("#07110a", "#2fd45f", key * 0.86), "#2a8a52", rim * 0.8)


def shaded(half):
    """Both halves of the given faces, back to front."""
    out = []
    for face in sorted(half + [tuple((-x, y, z) for x, y, z in f) for f in half], key=lambda f: sum(p[2] for p in f)):
        fill = lit(face)
        out.append(f'<path d="{path([(x, y) for x, y, _ in face])}" fill="{fill}" stroke="{add(fill, "#2c7a48", 0.22)}"/>')
    return f'<g stroke-width=".7" stroke-linejoin="round">{"".join(out)}</g>'


def mirror(points):
    return points + [(-x, *rest) for x, *rest in points[::-1] if x]


def face_and_glasses(rng):
    """The dark inside the hood, and the only thing you can see in it: the screen, reflected."""
    void = path([(x, y) for x, y, _ in mirror(OPENING)])
    lens = [(6, -27), (42, -27), (46, -20), (42, -5), (32, 1), (15, 0), (6, -10)]
    lenses = "".join(path([(s * x, y) for x, y in lens]) for s in (1, -1))
    rows = []
    for i in range(15):
        x, y = -44.0, -30 + i * 4.4
        while x < 44:
            run = rng.choice((4, 6, 9, 13))
            if rng.random() < 0.72:
                rows.append((rng.choice((NEON, NEON, INK, "#2cc957")), f"M{n(x)} {n(y)}h{run}"))
            x += run + 3
    code = "".join(f'<path d="{"".join(d for c, d in rows if c == color)}" stroke="{color}"/>' for color in (NEON, INK, "#2cc957"))
    return (
        f'<path d="{void}" fill="url(#void)"/><path d="{void}" fill="none" stroke="{NEON}" stroke-opacity=".28" stroke-width=".9"/>'
        f'<ellipse cx="0" cy="-12" rx="52" ry="26" fill="url(#halo)"/>'
        f'<path d="{lenses}" fill="#06170b"/><g clip-path="url(#lens)"><g class="code" stroke-width="2.1">{code}<g transform="translate(0 66)">{code}</g></g></g>'
        f'<path d="{lenses}M6 -20Q0 -24 -6 -20" fill="none" stroke="{INK}" stroke-width="1.5" stroke-linejoin="round"/>'
        f'<path d="M12 -25L21 -25L14 -9ZM-40 -25L-31 -25L-38 -9Z" fill="#fff" fill-opacity=".16"/>'), lenses


def laptop():
    lid = "M-126 140Q-125 131 -116 131H116Q125 131 126 140L131 290H-131Z"
    return (
        f'<ellipse class="spill" cx="0" cy="128" rx="190" ry="74" fill="url(#halo)"/>'
        f'<path d="{lid}" fill="url(#lid)"/><path d="M-118 131.6H118" stroke="{NEON}" stroke-width="2" stroke-linecap="round" class="spill"/>'
        f'<path d="M-126 141L-130 290M126 141L130 290" stroke="#2f6b43" stroke-width=".8"/>'
        f'<circle cx="0" cy="204" r="48" fill="url(#halo)"/>'
        f'<g fill="none" stroke="{NEON}" stroke-width="7.5" stroke-linejoin="miter"><path d="M-27 185L-8 203L-27 221"/><path class="cursor" d="M2 221H28"/></g>')


# ---- the world behind ------------------------------------------------------
def globe(radius):
    """A turning wireframe. Seen from its equator, a meridian is a circle squeezed sideways."""
    turn, count = 26.0, 9
    lines = []
    for k in range(count):
        dots = "".join(f"M{n(radius * math.cos(a))} {n(radius * math.sin(a))}h0"
                       for a in (math.radians(((k * 47 + j * 61) % 130) - 65) for j in range(3)))
        delay = -turn * 2 * k / count
        lines.append(f'<g style="animation:spin {n(turn)}s cubic-bezier(.37,0,.63,1) {n(delay)}s infinite alternate;transform:scaleX({n(math.cos(math.pi * k / count))})">'
                     f'<circle r="{radius}" class="wire"/><path class="node" d="{dots}"/></g>')
    bands = "".join(f"M{n(-radius * math.cos(a))} {n(radius * math.sin(a))}H{n(radius * math.cos(a))}" for a in (math.radians(d) for d in range(-60, 61, 20)))
    return (f'<circle r="{n(radius * 1.32)}" fill="url(#halo)" opacity=".8"/><circle r="{radius}" fill="#071009" fill-opacity=".7"/>'
            f'<g transform="rotate(-19)"><path class="wire" d="{bands}"/>{"".join(lines)}</g>'
            f'<circle r="{radius}" fill="none" stroke="{NEON}" stroke-opacity=".5" stroke-width="1.1"/>')


def rain(x0, x1, height, rng):
    """Columns of digits stepping down the dark, brightest at the head."""
    out, x = [], x0
    while x < x1:
        length, period = rng.randint(7, 13), rng.uniform(5.5, 10)
        glyphs = "".join(f'<text y="{i * 15}" fill-opacity="{n(0.06 + 0.5 * (i / length) ** 2)}">{rng.choice("0123456789ABCDEF")}</text>' for i in range(length))
        steps = round((height + length * 15) / 15)
        out.append(f'<g transform="translate({n(x)} {-length * 15})"><g style="animation:fall {n(period)}s steps({steps}) {n(-rng.uniform(0, period))}s infinite">{glyphs}</g></g>')
        x += rng.choice((19, 26, 33))
    return f'<g class="rain">{"".join(out)}</g>'


# ---- the name --------------------------------------------------------------
def lettering(lines, x0, tops, scale, start, rng):
    """Every letter flickers through noise before it locks, then the word gains depth."""
    faces, noise, solid, index = [], [], [], 0
    glitchy = {1, 5, 9}
    for word, top in zip(lines, tops):
        x = 0
        for letter in word:
            width = GLYPHS[letter][0]
            spot = f'transform="translate({n(x0 + x * scale)} {n(top)}) scale({scale})"'
            begin = start + index * 0.05
            faces.append(f'<use href="#g{letter}" {spot} class="face" style="animation:lock .4s linear {n(begin + 0.3)}s backwards'
                         + (f',gone 9s step-end {n(5 + index * 0.07)}s infinite' if index in glitchy else "") + '"/>')
            solid.append(f'<use href="#g{letter}" {spot}/>')
            picks = rng.sample(NOISE, 5)
            for j, glyph in enumerate(picks):
                squeeze = width / GLYPHS[glyph][0]
                place = f'transform="translate({n(x0 + x * scale)} {n(top)}) scale({n(scale * squeeze, 3)} {scale})"'
                noise.append(f'<use href="#g{ord(glyph)}" {place} class="noise" style="animation:blip .06s step-end {n(begin + j * 0.06)}s"/>')
            if index in glitchy:
                squeeze = width / GLYPHS["#"][0]
                noise.append(f'<use href="#g{ord("#")}" transform="translate({n(x0 + x * scale)} {n(top)}) scale({n(scale * squeeze, 3)} {scale})" class="noise" '
                             f'style="animation:back 9s step-end {n(5 + index * 0.07)}s infinite"/>')
            x += width + GAP
            index += 1
    done = start + index * 0.05 + 0.3
    layers = "".join(f'<use href="#word" style="{move(k * 1.05, k * 1.15)};animation:push .3s cubic-bezier(.2,.9,.3,1.2) {n(done)}s backwards" fill="{mix("#0c3d1e", "#17783a", 1 - k / 6)}"/>' for k in range(6, 0, -1))
    return f'<defs><g id="word">{"".join(solid)}</g></defs>{layers}{"".join(faces)}{"".join(noise)}', done


def introduce(left, top, across, t):
    """My age, the largest thing after the name. It counts up year by year, and only then do the words land."""
    words, space = (str(AGE), "YEARS", "OLD"), 34
    scale = across / (sum(map(word_width, words)) + space * (len(words) - 1))
    shapes, x = [], left
    for i, word in enumerate(words):
        shapes.append(f'<path id="age{i}" fill-rule="evenodd" clip-rule="evenodd" d="{spell(word, x, top, scale)}"/>')
        x += (word_width(word) + space) * scale
    every = "".join(f'<use href="#age{i}"/>' for i in range(len(words)))

    # Each year stays a little longer than the one before it
    years, slots, x = [], [], left
    for digit in words[0]:
        slots.append((x, GLYPHS[digit][0]))
        x += (GLYPHS[digit][0] + GAP) * scale
    for age in range(1, AGE):
        hold = 0.035 + 0.055 * (age / AGE) ** 2
        for digit, (x, room) in zip(str(age)[::-1], slots[::-1]):
            width = GLYPHS[digit][0]
            fit = min(1, room / width)
            years.append(f'<use href="#g{ord(digit)}" transform="translate({n(x + (room - width * fit) / 2 * scale)} {top}) scale({n(scale * fit, 3)} {n(scale, 3)})" '
                         f'class="noise" style="animation:blip {n(hold, 3)}s step-end {n(t, 3)}s"/>')
        t += hold

    faces = "".join(f'<use href="#age{i}" fill="{NEON}" style="animation:lock .4s linear {n(t + i * 0.12)}s backwards"/>' for i in range(len(words)))
    t += 0.12 * len(words)
    depth = "".join(f'<use href="#age" style="{move(k, k * 1.1)};animation:push .3s cubic-bezier(.2,.9,.3,1.2) {n(t)}s backwards" fill="{mix("#0c3d1e", "#17783a", 1 - k / 4)}"/>' for k in range(3, 0, -1))
    shine = (f'<g clip-path="url(#shape)"><path class="shine" d="M{n(left - 70)} {n(top - 4)}h30l-16 {n(84 * scale + 8)}h-30z" fill="#fff" fill-opacity=".6" '
             f'style="animation-delay:{n(t + 1.4)}s"/></g>')
    return f'<defs>{"".join(shapes)}<g id="age">{every}</g><clipPath id="shape">{every}</clipPath></defs>{depth}{faces}{"".join(years)}{shine}', t + 0.1


def build(phone=False):
    rng = random.Random(32)
    if phone:
        width, height, left = 480, 788, 30
        prompt, tops, scale, years, roles, line, small, big, em = 52, (76, 162), 0.865, 259, 338, 371, 16.6, 18.5, 0.6
        figure_at, size, globe_at, radius, columns = (240, 565), 0.96, (240, 568), 156, (20, 470)
        sky = 410  # the digits stay clear of the text
    else:
        width, height, left = 860, 460, 40
        prompt, tops, scale, years, roles, line, small, big, em = 60, (82, 176), 0.94, 281, 357, 388, 14.5, 17, 0.68
        figure_at, size, globe_at, radius, columns = (668, 200), 1.0, (668, 168), 170, (506, 852)
        sky = 0

    across = sum(map(len, ROLES)) * small * em + (len(ROLES) - 1) * small * 1.6
    rows = (prompt - big, prompt + 7), (years - 8, line + big * 1.5 + 7)

    def stars():
        """A handful of stars, none of them close enough to the small text to look like punctuation."""
        spots = [(rng.uniform(10, width - 10), rng.uniform(8, height * 0.72)) for _ in range(14)]
        return "".join(f"M{n(sx, 0)} {n(sy, 0)}h0" for sx, sy in spots
                       if not (left - 6 < sx < left + across + 6 and any(top < sy < bottom for top, bottom in rows)))

    x, y = figure_at
    face, lenses = face_and_glasses(rng)
    scene = [
        f'<g clip-path="url(#sky)">{rain(*columns, height, rng)}</g>',
        "".join(f'<path class="star" stroke-width="{n(rng.uniform(1, 2))}" d="{stars()}"/>' for _ in range(3)),
        f'<g transform="translate({globe_at[0]} {globe_at[1]})">{globe(radius)}</g>',
        f'<g transform="translate({x} {y}) scale({size})"><g class="breath">{shaded(hood() + shoulders())}{face}</g>{laptop()}</g>',
    ]

    # Text: a prompt, the name as its answer, my age, what I do, and the reason why
    start = 0.95
    pitch = big * 0.6
    head = [f'<text x="{left}" y="{prompt}" font-size="{big}" fill="{NEON}" textLength="{n(len(PROMPT) * pitch)}">{PROMPT}</text>']
    for i, c in enumerate(COMMAND):
        head.append(f'<text x="{n(left + (len(PROMPT) + 1 + i) * pitch)}" y="{prompt}" font-size="{big}" fill="{INK}" class="late" style="animation-delay:{n(0.25 + i * 0.09)}s">{c}</text>')
    name, done = lettering(NAME, left, tops, scale, start, rng)
    head.append(name)
    about, t = introduce(left, years, across, done + 0.05)
    head.append(about)
    at = left
    for i, role in enumerate(ROLES):
        if i:
            head.append(f'<text x="{n(at)}" y="{roles}" font-size="{small}" fill="{NEON}" class="late" style="animation-delay:{n(t + i * 0.14)}s">/</text>')
            at += small * 1.1
        span = len(role) * small * em
        head.append(f'<text x="{n(at)}" y="{roles}" font-size="{small}" font-weight="700" fill="{INK}" textLength="{n(span)}" class="late" style="animation-delay:{n(t + i * 0.14)}s">{role}</text>')
        at += span + small * 0.5
    t += 0.5
    for i, text in enumerate(TAGLINE):
        at, row = left, line + i * big * 1.5
        for word in text.split():
            head.append(f'<text x="{n(at)}" y="{n(row)}" font-size="{big}" fill="{MUTED}" class="late" style="animation-delay:{n(t)}s">{word}</text>')
            at, t = at + (len(word) + 1) * pitch, t + 0.09
    head.append(f'<rect class="cursor late" x="{n(at - pitch * 0.3)}" y="{n(row - big * 0.82)}" width="{n(pitch)}" height="{big}" fill="{NEON}" style="animation-delay:0s,{n(t + 0.1)}s"/>')

    glyphs = "".join(f'<path id="g{key if key in "MEHANIOC" else ord(key)}" fill-rule="evenodd" d="{"".join(path(p) for p in polygons)}"/>' for key, (_, polygons) in GLYPHS.items() if key in "MEHANIOC0123456789" + NOISE)
    defs = (
        night(*((0.5, 0.66, 0.8) if phone else (0.76, 0.6, 0.85))) + glyphs +
        f'<clipPath id="lens"><path d="{lenses}"/></clipPath><clipPath id="sky"><path d="M0 {sky}H{width}V{height}H0Z"/></clipPath>'
        f'<radialGradient id="void" cx=".5" cy="1.02" r=".95"><stop stop-color="#0f4a22"/><stop offset=".34" stop-color="#06190c"/><stop offset=".7" stop-color="#020503"/></radialGradient>'
        f'<radialGradient id="halo"><stop stop-color="{NEON}" stop-opacity=".34"/><stop offset=".5" stop-color="{NEON}" stop-opacity=".1"/><stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="lid" x2="0" y2="1"><stop stop-color="#1c3625"/><stop offset=".5" stop-color="#0f2016"/><stop offset="1" stop-color="#08110b"/></linearGradient>'
        f'<linearGradient id="ink" gradientUnits="userSpaceOnUse" x2="0" y2="84"><stop stop-color="#f4fff7"/><stop offset=".55" stop-color="#b9ffcb"/><stop offset="1" stop-color="#4dff78"/></linearGradient>')
    css = (
        ".face{fill:url(#ink)}"
        f".noise{{fill:{NEON};fill-opacity:.85;visibility:hidden}}"
        "@keyframes blip{from,to{visibility:visible}}"
        "@keyframes lock{from{visibility:hidden;fill:#fff}1%{visibility:visible;fill:#fff}to{fill:#fff}}"
        "@keyframes gone{0%{visibility:hidden}1.4%,to{visibility:visible}}@keyframes back{0%{visibility:visible}1.4%,to{visibility:hidden}}"
        "@keyframes push{from{transform:translate(0,0);fill-opacity:.025}}"
        f".shine{{animation:shine 8s linear infinite}}@keyframes shine{{10%,to{{transform:translateX({n(across + 120)}px)}}}}"
        ".late{animation:late .01s step-end backwards}@keyframes late{from{visibility:hidden}}"
        "@keyframes blink{0%,to{opacity:1}50%{opacity:0}}.cursor{animation:blink 1.1s step-end infinite}"
        f".cursor.late{{animation:blink 1.1s step-end infinite,late .01s step-end backwards}}"
        f".wire{{fill:none;stroke:{NEON};stroke-opacity:.3;stroke-width:.9px;vector-effect:non-scaling-stroke}}"
        f".node{{fill:none;stroke:{INK};stroke-width:3.4px;stroke-linecap:round;vector-effect:non-scaling-stroke}}"
        "@keyframes spin{from{transform:scaleX(1)}to{transform:scaleX(-1)}}"
        f".rain text{{font-size:13px;fill:{NEON}}}@keyframes fall{{to{{transform:translateY({height + 210}px)}}}}"
        ".star{stroke:#9fd8ae;stroke-linecap:round;stroke-opacity:.5}"
        "@keyframes breath{from{transform:translateY(0)}to{transform:translateY(-2.2px)}}.breath{animation:breath 2.9s ease-in-out infinite alternate}"
        ".code{animation:scroll 4.4s linear infinite}@keyframes scroll{to{transform:translateY(-66px)}}"
        "@keyframes glow{0%,to{opacity:1}7%{opacity:.8}13%{opacity:.96}38%{opacity:.86}52%{opacity:1}71%{opacity:.78}80%{opacity:.94}}.spill{animation:glow 3.1s linear infinite}"
        f"text{{paint-order:stroke;stroke:{BG};stroke-width:0}}")
    return screen(width, height, "Mehaan Minocha", f"A hooded figure types whoami on a laptop, and the name Mehaan Minocha is decoded. {AGE} years old. {', '.join(r.capitalize() for r in ROLES)}. {' '.join(TAGLINE)}", css, defs, "".join(scene) + "".join(head))


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    svg = build(phone="phone" in sys.argv[2:])
    with open(sys.argv[1], "w") as f:
        f.write(svg)
    print(f"{sys.argv[1]}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
