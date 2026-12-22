"""Contribution city: an isometric, animated 3D bar chart of the last 36 weeks, built from live GitHub data.

    python scripts/city.py     # needs GITHUB_TOKEN / GH_TOKEN (or `gh auth login` locally)

Replaces the third-party chart service so the city refreshes on our own schedule (hourly in Actions).
"""
from __future__ import annotations
import datetime as dt
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from poster.common import PAL, MODES, OUT, doc, typo, write  # noqa: E402
from poster.hero import text  # noqa: E402
from poster.lettering import solid  # noqa: E402
from cards import gql, OWNER  # noqa: E402

WEEKS = 36
LEVELS = {
    "dark": ["#1C2470", "#4A5BFF", "#12DE8C", "#FF7A2B", "#FFFFFF"],
    "light": ["#DDE2FF", "#FFC49A", "#FF7A2B", "#08B873", "#3542F0"],
}


def fetch_grid(login: str) -> list[list[int]]:
    """Last WEEKS weeks as [week][weekday] contribution counts (Sunday first, newest week last)."""
    now = dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(weeks=WEEKS + 1)
    d = gql("query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t)"
            "{contributionCalendar{weeks{contributionDays{contributionCount weekday}}}}}}",
            l=login, f=start.strftime("%Y-%m-%dT%H:%M:%SZ"), t=now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    weeks = d["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][-WEEKS:]
    grid = []
    for w in weeks:
        col = [0] * 7
        for day in w["contributionDays"]:
            col[day["weekday"]] = day["contributionCount"]
        grid.append(col)
    return grid


def _shade(hexcol: str, k: float) -> str:
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(v * k))) for v in (r, g, b))


def city_svg(mode: str, grid: list[list[int]]) -> str:
    c = PAL[mode]
    W, H = 830, 392
    ux, uy, vx, vy = 19.0, 3.4, -9.0, 9.0      # screen vectors of one week (along the row) and one weekday (towards the viewer)
    x0, y0 = 40 + 6 * 9.0 + 6, 176
    pal = LEVELS[mode]
    nw = len(grid)
    nz = sorted(v for col in grid for v in col if v)
    vmax = nz[int(len(nz) * .94)] if nz else 1       # robust cap: one huge day must not flatten everything else
    qs = [nz[int(len(nz) * q)] for q in (.25, .5, .75)] if nz else [1, 1, 1]
    total = sum(sum(col) for col in grid)

    def pt(i, j):
        return x0 + i * ux + j * vx, y0 + i * uy + j * vy

    def lvl(v):
        return 0 if v == 0 else 1 + sum(v > q for q in qs)

    def hgt(v):
        return 3 + 92 * math.sqrt(min(v, vmax) / vmax) if v else 2

    css = ("@keyframes up{from{transform:scaleY(.04)}}.bar{transform-box:fill-box;transform-origin:50% 100%;animation:up 2s cubic-bezier(.3,.8,.2,1) both}"
           "@keyframes gl{0%,100%{opacity:0}12%{opacity:.85}30%{opacity:0}}.gl{animation:gl 3.6s linear infinite}"
           "@keyframes dr{0%{transform:translate(-60px,-14px)}100%{transform:translate(900px,150px)}}.dr{animation:dr 9s linear infinite}@keyframes bb{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}.bb{animation:bb 1.3s ease-in-out infinite}@keyframes ry{0%,100%{opacity:.15}50%{opacity:.55}}.ry{animation:ry .7s linear infinite}@keyframes pr{0%,100%{transform:scaleX(1)}50%{transform:scaleX(.2)}}.pr{transform-box:fill-box;transform-origin:center;animation:pr .16s linear infinite}")
    body = ""
    # bars, back (far weekday) to front
    m = .09
    au, av = (ux * (1 - 2 * m), uy * (1 - 2 * m)), (vx * (1 - 2 * m), vy * (1 - 2 * m))
    last = max(((i, j) for i in range(nw) for j in range(7) if grid[i][j] > 0), default=(nw - 1, 0))
    for i, j in sorted(((i, j) for i in range(nw) for j in range(7)), key=lambda t: (t[1], t[0])):
        v = grid[i][j]
        h = hgt(v)
        px, py = pt(i, j)
        px, py = px + (ux + vx) * m, py + (uy + vy) * m
        p00, p10, p11, p01 = (px, py), (px + au[0], py + au[1]), (px + au[0] + av[0], py + au[1] + av[1]), (px + av[0], py + av[1])
        base = pal[lvl(v)]

        def poly(*ps):
            return " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)
        top = poly((p00[0], p00[1] - h), (p10[0], p10[1] - h), (p11[0], p11[1] - h), (p01[0], p01[1] - h))
        front = poly((p01[0], p01[1] - h), (p11[0], p11[1] - h), p11, p01)
        right = poly((p10[0], p10[1] - h), (p11[0], p11[1] - h), p11, p10)
        delay = i * .02 + j * .02
        glow = f'<polygon class="gl" points="{top}" fill="#fff" style="animation-delay:{i * .09 + j * .05 - 3.6:.2f}s"/>' if v else ""
        body += (f'<g class="bar" style="animation-delay:{delay:.2f}s"><polygon points="{front}" fill="{_shade(base, .74)}"/><polygon points="{right}" fill="{_shade(base, .54)}"/>'
                 f'<polygon points="{top}" fill="{_shade(base, 1.1)}"/>{glow}</g>')
    body += solid(f"{total:,}", 32, 20, 46, c, 8, .18, .15, sweep=True)[0] + text(f"contributions in the last {nw} weeks", 32, 98, 17, c["ink"], typo.HEAD)
    # a drone patrols the skyline
    body += (f'<g class="dr"><g class="bb"><path class="ry" d="M0 66 L-26 150 H26Z" fill="{c["leaf"]}"/><rect x="-15" y="54" width="30" height="11" rx="5.500" fill="{c["ink"]}"/><circle cx="0" cy="62" r="4" fill="{c["saffron"]}"/>'
             f'<path d="M-13 56 L-23 49 M13 56 L23 49" stroke="{c["ink"]}" stroke-width="2.500"/><rect class="pr" x="-34" y="46" width="22" height="3" rx="1.500" fill="{c["indigo"]}"/><rect class="pr" x="12" y="46" width="22" height="3" rx="1.500" fill="{c["indigo"]}"/></g></g>')
    body += text("Less", 32, H - 20, 13, c["muted"])
    x = 82
    for col in pal:
        body += f'<polygon points="{x},{H - 31} {x + 11},{H - 25} {x},{H - 19} {x - 11},{H - 25}" fill="{col}" stroke="{c["muted"]}" stroke-width=".6"/>'
        x += 26
    body += text("More", x - 4, H - 20, 13, c["muted"])
    return doc(W, H, body, css, "", f"3D contribution city: {total} contributions in the last {nw} weeks")


def main() -> None:
    grid = fetch_grid(os.environ.get("GITHUB_REPOSITORY_OWNER", OWNER))
    for m in MODES:
        write(OUT / "3d" / f"contribution-{m}.svg", city_svg(m, grid))


if __name__ == "__main__":
    main()
