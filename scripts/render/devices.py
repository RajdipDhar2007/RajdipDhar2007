"""One film per project: its own screenshots on a laptop, monitor or phone, or a model of what it is about.

The file name is the project key used by scripts/featured.py. A pinned project without a film keeps its drawn card.
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403

FRAMES, W, H = 48, 720, 480


LIT = "--lit" in sys.argv                                     # the studio in daylight instead of after dark
TAG = "-lit" if LIT else ""


def stage(screens=True, low=True):
    """Mirror floor with three bars of saffron, white and green light behind it; dark by night, sky blue and sunny by day."""
    if LIT:
        return daylight(screens, low)
    world("#5A6480", .35)
    floor = mat("floor", "#0B0D12", .16, coat=.6)
    obj("floor", [(-30, -12, 0), (30, -12, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], floor)
    for i, (x, c, e) in enumerate(((-2.9, "#FF5A00", 1.5), (0, "#FFFFFF", 2), (2.9, "#008A3E", 2.6))):
        box(x, 5.2, 2.2, 2.55, .06, .09, mat(f"tube{i}", c, emit=e), .02)
        if low:
            box(x, 5.2, .06, 2.55, .06, .06, mat(f"tubb{i}", c, emit=e), .02)
    obj("wall", [(-30, 6, 0), (30, 6, 0), (30, 6, 14), (-30, 6, 14)], [(0, 1, 2, 3)], mat("wall", "#39415A", .6))
    area((-4.5, -2, 3.2), (0, 0, .8), 2, 330, "#FF8A3C")
    area((4.5, -2, 3.2), (0, 0, .8), 2, 300, "#4BE38F")
    top = area((0, -3.5, 5), (0, 0, .8), 3, 330)
    top.visible_glossy = not screens                          # a white patch on a lit screen would hide the picture
    area((-3.4, 4.6, .4), (-3, 6, 1.6), 1.2, 60, "#FF6E00")       # washes of colour up the wall
    area((3.4, 4.6, .4), (3, 6, 1.6), 1.2, 60, "#0AA04E")


def daylight(screens, low):
    world("#CFE2F5", .55)
    obj("floor", [(-30, -12, 0), (30, -12, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], mat("floor", "#D8E2EC", .14, coat=.7))
    obj("wall", [(-30, 6, 0), (30, 6, 0), (30, 6, 14), (-30, 6, 14)], [(0, 1, 2, 3)], mat("wall", "#8FBFE8", .7))
    for i, (x, c) in enumerate(((-2.9, "#FF6E00"), (0, "#FFFFFF"), (2.9, "#0A9A50"))):
        box(x, 5.2, 2.2, 2.55, .12, .14, mat(f"tube{i}", c, .2, coat=1, emit=.25), .04)
        if low:
            box(x, 5.2, .1, 2.55, .12, .12, mat(f"tubb{i}", c, .2, coat=1, emit=.25), .04)
    sunlight("#FFF1D8", 2.1, (48, 0, -34), 3)
    area((4.5, -3, 3.2), (0, 0, .8), 3, 90, "#DDF0FF").visible_glossy = not screens


def shots(name):
    return [SHOTS / f"{name}-1.jpg", SHOTS / f"{name}-2.jpg"]


def swap(mats, t):
    """Show the first picture for half of the loop and the second for the other half, with a short cross-fade."""
    k = min(1, max(0, .5 + 6 * math.sin(TAU * (t - .02)) / 2))
    for m in mats:
        m["mix"].inputs["Factor"].default_value = k


def two_screens(name, emit=2.2):
    a, b = shots(name)
    m = image_mat("screen", a, emit)
    nt = m.node_tree
    first = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    second = nt.nodes.new("ShaderNodeTexImage")
    second.image, second.extension = bpy.data.images.load(str(b)), "EXTEND"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(first.outputs[0], mix.inputs["B"])
    nt.links.new(second.outputs[0], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Emission Color"])
    return m, mix


def fade(mix, t):
    mix.inputs["Factor"].default_value = min(1, max(0, .5 + 3 * math.sin(TAU * t + .4)))


def laptop(screen_mat, aspect=1.6):
    """Aluminium laptop, screen facing -Y, hinge at the back; about 3 units wide."""
    alu, dark = mat("alu", "#B9BDC6", .28, metal=1), mat("keys", "#14161C", .5)
    g = empty()
    base = slab(3.2, 2.15, .1, .14, alu, .025)
    kids = [base, box(0, .28, .101, 2.8, 1.02, .012, mat("well", "#23262E", .5), .004), box(0, -.66, .101, 1.05, .62, .008, mat("pad", "#A4A8B2", .22, metal=.9), .003)]
    for r in range(5):
        for k in range(14):
            kids.append(box(-1.3 + k * .2, .68 - r * .2, .115, .165, .165, .022, dark, .008, 2))
    lid = empty((0, 1.05, .08))
    h = 2.9 / aspect
    back = slab(3.2, h + .26, .06, .14, alu, .02)
    back.rotation_euler, back.location = (math.pi / 2, 0, 0), (0, .06, h / 2 + .12)
    bez = slab(3.13, h + .2, .012, .11, mat("bezel", "#050608", .15, coat=1), .003)
    bez.rotation_euler, bez.location = (math.pi / 2, 0, 0), (0, .001, h / 2 + .12)
    s = screen_plane(2.9, h, screen_mat)
    s.location = (0, -.0125, h / 2 + .13)
    parent(lid, back, bez, s)
    lid.rotation_euler = (math.radians(-14), 0, 0)
    return parent(g, *kids, lid)


def periodictable():
    m, mix = two_screens("periodic")
    g = laptop(m)
    # a carbon atom floating in front of the lid
    atom = empty((1.75, -1.15, 1.35))
    cols = [mat("p", "#FF6E00", .18, coat=1), mat("n", "#F2F2F2", .18, coat=1)]
    rnd = random.Random(3)
    for i in range(12):
        z = 1 - 2 * (i + .5) / 12
        r, a = math.sqrt(1 - z * z), i * 2.4
        parent(atom, prim("uv_sphere", cols[i % 2], radius=.105, location=(.15 * r * math.cos(a), .15 * r * math.sin(a), .15 * z), segments=32, ring_count=16))
    wire, el = mat("orbit", "#D8DCE6", .2, metal=1), mat("electron", "#18E07A", emit=1.6)
    rings = []
    for i, (tx, ty) in enumerate(((1.2, 0), (1.2, 1.05), (1.2, 2.1))):
        hold = empty()
        hold.rotation_euler = (tx, 0, ty)
        ring = prim("torus", wire, major_radius=.62, minor_radius=.011, major_segments=96, minor_segments=8)
        spin = empty()
        e1, e2 = (prim("uv_sphere", el, radius=.045, location=(s * .62, 0, 0)) for s in (1, -1))
        parent(spin, e1, e2)
        parent(hold, ring, spin)
        hold.parent = atom
        rings.append(spin)
    g.location = (-.35, .2, 0)
    camera((0, -7.6, 2.45), (.12, .1, 1.02), 50, 4, 7)

    def pose(t):
        fade(mix, t)
        g.rotation_euler.z = math.radians(9 * math.sin(TAU * t) + 6)
        atom.rotation_euler.z = TAU * t
        atom.location.z = 1.35 + .08 * math.sin(TAU * t)
        for i, r in enumerate(rings):
            r.rotation_euler.z = TAU * t + i * 1.1
    return pose


def ultimatecraft():
    m, mix = two_screens("craft", 1.25)
    dark = mat("mon", "#0C0E13", .25, coat=1)
    g = empty((-.3, .5, 0))
    body = slab(4.1, 2.36, .1, .07, dark, .02)
    body.rotation_euler, body.location = (math.pi / 2, 0, 0), (0, .1, 1.62)
    s = screen_plane(3.96, 2.2275, m)
    s.location = (0, -.003, 1.62)
    alu = mat("stand", "#9EA3AE", .28, metal=1)
    parent(g, body, s, box(0, .14, .55, .34, .06, 1.1, alu, .02), slab(1.3, .8, .04, .2, alu, .015))
    # blocks in front of the monitor: turf, soil and stone, with noisy pixels like the game's own textures
    def pixels(name, a, b, seed):
        k = mat(name, a, .85)
        nt = k.node_tree
        co, sn = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
        sn.operation = "SNAP"
        sn.inputs[1].default_value = (1 / 8,) * 3
        add = nt.nodes.new("ShaderNodeVectorMath")
        add.inputs[1].default_value = (seed + .0623, .0623, .0623)
        n, r = nt.nodes.new("ShaderNodeTexWhiteNoise"), nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = rgb(a), rgb(b)
        nt.links.new(co.outputs["Object"], add.inputs[0])
        nt.links.new(add.outputs[0], sn.inputs[0])
        nt.links.new(sn.outputs[0], n.inputs[0])
        nt.links.new(n.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        return k
    turf, soil, stone, ore = pixels("turf", "#3E8E2F", "#6BBF46", 1), pixels("soil", "#6B4426", "#8F6138", 2), pixels("stone", "#6A6D72", "#94979C", 3), pixels("ore", "#FF7A1F", "#FFC46A", 4)
    ore.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
    q, cubes = .42, []
    for x, y, z, k in ((1.75, -1.5, 0, stone), (2.17, -1.5, 0, soil), (2.17, -1.08, 0, soil), (1.75, -1.08, 0, stone), (2.17, -1.08, 1, soil), (2.17, -1.5, 1, "t"), (2.17, -1.08, 2, "t"), (1.75, -1.08, 1, "t"), (-2.45, -1.35, 0, "t"), (-2.03, -1.35, 0, ore), (-2.45, -.93, 0, soil), (-2.45, -.93, 1, "t")):
        z = z * q + q / 2
        cubes.append(box(x, y, z, q * .995, q * .995, q * .995, soil if k == "t" else k, .006, 2))
        if k == "t":
            box(x, y, z + q * .43, q * 1.004, q * 1.004, q * .16, turf, .006, 2)
    gem = box(-1.95, -1.35, .95, .26, .26, .26, mat("gem", "#0ACB62", .05, trans=.6, coat=1, emit=.5), .02)
    camera((0, -8.3, 2.3), (0, .2, 1.22), 50, 5, 8.3)
    cam = bpy.context.scene.camera

    def pose(t):
        fade(mix, t)
        gem.rotation_euler = (.6, .6, TAU * t)
        gem.location.z = .95 + .1 * math.sin(TAU * t)
        cam.location.x = 1.1 * math.sin(TAU * t)
        aim(cam, (0, .2, 1.22))
    return pose


def ball_texture(n):
    """Pool ball, equirectangular: stripes from nine up, two number discs."""
    from PIL import Image, ImageDraw, ImageFont
    f = WORK / f"ball{n}.png"
    col = {1: "#F5B800", 2: "#1238B8", 3: "#D4231C", 4: "#4A1D7A", 5: "#FF671F", 6: "#0A8A48", 7: "#7A1420", 8: "#0C0C0E", 9: "#F5B800", 10: "#1238B8", 13: "#FF671F", 14: "#0A8A48"}[n]
    im = Image.new("RGB", (2048, 1024), "#F6F1E4" if n > 8 else col)
    d = ImageDraw.Draw(im)
    if n > 8:
        d.rectangle((0, 290, 2048, 734), fill=col)
    font = ImageFont.truetype(str(FONTS / "Poppins-SemiBold.ttf"), 190)
    for cx in (512, 1536):
        d.ellipse((cx - 170, 342, cx + 170, 682), fill="#FBF8F0")
        d.text((cx, 512), str(n), font=font, fill="#111111", anchor="mm")
    im.save(f)
    return f


def rackuponchainhilo():
    felt = mat("felt", "#0A7A45" if LIT else "#04653A", .95, sheen=.15)
    obj("table", [(-9, -4.4, .02), (9, -4.4, .02), (9, 4.2, .02), (-9, 4.2, .02)], [(0, 1, 2, 3)], felt)
    wood = mat("rail", "#5A2A12", .25, coat=1)
    box(0, 4.5, .22, 18, .7, .5, wood, .1)
    balls, r = [], .42
    spots = [(0, -.6), (-.44, .16), (.44, .16), (-.88, .92), (0, .92), (.88, .92)]
    rnd = random.Random(8)
    for (x, y), n in zip(spots, (5, 9, 6, 10, 8, 14)):
        m = mat(f"ball{n}", WHITE, .06, coat=1)
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(ball_texture(n)))
        m.node_tree.links.new(t.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        o = prim("uv_sphere", m, radius=r, location=(x * 1.02, y * 1.02 + .3, r + .02), segments=64, ring_count=32)
        o.rotation_euler = (rnd.uniform(-.35, .35), rnd.uniform(-.3, .3), rnd.uniform(-.4, .4))
        balls.append(o)
    # the hi-lo ball hovering above the rack, between an up and a down arrow
    m = mat("hero", WHITE, .05, coat=1)
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(ball_texture(13)))
    m.node_tree.links.new(t.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    top = prim("uv_sphere", m, radius=.62, location=(0, .2, 2.0), segments=96, ring_count=48)
    arrow = [(-.34, 0), (0, .46), (.34, 0), (.14, 0), (.14, -.42), (-.14, -.42), (-.14, 0)]
    signs = []
    for s, c in ((1, "#0AC45E"), (-1, "#FF6E00")):
        v = [(x, y, z * s) for y in (-.09, .09) for x, z in arrow]
        f = [tuple(range(7)), tuple(range(13, 6, -1))] + [(i, i + 7, (i + 1) % 7 + 7, (i + 1) % 7) for i in range(7)]
        o = bevel(obj("arrow", v, f, mat("sign" + c, c, .2, coat=1, emit=.35)), .03)
        o.location = (s * 1.75, .2, 1.95)
        signs.append((o, s))
    camera((0, -7.4, 2.7), (0, .25, 1.12), 50, 3.2, 7.2)
    cam = bpy.context.scene.camera

    def pose(t):
        top.rotation_euler.z = TAU * t
        top.location.z = 2.0 + .07 * math.sin(2 * TAU * t)
        for o, s in signs:
            o.location.z = 1.95 + s * .16 * math.sin(2 * TAU * t)
            o.rotation_euler.z = .5 * math.sin(TAU * t)
        cam.location.x = 1.0 * math.sin(TAU * t)
        aim(cam, (0, .25, 1.12))
    return pose


def phone(pic):
    g = empty()
    w, h = 1.32, 1.32 * 2560 / 1260
    body = slab(w + .13, h + .13, .15, .22, mat("frame", "#A8ACB6", .22, metal=1), .035)
    glass = slab(w + .08, h + .08, .012, .2, mat("glass", "#050608", .08, coat=1), .004)
    body.rotation_euler = glass.rotation_euler = (math.pi / 2, 0, 0)
    body.location, glass.location = (0, .075, 0), (0, -.073, 0)
    n, r, v = 10, .17, []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)):
        v += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), 0, cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    s = obj("screen", v, [tuple(reversed(range(len(v))))], image_mat("shot", pic, 1.7), uv=[(x / w + .5, z / h + .5) for x, _, z in v])
    s.data.flip_normals()
    s.location.y = -.087
    return parent(g, body, glass, s)


def attendtrack():
    a, b = shots("attend")
    p, q = phone(a), phone(b)
    calendar = empty((2.1, -.7, .62))
    page, ring = mat("page", "#F4F1E8", .6), mat("ring", "#C9CDD6", .2, metal=1)
    block = box(0, 0, 0, 1.0, .3, 1.0, page, .05)
    head = box(0, -.005, .4, 1.01, .31, .24, mat("head", "#FF6E00", .3, coat=1), .05)
    tick = rods("tick", [((-.24, -.2, -.1), (-.06, -.2, -.28), .055), ((-.09, -.2, -.28), (.28, -.2, .14), .055)], .05, mat("tick", "#0A9A50", .25, coat=1), 20)
    parent(calendar, block, head, tick, *[prim("torus", ring, major_radius=.08, minor_radius=.02, location=(x, -.02, .54), rotation=(0, math.pi / 2, 0)) for x in (-.28, .28)])
    camera((0, -7.9, 2.05), (.18, 0, 1.36), 48, 4.5, 7.7)

    def pose(t):
        s, c = math.sin(TAU * t), math.cos(TAU * t)
        p.location, p.rotation_euler = (-.98, -.35, 1.62 + .05 * s), (math.radians(-3), 0, math.radians(17 + 11 * s))
        q.location, q.rotation_euler = (.6, .55, 1.62 + .05 * c), (math.radians(-3), 0, math.radians(-15 + 11 * s))
        calendar.location.z = .72 + .06 * c
        calendar.rotation_euler.z = math.radians(-18 + 14 * s)
        tick.scale = (1, 1, 1)
    return pose


def taskflow():
    m, mix = two_screens("task", 2.6)
    g = laptop(m)
    g.location = (.5, .3, 0)
    cards = []
    ink = mat("line", "#C9CEDA", .5)
    for i, c in enumerate(("#FF6E00", "#F4F2EC", "#0A9A50")):
        card = empty()
        plate = slab(1.25, .42, .06, .09, mat("card" + c, c, .25, coat=1), .015)
        plate.rotation_euler = (math.pi / 2, 0, 0)
        dark = mat("ink" + c, "#1A1D26" if i == 1 else "#FFFFFF", .4)
        tick = rods("tick", [((-.5, -.075, .0), (-.44, -.075, -.07), .02), ((-.445, -.075, -.07), (-.32, -.075, .08), .02)], .02, dark, 12)
        parent(card, plate, tick, box(.12, -.07, .06, .68, .02, .05, dark, .008), box(.0, -.07, -.07, .44, .02, .04, dark, .008))
        cards.append(card)
    camera((0, -7.6, 2.45), (0, .1, 1.05), 47, 4, 7)

    def pose(t):
        fade(mix, t)
        g.rotation_euler.z = math.radians(-8 + 8 * math.sin(TAU * t))
        for i, c in enumerate(cards):
            c.location = (-1.62 + .12 * i, -1.2 - .1 * i, 1.95 - i * .56 + .06 * math.sin(TAU * (t + i / 3)))
            c.rotation_euler = (0, 0, math.radians(20 + 7 * math.sin(TAU * (t + i / 6))))
    return pose


def default():
    """For a pinned project without a scene of its own: a code tag in three colours."""
    signs = []
    for i, (ch, c, x) in enumerate((("<", "#FF6E00", -1.55), ("/", "#F4F2EC", 0), (">", "#0A9A50", 1.55))):
        o = text3d(ch, 2.6, .5, mat("tag" + c, c, .18, coat=1), .06)
        bpy.context.view_layer.update()
        hold = empty((x, 0, 1.45))
        o.location.z = -.9
        o.parent = hold
        signs.append(hold)
    camera((0, -7.6, 2.0), (0, 0, 1.3), 50)

    def pose(t):
        for i, h in enumerate(signs):
            h.rotation_euler.z = .55 * math.sin(TAU * (t - i * .12))
            h.location.z = 1.45 + .1 * math.sin(TAU * (t - i * .2))
    return pose


SCENES = {f.__name__: f for f in (periodictable, ultimatecraft, rackuponchainhilo, attendtrack, taskflow, default)}

if __name__ == "__main__":
    for key in [a for a in sys.argv[1:] if a in SCENES] or SCENES:
        reset(W, H, FRAMES, 40)
        stage(screens=key != "rackuponchainhilo")
        render(key + TAG, FRAMES, SCENES[key](), .12)
