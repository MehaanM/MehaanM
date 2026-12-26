#!/usr/bin/env python3
"""Draw the GitHub contribution calendar as a night recon flyover.

A stealth aircraft sweeps the year from left to right. Every day with
contributions rises out of the ground as a tower whose height is proportional
to that day's count. When the sweep is done the busiest day is locked, and a
pulse from it resets the grid for the next pass.

Usage: flyover.py calendar.json output.svg

calendar.json is the raw response of the GraphQL contributionCalendar query
(see .github/workflows/flyover.yml). Standard library only. The output is one
self-contained SVG animated with CSS keyframes, because GitHub strips scripts
from README images.
"""
import json
import math
import sys
from datetime import date
from html import escape

# ---- canvas and projection -------------------------------------------------
W, H = 860, 508
X0, Y0 = 94, 224
CELL, TURN, TILT = 15.0, math.radians(25), math.radians(35)
UX, UY = CELL * math.cos(TURN), CELL * math.sin(TURN) * math.sin(TILT)   # one week
VX, VY = -CELL * math.sin(TURN), CELL * math.cos(TURN) * math.sin(TILT)  # one day
TOWER_MAX = 134.0
ALTITUDE = 150.0

# ---- timeline, in seconds --------------------------------------------------
T = 19.0
FLY_IN, FLY_OUT = 0.2, 9.6
W_IN, W_OUT = -10.0, 78.0
LOCK = 9.7
PULSE = 15.6
PULSE_SLOW, PULSE_LEN = 0.9, 2.5  # the wave crosses the first SLOW_R cells gently
SLOW_R = 9.0

# ---- palette: one green ramp, darkest to brightest -------------------------
BG, TILE, TILE_EDGE = "#0a0f0a", "#0f1b12", "#1a3822"
INK, MUTED, NEON, WARN = "#d7ffe0", "#7fa088", "#00ff41", "#ff4d4d"
RAMP = {
    "FIRST_QUARTILE": "#14713a",
    "SECOND_QUARTILE": "#1c9a48",
    "THIRD_QUARTILE": "#2cc957",
    "FOURTH_QUARTILE": "#5dff7f",
}
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"


def n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def off(w, d, z=0.0):
    """Screen offset of a point w weeks along, d days across, z pixels up."""
    return w * UX + d * VX, w * UY + d * VY - z


def at(w, d, z=0.0):
    x, y = off(w, d, z)
    return X0 + x, Y0 + y


def pts(points):
    return " ".join(f"{n(x)},{n(y)}" for x, y in points)


def path(points):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points) + "Z"


def shade(color, k):
    return "#" + "".join(f"{min(255, round(int(color[i:i + 2], 16) * k)):02x}" for i in (1, 3, 5))


def nice(day):
    d = date.fromisoformat(day)
    return f"{d:%b} {d.day}"


class Sheet:
    """Collects keyframes. All of them share one period so the loop is seamless."""

    def __init__(self):
        self.rules = []

    def add(self, name, stops, ease="linear"):
        body = "".join(
            f"{n(max(0.0, min(100.0, t / T * 100)))}%{{{css}}}" for t, css in stops)
        self.rules.append(f"@keyframes {name}{{{body}}}")
        return f"animation:{name} {n(T)}s {ease} infinite"


# ---- data ------------------------------------------------------------------
def load(filename):
    with open(filename) as f:
        cal = json.load(f)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = []
    for w, week in enumerate(cal["weeks"]):
        for day in week["contributionDays"]:
            days.append({"w": w, "d": day["weekday"], "date": day["date"],
                         "count": day["contributionCount"], "level": day["contributionLevel"]})
    return cal["totalContributions"], len(cal["weeks"]), days


def best_streak(days):
    best = run = 0
    for day in days:
        run = run + 1 if day["count"] else 0
        best = max(best, run)
    return best


