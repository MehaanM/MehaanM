#!/usr/bin/env python3
"""Draw the featured project as the board it runs on, listening to the air.

A development board floats over a grid. Signals run along its traces, and every
ring that leaves the antenna lights up the devices it passes.

Usage: board.py output.svg [phone]
"""
import math
import sys

from kit import INK, MUTED, NEON, Iso, Sheet, mix, move, n, night, path, screen, spell

NAME = ("OPERATION", "PHANTOM32")
ABOUT = ("Security research firmware", "for the ESP32, with its own", "web dashboard.")
LENGTH, WIDTH, THICK = 11.0, 5.6, 0.3
ANTENNA = (10.35, 2.8)
PCB, METAL, CHIP = "#155a31", "#86b796", "#0c1a11"
# Where other devices stand around the board: (u, v, kind)
AROUND = [(12.3, -2.2, "wifi"), (8.0, -3.0, "ble"), (3.4, -2.6, "wifi"), (14.4, 5.2, "ble"), (6.6, 8.5, "wifi"), (0.6, 7.9, "ble")]


def traces():
    """Copper on the board: from the module to the two rows of pins."""
    out = []
    for i, u in enumerate((1.6, 2.7, 3.8, 4.9)):
        out.append([(6.1, 1.55 + i * 0.22), (5.6 - i * 0.12, 1.55 + i * 0.22), (u + 0.5, 1.35 - i * 0.05), (u, 0.62)])
        out.append([(6.1, 4.05 - i * 0.22), (5.6 - i * 0.12, 4.05 - i * 0.22), (u + 0.5, 4.25 + i * 0.05), (u, 4.98)])
    out += [[(3.95, 2.62), (6.1, 2.62)], [(3.95, 2.98), (6.1, 2.98)], [(1.0, 2.8), (2.55, 2.8)]]
    return out


def board(view, sheet):
    def flat(u0, v0, u1, v1, z, fill, more=""):
        return f'<path d="{path(view.quad(u0, v0, u1, v1, z))}" fill="{fill}"{more}/>'

    def line(points, z):
        return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in (view.at(u, v, z) for u, v in points))

    top = THICK
    out = [view.box(0, 0, 0, LENGTH, WIDTH, top, PCB, "#3fae6b", 0.6, 0.42, "url(#pcb)", 0.8)]
    runs = [line(t, top) for t in traces()]
    out.append(f'<path d="{"".join(runs)}" fill="none" stroke="#2f9a58" stroke-width="1.3" stroke-linejoin="round"/>')
    for i, d in enumerate(runs):
        go = sheet.play("run", delay=-(i * 0.83 % 2.4), period=2.4)
        out.append(f'<path d="{d}" pathLength="100" fill="none" stroke="{INK if i % 3 == 0 else NEON}" stroke-width="2" stroke-linecap="round" stroke-dasharray="9 200" style="{go}"/>')
    # Two rows of pins
    for v0 in (0.14, WIDTH - 0.54):
        out.append(view.box(0.7, v0, top, LENGTH - 0.9, v0 + 0.4, top + 0.26, CHIP, "#24502f", 0.8, 0.5, width=0.5))
        out.append(f'<path d="{"".join(path(view.quad(0.86 + i * 0.625, v0 + 0.11, 1.05 + i * 0.625, v0 + 0.29, top + 0.26)) for i in range(15))}" fill="{INK}" fill-opacity=".85"/>')
    # USB socket, serial chip, regulator, buttons
    out.append(view.box(-0.4, 2.05, top, 1.0, 3.55, top + 0.5, METAL, "#c9f3d6", 0.55, 0.4, "url(#metal)", 0.6))
    out.append(view.box(2.6, 2.15, top, 3.9, 3.45, top + 0.16, CHIP, "#2c7a48", 0.8, 0.5, "#13271a", 0.6))
    out.append(f'<g transform="{view.plane(2.86, 2.42, top + 0.16)}"><circle r=".09" fill="{MUTED}"/></g>')
    out.append(view.box(4.35, 3.15, top, 5.05, 3.7, top + 0.2, CHIP, "#24502f", 0.8, 0.5, "#13271a", 0.5))
    for v in (1.2, 4.4):
        out.append(view.box(0.55, v - 0.3, top, 1.2, v + 0.3, top + 0.2, METAL, "#a5d6b4", 0.5, 0.36, "#5d8a6c", 0.5))
        out.append(f'<g transform="{view.plane(0.875, v, top + 0.22)}"><circle r=".19" fill="{CHIP}"/></g>')
    # The power light
    out.append(f'<g transform="{view.plane(1.95, 1.3, top)}"><circle r=".95" fill="url(#halo)" class="lamp"/></g>' + flat(1.8, 1.2, 2.1, 1.4, top + 0.06, "#eafff0", ' class="lamp"'))
    # The radio module: its own small board, a shield, and the antenna past the edge
    out.append(view.box(6.05, 0.95, top, LENGTH + 0.02, 4.65, top + 0.13, "#0f3d22", "#3fae6b", 0.6, 0.42, "#10371f", 0.6))
    out.append(view.box(6.35, 1.25, top + 0.13, 9.45, 4.35, top + 0.5, METAL, "#d5f7df", 0.55, 0.4, "url(#metal)", 0.8))
    z = top + 0.5
    out.append(f'<path d="{path(view.quad(6.55, 1.45, 9.25, 4.15, z))}" fill="none" stroke="#3d6b4c" stroke-width=".7" stroke-opacity=".6"/>')
    out.append(f'<g transform="{view.plane(7.9, 2.86, z, 0.05)}"><text y="2.4" text-anchor="middle" font-size="17.2" font-weight="700" fill="#0d2416">ESP32</text>'
               f'<text y="15.6" text-anchor="middle" font-size="7.4" fill="#24452f">Wi-Fi + BLE</text></g>')
    zig = [(9.75, 1.3)]
    for i in range(5):
        v = 1.3 + i * 0.62
        zig += [(10.75, v), (10.75, v + 0.31), (9.95, v + 0.31), (9.95, v + 0.62)]
    out.append(f'<path d="{line(zig, top + 0.13)}" fill="none" stroke="#2f9a58" stroke-width="2.4" stroke-linejoin="round"/>'
               f'<path d="{line(zig, top + 0.13)}" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round" class="hot"/>')
    return "".join(out)


