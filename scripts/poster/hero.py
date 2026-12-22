"""Header, section titles, live status strip, contact buttons and footer."""
from __future__ import annotations
import math

from .common import PAL, MODES, OUT, NAVY, SAFFRON, WHITE, cham, doc, icon, typo, wheel, write
from .lettering import letters, width

W = 860
SPIN = "@keyframes spin{to{transform:rotate(360deg)}}"


def text(s: str, x: float, y: float, size: float, fill: str, font: str = typo.MEDIUM, anchor: str = "start") -> str:
    """Outlined text (web fonts do not load inside <img> SVGs)."""
    f = typo.font(font)
    if anchor != "start":
        x -= f.width(s, size) / (2 if anchor == "middle" else 1)
    return f'<path d="{f.path(s, size, x, y)[0]}" fill="{fill}"/>'


# ------------------------------------------------------------------ header
def header(mode: str) -> str:
    """Name on a navy field; a huge 24-spoke wheel sits off the right edge like an instrument, with two satellites on its orbits."""
    c, H = PAL[mode], 330
    green = PAL["dark"]["leaf"]
    cx, cy, r = 700, 176, 168
    css = (SPIN + f".wh{{transform-origin:{cx}px {cy}px;animation:spin 160s linear infinite}}"
           f".s1{{transform-origin:{cx}px {cy}px;animation:spin 26s linear infinite}}.s2{{transform-origin:{cx}px {cy}px;animation:spin 44s linear infinite reverse}}")
    ticks = "".join(f'<path d="M{cx} {cy - r - 46} v{-14 if k % 5 == 0 else -7}" stroke="{WHITE}" stroke-opacity="{.7 if k % 5 == 0 else .35}" stroke-width="1.5" transform="rotate({k * 3} {cx} {cy})"/>' for k in range(120))

    def arc(rad, a0, a1, col, sw):
        p = [(cx + rad * math.cos(math.radians(a)), cy + rad * math.sin(math.radians(a))) for a in (a0, a1)]
        return f'<path d="M{p[0][0]:.1f} {p[0][1]:.1f} A{rad} {rad} 0 0 1 {p[1][0]:.1f} {p[1][1]:.1f}" fill="none" stroke="{col}" stroke-width="{sw}"/>'
    sat = (f'<g class="s1">{arc(r + 24, 150, 214, SAFFRON, 9)}<circle cx="{cx + (r + 24) * math.cos(math.radians(228)):.1f}" cy="{cy + (r + 24) * math.sin(math.radians(228)):.1f}" r="5" fill="{SAFFRON}"/></g>'
           f'<g class="s2">{arc(r + 38, 120, 176, green, 5)}<circle cx="{cx + (r + 38) * math.cos(math.radians(112)):.1f}" cy="{cy + (r + 38) * math.sin(math.radians(112)):.1f}" r="4" fill="{green}"/></g>')
    first, _ = letters("RAJDIP", 44, 66, 82, WHITE, .19, .12)
    last, _ = letters("DHAR", 44, 166, 82, WHITE, .19, .12)
    edge = cham(1, 1, W - 2, H - 2, 30)
    body = (f'<clipPath id="f"><path d="{edge}"/></clipPath><path d="{edge}" fill="{NAVY}" stroke="{c["line"]}"/>'
            f'<g clip-path="url(#f)">{ticks}<circle cx="{cx}" cy="{cy}" r="{r + 24}" fill="none" stroke="{WHITE}" stroke-opacity=".2"/><circle cx="{cx}" cy="{cy}" r="{r + 38}" fill="none" stroke="{WHITE}" stroke-opacity=".2"/>'
            f'<g class="wh">{wheel(cx, cy, r, WHITE)}</g>{sat}</g>'
            f'{first}{last}{text("Computer science student in Kolkata", 44, 288, 20, WHITE)}')
    return doc(W, H, body, css, "", "Rajdip Dhar, computer science student in Kolkata")


def footer(mode: str) -> str:
    """Closing rule: one saffron and one green trace meeting at the wheel."""
    c, H, m = PAL[mode], 56, W / 2
    css = SPIN + f".wh{{transform-origin:{m}px 28px;animation:spin 60s linear infinite}}"
    body = (f'<path d="M0 20 H{m - 62} L{m - 54} 28 H{m - 30}" fill="none" stroke="{c["saffron"]}" stroke-width="4"/>'
            f'<path d="M{W} 36 H{m + 62} L{m + 54} 28 H{m + 30}" fill="none" stroke="{c["leaf"]}" stroke-width="4"/>'
            f'<g class="wh">{wheel(m, 28, 20, c["ink"], 1.5)}</g>')
    return doc(W, H, body, css, "", "")


