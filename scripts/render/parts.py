"""The other films: desk, section titles, keycaps, Project World, arcade, contact buttons and footer.

    python scripts/render/parts.py desk|titles|keys|world|arcade|contact|footer [--lit] [--test] [--only=name]

--lit renders the studio scenes in daylight; desk takes the times of day as --only=noon.
"""
from __future__ import annotations
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F403
from devices import LIT, TAG, laptop, two_screens, stage, fade  # noqa: E402

ICONS = json.loads((ROOT / "scripts" / "icons.json").read_text(encoding="utf-8"))
ORANGE, IVORY, LEAF = "#FF6E00", "#F4F2EC", "#0A8A48"


# ------------------------------------------------------------------ desk
def leaf_mesh(m, l, w):
    n, v = 8, []
    for i in range(n + 1):
        u = i / n
        k = w * math.sin(math.pi * u ** .8) * .5 + .002
        z = .5 * l * u - .55 * l * u * u
        v += [(-k, l * u, z + .15 * k), (0, l * u, z), (k, l * u, z + .15 * k)]
    f = [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(n) for j in (0, 1)]
    return obj("leaf", v, f, m, smooth=True)


def marigold(m, r=.16):
    g, rnd = empty(), random.Random(2)
    for ring in range(5):
        k = 9 + ring * 5
        for i in range(k):
            p = prim("uv_sphere", m, radius=1, segments=10, ring_count=6)
            a, e = TAU * (i + rnd.random() * .5) / k, math.radians(80 - ring * 19)
            p.scale = (r * .3, r * .2, r * .045)
            p.location = (r * .8 * math.cos(a) * math.cos(e), r * .8 * math.sin(a) * math.cos(e), r * .7 * math.sin(e))
            p.rotation_euler = (0, math.radians(90) - e + .95, a + rnd.uniform(-.25, .25))
            p.parent = g
    return g


LIGHT = ("sunrise", "day", "noon", "afternoon")
# window light, its power, light of the room, its strength, power of the lamps
ROOM = {"sunrise": ("#FFB08A", 420, "#C98F98", .55, .75), "day": ("#D4EAFF", 700, "#BFD4EA", .85, .55), "noon": ("#FFFFFF", 950, "#D6E6F2", 1.05, .5), "afternoon": ("#FFCB78", 760, "#D8B98C", .8, .6),
        "evening": ("#FF8A4A", 300, "#6A4A6E", .42, 1.0), "night": ("#7C98F0", 90, "#2A3355", .35, 1.0), "midnight": ("#4A62C8", 40, "#141A36", .25, .62)}


