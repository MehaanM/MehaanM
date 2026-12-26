#!/usr/bin/env python3
"""Draw the GitHub contribution calendar as a night recon flyover.

A stealth aircraft sweeps the year from left to right while the camera follows
it in. Every day with contributions rises out of the ground as a tower whose
height is proportional to that day's count. When the sweep is done the busiest
day is locked, and a pulse from it resets the grid for the next pass.

Usage: flyover.py calendar.json output.svg

calendar.json is the raw response of the GraphQL contributionCalendar query
(see .github/workflows/flyover.yml). Standard library only. The output is one
self-contained SVG animated with CSS keyframes, because GitHub strips scripts
from README images.
"""
import json
import math
import sys
from bisect import bisect_right
from datetime import date
from html import escape

# ---- canvas and projection -------------------------------------------------
W, H = 860, 508
X0, Y0 = 94, 224
CELL, TURN, TILT = 15.0, math.radians(25), math.radians(35)
UX, UY = CELL * math.cos(TURN), CELL * math.sin(TURN) * math.sin(TILT)   # one week
VX, VY = -CELL * math.sin(TURN), CELL * math.cos(TURN) * math.sin(TILT)  # one day
UP = CELL * math.cos(TILT)                                               # one cell of height
TOWER_MAX = 134.0
ALTITUDE = 178.0

# ---- timeline, in seconds --------------------------------------------------
T = 20.0
FLY_OUT = 8.4                     # the aircraft has left the frame
W_IN, W_OUT = -9.5, 80.0          # weeks where it starts and ends, off screen
LOCK = 9.0                        # the busiest day is locked
PULSE = 16.0                      # the reset wave starts
PULSE_SLOW, PULSE_LEN = 0.8, 3.3  # it crosses the first SLOW_R cells gently
SLOW_R = 9.0
DAY_LAG = 0.06                    # delay between neighbouring days in a week

# ---- camera ----------------------------------------------------------------
CITY_ZOOM, LOCK_ZOOM = 1.6, 2.0

# ---- palette: one green ramp, darkest to brightest -------------------------
BG, TILE, TILE_EDGE, TILE_SIDE = "#0a0f0a", "#112116", "#24502f", "#0d2c17"
INK, MUTED, NEON, WARN = "#d7ffe0", "#7fa088", "#00ff41", "#ff4d4d"
RAMP = {
    "FIRST_QUARTILE": "#14713a",
    "SECOND_QUARTILE": "#1c9a48",
    "THIRD_QUARTILE": "#2cc957",
    "FOURTH_QUARTILE": "#5dff7f",
}
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"


# ---- small helpers ---------------------------------------------------------
def n(v, places=2):
    s = f"{v:.{places}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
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


def move(x, y):
    return f"transform:translate({n(x)}px,{n(y)}px)"


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease(x):
    x = clamp(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def lerp(a, b, k):
    return a + (b - a) * k


def channels(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def shade(color, k):
    return "#" + "".join(f"{min(255, round(c * k)):02x}" for c in channels(color))


def mix(a, b, k):
    return "#" + "".join(f"{round(lerp(p, q, clamp(k))):02x}" for p, q in zip(channels(a), channels(b)))


def plural(count, noun):
    return f"{count:,} {noun}" + ("" if count == 1 else "s")


def nice(day):
    d = date.fromisoformat(day)
    return f"{d:%b} {d.day}"


class Sheet:
    """Collects keyframes. The story shares one period, so the loop is seamless."""

    def __init__(self):
        self.rules = []

    def rule(self, name, stops):
        # Fully transparent things are hidden too: Safari still paints them otherwise.
        fades = any("opacity:" in css for _, css in stops)

        def full(css):
            gone = css.endswith("opacity:0") or "opacity:0;" in css
            return css + (f";visibility:{'hidden' if gone else 'visible'}" if fades else "")

        body = "".join(f"{n(clamp(t / T) * 100)}%{{{full(css)}}}" for t, css in stops)
        self.rules.append(f"@keyframes {name}{{{body}}}")

    @staticmethod
    def play(name, timing="linear", delay=0.0, period=T):
        return f"animation:{name} {n(period)}s {timing} {n(delay)}s infinite"

    def add(self, name, stops, timing="linear"):
        self.rule(name, stops)
        return self.play(name, timing)

    def show(self, name, start, end, fade_in=0.15, fade_out=0.2, peak=1.0):
        return self.add(name, [
            (0, "opacity:0"), (start, "opacity:0"), (start + fade_in, f"opacity:{n(peak)}"),
            (end, f"opacity:{n(peak)}"), (end + fade_out, "opacity:0"), (T, "opacity:0")])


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


def busy_window(days, weeks, share=0.9):
    """The shortest run of weeks that holds most of the contributions."""
    totals = [0] * weeks
    for day in days:
        totals[day["w"]] += day["count"]
    need, best = share * sum(totals), (0, weeks - 1)
    for a in range(weeks):
        held = 0
        for b in range(a, weeks):
            held += totals[b]
            if held >= need:
                if b - a <= best[1] - best[0]:
                    best = (a, b)
                break
    return best


# ---- motion ----------------------------------------------------------------
class Flight:
    """Where the aircraft is along the year at any moment.

    It hurries over quiet weeks and slows down over busy ones, so the timing
    follows the data instead of being tuned for one particular year. Braking
    and acceleration are limited, so it never stops dead.
    """
    STEP, BRAKE, PUSH = 0.25, 15.0, 36.0

    def __init__(self, weeks, days):
        active = [0] * weeks
        for day in days:
            active[day["w"]] += day["count"] > 0
        self.grid = [W_IN + i * self.STEP for i in range(int((W_OUT - W_IN) / self.STEP) + 1)]

        def limit(w):
            if w > weeks + 1:
                return 5.0
            near = range(max(0, int(w) - 5), min(weeks, int(w) + 6))
            busy = sum(active[i] / 7 * math.exp(-((i + 0.5 - w) / 1.2) ** 2) for i in near)
            return 1 / (1 + 9 * min(1, busy / (1.2 * math.sqrt(math.pi))))

        shape = [limit(w) for w in self.grid]
        slow, fast = 1.0, 500.0
        for _ in range(40):
            top = math.sqrt(slow * fast)
            self._plan([top * s for s in shape])
            if self.clock[-1] > FLY_OUT:
                slow = top
            else:
                fast = top

    def _plan(self, v):
        for i in range(1, len(v)):
            v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * self.PUSH * self.STEP))
        for i in range(len(v) - 2, -1, -1):
            v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * self.BRAKE * self.STEP))
        self.v, self.clock = v, [0.0]
        for a, b in zip(v, v[1:]):
            self.clock.append(self.clock[-1] + 2 * self.STEP / (a + b))

    @staticmethod
    def _read(xs, ys, x):
        i = min(max(bisect_right(xs, x) - 1, 0), len(xs) - 2)
        return lerp(ys[i], ys[i + 1], clamp((x - xs[i]) / (xs[i + 1] - xs[i])))

    def when(self, w):
        return self._read(self.grid, self.clock, w)

    def week(self, t):
        return self._read(self.clock, self.grid, t)

    def speed(self, t):
        return self._read(self.clock, self.v, t)


