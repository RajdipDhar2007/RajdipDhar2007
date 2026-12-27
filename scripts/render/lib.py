"""Shared Blender helpers for the ray-traced images on the profile (Cycles, run through the `bpy` package)."""
from __future__ import annotations
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "preview" / "render"            # frames; ignored by git
FONTS = ROOT / "scripts" / "fonts"
SHOTS = ROOT / "assets" / "source" / "shots"
TAU = math.tau

# the colours of the Indian flag, as sRGB hex
SAFFRON, WHITE, GREEN, NAVY = "#FF671F", "#FFFFFF", "#046A38", "#06038D"


def rgb(hexa: str, a: float = 1.0):
    """sRGB hex to the linear values Blender wants."""
    v = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v], a)


def reset(w: int, h: int, frames: int, samples: int = 64, transparent: bool = False, view: str = "Standard", look: str = "Medium High Contrast"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "NONE"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if kind == "NONE" or any(d.type == kind for d in prefs.devices):
                break
        except TypeError:
            continue
    for d in prefs.devices:
        d.use = d.type == prefs.compute_device_type
    s.cycles.device = "CPU" if prefs.compute_device_type == "NONE" else "GPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, .05
    s.cycles.volume_max_steps, s.cycles.volume_step_rate = 64, 4
    s.cycles.use_denoising = True
    try:
        s.cycles.denoiser = "OPTIX" if prefs.compute_device_type == "OPTIX" else "OPENIMAGEDENOISE"
    except TypeError:
        pass
    s.cycles.max_bounces = 6
    s.cycles.sample_clamp_indirect = 6
    s.cycles.seed = 7                          # the same noise in every frame, so the film does not flicker
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.film_transparent = transparent
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    s.frame_start, s.frame_end = 0, frames - 1
    s.view_settings.view_transform = view               # the plain view keeps saffron saffron; AgX suits the sunset
    s.view_settings.look = look
    return s


# ------------------------------------------------------------------ materials
def mat(name: str, color=WHITE, rough=.35, metal=0.0, coat=0.0, emit=0.0, trans=0.0, sheen=0.0, ior=1.45, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    col = rgb(color) if isinstance(color, str) else color
    for key, v in {"Base Color": col, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .04, "Transmission Weight": trans,
                   "Sheen Weight": sheen, "IOR": ior, "Emission Color": col, "Emission Strength": emit, "Alpha": alpha}.items():
        b.inputs[key].default_value = v
    return m


def image_mat(name: str, path, emit=1.0, rough=.12, coat=1.0, movie: int = 0):
    """A lit screen showing an image (or a numbered sequence of `movie` frames)."""
    m = mat(name, "#000000", rough, coat=coat)
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(path))
    if movie:
        t.image.source = "SEQUENCE"
        t.image_user.frame_duration, t.image_user.frame_start, t.image_user.frame_offset = movie, 0, -1
        t.image_user.use_cyclic = t.image_user.use_auto_refresh = True
    t.extension = "EXTEND"
    b = nt.nodes["Principled BSDF"]
    nt.links.new(t.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emit
    return m


# ------------------------------------------------------------------ geometry
def obj(name, verts, faces, m=None, smooth=False, uv=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if uv:
        layer = me.uv_layers.new()
        for loop in me.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if m:
        me.materials.append(m)
    return o


def bevel(o, width, seg=4, angle=.6):
    b = o.modifiers.new("bevel", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = width, seg, "ANGLE", angle
    o.data.shade_smooth()
    return o


def box(x, y, z, sx, sy, sz, m=None, bev=0.0, seg=4, name="box"):
    """Box centred on x, y, z."""
    a, b, c = sx / 2, sy / 2, sz / 2
    v = [(i * a, j * b, k * c) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    o = obj(name, v, f, m)
    o.location = (x, y, z)
    return bevel(o, bev, seg) if bev else o


def slab(w, d, h, r, m=None, bev=.02, n=10, name="slab", taper=1.0):
    """Rounded-rectangle plate lying in XY, resting on z = 0; the top can be narrower than the base."""
    ring = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (r - w / 2, d / 2 - r, 90), (r - w / 2, r - d / 2, 180), (w / 2 - r, r - d / 2, 270)):
        ring += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    k = len(ring)
    v = [(x, y, 0) for x, y in ring] + [(x * taper, y * taper, h) for x, y in ring]
    f = [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    return bevel(obj(name, v, f, m), bev, 4, .7)


def screen_plane(w, h, m, name="screen"):
    """Upright picture in XZ facing -Y, centred on the origin."""
    return obj(name, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], m, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def prim(kind, m=None, smooth=True, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**kw)
    o = bpy.context.object
    if m:
        o.data.materials.append(m)
    if smooth:
        o.data.shade_smooth()
    return o


def rods(name, pairs, radius, m, sides=4):
    """Straight beams between pairs of points, all in one mesh."""
    v, f = [], []
    for item in pairs:
        a, b = Vector(item[0]), Vector(item[1])
        r = item[2] if len(item) > 2 else radius
        q = (b - a).to_track_quat("Z", "Y")
        base = len(v)
        for p in (a, b):
            v += [tuple(p + q @ Vector((r * math.cos(TAU * (i + .5) / sides), r * math.sin(TAU * (i + .5) / sides), 0))) for i in range(sides)]
        f += [(base + i, base + (i + 1) % sides, base + sides + (i + 1) % sides, base + sides + i) for i in range(sides)]
        f += [tuple(base + i for i in reversed(range(sides))), tuple(base + sides + i for i in range(sides))]
    return obj(name, v, f, m, smooth=sides > 6)


def lathe(profile, m, n=48, name="lathe"):
    """Spin (radius, z) points around Z."""
    k = len(profile)
    v = [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z) for i in range(n) for r, z in profile]
    f = [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)]
    return obj(name, v, f, m, smooth=True)


def text3d(s, size, depth, m, bev=.02, font="Poppins-ExtraBold.ttf", align="CENTER", spacing=1.0):
    """Upright extruded lettering facing -Y; returns the object."""
    cu = bpy.data.curves.new(s, "FONT")
    cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = s, size, depth / 2, bev, 4
    cu.align_x, cu.space_character, cu.resolution_u = align, spacing, 16
    path = str(FONTS / font)
    cu.font = next((f for f in bpy.data.fonts if f.filepath == path), None) or bpy.data.fonts.load(path)
    cu.materials.append(m)
    o = bpy.data.objects.new(s, cu)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def svg_icon(d: str, size, depth, m, bev=.01, box24=24):
    """A 24 x 24 icon path as a solid lying in XY, centred on the origin."""
    tmp = WORK / f"icon-{os.getpid()}.svg"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {box24} {box24}" width="{box24}" height="{box24}"><path d="{d}"/></svg>', encoding="utf-8")
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(tmp))
    tmp.unlink()
    new = [o for o in bpy.data.objects if o not in before]
    pts = [o.matrix_world @ Vector(c) for o in new for c in o.bound_box]
    lo, hi = [min(p[i] for p in pts) for i in (0, 1)], [max(p[i] for p in pts) for i in (0, 1)]
    k = size / max(hi[0] - lo[0], hi[1] - lo[1])
    root = empty()
    for o in new:
        o.data.dimensions, o.data.fill_mode = "2D", "BOTH"
        o.data.extrude, o.data.bevel_depth, o.data.bevel_resolution = depth / 2 / k, bev / k, 2
        o.data.materials.clear()
        o.data.materials.append(m)
        o.location = (-(lo[0] + hi[0]) / 2 * k, -(lo[1] + hi[1]) / 2 * k, 0)
        o.scale = (k, k, k)
        o.parent = root
    return root


def empty(loc=(0, 0, 0)):
    o = bpy.data.objects.new("group", None)
    o.location = loc
    bpy.context.collection.objects.link(o)
    return o


def parent(root, *kids):
    for k in kids:
        k.parent = root
    return root


# ------------------------------------------------------------------ light and camera
def area(loc, target, size, power, color=WHITE, size_y=None):
    li = bpy.data.lights.new("area", "AREA")
    li.energy, li.size, li.color = power, size, rgb(color)[:3]
    if size_y:
        li.shape, li.size_y = "RECTANGLE", size_y
    o = bpy.data.objects.new("area", li)
    bpy.context.collection.objects.link(o)
    o.location = loc
    aim(o, target)
    return o


def aim(o, target):
    o.rotation_euler = (Vector(target) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=50, fstop=0.0, focus=None):
    c = bpy.data.cameras.new("cam")
    c.lens, c.clip_end = lens, 5000
    o = bpy.data.objects.new("cam", c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    aim(o, target)
    if fstop:
        c.dof.use_dof, c.dof.aperture_fstop, c.dof.focus_distance = True, fstop, focus or (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o


def world(color="#0A0F1E", strength=1.0):
    w = bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = rgb(color), strength
    return w


def tricolour_rig(k=1.0):
    """Studio light in the colours of the flag: saffron from the left, green from the right, a white softbox above."""
    world("#8890A8", .25 * k)
    area((-5, -2.5, 3), (0, 0, .5), 3, 420 * k, "#FF7A2B")
    area((5, -2.5, 3), (0, 0, .5), 3, 380 * k, "#2BD07A")
    area((0, -3, 6), (0, 0, 0), 4, 420 * k)
    area((0, 5, 4), (0, 0, .6), 4, 300 * k)


# az, elev, radius: the sun or moon in degrees; stops: sky colour from the horizon up; clouds: their colour from the horizon up; cover: how much of the
# sky they fill; disc and glow: colour and strength; stars: brightness; key: sunlight from behind the viewer; fill: the two softboxes; lamps: lights of the city
SKIES = {
    "sunrise": dict(az=8, elev=4.6, radius=1.6, stops=("#FFD9A0", "#FFB38A", "#F79AA0", "#B79AD0", "#6F8CCB", "#4A6FB8"), clouds=("#FFE6B8", "#FFC0A0", "#FF9FA6", "#E0A8CC", "#B0A8DC"), cover=.8,
                    disc=("#FFE09A", 14), glow=("#FFB060", 1.3), stars=0, key=("#FFD8C0", 1.2), fill=.9, lamps=.5, strength=.95, water="#0A2A38"),
    "day": dict(az=-26, elev=24, radius=1.2, stops=("#D6EAF6", "#A9D4F0", "#74B4E6", "#3F8AD4", "#2468BC", "#174E9C"), clouds=("#FFFFFF",) * 5, cover=.95,
                disc=("#FFFFFF", 10), glow=("#FFF6DC", .5), stars=0, key=("#FFF4E0", 3.0), fill=.35, lamps=0, strength=1.0, water="#0B3A4C"),
    "noon": dict(az=2, elev=12.2, radius=1.1, stops=("#EAF6FA", "#BFE4F4", "#7CCBEE", "#35A4E0", "#127CC8", "#0A5AA6"), clouds=("#FFFFFF",) * 5, cover=.55,
                 disc=("#FFFFFF", 26), glow=("#FFFCE8", 1.0), stars=0, key=("#FFFFFF", 4.2), fill=.35, lamps=0, strength=1.05, water="#0A4A58"),
    "afternoon": dict(az=-9, elev=9.5, radius=1.5, stops=("#FFE9BC", "#FFD890", "#F2C98C", "#A9BDC2", "#6C9CC4", "#3F74AE"), clouds=("#FFF4D8", "#FFE8B8", "#FFDFA8", "#FFF0D8", "#E8E8F0"), cover=.85,
                      disc=("#FFF0B8", 18), glow=("#FFC860", 1.3), stars=0, key=("#FFDFA0", 2.4), fill=.6, lamps=0, strength=.95, water="#15363A"),
    "evening": dict(az=-1.5, elev=7.2, radius=1.9, stops=("#FF9A3C", "#FF7A35", "#D9566A", "#6A4A92", "#24306E", "#0B1440"), clouds=("#FFC070", "#FF8A4A", "#E06A80", "#8A6AA8", "#5A5A9A"), cover=.8,
                    disc=("#FFC25A", 14), glow=("#FF8A30", 1.1), stars=0, key=None, fill=1, lamps=1, strength=.8, water="#04171C"),
    "night": dict(az=-3, elev=9.2, radius=1.5, stops=("#3A4C86", "#26376F", "#182657", "#101B45", "#0B1336", "#070C26"), clouds=("#5A6A9C", "#46568C", "#34437A", "#2A3768", "#202C58"), cover=.6,
                  disc=("#FFF6E0", 2.4), glow=("#8FA8E8", .34), stars=1.0, key=("#9DB4FF", 1.0), fill=.75, lamps=1.3, strength=.8, water="#030C18"),
    "midnight": dict(az=9, elev=10.4, radius=.9, stops=("#151C3C", "#0E1430", "#090E24", "#060A1A", "#040712", "#02040C"), clouds=("#1E2850", "#1A2348", "#161E40", "#121A38", "#0E1430"), cover=.45,
                     disc=("#DCE6FF", 2.2), glow=("#4A62B8", .22), stars=2.6, key=("#7088E0", .55), fill=.5, lamps=1.6, strength=.8, water="#01060E"),
}


def paint_sky(az, elev, radius, stops, clouds, cover, disc, glow, stars, strength, **_):
    """A gradient from the horizon up, streaks of cloud, stars, and the sun or the moon."""
    disc_col, disc_power = disc
    glow_col, glow_power = glow
    nt = world("#000000").node_tree
    N, L = nt.nodes, nt.links

    def node(kind, *inputs, **attrs):
        n = N.new(kind)
        for k, v in attrs.items():
            setattr(n, k, v)
        for i, v in enumerate(inputs):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def ramp(fac, stops):
        n = N.new("ShaderNodeValToRGB")
        for i, (at, col) in enumerate(stops):
            e = n.color_ramp.elements[i] if i < 2 else n.color_ramp.elements.new(at)
            e.position, e.color = at, rgb(col)
        L.new(fac, n.inputs[0])
        return n.outputs[0]

    def math_(op, a, b):
        return node("ShaderNodeMath", a, b, operation=op)

    co = N.new("ShaderNodeTexCoord").outputs["Generated"]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(co, sep.inputs[0])
    x, y, z = sep.outputs
    base = ramp(z, [(0, stops[0]), (1, stops[5]), (.05, stops[1]), (.13, stops[2]), (.24, stops[3]), (.5, stops[4])])
    up = math_("MAXIMUM", z, .015)
    flat = N.new("ShaderNodeCombineXYZ")                      # project the dome on a flat ceiling, so clouds shrink to the horizon
    L.new(math_("DIVIDE", x, math_("ADD", up, .08)), flat.inputs[0])
    L.new(math_("DIVIDE", y, math_("ADD", up, .08)), flat.inputs[1])
    stretch = node("ShaderNodeVectorMath", flat.outputs[0], (.45, 1.15, 1), operation="MULTIPLY")
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = .9, 9, .6
    L.new(stretch, noise.inputs["Vector"])
    mask = ramp(noise.outputs[0], [(.46, "#000000"), (.72, "#FFFFFF")])
    lit = ramp(z, [(0, clouds[0]), (1, clouds[4]), (.12, clouds[1]), (.26, clouds[2]), (.45, clouds[3])])
    sky = N.new("ShaderNodeMix")
    sky.data_type = "RGBA"
    L.new(math_("MULTIPLY", mask, cover), sky.inputs["Factor"])
    L.new(base, sky.inputs["A"])
    L.new(lit, sky.inputs["B"])
    a, e = math.radians(az), math.radians(elev)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    n = N.new("ShaderNodeVectorMath")
    n.operation = "DOT_PRODUCT"
    L.new(co, n.inputs[0])
    n.inputs[1].default_value = d
    ang = math_("MULTIPLY", node("ShaderNodeMath", n.outputs["Value"], operation="ARCCOSINE"), 180 / math.pi)
    shine = math_("POWER", 2.718, math_("MULTIPLY", ang, -.17))
    face = node("ShaderNodeMapRange", ang, radius * 1.03, radius * .97, 0, 1)
    halo = node("ShaderNodeVectorMath", rgb(glow_col)[:3], operation="SCALE")
    L.new(math_("MULTIPLY", shine, glow_power), halo.node.inputs["Scale"])
    sun = node("ShaderNodeVectorMath", rgb(disc_col)[:3], operation="SCALE")
    L.new(math_("MULTIPLY", face, disc_power), sun.node.inputs["Scale"])
    out = node("ShaderNodeVectorMath", node("ShaderNodeVectorMath", sky.outputs["Result"], halo, operation="ADD"), sun, operation="ADD")
    if stars:
        vo = N.new("ShaderNodeTexVoronoi")
        vo.inputs["Scale"].default_value = 130
        L.new(co, vo.inputs["Vector"])
        spark = node("ShaderNodeMapRange", vo.outputs["Distance"], .085, .02, 0, 1)
        high = node("ShaderNodeMapRange", z, .06, .3, .15, 1)
        clear = math_("SUBTRACT", 1.0, mask)
        st = node("ShaderNodeVectorMath", (1, 1, 1), operation="SCALE")
        L.new(math_("MULTIPLY", math_("MULTIPLY", math_("MULTIPLY", spark, high), clear), stars), st.node.inputs["Scale"])
        out = node("ShaderNodeVectorMath", out, st, operation="ADD")
    bg = N["Background"]
    L.new(out, bg.inputs[0])
    bg.inputs[1].default_value = strength


def sunlight(color, energy, rot=(52, 0, 28), angle=1.0):
    li = bpy.data.lights.new("sun", "SUN")
    li.energy, li.angle, li.color = energy, math.radians(angle), rgb(color)[:3]
    o = bpy.data.objects.new("sun", li)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = tuple(math.radians(v) for v in rot)
    return o


# ------------------------------------------------------------------ flag
def flag_texture():
    """The national flag, 3:2, with the 24-spoke navy chakra, drawn at high resolution."""
    out = WORK / "flag.png"
    if out.exists():
        return out
    from PIL import Image, ImageDraw
    w, h, k = 1800, 1200, 2
    im = Image.new("RGB", (w * k, h * k), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w * k, 400 * k), fill=SAFFRON)
    d.rectangle((0, 800 * k, w * k, h * k), fill=GREEN)
    cx, cy, r = w * k / 2, h * k / 2, 185 * k
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=NAVY)
    q = r * .875
    d.ellipse((cx - q, cy - q, cx + q, cy + q), fill=WHITE)
    p = lambda a, rad: (cx + rad * math.cos(a), cy + rad * math.sin(a))     # noqa: E731
    for i in range(24):
        a = TAU * i / 24
        d.polygon([p(a, r * .16), p(a - .062, r * .52), p(a, r * .89), p(a + .062, r * .52)], fill=NAVY)
        x, y = p(a + TAU / 48, r * .875)
        e = r * .038
        d.ellipse((x - e, y - e, x + e, y + e), fill=NAVY)
    e = r * .19
    d.ellipse((cx - e, cy - e, cx + e, cy + e), fill=NAVY)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.resize((w, h), Image.LANCZOS).save(out)
    return out


class Flag:
    """Cloth on a pole: a looping travelling wave that grows towards the fly end."""

    def __init__(self, height=2.0, nx=90, ny=48, waves=1.6):
        self.h, self.w, self.nx, self.ny, self.waves = height, height * 1.5, nx, ny, waves
        m = mat("cloth", WHITE, .75, sheen=.35)
        nt = m.node_tree
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(flag_texture()))
        b = nt.nodes["Principled BSDF"]
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
        tr, mix = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")   # light shines through the cloth
        mix.inputs[0].default_value = .45
        nt.links.new(t.outputs[0], tr.inputs[0])
        nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs[0])
        uv = [(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
        faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        self.uv = uv
        self.o = obj("flag", self.points(0), faces, m, smooth=True, uv=uv)

    def points(self, t):
        out = []
        for u, v in self.uv:
            a = TAU * (self.waves * u - t)
            amp = .17 * self.h * u ** .7
            y = amp * (math.sin(a + v * 1.1) + .32 * math.sin(2 * a - v * 2.2 + 1))
            x = u * self.w * .93 + .05 * self.h * u * math.cos(a + v)
            z = (v - .5) * self.h - .10 * self.h * u ** 1.5 + .025 * self.h * u * math.sin(a * 1 + 2 * v)
            out.append((x, y, z))
        return out

    def pose(self, t):
        self.o.data.vertices.foreach_set("co", [c for p in self.points(t) for c in p])
        self.o.data.update()


# ------------------------------------------------------------------ rendering
def render(name: str, frames: int, pose, still: float = 0.0):
    """Render the loop to preview/render/<name>/. `pose(t)` moves the scene to time t in [0, 1).

    --test renders a single quick frame; finished frames are kept, so a stopped render resumes.
    """
    s = bpy.context.scene
    out = WORK / name
    out.mkdir(parents=True, exist_ok=True)
    if "--test" in sys.argv:
        s.cycles.samples = max(16, s.cycles.samples // 2)
        s.render.resolution_percentage = 60
        pose(still)
        s.render.filepath = str(WORK / f"{name}-test.png")
        bpy.ops.render.render(write_still=True)
        return
    for f in range(frames):
        file = out / f"{f:03d}.png"
        if file.exists():                       # an interrupted render picks up where it stopped
            continue
        s.frame_set(f)
        pose(f / frames)
        s.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)