def desk(part="evening"):
    """The desk in Kolkata, with the river outside: the ASCII portrait on the monitor, chai in a clay cup, marigolds and a table flag."""
    n = 48
    reset(1280, 560, n, 40)
    wood = mat("wood", "#6B3A1E", .32, coat=.5)
    nt = wood.node_tree
    co, mp, no, ra = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (.35, 7, 1)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 1.6, 8, .6
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .35, .68
    ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = rgb("#3A1B0C"), rgb("#8A5230")
    for a, b in ((co.outputs["Object"], mp.inputs[0]), (mp.outputs[0], no.inputs["Vector"]), (no.outputs[0], ra.inputs[0]), (ra.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])):
        nt.links.new(a, b)
    box(0, 1.2, -.1, 16, 6.4, .2, wood, .03)
    wall = mat("wall", "#454E68" if part not in LIGHT else "#A9B8CC", .85)
    obj("wall", [(-14, 4.6, -3), (14, 4.6, -3), (14, 4.6, 9), (-14, 4.6, 9)], [(0, 1, 2, 3)], wall)
    # light bars on the right, a window over the river on the left: the same sky as in the header
    for z, c, e in ((3.55, "#FF5A00", 1.6), (3.3, "#FFFFFF", 2.2), (3.05, "#008A3E", 2.8)):
        box(5.0, 4.5, z - .3, 4.4, .06, .07, mat(f"bar{c}", c, emit=e * (1 if part not in LIGHT else .45)), .02)
    view = image_mat("view", WORK / f"hero-{part}" / "000.png", 1.35, rough=.6, coat=0)
    pane = screen_plane(3.7, 2.15, view)
    for lp in pane.data.uv_layers[0].data:                       # the bridge and the sky; the lettering stays outside
        lp.uv = [.03 + .56 * lp.uv[0], .42 + .58 * lp.uv[1]]
    pane.location = (-4.75, 4.52, 3.0)
    frame = mat("frame", "#EDE6DA", .4, coat=.3)
    for x, z, w, h in ((-4.75, 4.12, 4.0, .16), (-4.75, 1.88, 4.2, .2), (-6.65, 3.0, .16, 2.3), (-2.85, 3.0, .16, 2.3), (-4.75, 3.0, .08, 2.2), (-4.75, 3.35, 3.8, .07)):
        box(x, 4.45, z, w, .16, h, frame, .02)
    sky_col, sky_pow, room_col, room_pow, lamp_pow = ROOM[part]
    wo = world(room_col, room_pow)
    _ = wo
    area((-4.7, 4.2, 3.1), (-1.2, .4, .3), 2.6, sky_pow, sky_col).visible_glossy = False
    # the monitor with the portrait and beside it a screen of code
    dark, alu = mat("mon", "#0B0D12", .25, coat=1), mat("alu", "#A9AEB9", .28, metal=1)
    sm = image_mat("portrait", WORK / "portrait" / "000.png", 1.25, movie=n)
    img = next(x for x in sm.node_tree.nodes if x.type == "TEX_IMAGE").image
    asp = img.size[0] / img.size[1]
    body = slab(2.72, 2.84, .1, .08, dark, .02)
    body.rotation_euler, body.location = (math.pi / 2, 0, 0), (0, .1, 1.98)
    s = screen_plane(2.58, 2.58 / asp, sm)
    for lp in s.data.uv_layers[0].data:                          # leave out the rounded corners of the drawing
        lp.uv = [.035 + .915 * lp.uv[0], .05 + .915 * lp.uv[1]]
    s.location = (0, -.004, 1.98)
    mon = parent(empty((-.2, 1.7, 0)), body, s, box(0, .16, .5, .3, .06, 1.0, alu, .02), slab(1.3, .8, .04, .2, alu, .015))
    m2, mix = two_screens("task", 2.4)
    lap = laptop(m2)
    lap.location, lap.rotation_euler, lap.scale = (2.85, .75, 0), (0, 0, math.radians(-24)), (.92,) * 3
    # clay cup of chai with steam
    clay = mat("clay", "#A8552B", .8)
    cup = lathe([(0, 0), (.2, 0), (.22, .02), (.3, .5), (.33, .56), (.3, .58), (.27, .5), (.2, .08), (0, .06)], clay, 48)
    tea = lathe([(0, .47), (.262, .47)], mat("tea", "#B8713A", .08, coat=1), 48)
    parent(empty((-2.05, -.5, 0)), cup, tea)
    steam = bpy.data.materials.new("steam")
    steam.use_nodes = True
    st = steam.node_tree
    st.nodes.clear()
    out, vol, geo, nz, rp, mul = (st.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeVolumePrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeMath"))
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Distortion"].default_value = 3.2, 3, 1.1
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .52, .72
    mul.operation = "MULTIPLY"
    grad = st.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    move = st.nodes.new("ShaderNodeMapping")
    for a, b in ((geo.outputs["Object"], move.inputs[0]), (move.outputs[0], nz.inputs["Vector"]), (nz.outputs[0], rp.inputs[0]), (geo.outputs["Object"], grad.inputs[0]), (rp.outputs[0], mul.inputs[0]), (grad.outputs[1], mul.inputs[1])):
        st.links.new(a, b)
    amp = st.nodes.new("ShaderNodeMath")
    amp.operation = "MULTIPLY"
    amp.inputs[1].default_value = 9
    st.links.new(mul.outputs[0], amp.inputs[0])
    st.links.new(amp.outputs[0], vol.inputs["Density"])
    st.links.new(vol.outputs[0], out.inputs["Volume"])
    puff = prim("uv_sphere", steam, radius=1, location=(-2.05, -.5, 1.02), segments=24, ring_count=12)
    puff.scale = (.24, .24, .52)
    # marigolds, a small brass lamp's worth of colour, and a plant
    mg = [mat("gold", "#FF8A00", .7, sheen=.4), mat("saff", "#FF4F00", .7, sheen=.4)]
    for i, (x, y, r) in enumerate(((-2.75, -.62, .2), (-3.05, -.3, .17), (-2.95, -.85, .15))):
        f = marigold(mg[i % 2], r)
        f.location = (x, y, r * .5)
    pot = lathe([(0, 0), (.3, 0), (.42, .55), (.45, .6), (.4, .6), (.36, .5), (0, .5)], mat("pot", IVORY, .3, coat=.6), 48)
    plant, gm, rnd = empty((-4.35, 1.4, 0)), mat("leafy", "#1E7A34", .4, coat=.3), random.Random(5)
    pot.parent = plant
    leaves = []
    for i in range(26):
        lf = leaf_mesh(gm, rnd.uniform(.7, 1.25), rnd.uniform(.16, .3))
        lf.location = (0, 0, .5)
        lf.rotation_euler = (rnd.uniform(.35, 1.25), 0, i * 2.4)
        lf.parent = plant
        leaves.append((lf, lf.rotation_euler.x, rnd.random()))
    # table flag
    pole = rods("mast", [((-2.55, 1.35, 0), (-2.55, 1.35, 2.75))], .022, mat("brass", "#D9A441", .2, metal=1), 16)
    lathe([(0, 0), (.26, 0), (.26, .05), (.08, .1), (0, .1)], mat("brass2", "#D9A441", .2, metal=1)).location = (-2.55, 1.35, 0)
    flag = Flag(.78, 60, 32, 1.2)
    flag.o.location = (-2.53, 1.35, 2.32)
    flag.o.scale = (-1, 1, 1)
    area((-5, -3, 4.5), (-1, .8, .8), 2.2, 330 * lamp_pow, "#FFB070")
    area((5, -2.5, 4), (1.5, .8, .8), 2, 240 * lamp_pow, "#8FE8B4")
    k = area((0, -4, 6), (0, 1, .5), 3, 260 * lamp_pow)
    k.visible_glossy = False
    cam = camera((0, -8.2, 2.7), (.1, .9, 1.62), 34, 4.5, 9.3)

    def pose(t):
        fade(mix, t)
        nz.inputs["W"].default_value = .35 * math.sin(TAU * t)
        move.inputs["Location"].default_value = (0, .15 * math.cos(TAU * t), -.5 * math.sin(TAU * t))
        flag.pose(t)
        for lf, a, p in leaves:
            lf.rotation_euler.x = a + .03 * math.sin(TAU * (t + p))
        cam.location = (.8 * math.sin(TAU * t), -8.2 + .25 * math.cos(TAU * t), 2.7)
        aim(cam, (.1, .9, 1.62))
    render("desk-" + part, n, pose, .1)


# ------------------------------------------------------------------ titles
TITLES = {"work": "PROJECTS", "toolbox": "TOOLS", "stats": "ON GITHUB", "play": "PLAY", "connect": "GET IN TOUCH"}


def titles(only=None):
    """Lettering that rolls over like a wave; white in the middle on dark pages, navy on light ones."""
    n = 30
    for slug, label in TITLES.items():
        for mode in ("dark", "light"):
            if only and f"{slug}-{mode}" not in only:
                continue
            s = reset(1280, 150, n, 32, transparent=True)
            tricolour_rig(1.15 if mode == "dark" else 1.6)
            cols = (ORANGE, IVORY if mode == "dark" else "#1A2AA8", "#0A9A50")
            ms = [mat(f"t{i}", c, .2, metal=.1, coat=1) for i, c in enumerate(cols)]
            chars = [c for c in label if c != " "]
            objs, x, k = [], 0.0, 0
            for ch in label:
                if ch == " ":
                    x += .42
                    continue
                o = text3d(ch, 1.0, .3, ms[min(2, k * 3 // len(chars))], .03, align="LEFT")
                bpy.context.view_layer.update()
                hold = empty((x + o.dimensions.x / 2, 0, .36))
                o.location = (-o.dimensions.x / 2, 0, -.36)
                o.parent = hold
                objs.append(hold)
                x += o.dimensions.x + .085
                k += 1
            # a rail with three beads running to the right edge
            width = 1280 / 150 * 1.18
            x0, x1 = x + .3, width - .28
            steel = mat("rail", "#C8CCD6", .2, metal=1)
            rods("rail", [((x0, 0, .36), (x1, 0, .36))], .022, steel, 16)
            beads = [prim("uv_sphere", ms[i], radius=.12, location=(0, 0, .36), segments=48, ring_count=24) for i in range(3)]
            for e in (x0, x1):
                prim("uv_sphere", steel, radius=.06, location=(e, 0, .36))
            c = camera((width / 2 - .1, -12, 1.5), (width / 2 - .1, 0, .37), 50)
            c.data.type, c.data.ortho_scale = "ORTHO", width
            for li in [o for o in bpy.data.objects if o.type == "LIGHT"]:
                li.location.x += width * .42

            def pose(t, objs=objs, beads=beads, x0=x0, x1=x1):
                for i, h in enumerate(objs):
                    q = (t * 1.5 - i / len(objs) * .5) % 1.5            # one roll per loop, letter after letter
                    q = min(1, max(0, q / .5))
                    e = q * q * (3 - 2 * q)
                    h.rotation_euler = (0, 0, TAU * e)
                    h.location.z = .36 + .1 * math.sin(math.pi * e)
                for i, b in enumerate(beads):
                    u = .5 - .5 * math.cos(TAU * (t + i / 3))
                    b.location.x = x0 + .2 + (x1 - x0 - .4) * u
            render(f"title-{slug}-{mode}", n, pose, .12)
            _ = s


# ------------------------------------------------------------------ keys
def keys(only=None):
    """Eighteen lacquered keycaps, one image each so every key can be its own link."""
    from poster.work import GLYPH, ROWS
    n = 24
    for r, (_, row) in enumerate(ROWS):
        for i, (key, name) in enumerate(row):
            slug = f"key-{r}{i}"
            if only and slug not in only:
                continue
            reset(240, 208, n, 40, transparent=True)
            tricolour_rig(.5)
            col = (ORANGE, IVORY, LEAF)[r]
            cap_m, ink = mat("cap", col, .22, coat=1), mat("ink", "#0B1A8C" if r < 2 else "#FFFFFF", .25, coat=.6, emit=.12)
            cap = slab(1.7, 1.7, .72, .3, cap_m, .1, taper=.8)
            plate = slab(2.02, 2.02, .2, .32, mat("base", "#20242E", .35, metal=.7), .05)
            glow = slab(1.84, 1.84, .06, .3, mat("glow", col, emit=1.4), .02)
            glow.location.z = .2
            if key in GLYPH:
                icon = strokes(GLYPH[key], 1.05, ink)
            else:
                icon = svg_icon(ICONS[key]["path"], 1.08, .07, ink, .003)
            icon.location = (0, 0, .73)
            top = parent(empty(), cap, icon)
            g = parent(empty(), top, plate, glow)
            cam = camera((0, -5.0, 6.6), (0, 0, .36), 50)
            cam.data.lens = 88

            def pose(t, g=g, top=top, i=i, r=r):
                q = (t + i / 6 + r / 9) % 1
                press = math.exp(-((q - .25) / .055) ** 2) + .55 * math.exp(-((q - .42) / .045) ** 2)
                top.location.z = .3 - .24 * press
                g.rotation_euler = (.1 * math.sin(TAU * q), 0, math.radians(24) + .38 * math.sin(TAU * q))
            render(slug, n, pose, .8)


def strokes(d, size, m):
    """The three hand-drawn topic glyphs (M, L, H, V, Z only) as rounded rods lying in XY."""
    import re
    pairs, dots, cur, start = [], [], (0, 0), (0, 0)
    for cmd, args in re.findall(r"([MLHVZ])([^MLHVZ]*)", d):
        v = [float(q) for q in args.split()]
        if cmd == "M":
            cur = start = tuple(v)
            continue
        nxt = {"L": lambda: tuple(v), "H": lambda: (v[0], cur[1]), "V": lambda: (cur[0], v[0]), "Z": lambda: start}[cmd]()
        pairs.append((cur, nxt))
        cur = nxt
    k, r = size / 20, .042
    at = lambda p: ((p[0] - 12) * k, (12 - p[1]) * k, .03)  # noqa: E731
    root = empty()
    parent(root, rods("strokes", [(at(a), at(b)) for a, b in pairs], r, m, 16))
    for p in {q for pr in pairs for q in pr}:
        parent(root, prim("uv_sphere", m, radius=r * 1.0, location=at(p), segments=20, ring_count=10))
    return root


# ------------------------------------------------------------------ project world
def world_scene():
    """A gas giant in saffron, white and green with a ring of rock; projects circle it on small islands."""
    n = 72
    reset(1280, 540, n, 40)
    w = world("#02030A", 1)
    nt = w.node_tree
    co, vo, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeValToRGB")
    vo.inputs["Scale"].default_value = 90
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = 0, (3, 3, 3, 1)
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = .07, rgb("#04060F")
    for a, b in ((co.outputs["Generated"], vo.inputs["Vector"]), (vo.outputs["Distance"], rp.inputs[0]), (rp.outputs[0], nt.nodes["Background"].inputs[0])):
        nt.links.new(a, b)
    pm = mat("giant", WHITE, .75)
    nt = pm.node_tree
    N, L = nt.nodes, nt.links
    co, mp, no, sep, add, rp = (N.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (1.1, 1.1, 5)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 1.5, 9, .9
    L.new(co.outputs["Object"], mp.inputs[0])
    L.new(mp.outputs[0], no.inputs["Vector"])
    L.new(co.outputs["Object"], sep.inputs[0])
    m1, m2 = N.new("ShaderNodeMath"), N.new("ShaderNodeMath")
    m1.operation, m2.operation = "MULTIPLY_ADD", "MULTIPLY_ADD"
    m1.inputs[1].default_value, m1.inputs[2].default_value = .5 / 1.55, .5 - .11
    m2.inputs[1].default_value = .22
    L.new(sep.outputs[2], m1.inputs[0])
    L.new(no.outputs[0], m2.inputs[0])
    L.new(m1.outputs[0], m2.inputs[2])
    cr = rp.color_ramp
    for i, (at, c) in enumerate(((0, "#023A20"), (1, "#C23A00"), (.12, "#0A8A48"), (.2, "#04562E"), (.29, "#2FB573"), (.37, "#E9EFE6"), (.45, "#FFFFFF"), (.5, "#CFD3DA"), (.56, "#FFF6EA"), (.64, "#FFB47A"), (.71, "#FF671F"), (.79, "#D94A08"), (.87, "#FF8A3C"))):
        e = cr.elements[i] if i < 2 else cr.elements.new(at)
        e.position, e.color = at, rgb(c)
    L.new(m2.outputs[0], rp.inputs[0])
    L.new(rp.outputs[0], N["Principled BSDF"].inputs["Base Color"])
    _ = add
    giant = prim("uv_sphere", pm, radius=1.55, location=(0, 0, 0), segments=128, ring_count=64)
    system = empty((2.35, 1.2, 0))
    system.rotation_euler = (math.radians(9), math.radians(-13), 0)
    giant.parent = system
    # ring: a few thousand rocks in one mesh
    rnd = random.Random(9)
    rock = mat("rock", "#C9B79E", .8)
    v, f = [], []
    for _i in range(5200):
        a, r, s = rnd.random() * TAU, rnd.choice((rnd.uniform(2.05, 2.45), rnd.uniform(2.52, 2.8))), rnd.uniform(.008, .026)
        c, b = (r * math.cos(a), r * math.sin(a), rnd.gauss(0, .012)), len(v)
        v += [(c[0] + dx * s * rnd.uniform(.6, 1.3), c[1] + dy * s * rnd.uniform(.6, 1.3), c[2] + dz * s) for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        f += [(b + i, b + (i + 1) % 4, b + 4) for i in range(4)] + [(b + (i + 1) % 4, b + i, b + 5) for i in range(4)]
    ring = obj("ring", v, f, rock)
    ring.parent = system

    grass, dirt = mat("grass", "#3FA034", .9), mat("dirt", "#5A3A22", .95)

    def island():
        g = empty()
        rr = random.Random(rnd.random())
        prof = [(0, -.62), (.12, -.5), (.26, -.3), (.42, -.12), (.5, 0)]
        rockm = lathe(prof, dirt, 14)
        for q in rockm.data.vertices:
            q.co *= rr.uniform(.88, 1.12)
        rockm.data.shade_flat()
        top = lathe([(.52, -.03), (.53, .02), (.48, .06), (0, .07)], grass, 28)
        return parent(g, rockm, top)

    def item(kind):
        g = island()
        if kind == "craft":
            for x, y, z, c in ((-.15, 0, 0, "#7A4E2C"), (.06, 0, 0, "#8A8D92"), (.06, .2, 0, "#7A4E2C"), (-.15, .2, 0, "#7A4E2C"), (-.15, .2, 1, "#55B03A"), (.06, .2, 1, "#55B03A"), (-.15, .2, 2, "#55B03A")):
                parent(g, box(x, y, .17 + z * .2, .2, .2, .2, mat("b", c, .8), .006))
        elif kind == "atom":
            for i in range(8):
                parent(g, prim("uv_sphere", mat("n", (ORANGE, IVORY)[i % 2], .2, coat=1), radius=.085, location=(.1 * math.cos(i * 2.4), .1 * math.sin(i * 2.4), .45 + .1 * (i / 4 - 1))))
            for a in (0, 1.05, 2.1):
                parent(g, prim("torus", mat("w", "#7CF0B0", .2, emit=1.5), major_radius=.34, minor_radius=.009, location=(0, 0, .45), rotation=(1.2, 0, a)))
        elif kind == "balls":
            for x, y, z, c in ((-.17, 0, 0, ORANGE), (.17, 0, 0, "#0A8A48"), (0, .28, 0, "#1238B8"), (0, .1, .27, IVORY)):
                parent(g, prim("uv_sphere", mat("b", c, .06, coat=1), radius=.17, location=(x, y, .24 + z), segments=48, ring_count=24))
        elif kind == "phone":
            p = slab(.4, .8, .06, .07, mat("f", "#15181F", .2, metal=.8), .012)
            p.rotation_euler, p.location = (math.pi / 2, 0, 0), (0, .03, .5)
            sc = screen_plane(.36, .74, image_mat("sc", SHOTS / "attend-1.jpg", 2))
            sc.location = (0, -.034, .5)
            parent(g, p, sc)
        else:
            for i, c in enumerate((LEAF, IVORY, ORANGE)):
                q = slab(.62, .46, .05, .06, mat("q", c, .25, coat=1), .012)
                q.location, q.rotation_euler = (0, 0, .14 + i * .16), (0, 0, i * .25)
                parent(g, q)
        return g
    isles = [item(k) for k in ("craft", "atom", "balls", "phone", "stack")]
    lettering = [text3d("PROJECT", .98, .24, mat("l1", ORANGE, .2, coat=1), .02, align="LEFT", spacing=1.05), text3d("WORLD", .98, .24, mat("l2", "#0A9A50", .2, coat=1), .02, align="LEFT", spacing=1.05)]
    for o, z in zip(lettering, (.42, -.5)):
        o.location = (-4.75, -.4, z)
    sub = text3d("Every repository, one 3D galaxy", .235, .01, mat("l3", IVORY, .3, emit=.7), 0, "Poppins-Medium.ttf", "LEFT", 1.04)
    sub.location = (-4.72, -.4, -.9)
    pill = slab(1.95, .52, .14, .26, mat("pill", IVORY, .2, coat=1, emit=.12), .05)
    pill.rotation_euler, pill.location = (math.pi / 2, 0, 0), (-3.75, -.33, -1.42)
    lab = text3d("Fly around", .24, .01, mat("l4", "#0B1A8C", .3), 0, "Poppins-SemiBold.ttf", spacing=1.04)
    lab.location = (-3.75, -.5, -1.5)
    launch = parent(empty(), pill, lab)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle = 2.7, .02
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (math.radians(58), 0, math.radians(38))
    area((-4, -7, 3), (-2, 0, 0), 4, 420, "#FFE0C8")
    area((6, 4, 3), (2.3, 1, 0), 2, 500, "#49E89A")
    cam = camera((0, -11.2, 1.7), (0, 0, -.05), 40)

    def pose(t):
        giant.rotation_euler.z = TAU * t
        ring.rotation_euler.z = TAU * t
        for i, g in enumerate(isles):
            a = TAU * (t + i / len(isles))
            x, y = 3.0 * math.cos(a), 2.6 * math.sin(a)
            g.location = (2.35 + .72 * x, 1.0 + y, -.38 - .28 * y / 2.6 * -1.6 + .08 * math.sin(2 * a) + .25 * math.cos(a) - .25)
            g.scale = (.95,) * 3
            g.rotation_euler = (.08 * math.sin(a), 0, .6 * math.sin(a))
        for i, o in enumerate(lettering):
            o.rotation_euler.z = math.radians(5 * math.sin(TAU * (t - .1 * i)) + 6)
        launch.location.y = -.06 * math.sin(2 * TAU * t)
        cam.location = (.7 * math.sin(TAU * t), -11.2, 1.7 + .25 * math.cos(TAU * t))
        aim(cam, (0, 0, -.05))
    render("world", n, pose, .06)


# ------------------------------------------------------------------ arcade
def arcade():
    """An arcade cabinet running Bug Hunter; the picture on its screen was recorded from the real game."""
    n = 60
    reset(1280, 540, n, 40)
    stage(screens=True)
    side = [(-.75, 0), (.55, 0), (.55, 3.3), (-.35, 3.3), (-.45, 2.85), (-.05, 2.72), (.1, 1.62), (-.72, 1.38), (-.72, 1.22), (-.55, 1.1)]       # y, z outline
    paint, black = mat("side", ORANGE, .22, coat=1), mat("black", "#0C0E13", .35, coat=.4)
    g = empty((-2.35, .9, 0))
    for s in (-1, 1):
        k = len(side)
        v = [(s * .82 + q, y, z) for q in (-.045, .045) for y, z in side]
        f = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
        o = obj("side", v, f, paint)
        o.data.validate()
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        parent(g, bevel(o, .02))
        edge = rods("trim", [((s * .87, y, z), (s * .87, y2, z2)) for (y, z), (y2, z2) in zip(side[2:], side[3:])], .014, mat("neon", "#0AC45E", emit=1.8), 10)
        parent(g, edge)
    parent(g, box(0, .1, .6, 1.58, 1.1, 1.2, black), box(0, .35, 2.3, 1.58, .4, 2.0, black), box(0, -.33, 1.33, 1.58, .78, .1, black, .02))
    tilt = math.atan2(.15, 1.1)
    scr = screen_plane(1.34, 1.12, image_mat("game", WORK / "game" / "000.png", 1.7, movie=n))
    for lp in scr.data.uv_layers[0].data:                                                    # the middle of the upright picture fills the wide screen
        lp.uv[1] = .24 + .627 * lp.uv[1]
    scr.rotation_euler, scr.location = (-tilt, 0, 0), (0, .0, 2.17)
    bez = box(0, .035, 2.17, 1.56, .04, 1.18, mat("bez", "#08090D", .15, coat=1))
    bez.rotation_euler = (-tilt, 0, 0)
    marq = box(0, -.33, 3.07, 1.55, .1, .42, mat("marq", "#FFF4E2", .3, emit=1.1), .02)
    title = text3d("BUG HUNTER", .2, .03, mat("mt", "#0B1A8C", .3), .004)
    title.location = (0, -.39, 3.0)
    stick = parent(empty((-.42, -.42, 1.38)), rods("stick", [((0, 0, 0), (0, 0, .24))], .022, mat("steel", "#D0D4DC", .15, metal=1), 16), prim("uv_sphere", mat("knob", "#E01818", .1, coat=1), radius=.085, location=(0, 0, .28), segments=40, ring_count=20))
    buttons = []
    for i, c in enumerate((ORANGE, IVORY, LEAF, "#1238B8")):
        b = prim("cylinder", mat("btn" + c, c, .15, coat=1, emit=.4), radius=.075, depth=.07, location=(.1 + (i % 2) * .24 + (i // 2) * .06, -.34 - (i // 2) * .2, 1.4), vertices=40)
        bevel(b, .015)
        buttons.append(b)
    parent(g, scr, bez, marq, title, stick, *buttons)
    # the bugs, out of the screen: glitch neon as in the game, torn into magenta and cyan, with stray pixels around them
    neon = {"mag": "#FF1FC8", "cyan": "#10D8FF", "vio": "#4A12E8"}
    legm, eye = mat("legs", "#1A1030", .3, coat=.6), mat("eye", "#FFFFFF", emit=2.2)
    ghost = {k: mat("ghost" + k, neon[k], .6, emit=.35, alpha=.2) for k in ("mag", "cyan")}
    pixel = {k: mat("pixel" + k, neon[k], .4, emit=1.0) for k in ("mag", "cyan")}

    def bug(tone):
        shell, trim = mat("shell" + tone, neon[tone], .16, metal=.25, coat=1, emit=.05), pixel["cyan" if tone != "cyan" else "mag"]
        limbs = [rods("leg", [((s * .2, y, 0), (s * .42, y * 1.3, .1)), ((s * .42, y * 1.3, .1), (s * .52, y * 1.6, -.14))], .018, trim, 10) for s in (-1, 1) for y in (-.2, .02, .24)]
        limbs += [rods("ant", [((s * .06, -.44, .12), (s * .16, -.62, .28))], .01, trim, 8) for s in (-1, 1)]
        body, head = prim("uv_sphere", shell, radius=.3, segments=48, ring_count=24), prim("uv_sphere", shell, radius=.17, location=(0, -.32, .02), segments=40, ring_count=20)
        body.scale = (.85, 1.1, .62)
        whole = parent(empty(), body, head, box(0, .02, .185, .012, .5, .03, legm), *limbs, *[prim("uv_sphere", eye, radius=.042, location=(s * .09, -.45, .07)) for s in (-1, 1)])
        torn = []
        for k in ("mag", "cyan"):
            b, h = prim("uv_sphere", ghost[k], radius=.3, segments=40, ring_count=20), prim("uv_sphere", ghost[k], radius=.17, location=(0, -.32, .02), segments=32, ring_count=16)
            b.scale = (.85, 1.1, .62)
            torn.append(parent(empty(), b, h))
        dots = [box(0, 0, 0, 1, 1, 1, pixel[("mag", "cyan")[i % 2]]) for i in range(9)]
        return parent(empty(), whole, *torn, *dots), whole, torn, dots
    bugs = [bug(t) for t in ("mag", "cyan", "vio")]

    def tear(i, t):
        """The pattern changes twelve times in the loop; two of those are violent."""
        _, whole, torn, dots = bugs[i]
        beat = int(t * 12 + i * 1.7) % 12
        r, wild = random.Random(beat * 31 + i), beat in (2, 7)
        whole.location = (r.uniform(-.09, .09) if wild else 0, 0, 0)
        for k, o in zip((-1, 1), torn):
            o.location = (k * (.17 if wild else .07), .02, -.03 * k)
        for d in dots:
            a, q, z = r.uniform(0, TAU), r.uniform(.4, .68), r.uniform(.025, .06)
            d.location, d.scale = (q * math.cos(a), q * math.sin(a), r.uniform(-.1, .3)), (z * 2.2, z, z)
    words = [text3d("BUG", 1.15, .26, mat("w1", ORANGE, .2, coat=1), .022, align="LEFT", spacing=1.05), text3d("HUNTER", 1.15, .26, mat("w2", "#0B1A8C" if LIT else IVORY, .2, coat=1), .022, align="LEFT", spacing=1.05)]
    for o, z in zip(words, (2.12, 1.16)):
        o.location = (-.55, .5, z)
    pill = slab(2.1, .54, .14, .27, mat("pill", "#0A9A50", .2, coat=1, emit=.25), .05)
    pill.rotation_euler, pill.location = (math.pi / 2, 0, 0), (.55, .5, .6)
    lab = text3d("Play it now", .26, .01, mat("lab", "#FFFFFF", .3, emit=.7), 0, "Poppins-SemiBold.ttf", spacing=1.04)
    lab.location = (.55, .33, .52)
    go = parent(empty(), pill, lab)
    cam = camera((0, -9.4, 2.2), (0, .3, 1.66), 42, 6, 9.4)

    def pose(t):
        g.rotation_euler.z = math.radians(20 + 5 * math.sin(TAU * t))
        stick.rotation_euler = (.12 * math.cos(2 * TAU * t), .3 * math.sin(2 * TAU * t), 0)
        for i, b in enumerate(buttons):
            b.location.z = 1.4 - .025 * max(0, math.sin(TAU * (4 * t + i / 4)))
        for i, (q, p) in enumerate(zip([b[0] for b in bugs], ((2.35, .1, 2.62), (3.75, .9, 1.75), (3.2, -.6, .55)))):
            a = TAU * (t + i / 3)
            q.location = (p[0] + .22 * math.sin(a), p[1], p[2] + .13 * math.sin(2 * a))
            q.rotation_euler = (math.radians(38), .22 * math.sin(a), .5 * math.cos(a) + (i - 1) * .3)
            tear(i, t)
        go.location.y = -.06 * math.sin(2 * TAU * t)
        cam.location.x = .6 * math.sin(TAU * t)
        aim(cam, (0, .3, 1.66))
    render("arcade" + TAG, n, pose, .1)


# ------------------------------------------------------------------ contact
def contact(only=None):
    """Three links as solid signs: an envelope, the LinkedIn tile and the GitHub mark, each turning over its name."""
    n = 40
    for slug, label, sub, col in (("email", "Email", "rajdipdharofficial@gmail.com", ORANGE), ("linkedin", "LinkedIn", "rajdip-dhar", "#1238B8"), ("github", "GitHub", "RajdipDhar2007", LEAF)):
        if only and f"contact-{slug}" not in only:
            continue
        reset(560, 340, n, 36)
        stage(screens=True, low=False)
        g = empty((0, .2, 1.95))
        m, white = mat("sign", col, .18, coat=1), mat("white", IVORY, .2, coat=1, emit=.1)
        if slug == "email":
            b = slab(1.9, 1.3, .26, .14, white, .05)
            b.rotation_euler, b.location = (math.pi / 2, 0, 0), (0, .13, 0)
            parent(g, b)
            for y in (-.14, .14):
                parent(g, rods("flap", [((-.84, y, .54), (0, y, -.1)), ((0, y, -.1), (.84, y, .54)), ((-.84, y, -.54), (-.32, y, .12)), ((.84, y, -.54), (.32, y, .12))], .045, m, 16), prim("uv_sphere", m, radius=.17, location=(0, y, -.1), segments=40, ring_count=20))
        else:
            b = slab(1.6, 1.6, .26, .34, m, .06)
            b.rotation_euler, b.location = (math.pi / 2, 0, 0), (0, .13, 0)
            parent(g, b)
            for s in (-1, 1):
                ic = svg_icon(ICONS[slug]["path"], 1.02, .1, white, .012)
                ic.rotation_euler, ic.location = (math.pi / 2, 0, 0 if s < 0 else math.pi), (0, s * .15, 0)
                parent(g, ic)
        t1 = text3d(label, .56, .08, mat("t1", "#0B1A8C" if LIT else IVORY, .2, coat=1, emit=0 if LIT else .45), .008, spacing=1.04)
        t1.location = (0, -.6, .48)
        t2 = text3d(sub, .265, .01, mat("t2", "#0B1550" if LIT else "#E6EAF4", .3, emit=0 if LIT else .7), 0, "Poppins-SemiBold.ttf" if LIT else "Poppins-Medium.ttf", spacing=1.03)
        t2.location = (0, -.6, .12)
        camera((0, -7.4, 1.7), (0, 0, 1.3), 50)

        def pose(t, g=g):
            g.rotation_euler.z = math.radians(38) * math.sin(TAU * t)
            g.location.z = 1.95 + .07 * math.sin(2 * TAU * t)
        render(f"contact-{slug}{TAG}", n, pose, .06)


# ------------------------------------------------------------------ footer
def footer():
    """Three silk ribbons in the colours of the flag, blowing across the page."""
    n = 60
    reset(1280, 260, n, 40, transparent=True)             # the sky behind it is added by encode.py
    world("#C8D4E8", .25)
    area((0, -9, 3), (0, 0, 0), 6, 260)
    area((-6, -4, 5), (0, 0, 0), 3, 900, "#FFE6D0")
    area((6, -4, 4), (0, 0, 0), 3, 800, "#E8FFF2")
    area((0, 3, 5), (0, 0, 0), 5, 600)
    nx, ny, bands = 260, 14, []
    for b, c in enumerate(("#FF6E00", "#FFFFFF", "#0A8A48")):
        m = mat(f"silk{b}", c, .32, sheen=.5)
        m.node_tree.nodes["Principled BSDF"].inputs["Anisotropic"].default_value = .6
        f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        bands.append(obj(f"silk{b}", [(0, 0, 0)] * ((nx + 1) * (ny + 1)), f, m, smooth=True))

    def points(b, t):
        out, z0 = [], (.62, 0, -.62)[b]
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / ny - .5
                x = (u - .5) * 12.5
                a = TAU * (1.6 * u - t)
                twist = .75 * math.sin(a + b * .9) + .35 * math.sin(TAU * (3 * u - 2 * t) + b * 2)
                z = z0 + .24 * math.sin(a + b * .35) + .07 * math.sin(TAU * (3.4 * u - 2 * t) + b)
                y = .3 * math.sin(TAU * (2.3 * u - t) + b * 1.7) + .06 * math.sin(TAU * (7 * u + v * .8 - 3 * t) + b)
                out += [x, y + v * .66 * math.sin(twist), z + v * .66 * math.cos(twist)]
        return out
    camera((0, -10, .2), (0, 0, 0), 38)

    def pose(t):
        for b, o in enumerate(bands):
            o.data.vertices.foreach_set("co", points(b, t))
            o.data.update()
    render("footer", n, pose, .1)


JOBS = {"desk": desk, "titles": titles, "keys": keys, "world": world_scene, "arcade": arcade, "contact": contact, "footer": footer}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    only = {a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")}
    for job in names or JOBS:
        if job == "desk":
            for part in [p for p in ROOM if not only or p in only]:
                desk(part)
            continue
        JOBS[job](only) if job in ("titles", "keys", "contact") and only else JOBS[job]()
