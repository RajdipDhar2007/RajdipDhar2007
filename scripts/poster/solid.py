"""3D toolkit: everything on the profile is a solid object lit from the top left.

Shapes are extruded by stacking copies of their outline along a depth vector, or projected with real affine maths,
so they stay plain SVG (no filters, no scripts) and render the same everywhere.
"""
from __future__ import annotations
import math



def mix(a: str, b: str, f: float) -> str:
    x, y = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#%02X%02X%02X" % tuple(round(p + (q - p) * f) for p, q in zip(x, y))


def lighten(col: str, f: float) -> str:
    return mix(col, "#FFFFFF", f)


def darken(col: str, f: float) -> str:
    return mix(col, "#0B1020", f)


def slab(x: float, y: float, w: float, h: float, c: dict, depth: int = 10, r: float = 18, face: str = "", side: str = "", uid: str = "s") -> str:
    """Thick rounded panel. The outer size, thickness included, is w x h; content belongs on the face (w - depth, h - depth)."""
    fw, fh = w - depth, h - depth
    face, side = face or c["face"], side or c["side"]
    layers = "".join(f'<rect x="{x + k}" y="{y + k}" width="{fw}" height="{fh}" rx="{r}" fill="{mix(side, c["deep"], k / depth * .75)}"/>' for k in range(depth, 0, -1))
    lamp = min(fw * .5, 260)
    return (f'<linearGradient id="{uid}f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{mix(face, c["indigo"], .3)}"/><stop offset=".5" stop-color="{face}"/><stop offset="1" stop-color="{mix(face, c["leaf"], .16)}"/></linearGradient>'
            f'<linearGradient id="{uid}r" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{mix(c["rim"], c["saffron"], .55)}"/><stop offset=".45" stop-color="{c["rim"]}"/><stop offset="1" stop-color="{mix(c["rim"], c["leaf"], .55)}"/></linearGradient>'
            f'<radialGradient id="{uid}l"><stop offset="0" stop-color="{c["indigo"]}" stop-opacity=".55"/><stop offset="1" stop-color="{c["indigo"]}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="{uid}c"><rect x="{x}" y="{y}" width="{fw}" height="{fh}" rx="{r}"/></clipPath>'
            f'{layers}<rect x="{x}" y="{y}" width="{fw}" height="{fh}" rx="{r}" fill="url(#{uid}f)"/>'
            f'<g clip-path="url(#{uid}c)"><ellipse class="dri" style="--go:{fw * .8:.0f}px" cx="{x + fw * .1:.0f}" cy="{y + fh * .25:.0f}" rx="{lamp:.0f}" ry="{max(90, fh * .7):.0f}" fill="url(#{uid}l)"/></g>'
            f'<rect x="{x + .75}" y="{y + .75}" width="{fw - 1.5}" height="{fh - 1.5}" rx="{r - .75}" fill="none" stroke="url(#{uid}r)" stroke-width="1.5"/>'
            + "".join(f'<rect class="trc" x="{x + 1}" y="{y + 1}" width="{fw - 2}" height="{fh - 2}" rx="{r - 1}" pathLength="100" fill="none" stroke="{col}" stroke-width="{sw}" stroke-opacity="{o}" '
                      f'stroke-dasharray="{ln} {100 - ln}" stroke-linecap="round" style="animation-delay:-{dl}s"/>' for col, dl in ((c["saffron"], 0), (c["leaf"], 3.5)) for sw, o, ln in ((6, .28, 13), (2.4, 1, 12))))


def sphere_defs(c: dict) -> str:
    out = ""
    for name in ("saffron", "leaf", "indigo", "ink"):
        col = c[name] if name != "ink" else c["pearl"]
        out += (f'<radialGradient id="sp-{name}" cx=".34" cy=".3" r=".78"><stop offset="0" stop-color="{lighten(col, .62)}"/><stop offset=".38" stop-color="{col}"/>'
                f'<stop offset="1" stop-color="{darken(col, .55)}"/></radialGradient>')
    return out


def sphere(cx: float, cy: float, r: float, name: str = "saffron", extra: str = "") -> str:
    """Needs sphere_defs() in <defs>."""
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="url(#sp-{name})" {extra}/>'


# ------------------------------------------------------------------ isometric boxes
def iso(x: float, y: float, z: float = 0) -> tuple[float, float]:
    """x runs right-down, y left-down, z up."""
    return (x - y) * .866, (x + y) * .5 - z


def _poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{px:.1f},{py:.1f}" for px, py in pts)}" fill="{fill}" {extra}/>'


def box(x: float, y: float, z: float, w: float, d: float, h: float, col: str) -> str:
    a, b = z, z + h
    top = [iso(x, y, b), iso(x + w, y, b), iso(x + w, y + d, b), iso(x, y + d, b)]
    left = [iso(x, y + d, b), iso(x + w, y + d, b), iso(x + w, y + d, a), iso(x, y + d, a)]
    right = [iso(x + w, y, b), iso(x + w, y + d, b), iso(x + w, y + d, a), iso(x + w, y, a)]
    return _poly(left, darken(col, .28)) + _poly(right, darken(col, .5)) + _poly(top, lighten(col, .12))


def on_top(x: float, y: float, z: float) -> str:
    """transform for drawing flat artwork on a horizontal iso plane, origin at (x, y, z)."""
    px, py = iso(x, y, z)
    return f"matrix(.866 .5 -.866 .5 {px:.2f} {py:.2f})"


def bar(x: float, y: float, w: float, h: float, col: str, uid: str, d: float = 7) -> str:
    """Horizontal bar seen slightly from above and from the right."""
    return (f'<linearGradient id="{uid}"><stop offset="0" stop-color="{darken(col, .3)}"/><stop offset="1" stop-color="{lighten(col, .12)}"/></linearGradient>'
            + _poly([(x, y), (x + d, y - d), (x + w + d, y - d), (x + w, y)], lighten(col, .3))
            + _poly([(x + w, y), (x + w + d, y - d), (x + w + d, y + h - d), (x + w, y + h)], darken(col, .42))
            + f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" fill="url(#{uid})"/>')


# ------------------------------------------------------------------ keycap
KEY = "matrix(.95 .17 -.42 .66"


def keycap(cx: float, cy: float, size: float, h: int, c: dict, art: str, cls: str = "", style: str = "") -> str:
    """Rounded key lying on a table; `art` is drawn on its cap in a box from -size/2 to size/2."""
    s, r = size / 2, size * .2
    base = "".join(f'<g transform="{KEY} {cx} {cy - k})"><rect x="{-s}" y="{-s}" width="{size}" height="{size}" rx="{r}" fill="{mix(c["deep"], c["side"], k / h)}"/></g>' for k in range(h))
    t = s * .86
    cap = "".join(f'<g transform="{KEY} {cx} {cy - h - k})"><rect x="{-t}" y="{-t}" width="{2 * t}" height="{2 * t}" rx="{r}" fill="{mix(c["side"], c["cap"], k / 5)}"/></g>' for k in range(5))
    face = (f'<g transform="{KEY} {cx} {cy - h - 5})"><rect x="{-t}" y="{-t}" width="{2 * t}" height="{2 * t}" rx="{r}" fill="{c["cap"]}" stroke="{c["rim"]}" stroke-width="1.6"/>{art}</g>')
    shadow = f'<g transform="{KEY} {cx + 7} {cy + 9})"><rect x="{-s}" y="{-s}" width="{size}" height="{size}" rx="{r}" fill="{c["shadow"]}" opacity="{c["shade"]}"/></g>'
    return f'{shadow}<g class="{cls}" style="{style}">{base}{cap}{face}</g>'
