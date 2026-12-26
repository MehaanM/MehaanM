#!/usr/bin/env python3
"""Draw the Follow and Star buttons: a key from the keyboard next to a live count.

A README cannot follow or star anything by itself, so each picture links to the
page where GitHub's own button is.

Usage: button.py facts.json output.svg follow|star
"""
import json
import math
import sys

from header import EDGE, OPENING, B, C, D, E_, F, hood, mirror, shaded, shoulders
from kit import BG, FRAME, INK, NEON, Sheet, mix, n, night, path, screen, shade

PROJECT = "Operation-Phantom32"
CAP = "#25703f"
WIDTH, HEIGHT, SIDE = 282, 66, 4  # the frame, and the empty strip that keeps two buttons apart
WELL, SKIRT, ROOF, SCREEN = (7, 7, 194, 52), (9.5, 12, 189, 44.5), (11.5, 9.5, 185, 38.5), (208, 7, 67, 52)
ICON = (33, 28.7)
PRESS, PERIOD = 4.5, 7.0


def slab(box, radius, extra):
    x, y, w, h = box
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" {extra}/>'


def compact(count):
    """At most five characters, so the display never has to grow."""
    if count < 10_000:
        return f"{count:,}"
    for size, letter in ((1_000_000, "M"), (1_000, "k")):
        if count >= size:
            text = f"{math.floor(count / size * 10) / 10:g}"
            return (text if len(text) < 5 else str(count // size)) + letter


def lettering(sheet, name, color, lit, at):
    """What is printed on a key turns dark while the key is lit."""
    return sheet.add(name, [(0, f"fill:{color}"), (at, f"fill:{color}"), (at + 0.03, f"fill:{lit}"), (at + 0.62, f"fill:{lit}"), (at + 0.74, f"fill:{color}"), (PERIOD, f"fill:{color}")])


def star(sheet, at):
    """A folded paper star. A fifth of a turn looks like no turn at all, so it can spin forever."""
    tips = [(14.2 if i % 2 == 0 else 6.4, math.radians(36 * i - 90)) for i in range(10)]
    ring = [(r * math.cos(a), r * math.sin(a)) for r, a in tips]
    facets = "".join(f'<path d="{"".join(path([(0, 0), ring[i], ring[(i + 1) % 10]]) for i in range(side, 10, 2))}" fill="{color}" style="{lettering(sheet, f"fold{side}", color, lit, at)}"/>'
                     for side, color, lit in ((0, "#4fe07a", "#0d4a20"), (1, INK, BG)))
    turn = sheet.add("turn", [(0, "transform:rotate(0) scale(1)"), (at, "transform:rotate(0) scale(1)"), (at + 0.12, "transform:rotate(10deg) scale(.8)"),
                              (at + 0.5, "transform:rotate(66deg) scale(1.16)"), (at + 0.8, "transform:rotate(72deg) scale(1)"), (PERIOD, "transform:rotate(72deg) scale(1)")], "ease-in-out")
    rays = "".join(f"M{n(13 * math.cos(a))} {n(13 * math.sin(a))}L{n(18 * math.cos(a))} {n(18 * math.sin(a))}" for a in (math.radians(72 * i - 54) for i in range(5)))
    burst = sheet.add("burst", [(0, "transform:scale(.4);opacity:0"), (at + 0.2, "transform:scale(.4);opacity:0"), (at + 0.26, "transform:scale(.6);opacity:1"),
                                (at + 0.75, "transform:scale(1.16);opacity:0"), (PERIOD, "transform:scale(1.16);opacity:0")])
    return (f'<path d="{rays}" stroke="{BG}" stroke-width="2" stroke-linecap="round" opacity="0" style="{burst}"/>'
            f'<g style="{turn}">{facets}</g>')


def figure(sheet, at):
    """The figure from the header, small. It nods when somebody follows."""
    rim, void = (path([(x, y) for x, y, _ in mirror(line)]) for line in ([*EDGE[:6], B, C, D, E_, F], OPENING))
    lens = [(6, -30), (44, -30), (48, -21), (43, -3), (32, 3), (15, 2), (6, -10)]
    lenses = "".join(path([(s * x, y) for x, y in lens]) for s in (1, -1))
    nod = sheet.add("nod", [(0, "transform:translateY(0)"), (at + 0.25, "transform:translateY(0)"), (at + 0.42, "transform:translateY(2.4px)"), (at + 0.6, "transform:translateY(0)"),
                            (at + 0.78, "transform:translateY(1.8px)"), (at + 1, "transform:translateY(0)"), (PERIOD, "transform:translateY(0)")], "ease-in-out")
    return (f'<g style="{nod}"><g transform="translate(0 -.4) scale(.1)"><path d="{rim}" stroke="{INK}" stroke-width="18" stroke-linejoin="round"/>{shaded(hood() + shoulders())}<path d="{void}" fill="#020503"/>'
            f'<path d="{lenses}M6 -22Q0 -26 -6 -22" fill="{NEON}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/></g></g>')


KINDS = {
    "follow": ("Follow MehaanM", figure, 1.2, "followers"),
    "star": ("Star Phantom32", star, 1.75, "stars"),
}


def build(kind, count):
    label, icon, at, noun = KINDS[kind]
    sheet = Sheet(PERIOD)
    down, up = f"transform:translateY({PRESS}px)", "transform:translateY(0)"
    press = sheet.add("press", [(0, up), (at, up), (at + 0.06, down), (at + 0.2, down), (at + 0.33, "transform:translateY(-.8px)"), (at + 0.42, up), (PERIOD, up)])
    flash = sheet.add("flash", [(0, "fill-opacity:0"), (at, "fill-opacity:0"), (at + 0.04, "fill-opacity:1"), (at + 0.24, "fill-opacity:.95"), (at + 1.4, "fill-opacity:0"), (PERIOD, "fill-opacity:0")])
    ring = sheet.add("ring", [(0, "transform:scale(0);opacity:0"), (at, "transform:scale(0);opacity:0"), (at + 0.03, "transform:scale(.06);opacity:.8"),
                              (at + 1.1, "transform:scale(1);opacity:0"), (PERIOD, "transform:scale(1);opacity:0")])
    lamp = sheet.add("lamp", [(0, "fill-opacity:0"), (at + 0.45, "fill-opacity:0"), (at + 0.6, "fill-opacity:.38"), (at + 1.6, "fill-opacity:0"), (PERIOD, "fill-opacity:0")])

    # The ring crosses the key and then the display, underneath whatever is printed on them
    spot = f'transform="translate({ICON[0]} {ICON[1]})"'
    wave = f'<g {spot}><circle r="250" fill="none" stroke="{NEON}" stroke-width="16" opacity="0" style="{ring}"/></g>'
    number = compact(count)
    x, y, w, h = SCREEN
    size = 21 if len(number) < 5 else 18
    body = (
        slab(WELL, 8, 'fill="url(#under)" class="under"')
        + slab(SKIRT, 7, 'fill="url(#skirt)"')
        + f'<g style="{press}">' + slab(ROOF, 6, f'fill="url(#roof)" stroke="{mix(CAP, "#8dffab", 0.5)}" stroke-width=".9"') + slab(ROOF, 6, f'fill="{NEON}" fill-opacity="0" style="{flash}"')
        + f'<g clip-path="url(#key)">{wave}<g {spot}>{icon(sheet, at)}</g></g>'
        + f'<text x="55" y="34" font-size="15.5" font-weight="700" fill="{INK}" style="{lettering(sheet, "ink", INK, BG, at)}">{label}</text></g>'
        + slab(SCREEN, 7, f'fill="#050a06" stroke="{FRAME}"') + slab(SCREEN, 7, f'fill="{NEON}" fill-opacity="0" style="{lamp}"') + f'<g clip-path="url(#display)">{wave}</g>'
        + f'<text x="{x + w / 2}" y="{n(y + h / 2 + size * 0.36)}" text-anchor="middle" font-size="{size}" font-weight="700" fill="{NEON}">{number}</text>')
    defs = (
        night(0.5, 0.6, 0.8) + f'<clipPath id="key">{slab(ROOF, 6, "")}</clipPath><clipPath id="display">{slab(SCREEN, 7, "")}</clipPath>'
        f'<linearGradient id="roof" x2=".25" y2="1"><stop stop-color="{shade(CAP, 1.22)}"/><stop offset="1" stop-color="{shade(CAP, 0.82)}"/></linearGradient>'
        f'<linearGradient id="skirt" x2="0" y2="1"><stop offset=".6" stop-color="{shade(CAP, 0.62)}"/><stop offset="1" stop-color="{shade(CAP, 0.3)}"/></linearGradient>'
        f'<radialGradient id="under" r=".7"><stop stop-color="{NEON}"/><stop offset=".6" stop-color="#10b843"/><stop offset="1" stop-color="#0b6b2a"/></radialGradient>')
    css = "@keyframes under{from{fill-opacity:.6}to{fill-opacity:1}}.under{animation:under 1.55s ease-in-out infinite alternate}" + "".join(sheet.rules)
    return screen(WIDTH, HEIGHT, label, f"{label}. {count:,} {noun} so far.", css, defs, body, radius=11, side=SIDE)


def main():
    if len(sys.argv) != 4 or sys.argv[3] not in KINDS:
        sys.exit(__doc__)
    with open(sys.argv[1]) as f:
        facts = json.load(f)
    kind = sys.argv[3]
    count = facts["followers"] if kind == "follow" else facts["projects"][PROJECT]
    svg = build(kind, count)
    with open(sys.argv[2], "w") as f:
        f.write(svg)
    print(f"{sys.argv[2]}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
