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

# Saffron, white, green and navy, softened: low saturation and no pure white or pure navy, so a full page stays easy on the eyes.
# page: GitHub's own background; face / side / deep / rim: a solid's front, its edge, the far end of the edge, the lit outline;
# edge: side of lettering; warm: saffron for small text; icons: keycap glyphs; cap: keycap top; pearl: the "white" of solid objects; ink / muted: text; line: grooves and hairlines
PAL = {
    "dark": dict(dark=True, page="#0D1117", face="#182036", side="#33406A", deep="#141B30", rim="#3A4771", cap="#26314F", line="#303C61",
                 ink="#DEE3F0", muted="#9DA8C6", pearl="#C9D0E3", saffron="#E3A078", leaf="#7FBCA0", indigo="#6877B8", shadow="#04060C", shade=.45,
                 sky0="#121A30", sky1="#2D3768", type=("#EDBF9F", "#E4E7F1", "#A5D3BD"), body=("#F0CDB3", "#E4E7F1", "#B4DCC9"), edge="#5563A3", warm="#E3A078", icons=("#EBAE88", "#A3B0E6", "#92CDB2")),
    "light": dict(dark=False, page="#FFFFFF", face="#F3F5FB", side="#C3CBE2", deep="#A4AFD0", rim="#FFFFFF", cap="#FBFCFF", line="#D5DBEC",
                  ink="#333B68", muted="#626B92", pearl="#E9ECF6", saffron="#DC9063", leaf="#5FA286", indigo="#7C8AC6", shadow="#5B6794", shade=.22,
                  sky0="#F1F3FA", sky1="#CFD7EE", type=("#C97B4F", "#4A5590", "#468A6E"), body=("#9A522D", "#3A4478", "#2B6B51"), edge="#B9C3E4", warm="#A85C35", icons=("#C9774A", "#6473B8", "#4A9175")),
}
MODES = ("dark", "light")
# shared slow movements: a band of light across lettering, a pool of light drifting over panels
BASE_CSS = ("@keyframes swp{0%,30%{transform:translateX(0)}75%,100%{transform:translateX(1000px)}}.swp{animation:swp 9s ease-in-out infinite}"
            "@keyframes dri{0%,100%{transform:translateX(0)}50%{transform:translateX(var(--go))}}.dri{animation:dri 18s ease-in-out infinite}")
BASE_DEFS = ('<linearGradient id="shine"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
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
            f'<title>{esc(label)}</title><defs>{BASE_DEFS}{defs}</defs><style>{BASE_CSS}{css}{REDUCE}</style>{body}</svg>')


def lin_grad(gid: str, stops: list[tuple[float, str]], x1=0, y1=0, x2=1, y2=0, extra="") -> str:
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {extra}>{s}</linearGradient>'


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