class Camera:
    """A few poses joined by eased moves.

    A pose is (zoom, x, y), where x and y are the point of the scene that sits
    in the middle of the frame.
    """
    WIDE = (1.0, W / 2, H / 2)

    def __init__(self):
        self.moves = []

    @staticmethod
    def aim(zoom, scene, screen):
        """The pose that puts a point of the scene at a point of the frame."""
        return zoom, scene[0] + (W / 2 - screen[0]) / zoom, scene[1] + (H / 2 - screen[1]) / zoom

    def go(self, start, end, pose, step=0.08):
        self.moves.append((start, end, pose, step))

    def pose(self, t):
        z, x, y = self.WIDE
        for start, end, (z1, x1, y1), _ in self.moves:
            if t <= start:
                break
            k = ease((t - start) / (end - start))
            zk = z * (z1 / z) ** k
            # Panning in step with the zoom keeps every point on a straight line.
            g = k if abs(z1 - z) < 1e-6 else (1 / z - 1 / zk) / (1 / z - 1 / z1)
            z, x, y = zk, lerp(x, x1, g), lerp(y, y1, g)
        return z, x, y

    def css(self, t):
        z, x, y = self.pose(t)
        since = t - PULSE
        jolt = 5 * math.exp(-8 * since) if 0 <= since < 0.6 else 0
        return (f"transform:translate({n(W / 2 - z * x + jolt * math.sin(since * 61))}px,"
                f"{n(H / 2 - z * y + jolt * math.cos(since * 47))}px) scale({n(z, 4)})")

    def stops(self):
        times = {0.0, T}
        for start, end, _, step in self.moves:
            count = max(2, math.ceil((end - start) / step))
            times.update(start + (end - start) * i / count for i in range(count + 1))
        times.update(PULSE + 0.03 * i for i in range(20))
        return [(t, self.css(t)) for t in sorted(times) if t <= T]


def attitude(roll, pitch, scale):
    """The 2D matrix that shows a flat craft banked and pitched, in degrees."""
    r, p = math.radians(roll), math.radians(pitch)
    u = (UX * math.cos(p), UY * math.cos(p) - UP * math.sin(p))
    v = (VX * math.cos(r), VY * math.cos(r) - UP * math.sin(r))
    det = UX * VY - VX * UY
    a, c = (u[0] * VY - v[0] * UY) / det, (v[0] * UX - u[0] * VX) / det
    b, d = (u[1] * VY - v[1] * UY) / det, (v[1] * UX - u[1] * VX) / det
    return a * scale, b * scale, c * scale, d * scale


# ---- pieces ----------------------------------------------------------------
def tile(w, d, base=at, inset=0.09):
    a, b = inset, 1 - inset
    return [base(w + a, d + a), base(w + b, d + a), base(w + b, d + b), base(w + a, d + b)]


def raised(p, z):
    return p[0], p[1] - z


def corners(a=0.09, b=0.91):
    return off(a, a), off(b, a), off(b, b), off(a, b)  # back, right, front, left


def tower(day, height, rank, sheet, rise, fall):
    """A box that emerges from the ground through a clip shaped like its hole."""
    sink = 18
    back, right, front, left = corners()
    x, y = at(day["w"], day["d"])
    key, lvl, top = f"t{day['w']}_{day['d']}", day["level"][:2], RAMP[day["level"]]
    mast = 15 - rank * 3 if rank < 3 else 0  # the three busiest days carry one
    down = f"transform:translateY({n(height + mast + 16)}px)"
    anim = sheet.add(key, [
        (0, down), (rise, down + ";animation-timing-function:cubic-bezier(.2,.9,.3,1)"),
        (rise + 0.36, f"transform:translateY({n(-min(7, height * 0.09))}px)"),
        (rise + 0.56, "transform:translateY(0)"),
        (fall, "transform:translateY(0);animation-timing-function:cubic-bezier(.6,0,.9,.4)"),
        (fall + 0.42, down), (T, down)])
    out = [f'<g transform="translate({n(x)} {n(y)})" clip-path="url(#hole)"><g style="{anim}">']
    if mast:
        mx, my = (back[0] + front[0]) / 2, (back[1] + front[1]) / 2 - height
        out.append(f'<path d="M{n(mx)} {n(my)}v-{mast}" stroke="{INK}" stroke-width=".9"/>')
    out.append(f'<path fill="url(#f{lvl})" d="{path([raised(left, height), raised(front, height), raised(front, -sink), raised(left, -sink)])}"/>')
    out.append(f'<path fill="url(#r{lvl})" d="{path([raised(front, height), raised(right, height), raised(right, -sink), raised(front, -sink)])}"/>')
    if height > 16:  # windows, drawn as dashed columns so each floor lines up
        def column(p, q, k):
            px, py = lerp(p[0], q[0], k), lerp(p[1], q[1], k)
            return f"M{n(px)} {n(py - height + 5)}V{n(py - 3)}"
        seed = day["w"] * 3 + day["d"] * 5
        faces = [(left, front, 0.27), (left, front, 0.73), (front, right, 0.5)]
        if height > 40:
            faces.insert(1, (left, front, 0.5))
        for i, (p, q, k) in enumerate(faces):
            out.append(f'<path class="win w{(seed + i * 3) % 4}{" tw" + str(seed % 4) if i == seed % 3 else ""}" d="{column(p, q, k)}"/>')
    out.append(f'<path d="M{n(front[0])} {n(front[1] - height)}V{n(front[1] + sink)}" stroke="{shade(top, 1.2)}" stroke-width=".7" stroke-opacity=".55"/>')
    out.append(f'<path fill="{top}" stroke="{shade(top, 1.35)}" stroke-width=".6" '
               f'd="{path([raised(p, height) for p in (back, right, front, left)])}"/>')
    if height > 24:
        inner = [raised(p, height) for p in corners(0.28, 0.72)]
        out.append(f'<path fill="{shade(top, 0.62)}" d="{path(inner)}"/>')
    out.append("</g></g>")
    return "".join(out)


def ghost(day, height):
    """The wireframe the scanner projects just before a tower fills it in."""
    x, y = at(day["w"], day["d"])
    back, right, front, left = [(x + p[0], y + p[1]) for p in corners()]
    roof = path([raised(p, height) for p in (back, right, front, left)])
    posts = "".join(f"M{n(px)} {n(py - height)}V{n(py)}" for px, py in (left, front, right))
    foot = "M" + "L".join(f"{n(px)} {n(py)}" for px, py in (left, front, right))
    return roof + posts + foot


