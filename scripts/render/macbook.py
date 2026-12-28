"""An aluminium laptop at its real size in metres: every key with its letter, speaker holes, hinge, ports and a thin lid."""
from __future__ import annotations
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403

W, D, T = .3126, .2212, .0116
U = .01905                                                                      # from one key to the next
ROWS = ((("esc", 1), *((f"F{i}", 1) for i in range(1, 13)), ("", 1)),
        (*((c, 1) for c in "`1234567890-="), ("delete", 1.5)),
        (("tab", 1.5), *((c, 1) for c in "QWERTYUIOP[]\\")),
        (("caps", 1.8), *((c, 1) for c in "ASDFGHJKL;'"), ("return", 1.7)),
        (("shift", 2.25), *((c, 1) for c in "ZXCVBNM,./"), ("shift", 2.25)),
        (("fn", 1), ("ctrl", 1), ("opt", 1), ("cmd", 1.25), ("", 5), ("cmd", 1.25), ("opt", 1), ("arrows", 3)))
KW, KD = 14.5 * U, 5.62 * U


def keys():
    """(legend, x, y, width, depth) of every key, from the middle of the keyboard."""
    out, top = [], KD / 2
    for r, row in enumerate(ROWS):
        dy = .62 * U if r == 0 else U
        k, x = 14.5 / sum(n for _, n in row), -KW / 2
        for ch, n in row:
            w = n * k * U
            if ch == "arrows":
                a = w / 3
                out += [("<", x + a / 2, top - dy * .75, a, dy / 2), ("^", x + a * 1.5, top - dy * .25, a, dy / 2), ("v", x + a * 1.5, top - dy * .75, a, dy / 2), (">", x + a * 2.5, top - dy * .75, a, dy / 2)]
            else:
                out.append((ch, x + w / 2, top - dy / 2, w, dy))
            x += w
        top -= dy
    return out


def legends(all_keys):
    """White letters on nothing, drawn large; they lie on the caps."""
    from PIL import Image, ImageDraw, ImageFont
    path, k = WORK / "legends.png", 9000
    im = Image.new("L", (int(KW * k), int(KD * k)))
    d = ImageDraw.Draw(im)
    for ch, x, y, w, h in all_keys:
        if not ch:
            continue
        px, py = (x + KW / 2) * k, (KD / 2 - y) * k
        if ch in "<>^v":
            s = 13
            tri = {"<": ((-s, 0), (s, -s), (s, s)), ">": ((s, 0), (-s, -s), (-s, s)), "^": ((0, -s), (-s, s), (s, s)), "v": ((0, s), (-s, -s), (s, -s))}[ch]
            d.polygon([(px + a, py + b) for a, b in tri], fill=235)
        elif len(ch) == 1:
            d.text((px, py), ch, font=ImageFont.truetype(str(FONTS / "Poppins-Medium.ttf"), 74), fill=245, anchor="mm")
        elif ch[0] == "F":
            d.text((px, py), ch, font=ImageFont.truetype(str(FONTS / "Poppins-Medium.ttf"), 38), fill=235, anchor="mm")
        else:
            left = x < 0
            d.text((px + (-1 if left else 1) * (w * k / 2 - 26), py + h * k * .22), ch, font=ImageFont.truetype(str(FONTS / "Poppins-Medium.ttf"), 33), fill=235, anchor="lm" if left else "rm")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"legends-{os.getpid()}.png")                            # several renders may run at once
    im.save(part)
    try:
        os.replace(part, path)
    except PermissionError:                                                        # another one is reading the same picture
        part.unlink()
    return path


def metal(name, color, rough):
    """Bead-blasted aluminium: a very fine grain in the reflection."""
    m = mat(name, color, rough, metal=1)
    N, L = m.node_tree.nodes, m.node_tree.links
    n, b = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 5200, 2
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .12, .0001
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], n.inputs["Vector"])
    L.new(n.outputs[0], b.inputs["Height"])
    L.new(b.outputs[0], N["Principled BSDF"].inputs["Normal"])
    return m


