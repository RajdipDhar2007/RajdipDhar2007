"""Stage 4 + orchestrator: ASCII grid -> animated portrait SVG (dark/light) + GIF fallback.

    python scripts/ascii/build_svg.py                    # whole pipeline, one command
    python scripts/ascii/build_svg.py --skip-pipeline    # only re-render SVG/GIF from _work/ascii
    python scripts/ascii/build_svg.py --no-gif --no-preview

12 s loop: a scan decodes the picture from noise, then the head turns (nearer glyphs swing further) under passing light.
All animation is CSS keyframes inside the SVG (no JS); prefers-reduced-motion freezes the final frame.
"""
from __future__ import annotations
import argparse
import json
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from theme import THEMES, MONO, NAME  # noqa: E402
from svgkit import esc  # noqa: E402
from poster.common import BASE_CSS, screen  # noqa: E402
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
    c, pal = THEMES[mode], screen(mode)
    meta = json.loads((ASCII / "meta.json").read_text())
    cols, rows = meta["cols"], meta["rows"]
    base, rnd = read_grid(ASCII / "base-dark.txt"), random.Random(2007)
    W, ph = int(cols * CW + 2 * PX), rows * LH
    H, PAD, top = int(ph + 48), 24, Y0 - 24          # the picture starts PAD above the first row
    at = lambda r: .5 + 2.6 * r / rows  # noqa: E731    the scan passes row r at this second of every loop

    # relief: glyphs are sorted into shells by their distance from the face, and nearer shells swing further
    def shell(r, k):
        d = math.hypot((k - cols * .47) / (cols * .5), (r - rows * .36) / (rows * .62))
        return 0 if d < .34 else 1 if d < .62 else 2 if d < .85 else 3

    def rows_of(keep, cls=""):
        out = ""
        for r, line in enumerate(base):
            s = "".join(ch if keep(r, k) else " " for k, ch in enumerate(line))
            if s.strip():
                tag = txt(PX, Y0 + (r + 1) * LH - 2, s, cls, cols * CW)
                out += tag.replace("<text ", f'<text style="animation-delay:{at(r):.2f}s" ', 1) if cls else tag
        return out

    noise = ""                                       # what the scan leaves behind for a moment: the row before it is decoded
    for r, line in enumerate(base):
        if line.strip():
            for n, col in enumerate((c["second"], c["accent"])):
                s = "".join(rnd.choice("#$%01{}<>/\\") if ch != " " and rnd.random() < .85 else " " for ch in line)
                noise += txt(PX, Y0 + (r + 1) * LH - 2, s, "nz", cols * CW).replace("<text ", f'<text fill="{col}" style="animation-delay:{at(r) + n * .11:.2f}s" ', 1)
    shells = "".join(f'<g class="sw" style="--a:{amp}px" fill="url(#ink)">{rows_of(lambda r, k, n=n: shell(r, k) == n, "rw")}</g>' for n, amp in ((3, 0), (2, 3), (1, 6), (0, 9)))
    back = "".join(f'<g class="sw" style="--a:{-2 * k:.1f}px"><use href="#fs" x="{k * 1.6:.1f}" y="{k * 1.6:.1f}" fill="{c["depth"]}" opacity="{.7 - k * .2:.2f}"/></g>' for k in (2, 1))
    glint = f'<g class="gli"><use href="#fs" fill="{c["accent"]}"/></g><g class="gli" style="animation-delay:-3s"><use href="#fs" fill="{c["second"]}"/></g>'
    x0, x1, y0, y1, L = 14, W - 28, top + 14, top + H - 28, 30
    hud = (f'<path class="hud" d="M{x0} {y0 + L} V{y0} H{x0 + L} M{x1 - L} {y0} H{x1} V{y0 + L} M{x1} {y1 - L} V{y1} H{x1 - L} M{x0 + L} {y1} H{x0} V{y1 - L}" fill="none" stroke="{c["accent"]}" stroke-width="3.500" stroke-linecap="round" stroke-linejoin="round"/>')
    rx, ry = W - 82, top + 72
    radar = (f'<g fill="none" stroke="{c["second"]}"><circle cx="{rx}" cy="{ry}" r="34" stroke-width="2"/><circle cx="{rx}" cy="{ry}" r="20" opacity=".5"/><circle cx="{rx}" cy="{ry}" r="7" opacity=".5"/><path d="M{rx - 34} {ry} h68 M{rx} {ry - 34} v68" opacity=".4"/></g>'
             f'<g class="rad" style="transform-origin:{rx}px {ry}px"><path d="M{rx} {ry} L{rx} {ry - 34} A34 34 0 0 1 {rx + 28} {ry - 19}Z" fill="{c["second"]}" opacity=".55"/></g><circle class="hud" cx="{rx - 13}" cy="{ry - 9}" r="3.500" fill="{c["accent"]}"/><circle class="hud" cx="{rx + 11}" cy="{ry + 15}" r="3" fill="#fff" style="animation-delay:-.6s"/>')
    rain = "".join(f'<g class="rn" style="animation-delay:-{rnd.uniform(0, 5):.1f}s;animation-duration:{rnd.uniform(3.5, 6):.1f}s" fill="{c["second"] if k % 2 else c["depth"]}">' + "".join(f'<text x="{x}" y="{top - 120 + q * 14}" opacity="{.2 + q * .1:.1f}">{rnd.choice("01")}</text>' for q in range(8)) + "</g>" for k, x in enumerate((30, 48, 66, 92, W - 60, W - 84, W - 108)))
    style = (f"text{{font-family:{MONO};font-size:{FS}px;white-space:pre}}.nz{{opacity:0;animation:nz {T:g}s linear infinite}}.rw{{animation:rw {T:g}s linear infinite both}}"
             f"@keyframes nz{{0%{{opacity:0}}.1%,{100 * .11 / T:.2f}%{{opacity:1}}{100 * .12 / T:.2f}%,100%{{opacity:0}}}}@keyframes rw{{0%,{100 * .2 / T:.2f}%{{opacity:0}}{100 * .21 / T:.2f}%,100%{{opacity:1}}}}"
             f"@keyframes sw{{0%,100%{{transform:translateX(calc(var(--a) * -1))}}50%{{transform:translateX(var(--a))}}}}.sw{{animation:sw {T / 2:g}s ease-in-out infinite}}"
             f"@keyframes be{{0%{{transform:translateY(0);opacity:0}}{100 * .4 / T:.2f}%{{transform:translateY(0);opacity:0}}{100 * .5 / T:.2f}%{{opacity:1}}{100 * 3.1 / T:.2f}%{{transform:translateY({ph:.0f}px);opacity:1}}{100 * 3.3 / T:.2f}%,100%{{transform:translateY({ph:.0f}px);opacity:0}}}}.be{{opacity:0;animation:be {T:g}s linear infinite}}"
             "@keyframes gli{0%{clip-path:inset(0 100% 0 0);opacity:1}45%{clip-path:inset(0 0 0 88%);opacity:1}46%,100%{clip-path:inset(0 0 0 100%);opacity:0}}.gli{opacity:0;animation:gli 6s ease-in-out infinite}"
             "@keyframes hud{0%,100%{opacity:.35}50%{opacity:1}}.hud{animation:hud 1.2s ease-in-out infinite}@keyframes rad{to{transform:rotate(360deg)}}.rad{animation:rad 2.4s linear infinite}"
             f"@keyframes rn{{to{{transform:translateY({H + 140}px)}}}}.rn{{animation:rn 4s linear infinite}}"
             "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")
    beam = f'<g class="be"><rect x="4" y="{Y0 - 90}" width="{W - 20}" height="90" fill="url(#glow)"/><rect x="4" y="{Y0 - 2}" width="{W - 20}" height="4" fill="#fff"/></g>'
    desc = f"Portrait of {NAME} drawn in text characters: a scan decodes it from noise, then the head turns from side to side"
    defs = (f'<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["accent"]}" stop-opacity="0"/><stop offset="1" stop-color="{c["accent"]}" stop-opacity=".6"/></linearGradient><clipPath id="pc"><rect x="2" y="{top + 2}" width="{W - 16}" height="{H - 16}" rx="24"/></clipPath>'
            f'<linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="120" y1="{Y0}" x2="{W - 120}" y2="{Y0 + ph}"><stop offset=".05" stop-color="#FF9A55"/><stop offset=".38" stop-color="#fff"/><stop offset=".6" stop-color="#fff"/><stop offset=".95" stop-color="#4DF5AE"/></linearGradient>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 {top} {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(desc)}">'
            f'<title>{esc(desc)}</title><defs>{defs}<g id="fs">{rows_of(lambda r, k: True)}</g></defs><style>{BASE_CSS}{style}</style>'
            f'{slab(0, top, W, H, pal, 14, 26)}<g clip-path="url(#pc)">{rain}<g class="sid" style="animation-delay:2.8s">{back}</g>{shells}{noise}{glint}{beam}</g>{hud}{radar}</svg>')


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
