"""Turn the rendered frames into animated WebP for the README, with a still of each for visitors who prefer less motion.

    python scripts/render/encode.py [name ...]        # names may be prefixes: hero, footer-noon, key-
"""
from __future__ import annotations
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from daypart import PARTS  # noqa: E402
WORK, OUT = ROOT / "preview" / "render", ROOT / "assets" / "films"
FONT = str(ROOT / "scripts" / "fonts" / "Poppins-SemiBold.ttf")
INK = {"dark": "#F0F3FA", "light": "#1F2328"}          # key names stand on the page itself

# folder prefix: (milliseconds per frame, quality, corner radius, frame of the still)
SPEC = {"rooftop-night": (85, 42, 40, 36), "rooftop-midnight": (85, 46, 40, 36),       # fireworks change the light on everything
        "hero": (62, 43, 30, 7), "rooftop": (85, 58, 40, 36), "world": (80, 34, 30, 0), "arcade": (75, 42, 34, 6), "portfolio": (75, 25, 30, 0), "footer": (75, 22, 26, 4),
        "title-": (70, 78, 0, 35), "key-": (80, 78, 0, 24), "contact-": (75, 76, 26, 2),
        "ultimatecraft": (85, 33, 26, 6), "periodictable": (85, 38, 26, 18), "rackup": (85, 42, 26, 6), "attendtrack": (85, 60, 26, 6), "frontlit": (85, 52, 26, 2), "": (85, 64, 26, 6)}
RESTING = ("attendtrack", "taskflow", "frontlit", "default")          # the camera stands still, so only what moves is stored


def spec(name: str):
    return next(v for k, v in SPEC.items() if name.startswith(k))


# colour grade of the studio films: (red, green, blue gain), (colour and strength of light falling from the top)
# gentle on purpose: saffron, white and green must stay saffron, white and green at every hour
GRADE = {"sunrise": ((1.06, .97, .95), ("#FF9A60", .18)), "day": ((1, 1, 1), ("#FFFFFF", 0)), "noon": ((1.05, 1.05, 1.0), ("#FFF6C8", .14)), "afternoon": ((1.06, .99, .90), ("#FFC060", .16)),
         "evening": ((1.06, .97, .96), ("#FF8A40", .10)), "night": ((1, 1, 1), ("#FFFFFF", 0)), "midnight": ((.90, .88, .90), ("#1C2C90", .03))}
# behind the ribbons of the footer, top to bottom: the dark of the studio, warmed or cooled by the hour
BACK = {"sunrise": ("#1C1418", "#2A1C1A"), "day": ("#10141D", "#1C2434"), "noon": ("#10141D", "#1C2434"), "afternoon": ("#171310", "#2A2018"),
        "evening": ("#140F1A", "#2A1A1C"), "night": ("#0C101A", "#161E30"), "midnight": ("#06080E", "#0E1420")}


def graded(im: Image.Image, part: str, strength: float = 1.0) -> Image.Image:
    gain, (light, amount) = GRADE[part]
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    a = a * (1 + (np.array(gain, np.float32) - 1) * strength)
    fall = np.linspace(1, .15, a.shape[0], dtype=np.float32)[:, None, None] * amount * strength
    a = 1 - (1 - np.clip(a, 0, 1)) * (1 - fall * np.array([int(light[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32))
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).convert("RGBA")


def on_sky(im: Image.Image, part: str) -> Image.Image:
    top, low = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) for c in BACK[part])
    k = np.linspace(0, 1, im.height, dtype=np.float32)[:, None, None]
    sky = Image.fromarray(np.broadcast_to(top + (low - top) * k, (im.height, im.width, 3)).astype(np.uint8)).convert("RGBA")
    sky.alpha_composite(im)
    return graded(sky, part, .6)


