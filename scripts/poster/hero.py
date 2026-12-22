"""Header, section titles, live status strip, contact buttons and footer."""
from __future__ import annotations
import math

from .common import PAL, MODES, OUT, doc, icon, rng, typo, write
from .lettering import solid
from .solid import darken, lighten, mix, slab, sphere, sphere_defs, wheel3d

W = 860


def text(s: str, x: float, y: float, size: float, fill: str, font: str = typo.MEDIUM, anchor: str = "start") -> str:
    """Outlined text (web fonts do not load inside <img> SVGs)."""
    f = typo.font(font)
    if anchor != "start":
        x -= f.width(s, size) / (2 if anchor == "middle" else 1)
    return f'<path d="{f.path(s, size, x, y)[0]}" fill="{fill}"/>'


def raised(lines: list[tuple], c: dict, uid: str = "p", depth: int = 2, step: float = .12) -> tuple[str, str]:
    """Running text as shallow solid letters: gradient face, a band of light, lines rising in one after another.

    `lines` holds (text, x, baseline, size, font); returns (svg, css)."""
    defs = faces = ""
    x0, x1 = min(ln[1] for ln in lines), max(ln[1] + typo.font(ln[4]).width(ln[0], ln[3]) for ln in lines)
    y0, y1 = min(ln[2] - ln[3] for ln in lines), max(ln[2] for ln in lines)
    for i, (s, x, y, size, f) in enumerate(lines):
        defs += f'<path id="{uid}{i}" d="{typo.font(f).path(s, size, x, y)[0]}"/>'
        side = "".join(f'<use href="#{uid}{i}" x="{k * .6:.1f}" y="{k * .8:.1f}" fill="{c["edge"]}" opacity="{.8 if c["dark"] else 1}"/>' for k in range(depth, 0, -1))
        faces += f'<g class="rs" style="animation-delay:{i * step:.2f}s">{side}<use href="#{uid}{i}" fill="url(#{uid}g)"/></g>'
    stops = "".join(f'<stop offset="{o}" stop-color="{col}"/>' for o, col in zip((0, .5, 1), c["body"]))
    mask = "".join(f'<use href="#{uid}{i}" fill="#fff"/>' for i in range(len(lines)))
    svg = (f'<defs>{defs}<linearGradient id="{uid}g" gradientUnits="userSpaceOnUse" x1="{x0}" y1="{y0}" x2="{x1:.0f}" y2="{y1}">{stops}</linearGradient><mask id="{uid}m">{mask}</mask></defs>{faces}'
           f'<g mask="url(#{uid}m)"><g class="swp"><rect x="{x0 - 110}" y="{y0 - 10}" width="80" height="{y1 - y0 + 20:.0f}" fill="url(#shine)" opacity="{1 if c["dark"] else .35}"/></g></g>')
    return svg, "@keyframes rs{from{transform:translateY(10px);opacity:.2}}.rs{animation:rs .9s cubic-bezier(.2,.8,.2,1) both}"