def flight(weeks, days):
    """Return week->time and time->week for the aircraft.

    It hurries over quiet weeks and slows down over busy ones, so the timing
    follows the data instead of being tuned for one particular year.
    """
    active = [0] * weeks
    for day in days:
        active[day["w"]] += day["count"] > 0
    step = 0.25
    grid = [W_IN + i * step for i in range(int((W_OUT - W_IN) / step) + 1)]

    def cost(w):
        if w >= weeks + 1:
            return 0.3
        near = [(active[i], math.exp(-((i + 0.5 - w) / 1.5) ** 2)) for i in range(weeks)]
        total = sum(g for _, g in near)
        busy = sum(a * g for a, g in near) / total if total > 1e-6 else 0
        return 1 + 7 * busy / 7

    clock = [0.0]
    for a, b in zip(grid, grid[1:]):
        clock.append(clock[-1] + cost((a + b) / 2) * step)
    k = (FLY_OUT - FLY_IN) / clock[-1]
    clock = [FLY_IN + c * k for c in clock]

    def when(w):
        i = max(0, min(len(grid) - 2, int((w - W_IN) / step)))
        return clock[i] + (clock[i + 1] - clock[i]) * (w - grid[i]) / step

    return when, list(zip(clock, grid))


# ---- pieces ----------------------------------------------------------------
def tile(w, d, inset=0.09, z=0.0):
    a, b = inset, 1 - inset
    return [at(w + a, d + a, z), at(w + b, d + a, z), at(w + b, d + b, z), at(w + a, d + b, z)]


def tower(day, height, sheet, rise, fall):
    """A box that emerges from the ground through a clip shaped like its hole."""
    a, b, sink = 0.09, 0.91, 18
    back, right, front, left = off(a, a), off(b, a), off(b, b), off(a, b)

    def up(p, z):
        return p[0], p[1] - z

    x, y = at(day["w"], day["d"])
    key, lvl = f"t{day['w']}_{day['d']}", day["level"][:2]
    down = f"transform:translateY({n(height + 16)}px)"
    anim = sheet.add(key, [
        (0, down), (rise, down + ";animation-timing-function:cubic-bezier(.2,.9,.3,1)"),
        (rise + 0.34, f"transform:translateY({n(-min(7, height * 0.09))}px)"),
        (rise + 0.52, "transform:translateY(0)"),
        (fall, "transform:translateY(0);animation-timing-function:cubic-bezier(.6,0,.9,.4)"),
        (fall + 0.38, down), (T, down)])
    out = [f'<g transform="translate({n(x)} {n(y)})" clip-path="url(#hole)"><g style="{anim}">']
    out.append(f'<path fill="url(#f{lvl})" d="{path([up(left, height), up(front, height), up(front, -sink), up(left, -sink)])}"/>')
    out.append(f'<path fill="url(#r{lvl})" d="{path([up(front, height), up(right, height), up(right, -sink), up(front, -sink)])}"/>')
    if height > 16:  # windows, drawn as dashed columns
        cols = []
        for t in (0.3, 0.7):
            px, py = left[0] + (front[0] - left[0]) * t, left[1] + (front[1] - left[1]) * t
            cols.append(f"M{n(px)} {n(py - height + 5)}V{n(py - 3)}")
        px, py = (front[0] + right[0]) / 2, (front[1] + right[1]) / 2
        cols.append(f"M{n(px)} {n(py - height + 5)}V{n(py - 3)}")
        out.append(f'<path class="win w{(day["w"] * 3 + day["d"] * 5) % 4}" d="{"".join(cols)}"/>')
    out.append(f'<path fill="{RAMP[day["level"]]}" stroke="{shade(RAMP[day["level"]], 1.35)}" stroke-width=".6" '
               f'd="{path([up(p, height) for p in (back, right, front, left)])}"/>')
    out.append("</g></g>")
    return "".join(out)


