"""Toolbox panel and project cards (cards are written by scripts/featured.py from the pinned repositories)."""
from __future__ import annotations
from .common import PAL, MODES, OUT, cham, doc, icon, typo, write
from .hero import W, text
from .lettering import letters, width

A = chr(39)

# ------------------------------------------------------------------ toolbox
ROWS = [
    ("Languages", [("python", "Python"), ("typescript", "TypeScript"), ("javascript", "JavaScript"), ("kotlin", "Kotlin"), ("c", "C"), ("html", "HTML")]),
    ("Build with", [("react", "React"), ("vite", "Vite"), ("android", "Android"), ("opengl", "OpenGL"), ("git", "Git"), ("github", "GitHub")]),
    ("Learning", [("django", "Django"), ("solidity", "Solidity"), ("jupyter", "Jupyter")]),
]
LEARNING = ["Machine learning, data science,", "LLM apps and automation"]


def toolbox(mode: str) -> str:
    c, rh = PAL[mode], 104
    H = rh * len(ROWS) + 2
    body = f'<path d="{cham(1, 1, W - 2, H - 2, 24)}" fill="{c["card"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
    x0, pitch = 178, 112
    for r, (label, items) in enumerate(ROWS):
        y = 1 + r * rh
        if r:
            body += f'<path d="M28 {y} H{W - 28}" stroke="{c["line"]}" stroke-width="1.5"/>'
        body += f'<path d="M28 {y + 40} v24" stroke="{[c["saffron"], c["ink"], c["leaf"]][r]}" stroke-width="4"/>' + text(label, 42, y + 58, 17, c["ink"], typo.HEAD)
        for i, (key, name) in enumerate(items):
            cx = x0 + pitch * (i + .5)
            body += icon(key, cx - 17, y + 21, 34, c["ink"]) + text(name, cx, y + 80, 14, c["muted"], anchor="middle")
        if label == "Learning":
            for k, line in enumerate(LEARNING):
                body += text(line, x0 + pitch * 3 + 26, y + 48 + k * 22, 15, c["ink"])
    names = "; ".join(f"{label}: " + ", ".join(n for _, n in items) for label, items in ROWS)
    return doc(W, H, body, "", "", names + ", machine learning, data science, LLM apps, automation")


# ------------------------------------------------------------------ project art (one small animated drawing per project)
def _cube(cx, cy, sz, col, op=1.0):
    h = sz / 2
    return (f'<g opacity="{op}"><path d="M{cx} {cy - sz} L{cx + sz} {cy - h} L{cx} {cy} L{cx - sz} {cy - h}Z" fill="{col}"/>'
            f'<path d="M{cx - sz} {cy - h} L{cx} {cy} V{cy + sz} L{cx - sz} {cy + h}Z" fill="{col}" opacity=".55"/>'
            f'<path d="M{cx + sz} {cy - h} L{cx} {cy} V{cy + sz} L{cx + sz} {cy + h}Z" fill="{col}" opacity=".30"/></g>')


def art_voxels(x, y, col, c):
    """Isometric grass-and-dirt voxel terrain: columns drop in one after another, a spare block hovers above."""
    s, cx, cy = 11, x + 55, y + 22
    heights = [[2, 1, 1], [1, 3, 1], [1, 1, 2]]
    out = ""
    for gx in range(3):
        for gy in range(3):
            h = heights[gx][gy]
            H = h * s * .9
            gxp, gyp = cx + (gx - gy) * s, cy + (gx + gy) * s / 2
            ty = gyp - H
            top = f"M{gxp} {ty - s / 2:.1f} L{gxp + s} {ty:.1f} L{gxp} {ty + s / 2:.1f} L{gxp - s} {ty:.1f}Z"
            left = f"M{gxp - s} {ty:.1f} L{gxp} {ty + s / 2:.1f} V{gyp + s / 2:.1f} L{gxp - s} {gyp:.1f}Z"
            right = f"M{gxp} {ty + s / 2:.1f} L{gxp + s} {ty:.1f} V{gyp:.1f} L{gxp} {gyp + s / 2:.1f}Z"
            gl = f"M{gxp - s} {ty:.1f} L{gxp} {ty + s / 2:.1f} V{ty + s / 2 + 3.2:.1f} L{gxp - s} {ty + 3.2:.1f}Z"
            gr = f"M{gxp} {ty + s / 2:.1f} L{gxp + s} {ty:.1f} V{ty + 3.2:.1f} L{gxp} {ty + s / 2 + 3.2:.1f}Z"
            out += (f'<g class="vd" style="animation-delay:{(gx + gy) * .22:.2f}s"><path d="{left}" fill="#C9470B"/><path d="{right}" fill="#9A3305"/>'
                    f'<path d="{gl}" fill="#046A38"/><path d="{gr}" fill="#034D29"/><path d="{top}" fill="{c["leaf"]}"/></g>')
    spare = f'<g class="vx2">{_cube(x + 100, y + 18, 9, col)}</g>'
    return out + spare


