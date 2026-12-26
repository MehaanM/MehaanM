"""Shared pieces for the profile art: palette, small maths, keyframes, projection.

Every image on the profile is one self-contained SVG animated with CSS
keyframes, because GitHub strips scripts from README images. Standard library
only, so the workflow needs nothing installed.
"""
import math
from datetime import date
from html import escape

# ---- palette: night green, darkest to brightest ----------------------------
BG, TILE, TILE_EDGE, TILE_SIDE = "#0a0f0a", "#112116", "#24502f", "#0d2c17"
INK, MUTED, NEON, WARN = "#d7ffe0", "#7fa088", "#00ff41", "#ff4d4d"
FRAME = "#1f3d28"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"


# ---- small helpers ---------------------------------------------------------
def n(v, places=2):
    s = f"{v:.{places}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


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


# ---- lettering -------------------------------------------------------------
# Drawn for this profile: square strokes with clipped corners, 84 high, 17 thick.
O_RING = [(14, 0), (50, 0), (64, 14), (64, 70), (50, 84), (14, 84), (0, 70), (0, 14)]
O_HOLE = [(17, 21), (17, 63), (21, 67), (43, 67), (47, 63), (47, 21), (43, 17), (21, 17)]
GLYPHS = {
    "M": (76, [[(0, 84), (0, 0), (20, 0), (38, 33), (56, 0), (76, 0), (76, 84), (59, 84), (59, 31), (45, 57), (31, 57), (17, 31), (17, 84)]]),
    "E": (56, [[(12, 0), (56, 0), (56, 17), (21, 17), (17, 21), (17, 34), (50, 34), (50, 50), (17, 50), (17, 63), (21, 67), (56, 67), (56, 84), (12, 84), (0, 72), (0, 12)]]),
    "H": (64, [[(0, 0), (17, 0), (17, 34), (47, 34), (47, 0), (64, 0), (64, 84), (47, 84), (47, 51), (17, 51), (17, 84), (0, 84)]]),
    "A": (66, [[(0, 84), (0, 18), (18, 0), (48, 0), (66, 18), (66, 84), (49, 84), (49, 60), (17, 60), (17, 84)],
               [(17, 43), (49, 43), (49, 24), (42, 17), (24, 17), (17, 24)]]),
    "N": (66, [[(0, 84), (0, 0), (19, 0), (49, 50), (49, 0), (66, 0), (66, 84), (47, 84), (17, 34), (17, 84)]]),
    "I": (17, [[(0, 0), (17, 0), (17, 84), (0, 84)]]),
    "O": (64, [O_RING, O_HOLE]),
    "C": (60, [[(14, 0), (46, 0), (60, 14), (60, 28), (43, 28), (43, 21), (39, 17), (21, 17), (17, 21), (17, 63), (21, 67), (39, 67), (43, 63), (43, 56), (60, 56), (60, 70), (46, 84), (14, 84), (0, 70), (0, 14)]]),
    "0": (64, [O_RING, O_HOLE, [(27, 35), (37, 35), (37, 49), (27, 49)]]),
    "1": (44, [[(12, 0), (31, 0), (31, 67), (44, 67), (44, 84), (0, 84), (0, 67), (14, 67), (14, 20), (0, 20)]]),
    "7": (60, [[(0, 0), (60, 0), (60, 22), (31, 84), (11, 84), (40, 20), (40, 17), (0, 17)]]),
    "F": (56, [[(0, 0), (56, 0), (56, 17), (17, 17), (17, 34), (48, 34), (48, 51), (17, 51), (17, 84), (0, 84)]]),
    "X": (64, [[(0, 0), (20, 0), (32, 28), (44, 0), (64, 0), (42, 42), (64, 84), (44, 84), (32, 56), (20, 84), (0, 84), (22, 42)]]),
    "4": (62, [[(0, 0), (17, 0), (17, 36), (45, 36), (45, 0), (62, 0), (62, 84), (45, 84), (45, 53), (0, 53)]]),
    "#": (66, [[(14, 0), (28, 0), (28, 20), (40, 20), (40, 0), (54, 0), (54, 20), (66, 20), (66, 34), (54, 34), (54, 50), (66, 50), (66, 64), (54, 64), (54, 84), (40, 84), (40, 64), (28, 64), (28, 84), (14, 84), (14, 64), (0, 64), (0, 50), (14, 50), (14, 34), (0, 34), (0, 20), (14, 20)],
               [(28, 34), (28, 50), (40, 50), (40, 34)]]),
    "/": (52, [[(34, 0), (52, 0), (18, 84), (0, 84)]]),
    "P": (62, [[(0, 84), (0, 0), (48, 0), (62, 14), (62, 40), (48, 54), (17, 54), (17, 84)], [(17, 17), (17, 37), (41, 37), (45, 33), (45, 21), (41, 17)]]),
    "R": (64, [[(0, 84), (0, 0), (48, 0), (62, 14), (62, 38), (51, 50), (64, 84), (46, 84), (34, 54), (17, 54), (17, 84)], [(17, 17), (17, 37), (41, 37), (45, 33), (45, 21), (41, 17)]]),
    "T": (62, [[(0, 0), (62, 0), (62, 17), (39.5, 17), (39.5, 84), (22.5, 84), (22.5, 17), (0, 17)]]),
    "3": (60, [[(0, 0), (46, 0), (60, 14), (60, 34), (53, 42), (60, 50), (60, 70), (46, 84), (0, 84), (0, 67), (39, 67), (43, 63), (43, 54), (39, 50), (14, 50), (14, 34), (39, 34), (43, 30), (43, 21), (39, 17), (0, 17)]]),
    "2": (60, [[(0, 0), (46, 0), (60, 14), (60, 38), (48, 50), (21, 50), (17, 54), (17, 67), (60, 67), (60, 84), (0, 84), (0, 48), (14, 34), (39, 34), (43, 30), (43, 21), (39, 17), (0, 17)]]),
    "Y": (64, [[(0, 0), (20, 0), (32, 27), (44, 0), (64, 0), (40.5, 47), (40.5, 84), (23.5, 84), (23.5, 47)]]),
    "S": (60, [[(14, 0), (60, 0), (60, 17), (21, 17), (17, 21), (17, 30), (21, 34), (46, 34), (60, 48), (60, 70), (46, 84), (0, 84), (0, 67), (39, 67), (43, 63), (43, 54), (39, 50), (14, 50), (0, 36), (0, 14)]]),
    "L": (54, [[(0, 0), (17, 0), (17, 63), (21, 67), (54, 67), (54, 84), (12, 84), (0, 72)]]),
    "D": (64, [[(0, 0), (50, 0), (64, 14), (64, 70), (50, 84), (0, 84)], [(17, 17), (17, 67), (43, 67), (47, 63), (47, 21), (43, 17)]]),
    "5": (60, [[(0, 0), (60, 0), (60, 17), (17, 17), (17, 34), (46, 34), (60, 48), (60, 70), (46, 84), (0, 84), (0, 67), (39, 67), (43, 63), (43, 54), (39, 50), (0, 50)]]),
    "6": (62, [[(14, 0), (56, 0), (56, 17), (21, 17), (17, 21), (17, 34), (48, 34), (62, 48), (62, 70), (48, 84), (14, 84), (0, 70), (0, 14)], [(17, 50), (17, 63), (21, 67), (41, 67), (45, 63), (45, 54), (41, 50)]]),
    "8": (62, [[(14, 0), (48, 0), (62, 14), (62, 34), (55, 42), (62, 50), (62, 70), (48, 84), (14, 84), (0, 70), (0, 50), (7, 42), (0, 34), (0, 14)],
               [(21, 17), (17, 21), (17, 30), (21, 34), (41, 34), (45, 30), (45, 21), (41, 17)], [(21, 50), (17, 54), (17, 63), (21, 67), (41, 67), (45, 63), (45, 54), (41, 50)]]),
    "9": (62, [[(48, 84), (6, 84), (6, 67), (41, 67), (45, 63), (45, 50), (14, 50), (0, 36), (0, 14), (14, 0), (48, 0), (62, 14), (62, 70)], [(45, 34), (45, 21), (41, 17), (21, 17), (17, 21), (17, 30), (21, 34)]]),
}
GAP = 12