# ------------------------------------------------------------------ header
def _terrain(c: dict, horizon: float, h: float) -> str:
    """Low-poly hills in true perspective: each facet is shaded by its slope towards the light."""
    r, f, cam = rng(24), 420.0, 2.1
    zs = [15, 12.4, 10.3, 8.6, 7.2, 6.05, 5.1, 4.3, 3.65, 3.1]
    xs = [i * 1.35 for i in range(-17, 18)]

    def height(x, i):
        far = 1 - i / (len(zs) - 1)
        return max(0, (.35 + 1.5 * far) * (.5 + .5 * math.sin(x * .55 + i * .9)) * r.uniform(.45, 1.1) * far)
    grid = [[(x, height(x, i), z) for x in xs] for i, z in enumerate(zs)]
    P = lambda p: (W / 2 + f * p[0] / p[2], horizon + f * (cam - p[1]) / p[2] - f * cam / zs[0])  # noqa: E731
    out = ""
    for i in range(len(zs) - 1):
        for j in range(len(xs) - 1):
            a, b, d, e = grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]
            for tri in ((a, b, e), (b, d, e)):
                pts = [P(p) for p in tri]
                if max(p[0] for p in pts) < 0 or min(p[0] for p in pts) > W or min(p[1] for p in pts) > h:
                    continue
                u, v = ([q[k] - tri[0][k] for k in range(3)] for q in tri[1:])
                n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                ln = math.sqrt(sum(q * q for q in n)) or 1
                lit = abs(n[1]) / ln * .55 + max(0, (n[0] if n[1] < 0 else -n[0]) / ln) * .6 + .1
                near = i / len(zs)
                col = mix(mix(c["sky1"], c["indigo"], min(1, .05 + .95 * lit)), c["face"], .1 + .62 * near)
                out += f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="{col}" stroke="{mix(col, c["indigo"], .22)}" stroke-width=".7"/>'
    return out


def header(mode: str) -> str:
    """The name as solid letters over low-poly hills, with a slowly turning 24-spoke wheel and two small moons."""
    c, H = PAL[mode], 384
    cx, cy, r = 684, 158, 118
    wheel, css = wheel3d(cx, cy, r, c, 24, 38, 14, 120)
    # tilted orbit; moons are drawn twice, clipped to the far half (behind the wheel) and the near half (in front)
    rx, ry, tilt = 166, 40, -14
    orbit = f"M{-rx} 0 A{rx} {ry} 0 1 1 {rx} 0 A{rx} {ry} 0 1 1 {-rx} 0Z"
    css += ("@keyframes tw{0%,100%{opacity:.12}50%{opacity:.65}}.tw{animation:tw 7s ease-in-out infinite}"
            "@keyframes au{0%,100%{transform:translate(0,0)}50%{transform:translate(90px,18px)}}.au{animation:au 24s ease-in-out infinite}.au2{animation:au 31s ease-in-out infinite reverse}"
            "@keyframes go{to{offset-distance:100%}}.mo{offset-rotate:0deg;offset-path:path('" + orbit + "');animation:go 30s linear infinite}"
            "@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}.fl{animation:fl 11s ease-in-out infinite}")
    moons = f'<g class="mo">{sphere(0, 0, 12, "saffron")}</g><g class="mo" style="animation-delay:-17s">{sphere(0, 0, 8, "leaf")}</g>'
    at = f'transform="translate({cx} {cy + 6}) rotate({tilt})"'
    half = lambda cid: f'<g {at}><g clip-path="url(#{cid})"><path d="{orbit}" fill="none" stroke="{c["muted"]}" stroke-opacity=".45" stroke-width="1.4"/>{moons}</g></g>'  # noqa: E731
    st = rng(5)
    stars = "".join(f'<circle cx="{st.randint(20, 840)}" cy="{st.randint(16, 210)}" r="{st.choice([.8, 1.1, 1.5])}" class="tw" style="animation-delay:-{st.uniform(0, 7):.1f}s" fill="{c["pearl"] if c["dark"] else c["indigo"]}"/>' for _ in range(46))
    first, _ = solid("RAJDIP", 46, 54, 74, c, 11, .18, .14, uid="n1", sweep=True)
    last, _ = solid("DHAR", 46, 150, 74, c, 11, .18, .14, uid="n2", sweep=True)
    fw, fh = W - 12, H - 12
    body = (f'{slab(0, 0, W, H, c, 12, 24)}<clipPath id="f"><rect x="1.5" y="1.5" width="{fw - 3}" height="{fh - 3}" rx="22.5"/></clipPath>'
            f'<g clip-path="url(#f)"><rect width="{fw}" height="{fh}" fill="url(#sky)"/><ellipse class="au" cx="180" cy="215" rx="330" ry="120" fill="url(#halo)"/><ellipse class="au2" cx="640" cy="120" rx="320" ry="190" fill="url(#halo2)"/>{stars}{_terrain(c, 268, fh)}'
            f'<g class="fl">{half("far")}{wheel}{half("near")}</g></g>'
            f'<rect x="1" y="1" width="{fw - 2}" height="{fh - 2}" rx="23" fill="none" stroke="{c["rim"]}" stroke-width="1.5"/>'
            f'{first}{last}{text("Computer science student in Kolkata", 48, 276, 20, c["ink"])}')
    defs = (sphere_defs(c) + f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["sky0"]}"/><stop offset=".8" stop-color="{c["sky1"]}"/></linearGradient>'
            f'<radialGradient id="halo"><stop offset="0" stop-color="{c["saffron"]}" stop-opacity=".2"/><stop offset="1" stop-color="{c["saffron"]}" stop-opacity="0"/></radialGradient><radialGradient id="halo2"><stop offset="0" stop-color="{c["leaf"]}" stop-opacity=".24"/><stop offset="1" stop-color="{c["leaf"]}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="far"><rect x="-200" y="-80" width="400" height="80"/></clipPath><clipPath id="near"><rect x="-200" y="0" width="400" height="80"/></clipPath>')
    return doc(W, H, body, css, defs, "Rajdip Dhar, computer science student in Kolkata")


