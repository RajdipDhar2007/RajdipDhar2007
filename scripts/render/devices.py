"""One film per project, shot on the desk of desk.py: its own screenshots on a laptop, monitor or phone, among things that tell what it is about.
`stage` is the darker studio of the arcade and the contact buttons (parts.py).

The file name is the project key used by scripts/featured.py. A pinned project without a film keeps its drawn card.
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from desk import chai, glassware, grain, keyboard, link, macbook10, mouse, paper, peg, pencil, phone, polaroid, studio  # noqa: E402

FRAMES, W, H = 48, 720, 480
LENGTH = {"periodictable": 80}                                # films longer than FRAMES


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
    m = image_mat("screen", a, emit, .4, 0)
    nt = m.node_tree
    nt.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .08      # an anti-glare screen: no lamp over the picture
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


def periodictable():
    """The app itself plays on the laptop: run capture.py table first."""
    m = image_mat("screen", WORK / "table" / "000.png", 1.5, .4, 0, LENGTH["periodictable"])
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .08
    studio()
    g = macbook10(m)
    g.location = (-.62, .25, 0)
    glassware("flask", "#12C25E", -2.72, .95, 1.12, .42)
    glassware("beaker", "#FF7A14", -2.35, -1.05, .72, .6)
    # a carbon atom as a desk sculpture: enamel balls, brass orbits, a walnut foot
    brass, foot = mat("brass wire", "#D2A24E", .2, metal=1), grain("foot", "#2A140A", "#6A3C20", (3, 3, 9), .3, .15, .01, .5)
    x, y, z = 1.72, -.75, 1.34
    lathe([(0, 0), (.42, 0), (.44, .03), (.44, .12), (.40, .16), (0, .16)], foot, 64).location = (x, y, 0)
    lathe([(0, .16), (.10, .16), (.08, .2), (.025, .24), (.02, z - .16), (0, z - .16)], brass, 32).location = (x, y, 0)
    atom = empty((x, y, z))
    cols = [mat("p", "#F2600C", .16, coat=1), mat("n", "#EFECE4", .16, coat=1)]
    for i in range(12):
        q = 1 - 2 * (i + .5) / 12
        r, a = math.sqrt(1 - q * q), i * 2.4
        parent(atom, prim("uv_sphere", cols[i % 2], radius=.112, location=(.155 * r * math.cos(a), .155 * r * math.sin(a), .155 * q), segments=48, ring_count=24))
    el, rings = mat("electron", "#12C868", .12, coat=1, emit=.5), []
    for i, (tx, tz, r) in enumerate(((1.2, 0, .42), (1.25, 1.05, .56), (1.15, 2.1, .64))):
        hold, spin = empty(), empty()
        hold.rotation_euler = (tx, 0, tz)
        ring = prim("torus", brass, major_radius=r, minor_radius=.012, major_segments=128, minor_segments=12)
        parent(spin, *(prim("uv_sphere", el, radius=.06, location=(q * r, 0, 0), segments=32, ring_count=16) for q in (1, -1)))
        parent(hold, ring, spin)
        hold.parent = atom
        rings.append(spin)
    camera((0, -7.6, 2.5), (-.2, .1, 1.02), 50, 1.1, 8.0)
    cam = bpy.context.scene.camera

    def pose(t):
        g.rotation_euler.z = math.radians(7)
        atom.rotation_euler.z = TAU * t
        for i, r in enumerate(rings):
            r.rotation_euler.z = TAU * t * (1 if i % 2 else -1) + i * 1.1
        cam.location.x = .55 * math.sin(TAU * t)
        aim(cam, (-.2, .1, 1.02))
    return pose


def ultimatecraft():
    m, mix = two_screens("craft", 1.15)
    studio(tubes=3.3)
    dark, alu = mat("mon", "#101116", .35, metal=.3), mat("stand", "#9EA3AE", .28, metal=1)
    g = empty((-.15, .9, 0))
    body = slab(4.1, 2.36, .12, .06, dark, .02)
    body.rotation_euler, body.location = (math.pi / 2, 0, 0), (0, .12, 1.72)
    s = screen_plane(4.02, 2.26, m)
    s.location = (0, -.003, 1.73)
    parent(g, body, s, box(0, .2, .55, .34, .08, 1.1, alu, .03), slab(1.5, .9, .05, .2, alu, .02))
    keyboard(-.35, -1.15, 3)
    mouse(1.62, -1.2)

    # blocks from the game as turned toys: turf, soil, stone and ore, with the noisy pixels of its textures pressed into the surface
    def pixels(name, a, b, seed):
        k = mat(name, a, .55, coat=.25)
        nt = k.node_tree
        co, sn = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
        sn.operation = "SNAP"
        sn.inputs[1].default_value = (.0525,) * 3
        add = nt.nodes.new("ShaderNodeVectorMath")
        add.inputs[1].default_value = (seed + .0263, .0263, .0263)
        n, r, bu = nt.nodes.new("ShaderNodeTexWhiteNoise"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeBump")
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = rgb(a), rgb(b)
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .5, .012
        p = nt.nodes["Principled BSDF"]
        link(k, (co.outputs["Object"], add.inputs[0]), (add.outputs[0], sn.inputs[0]), (sn.outputs[0], n.inputs[0]), (n.outputs[0], r.inputs[0]), (r.outputs[0], p.inputs["Base Color"]),
             (n.outputs[0], bu.inputs["Height"]), (bu.outputs[0], p.inputs["Normal"]))
        return k
    turf, soil, stone, ore = pixels("turf", "#2F7A22", "#68BE42", 1), pixels("soil", "#5A3820", "#8F6138", 2), pixels("stone", "#585B60", "#94979C", 3), pixels("ore", "#6A6D72", "#FF8A2A", 4)
    q = .42
    for x, y, z, k in ((2.1, -.35, 0, stone), (2.53, -.35, 0, soil), (2.53, .08, 0, soil), (2.1, .08, 0, stone), (2.53, .08, 1, soil), (2.53, -.35, 1, "t"), (2.53, .08, 2, "t"), (2.1, .08, 1, "t"),
                       (-2.75, -.65, 0, "t"), (-2.32, -.65, 0, ore), (-2.75, -.22, 0, soil), (-2.75, -.22, 1, "t")):
        z = z * q + q / 2
        box(x, y, z, q * .99, q * .99, q * .99, soil if k == "t" else k, .014, 3)
        if k == "t":
            box(x, y, z + q * .42, q * 1.006, q * 1.006, q * .18, turf, .014, 3)
    gem = prim("ico_sphere", mat("gem", "#22E07E", .0, trans=1, ior=2.0, emit=.12), smooth=False, radius=.2, subdivisions=1, location=(-2.32, -.65, .82))
    gem.scale = (.8, .8, 1.2)
    camera((0, -8.3, 2.5), (0, .2, 1.32), 50, 1.1, 9.1)
    cam = bpy.context.scene.camera

    def pose(t):
        fade(mix, t)
        gem.rotation_euler.z = TAU * t
        gem.location.z = .86 + .07 * math.sin(TAU * t)
        cam.location.x = .8 * math.sin(TAU * t)
        aim(cam, (0, .2, 1.32))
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
    brass = studio(table=False, tubes=2.95)
    felt = mat("felt", "#056A3A", .95, sheen=.12)
    N = felt.node_tree.nodes
    no, bu, co = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump"), N.new("ShaderNodeTexCoord")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 90, 4
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .25, .008
    link(felt, (co.outputs["Object"], no.inputs["Vector"]), (no.outputs[0], bu.inputs["Height"]), (bu.outputs[0], N["Principled BSDF"].inputs["Normal"]))
    obj("table", [(-9, -4.4, 0), (9, -4.4, 0), (9, 3.4, 0), (-9, 3.4, 0)], [(0, 1, 2, 3)], felt)
    box(0, 3.3, .14, 18, .4, .3, felt, .1)                                       # the cushion, the rail and its mother-of-pearl sights
    box(0, 3.95, .16, 18, .95, .42, grain("rail", "#2E1208", "#7A3A18", (.4, 5, 5), .22, .1, .01, 1), .07)
    pearl = mat("pearl", "#F2EEE4", .12, coat=1)
    for i in range(-3, 4):
        lathe([(0, .012), (.06, .010), (.065, 0)], pearl, 24).location = (i * 1.25, 3.95, .37)
    r = .42
    spots = [(0, -.6), (-.44, .16), (.44, .16), (-.88, .92), (0, .92), (.88, .92)]
    rnd = random.Random(8)

    def ball(n, radius, at):
        m = mat(f"ball{n}", WHITE, .05, coat=1)
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(ball_texture(n)))
        link(m, (t.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]))
        return prim("uv_sphere", m, radius=radius, location=at, segments=96, ring_count=48)
    for (x, y), n in zip(spots, (5, 9, 6, 10, 8, 14)):
        ball(n, r, (x * 1.02, y * 1.02 + .3, r)).rotation_euler = (rnd.uniform(-.35, .35), rnd.uniform(-.3, .3), rnd.uniform(-.4, .4))
    top = ball(13, .62, (0, .2, 2.0))
    # a cue lying on the cloth, and a cube of chalk
    a, b = Vector((3.9, -2.4, .13)), Vector((1.15, .35, .075))
    d = (b - a).normalized()
    rods("shaft", [(a, b, .062)], .06, grain("maple", "#B98A54", "#E2BE86", (1, 1, 1), .3, .05, .01, .8), 32)
    rods("ferrule", [(b, b + d * .12)], .062, mat("ivory", "#F4F0E4", .3, coat=.5), 32)
    rods("tip", [(b + d * .12, b + d * .17)], .058, mat("leather", "#2E6FB0", .9), 32)
    chalk = parent(empty((-2.15, -.95, 0)), box(0, 0, .17, .36, .36, .34, mat("label", "#1C4FA0", .6), .015), lathe([(0, .345), (.10, .347), (.15, .36), (.17, .36)], mat("chalk", "#5C9BE0", .95), 32))
    chalk.rotation_euler.z = .5
    # up or down: the call of the game, cut from solid coloured resin and edged in brass
    arrow, signs = [(-.34, 0), (0, .46), (.34, 0), (.14, 0), (.14, -.42), (-.14, -.42), (-.14, 0)], []
    for s, c in ((1, "#08B254"), (-1, "#FF6408")):
        hold = empty((s * 1.75, .2, 1.95))
        for k, dy, m in ((1, .085, mat("sign" + c, c, .12, coat=1, emit=.25)), (1.13, .06, brass)):
            v = [(x * k, y, (z + .02) * s * k) for y in (-dy, dy) for x, z in arrow]
            f = [tuple(range(7)), tuple(range(13, 6, -1))] + [(i, i + 7, (i + 1) % 7 + 7, (i + 1) % 7) for i in range(7)]
            o = obj("arrow", v, f, m)
            bm_normals(o)
            bevel(o, .02).parent = hold
        signs.append((hold, s))
    camera((0, -7.4, 2.7), (0, .25, 1.12), 50, .7, 7.0)
    cam = bpy.context.scene.camera

    def pose(t):
        top.rotation_euler.z = TAU * t
        top.location.z = 2.0 + .07 * math.sin(2 * TAU * t)
        for o, s in signs:
            o.location.z = 1.95 + s * .16 * math.sin(2 * TAU * t)
            o.rotation_euler.z = .5 * math.sin(TAU * t)
        cam.location.x = .8 * math.sin(TAU * t)
        aim(cam, (0, .25, 1.12))
    return pose


def bm_normals(o):
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()


def attendtrack():
    studio(tubes=3.2)
    alu, brass = mat("dock", "#B4B8C0", .3, metal=1), mat("wire", "#C9A050", .22, metal=1)
    docks = []
    for i, (pic, x, y) in enumerate(zip(shots("attend"), (-1.55, .3), (-.35, .5))):
        g = empty((x, y, 0))
        p = phone(image_mat("shot", pic, 1.25, .2, .3))
        p.location, p.rotation_euler = (0, 0, 1.52), (math.radians(-9), 0, 0)
        lean = box(0, .38, .95, .5, .05, 1.5, alu, .02)
        lean.rotation_euler = (math.radians(-9), 0, 0)
        parent(g, p, lean, slab(1.15, 1.0, .07, .2, alu, .02), box(0, -.02, .16, .6, .42, .05, alu, .02), box(0, .2, .11, .5, .05, .16, alu, .02))
        g.children[2].location.y = .1
        docks.append(g)
    # a desk calendar on a wire binding; the date is ticked
    page, card = mat("page", "#F2EEE2", .75), mat("card", "#E9541A", .5)
    cal = empty((2.3, -.45, 0))
    lean = empty((0, 0, 0))
    lean.rotation_euler = (math.radians(-16), 0, 0)
    parent(lean, box(0, .03, .62, 1.25, .03, 1.24, card, .008), box(0, -.005, .60, 1.17, .03, 1.14, page, .004), box(0, -.022, 1.06, 1.17, .006, .22, card, .001))
    ink, today = mat("ink", "#3A3C46", .7), mat("today", "#0A9A50", .5)
    for r in range(5):
        for k in range(7):
            on = (r, k) == (2, 4)
            parent(lean, box(-.45 + k * .15, -.023, .84 - r * .165, .10 if on else .062, .006, .10 if on else .045, today if on else ink, .001))
    for i in range(12):
        parent(lean, prim("torus", brass, major_radius=.055, minor_radius=.009, location=(-.5 + i * .091, .01, 1.22), rotation=(0, math.pi / 2, 0), major_segments=24, minor_segments=8))
    back = box(0, .36, .58, 1.25, .03, 1.24, card, .008)
    back.rotation_euler = (math.radians(16), 0, 0)
    parent(cal, lean, back)
    cal.rotation_euler.z = math.radians(-20)
    for i, (w, dp, h, c, a) in enumerate(((1.75, 1.2, .16, "#0B5E38", 8), (1.6, 1.1, .13, "#C8501A", -5))):        # two notebooks and a pencil in front
        z = .16 * i
        n = parent(empty((1.42, -1.75, z)), box(0, 0, h / 2, w - .04, dp - .04, h - .04, mat("sheets", "#EFE8D8", .9), .004), box(0, 0, .012, w, dp, .024, mat("cloth" + c, c, .7), .008), box(0, 0, h - .012, w, dp, .024, mat("cloth" + c, c, .7), .008))
        n.rotation_euler.z = math.radians(a)
    pencil((.85, -1.95, .33), (2.0, -1.5, .33), "#F2B418")
    camera((0, -8.0, 2.55), (.25, 0, 1.3), 48, 1.1, 8.4)

    def pose(t):
        s = math.sin(TAU * t)
        docks[0].rotation_euler.z = math.radians(13 + 13 * s)
        docks[1].rotation_euler.z = math.radians(-10 + 13 * math.sin(TAU * t + 1))
    return pose


def taskflow():
    m, mix = two_screens("task", 2.0)
    studio()
    g = macbook10(m)
    g.location, g.rotation_euler.z = (.42, .3, 0), math.radians(-9)
    cards = []
    for i, c in enumerate(("#F2600C", "#F1EDE2", "#0A8A48")):                    # tasks as enamelled tiles with a brass back
        card = empty()
        plate, rim = slab(1.25, .42, .05, .08, mat("card" + c, c, .14, coat=1), .015), slab(1.30, .47, .04, .1, mat("rim", "#C79A4A", .22, metal=1), .012)
        plate.rotation_euler = rim.rotation_euler = (math.pi / 2, 0, 0)
        rim.location.y = .035
        dark = mat("ink" + c, "#1A1D26" if i == 1 else "#FFFFFF", .4)
        tick = rods("tick", [((-.5, -.06, .0), (-.44, -.06, -.07), .02), ((-.445, -.06, -.07), (-.32, -.06, .08), .02)], .02, dark, 12)
        parent(card, plate, rim, tick, box(.12, -.053, .06, .68, .012, .05, dark, .004), box(.0, -.053, -.07, .44, .012, .04, dark, .004))
        cards.append(card)
    # a brass table clock whose hands go round
    brass, face, black = mat("case", "#C2933F", .2, metal=1), mat("dial", "#F4F0E6", .5), mat("hand", "#17181C", .35)
    ck = empty((2.16, -.95, .52))
    ck.rotation_euler = (math.radians(-6), 0, math.radians(-20))
    up = (math.pi / 2, 0, 0)
    parent(ck, prim("torus", brass, major_radius=.43, minor_radius=.055, rotation=up, major_segments=96, minor_segments=24), prim("cylinder", brass, radius=.43, depth=.2, location=(0, .1, 0), rotation=up, vertices=96),
           prim("cylinder", face, radius=.42, depth=.02, location=(0, -.005, 0), rotation=up, vertices=96, smooth=False), prim("cylinder", brass, radius=.035, depth=.05, location=(0, -.04, 0), rotation=up),
           *(rods("foot", [((q * .2, .08, -.4), (q * .28, .08, -.51))], .035, brass, 16) for q in (-1, 1)))
    for i in range(12):
        a, r0 = TAU * i / 12, .30 if i % 3 == 0 else .335
        parent(ck, rods("mark", [((r0 * math.sin(a), -.018, r0 * math.cos(a)), (.375 * math.sin(a), -.018, .375 * math.cos(a)))], .013 if i % 3 == 0 else .008, black, 8))
    hour, minute = rods("hour", [((0, -.024, -.04), (0, -.024, .19))], .015, black, 8), rods("minute", [((0, -.034, -.06), (0, -.034, .31))], .011, mat("minute", "#E8560C", .35), 8)
    parent(ck, hour, minute)
    steam = chai(-2.05, -.95)
    camera((0, -7.6, 2.5), (0, .1, 1.08), 47, 1.1, 8.0)

    def pose(t):
        fade(mix, t)
        steam(t)
        minute.rotation_euler.y, hour.rotation_euler.y = TAU * t, math.radians(300)
        for i, c in enumerate(cards):
            c.location = (-2.1 + .1 * i, .5 - .12 * i, 2.24 - i * .54 + .05 * math.sin(TAU * (t + i / 3)))
            c.rotation_euler = (0, 0, math.radians(18 + 6 * math.sin(TAU * (t + i / 6))))
    return pose


def camera_app():
    """What the phone shows: the viewfinder, the timer sliding up, the looks, then the countdown and the white flash. Returns (first picture, brightness of each)."""
    from PIL import Image
    src = Image.open(SHOTS / "frontlit.jpg").convert("RGB")
    view, timer, looks, count = (src.crop((28 + 468 * i, 28, 468 + 468 * i, 1005)) for i in (0, 1, 2, 3))
    white, out, power = Image.new("RGB", view.size, "#FFFDF8"), WORK / "app", []
    out.mkdir(parents=True, exist_ok=True)
    cut = 374                                                                    # the top of the timer sheet
    ease = lambda k: k * k * (3 - 2 * k)                                         # noqa: E731
    for f in range(FRAMES):
        lit = 0
        if f < 9:
            im = view
        elif f < 20:                                                             # sheet up, stay, down
            k = ease(min(1, (f - 8) / 3, (20 - f) / 3))
            im = Image.blend(view, timer, k)
            im.paste(view.crop((0, 0, 440, 977)), (0, 0))
            shade = Image.blend(view, Image.new("RGB", view.size), .45 * k)
            im.paste(shade)
            y = round(977 - (977 - cut) * k)
            im.paste(timer.crop((0, cut, 440, cut + 977 - y)), (0, y))
        elif f < 32:
            im = Image.blend(view, looks, min(1, (f - 19) / 2))
        elif f < 44:
            k = min(1, (f - 31) / 2)
            im, lit = Image.blend(looks, count, k), .55 * k
        elif f < 46:
            im, lit = white, 1
        else:
            k = (f - 45) / 3
            im, lit = Image.blend(white, view, k), 1 - k
        im.save(out / f"{f:03d}.png")
        power.append(lit)
    return out / "000.png", power


def frontlit():
    """The phone on a small tripod, lighting the desk with its screen before each photo; the prints of the series hang behind it."""
    from PIL import Image
    studio(tubes=3.75)
    first, power = camera_app()
    m = image_mat("app", first, 1.35, .2, .3, FRAMES)
    metal, rubber = mat("tripod", "#23252B", .35, metal=.8), mat("rubber feet", "#0C0C0E", .8)
    orange = mat("knob", "#F2600C", .3, coat=.6)
    stand = empty((-1.25, -.25, 0))
    p = phone(m, 1.2, 977 / 440, "#A88A5C")
    p.location, p.rotation_euler = (0, 0, 2.42), (math.radians(-4), 0, 0)
    parent(stand, p, box(0, -.02, 1.02, .5, .24, .10, metal, .03), box(0, .17, 1.35, .3, .07, .7, metal, .03), prim("uv_sphere", mat("ball", "#C9CDD4", .12, metal=1), radius=.115, location=(0, .06, .88)),
           lathe([(0, .62), (.13, .62), (.15, .66), (.15, .8), (.11, .86), (0, .86)], metal, 40), rods("knob", [((.13, .0, .74), (.27, -.02, .74))], .055, orange, 16))
    for i in range(3):
        a = TAU * i / 3 - math.pi / 2 + .5
        e = Vector((.72 * math.cos(a), .72 * math.sin(a), .06))
        parent(stand, rods("leg", [((.08 * math.cos(a), .08 * math.sin(a), .68), e)], .045, metal, 20), prim("uv_sphere", rubber, radius=.062, location=e))
    for q in (-1, 1):
        parent(stand, box(q * .15, -.12, 1.09, .06, .05, .12, metal, .012))
    # prints: the same portrait in the app's face filters
    sheet, prints = Image.open(SHOTS / "frontlit-faces.jpg").convert("RGB"), []
    for n, (c, r) in enumerate(((0, 0), (1, 1), (5, 0), (3, 0), (2, 0), (0, 1))):
        f = WORK / f"print{n}.png"
        sheet.crop((c * 320, r * 360 + 40, c * 320 + 320, r * 360 + 360)).resize((640, 640), Image.LANCZOS).save(f)
        prints.append(paper(f, f"print{n}"))
    pine, twine = grain("pine", "#B4824A", "#DDB57E", (9, 9, 1.5), .7, .15, .01), mat("twine", "#C8B08A", .9)
    at = lambda u: Vector((-4.6 + 9.2 * u, 1.35, 3.62 - 4 * .34 * u * (1 - u)))                 # noqa: E731
    rope = [at(i / 48) for i in range(49)]
    rods("twine", list(zip(rope, rope[1:])), .014, twine, 8)
    hung = []
    for n, x in enumerate((.28, 1.42, 2.56, -2.95)):
        q = at((x + 4.6) / 9.2)
        g, k = empty(q), peg(pine)
        o = polaroid(prints[n])
        o.location.z = -.1
        parent(g, k, o)
        hung.append(g)
    for n, x, y, a in ((4, .55, -.75, 14), (5, 1.6, -.55, -11)):                              # two more on the desk
        o = polaroid(prints[n])
        o.rotation_euler, o.location = (math.radians(-90), 0, math.radians(a)), (x, y + .5, .012 + .012 * n - .04)
    # rolls of film, for the looks
    steel, black = mat("roll", "#C4C8D0", .25, metal=1), mat("spool", "#101012", .4)
    for x, y, c in ((2.62, -.75, "#F2600C"), (2.36, -.3, "#0A8A48")):
        parent(empty((x, y, 0)), lathe([(0, 0), (.125, 0), (.135, .015), (.135, .05), (.125, .055)], steel, 48), lathe([(.125, .05), (.125, .42)], mat("label" + c, c, .3, coat=.6), 48),
               lathe([(.125, .415), (.135, .42), (.135, .455), (.125, .47), (0, .47)], steel, 48), lathe([(.05, .47), (.05, .54), (0, .54)], black, 24))
    glow = area((-1.1, -.5, 2.45), (-.5, -4, 1.7), 1.2, 1, "#FFF6E8", 2.6)
    glow.visible_camera = glow.visible_glossy = False
    fill = area((-.9, -1.2, 2.6), (1.3, 1.35, 2.4), 1.0, 1, "#FFF6E8", 2.0)                      # and what the face it lights would throw back
    fill.visible_camera = fill.visible_glossy = False
    camera((0, -8.9, 2.95), (.05, 0, 1.84), 50, 1.1, 8.9)

    def pose(t):
        k = power[round(t * FRAMES) % FRAMES]
        glow.data.energy, fill.data.energy = 6 + 150 * k, .5 + 300 * k
        stand.rotation_euler.z = math.radians(14 + 5 * math.sin(TAU * t))
        for i, g in enumerate(hung):
            g.rotation_euler = (.05 * math.sin(TAU * t + i * 1.7), .035 * math.sin(TAU * t + i * 2.1 + 1), .16 * math.sin(TAU * t + i * 1.3))
    return pose


def loci():
    """Two famous graphs on the desk: a golden trefoil knot and a glazed egg box surface, each on black marble."""
    m, mix = two_screens("loci", .72)
    studio()
    g = macbook10(m)
    g.location, g.rotation_euler.z = (-.3, .3, 0), math.radians(6)
    gold, stone, brass = mat("gold", "#E8A93A", .2, metal=1), mat("stone", "#15171C", .12, coat=1), mat("pin", "#C98A2E", .22, metal=1)
    nu, nv, V = 200, 24, []
    at = lambda u: Vector(((2 + .7 * math.cos(3 * u)) * math.cos(2 * u), (2 + .7 * math.cos(3 * u)) * math.sin(2 * u), .9 * math.sin(3 * u)))
    for i in range(nu):
        u = TAU * i / nu
        t = (at(u + .01) - at(u - .01)).normalized()
        b = t.cross(Vector((0, 0, 1))).normalized()
        w = b.cross(t)
        V += [tuple((at(u) + .42 * (math.cos(TAU * j / nv) * b + math.sin(TAU * j / nv) * w)) * .2) for j in range(nv)]
    q = lambda i, j: (i % nu) * nv + j % nv
    knot = obj("knot", V, [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(nu) for j in range(nv)], gold, smooth=True)
    knot.location = (2.0, -.7, 1.02)
    for x, y, r in ((2.0, -.7, .5), (-2.2, -.75, .5)):
        lathe([(0, 0), (r, 0), (r, .05), (r * .92, .1), (r * .92, .26), (r, .3), (r, .34), (0, .34)], stone, 64).location = (x, y, 0)
        rods("pin", [((x, y, .34), (x, y, .62))], .015, brass, 12)
    n, h = 60, .5
    xy = [(-h + 2 * h * i / (n - 1), -h + 2 * h * j / (n - 1)) for j in range(n) for i in range(n)]
    wave = lambda x, y, t: .13 * math.sin(8 * x + TAU * t) * math.cos(8 * y)
    egg = obj("egg", [(x, y, wave(x, y, 0)) for x, y in xy], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], mat("glaze", "#1F55D6", .14, coat=1), smooth=True)
    egg.modifiers.new("s", "SOLIDIFY").thickness = .03
    egg.location, egg.rotation_euler.z = (-2.2, -.75, .72), .5
    camera((0, -7.6, 2.5), (-.1, .1, 1.02), 48, 1.1, 8.0)

    def pose(t):
        fade(mix, t)
        knot.rotation_euler = (math.radians(66), 0, TAU * t)
        for v, (x, y) in zip(egg.data.vertices, xy):
            v.co.z = wave(x, y, t)
        egg.data.update()
    return pose


def mathforge():
    """A desk calculator that types on its own beside the laptop, and two big keys: pi and the orange equals."""
    m, mix = two_screens("mathforge", .68)
    studio()
    g = macbook10(m)
    g.location, g.rotation_euler.z = (-.42, .3, 0), math.radians(6)
    slate, ivory, dark, orange = mat("slate", "#3B464C", .4, metal=.15, coat=.3), mat("ivory", "#F2EDDD", .3, coat=.5), mat("fkey", "#59666E", .35, coat=.4), mat("orange", "#E8501C", .28, coat=.6)
    ink, white = mat("ink", "#14191B", .5), mat("white", "#F6F6F2", .5)
    calc = empty((1.95, -.75, .16))
    calc.rotation_euler = (math.radians(20), 0, math.radians(-14))
    glass = slab(.86, .34, .02, .04, mat("lcd", "#BAC8A6", .2, coat=1, emit=.35), .008)
    glass.location = (0, .56, .125)
    parent(calc, slab(1.06, 1.62, .12, .1, slate, .03), glass)
    keys = []
    for r in range(5):
        for c in range(4):
            last = r == 4 and c == 3
            k = box(0, 0, .035, .19, .15, .07, orange if last else ivory if r and c < 3 else dark, .02)
            k.location = (-.345 + .23 * c, .22 - .205 * r, .15)
            k.parent = calc
            keys.append(k)
    big = []
    for ch, x, y, cap, col, turn in (("\u03c0", -2.45, -.55, ivory, ink, 18), ("=", -1.55, -1.45, orange, white, 8)):
        q, t = empty((x, y, .16)), text3d(ch, .52, .05, col, .008)
        q.rotation_euler = (math.radians(48), 0, math.radians(turn))
        bpy.context.view_layer.update()
        flat = empty((0, 0, .36))
        flat.rotation_euler.x = -math.pi / 2
        xs, zs = [c[0] for c in t.bound_box], [c[1] for c in t.bound_box]
        t.location = (-(min(xs) + max(xs)) / 2, 0, -(min(zs) + max(zs)) / 2)
        t.parent = flat
        parent(q, box(0, 0, .17, .66, .66, .34, cap, .08), flat)
        q.scale = (.85,) * 3
        big.append(q)
    camera((0, -7.6, 2.5), (-.1, .1, 1.02), 48, 1.1, 8.0)

    def pose(t):
        fade(mix, t)
        for i, k in enumerate(keys):
            d = abs((t * 2 - (i * 7 % 20) / 20 + .5) % 1 - .5)
            k.location.z = .15 - .035 * max(0, 1 - d / .04)
        for i, q in enumerate(big):
            q.location.z = .16 + .14 * max(0, 1 - abs((t - .2 - i * .3 + .5) % 1 - .5) / .08)
    return pose


def meridian():
    """A model hot air balloon over the desk and a brass wind dial."""
    m, mix = two_screens("meridian", 1.6)
    studio()
    g = macbook10(m)
    g.location, g.rotation_euler.z = (-.3, .3, 0), math.radians(6)
    cloth, navy = mat("cloth", "#FFC21A", .45), mat("navy", "#14305A", .45)
    prof = [(.12, -.72), (.2, -.62), (.36, -.4), (.5, -.12), (.55, .12), (.5, .34), (.36, .5), (.18, .58), (0, .6)]
    n, V, A, B = 64, [], [], []
    for r, z in prof:
        V += [(r * (1 + .025 * abs(math.cos(8 * TAU * i / n))) * math.cos(TAU * i / n), r * (1 + .025 * abs(math.cos(8 * TAU * i / n))) * math.sin(TAU * i / n), z) for i in range(n)]
    for j in range(len(prof) - 1):
        for i in range(n):
            (A if (i // 4) % 2 else B).append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    fly = empty((2.0, -.55, 1.85))
    wick = grain("wicker", "#6A4220", "#B07A40", (9, 9, 9), .5, .4, .01, .4)
    basket = box(0, 0, -1.1, .2, .2, .17, wick, .03)
    parent(fly, obj("env1", V, A, cloth, smooth=True), obj("env2", V, B, navy, smooth=True), basket,
           *(rods("rope", [((x * .09, y * .09, -1.02), (x * .1, y * .1, -.7))], .006, mat("rope", "#C9B083", .7), 8) for x in (-1, 1) for y in (-1, 1)))
    brass, face, red, ink = mat("case", "#C2933F", .2, metal=1), mat("dial", "#F4F0E6", .5), mat("hand", "#C8261C", .35), mat("ink", "#17181C", .4)
    up, ck = (math.pi / 2, 0, 0), empty((-2.35, -.85, .56))
    ck.rotation_euler = (math.radians(-8), 0, math.radians(22))
    parent(ck, prim("torus", brass, major_radius=.47, minor_radius=.055, rotation=up, major_segments=96, minor_segments=24), prim("cylinder", brass, radius=.47, depth=.2, location=(0, .1, 0), rotation=up, vertices=96),
           prim("cylinder", face, radius=.46, depth=.02, location=(0, -.005, 0), rotation=up, vertices=96, smooth=False), prim("cylinder", brass, radius=.04, depth=.05, location=(0, -.05, 0), rotation=up),
           *(rods("foot", [((q * .2, .08, -.44), (q * .28, .08, -.55))], .035, brass, 16) for q in (-1, 1)))
    for i in range(32):
        a, r0 = TAU * i / 32, .34 if i % 4 == 0 else .385
        parent(ck, rods("mark", [((r0 * math.sin(a), -.018, r0 * math.cos(a)), (.42 * math.sin(a), -.018, .42 * math.cos(a)))], .011 if i % 4 == 0 else .006, ink, 8))
    for ch, a in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):
        o = text3d(ch, .15, .008, ink, 0)
        o.location = (.26 * math.sin(math.radians(a)), -.02, .26 * math.cos(math.radians(a)) - .052)
        o.parent = ck
    hand = rods("wind", [((0, -.034, -.2), (0, -.034, .33))], .014, red, 10)
    hand.parent = ck
    camera((0, -7.6, 2.5), (-.1, .1, 1.1), 46, 1.1, 8.0)

    def pose(t):
        fade(mix, t)
        fly.location = (2.0 + .08 * math.sin(TAU * t), -.55, 1.85 + .1 * math.cos(TAU * t))
        fly.rotation_euler.z = TAU * t / 8
        hand.rotation_euler.y = math.radians(-35 + 30 * math.sin(TAU * t) + 8 * math.sin(3 * TAU * t))
    return pose


def cable(name, pts, color, r=.028):
    """A soft cable through `pts`, with a metal plug and a rubber boot at both ends."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", r, 6, 24
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for q, v in zip(sp.points, pts):
        q.co = (*v, 1)
    sp.use_endpoint_u, sp.order_u = True, 4
    cu.materials.append(mat(name, color, .5, coat=.2))
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    boot, steel = mat(name + " boot", "#16171A", .5), mat(name + " plug", "#C9CCD2", .25, metal=1)
    for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        a, d = Vector(a), (Vector(b) - Vector(a)).normalized()
        rods("plug", [(a - d * .05, a + d * .04)], .042, steel, 24)
        rods("boot", [(a + d * .03, a + d * .22)], .06, boot, 24)
        rods("neck", [(a + d * .22, a + d * .32)], .04, boot, 24)
    return o


