#!/usr/bin/env python3
"""Draw GitHub stats as an oscilloscope: every star over time, plus languages.

The full curve is always on screen. A beam keeps tracing it, the way a scope
redraws its signal.

Usage: stats.py facts.json output.svg [phone]
"""
import json
import math
import sys
from bisect import bisect_right
from datetime import datetime, timedelta
from html import escape

from kit import INK, MUTED, NEON, Sheet, lerp, n, night, pts, screen

SHADES = ("#00ff41", "#12a644", "#0f6d33", "#3f7a57")
OTHER = "#24402f"
WIDE = 0.6  # width of one monospace letter, in ems


def moment(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def day(d):
    return f"{d:%b} {d.day}"


def compact(value):
    return f"{value:,}" if value < 1_000_000 else f"{value / 1_000_000:.1f}M"


def tick(value):
    return f"{value:,}" if value < 1000 else f"{value / 1000:g}k"


def spread(widths, room, most):
    """The gap that shares out the space left over, up to a limit."""
    return min(most, (room - sum(widths)) / max(1, len(widths) - 1))


def nice_step(top, lines):
    """A round spacing that gives about this many grid lines."""
    raw = max(1, top / lines)
    size = 10 ** math.floor(math.log10(raw))
    return max(1, int(next(k * size for k in (1, 2, 2.5, 5, 10) if k * size >= raw)))


def date_marks(start, end, count):
    span = max(1, (end - start).days)
    step = next((s for s in (1, 2, 5, 7, 14, 30, 61, 91, 182, 365) if span / s <= count), 730)
    first = (start + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    marks = [first + timedelta(days=i * step) for i in range(count + 2)]
    return [m for m in marks if m < end - (end - start) * 0.04]


def build(facts, phone=False):
    times, totals = zip(*((moment(t), total) for t, total in facts["history"]))
    start, updated, total = times[0], times[-1], totals[-1]

    def stars(t):
        """How many there were at a moment, on a straight line between the counts on either side."""
        i = bisect_right(times, t)
        if i in (0, len(times)):
            return total if i else 0
        return lerp(totals[i - 1], totals[i], (t - times[i - 1]) / (times[i] - times[i - 1]))

    def reached(count, since):
        """The first moment there were this many, looking from another moment on."""
        i = next(i for i in range(bisect_right(times, since), len(times)) if totals[i] >= count)
        return lerp(times[i - 1], times[i], (count - totals[i - 1]) / (totals[i] - totals[i - 1]))

    if phone:
        width, height, big = 480, 640, 84
        left, right, top, base = 58, 452, 196, 392
    else:
        width, height, big = 860, 440, 92
        left, right, top, base = 66, 828, 134, 306
    step = nice_step(total, 3.2)
    ceiling = max(total * 1.04, step)
    span = (updated - start).total_seconds() or 1

    def at(t, count):
        return left + (right - left) * (t - start).total_seconds() / span, base - (base - top) * count / ceiling

    # Grid and scales
    body, lines = [], []
    for value in range(0, int(ceiling) + 1, step):
        _, y = at(start, value)
        lines.append(f"M{left} {n(y)}H{right}")
        body.append(f'<text x="{left - 10}" y="{n(y + 5)}" text-anchor="end" font-size="14" fill="{MUTED}">{tick(value)}</text>')
    for mark in date_marks(start, updated, 3 if phone else 6):
        x, _ = at(mark, 0)
        lines.append(f"M{n(x)} {top}V{base + 5}")
        body.append(f'<text x="{n(x)}" y="{base + 24}" text-anchor="middle" font-size="14" fill="{MUTED}">{f"{mark:%b %Y}" if span > 330 * 86400 else day(mark)}</text>')
    grid = f'<path d="{"".join(lines)}" class="grid"/>'

    # The curve
    samples = 150 if phone else 220
    curve = []
    for i in range(samples + 1):
        t = start + (updated - start) * (i / samples)
        curve.append(at(t, stars(t)))
    trace = "M" + "L".join(f"{n(x, 1)} {n(y, 1)}" for x, y in curve)
    area = f"{trace}L{right} {base}L{left} {base}Z"
    ex, ey = curve[-1]
    sheet = Sheet(9.0)
    sweep = 5.2

    def beam(length, stroke, opacity, color):
        anim = sheet.add(f"b{length}", [(0, f"stroke-dashoffset:{length}"), (sweep, f"stroke-dashoffset:{n(length - 100 - length)}"), (sheet.period, f"stroke-dashoffset:{n(length - 100 - length)}")])
        return f'<path d="{trace}" pathLength="100" class="beam" stroke="{color}" stroke-width="{stroke}" stroke-opacity="{opacity}" stroke-dasharray="{length} 300" style="{anim}"/>'

    head = sheet.add("head", [(0, "stroke-dashoffset:0;opacity:0"), (0.1, f"stroke-dashoffset:{n(-100 * 0.1 / sweep)};opacity:1"), (sweep, "stroke-dashoffset:-100;opacity:1"),
                              (sweep + 0.3, "stroke-dashoffset:-100;opacity:0"), (sheet.period, "stroke-dashoffset:-100;opacity:0")])
    ping = [sheet.add(f"ping{i}", [(0, "transform:scale(.2);opacity:0"), (t, "transform:scale(.2);opacity:.9"), (t + 1.3, "transform:scale(1);opacity:0"), (sheet.period, "transform:scale(1);opacity:0")])
            for i, t in enumerate((sweep, sweep + 0.5, sweep + 2))]
    body += [
        f'<path d="{area}" fill="url(#area)"/>', grid,
        f'<path d="{trace}" class="beam" stroke="{NEON}" stroke-width="9" stroke-opacity=".1"/><path d="{trace}" class="beam" stroke="{NEON}" stroke-width="2.4" stroke-opacity=".85"/>',
        beam(16, 6, 0.28, NEON), beam(7, 4, 0.6, "#9dffb4"), beam(3, 3.4, 1, "#ffffff"),
        f'<path d="{trace}" pathLength="100" class="beam" stroke="#fff" stroke-width="10" stroke-dasharray=".01 300" opacity="0" style="{head}"/>',
        f'<g transform="translate({n(ex)} {n(ey)})">' + "".join(f'<circle r="26" fill="none" stroke="{NEON}" stroke-width="1.6" opacity="0" style="{a}"/>' for a in ping)
        + f'<circle r="5" fill="{INK}"/></g>',
    ]

    # The best day, called out next to the climb it caused
    caption = right - len(f"{total:,}") * big * WIDE - 14  # where the words beside the big number end
    dawns = [start.replace(hour=0, minute=0, second=0, microsecond=0)]
    while dawns[-1] + timedelta(days=1) < updated:
        dawns.append(dawns[-1] + timedelta(days=1))
    gains = {d: round(stars(d + timedelta(days=1)) - stars(max(d, start))) for d in dawns}
    best = max(gains, key=gains.get)
    if total >= 20 and len(gains) > 2 and gains[best] > 0:
        dawn, dusk = max(best, start), min(best + timedelta(days=1), updated)
        half = (stars(dawn) + stars(dusk)) / 2
        (x0, y0), (x, y) = at(dawn, stars(dawn)), at(reached(half, dawn), half)
        climb = [p for p in curve if x0 - 1 <= p[0] <= at(dusk, 0)[0] + 1]
        words, em = f"+{gains[best]:,} in one day", 19 if phone else 20
        room = len(words) * em * WIDE
        tx = min(max(left + 14, x - 8), right - room)
        # Above everything the curve does underneath the words
        ty = min((p[1] for p in curve if tx - 6 <= p[0] <= tx + room + 6), default=y) - 30
        lead = f'<path d="M{n(x)} {n(y - 9)}V{n(ty + 27)}" stroke="{MUTED}" stroke-width="1" stroke-dasharray="2 3"/>'
        clear = 128 if phone else 68  # below the title, and on phones below the big number
        if not phone and tx + room > caption - 110 and ty < 134:
            # The big number is in the way. The curve never falls, so left of the climb is free.
            tx, ty, lead, clear = x0 - 14 - room, y0 - 27, "", 128
        if len(climb) > 1:
            body.append(f'<path d="M{pts(climb).replace(" ", "L").replace(",", " ")}" class="beam" stroke="{INK}" stroke-width="3.4"/>')
        if tx > left and ty > clear:
            body.append(f'{lead}<circle cx="{n(x)}" cy="{n(y)}" r="4" fill="{INK}"/><text x="{n(tx)}" y="{n(ty)}" font-size="{em}" font-weight="700" fill="{INK}">{words}</text>'
                        f'<text x="{n(tx)}" y="{n(ty + 18)}" font-size="14" fill="{MUTED}">{day(best)}</text>')

    # Heads-up display
    days = max(1, math.ceil(span / 86400))
    body.append(f'<circle class="nav" cx="33" cy="30" r="4" fill="{NEON}"/><text x="46" y="35" font-size="15" font-weight="700" fill="{INK}">GITHUB STATS</text>')
    if phone:
        body.append(f'<text x="28" y="{big + 34}" font-size="{big}" font-weight="700" fill="{NEON}">{total:,}</text>'
                    f'<text x="28" y="{big + 60}" font-size="17" fill="{MUTED}">stars in {days} days</text>')
    else:
        body.append(f'<text x="{right + 4}" y="{big + 8}" text-anchor="end" font-size="{big}" font-weight="700" fill="{NEON}">{total:,}</text>'
                    f'<text x="{n(caption)}" y="{big - 12}" text-anchor="end" font-size="16" fill="{MUTED}">stars</text>'
                    f'<text x="{n(caption)}" y="{big + 8}" text-anchor="end" font-size="16" fill="{MUTED}">in {days} days</text>')

    # Languages, by size of the code on GitHub. As many as fit, and the rest as one.
    bx, by, bw = (28, 460, width - 56) if phone else (28, 368, 470)
    sizes = sorted(facts["languages"].items(), key=lambda kv: -kv[1])
    whole = sum(size for _, size in sizes)
    for count in range(min(4, len(sizes)), 0, -1):
        rest = sum(size for _, size in sizes[count:])
        legend = [(name, size / whole, SHADES[i]) for i, (name, size) in enumerate(sizes[:count])] + ([("Other", rest / whole, OTHER)] if rest else [])
        legend = [(name, share, f"{100 * share:.0f}%" if share >= 0.01 else "<1%", color) for name, share, color in legend]
        widths = [16 + (len(name) + 1 + len(text)) * 15 * WIDE for name, _, text, _ in legend]
        if spread(widths, bw, 40) >= 12:
            break
    x = tx = bx
    gap = spread(widths, bw, 40)
    for (name, share, text, color), wide in zip(legend, widths):
        w = max(4, (bw - 3 * (len(legend) - 1)) * share)
        body.append(f'<rect x="{n(x)}" y="{by}" width="{n(min(w, bx + bw - x))}" height="14" rx="2" fill="{color}"/>'
                    f'<rect x="{n(tx)}" y="{by + 29}" width="10" height="10" rx="2" fill="{color}"/>'
                    f'<text x="{n(tx + 16)}" y="{by + 39}" font-size="15" fill="{INK}">{escape(name)} <tspan fill="{MUTED}">{escape(text)}</tspan></text>')
        x, tx = x + w + 3, tx + wide + gap

    # Three numbers that go with the stars
    tiles = [(compact(facts["forks"]), "forks"), (compact(facts["downloads"]), "downloads"), (compact(facts["releases"]), "releases")]
    size, tx, ty = (30, 28, 576) if phone else (26, 540, 382)
    widths = [max(len(value) * size, len(name) * 15) * WIDE for value, name in tiles]
    gap = spread(widths, right + (0 if phone else 4) - tx, 90)
    for (value, name), wide in zip(tiles, widths):
        body.append(f'<text x="{n(tx)}" y="{ty}" font-size="{size}" font-weight="700" fill="{INK}">{value}</text><text x="{n(tx)}" y="{ty + 24}" font-size="15" fill="{MUTED}">{name}</text>')
        tx += wide + gap

    defs = (night(0.5, 0.55, 0.85) + f'<linearGradient id="area" gradientUnits="userSpaceOnUse" x1="0" y1="{top}" x2="0" y2="{base}"><stop stop-color="{NEON}" stop-opacity=".3"/><stop offset="1" stop-color="{NEON}" stop-opacity=".02"/></linearGradient>')
    css = (f".grid{{fill:none;stroke:{NEON};stroke-opacity:.16;stroke-width:1px;stroke-dasharray:1.5 5}}.beam{{fill:none;stroke-linejoin:round;stroke-linecap:round}}"
           "@keyframes bl{0%,60%{opacity:1}70%,100%{opacity:.15}}.nav{animation:bl 1.1s linear infinite}" + "".join(sheet.rules))
    about = (f"{total:,} stars in {days} days" + (f", with {gains[best]:,} on {day(best)}" if gains[best] > 0 else "") + ". " + ", ".join(f"{v} {k}" for v, k in tiles)
             + ". Languages: " + ", ".join(f"{name} {text}" for name, _, text, _ in legend) + ".")
    return screen(width, height, "GitHub stats", about, css, defs, "".join(body))


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    with open(sys.argv[1]) as f:
        facts = json.load(f)
    svg = build(facts, phone="phone" in sys.argv[3:])
    with open(sys.argv[2], "w") as f:
        f.write(svg)
    print(f"{sys.argv[2]}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
