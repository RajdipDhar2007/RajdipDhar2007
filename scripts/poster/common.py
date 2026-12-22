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
    "dark": dict(dark=True, page="#0D1117", face="#10143C", side="#3442D9", deep="#0A0D30", rim="#4A59F5", cap="#1C2470", line="#2C3796",
                 ink="#F7F8FF", muted="#B9C2F5", pearl="#FFFFFF", saffron="#FF7A2B", leaf="#12DE8C", indigo="#5468FF", shadow="#02030C", shade=.5,
                 sky0="#070A28", sky1="#2B31B4", type=("#FF8A3C", "#FFFFFF", "#2BF0A0"), body=("#FFC9A3", "#FFFFFF", "#A9F9D6"), edge="#3E4CF0", warm="#FF9A55", icons=("#FFFFFF", "#FFFFFF", "#FFFFFF")),
    # only for what stands directly on a white page (titles, chart, labels); panels are dark screens in both themes, see screen()
    "light": dict(dark=False, page="#FFFFFF", face="#F4F6FF", side="#AEB8FF", deep="#8A97F5", rim="#FFFFFF", cap="#FFFFFF", line="#CDD4FF",
                  ink="#12185F", muted="#454E93", pearl="#E9ECFF", saffron="#FF671F", leaf="#08A869", indigo="#3542F0", shadow="#3A46A8", shade=.22,
                  sky0="#F4F6FF", sky1="#C9D1FF", type=("#F25A05", "#1D27D6", "#009A5E"), body=("#B8430A", "#1A2191", "#00704A"), edge="#B7C0FF", warm="#D14E06", icons=("#FFFFFF", "#FFFFFF", "#FFFFFF")),
}


def screen(mode: str) -> dict:
    """Palette of a panel: a lit dark screen, whatever the page behind it looks like."""
    return PAL["dark"]


MODES = ("dark", "light")
# shared slow movements: a band of light across lettering, a pool of light drifting over panels
BASE_CSS = ("@keyframes swp{0%,30%{transform:translateX(0)}75%,100%{transform:translateX(1000px)}}.swp{animation:swp 6s ease-in-out infinite}"
            "@keyframes dri{0%,100%{transform:translateX(0)}50%{transform:translateX(var(--go))}}.dri{animation:dri 11s ease-in-out infinite}"
            "@keyframes trc{to{stroke-dashoffset:-100}}.trc{animation:trc 7s linear infinite}"
            "@keyframes enr{to{stroke-dashoffset:-60}}.enr{animation:enr 3.2s linear infinite}"
            "@keyframes ink{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}.inkd{stroke-dasharray:1 1;animation:ink 1.3s cubic-bezier(.5,0,.2,1) both}"
            "@keyframes sid{from{opacity:0}}.sid{animation:sid .8s ease-out both}")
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
