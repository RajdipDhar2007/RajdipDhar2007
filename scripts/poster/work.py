"""Toolbox keyboard and project cards (cards are written by scripts/featured.py from the pinned repositories)."""
from __future__ import annotations
import math

from .common import PAL, MODES, OUT, doc, icon, typo, write
from .hero import W, text
from .lettering import solid, width
from .solid import box, keycap, lighten, on_top, slab, sphere, sphere_defs

# ------------------------------------------------------------------ toolbox
ROWS = [
    ("Languages", [("python", "Python"), ("typescript", "TypeScript"), ("javascript", "JavaScript"), ("kotlin", "Kotlin"), ("c", "C"), ("html", "HTML")]),
    ("Build with", [("react", "React"), ("vite", "Vite"), ("android", "Android"), ("opengl", "OpenGL"), ("git", "Git"), ("github", "GitHub")]),
    ("Learning", [("django", "Django"), ("solidity", "Solidity"), ("jupyter", "Jupyter")]),
]
LEARNING = ["Machine learning, data science,", "LLM apps and automation"]


def toolbox(mode: str) -> str:
    """Every tool is a key; a slow press travels across the board."""
    c, rh = PAL[mode], 136
    H = rh * len(ROWS) + 26
    css = "@keyframes ky{0%,88%,100%{transform:translateY(0)}94%{transform:translateY(6px)}}.ky{animation:ky 12s ease-in-out infinite}"
    body = slab(0, 0, W, H, c, 12, 24)
    x0, pitch = 160, 113
    for r, (label, items) in enumerate(ROWS):
        y, tone = 12 + r * rh, ("saffron", "indigo", "leaf")[r]
        body += sphere(36, y + 58, 7, tone) + text(label, 54, y + 64, 17, c["ink"], typo.HEAD)
        for i, (key, name) in enumerate(items):
            cx = x0 + pitch * (i + .5)
            art = icon(key, -17, -17, 34, c["icons"][r])
            body += keycap(cx, y + 66, 68, 11, c, art, "ky", f"animation-delay:{r * .5 + i * .35:.2f}s") + text(name, cx - 4, y + 118, 13.5, c["muted"], anchor="middle")
        if label == "Learning":
            for k, line in enumerate(LEARNING):
                body += text(line, x0 + pitch * 3 + 22, y + 54 + k * 23, 15, c["ink"])
    names = "; ".join(f"{label}: " + ", ".join(n for _, n in items) for label, items in ROWS)
    return doc(W, H, body, css, sphere_defs(c), names + ", machine learning, data science, LLM apps, automation")


# ------------------------------------------------------------------ project models: small solids, drawn around (0, 0) in about 150 x 110
def _g(body: str, cls: str = "", delay: float = 0) -> str:
    return f'<g class="{cls}" style="animation-delay:-{delay:.2f}s">{body}</g>'


def art_voxels(c):
    """A small island of blocks."""
    s, out = 14, ""
    hs = [[3, 2, 1, 1], [2, 2, 1, 0], [1, 1, 0, 0], [1, 0, 0, 1]]
    for gx in range(4):
        for gy in range(4):
            x, y, h = (gx - 2) * s, (gy - 2) * s, hs[gx][gy]
            col = c["leaf"] if h else c["indigo"]
            out += box(x, y, -16, s, s, 8 + h * 11, c["saffron"]) if h else ""
            out += box(x, y, -8 + h * 11 if h else -16, s, s, 5, col)
    return out + _g(box(8, 8, 30, 12, 12, 12, c["saffron"]), "fl")