def settled(frames: list, slack: int = 5) -> list:
    """Keep a block of pixels as it was until it really changes, so that parts at rest are stored once."""
    out, last = [], None
    for f in frames:
        a = np.asarray(f.convert("RGB"), np.int16)
        if last is not None:
            d = np.abs(a - last).max(2)
            h, w = (n - n % 8 for n in d.shape)
            still = d[:h, :w].reshape(h // 8, 8, w // 8, 8).max((1, 3)) <= slack
            keep = np.zeros(d.shape, bool)
            keep[:h, :w] = np.kron(still, np.ones((8, 8), bool)).astype(bool)
            a = np.where(keep[..., None], last, a)
        last = a
        out.append(Image.fromarray(a.astype(np.uint8)).convert("RGBA"))
    return out


def bloom(im: Image.Image) -> Image.Image:
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    sky = np.linspace(1, 0, a.shape[0], dtype=np.float32)[:, None, None] > .42                 # not the screens on the table
    lit = Image.fromarray((np.clip((a - .45) / .55, 0, 1) * a * sky * 255).astype(np.uint8))
    glow = sum(np.asarray(lit.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255 * k for r, k in ((3, .55), (10, .6), (28, .5)))
    return Image.fromarray(((1 - (1 - a) * (1 - np.clip(glow, 0, 1))) * 255).astype(np.uint8)).convert("RGBA")


def lay(im: Image.Image, picture: Image.Image, at, k: float) -> Image.Image:
    """Put a picture on a dark screen in the scene, in perspective; what the glass reflects stays on top."""
    (w, h), z = picture.size, 3
    rows, want = [], []
    for (u, v), (x, y) in zip(((0, 0), (w, 0), (w, h), (0, h)), [(p[0] * z, p[1] * z) for p in at]):
        rows += [(x, y, 1, 0, 0, 0, -u * x, -u * y), (0, 0, 0, x, y, 1, -v * x, -v * y)]
        want += [u, v]
    co = np.linalg.solve(np.array(rows, float), np.array(want, float))
    big = (im.width * z, im.height * z)
    pic = picture.convert("RGBA").transform(big, Image.PERSPECTIVE, tuple(co), Image.BICUBIC).resize(im.size, Image.LANCZOS)
    a, p = np.asarray(im.convert("RGB"), np.float32) / 255, np.asarray(pic, np.float32) / 255
    return Image.fromarray((np.clip(1 - (1 - a) * (1 - np.clip(p[..., :3] * k, 0, 1) * p[..., 3:]), 0, 1) * 255 + .5).astype(np.uint8)).convert("RGBA")


def screens(frames: list, part: str) -> list:
    """The projects on the laptop, one fading into the next, and the portrait in letters on the display."""
    at = json.loads((WORK / "screens.json").read_text())
    k, n = {"evening": .95, "night": .86, "midnight": .8}.get(part, 1), len(frames)
    shots = [ImageOps.fit(Image.open(ROOT / "assets" / "source" / "shots" / f"{s}.jpg").convert("RGB"), (1280, 800), Image.LANCZOS) for s in ("task-1", "craft-1", "periodic-1")]
    out = []
    for i, f in enumerate(frames):
        q = i / n * len(shots)
        a, fade = int(q), min(1, max(0, (q % 1 - .9) * 10))
        out.append(lay(lay(f, Image.blend(shots[a], shots[(a + 1) % len(shots)], fade), at["laptop"], k), Image.open(WORK / "ascii" / f"{i:03d}.png"), at["ascii"], k))
    return out


def corners(size, r):
    k = 4
    m = Image.new("L", (size[0] * k, size[1] * k))
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] * k - 1, size[1] * k - 1), r * k, fill=255)
    return m.resize(size, Image.LANCZOS)


# widest a film is stored: half as much again as the page shows it, for sharp screens, so the whole page stays under its budget
WIDE = {"hero": 960, "portfolio": 960, "world": 960, "arcade": 960, "rooftop": 640, "periodictable": 624}


def save(name: str, frames: list, ms: int, q: int, still: int):
    OUT.mkdir(parents=True, exist_ok=True)
    wide = WIDE.get(name.split("-")[0], 9999)
    if frames[0].width > wide:
        size = (wide, round(frames[0].height * wide / frames[0].width / 2) * 2)
        frames = [f.resize(size, Image.LANCZOS) for f in frames]
    # frames that stand alone: all of a key, a title or the footer (its silk turns blocky otherwise), one in nine of a film, none of the rooftop, which mostly rests
    keys = dict(kmin=0, kmax=0) if name.startswith(("key", "title")) else dict(kmin=0, kmax=1) if name.startswith("footer") else dict(kmin=199, kmax=200) if name.startswith(("rooftop", *RESTING)) else dict(kmin=0, kmax=9)
    frames[0].save(OUT / f"{name}.webp", save_all=True, append_images=frames[1:], duration=ms, loop=0, quality=q, method=4, minimize_size=False, **keys)
    frames[still % len(frames)].save(OUT / f"{name}-still.webp", quality=84, method=6)
    return f"{name}.webp {len(frames)} frames, {(OUT / f'{name}.webp').stat().st_size / 1e6:.2f} MB"