def art_graph(x, y, col, c):
    pts = " ".join(f"{x + i * 2.2:.1f},{y + 40 - 24 * __import__('math').sin(i / 6.5):.1f}" for i in range(0, 51))
    pts2 = " ".join(f"{x + i * 2.2:.1f},{y + 40 - 16 * __import__('math').cos(i / 5):.1f}" for i in range(0, 51))
    return (f'<path d="M{x} {y + 40} H{x + 110} M{x} {y + 8} V{y + 72}" stroke="{col}" stroke-opacity=".35" stroke-width="1.5" fill="none"/>'
            f'<polyline points="{pts2}" fill="none" stroke="{c["ink"]}" stroke-width="2" pathLength="100" stroke-linecap="round" style="stroke-dasharray:100;animation:gdraw 4s ease-in-out infinite;animation-delay:-1s"/>'
            f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.6" pathLength="100" stroke-linecap="round" style="stroke-dasharray:100;animation:gdraw 4s ease-in-out infinite"/>')


def art_ring(x, y, col, c):
    """Attendance dial filling to ~75% beside a weekly present/absent bar chart with a 75% target line."""
    cx, cy, r = x + 28, y + 38, 24
    circ = 2 * 3.14159 * r
    ring = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-opacity=".25" stroke-width="6"/>'
            f'<circle class="rgp" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="6" stroke-linecap="round" transform="rotate(-90 {cx} {cy})" style="--c:{circ:.0f}"/>'
            f'<path class="chk" d="M{cx - 9} {cy + 1} L{cx - 2} {cy + 8} L{cx + 10} {cy - 7}" fill="none" stroke="{c["ink"]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" pathLength="100"/>')
    bars, bx = "", x + 64
    for k, (h, ok) in enumerate(((34, 1), (44, 1), (18, 0), (50, 1), (40, 1))):
        fc = col if ok else c["leaf"]
        bars += f'<rect class="bar" x="{bx + k * 9:.0f}" y="{y + 66 - h}" width="6" height="{h}" rx="3" fill="{fc}" style="animation-delay:{k * .18:.2f}s"/>'
    tgt = f'<path d="M{bx - 3} {y + 66 - 38} H{bx + 46}" stroke="{c["ink"]}" stroke-width="1.5" stroke-dasharray="3 3" opacity=".8"/>'
    base = f'<path d="M{bx - 3} {y + 67} H{bx + 46}" stroke="{col}" stroke-opacity=".35" stroke-width="1.5"/>'
    return ring + base + tgt + bars


def art_sky(x, y, col, c):
    cx, cy = x + 55, y + 62
    ticks = "".join(f'<line x1="{cx}" y1="{cy - 50}" x2="{cx}" y2="{cy - 55}" stroke="{col}" stroke-opacity=".5" stroke-width="2" transform="rotate({a} {cx} {cy})"/>' for a in range(-80, 81, 20))
    return (f'<path d="M{cx - 50} {cy} A50 50 0 0 1 {cx + 50} {cy}" fill="none" stroke="{col}" stroke-opacity=".3" stroke-width="2" stroke-dasharray="3 5"/>'
            f'<line x1="{cx - 58}" y1="{cy}" x2="{cx + 58}" y2="{cy}" stroke="{col}" stroke-opacity=".5" stroke-width="2"/>{ticks}'
            f'<g transform="translate({cx} {cy})"><g class="sun"><circle cx="0" cy="-50" r="9" fill="{c["leaf"]}"/><circle class="sunr" cx="0" cy="-50" r="9" fill="none" stroke="{c["leaf"]}" stroke-width="2"/></g></g>')


def art_terminal(x, y, col, c):
    """Code window: lines type themselves out, a caret blinks."""
    lines = "".join(f'<rect class="tln" x="{x + 12}" y="{y + 20 + k * 11}" width="{w}" height="4.5" rx="2.2" fill="{[col, c["ink"], c["leaf"], col][k]}" style="animation-delay:{k * .5:.1f}s"/>' for k, w in enumerate((58, 40, 68, 30)))
    return (f'<rect x="{x}" y="{y}" width="100" height="66" rx="10" fill="{c["card"]}" stroke="{col}" stroke-opacity=".6" stroke-width="2"/>'
            f'<circle cx="{x + 10}" cy="{y + 9}" r="2.6" fill="{c["leaf"]}"/><circle cx="{x + 19}" cy="{y + 9}" r="2.6" fill="{c["ink"]}"/><circle cx="{x + 28}" cy="{y + 9}" r="2.6" fill="{col}"/>'
            f'{lines}<rect class="car" x="{x + 44}" y="{y + 52}" width="6" height="9" fill="{col}"/>')