def art_atom(c):
    """Atom over a tile of the table: electrons pass behind and in front of the nucleus."""
    tiles = "".join(box(-44 + i * 18, -44 + j * 18, -26, 15, 15, 5, c[("indigo", "leaf", "saffron")[(i + 2 * j) % 3]]) for i in range(5) for j in range(5) if (i in (0, 4)) or j > 2)
    d = "M-58 0 A58 19 0 1 1 58 0 A58 19 0 1 1 -58 0Z"
    out, front = "", ""
    for k, a in enumerate((0, 60, -60)):
        path = f'<path d="{d}" fill="none" stroke="{c["muted"]}" stroke-opacity=".6" stroke-width="1.5"/>'
        el = f'<g class="el" style="offset-path:path(\'{d}\');animation-delay:-{k * 3.1:.1f}s">{sphere(0, 0, 5, ("saffron", "leaf", "indigo")[k])}</g>'
        out += f'<g transform="translate(0 -12) rotate({a})"><g clip-path="url(#up)">{path}{el}</g></g>'
        front += f'<g transform="translate(0 -12) rotate({a})"><g clip-path="url(#dn)">{path}{el}</g></g>'
    nucleus = sphere(-6, -16, 9, "indigo") + sphere(6, -16, 9, "saffron") + sphere(0, -7, 9, "leaf")
    return (f'<clipPath id="up"><rect x="-70" y="-30" width="140" height="30"/></clipPath><clipPath id="dn"><rect x="-70" y="0" width="140" height="30"/></clipPath>'
            f'<g opacity=".55">{tiles}</g>{out}{nucleus}{front}')


def art_attendance(c):
    """A week as columns; the short one is a missed day."""
    out = box(-52, -26, -30, 104, 52, 6, c["indigo"])
    for k, h in enumerate((38, 50, 16, 58, 46)):
        out += _g(box(-46 + k * 19, -10, -24, 13, 20, h, c["leaf"] if h > 20 else c["saffron"]), "gu", 0)
    return out


def art_rack(c):
    """Pool balls in their rack."""
    f, out = typo.font(typo.MONO_B), ""
    base = f'<g transform="{on_top(-15, -15, -18)}"><path d="M-32 32 L32 32 L32 -32Z" fill="none" stroke="{c["side"]}" stroke-width="9" stroke-linejoin="round"/></g>'
    n = 0
    for row in range(3):
        for k in range(row + 1):
            x, y = (k - row / 2) * 31, -26 + row * 22
            num, tone = ("8", "3", "12", "5", "1", "7")[n], ("indigo", "saffron", "leaf", "leaf", "indigo", "saffron")[n]
            nd, nw = f.path(num, 9, 0, 0)
            out += (f'<ellipse cx="{x + 4}" cy="{y + 14}" rx="14" ry="5" fill="{c["shadow"]}" opacity="{c["shade"]}"/>'
                    + _g(sphere(x, y, 16, tone) + f'<ellipse cx="{x - 1}" cy="{y - 1}" rx="7.6" ry="7.4" fill="{lighten(c["pearl"], .3)}"/><path d="{nd}" transform="translate({x - 1 - nw / 2:.1f} {y + 2.4})" fill="#2A3154"/>', "fl2", n * 1.3))
            n += 1
    return base + out


def art_tasks(c):
    """Floating layers of a board, each with a ticked box."""
    out = ""
    for k, tone in enumerate(("indigo", "leaf", "saffron")):
        z = -34 + k * 25
        face = (f'<g transform="{on_top(-36, -36, z + 6)}"><rect x="8" y="10" width="15" height="15" rx="4" fill="#2A3154" opacity=".55"/><path d="M11.500 17.500 l3 3.500 l6 -7" fill="none" stroke="{lighten(c["pearl"], .5)}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<rect x="30" y="12" width="34" height="4" rx="2" fill="#2A3154" opacity=".5"/><rect x="30" y="20" width="22" height="4" rx="2" fill="#2A3154" opacity=".35"/></g>')
        out += _g(box(-36, -36, z, 72, 72, 6, c[tone]) + face, "fl2", k * 1.6)
    return out


def art_surface(c):
    """z = f(x, y) as a solid surface."""
    n, s, out = 11, 9.5, ""
    f = lambda i, j: 20 * math.exp(-((i - 3.5) ** 2 + (j - 4) ** 2) / 7) - 14 * math.exp(-((i - 7.5) ** 2 + (j - 7) ** 2) / 6)  # noqa: E731
    for i in range(n):
        for j in range(n):
            z = f(i, j)
            tone = c["saffron"] if z > 6 else c["leaf"] if z > -3 else c["indigo"]
            out += box((i - n / 2) * s, (j - n / 2) * s, -22, s, s, 22 + z, tone)
    return out


