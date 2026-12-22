"""Introduction, link buttons and the "explore" banner. All text is drawn, so every image needs a full alt text in readme.py."""
from __future__ import annotations

from . import fx
from .common import PAL, MODES, OUT, doc, icon, screen, typo, write
from .hero import W, raised, text
from .lettering import solid
from .solid import darken, lighten, slab, sphere_defs
from .work import ART, ART_CSS, PAD

INTRO = [
    "I'm doing my B.Tech in Computer Science at Heritage Institute of Technology, Kolkata (2026 to 2030).",
    "Right now I'm learning machine learning and data science, and trying out LLM apps and automation.",
]
BUILD = ["full-stack web apps", "Android apps", "games in C and OpenGL", "on-chain games", "AI experiments"]
ASK = "I'm looking for an internship"
MAIL = "rajdipdharofficial@gmail.com"
PRESS = "@keyframes prs{0%,80%,100%{transform:translateY(0)}90%{transform:translateY(6px)}}.prs{animation:prs 3.4s ease-in-out infinite}"
NUDGE = "@keyframes ndg{0%,100%{transform:translate(0,0)}50%{transform:translate(var(--nx),var(--ny))}}.ndg{animation:ndg 1.1s ease-in-out infinite}"
INK = "#0B0E33"
GLOW = ("@keyframes glo{0%,100%{opacity:.25}50%{opacity:.8}}.glo{animation:glo 2s ease-in-out infinite}"
        "@keyframes gls{0%,55%{transform:translateX(0)}100%{transform:translateX(620px)}}.gls{animation:gls 3s ease-in infinite}")