def device(view, sheet, index, spot, period, reach, sweep):
    """A device on the grid. It lights up when a ring gets there."""
    u, v, kind = spot
    gap = math.hypot(u - ANTENNA[0], v - ANTENNA[1])
    hit = sweep * gap / reach
    x, y = view.at(u, v, -1.1)
    lift = 26
    sheet.rule(f"hit{index}", [(0, "opacity:.28"), (max(0.01, hit - 0.05), "opacity:.28"), (hit, "opacity:1"), (hit + 0.5, "opacity:.9"), (min(period, hit + 1.4), "opacity:.28"), (period, "opacity:.28")])
    sheet.rule(f"pop{index}", [(0, "transform:scale(0)"), (hit, "transform:scale(0)"), (hit + 0.7, "transform:scale(1)"), (period, "transform:scale(1)")])
    if kind == "wifi":
        icon = f'<path d="M-9 -4a13 13 0 0 1 18 0M-5.4 0a7.8 7.8 0 0 1 10.8 0" fill="none" stroke="{NEON}" stroke-width="2.2" stroke-linecap="round"/><circle cy="4.6" r="2.1" fill="{NEON}"/>'
    else:
        icon = f'<path d="M-5 -4.6L5 4.6L0 9V-9L5 -4.6L-5 4.6" fill="none" stroke="{NEON}" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"/>'
    return (f'<g transform="translate({n(x)} {n(y)})"><g style="{sheet.play(f"hit{index}", period=period)}">'
            f'<path d="M0 0V{-lift + 12}" stroke="{NEON}" stroke-width="1.1" stroke-opacity=".7"/><ellipse rx="4" ry="{n(4 * view.flat)}" fill="{NEON}"/><g transform="translate(0 {-lift})">{icon}</g></g></g>')


