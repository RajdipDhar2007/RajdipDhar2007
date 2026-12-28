"""The Hooghly behind the name: Howrah Bridge, the far bank with its ghats, buildings, trees and boats, and the sky over them.

One unit is about 3.5 metres. Everything is modelled; there are no photographs.
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from mathutils import Matrix  # noqa: E402

QUADS = np.array([(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
SIGNS = np.array([(i, j, k) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]) / 2


def tint(color, k=1.0):
    return tuple(min(1, c * k) for c in rgb(color)[:3]) + (1,)


class Batch:
    """Thousands of small parts in one mesh, each with a material and a colour of its own."""

    def __init__(self, *mats):
        self.mats, self.v, self.f, self.m, self.c, self.n = mats, [], [], [], [], 0

    def add(self, verts, faces, m=0, color=(1, 1, 1, 1)):
        faces = np.asarray(faces)
        self.v.append(np.asarray(verts, float))
        self.f.append(faces + self.n)
        self.m.append(np.full(len(faces), m))
        self.c.append(np.tile(color, (len(faces), 1)))
        self.n += len(verts)

    def box(self, x, y, z, sx, sy, sz, m=0, color=(1, 1, 1, 1), taper=1.0):
        """Centred in x and y, standing on z."""
        v = SIGNS * (sx, sy, sz) + (x, y, z + sz / 2)
        if taper != 1:
            v[4:, :2] = (v[4:, :2] - (x, y)) * taper + (x, y)
        self.add(v, QUADS, m, color)

    def beam(self, a, b, w, d=None, m=0, color=(1, 1, 1, 1)):
        """A straight member from a to b: w wide as seen from the river, d deep."""
        a, b = np.array(a, float), np.array(b, float)
        t = b - a
        t /= np.linalg.norm(t) or 1
        y = np.array((0, 1.0, 0)) if abs(t[1]) < .9 else np.array((1.0, 0, 0))
        u = np.cross(t, y)
        u /= np.linalg.norm(u)
        n = np.cross(u, t)
        d = d or w
        v = [p + u * i * w / 2 + n * j * d / 2 for p in (a, b) for j in (-1, 1) for i in (-1, 1)]
        self.add(v, QUADS, m, color)

    def quad(self, p, m=0, color=(1, 1, 1, 1)):
        self.add(p, [(0, 1, 2, 3)], m, color)

    def tube(self, x, y, z, r, h, m=0, color=(1, 1, 1, 1), n=12, top=None):
        top = r if top is None else top
        a = np.arange(n) * TAU / n
        ring = lambda q, s: np.stack((x + q * np.cos(a), y + q * np.sin(a), np.full(n, s)), 1)     # noqa: E731
        i = np.arange(n)
        self.add(np.concatenate((ring(r, z), ring(max(top, .001), z + h), ring(.001, z + h))),
                 np.concatenate((np.stack((i, (i + 1) % n, n + (i + 1) % n, n + i), 1), np.stack((n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i), 1))), m, color)

    def build(self, name, matrix=None):
        me = bpy.data.meshes.new(name)
        v, f = np.concatenate(self.v), np.concatenate(self.f)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.ravel())
        me.loops.add(f.size)
        me.loops.foreach_set("vertex_index", f.ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(len(f)) * 4)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", np.concatenate(self.m).astype(int))
        me.update(calc_edges=True)
        me.shade_flat()
        at = me.color_attributes.new("tint", "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color", np.repeat(np.concatenate(self.c), 4, 0).ravel())
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        if matrix:
            o.matrix_world = matrix
        return o


# ------------------------------------------------------------------ materials
class Air:
    """Everything far away fades into the colour of the air."""

    def __init__(self, color, density):
        self.color, self.density = rgb(color), density

    def over(self, m, k=1.0):
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        out = N["Material Output"]
        shader = out.inputs[0].links[0].from_socket
        dist = N.new("ShaderNodeCameraData").outputs["View Distance"]
        e = N.new("ShaderNodeMath")
        e.operation = "MULTIPLY"
        e.inputs[1].default_value = -self.density * k
        L.new(dist, e.inputs[0])
        p = N.new("ShaderNodeMath")
        p.operation = "EXPONENT"
        L.new(e.outputs[0], p.inputs[0])
        glow, mix = N.new("ShaderNodeEmission"), N.new("ShaderNodeMixShader")
        glow.inputs[0].default_value = self.color
        L.new(p.outputs[0], mix.inputs[0])
        L.new(glow.outputs[0], mix.inputs[1])
        L.new(shader, mix.inputs[2])
        L.new(mix.outputs[0], out.inputs[0])
        m.cycles.emission_sampling = "NONE"                 # the haze is seen, it does not light the scene
        return m


def painted(name, air, rough=.8, metal=0.0, dirt=.5, scale=(1, 1, .25), grime="#3A3128", emit=0.0, haze=1.0, spec=.5):
    """The colour of each part, streaked and stained by the weather."""
    m = mat(name, WHITE, rough, metal)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = spec
    at = N.new("ShaderNodeVertexColor")
    at.layer_name = "tint"
    co, st, no, ra, mx = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange"), N.new("ShaderNodeMix")
    st.inputs["Scale"].default_value = scale
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Roughness"].default_value = 1.3, 8, .68
    ra.inputs[1].default_value, ra.inputs[2].default_value, ra.inputs[4].default_value = .42, .74, dirt
    mx.data_type = "RGBA"
    L.new(co.outputs["Object"], st.inputs[0])
    L.new(st.outputs[0], no.inputs["Vector"])
    L.new(no.outputs[0], ra.inputs[0])
    L.new(ra.outputs[0], mx.inputs["Factor"])
    L.new(at.outputs[0], mx.inputs["A"])
    mx.inputs["B"].default_value = rgb(grime)
    L.new(mx.outputs["Result"], b.inputs["Base Color"])
    if emit:
        L.new(at.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return air.over(m, haze)


# ------------------------------------------------------------------ Howrah Bridge
DECK, TOWER, HALF, END = 8.6, 36.0, 64.0, 92.0


def top_chord(x):
    x = abs(x)
    if x <= HALF:
        k = x / HALF
        return DECK + 8.2 + (TOWER - DECK - 8.2) * (.16 * k ** 2 + .84 * k ** 3.1)
    k = 1 - (x - HALF) / (END - HALF)
    return DECK + 3 + (TOWER - DECK - 3) * k ** 1.45


def low_chord(x):
    x = abs(x)
    return DECK + 1.6 + (2.4 * math.cos(math.pi / 2 * x / HALF) ** .8 if x < HALF else .6 * (x - HALF) / (END - HALF))


def laced(b, a, c, w, d, bar=.13, step=1.0):
    """A built-up member as they were riveted in 1942: channels at the edges, held by flat bars in zigzag."""
    a, c = np.array(a, float), np.array(c, float)
    t = c - a
    n = np.linalg.norm(t)
    t /= n
    u = np.cross(t, (0, 1.0, 0))
    u /= np.linalg.norm(u)
    e = u * (w / 2 - bar / 2)
    for s in (-1, 1):
        b.beam(a + e * s, c + e * s, bar, d)
    k = max(2, int(n / (w * step)))
    for i in range(k):
        p, q = a + t * n * i / k, a + t * n * (i + 1) / k
        s = 1 if i % 2 else -1
        for y in (-d / 2, d / 2):
            b.beam(p + e * s + (0, y, 0), q - e * s + (0, y, 0), .075, .03)


def howrah(air, look, place):
    """The cantilever truss: two towers, K-braced arms, a suspended span in the middle and the roadway hung below."""
    rnd = random.Random(8)
    steel = painted("steel", air, .55, .25, .55, (.5, .5, .18), "#4E4036")
    dark = painted("road", air, .85, 0, .4, (.2, 1, 1), "#1C1A18")
    stone = painted("pier", air, .9, 0, .75, (.35, .35, .5), "#2E2A22")
    grey = lambda k=1.0: tint("#7C8386", k * rnd.uniform(.8, 1.12))                         # noqa: E731
    b = Batch(steel)
    xs = [-HALF + 2 * HALF * i / 22 for i in range(23)]
    arm = (END - HALF) / 5
    xs = [-END + arm * i for i in range(5)] + xs + [HALF + arm * (i + 1) for i in range(5)]
    add = b.add
    b.add = lambda v, f, m=0, color=None: add(v, f, m, color if color and color != (1, 1, 1, 1) else grey())
    for y in (-3.9, 3.9):
        for i, x in enumerate(xs):
            hi, lo = top_chord(x), low_chord(x)
            if abs(abs(x) - HALF) > .1:
                laced(b, (x, y, lo), (x, y, hi), .8, .5, .15)
            for z in (hi, lo):                                                                # gusset plates
                b.box(x, y, z - .55, 1.25, .7, 1.1)
            b.beam((x, y, lo), (x, y, DECK - .2), .22)                                          # hangers of the roadway
            if not i:
                continue
            p, plo, phi = xs[i - 1], low_chord(xs[i - 1]), top_chord(xs[i - 1])
            b.beam((p, y, phi), (x, y, hi), .8, .66)
            b.beam((p, y, plo), (x, y, lo), .7, .6)
            for k in (.3, -.3):                                                                 # flanges catch the light
                b.beam((p, y - .38, phi + k * 1.4), (x, y - .38, hi + k * 1.4), .1, .1)
            # the K: from half way up the taller post to both ends of the next
            tall = i if hi - lo > phi - plo else i - 1
            low = 2 * i - 1 - tall
            xt, xl = xs[tall], xs[low]
            mid = (xt, y, (top_chord(xt) + low_chord(xt)) / 2)
            if top_chord(xt) - low_chord(xt) > 9:
                for z in (top_chord(xl), low_chord(xl)):
                    laced(b, mid, (xl, y, z), .62, .42, .12, 1.2)
                m2 = ((xt + xl) / 2, y, (top_chord(xt) + top_chord(xl)) / 2)
                q = ((xt + xl) / 2, y, (mid[2] + top_chord(xl)) / 2)
                b.beam(m2, q, .2)
                q2 = ((xt + xl) / 2, y, (mid[2] + low_chord(xl)) / 2)
                b.beam(q2, ((xt + xl) / 2, y, (low_chord(xt) + low_chord(xl)) / 2), .2)
                b.beam(q, q2, .16)
            else:
                laced(b, (xt, y, top_chord(xt)), (xl, y, low_chord(xl)), .55, .4, .12, 1.2)
    # between the two trusses
    for i, x in enumerate(xs):
        hi = top_chord(x)
        b.beam((x, -3.9, hi), (x, 3.9, hi), .4)
        if hi - DECK > 12:
            z = (hi + low_chord(x)) / 2
            b.beam((x, -3.9, z), (x, 3.9, z), .3)
            b.beam((x, -3.9, hi), (x, 3.9, z), .2)
            b.beam((x, 3.9, hi), (x, -3.9, z), .2)
        if i:
            p = xs[i - 1]
            b.beam((p, -3.9, top_chord(p)), (x, 3.9, hi), .22)
            b.beam((p, 3.9, top_chord(p)), (x, -3.9, hi), .22)
    # towers
    for s in (-1, 1):
        x = s * HALF
        for y in (-3.9, 3.9):
            laced(b, (x, y, 3.4), (x, y, TOWER + .6), 2.1, 1.1, .5, .75)
            for q in (-1, 1):
                laced(b, (x + q * 3.6, y, 3.4), (x + q * .7, y, TOWER - 7), .85, .7, .2, .9)
            for z in np.arange(6, TOWER - 7, 4.4):
                w = 3.6 - 2.9 * (z - 3.4) / (TOWER - 10.4)
                b.beam((x - w, y, z), (x + w, y, z), .32, .4)
                b.beam((x - w, y, z), (x, y, z + 4.4), .2)
                b.beam((x + w, y, z), (x, y, z + 4.4), .2)
            b.box(x, y, TOWER + .4, 3.1, 1.7, .5)
            b.box(x, y, TOWER + .9, 1.7, 1.2, 1.0, taper=.5)
            b.beam((x, y, TOWER + 1.8), (x, y, TOWER + 3.2), .12)
        for z in np.arange(DECK + 6, TOWER - 3, 4.6):
            b.beam((x, -3.9, z), (x, 3.9, z), .45)
            b.beam((x, -3.9, z), (x, 3.9, z + 4.6), .3)
            b.beam((x, 3.9, z), (x, -3.9, z + 4.6), .3)
        b.beam((x, -3.9, TOWER), (x, 3.9, TOWER), .9)
    # the roadway: girders, stringers, footpaths and railings
    far = 190
    for y in (-6.1, 6.1):
        b.box(0, y, DECK - .75, 2 * far, .22, .95)
        for z in (.35, .62, .9):
            b.beam((-far, y, DECK + z), (far, y, DECK + z), .05)
        for x in np.arange(-far, far, .95):
            b.beam((x, y, DECK + .1), (x, y, DECK + .95), .07)
    for x in np.arange(-far, far, 2.9):
        b.box(x, 0, DECK - 1.25, .28, 12, 1.0)
        b.beam((x, -6.1, DECK - .75), (x + 2.9, -6.1, DECK + .15), .08)
    for y in (-3, 0, 3):
        b.box(0, y, DECK - 1.0, 2 * far, .25, .7)
    bridge = [b.build("truss", place)]

    r = Batch(dark, stone)
    r.box(0, 0, DECK - .3, 2 * far, 12.1, .3, 0, tint("#4A4A4C"))
    for s in (-1, 1):                                                                           # masonry piers, wet at the waterline
        x = s * HALF
        r.box(x, 0, -2, 13.4, 16.6, 3.0, 1, tint("#4C4438"))
        r.box(x, 0, .6, 12.6, 15.8, 2.0, 1, tint("#8E7C66"), .985)
        r.box(x, 0, 2.6, 13.2, 16.4, .45, 1, tint("#A8977E"))
        for y in (-3.9, 3.9):
            r.box(x, y, 3.0, 9.4, 3.4, .7, 1, tint("#9A8A74"), .9)
        for k in range(3):
            for i in range(9):
                w = 12.5 / 9
                r.box(x - 6.25 + (i + .5 + .5 * (k % 2)) * w - .25 * w, -7.9, .68 + k * .62, w * .95, .12, .57, 1, tint("#94826A", rnd.uniform(.72, 1.15)))
        for e in (1.35, 1.9, 2.5):                                                               # the approaches stand on bents
            q = s * (HALF + (END - HALF) * e)
            r.box(q, 0, -1, 2.4, 11, DECK - .2, 1, tint("#8A7C6A"))
    for _ in range(420):                                                                        # people crossing on foot
        x, h = rnd.uniform(-150, 150), rnd.uniform(.42, .5)
        r.box(x, rnd.choice((-5.6, -5.2, -4.8)), DECK, .17, .13, h * .84, 0, tint(rnd.choice(("#C8452E", "#E8E2D4", "#2E4A7A", "#D89A2A", "#3E6A4A", "#8A2A5A", "#3A3A42", "#C8B8A0")), .8))
        r.box(x, rnd.choice((-5.6, -5.2)), DECK + h * .84, .09, .09, .09, 0, tint("#3A2418"))
    bridge.append(r.build("roadway", place))
    return bridge


def traffic(air, look, place):
    """Yellow taxis, buses and cars; the pattern repeats, so the film loops while they keep moving."""
    rnd, period = random.Random(3), 21.0
    glow = look["lamps"] > 0
    paint, glass = painted("cars", air, .3, .1, .15), painted("carglass", air, .1, 0, 0)
    head, tail = painted("head", air, emit=30 if glow else 1.2, dirt=0), painted("tail", air, emit=14 if glow else .6, dirt=0)
    lanes = []
    for y, way in ((-2.6, 1), (-1.0, 1), (1.0, -1), (2.6, -1)):
        b, x, pattern = Batch(paint, glass, head, tail), 0.0, []
        while x < period - 3.6:
            kind = rnd.choice(("taxi", "taxi", "bus", "car", "car", "mini"))
            pattern.append((x + rnd.uniform(0, .6), kind, rnd.choice(("#E8E8E4", "#8A8E94", "#20242C", "#A02020", "#C8CCD0"))))
            x += 4.6 if kind == "bus" else 3.0
        for lap in range(-7, 7):
            for at, kind, col in pattern:
                x = at + lap * period
                n, h, c = {"taxi": (1.25, .42, "#F2B705"), "car": (1.2, .42, col), "bus": (2.9, .95, "#2E5FA8"), "mini": (2.0, .8, "#B03A20")}[kind]
                if h < .5:
                    b.box(x, y, DECK + .12, n, .5, h * .5, 0, tint(c))
                    b.box(x - .03 * way, y, DECK + .12 + h * .5, n * .55, .46, h * .5, 1, tint("#20282E"), .82)
                    b.box(x - .03 * way, y, DECK + .12 + h, n * .42, .38, .03, 0, tint(c))
                else:
                    b.box(x, y, DECK + .14, n, .72, h, 0, tint(c))
                    b.box(x, y, DECK + .14 + h * .5, n * .96, .74, h * .3, 1, tint("#1C2226"))
                    b.box(x, y, DECK + .14 + h * .84, n, .75, h * .1, 0, tint("#EDE6D6"))
                for q in (-.3, .3):
                    b.box(x + q * n, y, DECK, .24, .54, .24, 1, tint("#101010"))
                for q in (-.17, .17):
                    b.box(x + way * n / 2, y + q, DECK + .3, .05, .1, .08, 2, tint("#FFE9C0"))
                    b.box(x - way * n / 2, y + q, DECK + .3, .05, .1, .08, 3, tint("#FF2010"))
        o = b.build("lane")
        lanes.append((o, way))

    def pose(t):
        for o, way in lanes:
            o.matrix_world = place @ Matrix.Translation((way * period * t, 0, 0))
    return pose


def lights(air, look, place):
    """Street lamps, and after dark the bridge washed from below in saffron, white and green, as on Independence Day."""
    on = look["lamps"]
    pole, bulb = painted("poles", air, .5, .4, .2), painted("bulbs", air, emit=26 * on + .2, dirt=0, haze=.4)
    b = Batch(pole, bulb)
    for x in np.arange(-170, 171, 7.3):
        for y in (-4.55, 4.55):
            s = 1 if y > 0 else -1
            b.beam((x, y, DECK), (x, y, DECK + 2.3), .08, m=0, color=tint("#6A6E70"))
            b.beam((x, y, DECK + 2.3), (x, y - .6 * s, DECK + 2.5), .06, m=0, color=tint("#6A6E70"))
            b.box(x, y - .6 * s, DECK + 2.4, .34, .16, .09, 1, tint("#FFD9A0"))
    b.build("lamps", place)
    if not on:
        return
    n = 24
    for i in range(n):
        x = -END + 2 * END * (i + .5) / n
        c = ("#FF5A08", "#FFEBD0", "#12C85A")[i * 3 // n]
        for y in (-5.4, 5.4):
            li = bpy.data.lights.new("wash", "SPOT")
            li.energy, li.color, li.spot_size, li.spot_blend, li.shadow_soft_size = 7600 * on * (.6 + (top_chord(x) - DECK) / 26), rgb(c)[:3], math.radians(74), .8, .25
            o = bpy.data.objects.new("wash", li)
            bpy.context.collection.objects.link(o)
            o.location = place @ Vector((x, y * 1.9, DECK + 1.2))
            aim(o, place @ Vector((x, 0, max(DECK + 9, top_chord(x) * .8))))


# ------------------------------------------------------------------ the far bank
WALLS = ("#D9C7A2", "#C9A877", "#B98A6A", "#E2D8C4", "#C4B8A4", "#B7C0B4", "#D4B49A", "#A86A50", "#CDBFA0", "#BFC6C8", "#DCC08A", "#C99A8A")


def facade(b, rnd, x, y, w, d, floors, wall, lit, style, z0=2.0):
    """One building, seen from the river: openings, ledges, balconies, and the clutter of the roof."""
    fh = {"old": 1.25, "flat": .92, "tower": .95}[style]
    h, front = floors * fh + .3, y - d / 2
    c, pale, shade = tint(wall, rnd.uniform(.85, 1.1)), tint(wall, 1.22), tint(wall, .7)
    b.box(x, y, z0, w, d, h, 0, c)
    bays = max(2, int(w / {"old": 1.25, "flat": 1.15, "tower": 1.0}[style]))
    bw = w / bays
    balcony = [style == "flat" and rnd.random() < .45 for _ in range(bays)]
    shutter = tint(rnd.choice(("#2F5B45", "#3A4E5A", "#5A3A28", "#4A6A5A")))
    for f in range(floors):
        z = z0 + .3 + f * fh
        if style == "old":
            b.box(x, front - .06, z - .1, w + .12, .16, .1, 0, pale)
        elif style == "flat" and rnd.random() < .8:
            b.box(x, front - .1, z + fh * .82, w, .26, .06, 0, shade)
        for i in range(bays):
            u = x - w / 2 + (i + .5) * bw
            if rnd.random() < .06:
                continue
            on = rnd.random() < lit
            m, g = (2, tint(rnd.choice(("#FFC27A", "#FFD9A6", "#FFB060", "#E8F0FF", "#FFE2B8")), rnd.uniform(.35, 1))) if on else (1, tint("#1E2A30", rnd.uniform(.6, 1.6)))
            ww, wh = bw * {"old": .42, "flat": .55, "tower": .74}[style], fh * {"old": .66, "flat": .55, "tower": .62}[style]
            b.quad([(u - ww / 2, front - .03, z + .16), (u + ww / 2, front - .03, z + .16), (u + ww / 2, front - .03, z + .16 + wh), (u - ww / 2, front - .03, z + .16 + wh)], m, g)
            if style == "old":
                for s in (-1, 1):                                                                # louvred shutters, half of them open
                    q = ww * (.42 if rnd.random() < .5 else .7)
                    b.box(u + s * q, front - .05, z + .16, ww * .36, .05, wh, 0, shutter)
                b.box(u, front - .07, z + .18 + wh, ww * 1.7, .14, .08, 0, pale)
            elif style == "flat":
                if balcony[i]:
                    b.box(u, front - .36, z - .02, bw * .92, .72, .08, 0, shade)
                    for k in range(7):
                        b.beam((u - bw * .44 + bw * .88 * k / 6, front - .7, z), (u - bw * .44 + bw * .88 * k / 6, front - .7, z + .36), .035, m=0, color=tint("#4A4A48"))
                    b.beam((u - bw * .45, front - .7, z + .37), (u + bw * .45, front - .7, z + .37), .05, m=0, color=tint("#4A4A48"))
                    if rnd.random() < .5:                                                        # washing
                        for k in range(3):
                            b.box(u + (k - 1) * bw * .25, front - .73, z + .08, bw * .18, .02, .28, 0, tint(rnd.choice(("#C8402A", "#E8E4DA", "#2A5A9A", "#E0A030", "#8A3A6A"))))
                elif rnd.random() < .22:
                    b.box(u + ww * .8, front - .14, z + .1, .24, .22, .17, 0, tint("#D8D8D4"))      # air conditioner
            else:
                b.box(u, front - .02, z + .12, .05, .06, fh * .8, 0, pale)
        if style == "old" and floors > 2:
            for i in range(bays + 1):
                b.box(x - w / 2 + i * bw, front - .06, z, .14, .13, fh, 0, pale)
    top = z0 + h
    b.box(x, front, top, w + .1, .12, .34, 0, pale)
    for s in (-1, 1):
        b.box(x + s * w / 2, y, top, .12, d, .34, 0, c)
    if style != "tower" or rnd.random() < .6:
        b.box(x + rnd.uniform(-.25, .25) * w, y, top, rnd.uniform(1, 1.8), 1.6, rnd.uniform(.7, 1.0), 0, c)
        for _ in range(rnd.randint(0, 3)):
            b.tube(x + rnd.uniform(-.4, .4) * w, y + rnd.uniform(-.2, .3) * d, top + .1, .26, .5, 0, tint(rnd.choice(("#17181A", "#17181A", "#D8D8D2"))))
        if rnd.random() < .4:
            q = x + rnd.uniform(-.4, .4) * w
            b.beam((q, y, top), (q, y, top + rnd.uniform(1, 2.4)), .05, m=0, color=tint("#55565A"))
    return top


def station(b, x, y, lit, rnd, z0=2.0):
    """Howrah Station: red brick, cream bands, round arches and square towers."""
    brick, cream, slate = tint("#94402C"), tint("#E2CFA8"), tint("#4A4E54")
    w, front = 44, y - 4

    def arch(u, z, aw, ah, m, g):
        n = 6
        ring = [(u + aw / 2 * math.cos(math.pi * i / n), front - .2, z + ah - aw / 2 + aw / 2 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        b.quad([(u - aw / 2, front - .2, z), (u + aw / 2, front - .2, z), (u + aw / 2, front - .2, z + ah - aw / 2), (u - aw / 2, front - .2, z + ah - aw / 2)], m, g)
        for i in range(n):
            b.quad([ring[i], ring[i + 1], (u, front - .2, z + ah - aw / 2), (u, front - .2, z + ah - aw / 2)], m, g)

    b.box(x, y, z0, w, 8, 4.6, 0, brick)
    for z in (0, 1.95, 2.1, 4.3, 4.6):
        b.box(x, y, z0 + z, w + .3, 8.3, .11, 0, cream)
    for i in range(34):
        u = x - w / 2 + (i + .5) * w / 34
        for z, ah in ((.25, 1.5), (2.4, 1.6)):
            on = rnd.random() < lit * 1.6
            b.box(u, front - .02, z0 + z - .08, 1.0, .24, ah + .22, 0, cream)
            arch(u, z0 + z, .66, ah, 2 if on else 1, tint("#FFC880" if on else "#1C2226", rnd.uniform(.7, 1.1)))
    for u, h, s in ((-22, 7.4, 3.2), (-8.6, 9.6, 3.4), (8.6, 9.6, 3.4), (22, 7.4, 3.2)):
        b.box(x + u, y - 1.6, z0, s, 6.4, h, 0, brick)
        for z in (4.6, h - 2.4, h - .15):
            b.box(x + u, y - 1.6, z0 + z, s + .4, 6.8, .18, 0, cream)
        for q in (-.7, .7):
            b.quad([(x + u + q - .3, y - 4.84, z0 + h - 2.0), (x + u + q + .3, y - 4.84, z0 + h - 2.0), (x + u + q + .3, y - 4.84, z0 + h - .6), (x + u + q - .3, y - 4.84, z0 + h - .6)], 1, tint("#1C2226"))
        b.tube(x + u, y - 1.6, z0 + h, s * .42, 1.0, 0, cream, 14)
        b.tube(x + u, y - 1.6, z0 + h + 1.0, s * .46, 1.1, 0, slate, 14, .1)
    b.box(x, y, z0 + 4.7, w - 6, 6.5, 1.1, 0, slate, .82)


def temple(b, x, y, z0=1.6):
    """A Bengali temple with curved cornices, tier upon tier."""
    wall, roof = tint("#EFE6D4"), tint("#C2452A")
    z = z0
    for w, h in ((4.4, 2.4), (3.2, 1.5), (2.0, 1.3)):
        b.box(x, y, z, w, w, h, 0, wall)
        for q in np.linspace(-.32, .32, 3):
            b.quad([(x + (q - .09) * w, y - w / 2 - .03, z + .1), (x + (q + .09) * w, y - w / 2 - .03, z + .1), (x + (q + .09) * w, y - w / 2 - .03, z + h * .72), (x + (q - .09) * w, y - w / 2 - .03, z + h * .72)], 1, tint("#3A2A22"))
        b.box(x, y, z + h, w * 1.16, w * 1.16, .16, 0, roof)
        b.box(x, y, z + h + .16, w * 1.1, w * 1.1, w * .2, 0, roof, .68)
        z += h + .16 + w * .2
    b.tube(x, y, z - .1, .5, 1.9, 0, roof, 12, .08)
    b.beam((x, y, z + 1.6), (x, y, z + 2.8), .06, m=0, color=tint("#E8B04A"))


def foliage(rnd, air, shade):
    """Trees with every clump of leaves modelled: a few kinds, used many times."""
    bark = painted("bark", air, .9, 0, .5)
    leaf = mat("leaf", WHITE, .6)
    nt = leaf.node_tree
    N, L = nt.nodes, nt.links
    at, tr, mix = N.new("ShaderNodeVertexColor"), N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeMixShader")
    at.layer_name = "tint"
    N["Principled BSDF"].inputs["Specular IOR Level"].default_value = .25
    L.new(at.outputs[0], N["Principled BSDF"].inputs["Base Color"])
    L.new(at.outputs[0], tr.inputs[0])
    mix.inputs[0].default_value = .35
    L.new(N["Principled BSDF"].outputs[0], mix.inputs[1])
    L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs[0])
    air.over(leaf)
    g, kinds = np.random.default_rng(5), []

    def leaves(b, at, size, col):
        n = len(at)
        a, e = g.normal(size=(n, 3)), g.normal(size=(n, 3))
        a /= np.linalg.norm(a, axis=1)[:, None]
        e = np.cross(a, e)
        e /= np.linalg.norm(e, axis=1)[:, None]
        s = (size * g.uniform(.6, 1.3, n))[:, None]
        v = np.stack((at - a * s, at - e * s * .55, at + a * s, at + e * s * .55), 1).reshape(-1, 3)
        b.v.append(v)
        b.f.append(np.arange(4 * n).reshape(-1, 4) + b.n)
        b.m.append(np.ones(n))
        base = np.array(rgb(col))
        c = np.tile(base, (n, 1)) * g.uniform(.55, 1.5, n)[:, None]
        c[:, 3] = 1
        b.c.append(c)
        b.n += 4 * n

    for col, tall, wide, lobes in (("#3E5A22", 1.0, 1.0, 11), ("#2F4A1E", 1.25, .85, 12), ("#4C6428", .8, 1.25, 12), ("#38541F", 1.05, 1.1, 14), ("#56692E", .95, .9, 9)):
        b = Batch(bark, leaf)
        b.tube(0, 0, -.1, .11, .5 * tall, 0, tint("#5A4632"), 8, .07)
        for _ in range(lobes):
            a, q, z = rnd.uniform(0, TAU), rnd.uniform(.05, .42) * wide, rnd.uniform(.36, .92) * tall
            c, r = np.array((q * math.cos(a), q * math.sin(a), z)), rnd.uniform(.15, .27)
            b.beam((0, 0, .35 * tall), c, .03, m=0, color=tint("#4A3A2A"))
            d = g.normal(size=(620, 3))
            d /= np.linalg.norm(d, axis=1)[:, None]
            leaves(b, c + d * (r * g.uniform(.55, 1.08, 620) ** .5)[:, None] * (1.1, 1.1, .8), .034, col)
        kinds.append(b.build("tree"))
    b = Batch(bark, leaf)                                                                         # coconut palm
    for i in range(8):
        b.beam((.012 * i * i / 8, 0, i * .13), (.012 * (i + 1) ** 2 / 8, 0, (i + 1) * .13 + .01), .045, m=0, color=tint("#7A6A56"))
    for i in range(17):
        a, up = TAU * i / 17 + rnd.uniform(-.1, .1), rnd.uniform(-.1, .55)
        k = np.linspace(.03, 1, 60)
        spine = np.stack((.1 + .42 * k * math.cos(a), .42 * k * math.sin(a), 1.06 + up * .4 * k - .36 * k ** 2), 1)
        leaves(b, np.repeat(spine, 3, 0) + g.normal(size=(180, 3)) * .012, .04, "#4A6A2A")
    palm = b.build("palm")
    for k in (*kinds, palm):
        k.location = (0, -5000, 0)

    def plant(x, y, z, s, palmy=False):
        src = palm if palmy else rnd.choice(kinds)
        o = bpy.data.objects.new("plant", src.data)
        bpy.context.collection.objects.link(o)
        o.location, o.scale, o.rotation_euler = (x, y, z), (s * rnd.uniform(.9, 1.2), s, s * rnd.uniform(.85, 1.15)), (0, 0, rnd.uniform(0, TAU))
    return plant


def bank(air, look):
    """The far side of the river: ghats, the station, a temple, houses, towers in the haze, and trees between them."""
    rnd, on = random.Random(21), look["lamps"]
    lit = min(.5, .34 * on) if on else 0
    wall, glass = painted("walls", air, .88, 0, .62, (.7, .7, .16), "#4A4034", spec=.2), painted("panes", air, .12, 0, 0, haze=1)
    glow = painted("lit", air, emit=5.5 * on, dirt=0, haze=.7)
    b = Batch(wall, glass, glow)
    y0 = 208
    b.box(0, y0 + 300, -1, 1400, 600, 3.0, 0, tint("#6A5F4C"))
    b.box(0, y0 + .1, -1, 1400, .4, 3.5, 0, tint("#8A7A64"))
    for x in np.arange(-330, 330, 3.2):
        b.box(x, y0 - .2, -1, .35, .4, 3.3, 0, tint("#75664F", rnd.uniform(.8, 1.1)))
    for x in np.arange(-330, 330, 1.1):
        b.beam((x, y0, 2.5), (x, y0, 2.95), .05, m=0, color=tint("#5A5C5C"))
    b.beam((-330, y0, 2.95), (330, y0, 2.95), .07, m=0, color=tint("#5A5C5C"))
    for x, w in ((-96, 22), (-34, 26), (22, 20), (66, 24), (124, 24)):                              # bathing ghats
        for i in range(9):
            b.box(x, y0 - 4.2 + i * .5, -.5, w, 1.0, .75 + i * .26, 0, tint("#A08C70", .8 + .03 * i))
        for s in (-1, 1):                                                                       # with a pavilion on either side
            u = x + s * (w / 2 + 1.3)
            b.box(u, y0 - 1.6, -.5, 2.6, 4.4, 3.0, 0, tint("#B8A488"))
            for p in (-.9, .9):
                for q in (-1.2, 1.2):
                    b.tube(u + p, y0 - 1.6 + q, 2.5, .11, 1.7, 0, tint("#E6DCC8"), 8)
            b.box(u, y0 - 1.6, 4.2, 2.5, 3.2, .18, 0, tint("#E6DCC8"))
            b.box(u, y0 - 1.6, 4.38, 2.2, 2.9, .9, 0, tint("#B8482C"), .3)
        for _ in range(int(w * 1.7)):
            i, h = rnd.randrange(9), rnd.uniform(.38, .48)
            u, v = x + rnd.uniform(-.48, .48) * w, y0 - 4.4 + i * .5
            c = tint(rnd.choice(("#D8452E", "#F0E8DA", "#2E5A9A", "#E8A02A", "#3E7A4A", "#B02A6A", "#E8E0D0", "#6A4A8A")))
            b.box(u, v, .25 + i * .26, .19, .14, h * .82, 0, c, .75)
            b.box(u, v, .25 + i * .26 + h * .82, .1, .1, .1, 0, tint("#3A2418"))
    station(b, -34, 244, lit, rnd)
    temple(b, 41, 218)
    temple(b, -118, 220)
    taken = [(-58.5, -9.5)]
    for row, (y, floors, share) in enumerate(((226, (2, 4), .55), (238, (3, 6), .9), (256, (4, 9), 1), (285, (6, 13), 1))):
        x = -230.0 - 30 * row
        while x < 230 + 30 * row:
            w = rnd.uniform(5, 12)
            free = not any(p < x + w and x < q for p, q in taken) or y > 250
            if free and rnd.random() < share:
                style = "old" if rnd.random() < (.75, .5, .2, 0)[row] else "flat"
                facade(b, rnd, x + w / 2, y + rnd.uniform(-2, 2), w, 8, rnd.randint(*floors), rnd.choice(WALLS), lit, style)
            x += w + rnd.choice((.05, .05, .3, 1.5, 3))
    for x, f, y in ((-150, 26, 420), (-128, 31, 430), (-88, 24, 400), (-22, 34, 460), (-8, 30, 470), (34, 27, 410), (74, 36, 450), (92, 30, 455), (150, 28, 420), (190, 33, 440)):
        facade(b, rnd, x, y, rnd.uniform(11, 15), 11, f, rnd.choice(("#C8CCCE", "#D8D0C0", "#B8BEC4", "#CDB8A0")), lit * .8, "tower")
    for x in (-68, 5, 100):                                                                       # chimneys of the old mills
        b.tube(x, 262, 2, .9, 17, 0, tint("#8A4632"), 14, .6)
        b.tube(x, 262, 18.6, .75, .5, 0, tint("#C8B090"), 14)
    b.build("bank")

    lamp, bulb = painted("bankpoles", air, .5, .3, .2), painted("bankbulbs", air, emit=34 * on + .2, dirt=0, haze=.4)
    p = Batch(lamp, bulb)
    for x in np.arange(-200, 201, 9.7):
        p.beam((x, y0 + 1.4, 2), (x, y0 + 1.4, 4.4), .08, m=0, color=tint("#4A4E50"))
        p.box(x, y0 + 1.2, 4.35, .26, .26, .2, 1, tint(rnd.choice(("#FFC070", "#FFE0B0", "#FFC070"))))
    p.build("banklamps")

    plant = foliage(rnd, air, look)
    for _ in range(150):
        x = rnd.uniform(-210, 210)
        if -57 < x < -11 and rnd.random() < .7:
            continue
        plant(x, rnd.uniform(y0 + 2.5, y0 + 13), 2, rnd.uniform(3.6, 7.2))
    for _ in range(90):
        plant(rnd.uniform(-240, 240), rnd.uniform(230, 280), 2, rnd.uniform(5, 9))
    for _ in range(34):
        plant(rnd.uniform(-210, 210), rnd.uniform(y0 + 2, y0 + 14), 2, rnd.uniform(5, 8), True)


def boats(air, look):
    """Country boats with bamboo hoods, and the ferry."""
    on = look["lamps"]
    wood, bulb = painted("wood", air, .7, 0, .5, (1, 1, 1), "#1C140E"), painted("boatlight", air, emit=24 * on + .1, dirt=0)
    glass = painted("boatglass", air, .1, 0, 0)

    def nouka(hood="#A88A58"):
        b, n = Batch(wood, bulb, glass), 18
        rows = []
        for i in range(n + 1):
            u = 2 * i / n - 1
            w, keel, rim = .5 * (1 - abs(u) ** 2.6) + .03, .62 * abs(u) ** 3 - .12, .3 + .85 * abs(u) ** 2.7
            rows.append([(2.3 * u, -w, rim), (2.3 * u, -w * .62, keel), (2.3 * u, w * .62, keel), (2.3 * u, w, rim), (2.3 * u, 0, rim - .1)])
        for i in range(n):
            for j in range(4):
                b.quad([rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]], 0, tint("#3A281A", 1.4 if j == 3 else 1))
            b.quad([rows[i][4], rows[i + 1][4], rows[i + 1][0], rows[i][0]], 0, tint("#6A4C30"))
        k = 10
        for i in range(8):
            x0, x1 = -1.0 + .19 * i, -1.0 + .19 * (i + 1)
            for j in range(k):
                p = [(.44 * math.cos(math.pi * q / k), .26 + .62 * math.sin(math.pi * q / k)) for q in (j, j + 1)]
                b.quad([(x0, *p[0]), (x1, *p[0]), (x1, *p[1]), (x0, *p[1])], 0, tint(hood, .8 + .35 * (i % 2)))
        b.box(1.5, 0, .5, .16, .14, .42, 0, tint("#D8D0C0"))                                          # the boatman and his oar
        b.box(1.5, 0, .92, .1, .1, .11, 0, tint("#3A2418"))
        b.beam((1.45, -.1, .8), (2.5, -.9, -.1), .035, m=0, color=tint("#8A6A44"))
        b.box(.62, -.3, .62, .09, .09, .12, 1, tint("#FFB458"))
        return b.build("nouka")

    b = Batch(wood, bulb, glass)                                                                   # the ferry
    n = 16
    side = lambda u: 1.25 * (1 - max(0, abs(u) - .55) ** 1.7 * 3.2)                               # noqa: E731
    for i in range(n):
        u, v = 2 * i / n - 1, 2 * (i + 1) / n - 1
        for s in (-1, 1):
            a, c = side(u) * s, side(v) * s
            b.quad([(5.2 * u, a * .8, -.2), (5.2 * v, c * .8, -.2), (5.2 * v, c, .75), (5.2 * u, a, .75)], 0, tint("#1E4A7A"))
            b.quad([(5.2 * u, a * 1.01, .55), (5.2 * v, c * 1.01, .55), (5.2 * v, c * 1.02, .78), (5.2 * u, a * 1.02, .78)], 0, tint("#EDE8DC"))
        b.quad([(5.2 * u, -side(u), .75), (5.2 * v, -side(v), .75), (5.2 * v, side(v), .75), (5.2 * u, side(u), .75)], 0, tint("#7A6A54"))
    b.box(-.3, 0, 1.75, 7.8, 2.4, .09, 0, tint("#EDE8DC"))
    b.box(-.3, 0, 2.62, 6.2, 2.3, .08, 0, tint("#D8D4C8"))
    for x in np.arange(-4.0, 3.5, .74):
        for y in (-1.12, 1.12):
            b.beam((x, y, .75), (x, y, 1.75), .07, m=0, color=tint("#E8E4D8"))
            b.box(x + .37, y, 1.62, .1, .06, .06, 1, tint("#FFE2B0"))
    for z in (1.0, 1.18):
        b.beam((-4.1, -1.14, z), (3.5, -1.14, z), .04, m=0, color=tint("#E8E4D8"))
    b.box(2.0, 0, 1.84, 1.5, 1.6, .8, 0, tint("#EDE8DC"))
    b.box(2.02, 0, 2.12, 1.52, 1.62, .34, 2, tint("#1C2830"))
    b.tube(-1.6, 0, 1.84, .24, 1.5, 0, tint("#C24A22"), 12)
    r = random.Random(2)
    for _ in range(46):
        x, y = r.uniform(-4, 3.2), r.uniform(-.9, .9)
        b.box(x, y, .75, .17, .14, .4, 0, tint(r.choice(("#C8452E", "#E8E2D4", "#2E4A7A", "#D89A2A", "#3E6A4A", "#8A2A5A"))))
        b.box(x, y, 1.15, .1, .1, .1, 0, tint("#3A2418"))
    ferry = b.build("ferry")
    first = nouka()
    fleet = [(ferry, (-15, 128, .05), .06, 2.6), (first, (17, 82, 0), -.25, .9), (nouka("#8A7A5A"), (-37, 98, 0), .35, .8), (nouka("#6E7A66"), (42, 112, 0), .1, .7), (nouka(), (5, 170, 0), -.1, .6)]

    def pose(t):
        for i, (o, (x, y, z), turn, drift) in enumerate(fleet):
            a = TAU * (t + i / 5)
            o.location = (x + drift * math.sin(a), y, z + .05 * math.sin(2 * a))
            o.rotation_euler = (.03 * math.sin(a * 2 + 1), .012 * math.sin(a * 2), turn)
    return pose


# ------------------------------------------------------------------ the sky
def heavens(look):
    """Air that thickens to the horizon, clouds lit by the sun on one side, and the sun or moon at its real softness."""
    nt = world("#000000").node_tree
    N, L = nt.nodes, nt.links

    def node(kind, *inputs, out=0, **attrs):
        n = N.new(kind)
        for k, v in attrs.items():
            setattr(n, k, v)
        for i, v in enumerate(inputs):
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, n.inputs[i])
            elif v is not None:
                n.inputs[i].default_value = v
        return n.outputs[out]

    def ramp(fac, stops):
        n = N.new("ShaderNodeValToRGB")
        for i, (at, col) in enumerate(stops):
            e = n.color_ramp.elements[i] if i < 2 else n.color_ramp.elements.new(at)
            e.position, e.color = at, rgb(col)
        L.new(fac, n.inputs[0])
        return n.outputs[0]

    def m(op, a, b=None):
        return node("ShaderNodeMath", a, b, operation=op)

    def mix(k, a, b):
        n = N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        for name, v in (("Factor", k), ("A", a), ("B", b)):
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, n.inputs[name])
            else:
                n.inputs[name].default_value = v
        return n.outputs["Result"]

    def span(v, a, b, c=0.0, d=1.0):
        return node("ShaderNodeMapRange", v, a, b, c, d, interpolation_type="SMOOTHSTEP")

    def scaled(col, k):
        o = node("ShaderNodeVectorMath", rgb(col)[:3], operation="SCALE")
        L.new(k, o.node.inputs["Scale"])
        return o

    def plus(a, b):
        return node("ShaderNodeVectorMath", a, b, operation="ADD")

    az, el = math.radians(look["az"]), math.radians(look["elev"])
    sun = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    co = N.new("ShaderNodeTexCoord").outputs["Generated"]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(co, sep.inputs[0])
    x, y, z = sep.outputs
    s = look["sky"]
    base = ramp(z, [(0, s[0]), (1, s[4]), (.07, s[1]), (.2, s[2]), (.45, s[3])])
    dot = node("ShaderNodeVectorMath", co, tuple(sun), out="Value", operation="DOT_PRODUCT")
    ang = m("MULTIPLY", m("ARCCOSINE", m("MINIMUM", dot, .9999999)), 180 / math.pi)
    # clouds lie on a flat ceiling, so they shrink towards the horizon
    k = m("ADD", m("MAXIMUM", z, .0), .11)
    flat = node("ShaderNodeCombineXYZ", m("DIVIDE", x, k), m("DIVIDE", y, k), 0.0)

    def cloud(shift, scale, detail, stretch=(1, 1, 1), seed=0.0):
        p = node("ShaderNodeVectorMath", flat, tuple(shift), operation="ADD")
        p = node("ShaderNodeVectorMath", p, stretch, operation="MULTIPLY")
        n = N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["W"].default_value, n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = seed, scale, detail, .56
        n.inputs["Distortion"].default_value = .25
        L.new(p, n.inputs["Vector"])
        return n.outputs[0]
    seed, cover = look["seed"], look["cover"]
    toward = Vector((sun.x, sun.y, 0)).normalized() * .22
    here, there = cloud((0, 0, 0), .8, 12, (1, 1.35, 1), seed), cloud(toward, .8, 5, (1, 1.35, 1), seed)
    body = span(here, .62 - .2 * cover, .78 - .16 * cover)
    light = span(m("SUBTRACT", here, there), -.10, .12)
    thick = span(here, .6 - .12 * cover, .86 - .1 * cover)
    near = m("EXPONENT", m("MULTIPLY", ang, -.05))
    bright = m("MINIMUM", m("ADD", m("MULTIPLY", light, m("SUBTRACT", 1.0, m("MULTIPLY", thick, .55))), m("MULTIPLY", near, .55)), 1.0)
    color = mix(bright, rgb(look["cloud"][1]), rgb(look["cloud"][0]))
    veil = m("MULTIPLY", span(cloud((3, 1, 0), .5, 9, (.35, 1.9, 1), seed + 3), .48, .8), .42)         # thin high cloud, combed by the wind
    fade = span(z, .0, .09)
    sky = mix(m("MULTIPLY", veil, fade), base, rgb(look["cloud"][0]))
    sky = mix(m("MULTIPLY", m("MULTIPLY", body, .94), fade), sky, color)
    through = m("SUBTRACT", 1.0, m("MULTIPLY", m("MULTIPLY", body, fade), .8))
    # the disc, its glare, and the wide glow of the air around it
    col, power = look["disc"]
    r = look["radius"]
    disc = m("MULTIPLY", m("MULTIPLY", span(ang, r * 1.25, r * .8), power), through)
    if look["moon"]:                                                                              # the seas of the moon
        seas = node("ShaderNodeTexNoise", node("ShaderNodeVectorMath", co, (60 / r,) * 3, operation="MULTIPLY"))
        disc = m("MULTIPLY", disc, span(seas, .38, .6, .5, 1.0))
    glow, g1, g2 = look["glow"]
    out = plus(sky, scaled(glow, m("ADD", m("MULTIPLY", m("EXPONENT", m("MULTIPLY", ang, -.85)), g1), m("MULTIPLY", m("EXPONENT", m("MULTIPLY", ang, -.085)), g2))))
    out = plus(out, scaled(col, disc))
    if look["stars"]:
        vo = N.new("ShaderNodeTexVoronoi")
        vo.inputs["Scale"].default_value = 150
        L.new(co, vo.inputs["Vector"])
        sparkle = m("MULTIPLY", span(vo.outputs["Distance"], .07, .015), m("POWER", node("ShaderNodeSeparateColor", vo.outputs["Color"]), 5.0))
        out = plus(out, scaled("#E8EEFF", m("MULTIPLY", m("MULTIPLY", m("MULTIPLY", sparkle, span(z, .05, .3)), through), look["stars"])))
    bg = N["Background"]
    L.new(out, bg.inputs[0])
    bg.inputs[1].default_value = look["strength"]
    if look["sun"]:                                                                                # its light, from where it is seen
        li = bpy.data.lights.new("low sun", "SUN")
        li.energy, li.color, li.angle = look["sun"], rgb(look["disc"][0])[:3], math.radians(.6)
        li.specular_factor = 0                                                                      # the water already mirrors the disc
        o = bpy.data.objects.new("low sun", li)
        bpy.context.collection.objects.link(o)
        o.rotation_euler = sun.to_track_quat("Z", "Y").to_euler()


# az, elev, radius: the sun or moon in degrees; sky: from the horizon up; cloud: lit side, shaded side; glow: colour, glare, wide glow; sun: strength of its
# light on the scene; key: soft light from behind the viewer; air: colour and density of the haze; lamps: the lights of the city; seed: which clouds
HOURS = {
    "sunrise": dict(az=7, elev=4.2, radius=.62, sky=("#F2C08E", "#E8B79C", "#B9B0BE", "#7F98BC", "#4A6C9C"), cloud=("#FFD9B0", "#8E8398"), cover=.55, seed=2.1, disc=("#FFD08A", 40), moon=0, glow=("#FFA050", 2.2, .5),
                    sun=2.2, stars=0, key=("#FFDCC4", 1.0), fill=.8, lamps=.35, strength=.85, water="#0E262C", air=("#D9A98A", .00126)),
    "day": dict(az=-30, elev=30, radius=.5, sky=("#C6D8E2", "#A6C6DE", "#6FA2D0", "#3F78B8", "#234F90"), cloud=("#FFFFFF", "#8496AC"), cover=.95, seed=5.4, disc=("#FFFAF0", 60), moon=0, glow=("#FFF2D8", .8, .2),
                sun=3.0, stars=0, key=("#FFF4E0", 2.6), fill=.35, lamps=0, strength=.95, water="#12303A", air=("#A9C2D4", .0006)),
    "noon": dict(az=3, elev=11.4, radius=.55, sky=("#D6E4EA", "#B4D2E4", "#78B0DA", "#3E84C4", "#1F5A9E"), cloud=("#FFFFFF", "#94A6B8"), cover=.75, seed=9.7, disc=("#FFFFFF", 90), moon=0, glow=("#FFF8E4", 2.6, .5),
                 sun=3.4, stars=0, key=("#FFFFFF", 3.2), fill=.35, lamps=0, strength=1.0, water="#12343C", air=("#B6CCD8", .0006)),
    "afternoon": dict(az=-8.5, elev=9.4, radius=.6, sky=("#F6CE86", "#F0CF96", "#C2C4B4", "#7AA2C4", "#3F72A6"), cloud=("#FFF2D2", "#A08C80"), cover=.68, seed=3.3, disc=("#FFE8A8", 60), moon=0, glow=("#FFC868", 2.4, .6),
                      sun=3.2, stars=0, key=("#FFE0A8", 2.2), fill=.55, lamps=0, strength=.9, water="#1A3230", air=("#DDB878", .0008)),
    "evening": dict(az=-1.5, elev=6.2, radius=.72, sky=("#F0803A", "#E07A4A", "#A8646E", "#54507E", "#232C5A"), cloud=("#FFA45C", "#5E4A62"), cover=.66, seed=6.2, disc=("#FFB25A", 36), moon=0, glow=("#FF7A28", 2.0, .55),
                    sun=1.8, stars=0, key=("#FFB890", .35), fill=.9, lamps=.8, strength=.8, water="#081A1E", air=("#B8623E", .00118)),
    "night": dict(az=-3, elev=9.6, radius=.62, sky=("#3A4258", "#28324C", "#172140", "#0D1530", "#070C1E"), cloud=("#66749A", "#1A2238"), cover=.5, seed=8.8, disc=("#FFF4DC", 5), moon=1, glow=("#A8BCE8", .28, .10),
                  sun=.22, stars=1.6, key=("#9DB4FF", .5), fill=.7, lamps=1.0, strength=.8, water="#040C14", air=("#262C3E", .00101)),
    "midnight": dict(az=9, elev=10.6, radius=.55, sky=("#1E2434", "#141A2C", "#0B1022", "#060A18", "#03050E"), cloud=("#38445E", "#0A0E1A"), cover=.4, seed=4.6, disc=("#E6ECFF", 4.5), moon=1, glow=("#7C94D8", .2, .06),
                     sun=.12, stars=3.2, key=("#7088E0", .25), fill=.45, lamps=1.0, strength=.8, water="#02070C", air=("#141824", .00101)),
}


def scenery(part):
    """Everything behind the name; returns the function that moves it."""
    look = HOURS[part]
    air = Air(*look["air"])
    heavens(look)
    place = Matrix.Translation((2, 152, 0)) @ Matrix.Rotation(math.radians(13), 4, "Z")               # seen at a slight angle, the left tower nearer
    howrah(air, look, place)
    lights(air, look, place)
    bank(air, look)
    moves = (traffic(air, look, place), boats(air, look))

    def pose(t):
        for f in moves:
            f(t)
    return pose
