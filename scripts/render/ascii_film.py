"""The ASCII portrait for the display on the rooftop table: letters rain down, lock into the face, turn with it, and fall again. In full colour.

    python scripts/render/ascii_film.py          # preview/render/ascii/000.png ...
"""
from __future__ import annotations
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "preview" / "render"
FRAMES, COLS, ROWS, CW, CH = 72, 100, 100, 9, 13
RAMP, RAIN = " .:-=+*cs#%&@$", "01<>/{}[];=+"
SAFFRON, IVORY, GREEN = (np.array(c, float) for c in ((255, 122, 40), (250, 246, 236), (40, 214, 110)))


def source():
    """The drawn portrait, cut out of its black background. It stays on this computer (preview/ is not in the repository)."""
    im = Image.open(ROOT / "preview" / "portrait-source.webp").convert("RGBA")
    a = np.asarray(im)
    if a[..., 3].min() > 250:                                                               # no transparency: take away the black that touches the edges
        flat = Image.fromarray(((a[..., :3].max(2) > 14) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).convert("L")
        for x, y in ((2, 2), (im.width - 3, 2)):
            if flat.getpixel((x, y)) == 0:
                ImageDraw.floodfill(flat, (x, y), 128)
        mask = Image.fromarray(((np.asarray(flat) != 128) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1))
        im.putalpha(mask)
    return im


def glyphs():
    """Every letter as a small picture of its strokes."""
    font = ImageFont.truetype(str(ROOT / "scripts/fonts/SpaceMono-Bold.ttf"), 14)
    out = {}
    for ch in set(RAMP + RAIN):
        im = Image.new("L", (CW, CH))
        ImageDraw.Draw(im).text((CW / 2, CH / 2), ch, font=font, fill=255, anchor="mm")
        out[ch] = np.asarray(im, np.float32) / 255
    return out


def main():
    """Each letter is cut out of the full-size artwork, so eyes, glasses and beard stay as sharp as they were drawn."""
    w, h = COLS * CW, ROWS * CH
    art = source().resize((w, h), Image.LANCZOS)
    a = np.asarray(art, np.float32) / 255
    alpha = a[..., 3]
    rgb = np.clip(a[..., :3], 0, 1) ** .74 * np.array((1.02, .99, 1.0), np.float32) + .05                                    # hair and hoodie lifted out of the black
    lum = np.asarray(Image.fromarray((np.clip(rgb @ np.array((.35, .5, .15), np.float32), 0, 1) * 255).astype(np.uint8)).resize((COLS, ROWS), Image.BOX), np.float32) / 255
    cover = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).resize((COLS, ROWS), Image.BOX), np.float32) / 255
    depth = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(90)), np.float32) / 255
    g, G = np.random.default_rng(3), glyphs()
    jit, lock, spin = g.random((ROWS, COLS)), g.random(COLS), g.integers(0, 99, (ROWS, COLS))
    speed, start = g.uniform(.6, 1.3, COLS), g.random(COLS)
    out = WORK / "ascii"
    out.mkdir(parents=True, exist_ok=True)
    gy, gx = np.mgrid[0:ROWS, 0:COLS]
    py, px = np.mgrid[0:h, 0:w]
    calm = np.clip(np.minimum(px, w - 1 - px) / 160, 0, 1) * np.clip((h * .86 - py) / (h * .3), 0, 1)          # the edges and the table stay put
    side = gx / COLS
    tone = np.where((side < .34)[..., None], SAFFRON, np.where((side < .67)[..., None], IVORY, GREEN)) / 255
    big = lambda m: np.kron(m, np.ones((CH, CW), np.float32))                                # noqa: E731
    for f in range(FRAMES):
        t = f / FRAMES
        sway = math.sin(2 * math.pi * t)
        sx = np.clip(px + 26 * sway * (depth - .6) * calm, 0, w - 1).astype(int)                # near parts move further than far ones
        face, al = rgb[py, sx], alpha[py, sx]
        here = np.clip((t - .01 - .10 * lock[None, :] - .06 * gy / ROWS) * 16, 0, 1) * np.clip((.995 - .07 * lock[None, :] - .04 * (1 - gy / ROWS) - t) * 18, 0, 1)
        on = (jit < here * 1.02).astype(np.float32)
        beam = np.exp(-((gy / ROWS - ((t * 2) % 1.4 - .2)) / .03) ** 2).astype(np.float32)
        laps = np.where(speed > .95, 3, 2)
        tail = (((t * laps + start) % 1) * 1.6 * ROWS)[None, :] - gy
        rain = np.where((tail >= 0) & (tail < 18), np.clip(1 - tail / 18, 0, 1) ** 1.5, 0) * (.45 + .55 * (1 - here))
        ink, drops = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
        for r in range(ROWS):
            for c in range(COLS):
                box = np.s_[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]
                if on[r, c] and cover[r, c] > .1:
                    k = int(min(.999, lum[r, c] * 1.15) * (len(RAMP) - 1)) + (1 if (spin[r, c] + f // 3) % 7 == 0 else 0)
                    ink[box] = G[RAMP[min(len(RAMP) - 1, k)]]
                if rain[r, c] > .05:
                    drops[box] = G[RAIN[(spin[r, c] + f // 2) % len(RAIN)]] * rain[r, c]
        shown = big(on) * al
        letters = face * (.56 + .42 * ink + .22 * big(beam) * (.4 + ink))[..., None] * shown[..., None]
        back = drops[..., None] * np.kron(tone, np.ones((CH, CW, 1))) * (1 - shown[..., None])
        im = np.clip(letters + back + np.array((.016, .022, .05)), 0, 1)
        Image.fromarray((im * 255).astype(np.uint8)).save(out / f"{f:03d}.png")


if __name__ == "__main__":
    main()
