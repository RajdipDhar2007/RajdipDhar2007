"""The actors of Bug Hunter (docs/index.html), modelled and ray-traced: ship, three kinds of bug, the boss, the power-ups and an explosion.

    py -3.13 scripts/render/sprites.py [ship bug fly beetle boss power blast] [--test]

Each becomes one sheet of frames, docs/sprites/<name>.webp. Seen from above, a little from the front, so the bugs look at the player.
"""
from __future__ import annotations
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403

OUT = ROOT / "docs" / "sprites"
MAG, CYAN, VIOLET, RED = "#FF2BD6", "#19E3FF", "#8A3BFF", "#FF2A3C"
TILT = 24                                                                       # degrees away from straight down


def studio(size, half, frames, samples=72):
    reset(size, size, frames, samples, transparent=True)
    w = world("#1A1D26", 1)
    nt = w.node_tree                                                            # a dark room with a bright ceiling: something for the metal to reflect
    co, sep, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(co.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .35, rgb("#05060A"), .95, rgb("#8E98AE")
    nt.links.new(rp.outputs[0], nt.nodes["Background"].inputs[0])
    area((-3.2, 2.6, 4.5), (0, 0, 0), 2.8, 620, "#FFF1DC")
    area((3.6, 1.4, 2.2), (0, 0, 0), 2.0, 260, "#8FC8FF")
    area((0, -4.4, 2.4), (0, 0, 0), 3.2, 230, "#FFD9C0")
    a = math.radians(TILT)
    c = camera((0, -12 * math.sin(a), 12 * math.cos(a)), (0, 0, 0), 50)
    c.data.type, c.data.ortho_scale = "ORTHO", half * 2


def metal(name, color, rough=.24, film=0.0, metalness=1.0):
    m = mat(name, color, rough, metal=metalness, coat=.8)
    b = m.node_tree.nodes["Principled BSDF"]
    if film and "Thin Film Thickness" in b.inputs:                              # the shimmer of a real beetle
        b.inputs["Thin Film Thickness"].default_value, b.inputs["Thin Film IOR"].default_value = film, 1.45
    nt = m.node_tree                                                            # fine scratches and pits
    n, bump = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    co = nt.nodes.new("ShaderNodeTexCoord")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 26, 4
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .12, .02
    nt.links.new(co.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def skin(f, nu, nv, m, thick=0.0, name="skin"):
    """A smooth surface through f(u, v), u and v from 0 to 1."""
    v = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    q = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    o = obj(name, v, q, m, smooth=True)
    if thick:
        s = o.modifiers.new("t", "SOLIDIFY")
        s.thickness, s.offset = thick, 0
    return o


def outward(o):
    """Make every face look outwards; mirrored parts come out inside out."""
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()


def ball(p, r, m, scale=(1, 1, 1), seg=40):
    o = prim("uv_sphere", m, radius=r, location=p, segments=seg, ring_count=seg // 2)
    o.scale = scale
    return o


def tube(points, radii, m, sides=14):
    """A smooth limb through the points; the radius changes along it."""
    v, f, k = [], [], len(points)
    for i, p in enumerate(points):
        a, b = Vector(points[max(0, i - 1)]), Vector(points[min(k - 1, i + 1)])
        q = (b - a).to_track_quat("Z", "Y")
        v += [tuple(Vector(p) + q @ Vector((radii[i] * math.cos(TAU * j / sides), radii[i] * math.sin(TAU * j / sides), 0))) for j in range(sides)]
    for i in range(k - 1):
        f += [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for j in range(sides)]
    f += [tuple(reversed(range(sides))), tuple((k - 1) * sides + j for j in range(sides))]
    return obj("tube", v, f, m, smooth=True)


def legs(pairs, shell, joint, reach=1.0, thick=.055, lamp=None):
    """Jointed legs; returns their hips, which walk."""
    hips = []
    for i, (y, ang, long) in enumerate(pairs):
        for s in (-1, 1):
            hip = empty((s * .34 * reach, y, -.06))
            L = long * reach
            a, b, c = (0, 0, 0), (s * .48 * L, 0, .26 * L), (s * .98 * L, 0, -.16 * L)
            d = (s * 1.16 * L, -.05 * L, -.30 * L)
            parts = [tube([a, (s * .24 * L, 0, .17 * L), b], [thick * 1.1, thick * 1.35, thick * .85], shell), tube([b, (s * .74 * L, 0, .06 * L), c], [thick * .8, thick * .95, thick * .5], shell),
                     tube([c, d], [thick * .45, thick * .12], joint), ball(b, thick * 1.12, joint), ball(c, thick * .62, joint)]
            for k in range(4):                                                  # bristles
                q = .2 + .2 * k
                p = tuple(b[n] + (c[n] - b[n]) * q for n in range(3))
                parts.append(tube([p, (p[0] + s * .05 * L, p[1] - .09 * L, p[2] - .05 * L)], [thick * .22, thick * .04], joint, 6))
            if lamp:
                parts.append(ball((b[0], b[1], b[2] + thick * .8), thick * .5, lamp))
            parent(hip, *parts)
            hips.append((hip, s, math.radians(ang) * s, i))
    return hips


def walk(hips, t, swing=14):
    for hip, s, base, i in hips:
        ph = TAU * t + (math.pi if (i + (s > 0)) % 2 else 0)
        hip.rotation_euler = (0, -s * math.radians(9) * max(0, math.sin(ph)), base + math.radians(swing) * math.cos(ph) * s)


def elytra(w, y0, y1, h, m, seam=.02, ribs=5, open_=0.0, rib=.018):
    """The two wing cases of a beetle, grooved from end to end."""
    out = []
    for s in (-1, 1):
        def f(u, v, s=s):
            k = math.sin(math.pi * min(1, .10 + .90 * u) ** .72) ** .62 if u < 1 else 0
            k = max(k, .02)
            a = v * math.pi * .52
            r = 1 + rib * math.cos(v * ribs * TAU) * math.sin(math.pi * u)
            return (s * (seam + w * k * math.sin(a) * r), y0 + (y1 - y0) * u, h * k ** .8 * math.cos(a) * r)
        o = skin(f, 40, 56, m, .03, "elytron")
        hold = empty((s * seam, y0, 0))
        o.location = (-s * seam, -y0, 0)
        o.parent = hold
        hold.rotation_euler = (0, 0, s * open_)
        out.append(hold)
    return out


def sheet(name, size, frames, pose, cols=8):
    """Render every frame and lay them out on one sheet."""
    from PIL import Image
    s, d = bpy.context.scene, WORK / "sprites" / name
    d.mkdir(parents=True, exist_ok=True)
    todo = [frames // 4] if "--test" in sys.argv else range(frames)
    pics = []
    for i in todo:
        s.frame_set(i)
        pose(i / frames, i)
        s.render.filepath = str(d / f"{i:03d}.png")
        bpy.ops.render.render(write_still=True)
        pics.append(Image.open(d / f"{i:03d}.png").convert("RGBA"))
    if "--test" in sys.argv:
        return
    cols = min(cols, frames)
    big = Image.new("RGBA", (size * cols, size * math.ceil(frames / cols)))
    for i, p in enumerate(pics):
        big.paste(p, (i % cols * size, i // cols * size))
    OUT.mkdir(parents=True, exist_ok=True)
    big.save(OUT / f"{name}.webp", quality=86, method=6, exact=False)
    print(name, big.size, round((OUT / f"{name}.webp").stat().st_size / 1e3), "KB")


# ------------------------------------------------------------------ the three bugs
def bug(model=False):
    """The everyday bug: a scarab in magenta metal with cyan eyes."""
    model or studio(160, 1.55, 8)
    shell, dark, eye, seam = metal("shell", "#E0149E", .22), metal("dark", "#2A1430", .32), mat("eye", CYAN, .2, emit=7), mat("seam", MAG, .3, emit=5)
    elytra(.72, .30, -.02, .1, dark)                                            # hidden hinge
    elytra(.76, .10, 1.10, .56, shell, .022)
    tube([(0, .12, .50), (0, .5, .575), (0, .85, .46), (0, 1.08, .12)], [.018] * 4, seam)
    ball((0, .5, -.06), .66, dark, (1, 1, .55))
    ball((0, -.10, .10), .50, shell, (1.12, .62, .74))
    ball((0, -.52, .04), .33, dark, (1.05, .8, .8))
    for s in (-1, 1):
        ball((s * .22, -.66, .16), .115, eye)
        tube([(s * .12, -.72, .02), (s * .22, -.92, .0), (s * .10, -1.04, -.02)], [.065, .05, .012], dark)
        tube([(s * .14, -.62, .22), (s * .30, -.92, .42), (s * .56, -1.10, .40)], [.026, .020, .012], dark)
        ball((s * .56, -1.10, .40), .05, seam)
    hips = legs(((-.18, 34, .92), (.22, 2, .98), (.62, -34, 1.05)), dark, dark, .95, .062, seam)
    if model:                                                                   # for the arcade scene in parts.py
        return lambda t: walk(hips, t, 16)
    sheet("bug", 160, 8, lambda t, i: walk(hips, t, 16))


def fly(model=False):
    """Fast and thin: a wasp in cyan metal, wings beating."""
    model or studio(160, 1.55, 8)
    shell, dark, eye = metal("shell", "#10B4DC", .2), metal("dark", "#0E2230", .3), mat("eye", MAG, .2, emit=6)
    glow = mat("glow", CYAN, .3, emit=6)
    for k in range(6):                                                          # ringed tail
        r = .30 * math.sin(math.pi * (.32 + .62 * k / 6)) + .03
        ball((0, .34 + k * .165, .02 - .012 * k * k), r, shell if k % 2 == 0 else dark, (1, .62, .9))
    tube([(0, 1.22, -.24), (0, 1.48, -.38)], [.05, .005], glow)
    ball((0, .02, .10), .34, shell, (1, 1.05, .95))
    ball((0, -.42, .06), .25, dark, (1.15, .85, .85))
    for s in (-1, 1):
        ball((s * .20, -.50, .12), .145, eye, (.8, 1, 1))
        tube([(s * .08, -.62, .10), (s * .16, -.86, .24), (s * .34, -1.06, .22)], [.02, .016, .008], dark)
    film = mat("wing", "#BDF4FF", .08, trans=.9, alpha=.34, emit=.35)
    wings = []
    for y, L, a in ((-.02, 1.28, .30), (.22, .98, -.12)):
        for s in (-1, 1):
            root = empty((s * .16, y, .32))
            w = skin(lambda u, v, s=s, L=L: (s * L * u, (v - .42) * .42 * math.sin(math.pi * min(1, .12 + .88 * u) ** 1.5) ** .6 + .10 * u, .03 * math.sin(math.pi * v)), 24, 8, film, .006)
            veins = [tube([(0, 0, .02), (s * L * .5, .05 + q * .5, .03), (s * L * .93, .09 + q, .02)], [.014, .010, .004], glow, 8) for q in (-.10, .03, .14)]
            parent(root, w, *veins)
            wings.append((root, s, a))
    hips = legs(((-.12, 40, .62), (.10, 0, .60), (.30, -40, .66)), dark, dark, .9, .036)

    def pose(t, i=0):
        walk(hips, t, 7)
        for r, s, a in wings:
            r.rotation_euler = (.12, -s * (.10 + .62 * math.sin(TAU * t * 2 + a)), s * (a + .10 * math.sin(TAU * t * 2)))
    if model:
        return pose
    sheet("fly", 160, 8, pose)


def beetle(model=False):
    """The tough one: a rhinoceros beetle in violet plate armour."""
    model or studio(192, 1.62, 8)
    shell, dark, eye, seam = metal("shell", "#6A22E8", .22), metal("dark", "#17122A", .3), mat("eye", CYAN, .2, emit=8), mat("seam", VIOLET, .3, emit=7)
    gun = metal("gun", "#8C90A6", .26)
    elytra(.88, .10, 1.20, .68, shell, .03, 7, rib=.026)
    tube([(0, .12, .60), (0, .5, .69), (0, .9, .54), (0, 1.16, .14)], [.026] * 4, seam)
    ball((0, .55, -.08), .76, dark, (1, 1, .5))
    ball((0, -.12, .12), .64, shell, (1.12, .66, .82))
    for s in (-1, 1):                                                           # plates along the back, bolted on
        for y, x in ((-.12, .42), (.42, .55), (.78, .46)):
            ball((s * x, y, .52 if y < 0 else .44), .052, gun)
        ball((s * .60, -.20, .28), .17, gun, (1, 1.2, .8))
        tube([(s * .60, -.30, .28), (s * .62, -.74, .22)], [.085, .07], gun)
        ball((s * .62, -.75, .22), .055, seam)
    ball((0, -.58, .06), .38, dark, (1.08, .8, .82))
    tube([(0, -.62, .30), (0, -.92, .52), (0, -1.16, .60), (0, -1.32, .54)], [.12, .095, .06, .015], shell)
    tube([(0, -.26, .62), (0, -.52, .84), (0, -.72, .86)], [.10, .065, .014], shell)
    for s in (-1, 1):
        ball((s * .27, -.72, .14), .105, eye)
        tube([(s * .14, -.82, .0), (s * .30, -1.04, .0), (s * .12, -1.20, -.02)], [.08, .06, .014], gun)
    hips = legs(((-.22, 32, 1.0), (.22, 0, 1.06), (.66, -34, 1.12)), dark, gun, 1.0, .088, seam)
    if model:
        return lambda t: walk(hips, t, 11)
    sheet("beetle", 192, 8, lambda t, i: walk(hips, t, 11))


def boss():
    """SEGFAULT: a war machine shaped like a stag beetle, with a furnace in its back."""
    n = 12
    studio(448, 1.95, n, 96)
    shell, dark, steel = metal("shell", "#C4101F", .24), metal("dark", "#15090B", .34), metal("steel", "#8D9098", .28)
    eye, core, seam = mat("eye", "#FFD9A0", .2, emit=9), mat("core", "#FF6A1A", .4, emit=8), mat("seam", RED, .3, emit=7)
    elytra(1.02, .16, 1.52, .72, shell, .20, 9, .10, .022)
    ball((0, .72, -.1), .98, dark, (1, 1, .48))
    furnace = [ball((0, .34 + k * .24, .60 - .05 * k * k * .5), .145 - .012 * k, core, (1, .82, .6)) for k in range(5)]
    for k in range(6):                                                          # ribs across the open back
        y = .24 + k * .235
        tube([(-.24, y, .58 - .025 * k * k), (0, y, .72 - .028 * k * k), (.24, y, .58 - .025 * k * k)], [.032] * 3, steel)
    ball((0, -.16, .14), .84, shell, (1.12, .60, .74))
    plate = text3d("SEGFAULT", .235, .03, mat("name", "#FFE0C0", .3, emit=3.2), .004, "SpaceMono-Bold.ttf")
    plate.rotation_euler, plate.location = (math.radians(20), 0, 0), (0, -.25, .80)
    for s in (-1, 1):                                                           # gun pods
        ball((s * .98, -.22, .24), .26, steel, (1, 1.25, .9))
        for dx in (-.09, .09):
            tube([(s * .98 + dx, -.40, .24), (s * .98 + dx, -.92, .20)], [.075, .062], steel)
            tube([(s * .98 + dx, -.90, .20), (s * .98 + dx, -.97, .195)], [.082, .082], dark)
            ball((s * .98 + dx, -.955, .195), .05, seam)
        for k in range(5):
            ball((s * (.34 + .13 * k), -.02 + .035 * k * k, .74 - .035 * k * k), .042, steel)
        tube([(s * .30, .20, .70), (s * .78, .46, .52), (s * .92, .90, .22), (s * .62, 1.34, .06)], [.02] * 4, seam)
    ball((0, -.72, .08), .52, dark, (1.12, .78, .8))
    jaws = []
    for s in (-1, 1):
        ball((s * .30, -.90, .26), .135, eye)
        ball((s * .50, -.80, .24), .075, eye)
        ball((s * .16, -.98, .34), .06, eye)
        jaw = empty((s * .26, -1.02, .02))
        parent(jaw, tube([(0, 0, 0), (s * .34, -.26, .02), (s * .32, -.58, .02), (s * .06, -.76, 0)], [.12, .11, .075, .014], shell), tube([(s * .33, -.42, .02), (s * .14, -.46, .02)], [.055, .01], steel), tube([(s * .30, -.22, .02), (s * .10, -.24, .02)], [.06, .01], steel))
        jaws.append((jaw, s))
    hips = legs(((-.34, 38, 1.04), (.10, 14, 1.12), (.56, -12, 1.14), (1.0, -38, 1.10)), dark, steel, 1.36, .092, seam)

    def pose(t, i):
        walk(hips, t, 9)
        core.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 8 + 3.5 * math.sin(TAU * t)
        for j, s in jaws:
            j.rotation_euler = (0, 0, s * (.12 + .12 * math.sin(TAU * t)))
        for k, o in enumerate(furnace):
            q = 1 + .10 * math.sin(TAU * t - k)
            o.scale = (q, .82 * q, .6 * q)
    sheet("boss", 448, n, pose, 6)


# ------------------------------------------------------------------ the ship
def ship():
    """A small fighter in white, saffron and green; nine frames from a hard left bank to a hard right one."""
    n = 9
    studio(192, 1.42, n, 96)
    white, saf, grn = metal("white", "#E9ECF0", .26, 0, .55), metal("saf", "#FF6A12", .24, 0, .5), metal("grn", "#0B8A4C", .24, 0, .5)
    grey, dark, glass = metal("grey", "#6E747E", .3), metal("dark", "#14161C", .34), mat("glass", "#07131F", .04, metal=.4, coat=1)
    hot, lamp = mat("hot", "#7FE0FF", .3, emit=12), mat("lamp", CYAN, .3, emit=8)
    root = empty()
    parts = []

    def hull(u, v):
        y = 1.22 - 2.24 * u
        w = .235 * math.sin(math.pi * min(1, .015 + .80 * u) ** .78) ** .8 + .004
        h = w * (.92 if u < .5 else .80)
        a = TAU * v
        q = abs(math.cos(a)) ** .85 * math.copysign(1, math.cos(a))
        return (w * q, y, .02 + h * math.sin(a))
    parts.append(skin(hull, 48, 40, white))
    parts.append(skin(lambda u, v: ((.112 * math.sin(math.pi * u) ** .6) * math.cos(math.pi * v), .56 - .62 * u, .13 + (.155 * math.sin(math.pi * u) ** .75) * math.sin(math.pi * v)), 30, 20, glass))
    for s in (-1, 1):
        def wing(pts, z, th, m, s=s):
            o = obj("wing", [(s * x, y, z + k * th * (1 - .72 * abs(x) / 1.2)) for k in (-.5, .5) for x, y in pts], [tuple(range(len(pts))), tuple(range(2 * len(pts) - 1, len(pts) - 1, -1))] + [(i, (i + 1) % len(pts), len(pts) + (i + 1) % len(pts), len(pts) + i) for i in range(len(pts))], m)
            outward(o)
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .012, 3
            return o
        parts += [wing([(.16, .34), (.40, -.02), (1.12, -.62), (1.14, -.84), (.62, -.76), (.16, -.86)], .0, .085, white), wing([(.80, -.352), (1.12, -.62), (1.14, -.84), (.86, -.795)], .008, .098, saf if s < 0 else grn),
                  wing([(.14, .74), (.42, .46), (.42, .37), (.14, .42)], .05, .05, saf if s < 0 else grn)]
        fin = obj("fin", [(s * .33, -.52, .05), (s * .33, -.98, .05), (s * .46, -1.06, .42), (s * .45, -.84, .42), (s * .36, -.52, .05), (s * .36, -.98, .05), (s * .48, -1.06, .42), (s * .47, -.84, .42)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], white)
        outward(fin)
        parts.append(bevel(fin, .008, 2))
        parts += [tube([(s * .30, .16, .0), (s * .31, -.2, .01), (s * .29, -.86, .0)], [.10, .135, .115], grey), tube([(s * .30, .19, .0), (s * .30, .13, .0)], [.088, .088], dark), tube([(s * .29, -.84, 0), (s * .29, -1.02, 0)], [.118, .092], dark), ball((s * .29, -1.0, 0), .075, hot, (1, .5, 1)),
                  tube([(s * .66, -.26, -.04), (s * .66, .20, -.04)], [.040, .026], grey), ball((s * .66, .20, -.04), .024, lamp), ball((s * 1.14, -.73, .02), .034, mat("tip", "#FF7A2B" if s < 0 else "#2FD98A", .3, emit=9)),
                  tube([(s * .17, .30, .15), (s * .20, -.70, .16)], [.012, .012], dark, 6), tube([(s * .30, -.10, .137), (s * .30, -.60, .135)], [.02, .02], saf if s < 0 else grn, 8)]
    parts += [tube([(0, 1.18, .02), (0, 1.40, .02)], [.014, .003], grey), tube([(0, -.12, .235), (0, -.92, .15)], [.03, .018], grey)]
    for y in (.02, -.26, -.52):
        parts.append(box(0, y - .06, .215 - .05 * abs(y), .10, .012, .02, dark))
    parent(root, *parts)
    sheet("ship", 192, n, lambda t, i: setattr(root, "rotation_euler", (0, math.radians(42) * (i - (n - 1) / 2) / ((n - 1) / 2), 0)), n)


def power():
    """Capsules: a lit emblem inside a glass ball, in a turning brass ring. Five rows, one for each kind."""
    n, rows = 10, (("R", "#FF7A1F"), ("S", "#7C8BFF"), ("H", "#1FD98A"), ("N", "#FFB06A"), ("+", "#FF3D5C"))
    studio(112, 1.14, n * len(rows), 64)
    glass, brass = mat("glass", WHITE, .02, trans=1, ior=1.18, coat=.6), metal("brass", "#E0A94A", .2)
    outer, bead = empty(), []
    ball((0, 0, 0), .84, glass, seg=64)
    parent(outer, prim("torus", brass, major_radius=.93, minor_radius=.065, major_segments=80, minor_segments=20))
    for k in range(6):
        bead.append(ball((.93 * math.cos(TAU * k / 6), .93 * math.sin(TAU * k / 6), 0), .10, brass))
    parent(outer, *bead)
    gems = []
    for ch, c in rows:
        g = text3d(ch, 1.12, .20, mat(ch, c, .25, emit=4), .03)
        bpy.context.view_layer.update()
        hold = empty()
        g.location = (0, 0, -g.dimensions.y / 2)
        disc = prim("cylinder", mat("d" + ch, c, .5, emit=.12), radius=.66, depth=.05, location=(0, .24, 0), rotation=(math.pi / 2, 0, 0))
        parent(hold, g, disc)
        gems.append(hold)

    def pose(t, i):
        r, q = divmod(i, n)
        q /= n
        for k, g in enumerate(gems):
            for o in (g, *g.children):
                o.hide_render = k != r
            g.rotation_euler = (math.radians(-90 + TILT), .42 * math.sin(TAU * q), 0)
        outer.rotation_euler = (.5 * math.sin(TAU * q), .5 * math.cos(TAU * q), TAU * q / 6)
    sheet("power", 112, n * len(rows), pose, n)


def blast():
    """An explosion: a ball of burning gas that swells, tears and cools to smoke. Computed as a small volume, then drawn from the front."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter, map_coordinates
    n, N, size = 20, 112, 224

    def cloud(seed):
        out = 0
        for k in range(5):
            m = 5 * 2 ** k
            g = np.random.default_rng(seed + k).random((min(m, N),) * 3).astype(np.float32)
            c = np.linspace(0, g.shape[0] - 1, N, dtype=np.float32)
            out = out + map_coordinates(g, np.meshgrid(c, c, c, indexing="ij"), order=1) * .55 ** k
        return (out - out.mean()) / out.std()
    a, b = cloud(3), cloud(40)
    ax = np.linspace(-1, 1, N, dtype=np.float32)
    z, y, x = np.meshgrid(ax, ax, ax, indexing="ij")
    r = np.sqrt(x * x + y * y + z * z)
    pics = []
    for i in range(n):
        t = (i + .5) / n
        R = .20 + .62 * (1 - (1 - t) ** 2.6)
        k = 1 - .45 * t
        idx = [np.clip(((q * k) * .5 + .5) * (N - 1), 0, N - 1) for q in (z, y, x)]
        n1, n2 = map_coordinates(a, idx, order=1), map_coordinates(b, idx, order=1)
        d = np.clip((R + .13 * n1 * (.5 + t) - r) * 9, 0, 1) * np.clip(1.15 - 1.25 * t + .42 * n2, 0, 1) * np.clip((r - (t - .45) * .9 + .2 * n2) * 5, 0, 1)
        heat = np.clip(1.35 - 1.5 * t - (r / R) * .45 + .30 * n2, 0, 1.5) * np.clip(1.25 - t * 1.1, 0, 1)
        shade = np.clip(1 - gaussian_filter(d, 5) * .75 + .3 * y * -1, .15, 1)
        em = np.stack([np.clip(heat * 2.6, 0, None) ** 1.35, np.clip(heat * 1.75 - .28, 0, None) ** 1.9, np.clip(heat * 1.35 - .72, 0, None) ** 2.2], -1) * 1.5
        smoke = shade[..., None] * np.array([.105, .092, .088], np.float32)
        T, C = np.ones((N, N), np.float32), np.zeros((N, N, 3), np.float32)
        for q in range(N):                                                      # front to back
            o = 1 - np.exp(-d[q] * .16)
            C += (T * o)[..., None] * (em[q] + smoke[q])
            T *= 1 - o
        al = 1 - T
        c = np.clip(C / np.maximum(al, 1e-3)[..., None], 0, None)
        c = (1 - np.exp(-c * 1.5)) ** (1 / 2.2)
        im = Image.fromarray((np.dstack([np.clip(c, 0, 1), np.clip(al * (1 - max(0, t - .72) / .28), 0, 1)]) * 255).astype(np.uint8))
        pics.append(im.resize((size, size), Image.LANCZOS))
    big = Image.new("RGBA", (size * 5, size * 4))
    for i, p in enumerate(pics):
        big.paste(p, (i % 5 * size, i // 5 * size))
    OUT.mkdir(parents=True, exist_ok=True)
    big.save(OUT / "blast.webp", quality=84, method=6)
    print("blast", big.size, round((OUT / "blast.webp").stat().st_size / 1e3), "KB")


def logo():
    """BUG HUNTER in saffron, white and green enamel on brass."""
    from PIL import Image
    studio(900, 3.55, 1, 160)
    for o in bpy.data.lights:
        o.energy *= .28
    s = bpy.context.scene
    s.render.resolution_y = 300
    c = s.camera
    brass = metal("brass", "#E2A848", .2)
    m = mat("enamel", WHITE, .38, coat=.25)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = .3
    nt = m.node_tree
    co, sep, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY_ADD"
    mul.inputs[1].default_value, mul.inputs[2].default_value = 1 / 8.4, .5
    nt.links.new(co.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .27, rgb("#FF4E00"), .75, rgb("#00702F")
    for q, k in ((.46, WHITE), (.55, WHITE)):
        e.new(q).color = rgb(k)
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    for z, off, mm, d in ((0, .055, brass, .30), (.22, 0, m, .16)):
        t = text3d("BUG HUNTER", 1.36, d, mm, .035)
        t.data.offset = off
        t.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        t.location = (0, -t.dimensions.y / 2, z)
    c.location, c.rotation_euler = (0, -4.2, 11.2), (math.atan2(4.2, 11.2), 0, 0)
    OUT.mkdir(parents=True, exist_ok=True)
    f = WORK / "sprites" / "logo.png"
    s.render.filepath = str(f)
    bpy.ops.render.render(write_still=True)
    im = Image.open(f).convert("RGBA")
    im.save(OUT / "logo.webp", quality=90, method=6)


JOBS = dict(logo=logo, ship=ship, bug=bug, fly=fly, beetle=beetle, boss=boss, power=power, blast=blast)
if __name__ == "__main__":
    for job in [a for a in sys.argv[1:] if not a.startswith("-")] or JOBS:
        JOBS[job]()
