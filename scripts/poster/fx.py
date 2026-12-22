"""Moving parts shared by the header, the introduction and the panels."""
from __future__ import annotations
import math

from .common import kf, pct, rng, typo  # noqa: F401


def typed(words: list[str], x: float, y: float, size: float, uid: str, fill: str, caret: str, slot: float = 2.6, font: str = typo.HEAD) -> tuple[str, str]:
    """Phrases typed one after another behind a caret, for ever: (svg, css). Without motion the first one stays."""
    f, total, cps = typo.font(font), slot * len(words), .055
    body, css, stops = "", f"@keyframes {uid}c{{0%,60%{{opacity:1}}60.01%,100%{{opacity:0}}}}.{uid}c{{animation:{uid}c {total}s linear infinite}}", []
    for i, word in enumerate(words):
        t, cx, chars = i * slot, x, ""
        stops.append((t, "transform:translateX(0)"))
        for k, ch in enumerate(word):
            d, wd = f.path(ch, size, cx, y)[0], f.advance(ch, size)
            if ch != " ":
                chars += f'<path class="{uid}c" style="animation-delay:{t + k * cps - total:.2f}s" d="{d}"/>'
            cx += wd
            stops.append((t + (k + 1) * cps, f"transform:translateX({cx - x:.1f}px)"))
        a, b = pct(t, total), pct(t + slot - .02, total)
        css += (f"@keyframes {uid}{i}{{" + ("" if i == 0 else f"0%,{pct(t - .01, total)}{{opacity:0}}") + f"{a}{{opacity:1}}{b}{{opacity:1}}{pct(t + slot - .01, total)},100%{{opacity:0}}}}"
                f".{uid}{i}{{opacity:{int(i == 0)};animation:{uid}{i} {total}s linear infinite}}")
        body += f'<g class="{uid}{i}">{chars}</g>'
    css += kf(uid + "k", total, stops + [(total, stops[-1][1])]) + f".{uid}k{{animation:{uid}k {total}s step-end infinite}}@keyframes blk{{0%,55%{{opacity:1}}56%,100%{{opacity:0}}}}.blk{{animation:blk .8s linear infinite}}"
    return f'<g fill="{fill}">{body}</g><g class="{uid}k"><rect class="blk" x="{x + 3}" y="{y - size * .86:.1f}" width="{max(2, size * .12):.1f}" height="{size * 1.08:.1f}" fill="{caret}"/></g>', css


def comets(x0: float, x1: float, y: float, cols: list[str], uid: str, secs: float = 3.4) -> tuple[str, str]:
    """Streaks of light running along a rail."""
    n, out = len(cols), ""
    for i, col in enumerate(cols):
        out += (f'<linearGradient id="{uid}{i}"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset="1" stop-color="{col}"/></linearGradient>'
                f'<g class="{uid}" style="animation-delay:-{i * secs / n:.2f}s"><rect x="{x0 - 90}" y="{y - 2}" width="90" height="4" rx="2" fill="url(#{uid}{i})"/><circle cx="{x0}" cy="{y}" r="9" fill="{col}" opacity=".3"/><circle cx="{x0}" cy="{y}" r="4" fill="#fff"/></g>')
    clip = f'<clipPath id="{uid}x"><rect x="{x0}" y="{y - 14}" width="{x1 - x0}" height="28"/></clipPath>'
    return f'{clip}<g clip-path="url(#{uid}x)">{out}</g>', f"@keyframes {uid}{{to{{transform:translateX({x1 - x0 + 100:.0f}px)}}}}.{uid}{{animation:{uid} {secs}s linear infinite}}"


def equalizer(x: float, y: float, n: int, c: dict, h: float = 26, seed: int = 3, pitch: float = 7) -> tuple[str, str]:
    """Row of bars dancing on the baseline y."""
    r, out = rng(seed), ""
    for i in range(n):
        out += f'<rect class="eq" x="{x + i * pitch}" y="{y - h}" width="{pitch - 3}" height="{h}" rx="{(pitch - 3) / 2}" fill="{(c["saffron"], c["indigo"], c["leaf"])[min(2, i * 3 // n)]}" style="animation-delay:-{r.uniform(0, 2):.2f}s;animation-duration:{r.uniform(.7, 1.5):.2f}s"/>'
    return out, "@keyframes eq{0%,100%{transform:scaleY(.18)}50%{transform:scaleY(1)}}.eq{transform-box:fill-box;transform-origin:50% 100%;animation:eq 1s ease-in-out infinite}"


