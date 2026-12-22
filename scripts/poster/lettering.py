"""RD Octa: the display lettering of this profile, drawn for it on a 4 x 6 grid with clipped corners.

Every glyph is a list of open strokes, so weight is just stroke-width:

    svg, width = letters("RAJDIP", x=0, y=0, h=80, color="#fff", weight=.2)

y is the top of the capitals, h their height, weight the stroke as a fraction of h. Lower case maps to upper.
"""
from __future__ import annotations
import re

_O = "M1 0 H3 L4 1 V5 L3 6 H1 L0 5 V1Z"
GLYPHS: dict[str, tuple[float, str]] = {
    "A": (4, "M0 6 V1 L1 0 H3 L4 1 V6 M1.5 3.7 H4"), "B": (4, "M0 0 H3 L4 1 V2 L3 3 L4 4 V5 L3 6 H0Z M1.4 3 H3"),
    "C": (4, "M4 0 H1 L0 1 V5 L1 6 H4"), "D": (4, "M0 0 H2.8 L4 1.2 V4.8 L2.8 6 H0Z"), "E": (3.8, "M3.8 0 H1 L0 1 V5 L1 6 H3.8 M1.4 3 H3.4"),
    "F": (3.8, "M3.8 0 H1 L0 1 V6 M1.4 3 H3.4"), "G": (4, "M4 0 H1 L0 1 V5 L1 6 H4 V3.2 H2.2"), "H": (4, "M0 0 V6 M4 0 V6 M0 3 H4"),
    "I": (0, "M0 0 V6"), "J": (3.6, "M3.6 0 V5 L2.6 6 H1 L0 5 V4"), "K": (3.8, "M0 0 V6 M3.8 0 L.8 3 L3.8 6"), "L": (3.6, "M0 0 V5 L1 6 H3.6"),
    "M": (5, "M0 6 V0 L2.5 3 L5 0 V6"), "N": (4, "M0 6 V0 L4 6 V0"), "O": (4, _O), "P": (4, "M0 6 V0 H3 L4 1 V2.7 L3 3.7 H1.4"),
    "Q": (4, _O + " M2.4 4.2 L4.2 6.4"), "R": (4, "M0 6 V0 H3 L4 1 V2.7 L3 3.7 H1.4 M2.3 3.7 L4 6"), "S": (4, "M4 0 H1 L0 1 V2 L1 3 H3 L4 4 V5 L3 6 H0"),
    "T": (4, "M0 0 H4 M2 1.3 V6"), "U": (4, "M0 0 V5 L1 6 H3 L4 5 V0"), "V": (4, "M0 0 V3.6 L2 6 L4 3.6 V0"), "W": (5, "M0 0 V6 L2.5 3 L5 6 V0"),
    "X": (4, "M0 0 L4 6 M4 0 L0 6"), "Y": (4, "M0 0 V1.6 L2 3.4 L4 1.6 V0 M2 3.4 V6"), "Z": (4, "M0 0 H4 V1 L0 5 V6 H4"),
    "0": (4, _O), "1": (1.2, "M0 1.2 L1.2 0 V6"), "2": (4, "M0 0 H3 L4 1 V2 L3 3 H1 L0 4 V6 H4"), "3": (4, "M0 0 H3 L4 1 V2 L3 3 L4 4 V5 L3 6 H0 M1.4 3 H3"),
    "4": (4, "M0 0 V3.7 H4 M4 0 V6"), "5": (4, "M4 0 H0 V2.8 H3 L4 3.8 V5 L3 6 H0"), "6": (4, "M3.6 0 H1 L0 1 V5 L1 6 H3 L4 5 V3.8 L3 2.8 H1.4"),
    "7": (4, "M0 0 H4 V1 L1.6 6"), "8": (4, _O + " M1.4 3 H4"), "9": (4, "M.4 6 H3 L4 5 V1 L3 0 H1 L0 1 V2.2 L1 3.2 H2.6"),
    ",": (.4, "M.4 5.6 L0 7"), ".": (0, "M0 5.6 V6"), "-": (2, "M0 3 H2"), "'": (0, "M0 0 V1.4"), "/": (2.6, "M0 6 L2.6 0"),
    "+": (3, "M0 3 H3 M1.5 1.5 V4.5"), "&": (4, "M4 6 L.8 2 V1 L1.6 0 H2.4 L3 .8 V1.6 L0 4 V5 L1 6 H2.6 L4 4.4"), "?": (4, "M0 0 H3 L4 1 V2 L2 3.4 V4.2 M2 5.6 V6"),
}
SPACE = 2.4