def _rail(x0: float, x1: float, y: float, c: dict, col: str = "") -> str:
    """Thin rod."""
    col = col or c["side"]
    solid_col = col if col.startswith("#") else c["side"]
    return (f'<rect x="{x0:.1f}" y="{y + 3}" width="{x1 - x0:.1f}" height="6" rx="3" fill="{c["shadow"]}" opacity="{c["shade"] * .6}"/><rect x="{x0:.1f}" y="{y - 3}" width="{x1 - x0:.1f}" height="6" rx="3" fill="{col if col != solid_col else darken(col, .25)}"/>'
            f'<rect x="{x0 + 1:.1f}" y="{y - 2.6}" width="{x1 - x0 - 2:.1f}" height="2.4" rx="1.2" fill="{lighten(solid_col, .45)}" opacity=".6"/>')


def footer(mode: str) -> str:
    c, H, m = PAL[mode], 96, W / 2
    wheel, css = wheel3d(m, 48, 34, c, 9, 36, 16, 60)
    body = f'{_rail(20, m - 64, 48, c)}{_rail(m + 64, W - 20, 48, c)}{sphere(m - 64, 48, 8, "saffron")}{sphere(m + 64, 48, 8, "leaf")}{wheel}'
    return doc(W, H, body, css, sphere_defs(c), "")


# ------------------------------------------------------------------ section titles
def section_title(label: str, mode: str) -> str:
    """Solid lettering and a rod; two balls roll slowly towards each other and back."""
    c, H = PAL[mode], 64
    svg, w = solid(label, 2, 16, 28, c, 6, .18, .16, sweep=True)
    x0, x1 = w + 30, W - 14
    go = (x1 - x0) / 2 - 12
    css = f"@keyframes ro{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX(var(--r))}}}}.ro{{animation:ro 16s cubic-bezier(.45,0,.55,1) infinite}}"
    body = f'{svg}{_rail(x0, x1, 34, c, "url(#rod)")}<g class="ro" style="--r:{go:.0f}px">{sphere(x0, 34, 9, "saffron")}</g><g class="ro" style="--r:{-go:.0f}px">{sphere(x1, 34, 9, "leaf")}</g>'
    rod = (f'<linearGradient id="rod" gradientUnits="userSpaceOnUse" x1="{x0:.0f}" x2="{x1}"><stop offset="0" stop-color="{c["saffron"]}"/><stop offset=".5" stop-color="{c["side"]}"/><stop offset="1" stop-color="{c["leaf"]}"/></linearGradient>')
    return doc(W, H, body, css, sphere_defs(c) + rod, label.capitalize())