def key_label(name: str) -> str:
    from poster.work import ROWS
    r, i = map(int, name[4:6])
    return ROWS[r][1][i][1]


def edged(im: Image.Image, pad: int = 8) -> Image.Image:
    k = (im.width - 2 * pad) / im.width
    small = im.resize((im.width - 2 * pad, round(im.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", im.size)
    out.paste(small, (pad, (im.height - small.height) // 2))
    return out


def load(folder: str) -> list:
    return [Image.open(f).convert("RGBA") for f in sorted((WORK / folder).glob("*.png"))]


def jobs(wanted) -> list[tuple[str, str]]:
    """(name of the film, folder with its frames). Studio films use one render, then a grade for the hour."""
    out = []
    for d in sorted(p.name for p in WORK.iterdir() if p.is_dir() and p.name not in ("portrait", "game", "sprites", "world-text", "desk", "mirror", "rooftop", "hero", "kit", "app", "table") and any(p.glob("*.png"))):
        if d.startswith(("hero-", "rooftop-", "key-", "title-")):
            out.append((d, d))
        elif not d.endswith("-lit"):
            for part in PARTS:
                out.append((f"{d}-{part}", d))
    return [j for j in out if not wanted or any(j[0].startswith(w) for w in wanted)]


def encode(job):
    name, folder = job
    ms, q, radius, still = spec(name)
    frames, part = load(folder), name.rsplit("-", 1)[1]
    if name.startswith("title-"):
        return [save(name, frames, ms, q, still)]
    if not name.startswith("key-"):
        if name.startswith("hero-"):                        # moving water is expensive; the page shows it about 860 wide
            frames = [f.resize((1120, 525), Image.LANCZOS) for f in frames]
        elif name.startswith("rooftop-"):                    # the camera stands still, so only what moves is stored
            if part in ("night", "midnight"):                 # lamps and fireworks bloom, as in a real camera
                frames = [bloom(f) for f in frames]
            frames = settled(screens(frames, part))
        elif name.startswith("footer-"):
            frames = [on_sky(f, part).resize((960, 360), Image.LANCZOS) for f in frames]
        else:
            if name.startswith("portfolio-"):
                frames = [f.resize((1120, 525), Image.LANCZOS) for f in frames]
            if name.startswith("world-"):                      # thousands of stars; the page shows it about 860 wide
                frames = [f.resize((1120, 472), Image.LANCZOS) for f in frames]
            frames = [graded(f, part, .35 if name.startswith("world-") else 1) for f in frames]
            if name.startswith(RESTING):
                frames = settled(frames)
        mask = corners(frames[0].size, radius)
        for f in frames:
            f.putalpha(mask)
        if radius == 26 and not name.startswith("footer-"):                                     # these stand side by side on the page: leave a clear edge
            frames = [edged(f) for f in frames]
        return [save(name, frames, ms, q, still)]
    done, label = [], key_label(name)
    for mode, ink in INK.items():
        out = []
        size = 27
        while ImageFont.truetype(FONT, size).getlength(label) > 236:
            size -= 1
        for f in frames:
            im = Image.new("RGBA", (240, 244))
            im.paste(f, (0, 0))
            ImageDraw.Draw(im).text((120, 224), label, font=ImageFont.truetype(FONT, size), fill=ink, anchor="mm")
            out.append(im)
        done.append(save(f"{name}-{mode}", out, ms, q, still))
    return done


if __name__ == "__main__":
    # one process per film, but not one per core: every one of them holds all its frames in memory
    with ProcessPoolExecutor(8) as pool:
        for lines in pool.map(encode, jobs(sys.argv[1:])):
            print("\n".join(lines), flush=True)
