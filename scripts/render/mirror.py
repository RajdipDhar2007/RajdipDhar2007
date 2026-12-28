"""The kinetic mirror: a gallery wall of 11,620 enamel discs that flip over, one by one: the national flag, a wave of brass, a portrait, brass again.

    python scripts/render/mirror.py [sunrise|day|noon|afternoon|evening|night|midnight ...] [--test [--at=.6]]

One unit is a metre. The portrait is read from assets/source/profile-vector.svg; the brass between them keeps the flag clear of anything else.
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F403
from kolkata import Batch, tint  # noqa: E402

FRAMES = 96
COLS, ROWS, PITCH, BASE = 166, 70, .0385, .78          # the grid, the distance between discs, height of the lowest row above the floor
SIDES, RADIUS, THICK = 14, .0179, .0035


# ------------------------------------------------------------------ the two pictures
def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def source():
    """The portrait with its transparency, drawn once by the browser."""
    out = WORK / "profile.png"
    if not out.exists():
        import base64
        from playwright.sync_api import sync_playwright
        from snap import launch
        svg = base64.b64encode((ROOT / "assets/source/profile-vector.svg").read_bytes()).decode()
        with sync_playwright() as p:
            b = launch(p)
            g = b.new_page(viewport={"width": 1254, "height": 1254})
            g.set_content(f'<body style="margin:0;background:transparent"><img width="1254" src="data:image/svg+xml;base64,{svg}">')
            g.wait_for_timeout(900)
            g.screenshot(path=str(out), omit_background=True)
            b.close()
    from PIL import Image
    return Image.open(out).convert("RGBA")


def portrait():
    """Colour of every disc: the face in ivory, the hair and the hood in ink, before a glow of saffron on one side and green on the other."""
    from PIL import Image, ImageFilter
    im = source().crop((130, 70, 1140, 1080))
    n = ROWS + 2
    rgba = np.asarray(im.filter(ImageFilter.GaussianBlur(3)).resize((n, n), Image.LANCZOS), float)[:ROWS] / 255
    a, c = rgba[..., 3], rgba[..., :3]
    y = c @ (.35, .5, .15)
    soft = np.asarray(Image.fromarray((y * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), float) / 255
    y = np.clip(y + 1.2 * (y - soft), 0, 1)                                       # crisper eyes, glasses and beard at this size
    y = np.clip((y - .10) / .66, 0, 1) ** 1.35
    X, Y = np.meshgrid(np.arange(COLS), np.arange(ROWS))
    x0 = (COLS - n) // 2
    cx, cy = COLS / 2 - 1, ROWS * .40
    d = np.hypot((X - cx) / 1.12, Y - cy)
    ring = .5 + .5 * np.cos((d - 24) * .62)                                       # rings spreading from the head
    glow = np.exp(-np.maximum(d - 20, 0) / 21) * (.55 + .45 * ring)
    side = np.clip((X - cx) / 46 + .5, 0, 1)
    saffron, white, green = np.array((1.0, .36, .012)), np.array((1, .93, .82)), np.array((.03, .52, .22))
    k = side[..., None]
    hue = np.where(k < .5, saffron + (white - saffron) * np.clip((k - .36) / .14, 0, 1), white + (green - white) * np.clip((k - .5) / .14, 0, 1))
    out = np.array((.018, .022, .035)) + hue * glow[..., None] * 1.15
    face = np.array((1.0, .90, .76)) * (y ** 1.25)[..., None] + np.array((.012, .014, .022))
    warm = np.clip((c[..., 0] - c[..., 2]) * 1.6, 0, 1)[..., None]
    face = face * (1 - .25 * warm * (1 - y[..., None])) * (1, .97, .93)
    A = np.clip((a - .35) / .4, 0, 1)[..., None]
    out[:, x0:x0 + n] = out[:, x0:x0 + n] * (1 - A) + face * A
    return out


def flag():
    """The national flag across the wall, 3:2, on a dark field; the chakra has its 24 spokes."""
    from PIL import Image
    h = ROWS - 6
    w = round(h * 1.5)
    f = np.asarray(Image.open(flag_texture()).convert("RGB").resize((w * 4, h * 4), Image.LANCZOS).resize((w, h), Image.BOX), float) / 255
    f = lin(f) * (.86, .80, .80)                                                   # enamel is a little deeper than cloth
    f[: h // 3] = (.88, .205, .004)                                                 # and its saffron must not turn to coral under the lamps
    Y, X = np.mgrid[:h, :w]
    q = np.hypot(X - (w - 1) / 2, Y - (h - 1) / 2) / (h * 185 / 1200)
    spokes = (q > .2) & (q < .8)                                                   # finer than the discs: they blend into one pale blue
    f[spokes] = f[spokes].mean(0)
    out = np.tile(np.array((.018, .022, .035)), (ROWS, COLS, 1))
    x0, y0 = (COLS - w) // 2, 3
    out[y0:y0 + h, x0:x0 + w] = f
    return out


# ------------------------------------------------------------------ the machine
class Mirror:
    def __init__(self):
        rnd = np.random.default_rng(4)
        self.pics = [flag().reshape(-1, 3), portrait().reshape(-1, 3)]
        X, Y = np.meshgrid(np.arange(COLS), np.arange(ROWS))
        self.x, self.y = (X.ravel() - (COLS - 1) / 2) * PITCH, (ROWS - 1 - Y.ravel()) * PITCH + BASE
        n = self.n = COLS * ROWS
        self.jit = rnd.normal(0, 1, (n, 2))
        self.shade = rnd.uniform(.9, 1.06, n)
        self.lag = rnd.uniform(0, 1, n)
        a = np.arange(SIDES) * TAU / SIDES + .2
        ring = np.stack((np.cos(a), np.sin(a)), 1) * RADIUS
        # one disc, facing -Y: a chamfered front, a rim, a chamfered back
        self.unit = np.concatenate([np.column_stack((ring[:, 0] * k, np.full(SIDES, d), ring[:, 1] * k)) for k, d in ((.93, -THICK), (1, -THICK * .55), (1, THICK * .55), (.93, THICK))])
        i = np.arange(SIDES)
        j = (i + 1) % SIDES
        quads = np.concatenate([np.stack((s * SIDES + i, s * SIDES + j, (s + 1) * SIDES + j, (s + 1) * SIDES + i), 1) for s in range(3)])
        m = len(self.unit)
        loops = np.concatenate((i, quads.ravel(), (3 * SIDES + i)[::-1]))
        sizes = np.concatenate(([SIDES], np.full(len(quads), 4), [SIDES]))
        me = self.me = bpy.data.meshes.new("discs")
        me.vertices.add(n * m)
        me.loops.add(n * len(loops))
        me.loops.foreach_set("vertex_index", (loops[None] + np.arange(n)[:, None] * m).ravel())
        me.polygons.add(n * len(sizes))
        starts = np.concatenate(([0], np.cumsum(sizes)[:-1]))
        me.polygons.foreach_set("loop_start", (starts[None] + np.arange(n)[:, None] * len(loops)).ravel())
        self.color = me.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
        self.m = m
        self.pose(0)
        me.update(calc_edges=True)
        me.shade_flat()
        enamel = mat("enamel", WHITE, .34, coat=.5)
        nt = enamel.node_tree
        at = nt.nodes.new("ShaderNodeVertexColor")
        at.layer_name = "tint"
        nt.links.new(at.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        nt.links.new(at.outputs[1], nt.nodes["Principled BSDF"].inputs["Metallic"])
        nt.nodes["Principled BSDF"].inputs["Coat Roughness"].default_value = .16
        me.materials.append(enamel)
        o = bpy.data.objects.new("discs", me)
        bpy.context.collection.objects.link(o)

    def pose(self, t):
        """t in [0, 1): the flag; brass sweeps over it from the left; the portrait opens from the middle and stays; brass; the flag."""
        ease = lambda q: (lambda s: s * s * (3 - 2 * s))(np.clip(q, 0, 1))                                                             # noqa: E731
        r = np.hypot(self.x, (self.y - BASE - ROWS * PITCH * .5) * 1.15)
        u = (self.x + 3.2) / 6.4
        starts = (.13 + .13 * u + .02 * self.lag, .315 + .040 * r + .03 * self.lag, .765 + .075 * u + .02 * self.lag, .885 + .055 * u + .015 * self.lag)
        turns = np.array([ease((t - q) / .045) for q in starts])
        turn, side = math.pi * turns.sum(0), (turns > .5).sum(0)                    # what each disc shows: 0 flag, 1 brass, 2 portrait, 3 brass, 4 flag
        up, gold = side == 2, side % 2 == 1
        col = np.where(up[:, None], self.pics[1], self.pics[0])
        col = np.where(gold[:, None], (.80, .47, .15), col) * self.shade[:, None]
        # wind over the flag
        w = TAU * (self.x * .34 - 3 * t + self.y * .12)
        quiet = 1 - np.sin(np.clip(turn % math.pi, 0, math.pi)) ** .5
        calm = np.where(side % 4 == 0, 1.0, 0.0) * quiet                             # only the flag moves in the wind: what stands still costs no bytes
        gust = .34 * np.sin(w) * calm + np.where(gold, .22 * np.sin(TAU * (self.x * .34 + self.y * .12)), 0) * quiet
        yaw = turn + self.jit[:, 0] * .035 + gust
        pitch = self.jit[:, 1] * .035 + .10 * np.sin(w + 1.3) * calm - .05
        lift = -.055 * np.sin(np.clip(turn % math.pi, 0, math.pi)) - .022 * (1 + np.sin(w - .8)) * calm        # a disc steps forward to turn
        u = self.unit
        cy, sy, cp, sp = np.cos(yaw)[:, None], np.sin(yaw)[:, None], np.cos(pitch)[:, None], np.sin(pitch)[:, None]
        x, y, z = u[None, :, 0], u[None, :, 1], u[None, :, 2]
        x1, y1 = x * cy - y * sy, x * sy + y * cy
        y2, z2 = y1 * cp - z * sp, y1 * sp + z * cp
        co = np.stack((x1 + self.x[:, None], y2 + lift[:, None], z2 + self.y[:, None]), 2)
        self.me.vertices.foreach_set("co", co.ravel().astype(np.float32))
        rgba = np.ones((self.n, self.m, 4), np.float32)
        rgba[..., :3], rgba[..., 3] = col[:, None], gold[:, None]                    # alpha says: metal
        self.color.data.foreach_set("color", rgba.ravel())
        self.me.update()


# ------------------------------------------------------------------ the room
def stone(name, a, b, rough, scale, coat=0.0, bump=.12, rough2=None):
    """Mottled stone or plaster: two colours, pores, and patches worn smoother than others."""
    m = mat(name, a, rough, coat=coat)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    p, co = N["Principled BSDF"], N.new("ShaderNodeTexCoord")

    def noise(s, detail=10, r=.65):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = s, detail, r
        L.new(co.outputs["Object"], n.inputs["Vector"])
        return n.outputs[0]
    big, fine = noise(scale), noise(scale * 22, 6)
    mr, mx = N.new("ShaderNodeMapRange"), N.new("ShaderNodeMix")
    mr.inputs[1].default_value, mr.inputs[2].default_value = .36, .66
    mx.data_type = "RGBA"
    L.new(big, mr.inputs[0])
    L.new(mr.outputs[0], mx.inputs["Factor"])
    mx.inputs["A"].default_value, mx.inputs["B"].default_value = rgb(a), rgb(b)
    L.new(mx.outputs["Result"], p.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange")
    rr.inputs[1].default_value, rr.inputs[2].default_value, rr.inputs[3].default_value, rr.inputs[4].default_value = .35, .7, rough, rough2 or rough * 1.5
    L.new(noise(scale * 2.7), rr.inputs[0])
    L.new(rr.outputs[0], p.inputs["Roughness"])
    bu = N.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = bump, .004
    L.new(fine, bu.inputs["Height"])
    L.new(bu.outputs[0], p.inputs["Normal"])
    return m


def wood(name="teak", a="#3E2212", b="#1C0E07"):
    m = mat(name, a, .36, coat=.25)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    co, mp, n, rp = (N.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise", "ValToRGB"))
    mp.inputs["Scale"].default_value = (1.2, 22, 22)
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Distortion"].default_value = 2.2, 9, .8
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .32, rgb(b), .68, rgb(a)
    L.new(co.outputs["Object"], mp.inputs[0])
    L.new(mp.outputs[0], n.inputs["Vector"])
    L.new(n.outputs[0], rp.inputs[0])
    L.new(rp.outputs[0], N["Principled BSDF"].inputs["Base Color"])
    return m


def petals(b, at, r, col, seed, tilt=0.0):
    """A marigold: ruffled petals, ring inside ring, closing towards the heart."""
    g = np.random.default_rng(seed)
    at = np.array(at)
    for k in range(9):
        f = 1 - k / 9
        n = int(8 + 15 * f)
        for i in range(n):
            a = TAU * (i + .5 * (k % 2)) / n + g.normal(0, .07)
            out, lean = r * (.12 + .88 * f) * g.uniform(.92, 1.07), 1.35 - 1.2 * f + g.normal(0, .08)
            d, s = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
            root = at + d * r * .06 + (0, 0, r * (.16 + .055 * k))
            tip = root + d * out * math.cos(lean) + np.array((0, 0, 1)) * out * .62 * math.sin(lean)
            w = r * (.13 + .17 * f)
            mid = (root + tip) / 2 + (0, 0, r * .10)
            shade = tint(col, g.uniform(.72, 1.12) * (.72 + .28 * f))
            ruffle = [g.normal(0, .035) * r for _ in range(3)]
            b.quad([root - s * w * .25, mid - s * w * .8, mid + (0, 0, r * .03), root], 0, shade)
            b.quad([root, mid + (0, 0, r * .03), mid + s * w * .8, root + s * w * .25], 0, shade)
            b.quad([mid - s * w * .8, tip - s * w * .75 + (0, 0, ruffle[0]), tip + d * w * .25 + (0, 0, ruffle[1]), mid + (0, 0, r * .03)], 0, shade)
            b.quad([mid + (0, 0, r * .03), tip + d * w * .25 + (0, 0, ruffle[1]), tip + s * w * .75 + (0, 0, ruffle[2]), mid + s * w * .8], 0, shade)


def flower_mat():
    m = mat("petal", WHITE, .62, sheen=.25)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    at, tr, mix = N.new("ShaderNodeVertexColor"), N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeMixShader")
    at.layer_name = "tint"
    L.new(at.outputs[0], N["Principled BSDF"].inputs["Base Color"])
    L.new(at.outputs[0], tr.inputs[0])
    mix.inputs[0].default_value = .35
    L.new(N["Principled BSDF"].outputs[0], mix.inputs[1])
    L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs[0])
    return m


def urli(x, y, s, brass):
    """A wide brass bowl of water with marigolds and jasmine floating in it, and three small lamps."""
    bowl = lathe([(0, .02), (.20, .02), (.24, 0), (.27, .02), (.40, .10), (.47, .19), (.50, .235), (.535, .245), (.54, .26), (.50, .265), (.465, .235), (.445, .19), (.36, .11), (0, .08)], brass, 96)
    bowl.location, bowl.scale = (x, y, 0), (s, s, s)
    pool = lathe([(0, .205), (.452, .205)], mat("pool", "#0A1012", .03, ior=1.33), 64)
    pool.location, pool.scale = (x, y, 0), (s, s, s)
    b, rnd = Batch(flower_mat()), random.Random(9)
    spots = []
    for _ in range(900):
        a, q, r = rnd.uniform(0, TAU), .40 * math.sqrt(rnd.random()), rnd.choice((.085, .075, .065, .05))
        u, v = q * math.cos(a), q * math.sin(a)
        if q + r * .8 > .43 or any(math.hypot(u - p, v - w) < (r + e) * .86 for p, w, e in spots) or any(math.hypot(u - p, v - w) < r + .06 for p, w in LAMPS):
            continue
        spots.append((u, v, r))
    for i, (u, v, r) in enumerate(spots):
        petals(b, (x + u * s, y + v * s, .195 * s), r * s, "#FFF3DC" if r < .06 else rnd.choice(("#F26A00", "#F88400", "#F99C00", "#F26A00")), i)
    for i in range(3):                                                                     # a few have fallen on the floor
        a = -2.3 + i * .55
        petals(b, (x + math.cos(a) * s * (.72 + .12 * i), y + math.sin(a) * s * (.70 + .1 * i), 0), .075 * s, ("#FF6A00", "#FFA200", "#FF7A00")[i], 90 + i)
    b.build("marigolds")
    flames, clay, fire = [], mat("clay", "#8A3E1C", .75), mat("fire", "#FFA648", emit=30)
    for u, v in LAMPS:
        cup = lathe([(0, 0), (.03, 0), (.05, .03), (.055, .045), (.05, .045), (.04, .03), (0, .025)], clay, 32)
        cup.location, cup.scale = (x + u * s, y + v * s, .2 * s), (s, s, s)
        f = lathe([(0, 0), (.008, .008), (.0125, .022), (.009, .042), (.003, .058), (0, .066)], fire, 20)
        f.location, f.scale = (x + u * s, y + v * s, .238 * s), (s, s, s)
        li = bpy.data.lights.new("flame", "POINT")
        li.color, li.shadow_soft_size = rgb("#FF8A32")[:3], .015
        o = bpy.data.objects.new("flame", li)
        bpy.context.collection.objects.link(o)
        o.location = (x + u * s, y + v * s, .30 * s)
        flames.append((f, li))
    return flames


LAMPS = ((-.20, -.14), (.17, -.22), (.06, .20))


def jaali(m, x, y0, y1, z0, z1, cell=.30):
    """A carved stone screen of eight-pointed stars, standing in the window beside the wall; the sun draws it on the floor."""
    b = Batch(m)
    ny, nz = int((y1 - y0) / cell), int((z1 - z0) / cell)
    for j in range(ny + 1):
        for k in range(nz + 1):
            cy, cz = y0 + j * cell, z0 + k * cell
            pts = []
            for i in range(16):
                q = (.40 if i % 2 == 0 else .27) * cell
                pts.append((cy + q * math.cos(TAU * i / 16), cz + q * math.sin(TAU * i / 16)))
            for i in range(16):
                (a, c), (d, e) = pts[i], pts[(i + 1) % 16]
                b.beam((x, a, c), (x, d, e), .026, .05)
            for i in range(0, 16, 2):                                                          # struts to the neighbours
                a = TAU * i / 16
                n = .5 if i % 4 == 0 else .7072
                b.beam((x, cy + .40 * cell * math.cos(a), cz + .40 * cell * math.sin(a)), (x, cy + n * cell * math.cos(a), cz + n * cell * math.sin(a)), .026, .05)
    return b.build("jaali")


# sun: colour, strength, height and bearing in degrees as it comes through the screen; sky: colour and strength of the daylight in the room;
# spot: colour and strength of the gallery lights; flame: the lamps in the bowl
ROOM = {
    "sunrise": dict(sun=("#FFB070", 7.0, 21, 62), sky=("#C8B4C0", 0.58), spot=("#FFF0DF", .75), flame=1.0),
    "day": dict(sun=("#FFF0D8", 8.0, 38, 58), sky=("#C4D4E8", 0.88), spot=("#FFF8EF", .8), flame=.6),
    "noon": dict(sun=("#FFFFFF", 9.0, 50, 60), sky=("#D4E0EC", 1.02), spot=("#FFFAF4", .8), flame=.5),
    "afternoon": dict(sun=("#FFE2B4", 8.5, 31, 58), sky=("#D8CCB8", 0.75), spot=("#FFF5E7", .8), flame=.7),
    "evening": dict(sun=("#FF8A40", 6.5, 17, 60), sky=("#8A6A88", 0.41), spot=("#FFEEDB", .85), flame=1.4),
    "night": dict(sun=("#8CA8FF", .9, 34, 58), sky=("#2A3860", 0.27), spot=("#FFF1E1", .95), flame=2.0),
    "midnight": dict(sun=("#6A88FF", .5, 40, 58), sky=("#141C38", 0.17), spot=("#FFEDD9", .72), flame=2.4),
}


def main(part):
    look = ROOM[part]
    s = reset(1280, 560, FRAMES, 56, view="Khronos PBR Neutral", look="None")
    s.cycles.max_bounces, s.cycles.diffuse_bounces = 8, 4
    world(*look["sky"])
    w, h = COLS * PITCH, ROWS * PITCH
    mid = BASE + h / 2 - PITCH / 2

    floor = stone("kota", "#4A4E4C", "#5E625C", .08, .55, coat=.35, bump=.03, rough2=.26)
    plaster = stone("plaster", "#8A8884", "#A09D97", .85, .7, bump=.35)
    teak, black = wood(), mat("backing", "#07080A", .7)
    brass = mat("brass", "#C8923E", .2, metal=1)
    for i in range(-9, 10):                                                                 # floor slabs with thin brass inlay between them
        for j in range(-8, 4):
            box(i * 1.2 + .6, j * 1.2 + .3, -.05, 1.194, 1.194, .1, floor, .002, 2)
    box(0, -4, -.052, 24, 16, .1, brass)
    box(0, .60, 3, 24, .5, 6.4, plaster)
    for x in (-8.4, -4.2, 4.2, 8.4):                                                        # shadow joints of the wall
        box(x, .352, 3, .012, .02, 6, black)
    box(0, .345, .07, 24, .03, .14, teak, .004)
    box(6.6, -4, 3, .3, 12, 6.4, plaster)

    # the case: black backing, a deep teak frame with a line of brass inside it
    box(0, .17, mid, w + .16, .20, h + .16, black)
    for sx, sz, lx, lz in ((0, 1, w + .42, .13), (0, -1, w + .42, .13), (1, 0, .13, h + .16), (-1, 0, .13, h + .16)):
        box(sx * (w / 2 + .145), .11, mid + sz * (h / 2 + .145), lx, .46, lz, teak, .008)
        box(sx * (w / 2 + .072), -.10, mid + sz * (h / 2 + .072), w + .15 if sz else .012, .03, h + .15 if sx else .012, brass, .003)
    mirror = Mirror()
    flames = urli(2.75, -1.55, 1.0, brass)

    # daylight through the screen on the left
    screen = stone("sandstone", "#B08A68", "#94704E", .8, 1.2)
    jaali(screen, -5.6, -9.0, .2, .0, 5.2)
    col, power, high, bearing = look["sun"]
    a, e = math.radians(bearing), math.radians(high)
    sunlight(col, power * .62, (0, 0, 0), .35).rotation_euler = Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()
    box(-5.7, .1, 3, .3, .6, 6.4, plaster)
    # gallery lights on the ceiling: they graze the discs from above, so every tilt shows
    tone, k = look["spot"]
    for x in (-2.6, -.9, .9, 2.6):
        area((x, -2.5, 5.0), (x * .92, 0, mid - .1), .5, 82 * k, tone)
    area((0, -7.5, 3.4), (0, 0, mid), 3.4, 62 * k, tone)
    area((-4.6, -3, 3.4), (-1.5, 0, mid), 1.2, 16 * k, "#FF9A50")
    area((4.9, -3, 3.4), (1.5, 0, mid), 1.2, 14 * k, "#58E09A")
    camera((-.9, -8.9, 1.72), (0, 0, 1.60), 33.5, 4, 8.7)

    def pose(t):
        mirror.pose(t)
        for i, (f, li) in enumerate(flames):
            q = 1 + .12 * math.sin(TAU * (5 * t + i / 3)) + .07 * math.sin(TAU * (11 * t + i / 2))
            f.scale.z = .92 * q
            f.rotation_euler = (.08 * math.sin(TAU * (4 * t + i)), .1 * math.sin(TAU * (3 * t + i / 2)), 0)
            li.energy = .55 * look["flame"] * q

    render("mirror-" + part, FRAMES, pose, next((float(a[5:]) for a in sys.argv if a.startswith("--at=")), .6))


if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in ROOM] or ROOM:
        main(name)
