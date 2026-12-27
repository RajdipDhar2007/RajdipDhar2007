"""Tool keys and project cards (cards are written by scripts/featured.py from the pinned repositories)."""
from __future__ import annotations
import math

from .common import PAL, MODES, OUT, doc, icon, screen, typo, write
from .hero import raised, text
from .lettering import letters, solid, width
from .solid import box, keycap, lighten, mix, on_top, slab, sphere, sphere_defs

# ------------------------------------------------------------------ toolbox
ROWS = [
    ("Languages", [("python", "Python"), ("typescript", "TypeScript"), ("javascript", "JavaScript"), ("kotlin", "Kotlin"), ("c", "C"), ("html", "HTML")]),
    ("Build with", [("react", "React"), ("vite", "Vite"), ("android", "Android"), ("opengl", "OpenGL"), ("git", "Git"), ("github", "GitHub")]),
    ("Learning", [("django", "Django"), ("solidity", "Solidity"), ("jupyter", "Jupyter"), ("*net", "Machine learning"), ("*bars", "Data science"), ("*chat", "LLM apps")]),
]
# topics have no logo, so these three are drawn here (24 x 24, stroked)
GLYPH = {"*net": "M5 6 L12 4 L19 8 M5 6 L12 12 L19 8 M5 18 L12 12 L19 16 M5 18 L12 20 L19 16 M5 6 V18 M19 8 V16", "*bars": "M4 4 V20 H20 M8.5 16 V12 M13 16 V7 M17.5 16 V10",
         "*chat": "M4 5 H20 V16 H11 L7 20 V16 H4Z M8.5 10.5 H8.6 M12 10.5 H12.1 M15.5 10.5 H15.6"}


def key_art(key: str, col: str) -> str:
    if key in GLYPH:
        return f'<path d="{GLYPH[key]}" transform="translate(-18 -18) scale(1.5)" fill="none" stroke="{col}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    return icon(key, -17, -17, 34, col)


ROW_TONE = ("saffron", "indigo", "leaf")
KEY_CSS = ("@keyframes ky{0%,100%{transform:translateY(0)}12%{transform:translateY(-13px)}24%{transform:translateY(5px)}34%{transform:translateY(0)}}.ky{animation:ky 4.2s ease-in-out infinite}"
           "@keyframes gw{0%,34%,100%{opacity:.25;transform:scale(.8)}12%{opacity:.9;transform:scale(1.1)}}.gw{transform-box:fill-box;transform-origin:center;animation:gw 4.2s ease-in-out infinite}")


def row_label(r: int, mode: str) -> str:
    """Name of a row of keys; it stands on the page, not on a panel."""
    c = PAL[mode]
    head, css = raised([(ROWS[r][0], 30, 66, 18.5, typo.HEAD)], c)
    css += "@keyframes png{from{transform:scale(1);opacity:.9}to{transform:scale(2.6);opacity:0}}.png{transform-box:fill-box;transform-origin:center;animation:png 1.8s ease-out infinite}"
    return doc(140, 124, f'<circle class="png" cx="14" cy="60" r="7" fill="{c[ROW_TONE[r]]}"/><circle cx="14" cy="60" r="7" fill="{c[ROW_TONE[r]]}"/>{head}', css, "", ROWS[r][0])