def macbook(open_deg=108):
    """Returns the root and the four corners of the picture (top left, top right, bottom right, bottom left) as objects."""
    alu, edge = metal("alu", "#82858A", .5), metal("alu edge", "#A6A9AE", .36)
    well, cap, gap = mat("well", "#060608", .7), mat("cap", "#0E0F12", .48), mat("gap", "#1A1B1E", .6)
    glass, port = mat("glass", "#020203", .5), mat("port", "#050506", .6)
    root = empty()
    base = slab(W, D, T, .0125, alu, .0016)
    kids = [base]
    ky = .0310                                                                    # middle of the keyboard, behind the middle of the base
    kids.append(slab(KW + .0022, KD + .0022, .00025, .0022, well, .0001))
    kids[-1].location = (0, ky, T - .00012)
    every = keys()
    for ch, x, y, w, h in every:
        c = slab(w - .0024, h - .0024 if h > .012 else h - .0014, .0013, .0017 if h > .012 else .0011, cap, .00035, 5, "key", .985)
        c.location = (x, y + ky, T + .0001)
        kids.append(c)
    ink = bpy.data.materials.new("ink")
    ink.use_nodes = True
    N, L = ink.node_tree.nodes, ink.node_tree.links
    N.clear()
    t, e, tr, mx, o = (N.new("ShaderNode" + q) for q in ("TexImage", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    t.image = bpy.data.images.load(str(legends(every)))
    t.image.colorspace_settings.name = "Non-Color"
    e.inputs[0].default_value, e.inputs[1].default_value = rgb("#F2F4F8"), .85
    for a, b in ((t.outputs[0], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (e.outputs[0], mx.inputs[2]), (mx.outputs[0], o.inputs[0])):
        L.new(a, b)
    z = T + .00147
    kids.append(obj("legends", [(-KW / 2, ky - KD / 2, z), (KW / 2, ky - KD / 2, z), (KW / 2, ky + KD / 2, z), (-KW / 2, ky + KD / 2, z)], [(0, 1, 2, 3)], ink, uv=[(0, 0), (1, 0), (1, 1), (0, 1)]))
    # the trackpad: a hairline around a sheet of glass in the colour of the body
    for w, h, m, dz in ((.1306, .0806, gap, .00004), (.1296, .0796, metal("pad", "#7C7F84", .46), .00010)):
        p = slab(w, h, .0002, .0045, m, .00005)
        p.location = (0, -.0645, T - .0002 + dz)
        kids.append(p)
    v, f = [], []                                                                 # speaker holes on both sides
    for s in (-1, 1):
        for i in range(5):
            for j in range(62):
                x, y, r = s * (KW / 2 + .0068 + i * .0015), ky + KD / 2 - .001 - j * .00172, .00042
                n = len(v)
                v += [(x + r * math.cos(TAU * k / 6), y + r * math.sin(TAU * k / 6), T + .00003) for k in range(6)]
                f.append(tuple(range(n, n + 6)))
    kids.append(obj("holes", v, f, port))
    for y, w in ((.075, .0088), (.056, .0088), (.032, .013)):                      # ports along the sides
        for s in (-1, 1):
            kids.append(box(s * W / 2, y, T * .52, .0006, w, .0030, port, .0002))
    kids.append(box(0, -D / 2, T - .0012, .045, .0010, .0022, mat("notch", "#5A5C60", .5, metal=1), .0004))
    for x in (-W * .4, W * .4):
        for y in (-D * .42, D * .42):
            kids.append(slab(.012, .012, .0012, .0055, port, .0002))
            kids[-1].location = (x, y, -.0010)
    # the lid turns on a dark barrel between the two halves
    lid = empty((0, D / 2 - .0045, T + .0006))
    kids.append(rods("hinge", [((-W * .41, D / 2 - .0045, T - .0008), (W * .41, D / 2 - .0045, T - .0008))], .0038, mat("barrel", "#17181A", .4, metal=.6), 20))
    LH = .2130
    back = slab(W, LH, .0042, .0125, edge, .0012)
    pane = slab(W - .0020, LH - .0020, .0006, .0117, glass, .0002)
    pw = .3018
    ph = pw / 1.6
    dark = mat("pixels", "#000000", .4)
    dark.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .06
    pic = screen_plane(pw, ph, dark)
    for o_, dy in ((back, .0042), (pane, 0)):
        o_.rotation_euler, o_.location = (math.pi / 2, 0, 0), (0, dy, LH / 2 + .0025)
    pic.location = (0, -.00125, LH - ph / 2 - .0055)
    eye = prim("uv_sphere", mat("eye", "#1A2438", .1, coat=1), radius=.0011, location=(0, -.0012, LH - .0014))
    eye.scale = (1, .2, 1)
    corners = [empty((x * pw / 2, -.0013, LH - ph / 2 - .0055 + q * ph / 2)) for x, q in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    parent(lid, back, pane, pic, eye, *corners)
    lid.rotation_euler = (math.radians(90 - open_deg), 0, 0)
    parent(root, *kids, lid)
    return root, corners
