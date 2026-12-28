"""Contribution city: lacquered columns in the colours of the flag, one for each day of the last 36 weeks, from live GitHub data.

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
from poster.common import MODES, OUT, doc, typo, write  # noqa: E402
from poster.hero import W, text  # noqa: E402
from poster.kit import Kit, spots  # noqa: E402
from cards import gql, OWNER  # noqa: E402

WEEKS = 36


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


def city_svg(mode: str, grid: list[list[int]]) -> str:
    """Saffron, white and green from the oldest week to the newest; the height is the number of contributions of the day.

    Columns and platform were ray-traced by one camera (scripts/render/kit.py), so they fit. What a render cannot know, how neighbours
    shade each other, is added here from their heights."""
    k, at = Kit(), spots("chart")
    H = round(at["size"][1])
    (ox, oy), (ux, uy), (vx, vy) = at["origin"], at["week"], at["day"]
    (cw, ch), (tx, ty) = at["column"]["size"], at["column"]["top"]
    nw, f = len(grid), at["fill"] / 2
    nz = sorted(v for col in grid for v in col if v)
    vmax = nz[int(len(nz) * .94)] if nz else 1       # robust cap: one huge day must not flatten everything else
    total = sum(nz)
    most = 104                                       # pixels; must stay below the height of the rendered column

    def hgt(i, j):
        v = grid[i][j] if 0 <= i < nw and 0 <= j < 7 else 0
        return 5 + (most - 5) * math.sqrt(min(v, vmax) / vmax) if v else 0

    def corner(a, b):
        return a * f * ux + b * f * vx, a * f * uy + b * f * vy
    bl, fl, fr, br = corner(-1, -1), corner(-1, 1), corner(1, 1), corner(1, -1)
    pts = lambda *ps: " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)                             # noqa: E731
    up = lambda p, h: (p[0], p[1] - h)                                                       # noqa: E731
    css = ("@keyframes ris{from{transform:translateY(130px)}}.ris{animation:ris 1.5s cubic-bezier(.2,.85,.3,1.08) both}"
           "@keyframes wav{0%,16%,100%{transform:translateY(0)}5%{transform:translateY(-9px)}11%{transform:translateY(3px)}}.wav{animation:wav 9s ease-in-out infinite}"
           "@keyframes kit{0%,100%{transform:translate(0,0) rotate(-5deg)}25%{transform:translate(34px,-10px) rotate(7deg)}50%{transform:translate(64px,10px) rotate(0)}75%{transform:translate(20px,16px) rotate(-9deg)}}.kit{transform-origin:440px 66px;animation:kit 11s ease-in-out infinite}")
    body = f'<clipPath id="all"><rect width="{W}" height="{H}" rx="22"/></clipPath><g clip-path="url(#all)">{k.put("chart", 0, 0, W, H)}'
    # a kite over the older weeks, its thread tied to the platform
    kx, ky = 396, 12
    body += f'<g class="kit"><path d="M{kx + 42} {ky + 60} C{kx + 20} {ky + 120} {kx - 30} {ky + 150} {kx - 60} {ky + 230}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width=".9"/>{k.put("kite", kx, ky, 91, 105)}</g>'

    for j in range(7):                                                                       # far weekday first, and from the far end of each row
        for i in reversed(range(nw)):
            h = hgt(i, j)
            if not h:
                continue
            cx, cy = ox + (i + .5) * ux + (j + .5) * vx, oy + (i + .5) * uy + (j + .5) * vy
            tone = "swg"[min(2, i * 3 // nw)]
            shades = ""
            for near, a, b in ((hgt(i, j + 1), fl, fr), (hgt(i - 1, j), bl, fl)):          # the two faces we see darken towards whatever they stand against
                if near < h:
                    q = min(h - near, 26)
                    shades += f'<polygon points="{pts(up(a, near), up(b, near), up(b, near + q), up(a, near + q))}" fill="url(#occ)"/>'
            around = [hgt(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
            dark = .5 * (1 - math.exp(-sum(max(0, n - h) for n in around) / 8 / 26))
            if dark > .04:
                shades += f'<polygon points="{pts(up(bl, h), up(fl, h), up(fr, h), up(br, h))}" opacity="{dark:.2f}"/>'
            wait = i * .035 + j * .03
            body += (f'<g transform="translate({cx:.1f} {cy:.1f})" clip-path="url(#base)"><g class="ris" style="animation-delay:{wait:.2f}s"><g class="wav" style="animation-delay:{2.5 + i * .07 + j * .05:.2f}s">'
                     f'{k.put("column-" + tone, -tx, -h - ty, cw, ch)}{shades}</g></g></g>')
    body += k.lettering(f"{total:,}", 34, 30, 50)[0] + text(f"contributions in the last {nw} weeks", 35, 114, 18, "#fff", typo.HEAD)
    x, y = ox + 7 * vx, oy + 7 * vy                                                          # names of the two ends, below the front edge
    body += text(f"{nw} weeks ago", x - 4, y + 44, 13.5, "#D5DAE6") + text("this week", x + nw * ux - 6, y + nw * uy + 44, 13.5, "#D5DAE6", anchor="end")
    body += text(f"The taller the column, the busier the day. The busiest had {max(nz, default=0):,}.", W - 28, H - 24, 13.5, "#D5DAE6", anchor="end") + "</g>"
    s = .4                                                                                   # a hair of play, so no seam shows
    base = f'<clipPath id="base"><path d="M{bl[0] - s:.2f} {bl[1]:.2f} L{fl[0]:.2f} {fl[1] + s:.2f} L{fr[0] + s:.2f} {fr[1]:.2f} V-400 H{bl[0] - s:.2f}Z"/></clipPath>'
    occ = '<linearGradient id="occ" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-opacity=".62"/><stop offset=".35" stop-opacity=".26"/><stop offset="1" stop-opacity="0"/></linearGradient>'
    return doc(W, H, body, css + k.css, base + occ + k.defs(), f"3D contribution chart: {total} contributions in the last {nw} weeks")


def main() -> None:
    grid = fetch_grid(os.environ.get("GITHUB_REPOSITORY_OWNER", OWNER))
    for m in MODES:
        write(OUT / "3d" / f"contribution-{m}.svg", city_svg(m, grid))


if __name__ == "__main__":
    main()
