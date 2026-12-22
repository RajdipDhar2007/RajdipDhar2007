"""Introduction, link buttons and the "explore" banner. All text is drawn, so every image needs a full alt text in readme.py."""
from __future__ import annotations

from .common import PAL, MODES, OUT, doc, icon, typo, write
from .hero import W, raised, text
from .lettering import solid, width
from .solid import darken, lighten, slab, sphere, sphere_defs, wheel3d
from .work import ART, ART_CSS, PAD

INTRO = [
    "I'm doing my B.Tech in Computer Science at Heritage Institute of Technology, Kolkata (2026 to 2030).",
    "I build web apps, Android apps and games. One of them is UltimateCraft, a voxel survival game written from scratch in C and OpenGL.",
    "Now I'm learning machine learning and data science, and trying out LLM apps and automation.",
]
ASK = "I'm looking for an internship"
MAIL = "rajdipdharofficial@gmail.com"
PRESS = "@keyframes prs{0%,80%,100%{transform:translateY(0)}90%{transform:translateY(5px)}}.prs{animation:prs 7s ease-in-out infinite}"
NUDGE = "@keyframes ndg{0%,100%{transform:translate(0,0)}50%{transform:translate(var(--nx),var(--ny))}}.ndg{animation:ndg 2.8s ease-in-out infinite}"
INK = "#2A2340"