def art_chain(x, y, col, c):
    """Three linked blocks with a pulse travelling along the chain."""
    cubes = "".join(f'<g class="vx{k + 1}">{_cube(x + 18 + k * 34, y + 44 - (k % 2) * 16, 12, [col, c["ink"], c["leaf"]][k])}</g>' for k in range(3))
    return (f'<path d="M{x + 28} {y + 40} L{x + 52} {y + 28} L{x + 76} {y + 40}" fill="none" stroke="{col}" stroke-opacity=".4" stroke-width="2" stroke-dasharray="3 4"/>'
            f'<path d="M{x + 28} {y + 40} L{x + 52} {y + 28} L{x + 76} {y + 40}" fill="none" stroke="{col}" stroke-width="3" stroke-linecap="round" pathLength="100" style="stroke-dasharray:18 82;animation:cmt2 2.4s linear infinite"/>{cubes}')


def art_periodic(x, y, col, c):
    """The real periodic-table silhouette (18 columns, s/d/p blocks, f-block rows) with a heat-map wave rolling across it."""
    rows = {0: [0, 17], 1: [0, 1, *range(12, 18)], 2: [0, 1, *range(12, 18)]}
    for r in (3, 4, 5, 6):
        rows[r] = list(range(18))
    rows[7] = list(range(2, 16))
    rows[8] = list(range(2, 16))
    pal = [col, c["ink"], c["leaf"], c["saffron"]]
    out = []
    for r, cols in rows.items():
        for cc in cols:
            cx, cy = x - 4 + cc * 6.1, y + 2 + r * 6.3 + (4 if r >= 7 else 0)
            fc = pal[(cc // 3 + r) % 4]
            out.append(f'<rect class="pt" x="{cx:.1f}" y="{cy:.1f}" width="5" height="5" rx="1.1" fill="{fc}" style="animation-delay:{(cc * .09 + r * .05):.2f}s"/>')
    # Bohr-style atom over the faint table: three tilted orbits, electrons riding them, a pulsing nucleus
    cx, cy, rx, ry = x + 55, y + 36, 50, 17,
    orbits, els = "", ""
    for k, ang in enumerate((0, 60, -60)):
        d = f"M{cx - rx} {cy} A{rx} {ry} 0 1 1 {cx + rx} {cy} A{rx} {ry} 0 1 1 {cx - rx} {cy}Z"
        orbits += f'<path d="{d}" fill="none" stroke="{pal[k]}" stroke-opacity=".6" stroke-width="1.4" transform="rotate({ang} {cx} {cy})"/>'
        for j in range(2):
            els += (f'<g transform="rotate({ang} {cx} {cy})"><circle class="el" r="3" fill="{pal[(k + j * 2) % 4]}" '
                    f'style="offset-path:path(\'{d}\');animation-duration:{3.2 + k * .5}s;animation-delay:-{j * (1.6 + k * .25):.2f}s"/></g>')
    nuc = (f'<circle class="npl" cx="{cx}" cy="{cy}" r="9" fill="{c["leaf"]}" opacity=".35"/>'
           f'<circle cx="{cx - 2.5}" cy="{cy - 2}" r="3.6" fill="{c["leaf"]}"/><circle cx="{cx + 2.6}" cy="{cy - 1}" r="3.6" fill="{col}"/>'
           f'<circle cx="{cx - .5}" cy="{cy + 3}" r="3.6" fill="{c["ink"]}"/>')
    return f'<g opacity=".2">{"".join(out)}</g>' + orbits + nuc + els


def art_rack(x, y, col, c):
    """Cascade juggling: three numbered pool balls arc between two hands, with Hi / Lo chevrons pulsing."""
    nf, q = typo.font(typo.MONO_B), chr(39)
    lx, rx_, hy = x + 26, x + 86, y + 58
    d = (f"M{lx} {hy} C{lx - 6} {y - 14} {rx_ + 6} {y - 14} {rx_} {hy} "
         f"C{rx_ + 6} {y + 20} {lx - 6} {y + 20} {lx} {hy}Z")
    balls = ""
    for k, (num, fc) in enumerate((("3", c["leaf"]), ("8", col), ("12", c["ink"]))):
        nd, nw = nf.path(num, 8.5, 0, 0)
        balls += (f'<g class="el" style="offset-path:path({q}{d}{q});animation-duration:3.3s;animation-delay:-{k * 1.1:.1f}s">'
                  f'<circle r="8.5" fill="{fc}"/><circle r="5.2" fill="#fff"/><circle cx="-3.2" cy="-4" r="1.6" fill="#fff" opacity=".6"/>'
                  f'<path d="{nd}" transform="translate({-nw / 2:.1f} 3)" fill="#101521"/></g>')
    hands = "".join(f'<path class="hand" d="M{hx - 12} {hy - 2} Q{hx} {hy + 14} {hx + 12} {hy - 2}" fill="none" stroke="{col}" stroke-width="3.4" stroke-linecap="round" style="animation-delay:{i * -.55:.2f}s"/>'
                    for i, hx in enumerate((lx, rx_)))
    hilo = (f'<path class="hi" d="M{x + 2} {y + 8} l6 -6 l6 6" fill="none" stroke="{c["leaf"]}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path class="lo" d="M{x + 104} {y + 70} l6 6 l6 -6" fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" transform="translate(-12 -6)"/>')
    return hands + balls + hilo


def art_tasks(x, y, col, c):
    """Productivity list: rows tick themselves off one by one, a progress bar fills underneath."""
    pal = [col, c["ink"], c["leaf"]]
    rows = ""
    for k, w in enumerate((62, 46, 72)):
        ry = y + 6 + k * 19
        rows += (f'<rect x="{x}" y="{ry}" width="14" height="14" rx="4" fill="none" stroke="{pal[k]}" stroke-width="2"/>'
                 f'<path class="tk" d="M{x + 3.5} {ry + 7.5} L{x + 6.5} {ry + 10.5} L{x + 11} {ry + 4}" fill="none" stroke="{pal[k]}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" pathLength="100" style="animation-delay:{k * .9:.1f}s"/>'
                 f'<rect x="{x + 22}" y="{ry + 4.5}" width="{w}" height="5" rx="2.5" fill="{c["muted"]}" opacity=".5"/>'
                 f'<rect class="tkl" x="{x + 22}" y="{ry + 6}" width="{w}" height="2" rx="1" fill="{pal[k]}" style="animation-delay:{k * .9:.1f}s"/>')
    bar = (f'<rect x="{x}" y="{y + 66}" width="100" height="5" rx="2.5" fill="{col}" opacity=".2"/>'
           f'<rect class="tkb" x="{x}" y="{y + 66}" width="100" height="5" rx="2.5" fill="{c["saffron"]}"/>')
    return rows + bar


ART = {"ultimatecraft": art_voxels, "loci": art_graph, "attendtrack": art_ring, "meridian": art_sky, "terminal": art_terminal, "chain": art_chain,
       "periodic": art_periodic, "rack": art_rack, "tasks": art_tasks}
ART_CSS = ("@keyframes hand{0%,100%{transform:translateY(0)}50%{transform:translateY(2.5px)}}.hand{animation:hand 1.65s ease-in-out infinite}"
           "@keyframes eo{to{offset-distance:100%}}.el{offset-rotate:0deg;animation:eo 3.2s linear infinite}"
           "@keyframes npl{0%,100%{transform:scale(.8);opacity:.2}50%{transform:scale(1.25);opacity:.5}}.npl{transform-box:fill-box;transform-origin:center;animation:npl 2s ease-in-out infinite}"
           "@keyframes vd{0%{transform:translateY(-22px);opacity:0}14%,82%{transform:translateY(0);opacity:1}94%,100%{transform:translateY(0);opacity:0}}.vd{animation:vd 5.5s ease-out infinite backwards}"
           "@keyframes bar{0%,10%{transform:scaleY(0)}35%,85%{transform:scaleY(1)}100%{transform:scaleY(0)}}.bar{transform-box:fill-box;transform-origin:bottom;animation:bar 5s ease-in-out infinite}"
           "@keyframes pt{0%,100%{opacity:.35}50%{opacity:1}}.pt{animation:pt 3.2s ease-in-out infinite}"
           "@keyframes rkb{0%,100%{transform:translate(0,0)}50%{transform:translate(2px,-2px)}}.rk0{animation:rkb 2.2s ease-in-out infinite}.rk1{animation:rkb 2.2s ease-in-out infinite;animation-delay:-.7s}.rk2{animation:rkb 2.2s ease-in-out infinite;animation-delay:-1.4s}"
           "@keyframes cue{0%,10%{transform:translateX(-4px)}45%,100%{transform:translateX(34px)}}.cue{animation:cue 3s cubic-bezier(.3,0,.2,1) infinite alternate}"
           "@keyframes hl{0%,100%{opacity:.25}50%{opacity:1}}.hi{animation:hl 1.6s ease-in-out infinite}.lo{animation:hl 1.6s ease-in-out infinite;animation-delay:-.8s}"
           "@keyframes tk{0%,12%{stroke-dasharray:0 100}30%,88%{stroke-dasharray:100 0}100%{stroke-dasharray:0 100}}.tk{animation:tk 5s ease-in-out infinite}"
           "@keyframes tkl{0%,15%{transform:scaleX(0)}35%,88%{transform:scaleX(1)}100%{transform:scaleX(0)}}.tkl{transform-box:fill-box;transform-origin:left;animation:tkl 5s ease-in-out infinite}"
           "@keyframes tkb{0%{transform:scaleX(0)}70%,88%{transform:scaleX(1)}100%{transform:scaleX(0)}}.tkb{transform-box:fill-box;transform-origin:left;animation:tkb 5s ease-in-out infinite}"
"@keyframes tln{0%,8%{transform:scaleX(0)}35%,85%{transform:scaleX(1)}100%{transform:scaleX(0)}}.tln{transform-box:fill-box;transform-origin:left;animation:tln 5s ease-in-out infinite}"
           "@keyframes car{0%,49%{opacity:1}50%,100%{opacity:0}}.car{animation:car 1s steps(1) infinite}"
           "@keyframes cmt2{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
           "@keyframes vx{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}.vx1{animation:vx 2.4s ease-in-out infinite}.vx2{animation:vx 2.4s ease-in-out infinite;animation-delay:-.8s}.vx3{animation:vx 2.4s ease-in-out infinite;animation-delay:-1.6s}"
           "@keyframes gdraw{0%{stroke-dashoffset:100}50%,80%{stroke-dashoffset:0}100%{stroke-dashoffset:-100}}"
           "@keyframes rgp{0%{stroke-dashoffset:var(--c)}45%,85%{stroke-dashoffset:calc(var(--c) * .22)}100%{stroke-dashoffset:var(--c)}}.rgp{stroke-dasharray:var(--c);animation:rgp 5s ease-in-out infinite}"
           "@keyframes chk{0%,30%{stroke-dasharray:0 100}55%,85%{stroke-dasharray:100 0}100%{stroke-dasharray:0 100}}.chk{animation:chk 5s ease-in-out infinite}"
           "@keyframes sun{0%{transform:rotate(-75deg)}100%{transform:rotate(75deg)}}.sun{animation:sun 6s ease-in-out infinite alternate}"
           "@keyframes sunr{0%{r:9;opacity:.8}100%{r:20;opacity:0}}.sunr{animation:sunr 1.8s ease-out infinite}")



def project_card(p: dict, mode: str, wide: bool = False) -> str:
    """Name, description, languages and the project's own drawing. `wide` spans the full README width."""
    c = PAL[mode]
    w, h = (W, 190) if wide else (420, 246)
    bf, k = typo.font(typo.BODY), 1.35 if wide else 1.0
    size = min(24.0, 24.0 * 236 / width(p["name"], 24, .18, .14))
    ty = 36 if wide else 34
    name, _ = letters(p["name"], 28, ty, size, c["ink"], .18, .14)
    dy = 98 if wide else 124
    lines = bf.wrap(p["desc"], 15, 520 if wide else 364)[:4]
    desc = "".join(text(ln, 28, dy + i * 22, 15, c["muted"], typo.BODY) for i, ln in enumerate(lines))
    langs = text(", ".join(p["chips"]), 28, h - 24, 14, c["ink"], typo.HEAD)
    art = ART[p.get("art", p["key"])](0, 0, c["saffron"], c)
    pos = f"translate({w - 28 - 116 * k:.0f} {44 if wide else 28}) scale({k})"
    edge = cham(1, 1, w - 2, h - 2, 22)
    body = (f'<path d="{edge}" fill="{c["card"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
            f'<path d="M28 {ty + size + 14:.0f} h40" stroke="{c["saffron"]}" stroke-width="4"/><g transform="{pos}">{art}</g>{name}{desc}{langs}')
    return doc(w, h, body, ART_CSS, "", f'{p["name"]}: {p["desc"]}')


def build():
    for m in MODES:
        write(OUT / "sections" / f"toolbox-{m}.svg", toolbox(m))