def knob(x, y, z, r, cap, mark):
    """A turning knob with a white line; turn it around Z."""
    k = lathe([(0, .075), (r * .85, .075), (r * .93, .066), (r, 0)], cap, 40)
    k.location = (x, y, z)
    box(0, r * .5, .077, .014, r * .6, .006, mark).parent = k
    return k


def midi_keys():
    """A 25-key MIDI keyboard with a light over every key. Returns the group, the keys and their lights by semitone, and the knobs."""
    g, w, d = empty(), 2.72, 1.0
    shell, panel, ivory, black = mat("shell", "#1B1C20", .42, coat=.2), mat("panel", "#0B0B0D", .3, coat=.6), mat("ivory", "#F3F0E8", .22, coat=.7), mat("ebony", "#0A0A0C", .25, coat=.8)
    cap, mark = mat("knob", "#2A2B30", .4), mat("mark", "#F6F2E8", .4, emit=.4)
    parent(g, slab(w, d, .15, .07, shell, .025), box(0, .325, .15, w, .33, .18, shell, .025), box(0, .345, .24, w - .12, .22, .012, panel, .004))
    keys, lights, step, left = {}, {}, .158, -1.03
    tone = [0, 2, 4, 5, 7, 9, 11]
    for i in range(15):
        n, x = 12 * (i // 7) + tone[i % 7], left + i * step
        keys[n] = box(x, -.15, .185, step - .009, .6, .085, ivory, .012)
        if i < 14 and i % 7 not in (2, 6):
            keys[n + 1] = box(x + step / 2, -.045, .245, .088, .385, .09, black, .014)
    for n, k in keys.items():
        m = mat(f"light{n}", "#FF7A1A", .3, emit=.15)
        lights[n] = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        parent(g, k, box(k.location.x, .2, .243, .07, .034, .014, m, .003))
    for y in (-.3, -.02):                                                         # pitch and modulation, on the left
        wheel = prim("cylinder", cap, radius=.12, depth=.07, location=(-1.225, y, .11), rotation=(0, math.pi / 2, 0), vertices=48)
        wheel.parent = g
    knobs = [knob(.1 + i * .16, .355, .245, .05, cap, mark) for i in range(7)]
    lcd = mat("lcd", "#FFB45A", .3, emit=2.2)
    parent(g, *knobs, box(-.62, .355, .247, .62, .15, .008, mat("lcd back", "#1A0D04", .1, coat=1), .004))
    for i in range(12):                                                           # a small level meter on the display
        parent(g, box(-.86 + i * .044, .355, .253, .026, .03 + .1 * abs(math.sin(i * 1.3 + .6)), .003, lcd))
    return g, keys, lights, knobs


def drum_machine():
    """Sixteen rubber pads lit from inside, a display and four knobs. Returns the group, the pads and their lights."""
    g = empty()
    shell, cap, mark = mat("dm shell", "#D9D4C8", .4, coat=.3), mat("dm knob", "#26272B", .4), mat("dm mark", "#F6F2E8", .4, emit=.4)
    parent(g, slab(1.3, 1.62, .2, .08, shell, .03), box(0, -.2, .2, 1.16, 1.12, .012, mat("dm bed", "#101114", .5), .004), box(-.27, .59, .2, .62, .26, .014, mat("dm glass", "#04140C", .1, coat=1), .004))
    pads, lights = [], []
    for i in range(16):
        c = ("#FF5A0A", "#FFE6C4", "#12B45A", "#E8261C")[i // 4]
        m = mat(f"pad{i}", c, .5, emit=.12)
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(v * .3 for v in rgb(c)[:3]), 1)      # dim at rest, so that a hit shows
        p = box(-.405 + .27 * (i % 4), -.605 + .27 * (i // 4), .235, .235, .235, .07, m, .025)
        pads.append(p)
        lights.append(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"])
    green = mat("dm lcd", "#5CFFA0", .3, emit=1.1)
    word = text3d("118 BPM", .135, .002, green, 0, "Poppins-SemiBold.ttf")
    word.rotation_euler, word.location = (0, 0, 0), (-.27, .545, .21)
    parent(g, *pads, word, *(knob(x, y, .2, .065, cap, mark) for x in (.22, .45) for y in (.51, .68)))
    return g, pads, lights


def backline():
    """A bedroom studio: a small MIDI keyboard and a drum machine, both wired to the laptop, play the two bars that loop on its screen."""
    m, mix = two_screens("backline", 1.35)
    studio()
    for o in bpy.data.objects:                                                    # seen from higher up, the lamps would mirror in the desk
        if o.type == "LIGHT":
            o.visible_glossy = False
    g = macbook10(m)
    g.location = (-.38, .95, 0)
    kb, keys, lights, _ = midi_keys()
    kb.location, kb.rotation_euler = (-.55, -1.05, .03), (math.radians(3), 0, math.radians(3))
    dm, pads, glow = drum_machine()
    dm.location, dm.rotation_euler = (1.98, -.7, .03), (math.radians(4), 0, math.radians(-9))
    bpy.context.view_layer.update()
    at = lambda o, *v: tuple(o.matrix_world @ Vector(v))
    side = 1.6                                                                    # half the width of the laptop; its ports are towards the back
    a, b = at(kb, -1.1, .5, .08), (-.38 - side, 1.51, .085)
    cable("midi keys", [a, (a[0] - .02, a[1] + .4, .08), (a[0] - .3, a[1] + .62, .03), (-2.75, -.3, .03), (-2.95, .5, .03), (-2.85, 1.4, .03), (b[0] - .5, b[1], .085), b], "#FF6A12")
    a, b = at(dm, .1, .81, .1), (-.38 + side, 1.51, .085)
    cable("midi drums", [a, (a[0] + .06, a[1] + .4, .1), (a[0] + .2, a[1] + .7, .03), (2.75, 1.0, .03), (2.5, 1.65, .03), (b[0] + .5, b[1], .085), b], "#12A050")
    home = {n: k.location.z for n, k in keys.items()}
    # eight beats: a chord for every two of them, a melody above, and the pattern of the drum machine in half beats
    chords, tune = ((0, 4, 7), (7, 11, 2), (9, 0, 4), (5, 9, 0)), (12, 16, 19, 16, 14, 19, 23, 19, 21, 16, 12, 16, 17, 21, 24, 21)
    drums = {0: (0, 7, 8), 5: (4, 12), 10: range(0, 16, 2), 11: (3, 11), 15: (0,), 7: (14, 15), 2: (6, 10)}
    camera((0, -7.9, 3.35), (0, 0, .98), 46, 2.2, 8.3)

    def pose(t):
        fade(mix, t)
        beat, half = 8 * t, 16 * t
        for n in keys:
            v = 0
            if n in chords[int(beat // 2) % 4]:
                u = beat % 2
                v = min(1, u / .15, max(0, (1.8 - u) / .15))
            if n == tune[int(half) % 16]:
                v = max(v, min(1, (half % 1) / .2 + .5, max(0, (1 - half % 1) / .2)))
            keys[n].location.z = home[n] - .035 * v
            lights[n].default_value = .15 + 9 * v
        for i, p in enumerate(pads):
            v = max((math.exp(-1.5 * ((half - h) % 16)) for h in drums.get(i, ())), default=0)
            p.location.z = .235 - .025 * v
            glow[i].default_value = .1 + 2.6 * v
    return pose


def default():
    """For a pinned project without a scene of its own: a code tag in three colours of resin."""
    studio()
    signs = []
    for i, (ch, c, x) in enumerate((("<", "#F2600C", -1.55), ("/", "#F1EDE2", 0), (">", "#0A9A50", 1.55))):
        o = text3d(ch, 2.6, .5, mat("tag" + c, c, .12, coat=1), .06)
        bpy.context.view_layer.update()
        hold = empty((x, 0, 1.45))
        o.location.z = -.9
        o.parent = hold
        signs.append(hold)
    camera((0, -7.6, 2.3), (0, 0, 1.25), 50, 1.1, 7.7)

    def pose(t):
        for i, h in enumerate(signs):
            h.rotation_euler.z = .55 * math.sin(TAU * (t - i * .12))
            h.location.z = 1.45 + .1 * math.sin(TAU * (t - i * .2))
    return pose


SCENES = {f.__name__: f for f in (periodictable, ultimatecraft, rackuponchainhilo, attendtrack, taskflow, frontlit, loci, mathforge, meridian, backline, default)}

if __name__ == "__main__":
    for key in [a for a in sys.argv[1:] if a in SCENES] or SCENES:
        n = LENGTH.get(key, FRAMES)
        reset(W, H, n, 128)
        render(key, n, SCENES[key](), float(next((a[2:] for a in sys.argv if a.startswith("t=")), .12)))