LIGHT = (0.30, -0.62, 0.72)


def facet(points, dark="#0b1a10", lit="#4fa56c"):
    """A flat shaded polygon. Points are (forward, sideways, height in pixels)."""
    p, q, r = [(f, s, h / UP) for f, s, h in points[:3]]
    a, b = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]
    cross = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    size = math.sqrt(sum(c * c for c in cross)) or 1
    facing = sum(c * l for c, l in zip(cross, LIGHT)) / size * (1 if cross[2] >= 0 else -1)
    return f'<polygon points="{pts([off(*v) for v in points])}" fill="{mix(dark, lit, (facing - 0.25) / 0.75)}"/>'


def aircraft():
    """A flying wing, modelled in week and day units and projected like the grid."""
    outline = [(3.6, 0), (-1.45, 4.95), (-2.15, 4.65), (-0.85, 2.95), (-2.05, 1.55), (-1.35, 0.8), (-2.35, 0)]
    pod = 1.75  # engines sit this far from the centre line
    parts = []

    def both(points, side):
        return [(f, s * side, h) for f, s, h in points]

    def body(side):
        ridge = [(3.1, 0, 1), (1.9, 0, 6.8), (0.6, 0, 9.4), (-1.2, 0, 6.2), (-2.05, 0, 1.4)]
        rib = [(1.7, 0.62, 3.4), (0.4, 0.95, 3.8), (-1.2, 0.7, 2.6)]
        root = [(2.2, 0.75, 0), (0.5, 1.35, 0), (-1.3, 0.95, 0)]
        shapes = [[ridge[0], rib[0], root[0]], [rib[0], rib[1], root[1], root[0]], [rib[1], rib[2], root[2], root[1]],
                  [rib[2], ridge[4], root[2]], [ridge[0], ridge[1], rib[0]], [ridge[1], ridge[2], rib[1], rib[0]],
                  [ridge[2], ridge[3], rib[2], rib[1]], [ridge[3], ridge[4], rib[2]]]
        return "".join(facet(both(s, side)) for s in shapes)

    def engine(side):
        lip, crest, tail, end = (1.35, pod, 0), (0.75, pod, 4), (-1.0, pod, 3), (-1.6, pod, 0.8)
        out = []
        for edge in (-side, side):  # far flank first
            k = pod + 0.42 * edge * side
            near, back = (0.9, k, 0), (-1.35, k, 0)
            out += [facet(both(s, side)) for s in ([lip, crest, near], [near, crest, tail, back], [back, tail, end])]
        mouth = both([(1.35, pod, 0.3), (0.98, pod - 0.3, 1), (0.8, pod, 3.4), (0.98, pod + 0.3, 1)], side)
        glow = both([(-1.35, pod - 0.24, 1), (-1.35, pod + 0.24, 1), (-1.75, pod + 0.16, 0.4), (-1.75, pod - 0.16, 0.4)], side)
        out.append(f'<polygon points="{pts([off(*p) for p in mouth])}" fill="#050a06"/>')
        out.append(f'<polygon points="{pts([off(*p) for p in glow])}" fill="#eafff0"/>')
        return "".join(out)

    for side, dark, lit in ((-1, "#12301c", "#2f7347"), (1, "#0a190f", "#1f4d30")):
        parts.append(facet([(f, s * side, 0) for f, s in outline], dark, lit))
    seams = []
    for side in (-1, 1):
        for a, b in (((0.59, 2.95), (-0.85, 2.95)), ((-0.48, 4.0), (-1.65, 4.0)), ((2.4, 0.7), (-1.55, 4.55)),
                     ((-0.55, 2.8), (-1.75, 4.45)), ((-1.65, 1.62), (-0.55, 2.8))):
            seams.append("M{} {}L{} {}".format(*map(n, off(a[0], a[1] * side) + off(b[0], b[1] * side))))
    parts.append(f'<path d="{"".join(seams)}" stroke="#57b477" stroke-width=".45" stroke-opacity=".5" fill="none"/>')
    parts += [engine(-1), body(-1), body(1), engine(1)]
    for side, tone in ((-1, NEON), (1, "#00b830")):
        glass = both([(2.5, 0, 3.9), (1.95, 0, 6.6), (1.55, 0.5, 4.7), (1.98, 0.5, 2.9)], side)
        parts.append(f'<polygon points="{pts([off(*p) for p in glass])}" fill="{tone}"/>')
    port, star = [off(f, s) for f, s in outline], [off(f, -s) for f, s in outline]
    for edge in (port[1:], star[1:]):
        parts.append(f'<polyline points="{pts(edge)}" fill="none" stroke="#3f9a5d" stroke-width=".7"/>')
    parts.append(f'<polyline points="{pts([port[1], port[0], star[1]])}" fill="none" stroke="{NEON}" '
                 'stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round"/>')
    for (x, y), color, cls in ((port[1], WARN, "nav"), (star[1], "#ffffff", "nav late")):
        parts.append(f'<circle class="{cls}" cx="{n(x)}" cy="{n(y)}" r="4.6" fill="{color}" fill-opacity=".25"/>'
                     f'<circle class="{cls}" cx="{n(x)}" cy="{n(y)}" r="1.7" fill="{color}"/>')

    # Drawn from the exhaust line, so the trails can stretch with speed.
    trails, flames = [], []
    for side in (-pod, pod):
        trails.append(f'<polygon points="{pts([off(0, side - 0.2), off(0, side + 0.2), off(-13, side)])}" fill="url(#trail)"/>')
        flames.append(f'<polygon points="{pts([off(0, side - 0.24), off(0, side + 0.24), off(-4.2, side)])}" fill="url(#flame)"/>')
    silhouette = pts(port + star[::-1])
    return "".join(trails), "".join(flames), "".join(parts), silhouette


def strip(frames, size, attrs, sheet, name, still=-1):
    """A film strip of text values stepped behind a one-line window.

    still picks the frame shown when animation is turned off.
    """
    line = size * 1.5
    anim = sheet.add(name, [(t, f"transform:translateY({n(-i * line)}px)") for i, (t, _) in enumerate(frames)]
                     + [(T, f"transform:translateY({n(-(len(frames) - 1) * line)}px)")], "step-end")
    rows = "".join(f'<text y="{n(i * line)}" {attrs}>{escape(text)}</text>' for i, (_, text) in enumerate(frames))
    return f'<g style="transform:translateY({n(-(len(frames) + still) * line)}px);{anim}">{rows}</g>'


