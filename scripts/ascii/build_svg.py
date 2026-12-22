"""Stage 4 + orchestrator: ASCII grid -> animated portrait SVG (dark/light) + GIF fallback.

    python scripts/ascii/build_svg.py                    # whole pipeline, one command
    python scripts/ascii/build_svg.py --skip-pipeline    # only re-render SVG/GIF from _work/ascii
    python scripts/ascii/build_svg.py --no-gif --no-preview

12 s loop: the head turns slowly from side to side (nearer glyphs swing further) while a soft light passes down.
All animation is CSS keyframes inside the SVG (no JS); prefers-reduced-motion freezes the final frame.
"""
from __future__ import annotations
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from theme import THEMES, MONO, NAME  # noqa: E402
from svgkit import esc  # noqa: E402
from poster.common import PAL, BASE_CSS  # noqa: E402
from poster.solid import slab  # noqa: E402

WORK = HERE / "_work"
ASCII = WORK / "ascii"
OUT = ROOT / "assets" / "ascii"
PREVIEW = ROOT / "preview"

T = 12.0
CW, LH, FS = 6.0, 10.0, 10
PX, Y0 = 20, 92


def read_grid(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").split("\n")


def txt(x, y, s, cls="", length=None):
    tl = f' textLength="{length:.1f}" lengthAdjust="spacing"' if length else ""
    return f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}"{tl}>{esc(s)}</text>'


def build(mode: str) -> str:
    c = THEMES[mode]
    meta = json.loads((ASCII / "meta.json").read_text())
    cols, rows = meta["cols"], meta["rows"]
    base = read_grid(ASCII / f"base-{mode}.txt")
    W, ph = int(cols * CW + 2 * PX), rows * LH
    H, PAD = int(ph + 48), 24                       # the picture starts PAD above the first row

    # relief: glyphs are sorted into shells by their distance from the face, and nearer shells swing further,
    # so the head seems to turn from side to side
    def shell(r, k):
        d = math.hypot((k - cols * .47) / (cols * .5), (r - rows * .36) / (rows * .62))
        return 0 if d < .34 else 1 if d < .62 else 2 if d < .85 else 3

    def rows_of(keep):
        out = ""
        for r, line in enumerate(base):
            s = "".join(ch if keep(r, k) else " " for k, ch in enumerate(line))
            if s.strip():
                out += txt(PX, Y0 + (r + 1) * LH - 2, s, length=cols * CW)
        return out

    shells = "".join(f'<g class="sw" style="--a:{amp}px" fill="url(#ink)">{rows_of(lambda r, k, n=n: shell(r, k) == n)}</g>' for n, amp in ((3, 0), (2, 2), (1, 4), (0, 6)))
    back = "".join(f'<g class="sw" style="--a:{-1.6 * k:.1f}px"><use href="#fs" x="{k * 1.5:.1f}" y="{k * 1.5:.1f}" fill="{c["depth"]}" opacity="{.75 - k * .17:.2f}"/></g>' for k in (3, 2, 1))
    style = (f"text{{font-family:{MONO};font-size:{FS}px;white-space:pre}}"
             f"@keyframes sw{{0%,100%{{transform:translateX(calc(var(--a) * -1))}}50%{{transform:translateX(var(--a))}}}}.sw{{animation:sw {T:g}s ease-in-out infinite}}"
             f"@keyframes be{{0%,10%{{transform:translateY(0);opacity:0}}20%{{opacity:1}}80%{{opacity:1}}90%,100%{{transform:translateY({ph + 60:.0f}px);opacity:0}}}}.be{{opacity:0;animation:be {T:g}s ease-in-out infinite}}"
             "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")
    beam = (f'<g class="be"><rect x="{PX - 4}" y="{Y0 - 70}" width="{cols * CW + 8}" height="70" fill="url(#glow)"/></g>')
    desc = f"Portrait of {NAME} drawn in text characters, turning slowly from side to side"
    defs = (f'<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["accent"]}" stop-opacity="0"/><stop offset="1" stop-color="{c["accent"]}" stop-opacity=".22"/></linearGradient>'
            f'<linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="80" y1="{Y0}" x2="{W - 60}" y2="{Y0 + ph}"><stop offset="0" stop-color="{c["accent"]}"/><stop offset=".4" stop-color="{c["text"]}"/>'
            f'<stop offset=".68" stop-color="{c["text"]}"/><stop offset="1" stop-color="{c["second"]}"/></linearGradient>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 {Y0 - PAD} {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(desc)}">'
            f'<title>{esc(desc)}</title><defs>{defs}<g id="fs">{rows_of(lambda r, k: True)}</g></defs><style>{BASE_CSS}{style}</style>'
            f'{slab(0, Y0 - PAD, W, H, PAL[mode], 12, 26)}{back}{shells}{beam}</svg>')


# ------------------------------------------------------------------ gif + previews
def make_gif(svg: Path, gif: Path, mode: str, fps=4, width=320):
    from PIL import Image
    from snap import snapshots
    tmp = WORK / "gif"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    n = int(T * fps)
    files = [tmp / f"{i:03d}.png" for i in range(n)]
    snapshots(svg, [i / fps for i in range(n)], files, scheme=mode, scale=width / 616, size=(616, 628), bg="#0D1117")
    imgs = [Image.open(f).convert("RGB") for f in files]
    pal_src = Image.new("RGB", (imgs[0].width, imgs[0].height * 4))
    for k, i in enumerate((0, n // 6, n // 3, n // 2)):
        pal_src.paste(imgs[i], (0, k * imgs[0].height))
    pal = pal_src.quantize(colors=20, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    frames = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0, optimize=True, disposal=1)
    gs = shutil.which("gifsicle")
    if gs:
        subprocess.run([gs, "-O3", "--lossy=20", "-b", str(gif)], check=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"gif: {gif.name} {gif.stat().st_size / 1024:.0f} KB" + ("" if gs else " (gifsicle not found, Pillow-optimised only)"))


def previews(svgs: dict[str, Path]):
    from snap import snapshots
    PREVIEW.mkdir(exist_ok=True)
    for mode, svg in svgs.items():
        times = [0.5, 2.0, 2.65, 4.2, 8.0]
        snapshots(svg, times, [PREVIEW / f"portrait-{mode}-{t:g}s.png" for t in times], scheme=mode)
        snapshots(svg, [8.0], [PREVIEW / f"portrait-{mode}-reduced.png"], scheme=mode, reduced_motion=True)
    print("previews ->", PREVIEW)


def run_pipeline():
    for step in ("prep.py", "frames_to_ascii.py"):
        subprocess.run([sys.executable, str(HERE / step)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-pipeline", action="store_true")
    ap.add_argument("--no-gif", action="store_true")
    ap.add_argument("--no-preview", action="store_true")
    a = ap.parse_args()
    if not a.skip_pipeline:
        run_pipeline()
    OUT.mkdir(parents=True, exist_ok=True)
    svgs = {}
    for mode in ("dark", "light"):
        p = OUT / f"portrait-{mode}.svg"
        p.write_text(build(mode), encoding="utf-8")
        kb = p.stat().st_size / 1024
        print(f"svg: {p.name} {kb:.0f} KB")
        if kb > 500:
            raise SystemExit(f"{p.name} is {kb:.0f} KB (> 500 KB budget): reduce scramble variants or grid size")
        svgs[mode] = p
    if not a.no_preview:
        previews(svgs)
    if not a.no_gif:
        make_gif(svgs["dark"], OUT / "portrait.gif", "dark")


if __name__ == "__main__":
    main()