def build(phone=False):
    if phone:
        width, height = 480, 600
        view, left, top, scale, line, big = Iso(118, 362, 29.5, 24, 36), 28, 66, 0.62, 217, 18
    else:
        width, height = 860, 360
        view, left, top, scale, line, big = Iso(466, 106, 30.5, 24, 36), 40, 84, 0.5, 214, 17
    around = AROUND if not phone else [(10.4, -1.9, "wifi"), *AROUND[1:3], (12.6, 6.4, "ble"), *AROUND[4:]]
    period = 4.8
    sheet = Sheet(period)
    reach, sweep = 15.0, 4.4

    # The ground: a faint grid that fades out, and the shadow of the board
    grid = ""
    for k in range(-14, 31, 2):
        (ax, ay), (bx, by) = view.at(k, -16, -1.1), view.at(k, 22, -1.1)
        (cx, cy), (dx, dy) = view.at(-14, k - 6, -1.1), view.at(30, k - 6, -1.1)
        grid += f"M{n(ax)} {n(ay)}L{n(bx)} {n(by)}M{n(cx)} {n(cy)}L{n(dx)} {n(dy)}"
    scene = [f'<path d="{grid}" stroke="url(#floor)" fill="none"/>',
             f'<path d="{path(view.quad(0.3, 0.5, LENGTH + 0.3, WIDTH + 0.5, -1.1))}" fill="#000" fill-opacity=".5"/>']

    # Rings leave the antenna and cross the ground
    sheet.rule("ring", [(0, "transform:scale(0);opacity:0"), (0.05, "transform:scale(.2);opacity:.85"), (sweep, f"transform:scale({n(reach)});opacity:0"), (period, f"transform:scale({n(reach)});opacity:0")])
    rings = "".join(f'<circle r="1" fill="none" stroke="{NEON}" stroke-width="1.8" vector-effect="non-scaling-stroke" opacity="0" style="{sheet.play("ring", delay=-period + d)}"/>' for d in (0, 0.22, 0.44))
    scene.append(f'<g transform="{view.plane(*ANTENNA, -1.1)}"><circle r="{reach}" fill="url(#air)"/>{rings}</g>')
    behind = [i for i, (_, v, _) in enumerate(around) if v < 0]
    scene += [device(view, sheet, i, around[i], period, reach, sweep) for i in behind]
    sheet.rule("run", [(0, "stroke-dashoffset:10"), (period * 0.62, "stroke-dashoffset:-101"), (period, "stroke-dashoffset:-101")])
    sheet.rule("hot", [(0, "opacity:1"), (0.5, "opacity:1"), (1.3, "opacity:.12"), (period - 0.25, "opacity:.12"), (period, "opacity:1")])
    scene.append(f'<g class="float">{board(view, sheet)}</g>')
    scene += [device(view, sheet, i, around[i], period, reach, sweep) for i in range(len(around)) if i not in behind]

    # Words
    words = "".join(spell(word, left, top + i * 100 * scale, scale) for i, word in enumerate(NAME))
    depth = "".join(f'<use href="#name" style="{move(k * 0.9, k)}" fill="{mix("#0c3d1e", "#17783a", 1 - k / 4)}"/>' for k in range(4, 0, -1))
    text = (f'<circle class="nav" cx="33" cy="30" r="4" fill="{NEON}"/><text x="46" y="35" font-size="15" font-weight="700" fill="{INK}">FEATURED PROJECT</text>'
            f'<defs><path id="name" fill-rule="evenodd" d="{words}"/></defs>{depth}<use href="#name" fill="url(#ink)"/>'
            + "".join(f'<text x="{left}" y="{n(line + i * big * 1.5)}" font-size="{big}" fill="{MUTED}">{t}</text>' for i, t in enumerate(ABOUT)))

    ax, ay = view.at(*ANTENNA, -1.1)
    defs = (
        night(*((0.5, 0.7, 0.75) if phone else (0.74, 0.55, 0.8))) +
        f'<radialGradient id="floor" gradientUnits="userSpaceOnUse" cx="{n(ax - 90)}" cy="{n(ay)}" r="{360 if phone else 400}"><stop stop-color="{NEON}" stop-opacity=".2"/><stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="air"><stop stop-color="{NEON}" stop-opacity=".2"/><stop offset=".5" stop-color="{NEON}" stop-opacity=".06"/><stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="halo"><stop stop-color="{NEON}" stop-opacity=".9"/><stop offset=".4" stop-color="{NEON}" stop-opacity=".3"/><stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="pcb" x2="1" y2="1"><stop stop-color="#1c6e3d"/><stop offset="1" stop-color="#114426"/></linearGradient>'
        '<linearGradient id="metal" x2="1" y2="1"><stop stop-color="#cdeed7"/><stop offset=".45" stop-color="#93c2a2"/><stop offset="1" stop-color="#6b9c7c"/></linearGradient>'
        f'<linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="0" y1="{top}" x2="0" y2="{n(top + 184 * scale)}"><stop stop-color="#f4fff7"/><stop offset=".55" stop-color="#b9ffcb"/><stop offset="1" stop-color="#4dff78"/></linearGradient>')
    css = ("@keyframes bl{0%,60%{opacity:1}70%,100%{opacity:.15}}.nav{animation:bl 1.1s linear infinite}"
           "@keyframes float{from{transform:translateY(2px)}to{transform:translateY(-4px)}}.float{animation:float 2.4s ease-in-out infinite alternate}"
           "@keyframes lamp{0%,48%{opacity:1}56%,92%{opacity:.18}}.lamp{animation:lamp 1.2s linear infinite}"
           f".hot{{opacity:.12;animation:hot {n(period)}s linear infinite}}" + "".join(sheet.rules))
    return screen(width, height, "Operation Phantom32", f"{' '.join(ABOUT)} An ESP32 development board sends out radio waves, and nearby Wi-Fi and Bluetooth devices light up.", css, defs, "".join(scene) + text)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    svg = build(phone="phone" in sys.argv[2:])
    with open(sys.argv[1], "w") as f:
        f.write(svg)
    print(f"{sys.argv[1]}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
