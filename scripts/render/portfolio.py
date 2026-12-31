"""The portfolio on the walnut desk: whatever the laptop shows, its blocks build beside it; then they fly back into the screen.

    python scripts/render/portfolio.py [--test] [--at=0.4]
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403
from blocks import SEED, N, Shape, bricks, morph  # noqa: E402
from desk import link, macbook10, studio  # noqa: E402

FRAMES, SHOTS = 132, ROOT / "assets" / "source" / "shots"
PLACE = (2.75, -.35)                                                  # where the shapes stand on the desk


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def screen():
    """The three pages of the site, one fading into the next. Returns the material and set(page, share of the next page)."""
    m = image_mat("site", SHOTS / "portfolio-1.jpg", 1.15, .35, 0)
    N_ = m.node_tree.nodes
    p, first = N_["Principled BSDF"], next(n for n in N_ if n.type == "TEX_IMAGE")
    p.inputs["Specular IOR Level"].default_value = .1
    out, mixes = first.outputs[0], []
    for k in (2, 3):
        t, x = N_.new("ShaderNodeTexImage"), N_.new("ShaderNodeMix")
        t.image, x.data_type = bpy.data.images.load(str(SHOTS / f"portfolio-{k}.jpg")), "RGBA"
        x.inputs["Factor"].default_value = 0
        link(m, (out, x.inputs["A"]), (t.outputs[0], x.inputs["B"]))
        out = x.outputs["Result"]
        mixes.append(x)
    link(m, (out, p.inputs["Emission Color"]))
    return m, lambda a, b: [setattr(x.inputs["Factor"], "default_value", v) for x, v in zip(mixes, (a, b))]


def letters(text, size, at, tones, depth=.2):
    out, x = [], 0
    mats = [mat("enamel" + c, c, .22, coat=1, emit=e) for c, e in tones]
    word = 0
    for ch in text:
        if ch == " ":
            x += size * .3
            word += 1
            continue
        o = text3d(ch, size, depth, mats[word % len(mats)], .02, align="LEFT")
        bpy.context.view_layer.update()
        lo, hi = min(c[0] for c in o.bound_box), max(c[0] for c in o.bound_box)
        out.append((o, x - lo))
        x += hi - lo + size * .07
    for o, dx in out:
        o.location = (at[0] + dx, at[1], at[2])
    return [o for o, _ in out]


def main():
    reset(1280, 600, FRAMES, 72, view="Standard", look="None")
    studio(tubes=4.62)
    m, show = screen()
    mac = macbook10(m)
    mac.location, mac.rotation_euler = (-1.7, -.45, 0), (0, 0, math.radians(9))
    sign = letters("Open my portfolio", .98, (-5.15, 5.05, 3.05), (("#FF7A1A", .5), ("#F4F2EC", .35), ("#12A45A", .5)))
    put = bricks(ROOT / "assets" / "source" / "face.webp", rough=.4)
    a, b = PLACE
    face, isle, globe = Shape("face", .37), Shape("voxel", .37), Shape("globe", .36)
    at = {face: (a, b, 1.67), isle: (a, b, 1.25), globe: (a, b, 1.55)}
    # the way through the screen: every block shrinks to a speck on the glass
    lens = np.array((-1.85, .42, 1.25))
    cam = camera((.35, -11.5, 2.7), (.35, 0, 1.86), 42, 5.0, 11.2)
    order = np.arange(N) / N
    area((3.4, -6.5, 4.2), (a, b, 1.6), 2.0, 210, "#FFF0DC").visible_glossy = False

    def turn(s, t):
        if s is globe:
            return (math.radians(10), 0, TAU * (t - .52) * 1.1)
        if s is isle:
            return (math.radians(24), 0, .5 + TAU * (t - .3) * .45)
        return (math.radians(1), 0, math.radians(-7) + math.radians(9) * math.sin(TAU * t + .4))

    def through(s, t, e):
        """Between the screen (e = 0) and the shape (e = 1)."""
        P, S, Q, C, U, M, pic = morph(s, s, np.zeros(N), turn(s, t), turn(s, t), at[s], at[s])
        w = np.clip((e - .45 * SEED) / .55, 0, 1)
        k = (w * w * (3 - 2 * w))[:, None]
        spot = lens + np.stack([(order - .5) * 2.7 * math.cos(.16), (order - .5) * 2.7 * math.sin(.16), (SEED - .5) * 1.5], -1)
        arc = np.sin(np.pi * k) * np.array((.1, -1.5, .9))
        cube = np.minimum(S.min(1), .03)[:, None] * 1.3
        far = 1 - np.clip(k * 3 - 2, 0, 1)
        return spot * (1 - k) + P * k + arc * (.5 + SEED[:, None]), (S * (1 - far) + cube * far) * np.clip(k * 9, 0, 1), Q, C, U, M, pic * (k[:, 0] > .97)

    def pose(t):
        if t < .20:
            v = morph(face, face, np.zeros(N), turn(face, t), turn(face, t), at[face], at[face])
        elif t < .36:
            v = morph(face, isle, np.clip((t - .20 - .06 * order - .02 * SEED) / .08, 0, 1), turn(face, t), turn(isle, t), at[face], at[isle], .7, 5, .5)
        elif t < .60:
            v = morph(isle, globe, np.clip((t - .47 - .05 * order - .02 * SEED) / .08, 0, 1), turn(isle, t), turn(globe, t), at[isle], at[globe], .7, 5, .5)
        elif t < .80:
            v = through(globe, t, 1 - ease((t - .67) / .12))
        else:
            v = through(face, t, ease((t - .80) / .17))
        v[0][:, 2] = np.maximum(v[0][:, 2], v[1][:, 2] * .5 + .002)
        put(*v)
        show(ease((t - .22) / .06) * (1 - ease((t - .79) / .03)), ease((t - .49) / .06) * (1 - ease((t - .79) / .03)))
        for i, o in enumerate(sign):
            d = (t - .03 - i * .012) % 1
            o.location.z = 3.05 + (.16 * math.sin(math.pi * d / .10) if d < .10 else 0)
        cam.location.x = .35 + .45 * math.sin(TAU * t)
        aim(cam, (.35, 0, 1.86))

    ats = [float(q[5:]) for q in sys.argv if q.startswith("--at=")]
    if ats:
        for q in ats:
            render("portfolio", FRAMES, pose, q)
            (WORK / "portfolio-test.png").replace(WORK / f"portfolio-test{round(q * 100):02d}.png")
    else:
        render("portfolio", FRAMES, pose, 0)


if __name__ == "__main__":
    main()