def word_width(word):
    return sum(GLYPHS[c][0] + GAP for c in word) - GAP


def spell(word, x=0.0, y=0.0, scale=1.0):
    """The outline of a whole word, for fill-rule evenodd."""
    d = ""
    for letter in word:
        width, polygons = GLYPHS[letter]
        d += "".join(path([(x + px * scale, y + py * scale) for px, py in p]) for p in polygons)
        x += (width + GAP) * scale
    return d


# ---- motion and space ------------------------------------------------------
class Sheet:
    """Collects keyframes. Everything on it shares one period, so loops are seamless."""

    def __init__(self, period):
        self.period, self.rules = period, []

    def rule(self, name, stops):
        # Fully transparent things are hidden too: Safari still paints them otherwise.
        fades = any("opacity:" in css for _, css in stops)

        def full(css):
            gone = css.endswith("opacity:0") or "opacity:0;" in css
            return css + (f";visibility:{'hidden' if gone else 'visible'}" if fades else "")

        body = "".join(f"{n(clamp(t / self.period) * 100)}%{{{full(css)}}}" for t, css in stops)
        self.rules.append(f"@keyframes {name}{{{body}}}")

    def play(self, name, timing="linear", delay=0.0, period=None):
        return f"animation:{name} {n(period or self.period)}s {timing} {n(delay)}s infinite"

    def add(self, name, stops, timing="linear"):
        self.rule(name, stops)
        return self.play(name, timing)

    def show(self, name, start, end, fade_in=0.15, fade_out=0.2, peak=1.0):
        return self.add(name, [
            (0, "opacity:0"), (start, "opacity:0"), (start + fade_in, f"opacity:{n(peak)}"),
            (end, f"opacity:{n(peak)}"), (end + fade_out, "opacity:0"), (self.period, "opacity:0")])


