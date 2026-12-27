"""Header: the name standing in the Hooghly, in front of Howrah Bridge, with the national flag beside it.

    python scripts/render/hero.py [sunrise|day|noon|afternoon|evening|night|midnight ...] [--test]
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403

FRAMES = 72


def bridge(y=150.0, glow=1.0):
    """Howrah Bridge: a cantilever truss with two towers, a sagging top chord and a hung deck."""
    steel = mat("steel", "#7C808C", .4, metal=.6)
    deck, tower, half, end = 9.0, 38.0, 60.0, 92.0
    lo = 14.0

    def top(x):
        x = abs(x)
        if x <= half:
            return lo + (tower - lo) * (x / half) ** 2.1
        return deck + 2 + (tower - deck - 2) * (1 - (x - half) / (end - half)) ** 1.35

    pairs, n = [], 46
    xs = [-end + 2 * end * i / n for i in range(n + 1)]
    xs = sorted({min(xs, key=lambda q: abs(q - s * half)) * 0 + s * half if abs(abs(x) - half) < 2 * end / n / 2 else x for x in xs for s in [1 if x > 0 else -1]})
    for side in (-4.5, 4.5):
        P = [((x, y + side, top(x)), (x, y + side, deck + .8)) for x in xs]
        for i, (a, b) in enumerate(P):
            pairs.append((a, b, .28))
            if i:
                a0, b0 = P[i - 1]
                pairs += [(a0, a, .55), (b0, b, .5), (a0, b, .22) if (xs[i] < -half or 0 < xs[i] <= half) else (b0, a, .22)]
                m0, m1 = [tuple((p + q) / 2 for p, q in zip(*z)) for z in ((a0, b0), (a, b))]
                pairs.append((m0, m1, .16))
        for s in (-1, 1):
            pairs += [((s * half, y + side, 0), (s * half, y + side, tower + 1.5), 1.0), ((s * (half - 3.4), y + side, 0), (s * half, y + side, tower), .5), ((s * (half + 3.4), y + side, 0), (s * half, y + side, tower), .5)]
    for x in xs:
        pairs.append(((x, y - 4.5, top(x)), (x, y + 4.5, top(x)), .22))
    for s in (-1, 1):
        for z in range(12, 33, 5):
            pairs += [((s * half, y - 4.5, z), (s * half, y + 4.5, z + 5), .3), ((s * half, y + 4.5, z), (s * half, y - 4.5, z + 5), .3)]
    rods("truss", pairs, .3, steel)
    box(0, y, deck, 2 * end + 160, 11, 1.1, mat("deck", "#3A3D45", .7))
    stone = mat("pier", "#6B5B4C", .9)
    for s in (-1, 1):
        box(s * half, y, 2, 15, 17, 5, stone, .5)
    # lamps along the deck, in the three colours of the flag from left to right
    lamps = {c: mat("lamp" + c, c, emit=e * glow + .15) for c, e in (("#FF5A0A", 9), ("#FFF3E0", 6), ("#0AC45E", 8))}
    k = 60
    for i in range(k + 1):
        x = -end + 2 * end * i / k
        c = list(lamps)[min(2, i * 3 // (k + 1))]
        prim("uv_sphere", lamps[c], radius=.55, location=(x, y - 6, deck + 1.6), segments=10, ring_count=6)


def city(glow=1.0):
    rnd = random.Random(4)
    wall, win = mat("wall", "#4A4350" if glow else "#C9B8A0", .8), mat("window", "#FFC27A", emit=2.5 * glow) if glow else mat("glass", "#8FB4C8", .1, metal=.4)
    for i in range(120):
        x = rnd.uniform(-300, 300)
        h = rnd.uniform(5, 15) + (rnd.random() < .16) * rnd.uniform(8, 20)
        y, w = rnd.uniform(225, 300), rnd.uniform(6, 14)
        box(x, y, h / 2, w, 8, h, wall)
        for _ in range(int(h / 2)):
            box(x + rnd.uniform(-.4, .4) * w, y - 4.05, rnd.uniform(.12, .92) * h, .7, .1, .8, win)
    leaf = mat("trees", "#1E2A1C", .95)
    for i in range(90):
        prim("ico_sphere", leaf, radius=rnd.uniform(2.5, 5), location=(rnd.uniform(-300, 300), rnd.uniform(205, 218), rnd.uniform(.5, 2.5)), subdivisions=2)


def water(color):
    m = mat("water", color, .06, ior=1.33)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    geo, sep, com = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeCombineXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    L.new(sep.outputs[0], com.inputs[0])
    L.new(sep.outputs[1], com.inputs[1])
    layers = []
    for scale, strength in ((.55, .30), (2.4, .11)):          # swell and ripples; the unused axes run in a circle, so the water loops
        n = N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 3
        L.new(com.outputs[0], n.inputs["Vector"])
        layers.append((n, strength, scale))
    prev = None
    for n, strength, _ in layers:
        b = N.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, .5
        L.new(n.outputs[0], b.inputs["Height"])
        if prev:
            L.new(prev.outputs[0], b.inputs["Normal"])
        prev = b
    L.new(prev.outputs[0], N["Principled BSDF"].inputs["Normal"])
    obj("water", [(-900, -60, 0), (900, -60, 0), (900, 1500, 0), (-900, 1500, 0)], [(0, 1, 2, 3)], m)

    def pose(t):
        com.inputs[2].default_value = .55 * math.cos(TAU * t)
        for n, _, scale in layers:
            n.inputs["W"].default_value = .55 * scale * math.sin(TAU * t)
    return pose


def diya(x, y, s, clay, wax, fire):
    """A floating clay lamp."""
    g = empty((x, y, 0))
    bowl = lathe([(0, -.05), (.25, -.03), (.42, .1), (.5, .24), (.45, .25), (.36, .15), (0, .1)], clay, 32)
    oil = lathe([(0, .17), (.4, .17)], wax, 32)
    flame = lathe([(0, .24), (.06, .28), (.1, .38), (.075, .5), (.03, .62), (0, .72)], fire, 20)
    li = bpy.data.lights.new("flame", "POINT")
    li.energy, li.color, li.shadow_soft_size = 26 * s, rgb("#FF8A32")[:3], .1
    lo = bpy.data.objects.new("flame", li)
    bpy.context.collection.objects.link(lo)
    lo.location = (0, 0, .75)
    parent(g, bowl, oil, flame, lo)
    g.scale = (s, s, s)
    return g, flame, li


def main(part="evening"):
    look = SKIES[part]
    reset(1280, 600, FRAMES, 40, view="AgX", look="AgX - Medium High Contrast")
    paint_sky(**look)
    if look["key"]:
        sunlight(*look["key"])

    move_water = water(look["water"])
    bridge(glow=look["lamps"])
    city(look["lamps"])

    # the name: lacquered saffron, white and green, half a metre deep in the river
    paint = {c: mat("paint" + c, c, .22, metal=.15, coat=1.0) for c in ("#FF5A0A", "#F4F2EC", "#0A8A48")}
    size = 3.55
    letters = []
    colours = ["#FF5A0A"] * 4 + ["#F4F2EC"] * 3 + ["#0A8A48"] * 3
    adv = 0.0
    for word in ("RAJDIP", "DHAR"):
        for ch in word:
            o = text3d(ch, size, .75, paint[colours[len(letters)]], .045, align="LEFT")
            bpy.context.view_layer.update()
            o.location = (adv, 0, .06)
            letters.append(o)
            adv += o.dimensions.x + .22
        adv += .85
    total = adv - .85 - .22
    for o in letters:
        o.location.x -= total / 2
    # front fill so the letters read against the sun
    area((-9, -16, 9), (-3, 0, 1), 9, 1500 * look["fill"], "#FFD9B8")
    area((9, -15, 7), (4, 0, 1), 8, 1300 * look["fill"], "#E8F2FF")

    pole = mat("pole", "#D9DCE2", .22, metal=1)
    px, py = 5.75, 2.4
    rods("mast", [((px, py, -1), (px, py, 7.35))], .065, pole, 20)
    prim("uv_sphere", mat("finial", "#E8B04A", .2, metal=1), radius=.15, location=(px, py, 7.4))
    flag = Flag(2.5)
    flag.o.location = (px + .05, py, 5.95)
    flag.o.rotation_euler = (0, 0, math.radians(-14))

    rnd = random.Random(11)
    clay, wax, fire = mat("clay", "#9A4A22", .7), mat("oil", "#E0A040", .15, coat=1), mat("fire", "#FFA040", emit=38)
    lamps = [diya(*p, clay, wax, fire) for p in ((-8.7, -4.4, .8), (-5.2, -5.4, .85), (-1.6, -4.2, .7), (2.3, -5.6, .85), (5.8, -4.3, .75), (9.0, -4.7, .7), (-11.5, 1.5, .8), (12.5, 2.5, .8))]
    phase = [rnd.random() for _ in lamps]
    cam = camera((0, -21, 2.6), (0, 0, 3.15), 36)

    def pose(t):
        move_water(t)
        flag.pose((2 * t) % 1)
        for (g, flame, li), p in zip(lamps, phase):
            a = TAU * (t + p)
            g.location.z = .03 + .05 * math.sin(a)
            g.rotation_euler = (.07 * math.sin(a), .07 * math.cos(a), 0)
            k = 1 + .14 * math.sin(3 * a) + .08 * math.sin(7 * a)
            flame.scale = (1, 1, k)
            flame.location.z = .24 - .24 * k
            li.energy = 22 * k
        for i, o in enumerate(letters):
            o.location.z = .06 + .07 * math.sin(TAU * (t - i / 10))
        cam.location = (1.5 * math.sin(TAU * t), -21 + .7 * math.cos(TAU * t), 2.6)
        aim(cam, (.25 * math.sin(TAU * t), 0, 3.15))

    render("hero-" + part, FRAMES, pose, .1)


if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in SKIES] or SKIES:
        main(name)
