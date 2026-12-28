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
from kolkata import HOURS, scenery  # noqa: E402

FRAMES = 72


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
    look = HOURS[part]
    reset(1280, 600, FRAMES, 40, view="AgX", look="AgX - Medium High Contrast")
    if look["key"]:
        sunlight(*look["key"])

    move_water = water(look["water"])
    move_city = scenery(part)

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
        move_city(t)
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
        cam.location = (.5 * math.sin(TAU * t), -20.6 + .3 * math.cos(TAU * t), 2.6)              # as from a moored boat: the far bank hardly moves
        aim(cam, (.44 * math.sin(TAU * t), 0, 3.15))

    render("hero-" + part, FRAMES, pose, .1)


if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in HOURS] or HOURS:
        main(name)
