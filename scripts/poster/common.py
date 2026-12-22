"""Design system + SVG helpers shared by every poster asset."""
from __future__ import annotations
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import typo  # noqa: E402,F401
from svgkit import esc  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"

# The four colours of the profile. Everything else below is a tint of one of them.
SAFFRON, WHITE, GREEN, NAVY = "#FF671F", "#FFFFFF", "#046A38", "#06038D"

# page: GitHub's own background; card / line: panel fill and hairlines; ink / muted: text;
# leaf: the green for thin strokes and text (India green itself is too dark to read on navy)
PAL = {
    "dark": dict(page="#0D1117", card=NAVY, line="#3F3CC0", ink=WHITE, muted="#C9C8F2", saffron=SAFFRON, leaf="#35B878", green=GREEN, navy=NAVY),
    "light": dict(page=WHITE, card=WHITE, line="#C4C3E6", ink=NAVY, muted="#4A4886", saffron=SAFFRON, leaf=GREEN, green=GREEN, navy=NAVY),
}
MODES = ("dark", "light")
REDUCE = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
EPS = 0.01


def pct(t: float, total: float) -> str:
    v = max(0.0, min(100.0, t / total * 100))
    return (f"{v:.3f}".rstrip("0").rstrip(".") or "0") + "%"


def kf(name: str, total: float, points: list[tuple[float, str]]) -> str:
    """@keyframes from [(seconds, 'css props'), ...]; duplicate offsets are nudged apart."""
    out, last = [], -1.0
    for t, props in points:
        p = max(t, last + EPS * 0.05) if t <= last else t
        out.append(f"{pct(p, total)}{{{props}}}")
        last = p
    return f"@keyframes {name}{{{''.join(out)}}}"


def window_pts(a: float, b: float, total: float, on: str, off: str, fade: float = 0.0):
    """Points for 'off until a, on in [a,b], off after b' (fade>0 -> soft edges)."""
    pts = [(0, off)]
    if a > fade:
        pts += [(a - fade, off)]
    pts += [(a, on), (b, on)]
    if b + fade < total:
        pts += [(b + fade, off)]
    pts += [(total, off)]
    return pts


def doc(w: int, h: int, body: str, css: str = "", defs: str = "", label: str = "", pad_y: int = 0) -> str:
    """pad_y adds breathing room top and bottom so bobbing elements are never clipped by the viewBox."""
    if pad_y:
        body, h = f'<g transform="translate(0 {pad_y})">{body}</g>', h + 2 * pad_y
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title><defs>{defs}</defs><style>{css}{REDUCE}</style>{body}</svg>')


def lin_grad(gid: str, stops: list[tuple[float, str]], x1=0, y1=0, x2=1, y2=0, extra="") -> str:
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {extra}>{s}</linearGradient>'


def cham(x: float, y: float, w: float, h: float, cut: float = 18) -> str:
    """Panel outline: a rectangle with its top-right and bottom-left corners clipped."""
    return f"M{x} {y} H{x + w - cut} L{x + w} {y + cut} V{y + h} H{x + cut} L{x} {y + h - cut}Z"


def wheel(cx: float, cy: float, r: float, color: str, sw: float = 1.0, lit: int = 24, off: str = "") -> str:
    """24-spoke wheel. Spokes are tapered; with `lit` < 24 the remaining ones use the `off` colour (a 24-step gauge)."""
    out = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{off or color}" stroke-width="{r * .055 * sw:.2f}"/>'
    for k in range(24):
        col = color if k < lit else off
        a = f'rotate({k * 15} {cx} {cy})'
        b = r * .022 * sw
        out += (f'<path d="M{cx} {cy - r * .16:.2f} L{cx + b:.2f} {cy - r * .5:.2f} L{cx} {cy - r * .95:.2f} L{cx - b:.2f} {cy - r * .5:.2f}Z" fill="{col}" transform="{a}"/>'
                f'<circle cx="{cx}" cy="{cy - r * .94:.2f}" r="{r * .024 * sw:.2f}" fill="{col}" transform="rotate({k * 15 + 7.5} {cx} {cy})"/>')
    return out + f'<circle cx="{cx}" cy="{cy}" r="{r * .13:.2f}" fill="{color}"/>'


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    kb = len(text.encode()) / 1024
    print(f"  {path.relative_to(ROOT)}  {kb:.0f} KB")


def rng(seed: int) -> random.Random:
    return random.Random(seed)


def icon(name: str, x: float, y: float, size: float, fill: str, extra: str = "") -> str:
    """simple-icons glyph (24x24 box) placed at x,y with the given size."""
    import json
    data = json.loads((Path(__file__).resolve().parents[1] / "icons.json").read_text(encoding="utf-8"))
    s = size / 24
    return f'<path d="{data[name]["path"]}" transform="translate({x:.1f} {y:.1f}) scale({s:.4f})" fill="{fill}" {extra}/>'


def icon_hex(name: str) -> str:
    import json
    data = json.loads((Path(__file__).resolve().parents[1] / "icons.json").read_text(encoding="utf-8"))
    return "#" + data[name]["hex"]
