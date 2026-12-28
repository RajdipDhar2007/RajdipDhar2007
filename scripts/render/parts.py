"""The other films: section titles, keycaps, Project World, arcade, contact buttons and footer.

    python scripts/render/parts.py titles|keys|world|arcade|contact|footer [--lit] [--test] [--only=name]

--lit renders the studio scenes in daylight.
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
from devices import LIT, TAG, stage  # noqa: E402

ICONS = json.loads((ROOT / "scripts" / "icons.json").read_text(encoding="utf-8"))
ORANGE, IVORY, LEAF = "#FF6E00", "#F4F2EC", "#0A8A48"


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
SCRIPT = next((f for f in (Path("C:/Windows/Fonts/ITCEDSCR.TTF"), FONTS / "KaushanScript-Regular.ttf") if f.exists()))       # the copperplate hand is a system font, not kept here


def leaf_gold(name):
    """Polished gold that a pen front writes and later wipes away; returns the material and its two moving edges."""
    m = mat(name, "#FFC44E", .27, metal=1, coat=.25)
    nt = m.node_tree
    N, L, b = nt.nodes, nt.links, nt.nodes["Principled BSDF"]

    def math_(op, a, c):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, c)):
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                L.new(v, n.inputs[k])
        return n.outputs[0]
    geo, split, noise, bump = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump")
    L.new(geo.outputs["Position"], split.inputs[0])
    hammer = N.new("ShaderNodeTexNoise")                                        # beaten by hand: the light breaks up on it
    hammer.inputs["Scale"].default_value, hammer.inputs["Detail"].default_value = 3.2, 0
    L.new(geo.outputs["Position"], hammer.inputs["Vector"])
    L.new(hammer.outputs[0], bump.inputs["Height"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .22, .05
    L.new(bump.outputs[0], b.inputs["Normal"])
    noise.inputs["Scale"].default_value = 16
    L.new(geo.outputs["Position"], noise.inputs["Vector"])
    x = math_("ADD", split.outputs[0], math_("MULTIPLY", noise.outputs[0], .5))
    write, wipe = N.new("ShaderNodeValue"), N.new("ShaderNodeValue")
    ahead, behind = math_("SUBTRACT", write.outputs[0], x), math_("SUBTRACT", x, wipe.outputs[0])
    there = math_("MINIMUM", ahead, behind)
    L.new(math_("GREATER_THAN", there, 0), b.inputs["Alpha"])
    heat = math_("MAXIMUM", math_("SUBTRACT", 1, math_("MULTIPLY", there, 3.2)), 0)                   # still molten at the edge
    L.new(math_("MULTIPLY", math_("POWER", heat, 2), 5), b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = rgb("#FF9A2A")
    return m, write.outputs[0], wipe.outputs[0]


def cast(s, width, m, swell=.024, thick=.075):
    """Lettering as if poured: strokes a little heavier than the font's and round on top. Returns the object, centred, and points on it."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    k = 230                                                                     # grid points per unit
    size = 400
    for _ in range(3):
        f = ImageFont.truetype(str(SCRIPT), size)
        l, t, r_, b = f.getbbox(s)
        size = round(size * width * k / (r_ - l))
    pad = 20
    im = Image.new("L", (r_ - l + 2 * pad, b - t + 2 * pad))
    ImageDraw.Draw(im).text((pad - l, pad - t), s, font=f, fill=255)
    a = np.asarray(im) > 127
    d = gaussian_filter(distance_transform_edt(a) - distance_transform_edt(~a), 1.1).astype(np.float32) / k + swell           # depth inside the swollen outline
    gy, gx = np.gradient(d * k)
    yy, xx = np.mgrid[0:d.shape[0], 0:d.shape[1]].astype(np.float32)
    out = d < 0                                                                 # points just outside slide onto the outline
    xx, yy = np.where(out, xx - d * k * gx, xx), np.where(out, yy - d * k * gy, yy)
    q = np.clip(d / .062, 0, 1)
    high = gaussian_filter(thick * np.sqrt(1 - (1 - q) ** 2), 1.6)
    cell = (d[:-1, :-1] > 0) | (d[1:, :-1] > 0) | (d[:-1, 1:] > 0) | (d[1:, 1:] > 0)
    idx = np.arange(d.size).reshape(d.shape)
    quads = np.stack([idx[1:, :-1][cell], idx[1:, 1:][cell], idx[:-1, 1:][cell], idx[:-1, :-1][cell]], 1)
    used, inv = np.unique(quads, return_inverse=True)
    base = pad + f.getmetrics()[0] - t                                          # the line the letters stand on
    v = np.stack([(xx.ravel()[used] - d.shape[1] / 2) / k, -high.ravel()[used], (base - yy.ravel()[used]) / k], 1)
    o = obj(s, v.tolist(), inv.reshape(-1, 4).tolist(), m, smooth=True)
    return o, v[high.ravel()[used] > thick * .5]


