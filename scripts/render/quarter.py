"""An old quarter of Kolkata seen from a roof: weathered walls, a temple, trees and potted plants. The houses themselves are in houses.py.

One unit is a metre. Everything is modelled; the walls age by themselves (see `aged`).
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from kolkata import Batch, tint  # noqa: E402
from mathutils import Matrix  # noqa: E402

CLOTHS = ("#C8402A", "#E8E4DA", "#2A5A9A", "#E0A030", "#8A3A6A", "#F0ECE0", "#3E7A4A", "#D86A9A", "#5AA0B8")


# ------------------------------------------------------------------ walls that have seen eighty monsoons
def aged(name, air, brick=.60, streak=.8, rough=.92):
    """Painted plaster: faded in blotches, black with mould where rain runs down, and fallen off the brick in places."""
    m = mat(name, WHITE, rough)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = .2
    pos, sep = N.new("ShaderNodeTexCoord").outputs["Object"], N.new("ShaderNodeSeparateXYZ")
    L.new(pos, sep.inputs[0])
    along = N.new("ShaderNodeMath")
    L.new(sep.outputs[0], along.inputs[0])
    L.new(sep.outputs[1], along.inputs[1])
    face = N.new("ShaderNodeCombineXYZ")
    L.new(along.outputs[0], face.inputs[0])
    L.new(sep.outputs[2], face.inputs[1])

    def noise(scale, stretch, detail=9.0, r=.62):
        mp, n = N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value = stretch
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, r
        L.new(pos, mp.inputs[0])
        L.new(mp.outputs[0], n.inputs["Vector"])
        return n.outputs[0]

    def span(v, a, z, lo=0.0, hi=1.0):
        r = N.new("ShaderNodeMapRange")
        for i, q in enumerate((v, a, z, lo, hi)):
            if isinstance(q, bpy.types.NodeSocket):
                L.new(q, r.inputs[i])
            else:
                r.inputs[i].default_value = q
        return r.outputs[0]

    def mix(k, a, c, kind="MIX"):
        x = N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", kind
        for key, q in (("Factor", k), ("A", a), ("B", c)):
            if isinstance(q, bpy.types.NodeSocket):
                L.new(q, x.inputs[key])
            else:
                x.inputs[key].default_value = q
        return x.outputs["Result"]
    paint = N.new("ShaderNodeVertexColor")
    paint.layer_name = "tint"
    br = N.new("ShaderNodeTexBrick")
    for k, v in {"Color1": rgb("#8A4630"), "Color2": rgb("#6E3624"), "Mortar": rgb("#8E8272"), "Scale": 1.0, "Mortar Size": .012, "Brick Width": .25, "Row Height": .085}.items():
        br.inputs[k].default_value = v
    L.new(face.outputs[0], br.inputs["Vector"])
    blotch, stain, fallen, grit = noise(.28, (1, 1, 1)), noise(1.0, (1.7, 1.7, .10)), noise(.42, (1, 1, .8), 11, .68), noise(9, (1, 1, 1), 5)
    col = mix(span(blotch, .35, .7, 0, .5), paint.outputs[0], rgb("#B8AB92"), "MULTIPLY")
    col = mix(span(grit, .3, .7, 0, .18), col, rgb("#6A5E4C"), "MULTIPLY")
    gone = span(fallen, brick, brick + .025)
    col = mix(gone, col, br.outputs["Color"])
    col = mix(span(stain, .5, .74, 0, streak), col, rgb("#2B2822"))
    L.new(col, b.inputs["Base Color"])
    h = N.new("ShaderNodeMath")
    h.operation = "MULTIPLY_ADD"
    L.new(gone, h.inputs[0])
    h.inputs[1].default_value = -1.4
    L.new(grit, h.inputs[2])
    bu = N.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .55, .03
    L.new(h.outputs[0], bu.inputs["Height"])
    L.new(bu.outputs[0], b.inputs["Normal"])
    return air.over(m)


WALL, GLASS, LIT, PLAIN, ROOF = range(5)


def temple(b, x, y, z0):
    """A nine-spired Bengal temple like the one at Dakshineswar: two curved storeys and ribbed spires."""
    wall, line = tint("#E9E0CC"), tint("#A8442E")

    def spire(u, v, z, s):
        b.box(u, v, z, 1.9 * s, 1.9 * s, 1.9 * s, WALL, wall)
        for q in (-.45, .45):
            b.box(u + q * s, v - .96 * s, z + .25 * s, .5 * s, .06, 1.2 * s, GLASS, tint("#2A2018"))
        b.box(u, v, z + 1.9 * s, 2.2 * s, 2.2 * s, .16 * s, WALL, line)
        n, prof = 40, ((1.04, 0), (1.10, .5), (1.04, 1.1), (.86, 1.8), (.60, 2.5), (.32, 3.1), (.12, 3.5), (.05, 3.7))
        zz = z + 2.06 * s
        ring = [[(u + r * s * (1 + .07 * (k % 2)) * math.cos(TAU * k / n), v + r * s * (1 + .07 * (k % 2)) * math.sin(TAU * k / n), zz + h * s) for k in range(n)] for r, h in prof]
        for p, q in zip(ring, ring[1:]):
            for k in range(n):
                b.quad([p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]], WALL, wall)
        for r, h in ((.2, 3.65), (.13, 3.9), (.07, 4.15)):
            b.tube(u, v, zz + h * s, r * s, .2 * s, PLAIN, tint("#C8963A"), 12, .04 * s)

    def storey(w, z, h):
        b.box(x, y, z, w, w, h, WALL, wall)
        n = 5 if w > 9 else 3
        for i in range(n):                                                              # arcade
            u, aw = x + (i - (n - 1) / 2) * w * .9 / n, w * .9 / n * .58
            b.box(u, y - w / 2, z + .4, aw, .12, h * .55, GLASS, tint("#241A14"))
            for k in range(8):
                a, e = math.pi * k / 8, math.pi * (k + 1) / 8
                f, zc = y - w / 2 - .06, z + .4 + h * .55
                b.quad([(u + aw / 2 * math.cos(a), f, zc + aw / 2 * math.sin(a)), (u + aw / 2 * math.cos(e), f, zc + aw / 2 * math.sin(e)), (u, f, zc), (u, f, zc)], GLASS, tint("#241A14"))
        k = 24
        for i in range(k):                                                              # the cornice bends down at both ends like thatch
            p, q = -1 + 2 * i / k, -1 + 2 * (i + 1) / k
            zp, zq = z + h + .55 * (1 - p * p), z + h + .55 * (1 - q * q)
            for o, t, c in ((.35, .14, line), (.2, -.16, wall)):
                for f in (y - w / 2 - o, y + w / 2 + o):
                    b.beam((x + p * (w / 2 + o), f, zp + t), (x + q * (w / 2 + o), f, zq + t), .17, .3, WALL, c)
            b.quad([(x + p * w / 2, y - w / 2 - .3, zp), (x + q * w / 2, y - w / 2 - .3, zq), (x + q * w / 2, y + w / 2 + .3, zq), (x + p * w / 2, y + w / 2 + .3, zp)], ROOF, tint("#B8AE9A"))
    b.box(x, y, z0, 20, 20, 3, WALL, wall)
    storey(14, z0 + 3, 7)
    for s in (-1, 1):
        for q in (-1, 1):
            spire(x + s * 5.6, y + q * 5.6, z0 + 10.2, 1.0)
            spire(x + s * 3.2, y + q * 3.2, z0 + 14.6, .85)
    storey(8.6, z0 + 10.2, 4.2)
    spire(x, y, z0 + 14.8, 1.75)


# ------------------------------------------------------------------ plants
def leafy(name, air=None, light=.42):
    m = mat(name, WHITE, .5)
    N, L = m.node_tree.nodes, m.node_tree.links
    at, tr, mx = N.new("ShaderNodeVertexColor"), N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeMixShader")
    at.layer_name = "tint"
    mx.inputs[0].default_value = light
    N["Principled BSDF"].inputs["Specular IOR Level"].default_value = .35
    L.new(at.outputs[0], N["Principled BSDF"].inputs["Base Color"])
    L.new(at.outputs[0], tr.inputs[0])
    L.new(N["Principled BSDF"].outputs[0], mx.inputs[1])
    L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs[0])
    return air.over(m) if air else m


def leaves(b, g, at, way, size, width, col, m=1, fold=.22, vary=(.6, 1.45), droop=.25):
    """A leaf at every point of `at`, growing along `way`, folded along its middle."""
    at, way = np.asarray(at, float), np.asarray(way, float)
    n = len(at)
    way = way / (np.linalg.norm(way, axis=1)[:, None] + 1e-9)
    up = np.array((0, 0, 1.0)) + g.normal(size=(n, 3)) * .45
    s = np.cross(way, up)
    s /= np.linalg.norm(s, axis=1)[:, None] + 1e-9
    nor = np.cross(s, way)
    q = (size * g.uniform(.65, 1.25, n))[:, None]
    mid = at + way * q * .45 + nor * q * fold * .5
    tip = at + way * q - np.array((0, 0, 1)) * q * droop
    v = np.stack((at, mid - s * q * width, tip, mid + s * q * width), 1).reshape(-1, 3)
    c = np.tile(np.array(rgb(col)), (n, 1)) * g.uniform(*vary, n)[:, None]
    c[:, 0] *= g.uniform(.85, 1.35, n)
    c[:, 3] = 1
    b.v.append(v)
    b.f.append(np.arange(4 * n).reshape(-1, 4) + b.n)
    b.m.append(np.full(n, m))
    b.c.append(np.clip(c, 0, 1))
    b.n += 4 * n


def trees(air):
    """Four trees grown branch by branch, a metre tall each; returns a function that plants one of them."""
    bark, leaf, kinds = aged("bark", air, 2, .5), leafy("tree leaf", air), []
    for seed, col, spread, tall in ((1, "#3C5420", .62, .34), (2, "#2C4419", .74, .26), (3, "#4E6428", .56, .40), (4, "#38501C", .82, .30)):
        g = np.random.default_rng(seed)
        b, tips = Batch(bark, leaf), []

        def grow(p, d, n, r, k):
            q = p + d * n
            b.beam(p, q, r, m=0, color=tint("#5E4C3A"))
            if k == 0:
                tips.append((q, d))
                return
            if k <= 1:
                tips.append(((p + q) / 2, d))
            for _ in range(3 if k > 1 else 4):
                e = d + g.normal(size=3) * spread + np.array((0, 0, .10))
                grow(q, e / np.linalg.norm(e), n * g.uniform(.62, .86), r * .64, k - 1)
        grow(np.zeros(3), np.array((.04, 0, 1.0)), tall, .036, 4)
        pts, dirs = np.array([t[0] for t in tips]), np.array([t[1] for t in tips])
        per = max(20, 26000 // len(pts))
        at = np.repeat(pts, per, 0) + g.normal(size=(len(pts) * per, 3)) * (.042, .042, .03)
        leaves(b, g, at, np.repeat(dirs, per, 0) + g.normal(size=(len(at), 3)) * .9 - (0, 0, .25), .024, .27, col)
        zmax = at[:, 2].max()
        o = b.build("tree", Matrix.Translation((0, -9000, 0)))
        kinds.append((o.data, 1 / zmax))

    def plant(rnd, x, y, z, s):
        me, k = rnd.choice(kinds)
        o = bpy.data.objects.new("tree", me)
        bpy.context.collection.objects.link(o)
        o.location, o.rotation_euler = (x, y, z), (0, 0, rnd.uniform(0, TAU))
        o.scale = (s * k * rnd.uniform(.9, 1.2), s * k * rnd.uniform(.9, 1.2), s * k)
    return plant


def curve(base, yaw, lean, n, length, sag):
    """Points and directions along a stem that leans out and bends under its own weight."""
    p, d, out, way = np.array(base, float), np.array((math.cos(yaw) * math.sin(lean), math.sin(yaw) * math.sin(lean), math.cos(lean))), [], []
    for _ in range(n + 1):
        out.append(p.copy())
        way.append(d.copy())
        p = p + d * length / n
        d = d - np.array((0, 0, sag / n))
        d /= np.linalg.norm(d)
    return np.array(out), np.array(way)


def marigold(g, x, y, z, s=1.0, blooms=13):
    """A bush of feathery leaves with full double flowers."""
    leaf, petal = leafy("marigold leaf"), leafy("petal", light=.3)
    b = Batch(leaf, leaf, petal)
    heads = []
    for i in range(34):
        pts, way = curve(np.array((x, y, z)) + g.normal(size=3) * (.03, .03, 0) * s, g.uniform(0, TAU), g.uniform(.05, .85), 9, s * g.uniform(.13, .23), .5)
        for p, q in zip(pts, pts[1:]):
            b.beam(p, q, .0035 * s, m=0, color=tint("#5E7A34"))
        for k in range(2, 10):                                                          # each leaf is a rib with pairs of narrow leaflets
            for _ in range(2):
                d = way[k] * .4 + g.normal(size=3) * .8
                d /= np.linalg.norm(d)
                rib = pts[k] + d * np.linspace(.008, .055, 7)[:, None] * s
                o = np.cross(d, g.normal(size=3))
                o /= np.linalg.norm(o)
                leaves(b, g, np.concatenate((rib, rib, rib[-1:])), np.concatenate((np.tile(d + o * 1.1, (7, 1)), np.tile(d - o * 1.1, (7, 1)), d[None])), .021 * s, .16, "#3E6420")
        heads.append((pts[-1], way[-1]))
    heads.sort(key=lambda h: h[0][2] - .8 * (h[0][1] - y), reverse=True)
    for i, (p, d) in enumerate(heads[:blooms]):
        n = 170
        k = np.arange(n) + .5
        el, az = np.arccos(1 - 1.12 * k / n), k * 2.39996                                # petals packed as in a real head
        d = d + np.array((0, -.55, .35))
        d /= np.linalg.norm(d)
        e1 = np.cross(d, (1, 0, 0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d, e1)
        way = (np.sin(el) * np.cos(az))[:, None] * e1 + (np.sin(el) * np.sin(az))[:, None] * e2 + np.cos(el)[:, None] * d
        r = s * g.uniform(.020, .028)
        leaves(b, g, p + way * r * .45, way, r * .72, .5, ("#FF7A00", "#FF9A08", "#F85A00")[i % 3], 2, .1, (.7, 1.25), 0)
    b.build("marigold")


def areca(g, x, y, z, s=1.0):
    """The palm that stands on every Kolkata terrace."""
    leaf = leafy("areca")
    b = Batch(leaf, leaf)
    for i in range(15):
        pts, way = curve(np.array((x, y, z)) + g.normal(size=3) * (.02, .02, 0), TAU * i / 15 + g.uniform(-.2, .2), g.uniform(.08, .62), 30, s * g.uniform(.46, .7), g.uniform(.7, 1.5))
        for p, q in zip(pts, pts[1:]):
            b.beam(p, q, .0045 * s, m=0, color=tint("#8A9A3A"))
        n = len(pts) - 9
        t = np.linspace(0, 1, n)
        o = np.cross(way[9:], (0, 0, 1))
        o /= np.linalg.norm(o, axis=1)[:, None] + 1e-9
        for sg in (-1, 1):
            leaves(b, g, pts[9:], way[9:] * .75 + o * sg + np.array((0, 0, .25)), s * .15 * (np.sin(np.pi * (.12 + .82 * t)) + .15), .055, "#4A7424", 1, .1, (.75, 1.25), .45)
    b.build("areca")


def snake(g, x, y, z, s=1.0):
    """Upright banded blades with a yellow edge."""
    b = Batch(leafy("snake", light=.12))
    for i in range(13):
        yaw, n = g.uniform(0, TAU), 16
        pts, _ = curve(np.array((x, y, z)) + g.normal(size=3) * (.028, .028, 0) * s, yaw, g.uniform(.02, .26), n, s * g.uniform(.22, .40), -.1)
        t = np.linspace(0, 1, n + 1)
        w = s * .021 * np.minimum(1, 2.6 * (1 - t) ** .8 + .02) * (.7 + .5 * t)
        a = yaw + 1.2 + g.uniform(-.5, .5) + t * 1.1
        o = np.stack((np.cos(a), np.sin(a), 0 * a), 1)
        for k in range(n):
            for lo, hi, c in ((-1, -.72, "#C8C060"), (-.72, .72, "#5A7A48" if (k + i) % 3 else "#22401F"), (.72, 1, "#C8C060")):
                b.quad([pts[k] + o[k] * w[k] * lo, pts[k] + o[k] * w[k] * hi, pts[k + 1] + o[k + 1] * w[k + 1] * hi, pts[k + 1] + o[k + 1] * w[k + 1] * lo], 0, tint(c, g.uniform(.85, 1.1)))
    b.build("snake")