def _layout(text: str, h: float, weight: float, gap: float):
    s, x = h / 6, weight * h / 2
    for ch in text.upper():
        if ch == " ":
            x += SPACE * s
            continue
        w, d = GLYPHS.get(ch, GLYPHS["-"])
        yield x, s, d
        x += w * s + weight * h + gap * h
    yield x - gap * h - weight * h / 2, s, ""


def width(text: str, h: float, weight: float = .15, gap: float = .13) -> float:
    return list(_layout(text, h, weight, gap))[-1][0]


def letters(text: str, x: float, y: float, h: float, color: str, weight: float = .15, gap: float = .13, extra: str = "") -> tuple[str, float]:
    """(svg, width). The stroke is kept inside the h-high box, so `h` really is the height of the capitals."""
    return _bake(text, x, y, h, color, weight, gap, extra), width(text, h, weight, gap)


def _bake(text, x, y, h, color, weight, gap, extra):
    k, d_all = 1 - weight, []                   # shrink the skeleton so stroke + skeleton = h
    for gx, s, d in _layout(text, h, weight, gap):
        for cmd, args in re.findall(r"([MLHVZ])([^MLHVZ]*)", d):
            v = [float(n) for n in args.split()]
            px, py = lambda n: f"{x + gx + n * s:.1f}", lambda n: f"{y + weight * h / 2 + n * s * k:.1f}"  # noqa: E731
            d_all.append(cmd + ("" if cmd == "Z" else px(v[0]) if cmd == "H" else py(v[0]) if cmd == "V" else f"{px(v[0])} {py(v[1])}"))
    return f'<path d="{"".join(d_all)}" fill="none" stroke="{color}" stroke-width="{weight * h:.1f}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'


def glyphs(text: str, x: float, y: float, h: float, weight: float = .15, gap: float = .13) -> list[str]:
    """One path per letter, placed as letters() places them."""
    out, lay = [], list(_layout(text, h, weight, gap))[:-1]
    for (gx, s, d) in lay:
        k, seg = 1 - weight, ""
        for cmd, args in re.findall(r"([MLHVZ])([^MLHVZ]*)", d):
            v = [float(n) for n in args.split()]
            px, py = lambda n: f"{x + gx + n * s:.1f}", lambda n: f"{y + weight * h / 2 + n * s * k:.1f}"  # noqa: E731
            seg += cmd + ("" if cmd == "Z" else px(v[0]) if cmd == "H" else py(v[0]) if cmd == "V" else f"{px(v[0])} {py(v[1])}")
        out.append(seg)
    return out


def solid(text: str, x: float, y: float, h: float, c: dict, depth: int = 6, weight: float = .17, gap: float = .15, uid: str = "t", sweep: bool = False, t0: float = 0) -> tuple[str, float]:
    """Extruded saffron-white-green lettering that draws itself: (svg, width including the depth).

    `sweep` keeps it alive afterwards: a spark runs along every stroke."""
    from .solid import mix
    d, w = letters(text, x, y, h, "currentColor", weight, gap)
    sw = weight * h
    layers = "".join(f'<use href="#{uid}" x="{k}" y="{k}" color="{mix(c["edge"], c["deep"], .8 * k / depth)}"/>' for k in range(depth, 0, -1))
    stops = "".join(f'<stop offset="{o}" stop-color="{col}"/>' for o, col in zip((0, .48, 1), c["type"]))
    defs = f'<defs><g id="{uid}">{d}</g><linearGradient id="{uid}g" gradientUnits="userSpaceOnUse" x1="{x}" y1="{y}" x2="{x + w:.0f}" y2="{y + h}">{stops}</linearGradient></defs>'
    pen = f'fill="none" stroke-linejoin="round" stroke-linecap="round"'
    marks = glyphs(text, x, y, h, weight, gap)
    face = "".join(f'<path class="inkd" pathLength="1" style="animation-delay:{t0 + i * .07:.2f}s" d="{g}"/>' for i, g in enumerate(marks))
    spark = "".join(f'<path class="enr" pathLength="60" style="animation-delay:-{i * .37:.2f}s" d="{g}"/>' for i, g in enumerate(marks)) if sweep else ""
    return (f'{defs}<g class="sid" style="animation-delay:{t0 + .5:.1f}s">{layers}</g><g {pen} stroke="url(#{uid}g)" stroke-width="{sw:.1f}">{face}</g>'
            + (f'<g {pen} stroke="{"#fff" if c["dark"] else "#FFE3CF"}" stroke-width="{max(1.6, sw * .3):.1f}" stroke-dasharray="4 56" opacity=".95">{spark}</g>' if sweep else "")), w + depth
