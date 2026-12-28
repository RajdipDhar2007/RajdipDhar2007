"""A rooftop in Kolkata: a laptop with the projects on it, a clay cup of chai and a display with the ASCII portrait; plants, strings of bulbs, the old
quarter and Howrah Bridge behind. Kites fly in the morning, afternoon and evening; fireworks go up after dark.

    python scripts/render/rooftop.py [sunrise|day|noon|afternoon|evening|night|midnight ...] [--test [--full]]

One unit is a metre here; the city comes from kolkata.py, where one is three and a half.
"""
from __future__ import annotations
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from macbook import macbook  # noqa: E402
from kolkata import HOURS, Air, Batch, WALLS, facade, heavens, howrah, lights, painted, tint, traffic  # noqa: E402
from houses import FRONT, SECOND, aatchala, assorted, build, shikhara  # noqa: E402
from quarter import aged, areca, marigold, snake, temple, trees  # noqa: E402
from mathutils import Matrix  # noqa: E402

FRAMES, W, H = 72, 860, 800
K, GROUND = 3.5, -24.5                                       # metres in a unit of the city, and how far below the terrace the river lies
SUN = {"sunrise": 13, "day": -30, "noon": 14, "afternoon": 13, "evening": 13, "night": 14, "midnight": 14}
KITES, FIREWORKS = ("day", "afternoon", "evening"), {"night": 7, "midnight": 5}


def link(m, *pairs):
    for a, b in pairs:
        m.node_tree.links.new(a, b)