def sun(cx: float, cy: float, r: float, c: dict) -> tuple[str, str]:
    """Tricolour sun cut by bands that sink slowly, with rings of light spreading from it."""
    bands = "".join(f'<rect class="bnd" x="{cx - r}" y="{cy + r}" width="{2 * r}" height="9" style="animation-delay:-{i * 1.5}s" fill="#000"/>' for i in range(6))
    svg = (f'<linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop offset=".04" stop-color="{c["saffron"]}"/><stop offset=".38" stop-color="#FFC48F"/><stop offset=".5" stop-color="#fff"/><stop offset=".64" stop-color="#9DF7D0"/><stop offset=".95" stop-color="{c["leaf"]}"/></linearGradient>'
           f'<radialGradient id="cor"><stop offset=".42" stop-color="{c["saffron"]}" stop-opacity=".75"/><stop offset=".7" stop-color="{c["saffron"]}" stop-opacity=".2"/><stop offset="1" stop-color="{c["saffron"]}" stop-opacity="0"/></radialGradient>'
           f'<mask id="cut"><circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff"/>{bands}</mask>'
           f'<circle class="pls" cx="{cx}" cy="{cy}" r="{r * 2:.0f}" fill="url(#cor)"/><circle class="rng" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["saffron"]}" stroke-width="2"/>'
           f'<circle class="rng" style="animation-delay:-2.5s" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["leaf"]}" stroke-width="2"/><rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="url(#sun)" mask="url(#cut)"/>')
    css = (f"@keyframes bnd{{from{{transform:translateY(-{r * 1.02:.0f}px) scaleY(.1)}}to{{transform:translateY(0) scaleY(1.5)}}}}.bnd{{transform-box:fill-box;animation:bnd 9s linear infinite}}"
           "@keyframes pls{0%,100%{transform:scale(.94);opacity:.8}50%{transform:scale(1.08);opacity:1}}.pls{transform-box:fill-box;transform-origin:center;animation:pls 4s ease-in-out infinite}"
           "@keyframes rng{from{transform:scale(1);opacity:.8}to{transform:scale(2.1);opacity:0}}.rng{transform-box:fill-box;transform-origin:center;animation:rng 5s ease-out infinite}")
    return svg, css


def howrah(x0: float, x1: float, deck: float, c: dict) -> str:
    """Howrah Bridge as a lit wireframe: cantilever truss between two towers."""
    L, ta, tb, hgt = x1 - x0, .24, .76, 86

    def top(u):
        if u <= ta:
            return 14 + (hgt - 14) * (u / ta) ** 1.7
        if u >= tb:
            return top(1 - u)
        v = (u - .5) / (.5 - ta)
        return 24 + (hgt - 24) * abs(v) ** 1.9
    n = 38
    P = [(x0 + L * i / n, deck - top(i / n)) for i in range(n + 1)]
    chord = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in P)
    web = "".join(f"M{x:.1f} {y:.1f} V{deck}" for x, y in P) + "".join(f"M{P[i][0]:.1f} {P[i][1]:.1f} L{P[i + 1][0]:.1f} {deck}" if (i / n < ta or .5 <= i / n < tb) else f"M{P[i][0]:.1f} {deck} L{P[i + 1][0]:.1f} {P[i + 1][1]:.1f}" for i in range(n))
    towers = "".join(f"M{x0 + L * t - 4:.1f} {deck + 20} V{deck - hgt} H{x0 + L * t + 4:.1f} V{deck + 20}" for t in (ta, tb))
    lamps = "".join(f'<circle class="lmp" cx="{x:.1f}" cy="{y:.1f}" r="1.9" fill="{c["leaf"] if i % 2 else "#FFD9B8"}" style="animation-delay:{i * .06:.2f}s"/>' for i, (x, y) in enumerate(P))
    return (f'<g fill="none" stroke-linejoin="round"><path d="{web}" stroke="{c["indigo"]}" stroke-width="1" opacity=".75"/><path d="{chord}" stroke="{c["saffron"]}" stroke-width="6" opacity=".25"/><path d="{chord}" stroke="{c["saffron"]}" stroke-width="2.4"/>'
            f'<path d="M{x0} {deck} H{x1}" stroke="#fff" stroke-width="3"/><path d="{towers}" stroke="{c["leaf"]}" stroke-width="2.2" fill="{c["deep"]}"/></g>{lamps}'
            f'<g class="trn"><rect x="{x0 - 60}" y="{deck - 7}" width="46" height="5" rx="2.500" fill="#FFE2C8"/><rect x="{x0 - 14}" y="{deck - 6}" width="12" height="3" fill="{c["saffron"]}"/></g>')


def meteor(x: float, y: float, delay: float, col: str = "#fff") -> str:
    return f'<g class="mtr" style="animation-delay:{delay}s"><path d="M{x} {y} l70 -28" stroke="{col}" stroke-width="2.4" stroke-linecap="round" opacity=".9"/><circle cx="{x}" cy="{y}" r="3" fill="#fff"/></g>'


METEOR_CSS = "@keyframes mtr{0%{transform:translate(0,0);opacity:0}3%{opacity:1}14%{transform:translate(-330px,132px);opacity:0}100%{transform:translate(-330px,132px);opacity:0}}.mtr{opacity:0;animation:mtr 6s linear infinite}"


def beams(cx: float, cy: float, r: float, c: dict, n: int = 9) -> str:
    out = ""
    for i in range(n):
        a, w = i * math.tau / n, .13
        out += f'<path d="M{cx} {cy} L{cx + r * math.cos(a):.0f} {cy + r * math.sin(a):.0f} L{cx + r * math.cos(a + w):.0f} {cy + r * math.sin(a + w):.0f}Z" fill="{(c["saffron"], "#fff", c["leaf"])[i % 3]}" opacity="{(.2, .1, .18)[i % 3]}"/>'
    return f'<g class="bms" style="transform-origin:{cx}px {cy}px">{out}</g>'