def key_tile(r: int, i: int, mode: str) -> str:
    """One tool as a glowing key. Every key is its own image, so every key is its own link."""
    c, page = screen(mode), PAL[mode]
    key, name = ROWS[r][1][i]
    col, d = c[ROW_TONE[r]], f"animation-delay:{(i + r * 1.5) * .22 - 4.2:.2f}s"
    k = dict(c, side=mix(col, "#000000", .3), deep=mix(col, "#000000", .62), cap=col, rim=lighten(col, .45), shade=.35 if c["dark"] else .2)
    size = min(14, 14 * 112 / typo.font(typo.HEAD).width(name, 14))
    halo = f'<radialGradient id="g"><stop offset="0" stop-color="{col}" stop-opacity=".85"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient><ellipse class="gw" style="{d}" cx="60" cy="58" rx="58" ry="46" fill="url(#g)"/>'
    return doc(120, 124, f'{halo}{keycap(60, 72, 74, 13, k, key_art(key, "#FFFFFF"), "ky", d)}{text(name, 60, 118, size, page["ink"], typo.HEAD, "middle")}', KEY_CSS, "", name)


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
        path = f'<path d="{d}" fill="none" stroke="{c["muted"]}" stroke-opacity=".8" stroke-width="1.8"/>'
        el = f'<g class="el" style="offset-path:path(\'{d}\');animation-delay:-{k * 3.1:.1f}s">{sphere(0, 0, 5, ("saffron", "leaf", "indigo")[k])}</g>'
        out += f'<g transform="translate(0 -12) rotate({a})"><g clip-path="url(#up)">{path}{el}</g></g>'
        front += f'<g transform="translate(0 -12) rotate({a})"><g clip-path="url(#dn)">{path}{el}</g></g>'
    nucleus = sphere(-6, -16, 9, "indigo") + sphere(6, -16, 9, "saffron") + sphere(0, -7, 9, "leaf")
    return (f'<clipPath id="up"><rect x="-70" y="-30" width="140" height="30"/></clipPath><clipPath id="dn"><rect x="-70" y="0" width="140" height="30"/></clipPath>'
            f'<g opacity=".9">{tiles}</g>{out}{nucleus}{front}')


def art_attendance(c):
    """A week as columns; the short one is a missed day."""
    out = box(-52, -26, -30, 104, 52, 6, c["indigo"])
    for k, h in enumerate((38, 50, 16, 58, 46)):
        out += _g(box(-46 + k * 19, -10, -24, 13, 20, h, c["leaf"] if h > 20 else c["saffron"]), "gu", k * .35)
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
ART_CSS = ("@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-11px)}}.fl{animation:fl 3.2s ease-in-out infinite}.fl2{animation:fl2 3.4s ease-in-out infinite}"
           "@keyframes fl2{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}@keyframes gu{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}.gu{animation:gu 2.4s ease-in-out infinite}@keyframes eo{to{offset-distance:100%}}.el{offset-rotate:0deg;animation:eo 4s linear infinite}")


CARD_W, CARD_H, PAD = 420, 300, 5                # PAD: clear edge, so cards can sit side by side without a table