# ------------------------------------------------------------------ section titles
def section_title(label: str, mode: str) -> str:
    c, H = PAL[mode], 58
    svg, w = letters(label, 0, 17, 25, c["ink"], .19, .15)
    x = w + 24
    body = (f'{svg}<path d="M{x} 41 H{W - 150} L{W - 138} 29 H{W}" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>'
            f'<path d="M{x} 41 h54" stroke="{c["saffron"]}" stroke-width="4"/><path d="M{W - 54} 29 h54" stroke="{c["leaf"]}" stroke-width="4"/>')
    return doc(W, H, body, "", "", label.capitalize())


# ------------------------------------------------------------------ contact
def contact_button(label: str, sub: str, icon_name: str, mode: str, primary: bool = False) -> str:
    c, w, h = PAL[mode], 276, 72
    fill, fg, fg2 = (c["saffron"], NAVY, NAVY) if primary else (c["card"], c["ink"], c["muted"])
    body = (f'<path d="{cham(1, 1, w - 2, h - 2, 14)}" fill="{fill}" stroke="{c["saffron"] if primary else c["line"]}" stroke-width="1.5"/>'
            f'{icon(icon_name, 20, 23, 26, fg)}{text(label, 62, 32, 17, fg, typo.HEAD)}{text(sub, 62, 52, 12.5, fg2)}')
    return doc(w, h, body, "", "", f"{label}: {sub}")


# ------------------------------------------------------------------ live status strip
SLOTS = ("morning", "afternoon", "evening", "night")
SCENES = SLOTS + ("saturday", "sunday")
HOURS = {"morning": 9, "afternoon": 14, "evening": 19, "night": 23, "saturday": 12, "sunday": 12}


def greeting_svg(mode: str, line: str, stamp: str, scene: str = "morning", hour: float | None = None) -> str:
    """One sentence over a 24-hour IST scale: daylight (6 to 18) in saffron, the marker sits at the current time."""
    c, H = PAL[mode], 106
    hour = HOURS[scene] if hour is None else hour
    x0, x1, y = 28, W - 28, 72
    X = lambda t: x0 + (x1 - x0) * t / 24  # noqa: E731
    size = min(18.0, 18.0 * (W - 56) / typo.font(typo.HEAD).width(line, 18))
    ticks = "".join(f'<path d="M{X(t):.1f} {y} v{8 if t % 6 == 0 else 4}" stroke="{c["muted"]}" stroke-width="1.2"/>' for t in range(25))
    labels = "".join(text(f"{t:02d}:00", X(t), y + 24, 11, c["muted"], anchor="middle") for t in (6, 12, 18))
    mx = X(hour)
    css = "@keyframes pg{0%{opacity:.8;transform:scale(1)}100%{opacity:0;transform:scale(2.6)}}.pg{transform-box:fill-box;transform-origin:center;animation:pg 2.6s ease-out infinite}"
    body = (f'<path d="{cham(1, 1, W - 2, H - 2, 18)}" fill="{c["card"]}" stroke="{c["line"]}" stroke-width="1.5"/>{text(line, x0, 38, size, c["ink"], typo.HEAD)}'
            f'{ticks}{labels}<path d="M{x0} {y} H{x1}" stroke="{c["line"]}" stroke-width="3"/><path d="M{X(6)} {y} H{X(18)}" stroke="{c["saffron"]}" stroke-width="3"/>'
            f'<circle class="pg" cx="{mx:.1f}" cy="{y}" r="7" fill="{c["leaf"]}"/><circle cx="{mx:.1f}" cy="{y}" r="7" fill="{c["leaf"]}" stroke="{c["ink"]}" stroke-width="2"/>'
            f'{text(stamp, x1, y + 24, 11, c["muted"], anchor="end")}')
    return doc(W, H, body, css, "", f"{line}. {stamp}")


TITLES = [("PROJECTS", "work"), ("TOOLS", "toolbox"), ("ON GITHUB", "stats"), ("PLAY", "play"), ("GET IN TOUCH", "connect")]


def build():
    from .arcade import arcade_card
    for m in MODES:
        write(OUT / "banners" / f"header-{m}.svg", header(m))
        write(OUT / "banners" / f"footer-{m}.svg", footer(m))
        for label, slug in TITLES:
            write(OUT / "titles" / f"{slug}-{m}.svg", section_title(label, m))
        write(OUT / "sections" / f"arcade-{m}.svg", arcade_card(m))
        write(OUT / "contact" / f"email-{m}.svg", contact_button("Email", "rajdipdharofficial@gmail.com", "gmail", m, True))
        write(OUT / "contact" / f"linkedin-{m}.svg", contact_button("LinkedIn", "rajdip-dhar", "linkedin", m))
        write(OUT / "contact" / f"github-{m}.svg", contact_button("GitHub", "RajdipDhar2007", "github", m))