def footer():
    """A thank-you in gold calligraphy, written by a spark between three silk ribbons in the colours of the flag."""
    n = 84
    reset(1280, 480, n, 56, transparent=True)             # the sky behind it is added by encode.py
    world("#C8D4E8", .22)
    area((0, -9, 3), (0, 0, 0), 6, 330)
    area((-6, -4, 5), (0, 0, 0), 3, 800, "#FFE6D0")
    area((6, -4, 4), (0, 0, 0), 3, 700, "#E8FFF2")
    area((0, 3, 5), (0, 0, 0), 5, 500)
    glint = area((0, -7, 1.5), (0, 0, 0), .7, 260, "#FFF2D0", 5)          # a tall lamp that travels along the words
    nx, ny, bands = 260, 14, []
    for b, c in enumerate(("#FF6E00", "#FFFFFF", "#0A8A48")):
        m = mat(f"silk{b}", c, .36, sheen=.5)
        m.node_tree.nodes["Principled BSDF"].inputs["Anisotropic"].default_value = .6
        f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        bands.append(obj(f"silk{b}", [(0, 0, 0)] * ((nx + 1) * (ny + 1)), f, m, smooth=True))

    def points(b, t):
        """The ribbons run together at both ends of the page and open in the middle to let the words through."""
        out, z0, wide = [], (1.66, -.36, -1.86)[b], (.74, .18, .70)[b]
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / ny - .5
                x = (u - .5) * 14
                side = min(1, max(0, (abs(x) - 2.6) / 4))
                side = side * side * (3 - 2 * side)
                a = TAU * (1.5 * u - t)
                twist = (.55 + .5 * side) * math.sin(a + b * .9) + .3 * math.sin(TAU * (3 * u - t) + b * 2)
                z = z0 * (1 - .34 * side) + (.07 + .16 * side) * math.sin(a + b * .5) * (1 if b != 1 else .5 + side)
                y = 1.1 + .3 * math.sin(TAU * (2.3 * u - t) + b * 1.7) + .05 * math.sin(TAU * (6 * u + v * .8 - 2 * t) + b)
                w = wide + (.62 - wide) * side
                out += [x, y + v * w * math.sin(twist), z + v * w * math.cos(twist)]
        return out

    # the words
    rnd, lines = random.Random(5), []
    for s, width, z in (("Thank you for visiting", 7.5, .28), ("Please follow me and leave a star", 6.5, -1.08)):
        m, write, wipe = leaf_gold(s)
        o, body = cast(s, width, m, (.024, .016)[len(lines)])
        o.location.z = z
        spots = [(x, y, h + z) for x, y, h in body.tolist()]
        lines.append((write, wipe, -width / 2, width / 2, [rnd.choice(spots) for _ in range(300)]))
    star_gold = mat("star", "#FFB936", .2, metal=1, emit=.12)
    ring = [((.25 if i % 2 == 0 else .105) * math.sin(TAU * i / 10), (.25 if i % 2 == 0 else .105) * math.cos(TAU * i / 10)) for i in range(10)]
    stars = []
    for x in (-3.72, 3.72):
        v = [(0, -.075, 0), (0, .075, 0)] + [(a, 0, c) for a, c in ring]                     # cut like a jewel
        o = obj("star", v, [(0, 2 + (i + 1) % 10, 2 + i) for i in range(10)] + [(1, 2 + i, 2 + (i + 1) % 10) for i in range(10)], star_gold)
        o.location = (x, -.1, -.94)
        stars.append(o)

    # gold dust: it flies off the pen while a word is written, and carries the word away at the end
    grains = []
    for k, (_, _, lo, hi, spots) in enumerate(lines):
        for q, (x, y, z) in enumerate(spots):
            u = (x - lo + .4) / (hi - lo + .8)
            born = (TIMES[k][0] + (TIMES[k][1] - TIMES[k][0]) * u) if q % 3 == 0 else (TIMES[k][2] + (TIMES[k][3] - TIMES[k][2]) * u)
            grains.append((x, y, z, born, rnd.uniform(.07, .17), rnd.uniform(.2, .9) * (1 if q % 3 else .5), rnd.uniform(-.25, .55), rnd.uniform(.010, .030), rnd.random()))
    octa = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    sides = ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))
    dust = obj("dust", [(0, 0, 0)] * (6 * len(grains)), [tuple(6 * g + c for c in f) for g in range(len(grains)) for f in sides], mat("dust", "#FFC457", .25, metal=1, emit=3))
    # the pen: a white-hot point, the light it throws on the metal, and the glow around it
    halo = mat("halo", "#000000", 1, emit=2.6)
    nt = halo.node_tree
    co_, map_, ball, power = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexGradient"), nt.nodes.new("ShaderNodeMath")
    ball.gradient_type, power.operation, power.inputs[1].default_value, map_.inputs["Scale"].default_value = "SPHERICAL", "POWER", 2.6, (2.2, 2.2, 2.2)
    nt.links.new(co_.outputs["Object"], map_.inputs[0])
    nt.links.new(map_.outputs[0], ball.inputs[0])
    nt.links.new(ball.outputs[1], power.inputs[0])
    nt.links.new(power.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"])
    nt.nodes["Principled BSDF"].inputs["Emission Color"].default_value = rgb("#FFB347")
    pens = []
    for k in range(2):
        pen = prim("uv_sphere", mat(f"pen{k}", "#FFF0C8", emit=30), radius=.026)
        li = bpy.data.lights.new("pen", "POINT")
        li.energy, li.color, li.shadow_soft_size = 14, rgb("#FFB060")[:3], .1
        lamp = bpy.data.objects.new("pen", li)
        bpy.context.collection.objects.link(lamp)
        lamp.location = (0, -.25, 0)
        disc = screen_plane(1, 1, halo)
        parent(pen, lamp, disc)
        pens.append((pen, lamp, disc))
    camera((0, -10, .1), (0, 0, -.05), 38, 1.1, 10)

    def pose(t):
        for b, o in enumerate(bands):
            o.data.vertices.foreach_set("co", points(b, t))
            o.data.update()
        for k, (write, wipe, lo, hi, _) in enumerate(lines):
            a, c, d, e = TIMES[k]
            # the clock of the words starts empty, a quarter of a loop before the film does
            q = (t + START) % 1
            on, off = min(1, max(0, (q - a) / (c - a))), min(1, max(0, (q - d) / (e - d)))
            write.default_value, wipe.default_value = lo - .2 + (hi - lo + 1) * on, lo - .2 + (hi - lo + 1) * off
            pens[k][0].location = (lo - .2 + (hi - lo + .4) * on, -.3, (.52, -1.05)[k] + .17 * math.sin(on * 46))
            for part in pens[k]:
                part.hide_render = not 0 < on < 1
        co = []
        q = (t + START) % 1
        for x, y, z, born, life, dx, dz, r, h in grains:
            age = ((q - born) % 1) / life
            if age < 1:
                r *= 1 - age ** 2
                r *= .55 + .45 * math.sin(TAU * (h + age * 3))                               # it glitters as it turns
                x, y, z = x + dx * age + .06 * math.sin(TAU * (h + age)), y - .3 * age * h, z + dz * age - .35 * age * age
            else:
                r, y = 0, 90                                                             # resting grains wait behind everything
            for a, c, e in octa:
                co += [x + a * r, y + c * r, z + e * r]
        dust.data.vertices.foreach_set("co", co)
        dust.data.update()
        for i, o in enumerate(stars):
            o.rotation_euler = (0, .12 * math.sin(TAU * t), (1 if i else -1) * TAU * t)
        glint.location.x = -9 + 18 * ((t * 2) % 1)
        aim(glint, (glint.location.x * .7, 0, -.2))
    render("footer", n, pose, .05)


# when each line is written (from, to) and blown away (from, to), in parts of the loop; the film opens with the words complete
TIMES, START = ((.02, .22, .86, .97), (.17, .36, .88, .99)), .40


JOBS = {"titles": titles, "keys": keys, "world": world_scene, "arcade": arcade, "contact": contact, "footer": footer}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    only = {a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")}
    for job in names or JOBS:
        JOBS[job](only) if job in ("titles", "keys", "contact") and only else JOBS[job]()