def _key(x, y, w, h, c, col, uid, depth=8, r=15) -> tuple[str, str]:
    """(base, cap) of a coloured push button."""
    base = "".join(f'<rect x="{x + k * .5}" y="{y + k}" width="{w}" height="{h}" rx="{r}" fill="{darken(col, .3 + .35 * k / depth)}"/>' for k in range(depth, 0, -1))
    cap = (f'<linearGradient id="{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{lighten(col, .3)}"/><stop offset="1" stop-color="{col}"/></linearGradient>'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#{uid})"/><rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="{r - 1}" fill="none" stroke="#fff" stroke-opacity=".35"/>')
    return base, cap


def intro(mode: str) -> str:
    """Sits beside the portrait (320 wide), as wide as the rest of the row."""
    c, w, h = PAL[mode], 520, 326
    head, _ = solid("HI, I'M RAJDIP", 26, 26, 27, c, 6, .18, .15, sweep=True)
    lines, y = [], 88
    for para in INTRO:
        for ln in typo.font(typo.MEDIUM).wrap(para, 15.2, w - 66):
            lines.append((ln, 26, y, 15.2, typo.MEDIUM))
            y += 21
        y += 6
    copy, css = raised(lines, c, depth=1)
    base, cap = _key(24, 252, w - 60, 46, c, c["saffron"], "ask", 7)
    ask = f'{base}<g class="prs">{cap}{icon("gmail", 42, 265, 20, INK)}{text(ASK, 74, 272, 15.5, INK, typo.HEAD)}{text(MAIL, 74, 289, 11.5, INK)}{_arrow(w - 62, 275, INK)}</g>'
    return doc(w, h, f'{slab(0, 0, w, h, c, 10, 22)}{head}{copy}{ask}', css + PRESS + NUDGE, "", "Hi, I'm Rajdip. " + " ".join(INTRO) + f" {ASK}: {MAIL}")


def _arrow(x, y, col, down=False) -> str:
    d = f"M{x} {y - 9} V{y + 5} M{x - 6} {y - 1} L{x} {y + 5} L{x + 6} {y - 1}" if down else f"M{x - 9} {y} H{x + 6} M{x} {y - 6} L{x + 6} {y} L{x} {y + 6}"
    tray = f'<path d="M{x - 10} {y + 7} V{y + 11} H{x + 10} V{y + 7}" fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' if down else ""
    return f'<g class="ndg" style="--nx:{0 if down else 5}px;--ny:{-4 if down else 0}px"><path d="{d}" fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>{tray}'


# slug: (label, second line, kind)
BUTTONS = {
    "download-windows": ("Download", "for Windows", "down"), "download-android": ("Download", "for Android", "down"), "download-macos": ("Download", "for macOS", "down"),
    "download-linux": ("Download", "for Linux", "down"), "download-build": ("Download", "latest build", "down"),
    "live": ("Open it", "live site", "go"), "source": ("Source", "on GitHub", "code"), "source-wide": ("Source code", "on GitHub", "code"),
    "repositories": ("All my repositories", "everything else I have made", "code"),
}


def button(slug: str, mode: str) -> str:
    """Push button. Two of them are as wide as a project card, the wide ones are exactly that wide."""
    label, sub, kind = BUTTONS[slug]
    c = PAL[mode]
    cell = {"source-wide": 430, "repositories": 860}.get(slug, 215)
    w, h = cell - 2 * PAD - 5, 54
    if kind == "code":
        ink, second = c["ink"], c["muted"]
        base, cap = "", slab(PAD, 4, w + 5, h + 9, c, 9, 15)
        mark = icon("github", PAD + 18, 17, 26, c["icons"][1])
    else:
        ink = second = INK
        base, cap = _key(PAD, 4, w, h, c, c["saffron" if kind == "down" else "leaf"], "btn")
        mark = _arrow(PAD + 32, 30, INK, kind == "down")
    end = _arrow(PAD + w - 26, 31, ink) if kind == "code" and cell > 215 else ""
    face = f'{mark}{text(label, PAD + 62, 29, 16.5, ink, typo.HEAD)}{text(sub, PAD + 62, 46, 11.8, second)}{end}'
    return doc(cell, 74, f'{base}<g class="prs">{cap}{face}</g>', PRESS + NUDGE, "", f"{label} {sub}")


def explore(mode: str) -> str:
    """Banner for docs/explore.html: project models floating round the wheel."""
    c, h = PAL[mode], 330
    wheel, wcss = wheel3d(610, 150, 84, c, 18, 34, 16, 70, uid="xw")
    css = ART_CSS + wcss + PRESS + NUDGE + "@keyframes hv{0%,100%{transform:translateY(-5px)}50%{transform:translateY(6px)}}.hv{animation:hv 9s ease-in-out infinite}"
    spots = [("ultimatecraft", 455, 92, .74), ("periodic", 770, 86, .74), ("rack", 480, 236, .8), ("tasks", 768, 234, .7), ("attendtrack", 624, 270, .62)]
    ring = f'<ellipse cx="612" cy="172" rx="206" ry="98" fill="none" stroke="{c["muted"]}" stroke-opacity=".45" stroke-width="1.5" stroke-dasharray="2 9" stroke-linecap="round"/>'
    items = "".join(f'<g class="hv" style="animation-delay:-{i * 1.9:.1f}s"><g transform="translate({x} {y}) scale({s})">{ART[k](c)}</g></g>' for i, (k, x, y, s) in enumerate(spots))
    head = solid("PROJECT", 30, 42, 33, c, 7, .18, .15, uid="e1", sweep=True)[0] + solid("WORLD", 30, 94, 33, c, 7, .18, .15, uid="e2", sweep=True)[0]
    copy, rcss = raised([(ln, 30, 168 + i * 24, 16, typo.MEDIUM) for i, ln in enumerate(["Every project is an island in 3D.", "Drag to look around, then click", "one to see what it is."])], c, depth=1)
    base, cap = _key(30, 246, 196, 48, c, c["leaf"], "xb", 9)
    go = f'{base}<g class="prs">{cap}{text("Fly around", 54, 276, 18, INK, typo.HEAD)}{_arrow(196, 270, INK)}</g>'
    return doc(W, h, f'{slab(0, 0, W, h, c, 12, 24)}{ring}{wheel}{items}{head}{copy}{go}', css + rcss, sphere_defs(c), "Project World: fly around my projects in 3D")


def build():
    for m in MODES:
        write(OUT / "sections" / f"intro-{m}.svg", intro(m))
        write(OUT / "sections" / f"explore-{m}.svg", explore(m))
        for slug in BUTTONS:
            write(OUT / "buttons" / f"{slug}-{m}.svg", button(slug, m))