class Iso:
    """Orthographic view of flat ground: u runs right and down, v left and down, z straight up."""

    def __init__(self, x0, y0, cell=15.0, turn=25, tilt=35):
        turn, tilt = math.radians(turn), math.radians(tilt)
        self.x0, self.y0, self.cell = x0, y0, cell
        self.ux, self.uy = cell * math.cos(turn), cell * math.sin(turn) * math.sin(tilt)
        self.vx, self.vy = -cell * math.sin(turn), cell * math.cos(turn) * math.sin(tilt)
        self.up = cell * math.cos(tilt)
        self.flat = math.sin(tilt)  # how much a circle on the ground is squashed

    def at(self, u, v, z=0.0):
        return self.x0 + u * self.ux + v * self.vx, self.y0 + u * self.uy + v * self.vy - z * self.up

    def ground(self, x, y):
        """The ground position under a point of the screen."""
        x, y = x - self.x0, y - self.y0
        det = self.ux * self.vy - self.vx * self.uy
        return (x * self.vy - y * self.vx) / det, (y * self.ux - x * self.uy) / det

    def plane(self, u, v, z=0.0, scale=1.0):
        """Matrix that lays flat art on the ground, one unit per cell."""
        x, y = self.at(u, v, z)
        return "matrix(" + " ".join(n(k * scale, 4) for k in (self.ux, self.uy, self.vx, self.vy)) + f" {n(x)} {n(y)})"

    def quad(self, u0, v0, u1, v1, z=0.0):
        return [self.at(u0, v0, z), self.at(u1, v0, z), self.at(u1, v1, z), self.at(u0, v1, z)]

    def box(self, u0, v0, z0, u1, v1, z1, color, edge=None, left=0.5, right=0.32, top=None, width=0.7):
        """A box lit from above: top face, then the two sides that face the camera."""
        line = f' stroke="{edge}" stroke-width="{width}" stroke-linejoin="round"' if edge else ""
        a, b = [self.at(u0, v1, z0), self.at(u1, v1, z0), self.at(u1, v1, z1), self.at(u0, v1, z1)], \
               [self.at(u1, v1, z0), self.at(u1, v0, z0), self.at(u1, v0, z1), self.at(u1, v1, z1)]
        return (f'<path d="{path(a)}" fill="{shade(color, left)}"{line}/><path d="{path(b)}" fill="{shade(color, right)}"{line}/>'
                f'<path d="{path(self.quad(u0, v0, u1, v1, z1))}" fill="{top or color}"{line}/>')


def night(cx=0.6, cy=0.72, r=0.85):
    return (f'<radialGradient id="night" cx="{cx}" cy="{cy}" r="{r}"><stop stop-color="#0d2814"/><stop offset=".45" stop-color="#0b170d"/>'
            f'<stop offset=".8" stop-color="{BG}"/><stop offset="1" stop-color="#060a06"/></radialGradient>')


def screen(width, height, title, about, css, defs, body, radius=12, side=0):
    """Wrap a drawing in the frame that every panel on the profile shares, with room left empty beside it."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-side} 0 {width + 2 * side} {height}" width="{width + 2 * side}" height="{height}" role="img" aria-labelledby="ti de">'
        f'<title id="ti">{escape(title)}</title><desc id="de">{escape(about)}</desc><style>text{{font-family:{MONO}}}{css}'
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f'<defs><clipPath id="frame"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>{defs}</defs>'
        f'<g clip-path="url(#frame)"><rect width="{width}" height="{height}" fill="url(#night)"/>{body}</g>'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{radius}" fill="none" stroke="{FRAME}"/></svg>\n')