def grain(name, dark, light, scale, rough=.5, bump=.25):
    """Wood, plaster or clay: two colours mixed by stretched noise, with the same noise as relief."""
    m = mat(name, WHITE, rough)
    N = m.node_tree.nodes
    co, mp, no, ra, bu = (N.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise", "ValToRGB", "Bump"))
    mp.inputs["Scale"].default_value = scale
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Roughness"].default_value, no.inputs["Distortion"].default_value = 1, 10, .62, .5
    e = ra.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = .32, .68, rgb(dark), rgb(light)
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = bump, .004
    b = N["Principled BSDF"]
    link(m, (co.outputs["Object"], mp.inputs[0]), (mp.outputs[0], no.inputs["Vector"]), (no.outputs[0], ra.inputs[0]), (ra.outputs[0], b.inputs["Base Color"]), (no.outputs[0], bu.inputs["Height"]), (bu.outputs[0], b.inputs["Normal"]))
    return m


# ------------------------------------------------------------------ on the table
def outline(corners):
    """Where the corners of a screen fall in the picture, in pixels."""
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    return [[p.x * W, (1 - p.y) * H] for p in (world_to_camera_view(sc, sc.camera, o.matrix_world.translation) for o in corners)]


def chai(x, y, z):
    """A kulhad: the unglazed cup it is always served in, with steam."""
    clay, tea = grain("clay", "#8A4222", "#B4643A", (30, 30, 90), .85, .35), mat("tea", "#A8642E", .08, coat=1)
    cup = lathe([(0, 0), (.024, 0), (.026, .002), (.0275, .02), (.033, .05), (.0385, .076), (.0395, .08), (.0375, .082), (.0355, .078), (.030, .05), (.024, .008), (0, .006)], clay, 64)
    top = lathe([(0, .0665), (.0338, .0665)], tea, 48)
    kulhad = parent(empty((x, y, z)), cup, top)
    kulhad.scale = (1.18,) * 3
    m = bpy.data.materials.new("steam")
    m.use_nodes = True
    N = m.node_tree.nodes
    N.clear()
    out, vol, co, mv, no, ra, gr, a, b = (N.new("ShaderNode" + k) for k in ("OutputMaterial", "VolumePrincipled", "TexCoord", "Mapping", "TexNoise", "ValToRGB", "TexGradient", "Math", "Math"))
    no.noise_dimensions, gr.gradient_type, a.operation, b.operation = "4D", "SPHERICAL", "MULTIPLY", "MULTIPLY"
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 2.1, 3, 1.3
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .5, .72
    b.inputs[1].default_value = 75
    link(m, (co.outputs["Object"], mv.inputs[0]), (mv.outputs[0], no.inputs["Vector"]), (no.outputs[0], ra.inputs[0]), (co.outputs["Object"], gr.inputs[0]), (ra.outputs[0], a.inputs[0]),
         (gr.outputs[1], a.inputs[1]), (a.outputs[0], b.inputs[0]), (b.outputs[0], vol.inputs["Density"]), (vol.outputs[0], out.inputs["Volume"]))
    puff = prim("uv_sphere", m, radius=1, location=(x, y, z + .17), segments=24, ring_count=12)
    puff.scale = (.036, .036, .085)

    def pose(t):
        no.inputs["W"].default_value = .5 * math.sin(TAU * t)
        mv.inputs["Location"].default_value = (0, .2 * math.cos(TAU * t), -.8 * math.sin(TAU * t))
    return pose


def display(x, y, z):
    """The screen for the portrait in letters, framed in teak on a brass foot. Its picture is laid in when the film is encoded, so it stays sharp."""
    teak, brass = grain("teak", "#2E170B", "#74441F", (60, 60, 6), .35, .15), mat("foot", "#B98A3C", .28, metal=1)
    w, h = .305, .4406
    g, m = empty((x, y, z)), .030 + h / 2
    matte = mat("matte screen", "#000000", .6)                                    # an anti-glare screen gives nothing back
    matte.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .04
    s = screen_plane(w, h, matte)
    s.location = (0, -.0005, m)
    corners = [empty((a * w / 2, -.0006, m + b * h / 2)) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    kids = [s, *corners, box(0, .008, m, w + .004, .016, h + .004, mat("back", "#08080A", .5), .002)]
    for q in (-1, 1):
        kids += [box(q * (w / 2 + .007), .004, m, .014, .026, h + .028, teak, .003), box(0, .004, m + q * (h / 2 + .007), w, .026, .014, teak, .003)]
    kids += [box(0, .03, .013, .15, .11, .012, brass, .005), box(0, .022, .030, .06, .012, .045, brass, .003)]
    parent(g, *kids)
    g.rotation_euler = (math.radians(-5), 0, math.radians(-12))
    return corners


def table(z, glow):
    wood = grain("wood", "#3E2212", "#8A5632", (3, 42, 42), .42, .3)
    for i in range(7):                                                                   # planks
        box(0, -.36 + i * .125, z - .018, 1.7, .121, .036, wood, .004)
    lap, a = macbook()
    lap.scale, lap.location, lap.rotation_euler = (1.17,) * 3, (-.262, .025, z), (0, 0, math.radians(11))
    b = display(.325, .10, z)
    area((-.27, .02, z + .16), (-.25, -.12, z), .2, .35 * glow, "#C8D8FF").visible_glossy = False              # what the screens throw on the table
    area((.29, .02, z + .16), (.26, -.2, z), .2, .30 * glow, "#FFD0A0").visible_glossy = False
    return chai(.045, -.085, z), {"laptop": a, "ascii": b}


# ------------------------------------------------------------------ the terrace
def terrace(on):
    wall = grain("plaster", "#8A7A62", "#D2C09C", (2.2, 2.2, .8), .9, .5)
    cope = grain("cope", "#6E6252", "#A89A82", (4, 4, 4), .9, .5)
    box(0, 1.75, .27, 9, .16, .54, wall, .01)
    box(0, 1.75, .565, 9, .24, .05, cope, .012)
    box(0, 0, -.05, 9, 5, .1, cope)
    clay, soil = grain("pot", "#7E3A1E", "#B8683C", (14, 14, 14), .85, .3), mat("soil", "#2A1C12", .95)
    g = np.random.default_rng(12)

    def pot(x, s, y=1.75):
        parent(empty((x, y, .59)), lathe([(0, 0), (.075 * s, 0), (.105 * s, .15 * s), (.118 * s, .155 * s), (.118 * s, .185 * s), (.1 * s, .185 * s), (.095 * s, .16 * s)], clay, 48), lathe([(0, .165 * s), (.098 * s, .165 * s)], soil, 24))
        return x, y, .59 + .16 * s
    areca(g, *pot(-1.24, 1.15), 1.0)
    marigold(g, *pot(-.86, .82), 1.0)
    marigold(g, *pot(-.52, .62), .72, 9)
    snake(g, *pot(.98, .85), 1.0)
    marigold(g, *pot(1.28, .9), 1.05)
    # bulbs on two sagging wires between bamboo poles
    bamboo = grain("bamboo", "#7A5E32", "#C09A5C", (40, 40, 3), .5, .2)
    rods("poles", [((-1.42, 1.62, 0), (-1.42, 1.62, 2.75)), ((1.5, 1.62, 0), (1.5, 1.62, 2.75))], .021, bamboo, 14)
    wire, cap = mat("wire", "#101012", .5), mat("cap", "#1A1A1C", .4)
    glass = mat("bulb", "#FF9A3C", .15, emit=2.2 + 3.2 * on)
    out = []
    for (a, b, sag, n, p) in (((-1.42, 1.60, 2.55), (1.5, 1.60, 2.42), .33, 11, .3), ((-1.42, 1.60, 2.5), (.9, -.7, 2.15), .24, 8, 1.7)):
        at = lambda u: Vector(a).lerp(Vector(b), u) - Vector((0, 0, 4 * sag * u * (1 - u)))       # noqa: E731,B023
        pts = [at(i / 40) for i in range(41)]
        rods("wire", list(zip(pts, pts[1:])), .003, wire, 6)
        for i in range(n):
            q = at((i + .5) / n)
            g = empty(q)
            parent(g, lathe([(0, 0), (.011, 0), (.012, -.03), (.010, -.034)], cap, 16), lathe([(.009, -.032), (.013, -.045), (.022, -.066), (.024, -.082), (.017, -.1), (0, -.107)], glass, 24))
            if on and i % 2 == 0:
                li = bpy.data.lights.new("glow", "POINT")
                li.energy, li.color, li.shadow_soft_size = 4.5 * on, rgb("#FFA850")[:3], .03
                o = bpy.data.objects.new("glow", li)
                bpy.context.collection.objects.link(o)
                o.location, o.parent = (0, 0, -.13), g
            out.append((g, i * .13 + p))

    def pose(t):
        for g, p in out:
            g.rotation_euler = (.06 * math.sin(TAU * (t + p)), .05 * math.sin(TAU * (t + p + .3)), 0)
    return pose


def kites():
    """Paper kites as flown over the roofs: a diamond on a spine and a bent bow, with a small tail at the foot."""
    stick, thread = mat("stick", "#8A6A3A", .6), mat("thread", "#F4EEE0", .6)
    made = []
    for i, (c, x, y, z, s, tilt) in enumerate((("#FF6A10", -2.5, 11, 5.4, .62, -24), ("#FAF8F2", 1.0, 14, 6.6, .60, 14), ("#0A8A42", 3.5, 12, 4.6, .56, 28))):
        paper = mat("paper" + c, c, .7, emit=.6 if c == "#FAF8F2" else .25)
        nt = paper.node_tree
        tr, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")            # the low sun shines through it
        tr.inputs[0].default_value, mx.inputs[0].default_value = rgb(c), .7
        link(paper, (nt.nodes["Principled BSDF"].outputs[0], mx.inputs[1]), (tr.outputs[0], mx.inputs[2]), (mx.outputs[0], nt.nodes["Material Output"].inputs[0]))
        n, v, f = 12, [], []
        for j in range(n + 1):
            for k in range(n + 1):
                a, b = j / n, k / n                                                                        # a square stood on its corner, bowed back
                u, w = a - b, a + b - 1
                v.append((u, .16 * u * u, w * .92))
        for j in range(n):
            for k in range(n):
                q = j * (n + 1) + k
                f.append((q, q + 1, q + n + 2, q + n + 1))
        g = empty((x, y, z))
        bow = [Vector((u / 8, .16 * (u / 8) ** 2 - .006, .22 * (1 - (u / 8) ** 2))) for u in range(-8, 9)]
        parent(g, obj("kite", v, f, paper, True), rods("spine", [((0, -.006, -.92), (0, -.006, .92))], .008, stick, 6), rods("bow", list(zip(bow, bow[1:])), .007, stick, 6),
               obj("tail", [(0, 0, -.8), (-.2, 0, -1.12), (.2, 0, -1.12)], [(0, 1, 2)], paper))
        g.scale = (s,) * 3
        end = Vector((x * 1.6 + 2 - i * 2, y + 26, -3.5))
        line = [Vector((0, 0, 0)).lerp(end - Vector((x, y, z)), u / 24) - Vector((0, 0, 5 * (u / 24) * (1 - u / 24))) for u in range(25)]
        ln = rods("line", list(zip(line, line[1:])), .004, thread, 4)
        made.append((g, ln, Vector((x, y, z)), tilt, i / 3))

    def pose(t):
        for g, ln, at, tilt, p in made:
            a = TAU * (t + p)
            g.location = at + Vector((.55 * math.sin(a), 0, .28 * math.sin(2 * a + 1)))
            ln.location = g.location
            g.rotation_euler = (math.radians(12), math.radians(tilt + 13 * math.cos(a)), math.radians(8 * math.sin(a)))
    return pose


# ------------------------------------------------------------------ the city
def city(air, look):
    rnd, on = random.Random(23), look["lamps"]
    lit = min(.42, .34 * on) if on else 0
    M = Matrix.Translation((0, 0, GROUND)) @ Matrix.Scale(K, 4)
    street = GROUND + 2 * K
    glass, glow, plain = painted("panes", air, .1, 0, 0), painted("lit", air, emit=4 * on, dirt=0, haze=.7), painted("plain", air, .6, 0, .35, (1, 1, .4))
    old, roof = aged("plaster wall", air), aged("roof", air, 2, .55)
    mats = (old, glass, glow, plain, roof, aged("bricks", air, .28, .5))
    plant = trees(air)
    for y, turn, houses in ((41, -2, FRONT), (62, 2.5, SECOND)):
        b = Batch(*mats)
        for x, w, d, floors, design in houses:
            build(b, rnd, x, rnd.uniform(-.8, .8), 0, lit, w, d, floors, **design)
        b.build("street", Matrix.Translation((0, y, street)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))
    designs, gaps = assorted(rnd), {3: ((-31, -6), (27, 40))}
    for row, y in enumerate((82, 102, 123, 145, 168, 192), 2):
        b, half = Batch(*mats), .62 * y + 16
        x = -half
        while x < half:
            w, design = rnd.uniform(6.5, 14), next(designs)
            if not any(p < x + w and x < q for p, q in gaps.get(row, ())):
                build(b, rnd, x + w / 2, rnd.uniform(-1.5, 1.5), 0, lit, w, rnd.uniform(9, 12), rnd.choice((3, 4, 4, 5)) if abs(x + w / 2) < .4 * y else rnd.choice((4, 5, 6, 7)), **design)
            x += w + rnd.choice((.15, .5, 1.5, 3, 5))
        b.build("street", Matrix.Translation((0, y, street)) @ Matrix.Rotation(math.radians(rnd.uniform(-4, 4)), 4, "Z"))
    for y, n in ((51, 7), (72, 10), (92, 12), (113, 14), (134, 14), (157, 16), (180, 16)):
        for _ in range(n):
            plant(rnd, rnd.uniform(-.6, .6) * y, y, street, rnd.uniform(8, 14))
    b = Batch(*mats)
    aatchala(b, -15.8, 62, street, 1.06)                                                                        # mandirs between the houses
    shikhara(b, 5.6, 64, street, .84)
    temple(b, -19, 102, street)
    shikhara(b, 33, 104, street, 1.05, "#D9774A", "#F0DDBC")
    shikhara(b, -52, 104, street, 1.1, "#D8D0C0", "#C8764A")
    b.build("landmarks")
    b = Batch(painted("walls", air, .88, 0, .7, (.7, .7, .16), "#4A4034", spec=.2), glass, painted("lit far", air, emit=5 * on, dirt=0, haze=.7))
    b.box(0, 80, -1, 900, 160, 2.95, 0, tint("#5A5244"))
    v = 63.0
    while v < 152:                                                                                              # and the rest of the city
        x = -.62 * v - 8
        while x < .62 * v + 8:
            w = rnd.uniform(3.2, 6.2)
            fl = rnd.choice((3, 4, 4, 5, 5, 6, 7))
            top = facade(b, rnd, x + w / 2, v, w, 4.4, fl, rnd.choice(WALLS), lit, "old" if fl < 5 and rnd.random() < .4 else "flat")
            b.box(x + w / 2, v, top - .02, w * .97, 4.2, .04, 0, tint("#8E8474", rnd.uniform(.7, 1.1)))
            x += w + rnd.choice((.05, .1, .6, 1.6))
        v += 8.5
    for x, w, f in ((-96, 8, 24), (-84, 7, 19), (74, 8, 27), (88, 7, 21), (100, 9, 17)):                           # new towers beyond the old streets
        facade(b, rnd, x, 176, w, 7, f, rnd.choice(("#C8CCCE", "#D8D0C0", "#B8BEC4")), lit, "tower")
    b.build("roofs", M)
    for _ in range(170):
        v = rnd.uniform(200, 540)
        plant(rnd, rnd.uniform(-.62, .62) * v, v, street, rnd.uniform(10, 18))
    river = mat("river", look["water"], .12, ior=1.33)
    air.over(river)
    obj("river", [(-4000, 560, GROUND + .5), (4000, 560, GROUND + .5), (4000, 4000, GROUND + .5), (-4000, 4000, GROUND + .5)], [(0, 1, 2, 3)], river)
    far = Batch(painted("far walls", air, .88), glass)                                                                                   # the other bank
    for _ in range(170):
        x = rnd.uniform(-420, 420)
        far.box(x, 330 + rnd.uniform(0, 40), 0, rnd.uniform(4, 12), 6, rnd.choice((4, 5, 6, 7, 9, 14)), 0, tint(rnd.choice(WALLS), .8))
    far.build("bank", M)
    place = Matrix.Translation((-20, 800, GROUND)) @ Matrix.Rotation(math.radians(-17), 4, "Z") @ Matrix.Scale(K, 4)
    howrah(air, look, place)
    lights(air, look, place)
    for li in bpy.data.lights:
        if li.name.startswith("wash"):
            li.energy, li.shadow_soft_size = li.energy * K * K, li.shadow_soft_size * K
    return traffic(air, look, place)


def fireworks(count):
    """Shells that climb, burst and droop. Every spark is a short streak that thins out as it dies; the scene is lit by each burst."""
    g = np.random.default_rng(31)
    tones = ("#FF7A18", "#FFF2DC", "#20E070", "#FFC24A")
    shells = []
    for i in range(count):
        n = 300
        d = g.normal(size=(n, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        d *= g.uniform(.86, 1.0, n)[:, None]
        at = np.array(((-150, -62, 28, 148, -108, 66, -18)[i % 7], 420 + 30 * (i % 3), (112, 140, 122, 146, 158, 100, 104)[i % 7]), float)
        c = tones[(0, 1, 2, 3, 2, 0, 1)[i % 7]]
        spark, core = mat(f"spark{i}", c, emit=16), mat(f"core{i}", "#FFE8C0", emit=30)
        verts = [(0, 0, 0)] * (4 * n + 4)
        o = obj("shell", verts, [tuple(range(4 * k, 4 * k + 4)) for k in range(n + 1)], spark)
        o.data.materials.append(core)
        o.data.polygons[n].material_index = 1
        li = bpy.data.lights.new("burst", "POINT")
        li.color, li.shadow_soft_size = rgb(c)[:3], 12
        lo = bpy.data.objects.new("burst", li)
        bpy.context.collection.objects.link(lo)
        lo.location = at
        shells.append((o, li, spark, d, at, i / count + g.uniform(-.03, .03), g.uniform(34, 46), n))

    def pose(t):
        for o, li, spark, d, at, when, size, n in shells:
            a = ((t - when) % 1) * 6.1                                                   # seconds since the shell left the ground
            v = np.zeros((4 * n + 4, 3))
            v[:] = (0, -500, -900)
            side = np.array((1.0, 0, 0))
            if a < 1.0:                                                                 # climbing, with a tail
                k, e = 1 - (1 - a) ** 2, max(0, 1 - (1 - max(0, a - .12)) ** 2)
                p, q = at * (1, 1, k) + (0, 0, GROUND * (1 - k)), at * (1, 1, e) + (0, 0, GROUND * (1 - e))
                v[-4:] = (p - side * .3, p + side * .3, q + side * .05, q - side * .05)
                li.energy = 0
            elif a < 3.6:
                b = a - 1.0
                at_ = lambda s: at + d * size * (1 - math.exp(-2.6 * s)) - np.array((0, 0, 3.6 * s * s))        # noqa: E731,B023
                p, q = at_(b), at_(max(0, b - .20 - .10 * b))
                way = p - q
                s = np.stack((-way[:, 2], 0 * way[:, 0], way[:, 0]), 1)
                s /= np.linalg.norm(s, axis=1)[:, None] + 1e-6
                life = max(0, 1 - b / 2.6)
                w = .24 * life ** .6 * (1 if b < 1.4 else np.random.default_rng(int(b * 60)).uniform(.3, 1.4, n)[:, None])          # the last sparks crackle
                v[:-4] = np.stack((p - s * w, p + s * w, q + s * w * .25, q - s * w * .25), 1).reshape(-1, 3)
                spark.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2 + 9 * life ** 1.6
                li.energy = 6e6 * life ** 2.4
            else:
                li.energy = 0
            o.data.vertices.foreach_set("co", v.ravel())
            o.data.update()
    return pose


def main(part="evening"):
    look = dict(HOURS[part], az=SUN[part])
    reset(W, H, FRAMES, 64, view="AgX", look="AgX - Medium High Contrast")
    color, density = look["air"]
    air = Air(color, density * .62 / 1)                                            # twice the haze of the header: the bridge is a kilometre off
    heavens(look)
    if look["key"]:
        color_, power = look["key"]
        sunlight(color_, power * {"evening": 2.6, "night": 2.4, "midnight": 2.6}.get(part, 1))
    cars = city(air, look)
    on = look["lamps"]
    tea, screens = table(.74, {"evening": .8, "night": .62, "midnight": .52}.get(part, 1))
    moves = [cars, tea, terrace(on)]
    if part in KITES:
        moves.append(kites())
    if part in FIREWORKS:
        moves.append(fireworks(FIREWORKS[part]))
    dim = {"sunrise": .8, "evening": .8, "night": .5, "midnight": .4}.get(part, 1.6)
    area((-1.6, -1.5, 2.3), (0, 0, .8), 1.4, 44 * dim, "#FFD2A8").visible_glossy = False
    area((1.5, -1.3, 1.8), (.1, .1, .8), 1.0, 20 * dim, "#DCE8FF").visible_glossy = False
    camera((.02, -1.0, 1.27), (.02, 1.2, 1.10), 33, 9, 1.05)

    (WORK / "screens.json").write_text(json.dumps({k: outline(v) for k, v in screens.items()}))

    def pose(t):
        for f in moves:
            f(t)
    render("rooftop-" + part, FRAMES, pose, .5)


if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in HOURS] or HOURS:
        main(name)
