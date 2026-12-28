"""The building kit: ray-traced parts that the live pictures are put together from.

    python scripts/render/kit.py [panels|buttons|glyphs|board|props|chart|day ...] [--test]

Numbers change every hour, so the workflows cannot use finished films for them. They assemble these parts instead (scripts/poster/kit.py),
which needs no renderer. Pictures go to assets/kit; where things stand in them goes to the .json files beside them.
"""
from __future__ import annotations
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from PIL import Image  # noqa: E402

RAW, OUT = WORK / "kit", ROOT / "assets" / "kit"
TEST = "--test" in sys.argv
SAF, IVORY, LEAF = "#FF7A1A", "#F4F2EC", "#0A8A48"
TONES = {"s": SAF, "w": IVORY, "g": LEAF}


def note(key, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{key}.json").write_text(json.dumps(value, sort_keys=True), encoding="utf-8", newline="\n")


def shot(name, q=86, keep=True):
    """Render the scene; returns the picture and, unless it still has to be cut up, saves it for the kit."""
    s = bpy.context.scene
    if TEST:
        s.cycles.samples = 24
    RAW.mkdir(parents=True, exist_ok=True)
    s.render.filepath = str(RAW / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    im = Image.open(RAW / f"{name}.png")
    im.load()
    if keep:
        store(name, im, q)
    return im


def store(name, im, q=86):
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / f"{name}.webp", quality=q, method=6, alpha_quality=90)


def ortho(w_units, elev=0.0, az=0.0, centre=(0, 0, 0)):
    """Orthographic camera `elev` degrees above the horizon, turned `az` degrees to the right of straight ahead."""
    e, a, d = math.radians(elev), math.radians(az), 40
    c = Vector(centre)
    cam = camera(c + Vector((d * math.sin(a) * math.cos(e), -d * math.cos(a) * math.cos(e), d * math.sin(e))), c, 50)
    cam.data.type, cam.data.ortho_scale = "ORTHO", w_units
    return cam


def where(cam, p):
    """A point of the scene as a share of the picture, from the top left."""
    bpy.context.view_layer.update()
    v = world_to_camera_view(bpy.context.scene, cam, Vector(p))
    return [round(v.x, 5), round(1 - v.y, 5)]


# ------------------------------------------------------------------ materials
def stone(name, dark, light, fleck="#000000", rough=.12, scale=1.0, veins=0.0):
    """Polished granite (flecks) or marble (veins) under a clear polish."""
    m = mat(name, dark, rough, coat=.7)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    co, n1, r1, n2, r2, mix = (N.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeTexVoronoi", "ShaderNodeValToRGB", "ShaderNodeMix"))
    mix.data_type = "RGBA"
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 1.1 * scale, 10, .62
    n1.inputs["Distortion"].default_value = 1.6 if veins else .5
    e = r1.color_ramp.elements
    if veins:                                                    # a thin band of the noise becomes a vein
        e[0].position, e[1].position = .44, .56
        e[0].color = e[1].color = rgb(light)
        v = r1.color_ramp.elements.new(.5)
        v.color = rgb(dark)
    else:
        e[0].position, e[1].position, e[0].color, e[1].color = .35, .75, rgb(dark), rgb(light)
    n2.inputs["Scale"].default_value = 34 * scale
    r2.color_ramp.elements[0].position, r2.color_ramp.elements[1].position = .1, .22
    r2.color_ramp.elements[0].color, r2.color_ramp.elements[1].color = (1, 1, 1, 1), (0, 0, 0, 1)
    for n in (n1, n2):
        L.new(co.outputs["Object"], n.inputs["Vector"])
    L.new(n1.outputs[0], r1.inputs[0])
    L.new(n2.outputs["Distance"], r2.inputs[0])
    k = N.new("ShaderNodeMath")
    k.operation, k.inputs[1].default_value = "MULTIPLY", 0 if veins else .5
    L.new(r2.outputs[0], k.inputs[0])
    L.new(k.outputs[0], mix.inputs["Factor"])
    L.new(r1.outputs[0], mix.inputs["A"])
    mix.inputs["B"].default_value = rgb(fleck)
    L.new(mix.outputs["Result"], N["Principled BSDF"].inputs["Base Color"])
    return m


def granite():
    return stone("granite", "#0C0E13", "#2A303D", "#6A7386", .2)


def marble():
    return stone("marble", "#8F8A83", "#B4B0A8", rough=.14, scale=.9, veins=1)


def brass():
    return mat("brass", "#E2A84B", .2, metal=1)


def lacquer(tone):
    return mat("lacquer" + tone, TONES[tone], .2, metal=.05, coat=1)


# ------------------------------------------------------------------ panels and buttons, seen straight from above
def flat_rig(w, h):
    """Lights for something lying on the table: saffron from the left, green from the right, a pale sheen above."""
    world("#3A4152", .6)
    k = max(1, h / 2)
    area((-w / 2 - 1.25, 0, 1.3), (-w * .2, 0, 0), 1.6, 150 * k, SAF, size_y=max(1.5, h))
    area((w / 2 + 1.25, 0, 1.3), (w * .2, 0, 0), 1.6, 130 * k, "#12B45E", size_y=max(1.5, h))
    area((0, h / 2 + 2.0, 2.6), (0, 0, 0), w, 120, "#FFFFFF", size_y=.8)
    area((0, -h / 2 - 1.4, 1.2), (0, -h / 2, 0), w, 26, "#FFE2C0", size_y=.5)


def above(w, h, scale=2):
    s = reset(round(w * 100 * scale), round(h * 100 * scale), 1, 128, transparent=True)
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.ortho_scale = "ORTHO", max(w, h)
    o = bpy.data.objects.new("cam", cam)
    bpy.context.collection.objects.link(o)
    o.location = (0, 0, 20)
    s.camera = o


PANELS = {"intro": (8.6, 3.92), "strip": (8.6, 1.34), "card": (4.2, 2.28), "tall": (4.2, 2.77), "half": (4.3, 4.0)}


def panels():
    """Granite plates in a brass frame with a bead of saffron, white and green enamel let into the lower edge."""
    for name, (w, h) in PANELS.items():
        if (OUT / f"panel-{name}.webp").exists() and "--all" not in sys.argv:             # only what is missing, unless asked
            continue
        above(w, h)
        flat_rig(w, h)
        frame = slab(w - .03, h - .03, .16, .2, brass(), .05)
        frame.location.z = -.02
        face = slab(w - .13, h - .13, .2, .155, granite(), .035)
        _ = frame, face
        for i, t in enumerate("swg"):
            L = (w - .8) / 3
            b = slab(L - .02, .035, .02, .017, mat("bead" + t, TONES[t], .2, coat=1, emit=.25), .006)
            b.location = ((i - 1) * L, -h / 2 + .125, .2)
        shot("panel-" + name)


BUTTONS = {"ask": (7.76, .62), "long": (4.15, .62), "short": (2.0, .62)}


def buttons():
    for size, (w, h) in BUTTONS.items():
        for t in "swg" if size != "ask" else "s":
            above(w, h)
            world("#C8D0E0", .5)
            area((0, 1.6, 2.2), (0, 0, 0), w * 1.1, 60 * w / 4, size_y=.5)
            area((0, -1.5, 2.4), (0, 0, 0), w, 14 * w / 4, "#FFE8D0", size_y=.6)
            slab(w - .04, h - .04, .12, .17, brass(), .04)
            cap = slab(w - .13, h - .13, .24, .135, lacquer(t), .075)
            cap.location.z = .06
            shot(f"button-{size}-{t}")


# ------------------------------------------------------------------ lettering
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789,.-'&+/?"


def glyphs():
    """Every letter and figure as a lacquered solid, cut out one by one; measured in heights of a capital."""
    cols, cw, ch, px = 9, 1.75, 1.8, 104
    rows = math.ceil(len(CHARS) / cols)
    el = 15
    info = {}
    for t in TONES:
        reset(round(cols * cw * px), round(rows * ch * px), 1, 96, transparent=True)
        world("#8890A8", .4)
        W, H = cols * cw, rows * ch
        area((-W * .55, -9, 3), (0, 0, 0), 7, 1000, "#FFD9BC").visible_glossy = False
        area((W * .55, -9, 2), (0, 0, 0), 7, 850, "#D4FFE6").visible_glossy = False
        area((0, -7, H), (0, 0, 0), 9, 900).visible_glossy = False
        area((0, 5, H * .9), (0, 0, 0), 9, 900)
        m = lacquer(t)
        cam = ortho(W, el)
        where_ = {}
        probe = text3d("H", 1, 0, m, 0)
        bpy.context.view_layer.update()
        size = 1 / probe.dimensions.y                                # so that a capital is 1 high
        bpy.data.objects.remove(probe)
        for i, c in enumerate(CHARS):
            o = text3d(c, size, .34, m, .035, align="LEFT")
            x = (i % cols - cols / 2) * cw + .22
            z = ((rows - 1) / 2 - i // cols) * ch / math.cos(math.radians(el)) - .42
            o.location = (x, 0, z)
            where_[c] = where(cam, (x, 0, z))
        im = shot("glyphs-" + t, keep=False)
        for i, c in enumerate(CHARS):
            x0, y0 = round(i % cols * cw * px), round(i // cols * ch * px)
            cell = im.crop((x0, y0, x0 + round(cw * px), y0 + round(ch * px)))
            bb = cell.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
            store(f"g-{t}-{ord(c)}", cell.crop(bb), 84)
            ox, oy = where_[c][0] * im.width - x0, where_[c][1] * im.height - y0
            info[c] = [round(v / px, 4) for v in (bb[0] - ox, bb[1] - oy, bb[2] - bb[0], bb[3] - bb[1])]
    note("glyphs", info)


# ------------------------------------------------------------------ the cabinet of the statistics
def framed(x0, x1, z0, z1, y=0.0):
    """A granite plate in a brass frame, standing upright and facing the viewer."""
    w, h = x1 - x0, z1 - z0
    a, b = slab(w, h, .1, .12, brass(), .03), slab(w - .09, h - .09, .13, .09, granite(), .02)
    g = parent(empty(((x0 + x1) / 2, y, (z0 + z1) / 2)), a, b)
    g.rotation_euler = (math.pi / 2, 0, 0)
    return g


BOARD = (8.6, 5.1)
ROWS_Z = [2.18 - .4 * i for i in range(5)]


def board():
    """A marble shelf for the totals; under it two granite plates: grooves for the languages, a niche with ledges for the streak."""
    w, h = BOARD
    reset(round(w * 200), round(h * 200), 1, 160)
    world("#7A84A0", .42)
    obj("wall", [(-30, .9, -9), (30, .9, -9), (30, .9, 14), (-30, .9, 14)], [(0, 1, 2, 3)], mat("wall", "#232A3A", .55))
    for x, c, e in ((-2.85, "#FF5A00", 1.15), (0, "#FFFFFF", 1.3), (2.85, "#0A8A40", 1.5)):
        box(x, .8, 4.72, 2.6, .06, .06, mat("tube" + c, c, emit=e), .02)
    top = 3.62
    box(0, .12, top - .24, 8.34, .84, .46, marble(), .03)
    box(0, .1, top - .5, 8.42, .9, .05, brass(), .015)
    for x in (-2.08, 0, 2.08):                                      # brass pins between the four labels
        box(x, -.305, top - .24, .018, .02, .3, brass(), .004)
    framed(-4.17, -.09, .16, 2.96)
    framed(.09, 4.17, .16, 2.96)
    groove, br = mat("groove", "#050608", .3, coat=.6), brass()
    for z in ROWS_Z:
        r = slab(2.02, .15, .02, .074, groove, .004)
        r.rotation_euler, r.location = (math.pi / 2, 0, 0), (-1.86, -.13, z)
        c = slab(.05, .2, .1, .02, br, .012)
        c.rotation_euler, c.location = (math.pi / 2, 0, 0), (-2.87, -.12, z)
    box(1.33, -.26, .52, 1.5, .3, .16, marble(), .02)               # ledge of the lamp
    box(1.33, -.26, .42, 1.56, .34, .03, br, .01)
    ledge = [2.06, 1.3, .54]
    for z in ledge:
        box(3.24, -.2, z, 1.62, .2, .035, br, .01)
    area((-5, -4, 3.4), (-1, 0, 2), 2.2, 170, "#FF8A3C").visible_glossy = False
    area((5, -4, 3.4), (1, 0, 2), 2.2, 150, "#3FDC88").visible_glossy = False
    area((0, -5, 7), (0, 0, 2), 4, 430)
    lamp = bpy.data.lights.new("flame", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size = 14, rgb("#FF8A32")[:3], .12
    lo = bpy.data.objects.new("flame", lamp)
    bpy.context.collection.objects.link(lo)
    lo.location = (1.33, -.55, 1.25)
    lo.visible_glossy = False
    d = 30
    cam = camera((0, -d, h / 2 + 2.2), (0, 0, h / 2), 36 * d / w)
    shot("board", 84)
    P = lambda *p: where(cam, p)                                    # noqa: E731
    note("board", dict(size=[w * 100, h * 100], shelf=[P(-4.17 + 2.085 * i, -.1, top) for i in range(4)], shelf_end=P(4.17, -.1, top), label=P(0, -.31, top - .24),
                       left=[P(-4.17, -.1, 2.96), P(-.09, -.1, .16)], right=[P(.09, -.1, 2.96), P(4.17, -.1, .16)],
                       rows=[[P(-2.85, -.15, z), P(-.85, -.15, z)] for z in ROWS_Z], lamp=P(1.33, -.26, .6), wheel=P(1.33, -.12, 1.62),
                       ledge=[P(2.46, -.24, z + .018) for z in ledge]))


# ------------------------------------------------------------------ small things
def prop_rig(k=1.0):
    world("#8890A8", .35)
    area((-4, -4, 2.5), (0, 0, 0), 2.6, 300 * k, "#FFC49A")
    area((4, -4, 2), (0, 0, 0), 2.6, 250 * k, "#B8FFD6")
    area((0, -3, 5), (0, 0, 0), 3, 280 * k)
    area((0, 4, 3), (0, 0, 0), 3, 240 * k)


def star(m, r=.46, k=.44, d=.17):
    v = [(0, -d, 0), (0, d, 0)] + [((r if i % 2 == 0 else r * k) * math.sin(TAU * i / 10), 0, (r if i % 2 == 0 else r * k) * math.cos(TAU * i / 10)) for i in range(10)]
    f = [t for i in range(10) for t in ((0, 2 + (i + 1) % 10, 2 + i), (1, 2 + i, 2 + (i + 1) % 10))]
    return parent(empty(), bevel(obj("star", v, f, m), .018, 3, .2))


def person(m, x, y, s):
    g = empty((x, y, -.45))
    head = prim("uv_sphere", m, radius=.15, location=(0, 0, .72), segments=48, ring_count=24)
    body = lathe([(0, 0), (.24, 0), (.27, .03), (.27, .2), (.24, .36), (.16, .47), (.07, .52), (0, .53)], m, 64)
    parent(g, head, body)
    g.scale = (s, s, s)
    return g


def ball(m, x, z, r=.13):
    return prim("uv_sphere", m, radius=r, location=(x, 0, z), segments=48, ring_count=24)


def sheet(name, n, pose, q=82):
    """n frames side by side, for a film strip that CSS steps through."""
    ims = []
    for i in range(n):
        pose(i / n)
        ims.append(shot(f"{name}-{i:02d}", keep=False))
    out = Image.new("RGBA", (ims[0].width * n, ims[0].height))
    for i, im in enumerate(ims):
        out.paste(im, (i * im.width, 0))
    store(name, out, q)


N = 12


def totals():
    """What the four totals count, swaying on the shelf: a commit, a pull request, a star, two people."""
    def commit(b):
        t = prim("torus", lacquer("s"), major_radius=.23, minor_radius=.08, major_segments=64, minor_segments=24, rotation=(math.pi / 2, 0, 0))
        return parent(empty(), t, rods("r", [((-.5, 0, 0), (-.29, 0, 0)), ((.29, 0, 0), (.5, 0, 0))], .055, b, 24))

    def pull(b):
        w = lacquer("w")
        pipe = rods("p", [((-.27, 0, -.3), (-.27, 0, .3)), ((.27, 0, -.3), (.27, 0, .1)), ((.27, 0, .1), (.05, 0, .32))], .045, b, 24)
        return parent(empty(), pipe, ball(w, -.27, .33), ball(w, -.27, -.33), ball(w, .27, -.33), ball(b, .05, .32, .075))

    makers = {"commits": commit, "prs": pull, "stars": lambda b: star(mat("gold", "#FFB52E", .16, metal=1)), "followers": lambda b: parent(empty(), person(lacquer("w"), .17, .22, .9), person(lacquer("g"), -.12, 0, 1))}
    for name, make in makers.items():
        reset(112, 112, 1, 64, transparent=True)
        prop_rig()
        g = make(brass())
        ortho(1.16, 10)

        def pose(t, g=g):
            g.rotation_euler = (0, 0, math.radians(38) * math.sin(TAU * t))
        sheet("total-" + name, N, pose)


def lamp():
    """A brass diya, and its flame as a film strip."""
    def bowl(m):
        o = lathe([(0, 0), (.26, 0), (.28, .03), (.1, .08), (.09, .13), (.2, .17), (.44, .3), (.5, .4), (.47, .41), (.4, .33), (0, .27)], m, 96)
        for v in o.data.vertices:                                   # pull one side out into a lip for the wick
            a = math.atan2(v.co.y, v.co.x)
            k = max(0, math.cos(a + math.pi / 2)) ** 6 * max(0, v.co.z - .17) * 1.1
            v.co.x *= 1 + k * .4
            v.co.y *= 1 + k * 1.6
        return o
    reset(280, 150, 1, 128, transparent=True)
    prop_rig(1.1)
    bowl(brass())
    lathe([(0, .35), (.42, .35)], mat("oil", "#C77A1E", .05, coat=1), 64)
    li = bpy.data.lights.new("f", "POINT")
    li.energy, li.color, li.shadow_soft_size = 12, rgb("#FF9A3C")[:3], .1
    lo = bpy.data.objects.new("f", li)
    bpy.context.collection.objects.link(lo)
    lo.location = (0, -.3, .75)
    cam = ortho(1.4, 14, centre=(0, 0, .26))
    shot("diya", 88)
    foot, wick = where(cam, (0, 0, 0)), where(cam, (0, -.4, .4))
    # flame: a soft skin of light, pale inside, orange at the tip
    reset(96, 176, 1, 48, transparent=True)
    world("#000000", 0)
    m = bpy.data.materials.new("flame")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, em, tr, mx, lw, co, sp, rp, inv = (nt.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "Emission", "BsdfTransparent", "MixShader", "LayerWeight", "TexCoord", "SeparateXYZ", "ValToRGB", "Math"))
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, rgb("#3A5BFF"), 1, rgb("#FF5A0A")
    for at, col in ((.12, "#FFB347"), (.4, "#FFF3CF"), (.72, "#FFC04A")):
        rp.color_ramp.elements.new(at).color = rgb(col)
    em.inputs[1].default_value = 1.5
    lw.inputs[0].default_value = .5
    inv.operation = "POWER"
    inv.inputs[1].default_value = 1.4
    for a, b in ((co.outputs["Generated"], sp.inputs[0]), (sp.outputs[2], rp.inputs[0]), (rp.outputs[0], em.inputs[0]), (lw.outputs["Facing"], inv.inputs[0]), (inv.outputs[0], mx.inputs[0]),
                 (em.outputs[0], mx.inputs[1]), (tr.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])):
        nt.links.new(a, b)
    prof = [(0, 0), (.07, .03), (.125, .12), (.15, .24), (.13, .4), (.085, .58), (.04, .76), (.012, .9), (0, .96)]
    fine = []                                                       # a smooth curve through the points
    for i in range(len(prof) - 1):
        p0, p1, p2, p3 = prof[max(0, i - 1)], prof[i], prof[i + 1], prof[min(len(prof) - 1, i + 2)]
        for k in range(8):
            q = k / 8
            fine.append(tuple(max(0, .5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q ** 3)) for a, b, c, d in zip(p0, p1, p2, p3)))
    o = lathe(fine + [prof[-1]], m, 48)
    base = [v.co.copy() for v in o.data.vertices]
    ortho(.62, 0, centre=(0, 0, .5))
    bpy.context.scene.camera.data.sensor_fit = "HORIZONTAL"

    def pose(t):
        tall = 1 + .1 * math.sin(TAU * t) + .05 * math.sin(TAU * 3 * t + 1)
        for v, b in zip(o.data.vertices, base):
            u = b.z
            v.co = (b.x * (1 + .08 * math.sin(TAU * (2 * t - u))) + .055 * u ** 1.5 * math.sin(TAU * (t - u * .7)) + .02 * u * math.sin(TAU * (3 * t - u)), b.y, b.z * tall)
        o.data.update()
    sheet("flame", N, pose, 80)
    note("lamp", dict(foot=foot, wick=wick))


def wheel():
    """The Ashoka Chakra in navy enamel on brass: 24 spokes."""
    s = reset(400, 400, 1, 128, transparent=True)
    _ = s
    world("#A0A8C0", .5)
    area((0, -5, 3), (0, 0, 0), 5, 330)
    area((0, -6, 0), (0, 0, 0), 4, 60)
    navy, b = mat("navy", "#1420B8", .22, metal=.2, coat=1), brass()
    for r, k, m in ((.93, .055, navy), (.985, .022, b), (.87, .018, b)):
        prim("torus", m, major_radius=r, minor_radius=k, major_segments=128, minor_segments=20, rotation=(math.pi / 2, 0, 0))
    hub = prim("uv_sphere", navy, radius=.17, segments=64, ring_count=32)
    hub.scale = (1, .5, 1)
    prim("torus", b, major_radius=.18, minor_radius=.02, major_segments=96, minor_segments=16, rotation=(math.pi / 2, 0, 0))
    for i in range(24):
        a = TAU * i / 24
        d, n = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        v = [tuple(p) for p in (d * .17, d * .5 + n * .032, d * .88, d * .5 - n * .032, d * .5 + Vector((0, -.045, 0)))]
        obj("spoke", v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], navy)
        prim("uv_sphere", b, radius=.022, location=tuple(d * .845 + (n * .845 * math.tan(TAU / 48))), segments=16, ring_count=8)
    ortho(2.06)
    shot("wheel", 86)


def bars():
    """Lacquered rods for the languages; the right end is rounded and tipped with brass."""
    for t in "swg":
        reset(416, 40, 1, 96, transparent=True)
        prop_rig(1.1)
        r = .072
        prof = [(0, -1), (r, -1), (r, .985)]
        o = lathe(prof, lacquer(t), 64)
        tip = lathe([(r, .985), (r * 1.12, .99), (r * 1.12, 1.012), (r * .9, 1.03), (0, 1.038)], brass(), 64)
        parent(empty(), o, tip).rotation_euler = (0, math.pi / 2, 0)
        ortho(2.08, 4)
        shot("rod-" + t, 86)


def beads():
    for t in "swg":
        reset(72, 72, 1, 96, transparent=True)
        prop_rig(.55)
        prim("uv_sphere", lacquer(t), radius=.38, segments=64, ring_count=32)
        prim("torus", brass(), major_radius=.4, minor_radius=.045, major_segments=96, minor_segments=20, rotation=(math.radians(72), 0, 0))
        ortho(1, 10)
        shot("bead-" + t, 88)


def kite():
    """A paper kite made as the flag, the 24-spoke chakra at its centre, bowed over a bamboo cross behind it."""
    reset(520, 600, 1, 128, transparent=True)
    prop_rig(.8)
    n, tones = 24, {}
    for t in "swg":
        m = mat("paper" + t, TONES[t], .55, sheen=.2)
        m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .0
        tones[t] = m
    g = empty()
    for t, a, b in (("s", .29, 1.0), ("w", -.29, .29), ("g", -1.0, -.29)):
        v, f = [], []
        for i in range(n + 1):
            z = a + (b - a) * i / n
            half = (1 - abs(z)) * .92
            v += [(half * u, .28 * (half * u) ** 2, z) for u in (-1, -.5, 0, .5, 1)]
            if i:
                k = 5 * i
                f += [(k - 5 + j, k - 4 + j, k + 1 + j, k + j) for j in range(4)]
        obj("sheet", v, f, tones[t], smooth=True).parent = g
    bamboo = mat("bamboo", "#C99A55", .5)
    rods("spine", [((0, .06, -1), (0, .06, 1))], .016, bamboo, 12).parent = g
    rods("bow", [((u * .92, .28 * (u * .92) ** 2 + .06, 0), ((u + .1) * .92, .28 * ((u + .1) * .92) ** 2 + .06, 0)) for u in [i / 10 for i in range(-10, 10)]], .012, bamboo, 12).parent = g
    # the chakra lies on the paper and follows its bow
    navy, on = mat("navy", "#0A1A9E", .5), lambda q, a: (q * math.sin(a), .28 * (q * math.sin(a)) ** 2 - .012, q * math.cos(a))
    ring = [TAU * i / 72 for i in range(73)]
    rods("rim", [(on(.235, a), on(.235, b)) for a, b in zip(ring, ring[1:])], .017, navy, 10).parent = g
    rods("hub", [(on(.028, a), on(.028, b)) for a, b in zip(ring[::6], ring[6::6])], .026, navy, 10).parent = g
    rods("spokes", [(on(.03, TAU * i / 24), on(.235, TAU * i / 24)) for i in range(24)], .0068, navy, 8).parent = g
    for i, t in enumerate("swg"):
        o = obj("tail", [(-.02 + .1 * (i - 1), 0, -.94), (.02 + .1 * (i - 1), 0, -.94), (.17 * (i - 1) + .06, .1, -1.42), (.17 * (i - 1) - .06, .1, -1.42)], [(0, 1, 2, 3)], tones[t])
        o.parent = g
    g.rotation_euler = (math.radians(-14), math.radians(16), math.radians(26))
    ortho(2.5, 4, centre=(0, 0, -.12))
    bpy.context.scene.camera.data.ortho_scale = 2.72
    shot("kite", 88)


def props():
    for job in (totals, lamp, wheel, bars, beads, kite):
        job()


# ------------------------------------------------------------------ the contribution chart
CHART = dict(w=8.6, h=4.6, az=-16, el=32, cell=.212, weeks=36, days=7, tall=1.7, fill=.86)


def chart_rig():
    world("#5A6480", .45)
    area((-9, -9, 9), (0, 0, 0), 5, 2100, "#FFD2AC")
    area((9, -7, 8), (0, 0, 0), 5, 1300, "#CFFFE2")
    area((-2, 6, 11), (0, 0, 0), 6, 1500)


def chart():
    """The platform with one brass-set tile for each day, and one column in each colour, all seen by the same camera."""
    c = CHART
    s, W, D = c["cell"], c["cell"] * c["weeks"], c["cell"] * c["days"]
    centre = (.0, .16, .34)

    def view(scale=2):
        cam = ortho(c["w"], c["el"], c["az"], centre)
        return cam
    reset(round(c["w"] * 200), round(c["h"] * 200), 1, 160)
    chart_rig()
    obj("floor", [(-40, -40, -.2), (40, -40, -.2), (40, 40, -.2), (-40, 40, -.2)], [(0, 1, 2, 3)], mat("floor", "#10141D", .2, coat=.6))
    p = slab(W + .3, D + .3, .16, .07, granite(), .02)
    p.location.z = -.18
    b = slab(W + .38, D + .38, .08, .09, brass(), .015)
    b.location.z = -.2
    tile = mat("tile", "#2E3543", .3, coat=.6)
    for i in range(c["weeks"]):
        for j in range(c["days"]):
            box((i + .5) * s - W / 2, D / 2 - (j + .5) * s, -.012, s * .86, s * .86, .024, tile, .006)
    for k, col, e in ((-1, "#FF5A00", 1.15), (0, "#FFFFFF", 1.2), (1, "#0A8A40", 1.6)):          # lines of light behind the platform
        box(k * 3.5, 2.6, -.16, 3.3, .05, .05, mat("tube" + col, col, emit=e), .02)
        area((k * 3.5, 2.5, .3), (k * 3.5, 1, -.2), 2.6, 22, col, size_y=.2).visible_glossy = False
    cam = view()
    shot("chart", 84)
    o = where(cam, (-W / 2, D / 2, 0))
    px = lambda p: [round((q - r) * n * 100, 3) for q, r, n in zip(where(cam, p), o, (c["w"], c["h"]))]           # noqa: E731
    base = Vector((-W / 2, D / 2, 0))
    data = dict(size=[c["w"] * 100, c["h"] * 100], origin=[o[0] * c["w"] * 100, o[1] * c["h"] * 100], week=px(base + Vector((s, 0, 0))), day=px(base + Vector((0, -s, 0))),
                up=px(base + Vector((0, 0, 1)))[1], fill=c["fill"], tall=c["tall"])
    # the columns: as high as they ever get; the page sinks them into the platform to the height it needs
    for t in "swg":
        reset(64, 376, 1, 128, transparent=True)
        chart_rig()
        k = s * c["fill"]
        box(0, 0, c["tall"] / 2, k, k, c["tall"], lacquer(t), .014)
        cam = ortho(3.76 / 2, c["el"], c["az"], (0, 0, c["tall"] / 2))
        shot("column-" + t, 88)
        if t == "s":
            top = where(cam, (0, 0, c["tall"]))
            data["column"] = dict(size=[32, 188], top=[top[0] * 32, top[1] * 188])
    note("chart", data)


# ------------------------------------------------------------------ the day in Kolkata as a glowing tube
def day():
    w, h = PANELS["strip"]
    above(w, h)
    flat_rig(w, h)
    frame = slab(w - .03, h - .03, .16, .2, brass(), .05)
    frame.location.z = -.02
    slab(w - .13, h - .13, .2, .155, granite(), .035)
    x0, x1, y = -4.0, 4.0, h / 2 - .82
    m = mat("tube", "#000000", .25, coat=1, emit=1.25)
    nt = m.node_tree
    co, mp, rp = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB"))
    e = rp.color_ramp.elements
    stops = [(0, "#0A1270"), (4.4, "#1B2A9A"), (6, "#FF5A0A"), (8, "#FF9A4A"), (12, "#FFF6E8"), (16, "#6FD79A"), (18, "#0A9A4A"), (19.6, "#1B2A9A"), (24, "#0A1270")]
    e[0].position, e[0].color, e[1].position, e[1].color = 0, rgb(stops[0][1]), 1, rgb(stops[-1][1])
    for at, col in stops[1:-1]:
        rp.color_ramp.elements.new(at / 24).color = rgb(col)
    nt.links.new(co.outputs["Generated"], mp.inputs[0])
    nt.links.new(mp.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Emission Color"])
    tube = slab(x1 - x0, .11, .1, .054, m, .04)
    tube.location = (0, y, .2)
    for x in (x0, x1):
        cap = slab(.09, .17, .16, .03, brass(), .02)
        cap.location = (x, y, .19)
    shot("day")
    note("day", dict(size=[w * 100, h * 100], x0=(x0 + w / 2) * 100, x1=(x1 + w / 2) * 100, y=82))


if __name__ == "__main__":
    jobs = [a for a in sys.argv[1:] if not a.startswith("-")]
    for job in jobs or ("panels", "buttons", "glyphs", "board", "props", "chart", "day"):
        globals()[job]()