def _key(x, y, w, h, c, col, uid, depth=8, r=15) -> tuple[str, str]:
    """(base, cap) of a coloured push button."""
    base = "".join(f'<rect x="{x + k * .5}" y="{y + k}" width="{w}" height="{h}" rx="{r}" fill="{darken(col, .3 + .35 * k / depth)}"/>' for k in range(depth, 0, -1))
    cap = (f'<linearGradient id="{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{lighten(col, .38)}"/><stop offset=".6" stop-color="{col}"/></linearGradient><clipPath id="{uid}c"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#{uid})"/><g clip-path="url(#{uid}c)"><rect class="gls" x="{x - 60}" y="{y}" width="36" height="{h}" fill="url(#shine)" transform="skewX(-14)"/></g>'
           f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="{r - 1}" fill="none" stroke="#fff" stroke-opacity=".55"/>')
    halo = f'<rect class="glo" x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="{r + 4}" fill="none" stroke="{col}" stroke-width="5"/>'
    return halo + base, cap


def intro(mode: str) -> str:
    """Sits beside the portrait (320 wide): name drawn, trades typed, lines rising in."""
    c, w, h = screen(mode), 520, 326
    head, _ = solid("HI, I'M RAJDIP", 26, 26, 33, c, 7, .19, .15, sweep=True)
    lead = "I build "
    x = 26 + typo.font(typo.HEAD).width(lead, 22)
    trade, tcss = fx.typed(BUILD, x, 104, 22, "bd", c["saffron"], "#fff")
    lines, y = [], 138
    for para in INTRO:
        for ln in typo.font(typo.MEDIUM).wrap(para, 15.4, w - 62):
            lines.append((ln, 26, y, 15.4, typo.MEDIUM))
            y += 22
        y += 6
    copy, css = raised(lines, c, depth=1)
    base, cap = _key(24, 252, w - 60, 46, c, c["saffron"], "ask", 8)
    ask = f'{base}<g class="prs">{cap}{icon("gmail", 42, 265, 20, INK)}{text(ASK, 74, 272, 16, INK, typo.HEAD)}{text(MAIL, 74, 289, 11.5, INK)}{_arrow(w - 62, 275, INK)}</g>'
    rise = "".join(f'<g class="up" style="animation-delay:-{i * 1.3:.1f}s">{text(t, x_, h, 17, col, typo.MONO_B)}</g>' for i, (t, x_, col) in enumerate((("{ }", 40, c["leaf"]), ("</>", 150, c["saffron"]), ("0101", 250, c["indigo"]), ("fn()", 350, c["leaf"]), ("#", 430, c["saffron"]), ("=>", 470, "#fff"))))
    up = "@keyframes up{0%{transform:translateY(10px);opacity:0}20%{opacity:.4}100%{transform:translateY(-330px);opacity:0}}.up{animation:up 7.8s linear infinite}"
    return doc(w, h, f'{slab(0, 0, w, h, c, 10, 22)}<clipPath id="ic"><rect width="{w - 10}" height="{h - 10}" rx="22"/></clipPath><g clip-path="url(#ic)">{rise}</g>{head}{text(lead, 26, 104, 22, "#fff", typo.HEAD)}{trade}{copy}{ask}',
               css + tcss + PRESS + NUDGE + GLOW + up, "", "Hi, I'm Rajdip. I build " + ", ".join(BUILD) + ". " + " ".join(INTRO) + f" {ASK}: {MAIL}")


def _arrow(x, y, col, down=False) -> str:
    d = f"M{x} {y - 9} V{y + 5} M{x - 6} {y - 1} L{x} {y + 5} L{x + 6} {y - 1}" if down else f"M{x - 9} {y} H{x + 6} M{x} {y - 6} L{x + 6} {y} L{x} {y + 6}"
    tray = f'<path d="M{x - 10} {y + 7} V{y + 11} H{x + 10} V{y + 7}" fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' if down else ""
    return f'<g class="ndg" style="--nx:{0 if down else 5}px;--ny:{-4 if down else 0}px"><path d="{d}" fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>{tray}'


# slug: (label, second line, kind)
BUTTONS = {
    "download-windows": ("Download", "for Windows", "down"), "download-android": ("Download", "for Android", "down"), "download-macos": ("Download", "for macOS", "down"),
    "download-linux": ("Download", "for Linux", "down"), "download-build": ("Download", "latest build", "down"),
    "live": ("Open it", "live site", "go"), "source": ("Source", "on GitHub", "code"), "source-wide": ("Source code", "on GitHub", "code"),
}


def button(slug: str, mode: str) -> str:
    """Push button. Two of them are as wide as a project card, the wide one is exactly that wide."""
    label, sub, kind = BUTTONS[slug]
    c = screen(mode)
    cell = 430 if slug == "source-wide" else 215
    w, h = cell - 2 * PAD - 5, 54
    base, cap = _key(PAD, 5, w, h, c, c[{"down": "saffron", "go": "leaf", "code": "indigo"}[kind]], "btn")
    ink = "#fff" if kind == "code" else INK
    mark = f'<g class="spn">{icon("github", PAD + 18, 18, 27, ink)}</g>' if kind == "code" else _arrow(PAD + 32, 31, ink, kind == "down")
    end = _arrow(PAD + w - 26, 32, ink) if cell > 215 else ""
    face = f'{mark}{text(label, PAD + 62, 30, 17, ink, typo.HEAD)}{text(sub, PAD + 62, 47, 12, ink)}{end}'
    spin = f"@keyframes spn{{0%,70%{{transform:rotate(0)}}100%{{transform:rotate(360deg)}}}}.spn{{transform-origin:{PAD + 31}px 31px;animation:spn 5s ease-in-out infinite}}"
    return doc(cell, 76, f'{base}<g class="prs">{cap}{face}</g>', PRESS + NUDGE + GLOW + spin, "", f"{label} {sub}")


def planet(cx: float, cy: float, r: float, c: dict) -> tuple[str, str, str]:
    """(behind, body, css): a tricolour world with drifting bands and a halo."""
    bands = "".join(f'<rect class="pb" x="{cx - 3 * r}" y="{cy - r + i * r / 4.5:.1f}" width="{r * 1.4:.0f}" height="{r / 11:.1f}" rx="{r / 22:.1f}" fill="#fff" opacity=".45" style="animation-delay:-{i * 1.37:.2f}s;animation-duration:{5 + i % 3 * 2}s"/>' for i in range(9))
    defs = (f'<defs><linearGradient id="pl" x1=".3" y1="0" x2=".7" y2="1"><stop offset=".05" stop-color="{c["saffron"]}"/><stop offset=".5" stop-color="#fff"/><stop offset=".95" stop-color="{c["leaf"]}"/></linearGradient>'
            f'<radialGradient id="ps" cx=".3" cy=".28" r=".85"><stop offset="0" stop-color="#fff" stop-opacity=".6"/><stop offset=".35" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="{c["deep"]}" stop-opacity=".9"/></radialGradient>'
            f'<radialGradient id="ph"><stop offset=".45" stop-color="{c["indigo"]}" stop-opacity=".9"/><stop offset="1" stop-color="{c["indigo"]}" stop-opacity="0"/></radialGradient><clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>')
    css = (f"@keyframes pb{{to{{transform:translateX({r * 5:.0f}px)}}}}.pb{{animation:pb 6s linear infinite}}"
           "@keyframes pls{0%,100%{transform:scale(.92);opacity:.7}50%{transform:scale(1.1);opacity:1}}.pls{transform-box:fill-box;transform-origin:center;animation:pls 3.4s ease-in-out infinite}")
    return (f'{defs}<circle class="pls" cx="{cx}" cy="{cy}" r="{r * 1.9:.0f}" fill="url(#ph)"/>',
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#pl)"/><g clip-path="url(#pc)">{bands}</g><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#ps)"/>', css)


def explore(mode: str) -> str:
    """Banner for docs/explore.html: project models really orbiting a planet, passing behind it and in front of it."""
    c, h, secs = screen(mode), 344, 24
    cx, cy, rx, ry = 606, 166, 178, 74
    back, body, pcss = planet(cx, cy, 62, c)
    ring = f"M{-rx} 0 A{rx} {ry} 0 1 1 {rx} 0 A{rx} {ry} 0 1 1 {-rx} 0Z"
    css = (ART_CSS + pcss + PRESS + NUDGE + GLOW + "@keyframes ob{to{offset-distance:100%}}.ob{offset-rotate:0deg;offset-path:path('" + ring + f"');animation:ob {secs}s linear infinite}}"
           f"@keyframes sz{{0%,50%,100%{{transform:scale(.6)}}25%{{transform:scale(.42)}}75%{{transform:scale(.86)}}}}.sz{{animation:sz {secs}s ease-in-out infinite}}"
           f"@keyframes bk{{0%,50%{{opacity:1}}50.01%,100%{{opacity:0}}}}.bk{{animation:bk {secs}s linear infinite}}@keyframes fr{{0%,50%{{opacity:0}}50.01%,100%{{opacity:1}}}}.fr{{animation:fr {secs}s linear infinite}}"
           "@keyframes wrp{from{transform:scale(.1);opacity:0}40%{opacity:1}to{transform:scale(1.9);opacity:0}}"
           f".wrp{{transform-origin:{cx}px {cy}px;animation:wrp 3.6s linear infinite}}@keyframes pth{{to{{stroke-dashoffset:-60}}}}.pth{{animation:pth 1.6s linear infinite}}")
    r = fx.rng(11)
    stars = "".join(f'<g class="wrp" style="animation-delay:-{k * .6:.1f}s">' + "".join(f'<circle cx="{cx + r.uniform(-330, 240):.0f}" cy="{cy + r.uniform(-150, 150):.0f}" r="{r.choice([1, 1.5, 2])}" fill="{r.choice(["#fff", "#FFC79E", "#A9F9D6"])}"/>' for _ in range(16)) + "</g>" for k in range(6))
    keys = ["ultimatecraft", "periodic", "rack", "attendtrack", "tasks", "loci"]

    def fleet(side):
        # without motion everything would sit on the start of the path, so the far copy is hidden there
        return "".join(f'<g class="ob" style="animation-delay:-{i * secs / len(keys):.2f}s"><g class="{side}" style="animation-delay:-{i * secs / len(keys):.2f}s"><g class="sz" style="animation-delay:-{i * secs / len(keys):.2f}s">{ART[k](c)}</g></g></g>' for i, k in enumerate(keys))
    at = f'transform="translate({cx} {cy}) rotate(-7)"'
    path = f'<path class="pth" d="{ring}" pathLength="600" fill="none" stroke="{c["leaf"]}" stroke-width="2.5" stroke-dasharray="14 46" stroke-linecap="round" opacity=".9"/><path d="{ring}" fill="none" stroke="{c["indigo"]}" stroke-width="9" opacity=".25"/>'
    head = solid("PROJECT", 28, 36, 40, c, 8, .19, .15, uid="e1", sweep=True)[0] + solid("WORLD", 28, 94, 40, c, 8, .19, .15, uid="e2", sweep=True, t0=.4)[0]
    copy, rcss = raised([(ln, 28, 174 + i * 24, 16, typo.MEDIUM) for i, ln in enumerate(["All my repositories, floating", "in one 3D galaxy. Drag it,", "zoom in, click an island."])], c, depth=1)
    base, cap = _key(28, 256, 216, 52, c, c["leaf"], "xb", 10)
    go = f'{base}<g class="prs">{cap}{text("Launch", 56, 289, 20, INK, typo.HEAD)}{_arrow(208, 283, INK)}</g>'
    return doc(W, h, f'{slab(0, 0, W, h, c, 12, 24)}<clipPath id="xc"><rect x="1" y="1" width="{W - 14}" height="{h - 14}" rx="23"/></clipPath><g clip-path="url(#xc)">{stars}{back}<g {at}>{path}{fleet("bk")}</g>{body}<g {at}>{fleet("fr")}</g></g>{head}{copy}{go}',
               css + rcss, sphere_defs(c), "Project World: all my repositories as islands in a 3D galaxy")


def build():
    for m in MODES:
        write(OUT / "sections" / f"intro-{m}.svg", intro(m))
        write(OUT / "sections" / f"explore-{m}.svg", explore(m))
        for slug in BUTTONS:
            write(OUT / "buttons" / f"{slug}-{m}.svg", button(slug, m))