def reels(frames, final, size, x, sheet):
    """The counter as one reel per digit, so only a few glyphs are ever drawn."""
    line, pitch, out = size * 1.5, size * 0.6, []
    for place in range(max(len(text) for _, text in frames)):
        seen = [(t, text[-1 - place] if place < len(text) else "") for t, text in frames]
        glyphs = sorted({glyph for _, glyph in seen})
        row = {glyph: move(0, -i * line) for i, glyph in enumerate(glyphs)}
        stops = [stop for i, stop in enumerate(seen) if i == 0 or stop[1] != seen[i - 1][1]]
        anim = sheet.add(f"reel{place}", [(t, row[glyph]) for t, glyph in stops] + [(T, row[stops[-1][1]])], "step-end")
        column = "".join(f'<text y="{n(i * line)}">{glyph}</text>' for i, glyph in enumerate(glyphs) if glyph)
        out.append(f'<g transform="translate({n(x - (place + 0.5) * pitch)} 0)"><g style="{row[seen[final][1]]};{anim}">{column}</g></g>')
    return f'<g text-anchor="middle" font-size="{size}" font-weight="700" fill="{NEON}">{"".join(out)}</g>'


def tally(events, total):
    """Text frames for the counter: the sum of the towers standing right then."""
    whole = sum(count for _, _, count in events)
    frames, final = [(0.0, "0")], 0
    for i in range(int(T / 0.05)):
        t = i * 0.05
        value = sum(count * (clamp((t - rise) / 0.3) - clamp((t - fall) / 0.3)) for rise, fall, count in events)
        text = f"{round(value * total / whole):,}" if whole else "0"
        if text != frames[-1][1]:
            frames.append((t, text))
        if whole and value >= whole - 1e-6:
            final = len(frames) - 1
    return frames, final