def aircraft():
    """A flying wing, modelled in week/day units and projected like the grid."""
    half = [(3.5, 0, 0), (-1.5, 4.9, 0), (-2.2, 4.6, 0), (-0.75, 2.75, 0),
            (-2.0, 1.5, 0), (-1.25, 0.75, 0), (-2.3, 0, 0)]
    port = [off(*p) for p in half]
    star = [off(f, -s, z) for f, s, z in half]
    hump = [(2.5, 0, 2), (0.6, 0.95, 3), (-1.3, 0.55, 2), (-1.7, 0, 2)]
    hump_p = [off(f, s, z + (5 if s == 0 and -1 < f < 2 else 0)) for f, s, z in hump]
    hump_s = [off(f, -s, z) for f, s, z in hump]
    ridge = off(0.7, 0, 9)
    glass = [off(2.0, 0, 5.5), off(1.35, 0.42, 6), off(0.95, 0, 9), off(1.35, -0.42, 6)]
    edge = [port[1], port[0], star[1]]
    parts = [
        f'<polygon points="{pts(star)}" fill="#1b3a26"/>',
        f'<polygon points="{pts(port)}" fill="#11261a"/>',
        f'<polygon points="{pts([hump_s[0], hump_s[1], hump_s[2], hump_s[3], ridge])}" fill="#2a5539"/>',
        f'<polygon points="{pts([hump_p[0], hump_p[1], hump_p[2], hump_p[3], ridge])}" fill="#183523"/>',
        f'<polygon points="{pts(glass)}" fill="{NEON}" opacity=".85"/>',
        f'<polyline points="{pts(port[1:])}" fill="none" stroke="#2f7a49" stroke-width=".8"/>',
        f'<polyline points="{pts(star[1:])}" fill="none" stroke="#2f7a49" stroke-width=".8"/>',
        f'<polyline points="{pts(edge)}" fill="none" stroke="{NEON}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>',
    ]
    for (x, y), color, cls in ((port[1], WARN, "nav"), (star[1], "#ffffff", "nav late")):
        parts.append(f'<circle class="{cls}" cx="{n(x)}" cy="{n(y)}" r="2.2" fill="{color}"/>')
    trails = []
    for side in (-1.15, 1.15):
        a, b = off(-1.6, side - 0.16), off(-1.6, side + 0.16)
        trails.append(f'<polygon points="{pts([a, b, off(-15, side)])}" fill="url(#trail)"/>')
    silhouette = [off(f, s) for f, s, _ in half] + [off(f, -s) for f, s, _ in reversed(half)]
    return "".join(trails), "".join(parts), pts(silhouette)


def strip(frames, size, attrs, sheet, name, still=-1):
    """A film strip of text values stepped behind a one-line window.

    still picks the frame shown when animation is turned off.
    """
    line = size * 1.5
    anim = sheet.add(name, [(t, f"transform:translateY({n(-i * line)}px)")
                            for i, (t, _) in enumerate(frames)]
                     + [(T, f"transform:translateY({n(-(len(frames) - 1) * line)}px)")], "step-end")
    rows = "".join(f'<text y="{n(i * line)}" {attrs}>{escape(text)}</text>'
                   for i, (_, text) in enumerate(frames))
    return f'<g style="transform:translateY({n(-(len(frames) + still) * line)}px);{anim}">{rows}</g>'


