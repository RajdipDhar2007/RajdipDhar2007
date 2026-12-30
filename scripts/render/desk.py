"""The place the project films are shot in: an oiled walnut desk in front of a dark brick wall with three light tubes, and the things standing on it.

One unit is ten centimetres. Reflections come from a photographed room (interior.exr, CC0, ships with Blender).
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403


def link(m, *pairs):
    for a, b in pairs:
        m.node_tree.links.new(a, b)


def grain(name, dark, light, scale, rough=.5, bump=.25, depth=.03, coat=0.0):
    """Wood, clay, paper: two colours mixed by stretched noise, with the same noise as relief."""
    m = mat(name, WHITE, rough, coat=coat)
    N = m.node_tree.nodes
    co, mp, no, ra, bu, info, off = (N.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise", "ValToRGB", "Bump", "ObjectInfo", "VectorMath"))
    mp.inputs["Scale"].default_value = scale
    off.operation = "MULTIPLY_ADD"
    off.inputs[1].default_value = (31, 17, 23)                       # no two planks from the same place in the tree
    for k, v in {"Scale": 1, "Detail": 10, "Roughness": .62, "Distortion": .5}.items():
        no.inputs[k].default_value = v
    e = ra.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = .32, .68, rgb(dark), rgb(light)
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = bump, depth
    b = N["Principled BSDF"]
    link(m, (co.outputs["Object"], mp.inputs[0]), (info.outputs["Random"], off.inputs[0]), (mp.outputs[0], off.inputs[2]), (off.outputs[0], no.inputs["Vector"]), (no.outputs[0], ra.inputs[0]),
         (ra.outputs[0], b.inputs["Base Color"]), (no.outputs[0], bu.inputs["Height"]), (bu.outputs[0], b.inputs["Normal"]))
    return m


def bricks():
    m = mat("bricks", WHITE, .82)
    N = m.node_tree.nodes
    co, sp, cb, br, no, bu, bu2 = (N.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "CombineXYZ", "TexBrick", "TexNoise", "Bump", "Bump"))
    for k, v in {"Color1": rgb("#7A4A3A"), "Color2": rgb("#35282A"), "Mortar": rgb("#6E675F"), "Scale": 1, "Brick Width": 1.75, "Row Height": .58, "Mortar Size": .05, "Mortar Smooth": .5}.items():
        br.inputs[k].default_value = v
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 4.5, 12
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value, bu.invert = 1, .16, True
    bu2.inputs["Strength"].default_value, bu2.inputs["Distance"].default_value = .9, .16
    warp, mul, tone = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeMix"), N.new("ShaderNodeValToRGB")      # crooked edges, sooty patches
    warp.operation, mul.data_type, mul.blend_type = "MULTIPLY_ADD", "RGBA", "MULTIPLY"
    warp.inputs[1].default_value, mul.inputs["Factor"].default_value = (.09, .09, 0), 1
    tone.color_ramp.elements[0].position, tone.color_ramp.elements[1].position = .3, .7
    tone.color_ramp.elements[0].color, tone.color_ramp.elements[1].color = (.28, .26, .27, 1), (1.25, 1.15, 1.1, 1)
    b = N["Principled BSDF"]
    link(m, (co.outputs["Object"], sp.inputs[0]), (sp.outputs[0], cb.inputs[0]), (sp.outputs[2], cb.inputs[1]), (no.outputs["Color"], warp.inputs[0]), (cb.outputs[0], warp.inputs[2]), (warp.outputs[0], br.inputs["Vector"]), (cb.outputs[0], no.inputs["Vector"]),
         (br.outputs["Color"], mul.inputs["A"]), (no.outputs[0], tone.inputs[0]), (tone.outputs[0], mul.inputs["B"]), (mul.outputs["Result"], b.inputs["Base Color"]), (no.outputs[0], bu2.inputs["Height"]), (br.outputs["Fac"], bu.inputs["Height"]), (bu2.outputs[0], bu.inputs["Normal"]), (bu.outputs[0], b.inputs["Normal"]))
    return m


def room(strength):
    """Light and reflections of a real room, from a photograph that comes with Blender."""
    w = world("#000000", strength)
    nt = w.node_tree
    env, co, mp = nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    env.image = bpy.data.images.load(str(Path(bpy.utils.system_resource("DATAFILES")) / "studiolights" / "world" / "interior.exr"))
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(245))
    for a, b in ((co.outputs["Generated"], mp.inputs[0]), (mp.outputs[0], env.inputs[0]), (env.outputs[0], nt.nodes["Background"].inputs[0])):
        nt.links.new(a, b)


def studio(table=True, tubes=2.72):
    s = bpy.context.scene
    s.cycles.max_bounces = s.cycles.transmission_bounces = 10
    room(.55)
    if table:
        walnut = grain("walnut", "#2C170C", "#7A4A2A", (.32, 4.4, 4.4), .34, .18, .02, .25)
        for i in range(8):
            box(0, -4.6 + i * 1.3, -.2, 26, 1.285, .4, walnut, .025)
    obj("wall", [(-30, 5.6, -8), (30, 5.6, -8), (30, 5.6, 14), (-30, 5.6, 14)], [(0, 1, 2, 3)], bricks())
    brass = mat("brass", "#C79A4A", .24, metal=1)
    for i, (x, c, e) in enumerate(((-2.95, "#FF5A00", 3.2), (0, "#FFF1DC", 2.6), (2.95, "#00A04A", 4.6))):
        rods("tube", [((x - 1.2, 5.25, tubes), (x + 1.2, 5.25, tubes))], .055, mat(f"tube{i}", c, .3, emit=e), 20)
        for q in (-1, 1):
            rods("cap", [((x + q * 1.2, 5.25, tubes), (x + q * 1.31, 5.25, tubes))], .075, brass, 20)
            rods("arm", [((x + q * 1.0, 5.25, tubes), (x + q * 1.0, 5.6, tubes))], .025, brass, 12)
        area((x, 5.0, tubes), (x, 5.6, tubes - .5), 2.3, 26, c, .2).visible_camera = False      # the wash of colour on the bricks
    area((-5, -3.4, 5), (0, 0, .8), 2.6, 330, "#FFC896").visible_glossy = False                  # a warm lamp on the left
    area((5, -.5, 3.4), (0, 0, .8), 2.2, 150, "#8CF0B8").visible_glossy = False                  # green spill from the right
    area((0, 3.4, 5.6), (0, 0, .6), 3.4, 210, "#FFE8CC")                                          # an edge of light from behind
    return brass


# ------------------------------------------------------------------ things
def show(root, m):
    """Give the screen inside a model the material `m`."""
    for o in root.children_recursive:
        if o.name.startswith("screen"):
            o.data.materials[0] = m


def macbook10(m):
    from macbook import macbook
    root, _ = macbook()
    show(root, m)
    root.scale = (10,) * 3
    return root


def rounded(w, h, r, n=12):
    v = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)):
        v += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), 0, cz + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return v


def phone(m, w=1.2, aspect=2.03, frame="#8E9198"):
    """A phone standing upright, facing -Y, centred on the origin: metal frame with buttons and antenna lines, glass, camera hole."""
    g, h = empty(), w * aspect
    metal, glass = mat("frame", frame, .26, metal=1), mat("glass", "#030304", .06, coat=1)
    body, pane = slab(w + .1, h + .1, .13, .2, metal, .034), slab(w + .062, h + .062, .012, .18, glass, .004)
    body.rotation_euler = pane.rotation_euler = (math.pi / 2, 0, 0)
    body.location, pane.location = (0, .065, 0), (0, -.063, 0)
    v = rounded(w, h, .155)
    s = obj("screen", v, [tuple(range(len(v)))], m, uv=[(x / w + .5, z / h + .5) for x, _, z in v])
    s.location.y = -.0765
    eye = prim("cylinder", glass, radius=.03, depth=.004, location=(0, -.0785, h / 2 - .085), rotation=(math.pi / 2, 0, 0))
    gap = mat("antenna", "#3A3C42", .5)
    kids = [body, pane, s, eye, box(w / 2 + .055, 0, h * .2, .02, .05, .32, metal, .008), box(w / 2 + .055, 0, h * .02, .02, .05, .18, metal, .008)]
    kids += [box(q * (w / 2 + .0495), 0, k * h * .4, .004, .128, .018, gap) for q in (-1, 1) for k in (-1, 1)]
    return parent(g, *kids)


def paper(path, name="print"):
    """A photograph on satin paper."""
    m = mat(name, WHITE, .32, coat=.35)
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(path))
    link(m, (t.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]))
    return m


def glassware(kind, liquid, x, y, s=1.0, fill=.45):
    """Laboratory glass with a coloured liquid: a conical flask or a beaker."""
    clear = mat("lab glass", "#F4FAF8", .0, trans=1, ior=1.47)
    juice = mat("liquid" + liquid, liquid, .0, trans=.9, ior=1.33, emit=.12)
    if kind == "flask":
        out = [(0, 0), (.50, 0), (.56, .04), (.56, .10), (.19, .98), (.17, 1.06), (.17, 1.38), (.22, 1.43)]
        inn = [(.19, 1.43), (.14, 1.38), (.14, 1.05), (.16, .97), (.525, .11), (.52, .06), (.48, .035), (0, .035)]
        r = lambda z: .525 - (z - .11) * (.365 / .86) if z > .11 else .525                       # noqa: E731
    else:
        out = [(0, 0), (.36, 0), (.40, .04), (.40, 1.0), (.44, 1.05)]
        inn = [(.41, 1.05), (.37, 1.0), (.37, .06), (.34, .035), (0, .035)]
        r = lambda z: .37                                                                       # noqa: E731
    top = 1.0 * fill
    body = lathe(out + inn, clear, 72)
    wet = lathe([(0, .034), (r(.1) - .03, .034), (r(.1) + .004, .09), (r(top) + .004, top), (0, top)], juice, 72)
    g = parent(empty((x, y, 0)), body, wet)
    g.scale = (s,) * 3
    return g


def chai(x, y, z=0):
    """The clay cup from the rooftop, with steam. Returns its pose function."""
    from rooftop import chai as cup
    before = set(bpy.data.objects)
    pose = cup(0, 0, 0)
    root = empty((x, y, z))
    for o in set(bpy.data.objects) - before - {root}:
        if o.parent is None:
            o.parent = root
    root.scale = (8,) * 3
    for n in bpy.data.materials["steam"].node_tree.nodes:                                      # ten times as deep, so a tenth as dense
        if n.type == "MATH" and not n.inputs[1].is_linked:
            n.inputs[1].default_value = 6
    return pose


def pencil(a, b, color):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    rods("pencil", [(a, b - d * .28)], .038, mat("pencil" + color, color, .3, coat=.6), 6)
    rods("ferrule", [(a - d * .1, a + d * .03)], .04, mat("ferrule", "#C9CDD4", .25, metal=1), 16)
    rods("rubber", [(a - d * .2, a - d * .1)], .036, mat("rubber", "#D8707A", .8), 16)
    for r1, r2, p, q, m in ((.036, .012, .28, .08, mat("cedar", "#D9A873", .7)), (.012, .001, .08, 0, mat("lead", "#1A1A1C", .4))):
        cone = lathe([(r1, 0), (r2, p - q)], m, 16)
        cone.location, cone.rotation_mode, cone.rotation_quaternion = b - d * p, "QUATERNION", d.to_track_quat("Z", "Y")


def keyboard(x, y, turn=0):
    """A compact mechanical keyboard, lit from under the keys in saffron, white and green."""
    g = empty((x, y, 0))
    case = slab(3.0, 1.06, .2, .09, mat("case", "#16171B", .38, metal=.6), .03)
    cap = [mat("pbt dark", "#25272D", .55), mat("pbt light", "#D9D6CC", .55), mat("pbt accent", "#F26A1B", .5)]
    glow = [mat("led" + c, c, emit=5) for c in ("#FF5A00", "#FFE9D0", "#00B050")]
    kids, u = [case], .19
    for r, row in enumerate(((1,) * 13 + (2,), (1.5,) + (1,) * 12 + (1.5,), (1.75,) + (1,) * 11 + (2.25,), (2.25,) + (1,) * 10 + (2.75,), (1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25))):
        k = -7.5 * u
        for i, n in enumerate(row):
            odd = i in (0, len(row) - 1) or r == 4 and n < 3
            c = slab(n * u - .022, u - .022, .12, .03, cap[2 if (r, i) in ((0, 0), (2, 12)) else 0 if odd else 1], .012, 4, "cap", .8)
            c.location = (k + n * u / 2, (2 - r) * u, .235)
            kids.append(c)
            k += n * u
    for i in range(3):
        kids.append(box((i - 1) * .94, 0, .203, .94, .84, .012, glow[i]))
    parent(g, *kids)
    g.rotation_euler = (math.radians(4), 0, math.radians(turn))
    return g


def mouse(x, y):
    m = prim("uv_sphere", mat("mouse", "#1B1C21", .42), radius=1, location=(x, y, .02), segments=64, ring_count=32)
    m.scale = (.27, .46, .2)
    ring = prim("torus", mat("wheel", "#FF6A10", .4, emit=.6), major_radius=.07, minor_radius=.03, location=(x, y + .24, .18), rotation=(0, math.pi / 2, 0))
    return m, ring


def polaroid(m, w=.98, h=1.16):
    """An instant print, its picture at the top of a white card; hangs from its upper edge (origin)."""
    card = box(0, 0, -h / 2, w, .012, h, mat("card", "#F3EFE6", .6), .004, 2)
    s = w - .13
    pic = screen_plane(s, s * 1.0, m, "photo")
    pic.location = (0, -.0075, -.065 - s / 2)
    return parent(empty(), card, pic)


def peg(m):
    """A wooden clothes peg."""
    return parent(empty(), box(-.034, 0, 0, .05, .07, .36, m, .012, 2), box(.034, 0, 0, .05, .07, .36, m, .012, 2),
                  prim("torus", mat("spring", "#B8BCC4", .25, metal=1), major_radius=.045, minor_radius=.012, location=(0, -.03, .02), rotation=(math.pi / 2, 0, 0)))