def _watermark(chips: list[str], c: dict, col: str, w: float, y: float, h: float = 50) -> tuple[str, str]:
    """The languages as huge ghost letters drifting along the bottom of the card."""
    word = "  ".join(x.upper().replace("JUPYTER NOTEBOOK", "JUPYTER") for x in chips) + "  "
    span = width(word.rstrip(), h, .17, .15) + 70
    n = int(w // span) + 2
    one = letters(word.rstrip(), 24, y, h, "currentColor", .17, .15)[0]
    row = "".join(f'<use href="#wm" x="{k * span:.0f}"/>' for k in range(n))
    svg = (f'<defs><g id="wm">{one}</g><linearGradient id="wmf" gradientUnits="userSpaceOnUse" x1="0" x2="{w}"><stop offset="0" stop-color="#fff" stop-opacity=".25"/><stop offset=".12" stop-color="#fff"/><stop offset=".85" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity=".1"/></linearGradient>'
           f'<mask id="wmm"><rect y="{y - 12}" width="{w}" height="{h + 26}" fill="url(#wmf)"/></mask></defs>'
           f'<g mask="url(#wmm)"><g class="wm"><g color="{c["deep"]}" opacity=".8" transform="translate(4 5)">{row}</g><g color="{col}" opacity=".34">{row}</g></g></g>')
    return svg, f"@keyframes wm{{to{{transform:translateX(-{span:.1f}px)}}}}.wm{{animation:wm {span / 26:.1f}s linear infinite}}"


def project_card(p: dict, mode: str, n: int = 0) -> str:
    """Name, description and a small solid model, over the languages as a moving watermark. Every card has the same size."""
    c, w, h = screen(mode), CARD_W, CARD_H
    col = c[("saffron", "leaf", "indigo")[n % 3]]
    size = min(26.0, 26.0 * 212 / width(p["name"], 26, .19, .15))
    name, _ = solid(p["name"], 26, 52, size, c, 6, .19, .15, sweep=True)
    lines = typo.font(typo.BODY).wrap(p["desc"], 15.5, 345)[:4]
    copy, css = raised([(ln, 26, 142 + i * 22, 15.5, typo.MEDIUM) for i, ln in enumerate(lines)], c, depth=1)
    mark, wcss = _watermark(p["chips"], c, lighten(col, .25), w - 11, h - 73)
    art_key = p.get("art", p["key"])
    glow = (f'<radialGradient id="cg"><stop offset="0" stop-color="{col}" stop-opacity=".75"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient><clipPath id="cc"><rect width="{w - 11}" height="{h - 11}" rx="22"/></clipPath>'
            f'<g clip-path="url(#cc)"><ellipse class="cg" cx="{w - 98}" cy="70" rx="150" ry="110" fill="url(#cg)"/>{mark}</g>')
    at = f"translate({w - 98} {74 if art_key == 'ultimatecraft' else 64}) scale(.86)"
    body = f'<g transform="translate({PAD} {PAD})">{slab(0, 0, w, h, c, 11, 22, side=col)}{glow}<g transform="{at}">{ART[art_key](c)}</g>{name}{copy}</g>'
    css += wcss + "@keyframes cg{0%,100%{transform:scale(.85);opacity:.6}50%{transform:scale(1.15);opacity:1}}.cg{transform-box:fill-box;transform-origin:center;animation:cg 3.6s ease-in-out infinite}"
    return doc(w + 2 * PAD, h + 2 * PAD, body, ART_CSS + css, sphere_defs(c), f'{p["name"]}: {p["desc"]} Languages: {", ".join(p["chips"])}')


def caption(p: dict, mode: str, n: int = 0, tall: bool = False) -> str:
    """Name, description and languages; stands under a project film, or beside it (`tall`, exactly as high as the film)."""
    c, w = screen(mode), CARD_W
    h = 286.67 - 2 * PAD if tall else 228
    col = c[("saffron", "pearl", "leaf")[n % 3]]
    size = min(30.0, 30.0 * (w - 70) / width(p["name"], 30, .19, .15))
    name, _ = solid(p["name"], 24, 24, size, c, 6, .19, .15, sweep=True)
    fs, top = (19, 104) if tall else (16.5, 90)
    lines = typo.font(typo.BODY).wrap(p["desc"], fs, w - 66)[:4]
    copy, css = raised([(ln, 24, top + i * fs * 1.4, fs, typo.MEDIUM) for i, ln in enumerate(lines)], c, depth=1)
    x, chips = 24, ""
    for i, lang in enumerate(p["chips"]):
        tw = typo.font(typo.HEAD).width(lang, 13)
        if x + tw + 34 > w - 24:
            break
        dot = (c["saffron"], "#FFFFFF", c["leaf"])[i % 3]
        chips += f'<circle class="tw" cx="{x + 5}" cy="{h - 34:.0f}" r="5" fill="{dot}" style="animation-delay:-{i * .6}s"/>{text(lang, x + 17, h - 29.5, 13, c["muted"], typo.HEAD)}'
        x += tw + 40
    css += "@keyframes tw{0%,100%{opacity:.35}50%{opacity:1}}.tw{animation:tw 1.8s ease-in-out infinite}"
    return doc(w + 2 * PAD, round(h + 2 * PAD), f'<g transform="translate({PAD} {PAD})">{slab(0, 0, w, h, c, 9, 22, side=col)}{name}{copy}{chips}</g>', css, "", f'{p["name"]}: {p["desc"]} Languages: {", ".join(p["chips"])}')


def build():
    for m in MODES:
        for r, (_, keys) in enumerate(ROWS):
            write(OUT / "keys" / f"row{r}-{m}.svg", row_label(r, m))
            for i in range(len(keys)):
                write(OUT / "keys" / f"{r}{i}-{m}.svg", key_tile(r, i, m))