# ---- assembly --------------------------------------------------------------
def build(total, weeks, days):
    sheet, camera, plan = Sheet(), Camera(), Flight(weeks, days)
    when = plan.when
    active = [d for d in days if d["count"]]
    ranked = sorted(active, key=lambda d: (-d["count"], d["date"]))
    rank = {d["date"]: i for i, d in enumerate(ranked)}
    peak = ranked[0] if ranked else days[-1]
    height = {d["date"]: 3 + (TOWER_MAX - 3) * d["count"] / peak["count"] for d in active}
    top_of = {d["date"]: at(d["w"] + 0.5, d["d"] + 0.5, height[d["date"]]) for d in active}
    hub = top_of.get(peak["date"], at(peak["w"] + 0.5, peak["d"] + 0.5))
    reach = max(peak["w"], weeks - peak["w"]) + 8
    sky, scene, hud = [], [], []

    def arrival(cells):
        """When the reset wave has travelled this many cells."""
        if cells < SLOW_R:
            return PULSE + PULSE_SLOW * cells / SLOW_R
        return PULSE + PULSE_SLOW + (PULSE_LEN - PULSE_SLOW) * (cells - SLOW_R) / (reach - SLOW_R)

    # Camera: in with the aircraft, closer for the lock, back out for the reset
    first, last = busy_window(days, weeks)
    middle = (first + last + 1) / 2
    if active:
        span = at(last + 2, 0)[0] - at(first - 2.5, 7)[0]
        zoom = clamp(560 / span, 1, CITY_ZOOM)
        if zoom > 1.1:
            ground = at(middle, 3.5)
            k = (zoom - 1) / (CITY_ZOOM - 1)
            goal = lerp(ground[0], 370 + 150 * middle / weeks, k), lerp(ground[1], 420, k)
            arrive = when(first - 1)
            start = max(0.1, arrive - 3.4)
            camera.go(start, max(arrive + 0.3, start + 1.4), Camera.aim(zoom, ground, goal))
            if weeks - last > 8:
                leave = when(last + 1.5)
                camera.go(leave, leave + 1.8, Camera.WIDE)
        goal = 330 + 170 * peak["w"] / weeks, 116
        camera.go(LOCK - 1.2, LOCK + 0.5, Camera.aim(LOCK_ZOOM, hub, goal))
        camera.go(LOCK + 0.5, PULSE - 0.3, Camera.aim(LOCK_ZOOM * 1.05, hub, goal), step=0.5)
        camera.go(PULSE - 0.05, PULSE + 1.5, Camera.WIDE)

    # Sky, fixed behind everything. Dots are zero-length strokes with round caps.
    seed, stars = 7, [""] * 6
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        sx = seed % W
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        sy = 10 + (seed % 1000 / 1000) ** 1.5 * 190
        behind_text = (sx > 600 and sy < 146) or (sx < 470 and sy < 48)
        if not behind_text:
            stars[seed % 6] += f"M{sx} {n(sy)}h0"
    sky += [f'<path class="star s{i % 3}" d="{d}" stroke-width="{1.1 + (i // 3) * 0.9:.1f}"/>' for i, d in enumerate(stars)]

    # Floor grid around the calendar, in bands that fade into the dark
    fx, fy = at(lerp(weeks / 2, middle, 0.45), 3.5)
    bands = [""] * 6
    lines = [[(w, d) for w in range(-34, 90)] for d in range(-28, 39, 3) if not 0 < d < 7]
    lines += [[(w, d) for d in range(-28, 39)] for w in range(-33, 88, 4)]
    for line in lines:
        band, begin, end = None, None, None
        for cell in line + [None]:
            here = at(*cell) if cell else None
            far = math.hypot((here[0] - fx) / 470, (here[1] - fy) / 215) if cell else 9
            now = int(far * len(bands)) if far < 1 else None
            if now != band or not cell:
                if band is not None:
                    stop = here if cell else end
                    bands[band] += f"M{n(begin[0], 1)} {n(begin[1], 1)}L{n(stop[0], 1)} {n(stop[1], 1)}"
                band, begin = now, here
            end = here
    scene += [f'<path d="{d}" stroke="{mix("#235834", BG, i / len(bands))}" stroke-opacity=".62" stroke-width=".6" fill="none"/>'
              for i, d in enumerate(bands) if d]

    # Calendar tiles. A swell rolls through them behind the scanner and the wave.
    for name, crest in (("lift", 7), ("nudge", 2)):
        sheet.rule(name, [(0, "transform:translateY(0);animation-timing-function:ease-in-out"),
                          (0.24, f"transform:translateY(-{crest}px);animation-timing-function:ease-in-out"),
                          (0.7, f"transform:translateY({crest / 6:.1f}px);animation-timing-function:ease-in-out"),
                          (0.95, "transform:translateY(0)"), (T, "transform:translateY(0)")])
    sheet.rule("flash", [(0, "fill-opacity:.52"), (0.35, "fill-opacity:.18"), (1.5, "fill-opacity:0"), (T - 0.08, "fill-opacity:0"), (T, "fill-opacity:.52")])
    shapes, by_week = {}, [[d["d"] for d in days if d["w"] == w] for w in range(weeks)]
    lively = {d["w"] for d in active}
    for w, present in enumerate(by_week):
        ref = shapes.setdefault(tuple(present), f"c{len(shapes)}")
        x, y = at(w, 0)
        beam_at, wave_at = when(w + 0.5) - T, arrival(abs(w - peak["w"])) - T
        scene.append(
            f'<g transform="translate({n(x)} {n(y)})"><g style="{sheet.play("nudge" if w in lively else "lift", delay=beam_at)}">'
            f'<g style="{sheet.play("lift", delay=wave_at)}"><use href="#{ref}" y="2.6" fill="{TILE_SIDE}"/>'
            f'<use href="#{ref}" class="tile"/><use href="#{ref}" class="hot" style="{sheet.play("flash", delay=beam_at)}"/></g></g></g>')

    # Axis labels, lying flat on the ground. Months light up as they are scanned.
    flat = f"{n(UX / CELL)} {n(UY / CELL)} {n(VX / CELL * 1.25)} {n(VY / CELL * 1.25)}"
    sheet.rule("month", [(0, f"fill:{INK}"), (0.5, f"fill:{INK}"), (2, f"fill:{MUTED}"), (T - 0.15, f"fill:{MUTED}"), (T, f"fill:{INK}")])
    starts = {}
    for d in days:
        starts.setdefault(d["date"][:7], d["w"])
    marks = [(w, month) for month, w in starts.items() if w <= weeks - 2]
    if len(marks) > 1 and marks[1][0] - marks[0][0] < 3:
        marks.pop(0)
    for w, month in marks:
        x, y = at(w + 0.1, 8.5)
        scene.append(f'<text class="axis" style="{sheet.play("month", delay=when(w + 1) - T)}" transform="matrix({flat} {n(x)} {n(y)})">'
                     f'{date.fromisoformat(month + "-01"):%b}</text>')
    for d, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        x, y = at(-0.45, d + 0.85)
        scene.append(f'<text class="axis" text-anchor="end" transform="matrix({flat} {n(x)} {n(y)})">{name}</text>')

    # City light and street traffic, only while there is a city
    swept = when(weeks + 0.3)
    if active:
        x, y = at(middle, 3.5)
        lights_on = when(min(d["w"] for d in active) + 1)
        glow = sheet.show("glow", lights_on, PULSE + 0.2, max(0.6, when(last + 1) - lights_on), 0.5)
        scene.append(f'<ellipse opacity="0" style="{glow}" rx="{n((last - first) / 2 + 7)}" ry="9" fill="url(#city)" '
                     f'transform="matrix({n(UX)} {n(UY)} {n(VX)} {n(VY)} {n(x)} {n(y)})"/>')
        a, b = max(0, first - 3), min(weeks, last + 1)
        roads = "".join(f'<path class="car c{i % 4}" d="M{n(p[0])} {n(p[1])}L{n(q[0])} {n(q[1])}"/>' for i, (p, q) in enumerate(
            [(at(a, d), at(b, d)) for d in range(8)] + [(at(w, 7), at(w, 0)) for w in range(a, b + 1)]))
        traffic = sheet.show("traffic", swept, PULSE, 0.8, 0.3)
        scene.append(f'<g opacity="0" style="{traffic}">{roads}</g>')

    # Rings on the ground, visible only through the tiles they cross
    px, py = at(peak["w"] + 0.5, peak["d"] + 0.5)
    rings = []
    for i, t in enumerate((LOCK + 0.1, LOCK + 2.3, LOCK + 4.5)):
        anim = sheet.add(f"ping{i}", [(0, "transform:scale(0);opacity:0"), (t, "transform:scale(.3);opacity:.8"),
                                      (t + 1.9, "transform:scale(12);opacity:0"), (T, "transform:scale(12);opacity:0")])
        rings.append(f'<circle r="1" fill="none" stroke="{NEON}" stroke-width=".1" opacity="0" style="{anim}"/>')
    anim = sheet.add("wave", [(0, "transform:scale(0);opacity:0"), (PULSE - 0.01, "transform:scale(0);opacity:0"), (PULSE, "transform:scale(0);opacity:1"),
                              (PULSE + PULSE_SLOW, f"transform:scale({n(SLOW_R)});opacity:1"),
                              (PULSE + PULSE_LEN * 0.8, f"transform:scale({n(SLOW_R + (reach - SLOW_R) * (PULSE_LEN * 0.8 - PULSE_SLOW) / (PULSE_LEN - PULSE_SLOW))});opacity:.8"),
                              (PULSE + PULSE_LEN, f"transform:scale({reach});opacity:0"), (T, f"transform:scale({reach});opacity:0")])
    rings.append(f'<circle r="1" fill="url(#wave)" opacity="0" style="{anim}"/>')
    scene.append(f'<g clip-path="url(#tiles)"><g transform="matrix({n(UX)} {n(UY)} {n(VX)} {n(VY)} {n(px)} {n(py)})">{"".join(rings)}</g></g>')

    # The aircraft: ground track, height, bank and pitch
    trails, flames, plane, silhouette = aircraft()
    leave = when(weeks + 0.6)
    ticks = [FLY_OUT * i / 100 for i in range(101)]
    track, body, wake = [], [], []
    for t in ticks:
        w = plan.week(t)
        entry, exit_ = 1 - ease(t / 1.5), clamp((t - leave) / max(0.5, FLY_OUT - leave))
        braking = (plan.speed(t - 0.15) - plan.speed(t + 0.15)) / 0.3
        roll = -30 * entry + 3.5 * math.sin(t * 2.6) * (1 - ease(exit_ * 3)) - 40 * ease(exit_ * 1.3)
        pitch = 8 * ease(braking / Flight.BRAKE) * (1 - exit_) + 20 * ease(exit_ * 1.5)
        a, b, c, d = attitude(roll, pitch, 1 + 0.3 * entry + 0.35 * ease(exit_))
        rise = 2 * math.sin(t * 3.3) - 8 * entry + 150 * exit_ ** 1.8
        x, y = off(w, 0)
        track.append((t, move(x, y)))
        body.append((t, f"transform:matrix({n(a, 4)},{n(b, 4)},{n(c, 4)},{n(d, 4)},{n(x)},{n(y - rise)})"))
        k = clamp(plan.speed(t) / 11, 0.5, 2.4)
        det = UX * VY - VX * UY
        wake.append((t, "transform:matrix({},{},{},{},0,0)".format(*(n(v, 4) for v in (
            (k * UX * VY - VX * UY) / det, (k * UY * VY - VY * UY) / det,
            (VX * UX - k * UX * VX) / det, (VY * UX - k * UY * VX) / det))) + f";opacity:{n(1 - ease((exit_ - 0.35) / 0.65))}"))
    parked = move(*off(weeks * 0.42, 0)) + ";"
    fly = parked + sheet.add("fly", track + [(T, track[-1][1])])
    jet = parked + sheet.add("jet", body + [(T, body[-1][1])])
    wake = sheet.add("wake", wake[::2] + [(T, wake[-1][1])])
    gx, gy = at(0, 3.5)
    shadow = sheet.add("shadow", [(0, "opacity:.5"), (leave, "opacity:.5"), (leave + 0.5, "opacity:0"), (T, "opacity:0")])
    scene.append(f'<g style="{fly}"><polygon transform="translate({n(gx)} {n(gy)})" points="{silhouette}" fill="#000" opacity=".5" style="{shadow}"/></g>')

    # Towers, back to front
    events, frames_of = [], {}
    for d in sorted(active, key=lambda d: (d["w"], d["d"])):
        rise = when(d["w"] + 0.5) + DAY_LAG * d["d"]
        fall = arrival(math.hypot(d["w"] - peak["w"], d["d"] - peak["d"]))
        scene.append(tower(d, height[d["date"]], rank[d["date"]], sheet, rise, min(fall, T - 0.6)))
        events.append((rise, fall, d["count"]))
        frames_of.setdefault(d["w"], []).append(ghost(d, height[d["date"]]))
    for w, frames in frames_of.items():
        t = when(w + 0.5)
        scene.append(f'<path class="ghost" d="{"".join(frames)}" opacity="0" style="{sheet.show(f"h{w}", t - 0.24, t + 0.35, 0.1, 0.5, 0.9)}"/>')

    # The biggest days call out their count as they rise, over the aircraft
    counts, taken = [], []
    for i, d in enumerate(d for d in ranked[:12] if d["count"] > 0.35 * peak["count"]):
        x, y = top_of[d["date"]]
        x += 3.4 * (3 - d["d"])
        if any(abs(x - px) < 17 and abs(y - py) < 13 for px, py in taken):
            continue  # a bigger day already speaks here
        taken.append((x, y))
        t = when(d["w"] + 0.5) + DAY_LAG * d["d"] + 0.3
        anim = sheet.add(f"pop{i}", [(0, "transform:translateY(5px);opacity:0"), (t, "transform:translateY(5px);opacity:0"),
                                     (t + 0.15, "transform:translateY(-2px);opacity:1"), (t + 0.8, "transform:translateY(-9px);opacity:1"),
                                     (t + 1.15, "transform:translateY(-15px);opacity:0"), (T, "transform:translateY(-15px);opacity:0")])
        counts.append(f'<g transform="translate({n(x)} {n(y - 6)})"><text class="halo" text-anchor="middle" font-size="{n(9.5 if i else 12)}" '
                     f'font-weight="700" fill="{INK}" opacity="0" style="{anim}">+{d["count"]}</text></g>')

    # Searchlights and links between the biggest days
    if active:
        towers = sorted(ranked[:9], key=lambda d: top_of[d["date"]][0])
        beams = []
        for i, d in enumerate({towers[0]["date"]: towers[0], towers[-1]["date"]: towers[-1]}.values()):
            x, y = top_of[d["date"]]
            beams.append(f'<g transform="translate({n(x)} {n(y)})"><g class="lamp l{i}"><path d="M-.9 0L-17 -190H17L.9 0Z" fill="url(#lamp)"/></g></g>')
        scene.append(f'<g opacity="0" style="{sheet.show("lamps", LOCK - 0.4, PULSE - 0.2, 0.8, 0.4)}">{"".join(beams)}</g>')
        links = []
        clear = [d for d in ranked[1:14] if abs(top_of[d["date"]][0] - hub[0]) > 17]
        for i, d in enumerate(clear[:5]):
            ex, ey = top_of[d["date"]]
            mx, my = (hub[0] + ex) / 2, min(hub[1], ey) - 14 - abs(hub[0] - ex) * 0.2
            curve = f"M{n(hub[0])} {n(hub[1])}Q{n(mx)} {n(my)} {n(ex)} {n(ey)}"
            links.append(f'<path d="{curve}" class="link"/><path d="{curve}" class="packet p{i % 3}" pathLength="100"/>'
                         f'<circle cx="{n(ex)}" cy="{n(ey)}" r="1.5" fill="{INK}"/>')
        scene.append(f'<g style="{sheet.show("live", LOCK + 0.5, PULSE - 0.3, 0.5, 0.3)}">{"".join(links)}</g>')

    # Scan curtain, then the aircraft over it
    belly = off(0, 3.5, ALTITUDE - 2)
    near, far = off(0.5, 7), off(0.5, 0)
    rays = "".join("M{} {}L{} {}".format(*map(n, belly + off(0.5, i + 0.5))) for i in range(7))
    spill = pts([off(-1.1, 0), off(1.6, 0), off(1.6, 7), off(-1.1, 7)])
    ax, ay = off(0, 3.5, ALTITUDE)
    beam = sheet.show("beam", when(-0.3) - 0.12, when(weeks + 0.2), 0.12, 0.12)
    scene.append(
        f'<g style="{fly}"><g transform="translate({X0} {Y0})"><g style="{beam}">'
        f'<polygon points="{spill}" fill="{NEON}" fill-opacity=".13"/><polygon points="{pts([belly, near, far])}" fill="url(#beam)"/>'
        f'<path class="rays" d="{rays}"/>'
        f'<path d="M{n(near[0])} {n(near[1])}L{n(far[0])} {n(far[1])}" stroke="{NEON}" stroke-width="5" stroke-linecap="round" stroke-opacity=".35"/>'
        f'<path d="M{n(near[0])} {n(near[1])}L{n(far[0])} {n(far[1])}" stroke="#eafff0" stroke-width="1.8" stroke-linecap="round"/></g></g></g>')
    bx, by = at(plan.week(leave + 0.18), 3.5, ALTITUDE + 6)
    boom = sheet.add("boom", [(0, "transform:scale(0);opacity:0"), (leave + 0.17, "transform:scale(0);opacity:0"), (leave + 0.18, "transform:scale(1.2);opacity:.9"),
                              (leave + 0.85, "transform:scale(8);opacity:0"), (T, "transform:scale(8);opacity:0")])
    scene.append(f'<g transform="matrix({n(VX)} {n(VY)} 0 {n(-UP)} {n(bx)} {n(by)})"><circle r="1" fill="none" stroke="#9dffb4" stroke-width=".07" opacity="0" style="{boom}"/></g>')
    ex, ey = off(-1.6, 0)
    burn = sheet.show("burn", leave, FLY_OUT, 0.12, 0.01)
    aloft = sheet.add("aloft", [(0, "visibility:visible"), (FLY_OUT, "visibility:visible"), (FLY_OUT + 0.01, "visibility:hidden"), (T - 0.01, "visibility:hidden"), (T, "visibility:visible")])
    scene.append(f'<g transform="translate({n(X0 + ax)} {n(Y0 + ay)})" style="{aloft}"><g style="{jet}"><g transform="translate({n(ex)} {n(ey)})">'
                 f'<g style="{wake}">{trails}</g><g opacity="0" style="{burn}"><g class="flame">{flames}</g></g></g>{plane}</g></g>')
    scene += counts

    # Lock: the reticle ranks the top days, third to first, then holds on the winner
    if active:
        stops, t = [], LOCK - 0.85
        for d in ranked[:3][::-1]:
            x, y = top_of[d["date"]]
            here, final = f"transform:translate({n(x)}px,{n(y)}px)", d is peak
            if not stops:
                stops += [(0, f"{here} scale(2.6);opacity:0"), (t, f"{here} scale(2.6);opacity:0")]
            t += 0.17
            stops.append((t, f"{here} scale({1.7 if final else 1.15});opacity:1"))
            t += 0.14
            stops.append((t, f"{here} scale({1 if final else 1.15});opacity:1"))
        x, y = hub
        here = f"transform:translate({n(x)}px,{n(y)}px)"
        stops += [(t + 0.08, f"{here} scale(1);opacity:.2"), (t + 0.16, f"{here} scale(1);opacity:1"), (PULSE - 0.35, f"{here} scale(1);opacity:1"),
                  (PULSE, f"{here} scale(.35);opacity:1"), (PULSE + 0.15, f"{here} scale(2.4);opacity:0"), (T, f"{here} scale(2.4);opacity:0")]
        r, c = 11, 4.5
        marks = "".join(f"M{n(sx * r)} {n(sy * (r - c))}V{n(sy * r)}H{n(sx * (r - c))}" for sx in (-1, 1) for sy in (-1, 1))
        scene.append(f'<path style="{here};{sheet.add("lock", stops)}" d="{marks}" fill="none" stroke="{INK}" stroke-width="1.2"/>')
        call = sheet.show("call", LOCK + 0.15, PULSE - 0.3, 0.1)
        side = -1 if peak["w"] > weeks * 0.4 else 1
        anchor = "end" if side < 0 else "start"
        tx, ty = side * 46, 6
        scene.append(
            f'<g transform="translate({n(x)} {n(y)})"><g style="{call}"><path d="M{side * 13} 0H{side * 42}" stroke="{MUTED}" stroke-width=".7"/>'
            f'<text class="halo" x="{tx}" y="{ty - 3}" text-anchor="{anchor}" font-size="13" font-weight="700" fill="{INK}">{nice(peak["date"])}</text>'
            f'<text class="halo" x="{tx}" y="{ty + 7.5}" text-anchor="{anchor}" font-size="8" fill="{MUTED}">{plural(peak["count"], "contribution")}</text></g>'
            f'<g style="{sheet.show("mast", when(peak["w"] + 0.5) + 0.8, PULSE - 0.05, 0.1, 0.05)}"><circle class="nav" r="4.5" cy="-15" fill="{WARN}" fill-opacity=".3"/>'
            f'<circle class="nav" r="1.7" cy="-15" fill="{WARN}"/></g></g>')
        uplink = sheet.add("uplink", [(0, "transform:scaleX(0);opacity:0"), (PULSE - 0.45, "transform:scaleX(0);opacity:0"), (PULSE - 0.3, "transform:scaleX(.35);opacity:.8"),
                                      (PULSE - 0.05, "transform:scaleX(.5);opacity:1"), (PULSE + 0.06, "transform:scaleX(2.6);opacity:1"),
                                      (PULSE + 0.28, "transform:scaleX(0);opacity:0"), (T, "transform:scaleX(0);opacity:0")])
        scene.append(f'<g transform="translate({n(x)} {n(y)})"><rect x="-4" y="-420" width="8" height="420" fill="url(#uplink)" opacity="0" style="{uplink}"/></g>')

    # ---- heads-up display, fixed over the camera ----
    frames, final = tally(events, total)
    found = min((rise for rise, _, _ in events), default=swept)
    hud.append(f'<g style="{sheet.show("counter", found - 0.1, PULSE + 0.75, 0.2, 0.35)}"><g clip-path="url(#total)"><g transform="translate(0 92)">'
               + reels(frames, final, 74, 834, sheet) + f'</g></g><g class="edge" text-anchor="end" font-size="15" fill="{MUTED}"><text x="832" y="117">contributions</text><text x="832" y="135">in the last year</text></g></g>')

    status = [(0.0, "inbound")] + [(when(w), f"sweeping {date.fromisoformat(month + '-01'):%b %Y}") for month, w in starts.items()]
    status.append((swept, "sweep complete"))
    if active:
        status += [(LOCK - 0.85, "ranking days"), (LOCK + 0.1, "best day locked"), (PULSE - 0.45, "uplink")]
    status.append((PULSE, "resetting grid"))
    hud.append(f'<circle class="nav" cx="33" cy="30" r="4" fill="{NEON}"/>'
               f'<text x="46" y="35" font-size="15" font-weight="700" fill="{INK}">PHANTOM RECON</text>'
               f'<g clip-path="url(#status)"><g transform="translate(182 35)">'
               + strip(status, 15, f'font-size="15" fill="{MUTED}"', sheet, "status", still=-3 if active else -2) + "</g></g>")

    facts = [("active", plural(len(active), "day"), swept), ("streak", plural(best_streak(days), "day") + " at best", swept + 0.3)]
    if active:
        facts.append(("peak", f"{peak['count']} on {nice(peak['date'])}", LOCK + 0.15))
    for i, (label, value, t) in enumerate(facts):
        y = 440 + i * 23
        hud.append(f'<g class="edge" style="{sheet.show(f"fact{i}", t, PULSE + 0.7, 0.08, 0.4)}" font-size="16"><text x="28" y="{y}" fill="{NEON}">&gt;</text>'
                   f'<text x="46" y="{y}" fill="{MUTED}">{label}</text><text x="122" y="{y}" fill="{INK}">{escape(value)}</text></g>')

    # Definitions
    back, right, front, left = corners()
    hole = path([left, front, right, (right[0], -400), (left[0], -400)])
    columns = "".join(f'<path id="{ref}" d="{"".join(path(tile(0, d, off)) for d in present)}"/>' for present, ref in shapes.items())
    calendar = "".join(path(tile(d["w"], d["d"])) for d in days)
    walls = "".join(
        f'<linearGradient id="{side}{lvl[:2]}" x2="0" y2="1"><stop stop-color="{shade(c, hi)}"/><stop offset="1" stop-color="{shade(c, lo)}"/></linearGradient>'
        for lvl, c in RAMP.items() for side, hi, lo in (("f", 0.62, 0.2), ("r", 0.4, 0.12)))

    def along(name, start, end, stops):
        (x1, y1), (x2, y2) = off(start, 0), off(end, 0)
        inner = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        return f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}">{inner}</linearGradient>'

    defs = (
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<clipPath id="hole"><path d="{hole}"/></clipPath><clipPath id="tiles"><path d="{calendar}"/></clipPath>'
        f'<clipPath id="total"><rect x="480" y="30" width="360" height="70"/></clipPath>'
        f'<clipPath id="status"><rect x="178" y="20" width="300" height="21"/></clipPath>{columns}{walls}'
        f'<linearGradient id="beam" x2="0" y2="1"><stop stop-color="{NEON}" stop-opacity=".5"/><stop offset="1" stop-color="{NEON}" stop-opacity=".1"/></linearGradient>'
        f'<linearGradient id="lamp" x2="0" y2="1"><stop stop-color="{NEON}" stop-opacity="0"/><stop offset="1" stop-color="#b6ffc8" stop-opacity=".42"/></linearGradient>'
        f'<linearGradient id="uplink"><stop stop-color="{NEON}" stop-opacity="0"/><stop offset=".35" stop-color="{NEON}" stop-opacity=".7"/><stop offset=".5" stop-color="#fff"/>'
        f'<stop offset=".65" stop-color="{NEON}" stop-opacity=".7"/><stop offset="1" stop-color="{NEON}" stop-opacity="0"/></linearGradient>'
        + along("trail", 0, -13, ((0, "#eafff0", 0.85), (0.12, NEON, 0.5), (1, NEON, 0)))
        + along("flame", 0, -4.2, ((0, "#ffffff", 1), (0.35, "#9dffb4", 0.9), (1, NEON, 0)))
        + f'<radialGradient id="city"><stop stop-color="{NEON}" stop-opacity=".34"/><stop offset=".55" stop-color="{NEON}" stop-opacity=".13"/><stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="wave"><stop offset=".72" stop-color="{NEON}" stop-opacity="0"/><stop offset=".95" stop-color="{NEON}" stop-opacity=".75"/><stop offset="1" stop-color="#eafff0"/></radialGradient>'
        f'<radialGradient id="night" cx=".6" cy=".72" r=".85"><stop stop-color="#0d2814"/><stop offset=".45" stop-color="#0b170d"/>'
        f'<stop offset=".8" stop-color="{BG}"/><stop offset="1" stop-color="#060a06"/></radialGradient>')

    play = Sheet.play
    css = (
        f"text{{font-family:{MONO}}}.axis{{font-size:12px;fill:{MUTED}}}"
        f".halo{{paint-order:stroke;stroke:{BG};stroke-width:2.4px;stroke-linejoin:round}}"
        f".edge{{paint-order:stroke;stroke:{BG};stroke-width:4px;stroke-linejoin:round}}"
        f".tile{{fill:{TILE};stroke:{TILE_EDGE};stroke-width:.7px}}.hot{{fill:{NEON};fill-opacity:0}}"
        f".ghost{{fill:none;stroke:#8dffab;stroke-width:.7px}}"
        ".win{fill:none;stroke:#eafff0;stroke-width:1.5px;stroke-opacity:.68}.w0{stroke-dasharray:1.9 3.3}.w1{stroke-dasharray:1.9 3.3 1.9 8.5}"
        ".w2{stroke-dasharray:1.9 8.5 1.9 3.3 1.9 3.3}.w3{stroke-dasharray:1.9 3.3 1.9 3.3 1.9 13.7}"
        ".star{stroke:#9fd8ae;stroke-linecap:round}"
        f".car{{fill:none;stroke:{INK};stroke-width:1.1px;stroke-dasharray:1.7 21.3}}.c1,.c3{{stroke:{NEON}}}"
        f".link{{fill:none;stroke:{NEON};stroke-width:.6px;stroke-opacity:.4}}"
        ".packet{fill:none;stroke:#eafff0;stroke-width:1.5px;stroke-linecap:round;stroke-dasharray:5 95}"
        f".rays{{stroke:{NEON};stroke-width:.7px;fill:none}}"
        "@keyframes tw{0%,100%{stroke-opacity:.8}50%{stroke-opacity:.3}}@keyframes bl{0%,60%{opacity:1}70%,100%{opacity:.15}}"
        "@keyframes go{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}@keyframes drive{from{stroke-dashoffset:23}to{stroke-dashoffset:0}}"
        "@keyframes seek0{from{transform:rotate(-64deg)}to{transform:rotate(-14deg)}}@keyframes seek1{from{transform:rotate(46deg)}to{transform:rotate(4deg)}}"
        "@keyframes lick{from{transform:scale(1)}to{transform:scale(.82)}}"
        + "".join(f".tw{i}{{{play('tw', 'ease-in-out', -0.8 * i, 3.2)}}}" for i in range(4))
        + "".join(f".s{i}{{{play('tw', 'ease-in-out', -1.3 * i, 3.9)}}}" for i in range(3))
        + "".join(f".c{i}{{{play('drive', 'linear', -0.6 * i, period)}{';animation-direction:reverse' if i in (1, 2) else ''}}}" for i, period in enumerate((1.7, 2.2, 1.9, 2.6)))
        + "".join(f".p{i}{{{play('go', 'linear', -0.5 * i, 1.5)}}}" for i in range(3))
        + f".nav{{{play('bl', 'linear', 0, 1.1)}}}.late{{{play('bl', 'linear', -0.55, 1.1)}}}.rays{{{play('tw', 'linear', 0, 0.5)}}}"
        f".l0{{transform:rotate(-40deg);{play('seek0', 'ease-in-out', -3, 5.2)};animation-direction:alternate}}"
        f".l1{{transform:rotate(26deg);{play('seek1', 'ease-in-out', -1, 4.3)};animation-direction:alternate}}"
        f".flame{{{play('lick', 'linear', 0, 0.07)};animation-direction:alternate}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}.packet{display:none}}")
    still = camera.css(LOCK + 1) if active else camera.css(0)
    label = f"{plural(total, 'contribution')} in the last year across {plural(len(active), 'active day')}."
    if active:
        label += f" Busiest day: {nice(peak['date'])} with {peak['count']}."
    view = sheet.add("camera", camera.stops())
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="ti de">'
        f'<title id="ti">Contribution flyover</title><desc id="de">{escape(label)}</desc>'
        f'<style>{css}{"".join(sheet.rules)}</style><defs>{defs}</defs>'
        f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#night)"/>{"".join(sky)}'
        f'<g style="{still};{view}">{"".join(scene)}</g><g class="hud">{"".join(hud)}</g></g>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="#1f3d28"/></svg>\n')


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    svg = build(*load(sys.argv[1]))
    with open(sys.argv[2], "w") as f:
        f.write(svg)
    print(f"{sys.argv[2]}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