# ------------------------------------------------------------------ contact
def contact_button(label: str, sub: str, icon_name: str, mode: str, accent: str = "indigo") -> str:
    c, w, h = PAL[mode], 276, 84
    col = c[accent]
    tile = "".join(f'<rect x="{18 + k}" y="{16 + k}" width="40" height="40" rx="11" fill="{darken(col, .55 - .05 * (5 - k))}"/>' for k in range(5, 0, -1))
    body = (f'{slab(0, 0, w, h, c, 9, 18)}{tile}<rect x="18" y="16" width="40" height="40" rx="11" fill="{col}"/>{icon(icon_name, 27, 25, 22, "#FFFFFF" if not c["dark"] else c["deep"])}'
            f'{text(label, 74, 34, 17, c["ink"], typo.HEAD)}{text(sub, 74, 54, 11.6, c["muted"])}')
    return doc(w, h, body, "", "", f"{label}: {sub}")


# ------------------------------------------------------------------ live status strip
SLOTS = ("morning", "afternoon", "evening", "night")
SCENES = SLOTS + ("saturday", "sunday")
HOURS = {"morning": 9, "afternoon": 14, "evening": 19, "night": 23, "saturday": 12, "sunday": 12}


def greeting_svg(mode: str, line: str, stamp: str, scene: str = "morning", hour: float | None = None) -> str:
    """One sentence over a 24-hour IST rail; the ball sits at the current time, saffron by day (6 to 18), indigo at night."""
    c, H = PAL[mode], 124
    hour = HOURS[scene] if hour is None else hour
    x0, x1, y = 30, W - 42, 76
    X = lambda t: x0 + (x1 - x0) * t / 24  # noqa: E731
    size = min(18.0, 18.0 * (x1 - x0) / typo.font(typo.HEAD).width(line, 18))
    labels = "".join(text(f"{t:02d}:00", X(t), y + 28, 11.5, c["muted"], anchor="middle") for t in (6, 12, 18))
    day = 6 <= hour < 18
    css = "@keyframes ho{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}.ho{animation:ho 5s ease-in-out infinite}"
    body = (f'{slab(0, 0, W, H, c, 10, 20)}{text(line, x0, 42, size, c["ink"], typo.HEAD)}{_rail(x0, x1, y, c)}{_rail(X(6), X(18), y, c, c["saffron"])}{labels}'
            f'<ellipse cx="{X(hour) + 3:.1f}" cy="{y + 10}" rx="11" ry="3.5" fill="{c["shadow"]}" opacity="{c["shade"]}"/><g class="ho">{sphere(X(hour), y - 3, 12, "saffron" if day else "indigo")}</g>'
            f'{text(stamp, x1, y + 28, 11.5, c["muted"], anchor="end")}')
    return doc(W, H, body, css, sphere_defs(c), f"{line}. {stamp}")


TITLES = [("PROJECTS", "work"), ("TOOLS", "toolbox"), ("ON GITHUB", "stats"), ("PLAY", "play"), ("GET IN TOUCH", "connect")]


def build():
    from .arcade import arcade_card
    for m in MODES:
        write(OUT / "banners" / f"header-{m}.svg", header(m))
        write(OUT / "banners" / f"footer-{m}.svg", footer(m))
        for label, slug in TITLES:
            write(OUT / "titles" / f"{slug}-{m}.svg", section_title(label, m))
        write(OUT / "sections" / f"arcade-{m}.svg", arcade_card(m))
        write(OUT / "contact" / f"email-{m}.svg", contact_button("Email", "rajdipdharofficial@gmail.com", "gmail", m, "saffron"))
        write(OUT / "contact" / f"linkedin-{m}.svg", contact_button("LinkedIn", "rajdip-dhar", "linkedin", m, "indigo"))
        write(OUT / "contact" / f"github-{m}.svg", contact_button("GitHub", "RajdipDhar2007", "github", m, "leaf"))
