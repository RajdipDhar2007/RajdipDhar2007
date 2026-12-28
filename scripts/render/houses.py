"""Houses of an old Kolkata quarter, no two alike: every one has its own plan, openings, ornament, colour and roof.

    FRONT, SECOND             the two streets nearest to the terrace, house by house
    assorted(rnd)             endless other designs for the streets behind
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from kolkata import Batch, tint  # noqa: E402
from quarter import CLOTHS, GLASS, LIT, PLAIN, ROOF, WALL  # noqa: E402

BRICK = 5


def faded(color, k=.30):
    """Paint that has stood in the sun for years."""
    c = tint(color)
    grey = .3 * c[0] + .6 * c[1] + .1 * c[2]
    return tuple(v * (1 - k) * .88 + (grey * .8 + .03) * k for v in c[:3]) + (1,)


IRON, DARK = tint("#262628"), tint("#141B1F")


def turned(b, x, y, z, prof, m, c, n=24, ribs=0.0):
    """Domes, spires, columns: (radius, height) turned around the vertical."""
    ring = [[(x + r * (1 + ribs * (k % 2)) * math.cos(TAU * k / n), y + r * (1 + ribs * (k % 2)) * math.sin(TAU * k / n), z + h) for k in range(n)] for r, h in prof]
    for p, q in zip(ring, ring[1:]):
        for k in range(n):
            b.quad([p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]], m, c)


class Side:
    """A wall seen from outside: u along it, o out of it, z up."""

    def __init__(self, b, name, x, y, w, d):
        self.b, self.name, self.at, self.L, self.w, self.d = b, name, (x, y), w if name == "front" else d, w, d

    def box(self, u, o, z, su, so, sz, m, c):
        (x, y), b = self.at, self.b
        if self.name == "front":
            b.box(x + u, y - self.d / 2 - o, z, su, so, sz, m, c)
        else:
            s = -1 if self.name == "left" else 1
            b.box(x + s * (self.w / 2 + o), y + u, z, so, su, sz, m, c)

    def pt(self, u, o, z):
        x, y = self.at
        return (x + u, y - self.d / 2 - o, z) if self.name == "front" else (x + (-1 if self.name == "left" else 1) * (self.w / 2 + o), y + u, z)

    def fan(self, u, o, z, w, m, c, trim=None, pointed=0.0):
        """The round (or pointed) head of an opening, with its band of stone."""
        n = 10
        a = [(math.cos(math.pi * k / n), math.sin(math.pi * k / n) ** (1 - .35 * pointed) * (1 + pointed)) for k in range(n + 1)]
        for p, q in zip(a, a[1:]):
            self.b.quad([self.pt(u, o, z), self.pt(u + p[0] * w / 2, o, z + p[1] * w / 2), self.pt(u + q[0] * w / 2, o, z + q[1] * w / 2), self.pt(u, o, z)], m, c)
            if trim:
                g = 1.28
                self.b.quad([self.pt(u + p[0] * w / 2, o + .1, z + p[1] * w / 2), self.pt(u + p[0] * w / 2 * g, o + .1, z + p[1] * w / 2 * g), self.pt(u + q[0] * w / 2 * g, o + .1, z + q[1] * w / 2 * g), self.pt(u + q[0] * w / 2, o + .1, z + q[1] * w / 2)], WALL, trim)


def pane(rnd, lit):
    p, lamp, k = rnd.random(), rnd.choice(("#FFB868", "#FFC080", "#FFA850", "#F0E8E0", "#FFCF90")), rnd.random()          # the same draws at any hour, so the city stays the same
    return (LIT, tint(lamp, .10 + .32 * k)) if p < lit else (GLASS, tint("#141B1F", .6 + 1.1 * k))


def opening(s, rnd, lit, u, z, kind, bay, fh, trim, wood):
    """One window of a given kind in a bay."""
    m, g = pane(rnd, lit)
    if kind == "shutter":                                                                # tall, with louvred leaves standing open at different angles
        w, h, z = 1.0, fh * .62, z + .45
        s.box(u, -.02, z, w, .1, h, m, g)
        for q in (-1, 1):
            f = rnd.choice((.78, .78, .74, .27))
            s.box(u + q * w * f, .10, z, w * .46, .04, h, PLAIN, wood)
            for k in range(10):
                s.box(u + q * w * f, .13, z + .05 + k * h * .098, w * .38, .04, .05, PLAIN, tuple(min(1, v * 1.5) for v in wood[:3]) + (1,))
        s.box(u, .16, z + h + .08, w + .6, .36, .1, WALL, trim)
        s.box(u, .10, z - .12, w + .4, .28, .1, WALL, trim)
        s.box(u, .03, z, .05, .05, h, PLAIN, wood)
    elif kind == "arch":
        w, h, z = min(1.25, bay * .55), fh * .5, z + .5
        s.box(u, -.02, z, w, .1, h, m, g)
        s.fan(u, .035, z + h, w, m, g, trim)
        for q in (-1, 1):
            s.box(u + q * (w / 2 + .09), .06, z, .18, .18, h, WALL, trim)
        s.box(u, .04, z, .06, .06, h + w * .4, PLAIN, wood)
        s.box(u, .04, z + h * .5, w, .06, .06, PLAIN, wood)
        s.box(u, .12, z - .12, w + .5, .3, .12, WALL, trim)
    elif kind == "ribbon":                                                               # a long band of steel windows
        h = fh * .42
        s.box(u, -.02, z + 1.0, bay, .1, h, m, g)
        for k in range(4):
            s.box(u - bay / 2 + bay * k / 4, .03, z + 1.0, .06, .07, h, PLAIN, tint("#C8CCC8"))
        s.box(u, .03, z + 1.0 + h * .68, bay, .05, .05, PLAIN, tint("#C8CCC8"))
        s.box(u, .32, z + 1.0 + h + .05, bay, .7, .09, WALL, trim)
    elif kind == "grille":
        w, h, z = 1.4, 1.3, z + .95
        s.box(u, -.02, z, w, .1, h, m, g)
        for k in range(8):
            s.box(u - w / 2 + w * (k + .5) / 8, .11, z, .022, .022, h, PLAIN, IRON)
        for k in (0, .33, .66, 1):
            s.box(u, .11, z + h * k, w, .022, .022, PLAIN, IRON)
        s.box(u, .32, z + h + .12, w + .5, .66, .08, WALL, trim)
        for q in (-1, 1):
            s.box(u + q * (w / 2 + .05), .04, z - .05, .1, .14, h + .1, PLAIN, wood)
        if rnd.random() < .35:
            s.box(u + w * .5 + .55, .24, z - .5, .82, .36, .56, PLAIN, tint("#D4D4CC", .8))
            s.box(u + w * .5 + .45, .43, z - .42, .42, .02, .4, PLAIN, tint("#3A3A3C"))
    elif kind == "jali":                                                                 # pierced blocks before a stair or a bath
        w, h = bay * .7, fh * .78
        s.box(u, -.05, z + .3, w, .1, h, GLASS, DARK)
        k = max(3, int(w / .32))
        r = int(h / .32)
        for i in range(k + 1):
            s.box(u - w / 2 + w * i / k, .05, z + .3, .08, .12, h, WALL, trim)
        for i in range(r + 1):
            s.box(u, .05, z + .3 + h * i / r, w, .12, .08, WALL, trim)
    elif kind == "square":                                                               # small and deep, in a tiled wall
        s.box(u, -.02, z + 1.1, .95, .1, .95, m, g)
        for q in (-1, 1):
            s.box(u + q * .53, .1, z + 1.0, .1, .28, 1.15, PLAIN, trim)
        for q in (0, 1):
            s.box(u, .1, z + 1.0 + q * 1.05, 1.1, .28, .1, PLAIN, trim)


def balcony(s, rnd, u, z, w, deep, kind, c, wood):
    s.box(u, deep / 2, z - .13, w, deep, .13, WALL, c)
    if kind == "solid":
        s.box(u, deep - .06, z, w, .12, .85, WALL, c)
        s.box(u, deep - .06, z + .85, w + .1, .2, .08, WALL, tint("#E8E0CC"))
    elif kind == "wood":                                                                 # a timber gallery with posts and a fringe
        for k in range(int(w / 1.5) + 1):
            q = u - w / 2 + .06 + (w - .12) * k / int(w / 1.5)
            s.box(q, deep - .08, z, .11, .11, 2.75, PLAIN, wood)
        for k in range(int(w / .14)):
            s.box(u - w / 2 + (k + .5) * .14, deep - .08, z + .05, .05, .04, .85, PLAIN, wood)
            s.box(u - w / 2 + (k + .5) * .14, deep - .08, z + 2.35 + .06 * (k % 3), .10, .04, .36, PLAIN, wood)
        for h in (.05, .9, 2.7):
            s.box(u, deep - .08, z + h, w, .09, .08, PLAIN, wood)
    else:                                                                                # cast iron with a belly of scrolls
        for k in range(int(w / .13)):
            q = u - w / 2 + (k + .5) * .13
            s.box(q, deep - .05, z, .025, .025, .95, PLAIN, IRON)
            if k % 2:
                s.box(q, deep - .02, z + .30, .10, .03, .10, PLAIN, IRON)
                s.box(q, deep - .02, z + .62, .10, .03, .10, PLAIN, IRON)
        for h in (.03, .24, .95):
            s.box(u, deep - .05, z + h, w, .05, .04, PLAIN, IRON)
    if rnd.random() < .4:                                                                # what hangs over the rail
        for _ in range(rnd.randint(1, 3)):
            s.box(u + rnd.uniform(-.4, .4) * w, deep + .03, z + .25, rnd.uniform(.4, .8), .03, .72, PLAIN, tint(rnd.choice(CLOTHS), .85))


def tank(b, x, y, z, c, r=.6):
    b.box(x, y, z, 1.4, 1.4, .8, WALL, tint("#9A5A40"))
    for k in range(6):
        b.tube(x, y, z + .8 + k * .2, r, .13, PLAIN, tint(c), 18)
        b.tube(x, y, z + .93 + k * .2, r * .94, .07, PLAIN, tint(c), 18, r * .96)
    b.tube(x, y, z + 2.0, r, .2, PLAIN, tint(c), 18, .24)


def washing(b, rnd, x, y, z, w):
    b.beam((x - w / 2, y, z + 1.75), (x + w / 2, y, z + 1.75), .02, m=PLAIN, color=tint("#C8C4B8"))
    for s in (-.5, .5):
        b.beam((x + s * w, y, z), (x + s * w, y, z + 1.85), .06, m=PLAIN, color=tint("#6A5A44"))
    u = x - w * .46
    while u < x + w * .4:
        cw, ch, c = rnd.uniform(.4, 1.4), rnd.uniform(.6, 1.35), tint(rnd.choice(CLOTHS), .9)
        k = max(3, int(cw / .12))
        for i in range(k):
            a, e, f, g = u + cw * i / k, u + cw * (i + 1) / k, .05 * math.sin(i * 1.9), .05 * math.sin(i * 1.9 + 1.9)
            b.quad([(a, y, z + 1.75), (e, y, z + 1.75), (e, y + g, z + 1.75 - ch), (a, y + f, z + 1.75 - ch)], PLAIN, c)
        u += cw + rnd.uniform(.05, .5)


def roof(b, rnd, kind, x, y, w, d, top, wall, trim, wood):
    """What makes one skyline differ from the next."""
    edges = ((x, y - d / 2 + .1, w, .2), (x, y + d / 2 - .1, w, .2), (x - w / 2 + .1, y, .2, d), (x + w / 2 - .1, y, .2, d))
    if kind not in ("tile", "tin", "gable"):
        b.box(x, y, top - .02, w - .1, d - .1, .05, ROOF, tint("#8A8072", rnd.uniform(.7, 1.1)))
    if kind in ("balustrade", "grand"):
        for px, py, sx, sy in edges:
            b.box(px, py, top, sx, sy, .18, WALL, trim)
            b.box(px, py, top + .82, sx + .06, sy + .06, .14, WALL, trim)
            n = int(max(sx, sy) / .32)
            for k in range(n):
                q = (k + .5) / n - .5
                b.tube(px + (q * sx if sx > sy else 0), py + (q * sy if sy > sx else 0), top + .16, .055, .68, WALL, trim, 6, .085)
        for px in (-1, 0, 1):
            b.box(x + px * (w / 2 - .2), y - d / 2 + .1, top, .45, .4, 1.15, WALL, trim)
            turned(b, x + px * (w / 2 - .2), y - d / 2 + .1, top + 1.15, ((.1, 0), (.2, .1), (.24, .28), (.12, .48), (.02, .6)), WALL, trim, 10)
    elif kind not in ("tile", "tin", "gable"):
        for px, py, sx, sy in edges:
            b.box(px, py, top, sx, sy, .95, WALL, wall)
            b.box(px, py, top + .95, sx + .08, sy + .08, .07, WALL, trim)
    if kind == "tile":                                                                   # a hipped roof of red country tiles
        n, e, h = 26, .5, min(w, d) * .30
        for k in range(n):
            a, c = k / n, (k + 1) / n
            for s, f in ((-1, 1), (1, .8)):
                col = tint("#A8482C", f * (.75 + .5 * ((k * 7) % 5) / 5))
                wa, wc = w / 2 + e - (w / 2 - .5 - max(0, (w - d) / 2) * .9) * a, w / 2 + e - (w / 2 - .5 - max(0, (w - d) / 2) * .9) * c
                da, dc = (d / 2 + e) * (1 - a), (d / 2 + e) * (1 - c)
                za, zc = top + h * a, top + h * c
                b.quad([(x - wa, y + s * da, za + .05), (x + wa, y + s * da, za + .05), (x + wc, y + s * dc, zc), (x - wc, y + s * dc, zc)], PLAIN, col)
                b.quad([(x + s * wa, y - da, za + .05), (x + s * wa, y + da, za + .05), (x + s * wc, y + dc, zc), (x + s * wc, y - dc, zc)], PLAIN, col)
    elif kind in ("tin", "gable"):                                                       # corrugated iron, patched with rust
        h, n = d * .26, int(w / .15)
        for k in range(n):
            u, v = x - w / 2 - .3 + (w + .6) * k / n, x - w / 2 - .3 + (w + .6) * (k + 1) / n
            c = tint("#8A5038" if (k // 9 + int(x)) % 3 == 0 else "#7E8C92", .7 + .5 * (k % 2))
            for s in (-1, 1):
                b.quad([(u, y + s * (d / 2 + .4), top + .05 * (k % 2)), (v, y + s * (d / 2 + .4), top + .05 * ((k + 1) % 2)), (v, y, top + h), (u, y, top + h)], PLAIN, c)
        for s in (-1, 1):
            b.quad([(x + s * w / 2, y - d / 2, top - .05), (x + s * w / 2, y + d / 2, top - .05), (x + s * w / 2, y, top + h - .1), (x + s * w / 2, y, top + h - .1)], BRICK, wall)
    elif kind == "garden":                                                               # pots and a pergola
        for sx in (-1, 0, 1):
            for sy in (-1, 1):
                b.box(x + sx * w * .3, y + sy * 1.6, top, .12, .12, 2.5, PLAIN, wood)
        for k in range(12):
            b.box(x - w * .33 + w * .66 * k / 11, y, top + 2.5, .07, 3.9, .1, PLAIN, wood)
    if kind == "shed":                                                                   # an asbestos sheet over half of the roof
        for k in range(24):
            q = x - w * .42 + k * w * .035
            for i, (a, c) in enumerate(((0, .05), (.05, 0))):
                b.quad([(q + i * w * .0175, y - d * .3, top + 2.1 + a), (q + (i + 1) * w * .0175, y - d * .3, top + 2.1 + c), (q + (i + 1) * w * .0175, y + d * .3, top + 2.7 + c), (q + i * w * .0175, y + d * .3, top + 2.7 + a)], PLAIN, tint("#8E9088", .8 + .25 * i))
        for s in (-.4, .4):
            for q in (-.28, .28):
                b.beam((x + s * w, y + q * d, top), (x + s * w, y + q * d, top + 2.2), .08, m=PLAIN, color=IRON)
    if kind in ("flat", "garden", "balustrade", "setback", "shed", "grand"):                              # a room over the stairs and something on it
        sx, sy = x + rnd.choice((-1, 1)) * (w / 2 - 1.9), y + d / 2 - 1.8
        b.box(sx, sy, top, 2.9, 2.7, 2.5, WALL, wall)
        b.box(sx, sy - .1, top + 2.5, 3.4, 3.2, .13, WALL, trim)
        b.box(sx, sy - 1.37, top, .95, .06, 2.0, PLAIN, wood)
        tank(b, x + rnd.uniform(-.2, .2) * w, y + .1 * d, top, rnd.choice(("#0E0F11", "#15171A", "#C8CCCE", "#1E4A8A", "#C8A02A")), rnd.uniform(.5, .7))
        if rnd.random() < .7:
            washing(b, rnd, x, y - .22 * d, top, w * .8)


def build(b, rnd, x, y, z0, lit, w, d, floors, paint, trim="#E8DEC8", wood="#24523E", fh=3.4, win="shutter", bay=2.4, balc=None, every=1, relief=None, top="flat", skin=WALL, stairs=False, band=None):
    """One house from its description."""
    wall, pale, tim = faded(paint), faded(trim, .3), faded(wood)
    h = floors * fh + .3
    b.box(x, y, z0, w, d, h, skin, wall)
    for name in ("front", "left", "right"):
        s = Side(b, name, x, y, w, d)
        n = max(1, int(s.L / bay))
        step = s.L / n
        for f in range(max(0, floors - 5), floors):
            z = z0 + .3 + f * fh
            if relief == "band":                                                         # streamlined bands run round the corner
                for k in (.12, .30):
                    s.box(0, .08, z + k, s.L + .2, .18, .09, WALL, pale)
            elif relief in ("cornice", "quoin"):
                s.box(0, .08, z - .2, s.L + .16, .2, .18, WALL, pale)
            if band:
                s.box(0, .02, z - .05, s.L + .04, .06, .75, WALL, faded(band))
            for i in range(n):
                u = -s.L / 2 + (i + .5) * step
                kinds = win if isinstance(win, tuple) else (win,)
                kind = "jali" if stairs and name == "front" and i == n // 2 else kinds[(i + f) % len(kinds)]
                if name != "front" and kind != "ribbon" and rnd.random() < .3:
                    continue
                opening(s, rnd, lit, u, z, kind, step, fh, pale, tim)
                if balc and balc[0] == "each" and name == "front" and (i + f * every) % 2 == 0 and kind != "jali":
                    balcony(s, rnd, u, z, step * .92, balc[2], balc[1], pale if balc[1] != "solid" else wall, tim)
            if balc and balc[0] == "run" and name in ("front", "left"):
                balcony(s, rnd, 0, z, s.L + (2 * balc[2] if name == "front" else 0), balc[2], balc[1], pale if balc[1] != "solid" else wall, tim)
        if relief == "quoin":
            for k in range(int(h / .5)):
                for q in (-1, 1):
                    s.box(q * (s.L / 2 - .25), .04, z0 + k * .5, .62 if k % 2 else .4, .12, .44, WALL, pale)
        if relief in ("cornice", "quoin"):
            for o, q, t in ((.12, -.55, .12), (.24, -.40, .12), (.38, -.25, .14)):
                s.box(0, o / 2, z0 + h + q, s.L + 2 * o, o + .1, t, WALL, pale)
            for k in range(int(s.L / .55)):
                s.box(-s.L / 2 + .3 + k * .55, .14, z0 + h - .43, .15, .24, .2, WALL, pale)
        if name == "front" and rnd.random() < .7:                                          # pipes and wires
            s.box(s.L * rnd.choice((-.49, .49)), .1, z0, .12, .12, h, PLAIN, tint(rnd.choice(("#3A3632", "#7A7A74", "#5A3A2A"))))
    if top == "setback":                                                                  # the upper storey is smaller
        roof(b, rnd, "flat", x, y, w, d, z0 + h, wall, pale, tim)
        build(b, rnd, x + w * .12, y + d * .14, z0 + h, lit, w * .62, d * .6, 1, trim, paint, wood, 3.1, win, bay, None, 1, relief, "garden", skin)
    else:
        roof(b, rnd, top, x, y, w, d, z0 + h, wall, pale, tim)
    return z0 + h


# ------------------------------------------------------------------ landmarks
def kalash(b, x, y, z, s):
    """The brass pot on top of every mandir."""
    turned(b, x, y, z, [(r * s, h * s) for r, h in ((.5, 0), (.62, .12), (.2, .25), (.42, .5), (.5, .8), (.36, 1.1), (.14, 1.25), (.22, 1.4), (.04, 2.1))], PLAIN, tint("#C8923A"), 14)


def curved_roof(b, x, y, z, w, h, c, edge, over=.16, sag=.13):
    """The Bengal roof: four bulging slopes whose eaves bend down at the corners like bamboo thatch."""
    n, k = 12, 9
    half = w / 2 * (1 + over)

    def at(side, u, v):
        q = half * (1 - .97 * v)
        zz = z + h * (.88 * v + .12 * (1 - (1 - v) ** 2)) - sag * w * u * u * (1 - v)
        p = {0: (u * q, -q), 1: (q, u * q), 2: (-u * q, q), 3: (-q, -u * q)}[side]
        return (x + p[0], y + p[1], zz)
    for side in range(4):
        for i in range(n):
            a, e = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            for j in range(k):
                b.quad([at(side, a, j / k), at(side, e, j / k), at(side, e, (j + 1) / k), at(side, a, (j + 1) / k)], WALL, c)
            if i == 0:                                                                   # a raised ridge down every corner
                for j in range(k):
                    b.beam(at(side, -1, j / k), at(side, -1, (j + 1) / k), .3, .3, WALL, edge)
            for dz, t in ((0, .2), (-.32, .14)):
                p, q = at(side, a, 0), at(side, e, 0)
                b.beam((p[0], p[1], p[2] + dz), (q[0], q[1], q[2] + dz), t, t, WALL, edge)


def aatchala(b, x, y, z0, s=1.0, body="#B4583A", roof_="#8E3E2A", line="#E6D2B0"):
    """A Bengal mandir with two storeys of curved roof, three arches in front and carved panels round them."""
    c, t, e = faded(body, .12), faded(roof_, .12), faded(line, .15)
    w = 9 * s
    b.box(x, y, z0, w * 1.25, w * 1.25, 1.2, WALL, e)
    b.box(x, y, z0 + 1.2, w, w, 8 * s, WALL, c)
    f = Side(b, "front", x, y, w, w)
    for u in (-.3, 0, .3):
        f.box(u * w, .02, z0 + 1.4, .17 * w, .1, 3.6 * s, GLASS, DARK)
        f.fan(u * w, .05, z0 + 1.4 + 3.6 * s, .17 * w, GLASS, DARK, e, .25)
    for i in range(13):                                                                  # terracotta panels in rows
        for j in range(3):
            f.box((-.45 + .075 * i) * w, .04, z0 + (6.3 + j * .72) * s, .055 * w, .1, .52 * s, WALL, e if (i + j) % 2 else t)
    for u in (-.48, .48):
        f.box(u * w, .06, z0 + 1.2, .3, .2, 7.4 * s, WALL, e)
    top = z0 + 1.2 + 8 * s
    curved_roof(b, x, y, top + .5 * s, w, 4.0 * s, t, e)
    b.box(x, y, top + 2.6 * s, w * .5, w * .5, 2.9 * s, WALL, c)
    f = Side(b, "front", x, y, w * .5, w * .5)
    for u in (-.13, .13):
        f.box(u * w, .03, top + 3.6 * s, .08 * w, .1, 1.3 * s, GLASS, DARK)
    curved_roof(b, x, y, top + 5.4 * s, w * .5, 3.0 * s, t, e)
    for u in (-.9, 0, .9):
        kalash(b, x + u * s, y, top + (8.25 if not u else 7.9) * s, .5 * s)


def shikhara(b, x, y, z0, s=1.0, body="#E2A860", line="#F2E4C8"):
    """A mandir with a tall curving tower, ribbed all the way up, and a stepped hall before it."""
    c, e = faded(body, .15), faded(line, .15)
    b.box(x, y, z0, 9 * s, 9 * s, 1.2, WALL, e)
    b.box(x, y, z0 + 1.2, 6.4 * s, 6.4 * s, 5.6 * s, WALL, c)
    z = z0 + 1.2 + 5.6 * s
    n, m = 48, 22                                                                        # nine bands stand out on every face
    H = 15.5 * s

    def ring(v):
        q = 3.3 * s * (1 - .74 * v ** 1.75)
        out = []
        for k in range(n):
            a = TAU * k / n
            r_ = q / max(abs(math.cos(a)), abs(math.sin(a))) ** .72
            r_ *= 1 + .055 * (1 if k % 6 < 3 else -1)
            out.append((x + r_ * math.cos(a), y + r_ * math.sin(a), z + H * v))
        return out
    for j in range(m):
        p, q = ring(j / m), ring((j + 1) / m)
        for k in range(n):
            b.quad([p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]], WALL, c if j % 3 else e)
    turned(b, x, y, z + H, ((.9 * s, -.2 * s), (.7 * s, .2 * s), (.7 * s, .5 * s), (1.15 * s, .65 * s), (1.28 * s, .95 * s), (1.15 * s, 1.25 * s), (.5 * s, 1.45 * s), (.02, 1.5 * s)), WALL, e, 32, .08)
    kalash(b, x, y, z + H + 1.4 * s, .8 * s)
    yy = y - 6.0 * s                                                                       # the hall
    b.box(x, yy, z0 + 1.2, 6 * s, 5 * s, 4.2 * s, WALL, c)
    f = Side(b, "front", x, yy, 6 * s, 5 * s)
    for u in (-1.8, 0, 1.8):
        f.box(u * s, .02, z0 + 1.4, 1.1 * s, .1, 2.4 * s, GLASS, DARK)
        f.fan(u * s, .05, z0 + 1.4 + 2.4 * s, 1.1 * s, GLASS, DARK, e, .3)
    for k in range(7):
        b.box(x, yy, z0 + 1.2 + (4.2 + k * .42) * s, (6.7 - k * .85) * s, (5.7 - k * .72) * s, .34 * s, WALL, e if k % 2 == 0 else c)
    kalash(b, x, yy, z0 + 1.2 + 7.1 * s, .5 * s)


# ------------------------------------------------------------------ the streets, house by house
FRONT = (                                                                                 # x, width, depth, floors above the lane, and the design
    (-25.5, 9, 10, 4, dict(paint="#B8765A", trim="#E4D8C0", wood="#2A4A50", win="shutter", relief="cornice", balc=("each", "iron", 1.0), top="balustrade", fh=3.6)),
    (-15.2, 8, 9, 3, dict(paint="#D8CCB0", wood="#6A3420", win="shutter", balc=("run", "wood", 1.3), top="tile", fh=3.5)),
    (-7.0, 7, 10, 4, dict(paint="#7FA0A0", trim="#E8E2D2", win=("grille", "square"), balc=("each", "solid", 1.0), relief="band", top="setback", fh=3.1, wood="#D8D4C8")),
    (2.5, 9.5, 11, 4, dict(paint="#D2B06A", trim="#EFE6D0", wood="#2C5240", win="shutter", balc=("each", "iron", 1.1), relief="cornice", top="shed", fh=3.3, bay=2.4)),
    (12.0, 7, 9, 4, dict(paint="#8E4A36", trim="#D0C2A4", wood="#33302C", win="arch", skin=BRICK, relief="cornice", top="flat", fh=3.3)),
    (20.5, 8, 10, 4, dict(paint="#AFC0A6", trim="#EDE8D8", wood="#7A3A28", win="grille", balc=("each", "iron", 1.1), top="garden", fh=3.2)),
)
SECOND = (
    (-35, 9, 10, 5, dict(paint="#C8A098", trim="#EFE2D8", win="grille", balc=("each", "iron", 1.0), top="flat", fh=3.1, wood="#7A3A34")),
    (-25, 9, 10, 4, dict(paint="#7E90A8", trim="#E6E4DA", win="shutter", relief="quoin", top="balustrade", fh=3.7, wood="#DAD8CE")),
    (-3.6, 9, 11, 5, dict(paint="#E2D8C2", trim="#B8A078", win=("grille", "grille", "jali"), balc=("run", "iron", 1.1), top="flat", fh=3.1, wood="#5A3A22")),
    (15.6, 8, 10, 5, dict(paint="#C08254", trim="#EAD8BC", win="grille", balc=("run", "solid", 1.1), top="shed", fh=3.1, wood="#3A5A4A")),
    (25.5, 9, 10, 4, dict(paint="#8E9E7C", trim="#E6E2D0", win="shutter", balc=("each", "wood", 1.2), relief="cornice", top="tin", fh=3.7, wood="#7A2A20")),
    (36, 9, 10, 5, dict(paint="#A898A8", trim="#E8E0E2", win="square", stairs=True, top="garden", fh=3.0, band="#8A7688", bay=2.0)),
)
WIN, TOPS = ("shutter", "grille", ("grille", "square"), "arch", "ribbon", ("shutter", "jali"), ("grille", "grille", "jali")), ("flat", "balustrade", "tile", "shed", "setback", "tin", "garden", "flat", "gable", "grand", "shed")
PAINTS = ("#C08870", "#DCC48C", "#8FA8AC", "#E6DEC8", "#A2B498", "#BC9098", "#7E8EA4", "#CE9C70", "#ACA89E", "#A05E48", "#CAD0CA", "#DCB4A0", "#8A9478", "#D6CCAC", "#9E94A8", "#789890", "#E6D2AA", "#AE6E56", "#A2B0BA")
RELIEF, BALC = (None, "cornice", "band", "quoin", "cornice", None), (None, ("each", "iron", 1.0), ("run", "solid", 1.1), None, ("run", "wood", 1.3), ("each", "solid", .9), ("run", "iron", 1.1))


def assorted(rnd):
    """Designs without end: each list is walked at its own pace, so a combination does not come back within sight."""
    i = rnd.randrange(50)
    while True:
        win = WIN[i % 7]
        yield dict(paint=PAINTS[(i * 7) % 19], trim=("#F2EAD6", "#E0CFA8", "#FFFFFF", "#C8BBA0", "#D8E0DC")[i % 5], wood=("#24523E", "#7A3A28", "#2E4A6A", "#E4E0D4", "#5A3420", "#B0782A")[(i * 5) % 6], win=win,
                   relief=None if win == "ribbon" else RELIEF[(i * 5 + 1) % 6], balc=None if win == "arch" else BALC[(i * 3) % 7], top=TOPS[(i * 4) % 11],
                   skin=BRICK if i % 5 == 3 else WALL, fh=(3.0, 3.3, 3.8, 3.1, 3.5)[(i * 2) % 5], bay=(2.4, 2.0, 2.8, 2.2)[i % 4], band=PAINTS[(i * 3) % 19] if i % 6 == 1 else None)
        i += 1