# ---- assembly --------------------------------------------------------------
def build(total, weeks, days):
    sheet = Sheet()
    when, track = flight(weeks, days)
    active = [d for d in days if d["count"]]
    top = max((d["count"] for d in active), default=1)
    peak = max(active, key=lambda d: (d["count"], d["date"])) if active else days[-1]
    height = {d["date"]: 3 + (TOWER_MAX - 3) * d["count"] / top for d in active}
    peak_h = height.get(peak["date"], 0)
    body = []

    # Sky
    seed = 7
    for _ in range(64):
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        sx = seed % W
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        sy = 12 + seed % 250
        behind_text = (sx > 560 and sy < 112) or (sx < 470 and sy < 44)
        if sy < Y0 - 16 + (sx - X0) * UY / UX and not behind_text:
            body.append(f'<circle class="star s{seed % 3}" cx="{sx}" cy="{sy}" r="{n(0.5 + seed % 5 / 8)}"/>')

    # Ground
    ground = "".join(path(tile(d["w"], d["d"])) for d in days)
    body.append(f'<path d="{ground}" fill="{TILE}" stroke="{TILE_EDGE}" stroke-width=".7"/>')
    for w in range(weeks):
        cells = "".join(path(tile(w, d["d"])) for d in days if d["w"] == w)
        t = when(w + 0.5)
        anim = sheet.add(f"g{w}", [(0, "opacity:0"), (t - 0.07, "opacity:0"), (t, "opacity:.95"),
                                   (t + 0.35, "opacity:.3"), (t + 1.5, "opacity:0"), (T, "opacity:0")])
        body.append(f'<path d="{cells}" fill="{NEON}" fill-opacity=".55" opacity="0" style="{anim}"/>')

    # Axis labels, lying flat on the ground plane
    flat = f"{n(UX / CELL)} {n(UY / CELL)} {n(VX / CELL * 1.25)} {n(VY / CELL * 1.25)}"
    starts = {}
    for d in days:
        starts.setdefault(d["date"][:7], d["w"])
    marks = [(w, month) for month, w in starts.items() if w <= weeks - 2]
    if len(marks) > 1 and marks[1][0] - marks[0][0] < 3:
        marks.pop(0)
    for w, month in marks:
        x, y = at(w + 0.1, 8.35)
        body.append(f'<text class="axis" transform="matrix({flat} {n(x)} {n(y)})">{date.fromisoformat(month + "-01"):%b}</text>')
    for d, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        x, y = at(-0.45, d + 0.85)
        body.append(f'<text class="axis" text-anchor="end" transform="matrix({flat} {n(x)} {n(y)})">{name}</text>')

    # Pulse rings, visible only through the tiles they cross
    px, py = at(peak["w"] + 0.5, peak["d"] + 0.5)
    ring_matrix = f"matrix({n(UX)} {n(UY)} {n(VX)} {n(VY)} {n(px)} {n(py)})"
    rings = []
    for i, t in enumerate((LOCK + 0.5, LOCK + 2.3, LOCK + 4.1)):
        anim = sheet.add(f"ping{i}", [(0, "transform:scale(0);opacity:0"), (t, "transform:scale(.3);opacity:.8"),
                                      (t + 1.7, "transform:scale(11);opacity:0"), (T, "transform:scale(11);opacity:0")])
        rings.append(f'<circle r="1" fill="none" stroke="{NEON}" stroke-width=".12" opacity="0" style="{anim}"/>')
    reach = max(peak["w"], weeks - peak["w"]) + 8
    anim = sheet.add("wave", [(0, "transform:scale(0);opacity:0"), (PULSE, "transform:scale(0);opacity:1"),
                              (PULSE + PULSE_SLOW, f"transform:scale({n(SLOW_R)});opacity:1"),
                              (PULSE + PULSE_LEN, f"transform:scale({reach});opacity:0"),
                              (T, f"transform:scale({reach});opacity:0")])
    rings.append(f'<g opacity="0" style="{anim}"><circle r="1" fill="url(#wave)"/></g>')
    body.append(f'<g clip-path="url(#tiles)"><g transform="{ring_matrix}">{"".join(rings)}</g></g>')

    # Aircraft shadow sits under the towers
    trails, plane, silhouette = aircraft()
    fly = sheet.add("fly", [(0, "transform:translate({}px,{}px)".format(*map(n, off(W_IN, 0))))]
                    + [(t, "transform:translate({}px,{}px)".format(*map(n, off(w, 0)))) for t, w in track[::2]]
                    + [(T, "transform:translate({}px,{}px)".format(*map(n, off(W_OUT, 0))))])
    rest = "transform:translate({}px,{}px);".format(*map(n, off(weeks * 0.42, 0)))
    gx, gy = at(0, 3.5)
    body.append(f'<g style="{rest}{fly}"><polygon transform="translate({n(gx)} {n(gy)})" points="{silhouette}" fill="#000" opacity=".5"/></g>')

    # Towers, back to front
    events = []
    for d in sorted(active, key=lambda d: (d["w"], d["d"])):
        rise = when(d["w"] + 0.5) + 0.045 * d["d"]
        away = math.hypot(d["w"] - peak["w"], d["d"] - peak["d"])
        if away < SLOW_R:
            fall = PULSE + PULSE_SLOW * away / SLOW_R
        else:
            fall = PULSE + PULSE_SLOW + (PULSE_LEN - PULSE_SLOW) * (away - SLOW_R) / (reach - SLOW_R)
        body.append(tower(d, height[d["date"]], sheet, rise, min(fall, T - 0.6)))
        events.append((rise, d["count"]))

    # Links from the busiest day to the runners-up
    live = sheet.add("live", [(0, "opacity:0"), (LOCK + 0.7, "opacity:0"), (LOCK + 1.2, "opacity:1"),
                              (PULSE - 0.2, "opacity:1"), (PULSE + 0.1, "opacity:0"), (T, "opacity:0")])
    hub = at(peak["w"] + 0.5, peak["d"] + 0.5, peak_h)
    links = []
    for i, d in enumerate(sorted(active, key=lambda d: -d["count"])[:7]):
        if d is peak:
            continue
        ex, ey = at(d["w"] + 0.5, d["d"] + 0.5, height[d["date"]])
        mx, my = (hub[0] + ex) / 2, min(hub[1], ey) - 16 - abs(hub[0] - ex) * 0.22
        curve = f"M{n(hub[0])} {n(hub[1])}Q{n(mx)} {n(my)} {n(ex)} {n(ey)}"
        links.append(f'<path d="{curve}" class="link"/><path d="{curve}" class="packet p{i % 3}" pathLength="100"/>'
                     f'<circle cx="{n(ex)}" cy="{n(ey)}" r="1.8" fill="{INK}"/>')
    body.append(f'<g style="{live}">{"".join(links)}</g>')

    # Aircraft, scan curtain and contrails
    belly = off(0, 3.5, ALTITUDE - 3)
    near, far = off(0.5, 7), off(0.5, 0)
    rays = "".join("M{} {}L{} {}".format(*map(n, belly + off(0.5, i + 0.5))) for i in range(7))
    lo, hi = when(-0.3), when(weeks + 0.2)
    beam = sheet.add("beam", [(0, "opacity:0"), (lo - 0.15, "opacity:0"), (lo, "opacity:1"),
                              (hi, "opacity:1"), (hi + 0.12, "opacity:0"), (T, "opacity:0")])
    ax, ay = off(0, 3.5, ALTITUDE)
    body.append(
        f'<g style="{rest}{fly}"><g transform="translate({X0} {Y0})">'
        f'<g style="{beam}"><polygon points="{pts([belly, near, far])}" fill="url(#beam)"/>'
        f'<path class="rays" d="{rays}"/>'
        f'<path d="M{n(near[0])} {n(near[1])}L{n(far[0])} {n(far[1])}" stroke="#eafff0" stroke-width="2.2" stroke-linecap="round"/></g>'
        f'<g class="bob"><g transform="translate({n(ax)} {n(ay)})">{trails}{plane}</g></g></g></g>')

    # Lock-on reticle and callout
    if active:
        lock = sheet.add("lock", [
            (0, "transform:scale(3.4);opacity:0"), (LOCK, "transform:scale(3.4);opacity:0;animation-timing-function:cubic-bezier(.2,.8,.2,1)"),
            (LOCK + 0.55, "transform:scale(1);opacity:1"), (PULSE - 0.1, "transform:scale(1);opacity:1"),
            (PULSE + 0.15, "transform:scale(1.5);opacity:0"), (T, "transform:scale(1.5);opacity:0")])
        call = sheet.add("call", [(0, "opacity:0"), (LOCK + 0.5, "opacity:0"), (LOCK + 0.6, "opacity:1"),
                                  (PULSE - 0.1, "opacity:1"), (PULSE + 0.1, "opacity:0"), (T, "opacity:0")])
        r, c = 13, 5
        marks = "".join(f"M{sx * r} {sy * (r - c)}V{sy * r}H{sx * (r - c)}" for sx in (-1, 1) for sy in (-1, 1))
        side = -1 if hub[0] > W / 2 else 1
        anchor = "end" if side < 0 else "start"
        tx, ty = side * 62, -58
        body.append(
            f'<g transform="translate({n(hub[0])} {n(hub[1])})"><path style="{lock}" d="{marks}" fill="none" stroke="{INK}" stroke-width="1.8"/>'
            f'<g style="{call}"><path d="M{side * 13} -13L{side * 34} {ty + 5}H{tx - side * 4}" fill="none" stroke="{MUTED}"/>'
            f'<text x="{tx}" y="{ty}" text-anchor="{anchor}" font-size="15" font-weight="700" fill="{INK}">{nice(peak["date"])}</text>'
            f'<text x="{tx}" y="{ty + 16}" text-anchor="{anchor}" font-size="12" fill="{MUTED}">{peak["count"]} contributions</text>'
            f'</g><circle class="beacon" r="2.4" cy="-1" fill="{WARN}" style="{call}"/></g>')

    # Running total, equal to the sum of the towers standing at that moment
    frames, running = [(0.0, "0")], 0
    smooth = 4 if len(events) < 90 else 1
    for t, count in sorted(events):
        for i in range(1, smooth + 1):
            stamp = max(frames[-1][0] + 0.004, t + 0.06 * i)
            frames.append((stamp, f"{running + round(count * i / smooth):,}"))
        running += count
    if running != total:
        frames.append((frames[-1][0] + 0.004, f"{total:,}"))
    clear = sheet.add("clear", [(0, "opacity:1"), (PULSE + 1.7, "opacity:1"), (PULSE + 2.1, "opacity:0"),
                                (T - 0.1, "opacity:0"), (T, "opacity:1")])
    body.append(f'<g style="{clear}"><g clip-path="url(#total)"><g transform="translate(830 76)">'
                + strip(frames, 56, f'text-anchor="end" font-size="56" font-weight="700" fill="{NEON}"', sheet, "total")
                + "</g></g></g>")
    body.append(f'<text x="830" y="99" text-anchor="end" font-size="13" fill="{MUTED}">contributions in the last year</text>')

    # Sweep position
    weeks_seen = {}
    for d in days:
        weeks_seen.setdefault(d["w"], d["date"])
    sweep = [(0.0, "standby")] + [(when(w), f"sweeping {nice(first)}, {first[:4]}") for w, first in weeks_seen.items()]
    sweep += [(when(weeks + 0.3), "sweep complete"), (PULSE, "resetting grid")]
    body.append(f'<circle class="nav" cx="32" cy="27.5" r="3.6" fill="{NEON}"/>'
                f'<text x="44" y="32" font-size="13" font-weight="700" fill="{INK}">PHANTOM RECON</text>'
                f'<g clip-path="url(#sweep)"><g transform="translate(164 32)">'
                + strip(sweep, 13, f'font-size="13" fill="{MUTED}"', sheet, "sweep", still=-2) + "</g></g>")

    # Findings
    done = when(weeks + 0.3)
    facts = [("range", f"{nice(days[0]['date'])}, {days[0]['date'][:4]} to {nice(days[-1]['date'])}, {days[-1]['date'][:4]}", 0.5),
             ("active", f"{len(active)} days", done), ("streak", f"{best_streak(days)} days at best", done + 0.35),
             ("peak", f"{peak['count']} on {nice(peak['date'])}", LOCK + 0.6)]
    for i, (label, value, t) in enumerate(facts):
        anim = sheet.add(f"fact{i}", [(0, "opacity:0"), (t, "opacity:0"), (t + 0.08, "opacity:1"),
                                      (PULSE + 1.7, "opacity:1"), (PULSE + 2.1, "opacity:0"), (T, "opacity:0")])
        y = 420 + i * 19
        body.append(f'<g style="{anim}" font-size="13"><text x="28" y="{y}" fill="{NEON}">&gt;</text>'
                    f'<text x="44" y="{y}" fill="{MUTED}">{label}</text><text x="104" y="{y}" fill="{INK}">{escape(value)}</text></g>')

    # Definitions
    a, b = 0.09, 0.91
    left, front, right = off(a, b), off(b, b), off(b, a)
    hole = path([left, front, right, (right[0], -400), (left[0], -400)])
    grads = "".join(
        f'<linearGradient id="{side}{lvl[:2]}" x2="0" y2="1"><stop stop-color="{shade(c, hi)}"/><stop offset="1" stop-color="{shade(c, lo)}"/></linearGradient>'
        for lvl, c in RAMP.items() for side, hi, lo in (("f", 0.66, 0.24), ("r", 0.42, 0.14)))
    tx0, ty0 = off(-1.6, 0)
    tx1, ty1 = off(-15, 0)
    defs = (
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<clipPath id="hole"><path d="{hole}"/></clipPath><clipPath id="tiles"><path d="{ground}"/></clipPath>'
        f'<clipPath id="total"><rect x="560" y="28" width="280" height="54"/></clipPath>'
        f'<clipPath id="sweep"><rect x="160" y="19" width="300" height="18"/></clipPath>{grads}'
        f'<linearGradient id="beam" x2="0" y2="1"><stop stop-color="{NEON}" stop-opacity=".55"/><stop offset="1" stop-color="{NEON}" stop-opacity=".12"/></linearGradient>'
        f'<linearGradient id="trail" gradientUnits="userSpaceOnUse" x1="{n(tx0)}" y1="{n(ty0)}" x2="{n(tx1)}" y2="{n(ty1)}">'
        f'<stop stop-color="#eafff0" stop-opacity=".9"/><stop offset=".15" stop-color="{NEON}" stop-opacity=".55"/><stop offset="1" stop-color="{NEON}" stop-opacity="0"/></linearGradient>'
        f'<radialGradient id="wave"><stop offset=".72" stop-color="{NEON}" stop-opacity="0"/><stop offset=".95" stop-color="{NEON}" stop-opacity=".75"/><stop offset="1" stop-color="#eafff0"/></radialGradient>'
        f'<radialGradient id="glow" cx=".86" cy=".78" r=".6"><stop stop-color="#0f3a1c" stop-opacity=".75"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>')
    css = (
        f"text{{font-family:{MONO}}}.axis{{font-size:12px;fill:{MUTED}}}"
        ".win{fill:none;stroke:#eafff0;stroke-width:1.5;stroke-dasharray:1.8 3.6;opacity:.6}"
        ".star{fill:#9fd8ae;opacity:.5}"
        f".link{{fill:none;stroke:{NEON};stroke-width:.8;opacity:.4}}"
        ".packet{fill:none;stroke:#eafff0;stroke-width:2;stroke-linecap:round;stroke-dasharray:5 95}"
        f".rays{{stroke:{NEON};stroke-width:.7;opacity:.55;fill:none}}"
        "@keyframes tw{0%,100%{opacity:.75}50%{opacity:.25}}@keyframes bl{0%,60%{opacity:1}70%,100%{opacity:.15}}"
        "@keyframes go{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
        "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}"
        ".win,.star{animation:tw 2.8s ease-in-out infinite}.w1,.s1{animation-delay:-.7s}.w2,.s2{animation-delay:-1.4s}.w3{animation-delay:-2.1s}"
        ".nav{animation:bl 1.1s linear infinite}.late{animation-delay:-.55s}.rays{animation:tw .5s linear infinite}"
        ".packet{animation:go 1.5s linear infinite}.p1{animation-delay:-.5s}.p2{animation-delay:-1s}"
        ".bob{animation:bob 2.4s ease-in-out infinite}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    label = (f"{total:,} contributions in the last year across {len(active)} active days. "
             f"Busiest day: {nice(peak['date'])} with {peak['count']}.")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="ti de">'
        f'<title id="ti">Contribution flyover</title><desc id="de">{escape(label)}</desc>'
        f'<style>{css}{"".join(sheet.rules)}</style><defs>{defs}</defs>'
        f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="{BG}"/><rect width="{W}" height="{H}" fill="url(#glow)"/>'
        f'{"".join(body)}</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="#1f3d28"/></svg>\n')


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    svg = build(*load(sys.argv[1]))
    with open(sys.argv[2], "w") as f:
        f.write(svg)
    print(f"{sys.argv[2]}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
