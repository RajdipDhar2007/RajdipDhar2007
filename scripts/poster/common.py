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
    "dark": dict(dark=True, page="#0D1117", face="#0D111C", side="#23306E", deep="#05070F", rim="#44528C", cap="#1A2350", line="#2A3356",
                 ink="#F7F8FF", muted="#B7BECF", pearl="#FFFFFF", saffron="#FF7A1F", leaf="#17B862", indigo="#3A50C8", shadow="#02030C", shade=.5,
                 sky0="#070A28", sky1="#2B31B4", type=("#FF8A2A", "#FFFFFF", "#2CCB76"), body=("#FFD3B0", "#FFFFFF", "#BFF0D3"), edge="#26357F", warm="#FF9A55", icons=("#FFFFFF", "#FFFFFF", "#FFFFFF")),
    # only for what stands directly on a white page (titles, chart, labels); panels are dark screens in both themes, see screen()
    "light": dict(dark=False, page="#FFFFFF", face="#F4F6FF", side="#AEB8FF", deep="#8A97F5", rim="#FFFFFF", cap="#FFFFFF", line="#CDD4FF",
                  ink="#12185F", muted="#454E93", pearl="#E9ECFF", saffron="#FF671F", leaf="#0A8A48", indigo="#1A2AA8", shadow="#3A46A8", shade=.22,
                  sky0="#F4F6FF", sky1="#C9D1FF", type=("#F25A05", "#1A2AA8", "#04803F"), body=("#B8430A", "#1A2191", "#046A38"), edge="#B7C0FF", warm="#D14E06", icons=("#FFFFFF", "#FFFFFF", "#FFFFFF")),
}


# the ground of the panels through the day (see scripts/daypart.py); dark enough for white text at every hour
GROUND = {
    "sunrise": dict(face="#3B1B34", side="#C4553C", deep="#1D0C1B", rim="#E98A5A", line="#6B3A55", indigo="#A8447A", edge="#7A2C4E", muted="#EBC9CF"),
    "day": dict(face="#0E3A66", side="#2E7FC4", deep="#06203B", rim="#6DB3EC", line="#2F6496", indigo="#2B78C4", edge="#1C5A96", muted="#CFE2F4"),
    "noon": dict(face="#0C4F6B", side="#E0A52A", deep="#08293A", rim="#F3CE6A", line="#2C7C98", indigo="#1B86AC", edge="#0F6A8C", muted="#D2EAF2"),
    "afternoon": dict(face="#46290F", side="#C9822A", deep="#241407", rim="#E9B25E", line="#7A5426", indigo="#94601E", edge="#7A4A14", muted="#EFD9B8"),
    "evening": dict(face="#33153E", side="#8A3C8A", deep="#180820", rim="#D9667A", line="#5E3470", indigo="#8C3FA0", edge="#5E2A78", muted="#E2C8E4"),
    "night": dict(),
    "midnight": dict(face="#06070F", side="#1A1F44", deep="#020308", rim="#2E3768", line="#1C2242", indigo="#232B74", edge="#1A2260", muted="#9AA3C4"),
}


def screen(mode: str) -> dict:
    """Palette of a panel: a lit dark screen in the colours of the hour, whatever the page behind it looks like."""
    from daypart import current
    return {**PAL["dark"], **GROUND[current()]}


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
