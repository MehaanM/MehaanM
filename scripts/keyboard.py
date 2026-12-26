#!/usr/bin/env python3
"""Draw the tech stack as a mechanical keyboard that types itself.

Every key is a language, board or tool. A press lights its key, sends a ring of
light over the others, and names the key on the display above.

Usage: keyboard.py output.svg [phone]
"""
import sys

from kit import BG, INK, MUTED, NEON, Iso, Sheet, mix, n, night, path, screen, shade

LANG, BOARD, TOOL, SPACE, PLAIN = "language", "hardware", "tool", "space", "plain"
KIND = {
    "C": LANG, "C++": LANG, "Python": LANG, "Java": LANG, "JavaScript": LANG, "HTML": LANG, "CSS": LANG,
    "ESP32": BOARD, "Arduino": BOARD, "PlatformIO": TOOL, "Kali Linux": TOOL, "Git": TOOL, "GitHub": TOOL, "VS Code": TOOL,
}
MOTTO = "Build it. Break it. Fix what broke."
WIDE = [
    [("esc", 1), ("C", 1), ("C++", 1.25), ("Python", 1.75), ("Java", 1.25), ("JavaScript", 2.25), ("del", 1)],
    [("tab", 1.25), ("HTML", 1.5), ("CSS", 1.25), ("ESP32", 1.5), ("Arduino", 1.75), ("Git", 1), ("enter", 1.25)],
    [("shift", 1.5), ("Kali Linux", 2.25), ("PlatformIO", 2.25), ("GitHub", 1.5), ("VS Code", 2)],
    [("ctrl", 1.25), ("alt", 1), (SPACE, 6), ("fn", 1.25)],
]
PHONE = [
    [("C", 1.25), ("C++", 1.5), ("Python", 2.25)],
    [("Java", 2), ("JavaScript", 3)],
    [("HTML", 1.75), ("CSS", 1.5), ("Git", 1.75)],
    [("ESP32", 2.25), ("Arduino", 2.75)],
    [("Kali Linux", 3), ("GitHub", 2)],
    [("PlatformIO", 2.75), ("VS Code", 2.25)],
    [(SPACE, 5)],
]
CAPS = {LANG: "#25703f", BOARD: "#1b5232", TOOL: "#163d27", SPACE: "#25703f", PLAIN: "#101d15"}
BEAT, HEIGHT, INSET, TAPER, CASE = 0.62, 0.34, 0.06, 0.075, 0.3


def fit(span, depth, box, turn, tilt):
    """The projection that centres the case in a box of the frame."""
    unit = Iso(0, 0, 1, turn, tilt)
    outline = [unit.at(u, v, z) for u in (-CASE, span + CASE) for v in (-CASE, depth + CASE) for z in (-0.4, HEIGHT)]
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    x, y, width, height = box
    cell = min(width / (max(xs) - min(xs)), height / (max(ys) - min(ys)))
    return Iso(x + width / 2 - cell * (max(xs) + min(xs)) / 2, y + height / 2 - cell * (max(ys) + min(ys)) / 2, cell, turn, tilt)


