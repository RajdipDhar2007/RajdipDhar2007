"""Header, section titles, live status strip, contact buttons and footer."""
from __future__ import annotations

from . import fx
from .common import PAL, MODES, OUT, doc, icon, rng, screen, typo, write
from .lettering import solid, width
from .solid import darken, slab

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
           f'<g mask="url(#{uid}m)"><g class="swp"><rect x="{x0 - 110}" y="{y0 - 10}" width="80" height="{y1 - y0 + 20:.0f}" fill="url(#shine)"/></g></g>')
    return svg, "@keyframes rs{from{transform:translateY(10px);opacity:.2}}.rs{animation:rs .9s cubic-bezier(.2,.8,.2,1) both}"


# ------------------------------------------------------------------ header
ROLES = ["Computer science student in Kolkata", "I build full-stack web apps", "I build Android apps", "I write games from scratch in C", "I'm learning machine learning"]


def header(mode: str) -> str:
    """Neon night over the Hooghly: tricolour sun, Howrah Bridge, a river of light, and the name drawing itself."""
    c, H, hz = screen(mode), 420, 296
    cx = 424
    disc, scss = fx.sun(cx, 214, 116, c)
    st = rng(5)
    stars = "".join(f'<circle cx="{st.randint(14, 836)}" cy="{st.randint(12, 230)}" r="{st.choice([.9, 1.3, 1.9])}" class="tw" style="animation-delay:-{st.uniform(0, 3):.1f}s" fill="{st.choice(["#fff", "#fff", "#FFC79E", "#A9F9D6"])}"/>' for _ in range(80))
    # city on both banks
    town = ""
    for x in list(range(4, 150, 23)) + list(range(700, 846, 23)):
        h = st.randint(26, 78)
        town += f'<path d="M{x} {hz} V{hz - h} H{x + 20} V{hz}" fill="{c["sky0"]}" stroke="{c["indigo"]}" stroke-width="1.3"/>'
        town += "".join(f'<rect class="tw" x="{x + 4 + 6 * q}" y="{hz - h + 6 + 9 * k}" width="3" height="4" fill="{st.choice([c["saffron"], "#fff", c["leaf"]])}" style="animation-delay:-{st.uniform(0, 3):.1f}s"/>' for q in range(2) for k in range(int(h // 10)) if st.random() < .6)
    # river: rays to the horizon and waves of light rolling towards the viewer
    rays = "".join(f'<path d="M{cx + i * 16} {hz} L{cx + i * 118} {H}" stroke="{c["indigo"]}" stroke-width="1.2" opacity=".8"/>' for i in range(-9, 10))
    waves = "".join(f'<rect class="wv" x="0" y="{hz}" width="{W}" height="2" fill="{(c["saffron"], "#fff", c["leaf"])[i % 3]}" style="animation-delay:-{i * .5}s"/>' for i in range(9))
    shine = "".join(f'<rect class="rip" x="{cx - 70 + i * 6}" y="{hz + 8 + i * 12}" width="{140 - i * 12}" height="4" rx="2" fill="{(c["saffron"], "#FFD9B8", "#fff", "#A9F9D6", c["leaf"])[i % 5]}" style="animation-delay:-{i * .4}s"/>' for i in range(9))
    size, gap = 78, .16
    nw = width("RAJDIP DHAR", size, .19, gap)
    name, _ = solid("RAJDIP DHAR", (W - 12 - nw) / 2, 66, size, c, 11, .19, gap, uid="nm", sweep=True, t0=.2)
    role, rcss = fx.typed(ROLES, 262, 384, 21, "ro", "#FFFFFF", c["saffron"])
    bar = f'<rect x="222" y="356" width="406" height="42" rx="21" fill="{c["sky0"]}" fill-opacity=".82" stroke="{c["rim"]}" stroke-width="1.5"/><circle class="tw" cx="244" cy="377" r="5" fill="{c["leaf"]}"/>'
    fw, fh = W - 12, H - 12
    css = (scss + rcss + fx.METEOR_CSS +
           "@keyframes tw{0%,100%{opacity:.2}50%{opacity:1}}.tw{animation:tw 3s ease-in-out infinite}"
           "@keyframes au{0%,100%{transform:translate(0,0) scale(1)}50%{transform:translate(130px,24px) scale(1.2)}}.au{transform-box:fill-box;transform-origin:center;animation:au 9s ease-in-out infinite}.au2{animation-duration:12s;animation-direction:reverse}"
           "@keyframes bms{to{transform:rotate(360deg)}}.bms{animation:bms 50s linear infinite}"
           f"@keyframes wv{{from{{transform:translateY(0) scaleY(.4);opacity:0}}30%{{opacity:.5}}to{{transform:translateY({H - hz}px) scaleY(1.6);opacity:.9}}}}.wv{{transform-box:fill-box;animation:wv 4.5s cubic-bezier(.75,.05,1,.6) infinite}}"
           "@keyframes rip{0%,100%{transform:scaleX(.5);opacity:.4}50%{transform:scaleX(1.25);opacity:.95}}.rip{transform-box:fill-box;transform-origin:center;animation:rip 2.4s ease-in-out infinite}"
           "@keyframes lmp{0%,70%,100%{opacity:.35;transform:scale(1)}80%{opacity:1;transform:scale(2)}}.lmp{transform-box:fill-box;transform-origin:center;animation:lmp 2.6s linear infinite}"
           "@keyframes trn{to{transform:translateX(660px)}}.trn{animation:trn 6s linear infinite}"
           "@keyframes boat{0%{transform:translateX(-90px)}100%{transform:translateX(930px)}}.boat{animation:boat 22s linear infinite}")
    boat = f'<g class="boat"><path d="M0 330 h54 l-9 11 h-36Z" fill="{c["saffron"]}"/><path d="M24 328 V300 L44 326Z" fill="#fff"/><path d="M21 328 V306 L6 326Z" fill="{c["leaf"]}"/></g>'
    body = (f'{slab(0, 0, W, H, c, 12, 24)}<clipPath id="f"><rect x="1.5" y="1.5" width="{fw - 3}" height="{fh - 3}" rx="22.5"/></clipPath>'
            f'<g clip-path="url(#f)"><rect width="{fw}" height="{fh}" fill="url(#sky)"/>{fx.beams(cx, 214, 620, c)}<ellipse class="au" cx="130" cy="120" rx="330" ry="170" fill="url(#h1)"/><ellipse class="au au2" cx="600" cy="110" rx="340" ry="180" fill="url(#h2)"/>{stars}'
            f'{fx.meteor(620, 20, 1)}{fx.meteor(840, 60, 3.4, c["leaf"])}{fx.meteor(330, 14, 5, c["saffron"])}{disc}{town}'
            f'<rect y="{hz}" width="{fw}" height="{fh - hz}" fill="url(#riv)"/>{rays}{waves}{shine}<clipPath id="br"><rect x="146" y="150" width="558" height="200"/></clipPath><g clip-path="url(#br)">{fx.howrah(150, 700, hz - 4, c)}</g>{boat}</g>'
            f'{name}{bar}{role}')
    halo = lambda i, col, o: f'<radialGradient id="{i}"><stop offset="0" stop-color="{col}" stop-opacity="{o}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>'  # noqa: E731
    defs = (f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["sky0"]}"/><stop offset=".72" stop-color="{c["sky1"]}"/></linearGradient>'
            f'<linearGradient id="riv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1A1F86"/><stop offset="1" stop-color="{c["sky0"]}"/></linearGradient>{halo("h1", c["saffron"], .55)}{halo("h2", c["leaf"], .45)}')
    return doc(W, H, body, css, defs, "Rajdip Dhar. " + ". ".join(ROLES))


def footer(mode: str) -> str:
    """Two streams of light meeting in a heartbeat."""
    c, H, m, y = PAL[mode], 96, W / 2, 48
    beat = f"M20 {y} H{m - 130} l14 -8 l12 8 h22 l10 14 l16 -52 l18 70 l14 -32 h26 l12 -10 l12 10 H{W - 20}"
    pen = f'fill="none" stroke-linejoin="round" stroke-linecap="round"'
    body = (f'<path d="{beat}" {pen} stroke="{c["line"]}" stroke-width="3"/><path class="hb" d="{beat}" pathLength="100" {pen} stroke="url(#fg)" stroke-width="8" opacity=".3" stroke-dasharray="24 76"/>'
            f'<path class="hb" d="{beat}" pathLength="100" {pen} stroke="url(#fg)" stroke-width="3.4" stroke-dasharray="24 76"/>')
    stops = "".join(f'<stop offset="{o}" stop-color="{col}"/>' for o, col in ((0, c["saffron"]), (.5, c["indigo"]), (1, c["leaf"])))
    return doc(W, H, body, "@keyframes hb{to{stroke-dashoffset:-100}}.hb{animation:hb 3.4s linear infinite}", f'<linearGradient id="fg" gradientUnits="userSpaceOnUse" x1="0" x2="{W}">{stops}</linearGradient>', "")


# ------------------------------------------------------------------ section titles
def section_title(label: str, mode: str) -> str:
    """Self-drawing lettering, a rail with streaks of light and an equalizer at its end."""
    c, H = PAL[mode], 64
    svg, w = solid(label, 2, 14, 32, c, 7, .19, .16, sweep=True)
    x0, x1 = w + 26, W - 128
    streaks, css = fx.comets(x0, x1, 32, [c["saffron"], c["indigo"], c["leaf"]], "cm")
    eq, ecss = fx.equalizer(x1 + 14, 46, 15, c, 30)
    rod = f'<linearGradient id="rod" gradientUnits="userSpaceOnUse" x1="{x0:.0f}" x2="{x1}"><stop offset="0" stop-color="{c["saffron"]}"/><stop offset=".5" stop-color="{c["indigo"]}"/><stop offset="1" stop-color="{c["leaf"]}"/></linearGradient>'
    return doc(W, H, f'{svg}<rect x="{x0:.0f}" y="30.500" width="{x1 - x0:.0f}" height="3" rx="1.500" fill="url(#rod)" opacity=".55"/>{streaks}{eq}', css + ecss, rod, label.capitalize())


# ------------------------------------------------------------------ contact
def contact_button(label: str, sub: str, icon_name: str, mode: str, accent: str = "indigo") -> str:
    c, w, h = screen(mode), 276, 88
    col = c[accent]
    tile = "".join(f'<rect x="{18 + k}" y="{17 + k}" width="42" height="42" rx="12" fill="{darken(col, .6 - .05 * (5 - k))}"/>' for k in range(5, 0, -1))
    body = (f'{slab(0, 0, w, h, c, 9, 18, side=col)}<circle class="png" cx="39" cy="38" r="22" fill="none" stroke="{col}" stroke-width="3"/><g class="bob">{tile}<rect x="18" y="17" width="42" height="42" rx="12" fill="{col}"/>{icon(icon_name, 28, 27, 22, "#FFFFFF")}</g>'
            f'{text(label, 78, 36, 18, "#fff", typo.HEAD)}{text(sub, 78, 56, 11.4, c["muted"])}')
    css = ("@keyframes png{from{transform:scale(1);opacity:.9}to{transform:scale(2);opacity:0}}.png{transform-box:fill-box;transform-origin:center;animation:png 2.2s ease-out infinite}"
           "@keyframes bob{0%,100%{transform:translateY(0) rotate(0)}30%{transform:translateY(-4px) rotate(-5deg)}60%{transform:translateY(1px) rotate(4deg)}}.bob{transform-origin:39px 38px;animation:bob 2.6s ease-in-out infinite}")
    return doc(w, h, body, css, "", f"{label}: {sub}")


# ------------------------------------------------------------------ live status strip
SLOTS = ("morning", "afternoon", "evening", "night")
SCENES = SLOTS + ("saturday", "sunday")
HOURS = {"morning": 9, "afternoon": 14, "evening": 19, "night": 23, "saturday": 12, "sunday": 12}


def greeting_svg(mode: str, line: str, stamp: str, scene: str = "morning", hour: float | None = None) -> str:
    """The day as a glowing tube, night to dawn to noon to dusk; the marker pulses at the current time in Kolkata."""
    c, H = screen(mode), 134
    hour = HOURS[scene] if hour is None else hour
    x0, x1, y = 30, W - 42, 80
    X = lambda t: x0 + (x1 - x0) * t / 24  # noqa: E731
    size = min(19.0, 19.0 * (x1 - x0 - 90) / typo.font(typo.HEAD).width(line, 19))
    labels = "".join(text(f"{t:02d}:00", X(t), y + 34, 11.5, c["muted"], anchor="middle") for t in (6, 12, 18))
    words, css = raised([(line, x0, 44, size, typo.HEAD)], c)
    eq, ecss = fx.equalizer(x1 - 76, 46, 11, c, 24, 8)
    day = 6 <= hour < 18
    streak, scss = fx.comets(x0, x1, y, ["#fff"], "dy", 3)
    stops = "".join(f'<stop offset="{o / 24:.3f}" stop-color="{col}"/>' for o, col in ((0, "#2A33C9"), (4.5, "#4A3BE0"), (6, c["saffron"]), (8, "#FFC48F"), (12, "#FFFFFF"), (16, "#7DF5C4"), (18, c["leaf"]), (19.5, "#3646E8"), (24, "#2A33C9")))
    col = c["saffron"] if day else c["indigo"]
    mark = (f'<g transform="translate({X(hour):.1f} {y})">' + "".join(f'<circle class="png" r="12" fill="none" stroke="{col}" stroke-width="3" style="animation-delay:-{k * .8}s"/>' for k in range(3))
            + f'<circle r="13" fill="{col}"/><circle r="7" fill="#fff"/></g>')
    body = (f'{slab(0, 0, W, H, c, 10, 20)}{words}{eq}<rect x="{x0}" y="{y - 11}" width="{x1 - x0}" height="22" rx="11" fill="url(#day)" opacity=".25"/><rect x="{x0}" y="{y - 5}" width="{x1 - x0}" height="10" rx="5" fill="url(#day)"/>{streak}{labels}{mark}'
            f'{text(stamp, x1, y + 34, 11.5, c["muted"], anchor="end")}')
    css += ecss + scss + "@keyframes png{from{transform:scale(1);opacity:1}to{transform:scale(3);opacity:0}}.png{animation:png 2.4s ease-out infinite}"
    return doc(W, H, body, css, f'<linearGradient id="day">{stops}</linearGradient>', f"{line}. {stamp}")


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