def art_sky(c):
    d = "M-62 0 A62 18 0 1 1 62 0 A62 18 0 1 1 -62 0Z"
    ring = f'<path d="{d}" fill="none" stroke="{c["muted"]}" stroke-opacity=".6" stroke-width="2"/><g class="el" style="offset-path:path(\'{d}\')">{sphere(0, 0, 7, "saffron")}</g>'
    return (f'<clipPath id="up"><rect x="-74" y="-30" width="148" height="30"/></clipPath><clipPath id="dn"><rect x="-74" y="0" width="148" height="34"/></clipPath>'
            f'<g transform="rotate(-16)"><g clip-path="url(#up)">{ring}</g></g>{sphere(0, 0, 34, "indigo")}<g transform="rotate(-16)"><g clip-path="url(#dn)">{ring}</g></g>')


def art_terminal(c):
    rows = "".join(f'<rect x="{10 + ind}" y="{12 + k * 13}" width="{w}" height="5" rx="2.5" fill="{c[t]}"/>' for k, (ind, w, t) in enumerate(((0, 34, "saffron"), (10, 40, "pearl"), (10, 26, "leaf"), (0, 48, "indigo"), (0, 20, "pearl"))))
    return box(-42, -42, -26, 84, 84, 8, c["side"]) + _g(box(-42, -42, 0, 84, 84, 5, c["cap"]) + f'<g transform="{on_top(-42, -42, 5)}">{rows}</g>', "fl")


def art_chain(c):
    out = ""
    for k, tone in enumerate(("indigo", "leaf", "saffron")):
        x = -60 + k * 42
        if k:
            out += box(x - 18, -5, -8, 20, 10, 8, c["side"])
        out += _g(box(x, -14, -18, 28, 28, 28, c[tone]), "fl2", k * 1.6)
    return out


ART = {"ultimatecraft": art_voxels, "loci": art_surface, "attendtrack": art_attendance, "meridian": art_sky, "terminal": art_terminal, "chain": art_chain,
       "periodic": art_atom, "rack": art_rack, "tasks": art_tasks}
ART_CSS = ("@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}.fl{animation:fl 7s ease-in-out infinite}.fl2{animation:fl2 8s ease-in-out infinite}"
           "@keyframes fl2{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}@keyframes eo{to{offset-distance:100%}}.el{offset-rotate:0deg;animation:eo 11s linear infinite}")


def project_card(p: dict, mode: str, wide: bool = False) -> str:
    """Name, description, languages and a small solid model of the project. `wide` spans the full README width."""
    c = PAL[mode]
    w, h = (W, 210) if wide else (420, 300)
    bf = typo.font(typo.BODY)
    size = min(24.0, 24.0 * 206 / width(p["name"], 24, .18, .15))
    ty = 40 if wide else 58
    name, _ = solid(p["name"], 28, ty, size, c, 5, .18, .15)
    dy = 104 if wide else 170
    lines = bf.wrap(p["desc"], 15, 500 if wide else 350)[:4]
    desc = "".join(text(ln, 28, dy + i * 22, 15, c["muted"], typo.BODY) for i, ln in enumerate(lines))
    langs = text(", ".join(p["chips"]), 28, h - 34, 14, c["warm"], typo.HEAD)
    art_key = p.get("art", p["key"])
    art = ART[art_key](c)
    at = f"translate({w - 150} 96) scale(1.2)" if wide else f"translate({w - 98} {84 if art_key == "ultimatecraft" else 74})"
    body = f'{slab(0, 0, w, h, c, 11, 22)}<g transform="{at}">{art}</g>{name}{desc}{langs}'
    return doc(w, h, body, ART_CSS, sphere_defs(c), f'{p["name"]}: {p["desc"]}')


def build():
    for m in MODES:
        write(OUT / "sections" / f"toolbox-{m}.svg", toolbox(m))