def build(phone=False):
    if phone:
        width, height, rows, big = 480, 560, PHONE, 32
        view = fit(5, 7, (16, 104, 448, 436), 11, 46)
    else:
        width, height, rows, big = 860, 430, WIDE, 34
        view = fit(9.5, 4, (26, 84, 808, 338), 9, 42)
    span = sum(size for _, size in rows[0])
    keys = []
    for v, row in enumerate(rows):
        u = 0.0
        for name, size in row:
            keys.append((name, u, v, size))
            u += size
    order = [*KIND, SPACE]
    period = BEAT * (len(order) + 2.4)
    sheet = Sheet(period)
    when = {name: BEAT * (i + 0.6) for i, name in enumerate(order)}

    # The case, with light leaking up between the keys
    scene = [
        f'<path d="{path(view.quad(-0.2, 0.2, span + 0.75, len(rows) + 0.95, -0.9))}" fill="#000" fill-opacity=".38"/>',
        view.box(-CASE, -CASE, -0.4, span + CASE, len(rows) + CASE, 0, "#1a3a26", "#33704a", 0.55, 0.36, "url(#plate)", 1),
        f'<path d="{path(view.quad(-0.05, -0.05, span + 0.05, len(rows) + 0.05))}" fill="url(#under)" class="under"/>',
    ]
    press = 0.2 * view.up
    sheet.rule("press", [(0, "transform:translateY(0)"), (0.05, f"transform:translateY({n(press)}px)"), (0.17, f"transform:translateY({n(press)}px)"),
                         (0.3, "transform:translateY(-1px)"), (0.38, "transform:translateY(0)"), (period, "transform:translateY(0)")])
    sheet.rule("flash", [(0, "fill-opacity:0"), (0.04, "fill-opacity:1"), (0.22, "fill-opacity:.95"), (1.4, "fill-opacity:0"), (period, "fill-opacity:0")])
    sheet.rule("ink", [(0, f"fill:{INK}"), (0.03, f"fill:{BG}"), (0.66, f"fill:{BG}"), (0.76, f"fill:{INK}"), (period, f"fill:{INK}")])
    tops, labels = [], []
    skew = " ".join(n(k, 4) for k in (view.ux / view.cell, view.uy / view.cell, view.vx / view.cell * 1.2, view.vy / view.cell * 1.2))
    for name, u, v, size in keys:
        kind = SPACE if name == SPACE else KIND.get(name, PLAIN)
        a, b = INSET, INSET + TAPER
        base = view.quad(u + a, v + a, u + size - a, v + 1 - a)
        roof = view.quad(u + b, v + b - 0.03, u + size - b, v + 1 - b - 0.03, HEIGHT)
        tops.append(path(roof))
        live = {part: f' style="{sheet.play(part, delay=when[name] - period)}"' for part in ("press", "flash", "ink")} if name in when else {}
        glow = f'<path d="{path(roof)}" fill="{NEON}" fill-opacity="0"{live["flash"]}/>' if live else ""
        scene.append(
            f'<g{live.get("press", "")}>'
            f'<path d="{path([base[3], base[2], roof[2], roof[3]])}" fill="url(#f{kind})"/><path d="{path([base[2], base[1], roof[1], roof[2]])}" fill="{shade(CAPS[kind], 0.36)}"/>'
            f'<path d="{path(roof)}" fill="url(#c{kind})" stroke="{mix(CAPS[kind], "#8dffab", 0.5)}" stroke-width=".9" stroke-linejoin="round"/>{glow}</g>')
        cx, cy = view.at(u + size / 2, v + 0.47, HEIGHT)
        words = MOTTO if name == SPACE else name
        # As large as the key allows: monospace letters are 0.6 em wide
        em = min(0.29 if live else 0.2, (size - 2 * b - 0.16) / (0.6 * len(words))) * view.cell
        labels.append(f'<g{live.get("press", "")}><text transform="matrix({skew} {n(cx)} {n(cy)})" y="{n(em * 0.35)}" text-anchor="middle" font-size="{n(em)}" '
                      f'font-weight="700" fill="{INK if live else "#5f8a6d"}"{live.get("ink", "")}>{words}</text></g>')

    # Every press sends a ring of light over the key tops
    reach = span * 1.1
    sheet.rule("ring", [(0, "transform:scale(0);opacity:0"), (0.02, "transform:scale(.4);opacity:.75"), (1.5, f"transform:scale({n(reach)});opacity:0"), (period, f"transform:scale({n(reach)});opacity:0")])
    rings = "".join(f'<g transform="{view.plane(u + size / 2, v + 0.5, HEIGHT)}"><circle r="1" fill="none" stroke="{NEON}" stroke-width=".1" opacity="0" '
                    f'style="{sheet.play("ring", delay=when[name] - period)}"/></g>' for name, u, v, size in keys if name in when)
    scene.append(f'<g clip-path="url(#tops)">{rings}</g>')

    # The display names whatever was typed last
    right, frames = width - 28, []
    for i, name in enumerate(order):
        end = when[order[i + 1]] if i + 1 < len(order) else period - 0.25
        show = sheet.add(f"d{i}", [(0, "opacity:0"), (when[name], "opacity:0"), (when[name] + 0.01, "opacity:1"), (end, "opacity:1"), (end + 0.01, "opacity:0"), (period, "opacity:0")])
        text, kind = ("ready", "") if name == SPACE else (name, KIND[name])
        frames.append(f'<g opacity="{0 if i else 1}" style="{show}"><text x="{right}" y="56" text-anchor="end" font-size="{big}" font-weight="700" fill="{NEON}">{text}</text>'
                      f'<text x="{right}" y="78" text-anchor="end" font-size="15" fill="{MUTED}">{kind}</text></g>')
    hud = (f'<circle class="nav" cx="33" cy="30" r="4" fill="{NEON}"/><text x="46" y="35" font-size="15" font-weight="700" fill="{INK}">TECH STACK</text>' + "".join(frames))

    x0, y0 = view.at(span / 2, len(rows) / 2)
    defs = (night(0.5, 0.6, 0.8) + f'<clipPath id="tops"><path d="{"".join(tops)}"/></clipPath>'
            f'<linearGradient id="plate" x2="1" y2="1"><stop stop-color="#24523a"/><stop offset="1" stop-color="#10241a"/></linearGradient>'
            f'<radialGradient id="under" gradientUnits="userSpaceOnUse" cx="{n(x0)}" cy="{n(y0)}" r="{n(width * 0.52)}"><stop stop-color="{NEON}"/><stop offset=".6" stop-color="#10b843"/><stop offset="1" stop-color="#0b6b2a"/></radialGradient>'
            + "".join(f'<linearGradient id="c{kind}" x2=".25" y2="1"><stop stop-color="{shade(c, 1.22)}"/><stop offset="1" stop-color="{shade(c, 0.82)}"/></linearGradient>'
                      f'<linearGradient id="f{kind}" x2="0" y2="1"><stop stop-color="{shade(c, 0.72)}"/><stop offset="1" stop-color="{shade(c, 0.34)}"/></linearGradient>' for kind, c in CAPS.items()))
    css = ("@keyframes bl{0%,60%{opacity:1}70%,100%{opacity:.15}}.nav{animation:bl 1.1s linear infinite}"
           "@keyframes under{from{fill-opacity:.6}to{fill-opacity:1}}.under{animation:under 1.55s ease-in-out infinite alternate}" + "".join(sheet.rules))
    about = "A keyboard whose keys are the tools I use. " + ". ".join(
        f"{title}: {', '.join(k for k, v in KIND.items() if v == kind)}" for title, kind in (("Languages", LANG), ("Hardware", BOARD), ("Tools", TOOL))) + "."
    return screen(width, height, "Tech stack", about, css, defs, "".join(scene) + "".join(labels) + hud)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    svg = build(phone="phone" in sys.argv[2:])
    with open(sys.argv[1], "w") as f:
        f.write(svg)
    print(f"{sys.argv[1]}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
