"""GitHub stats dashboard (stats + languages + streak) as one animated SVG per theme.

Data comes from the GitHub GraphQL API (public data of the repo owner), so the default
GITHUB_TOKEN is enough in Actions; a PAT only adds private-repo numbers.

    python scripts/cards.py            # needs GITHUB_TOKEN / GH_TOKEN (or `gh auth login` locally)
"""
from __future__ import annotations
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from poster.common import MODES, OUT, doc, typo, write  # noqa: E402
from poster.hero import W, text  # noqa: E402
from poster.kit import Kit, spots  # noqa: E402

OWNER = "RajdipDhar2007"
EXCLUDE_LANGS = {"Jupyter Notebook"}  # notebook output dwarfs real code


def token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    return t or subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def gql(query: str, **variables) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {token()}", "Content-Type": "application/json", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


# ---------------------------------------------------------------- streak maths
def compute_streaks(days: dict[str, int], today: dt.date) -> dict:
    """days: ISO date -> contribution count. Pure function (unit-tested)."""
    total = sum(days.values())
    longest = run = 0
    prev = None
    for d in sorted(days):
        cur = dt.date.fromisoformat(d)
        if days[d] > 0:
            run = run + 1 if prev and (cur - prev).days == 1 else 1
            prev = cur
            longest = max(longest, run)
        else:
            run, prev = 0, None
    cur_streak, d = 0, today
    if days.get(d.isoformat(), 0) == 0:   # today may still be empty
        d -= dt.timedelta(days=1)
    while days.get(d.isoformat(), 0) > 0:
        cur_streak += 1
        d -= dt.timedelta(days=1)
    return {"total": total, "current": cur_streak, "longest": longest}


def fetch_days(login: str) -> dict[str, int]:
    created = gql("query($l:String!){user(login:$l){createdAt}}", l=login)["user"]["createdAt"][:4]
    days: dict[str, int] = {}
    for year in range(int(created), dt.datetime.now(dt.timezone.utc).year + 1):
        d = gql("query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t)"
                "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}",
                l=login, f=f"{year}-01-01T00:00:00Z", t=f"{year}-12-31T23:59:59Z")
        for w in d["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for day in w["contributionDays"]:
                days[day["date"]] = day["contributionCount"]
    return days


def fetch_overview(login: str):
    d = gql("""query($l:String!){user(login:$l){followers{totalCount} pullRequests{totalCount}
      contributionsCollection{totalCommitContributions}
      repositories(ownerAffiliations:OWNER,isFork:false,first:100,privacy:PUBLIC){nodes{stargazerCount
      languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}""", l=login)["user"]
    langs: dict[str, int] = {}
    for r in d["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            if e["node"]["name"] not in EXCLUDE_LANGS:
                langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    stats = {"commits": d["contributionsCollection"]["totalCommitContributions"], "prs": d["pullRequests"]["totalCount"],
             "stars": sum(r["stargazerCount"] for r in d["repositories"]["nodes"]), "followers": d["followers"]["totalCount"]}
    return stats, sorted(langs.items(), key=lambda kv: -kv[1])


# ------------------------------------------------------------------- rendering
TOTALS = [("commits", "commits this year"), ("prs", "pull requests"), ("stars", "stars"), ("followers", "followers")]


def dashboard_svg(mode: str, stats: dict, langs: list[tuple[str, int]], streak: dict) -> str:
    """A marble shelf with the totals in lacquer, rods for the languages and a burning diya before the chakra for the streak."""
    k, at = Kit(), spots("board")
    _, H = at["size"]
    P = lambda p: (p[0] * W, p[1] * H)                                                         # noqa: E731
    shade = '<radialGradient id="shd"><stop offset="0" stop-color="#000" stop-opacity=".75"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
    css = ("@keyframes gr{from{transform:translateX(var(--go))}}.gr{animation:gr 1.8s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes flw{0%,30%{transform:translateX(-70px)}100%{transform:translateX(230px)}}.flw{animation:flw 3.2s ease-in-out infinite}")
    body = f'<clipPath id="all"><rect width="{W}" height="{H:.0f}" rx="22"/></clipPath><g clip-path="url(#all)">{k.put("board", 0, 0, W, H)}'

    def number(v, x, base, h, room, t0=0.0, tones="swg"):
        """Solid figures standing on the line `base`."""
        svg, w = k.lettering(f"{v:,}", x, base - h, h, tones, t0, room)
        return f'<ellipse cx="{x + w / 2:.1f}" cy="{base + 1:.1f}" rx="{w * .6:.1f}" ry="5" fill="url(#shd)"/>{svg}'

    def label(s, x, y, size=13.0, col="#E4E8F2", anchor="start", font=typo.MEDIUM):
        return text(s, x, y, size, col, font, anchor)

    # totals: each stands on its stretch of the shelf, beside what it counts; the name is cut into the marble
    ends = [P(p)[0] for p in at["shelf"]] + [P(at["shelf_end"])[0]]
    base, ly = P(at["shelf"][0])[1], P(at["label"])[1] + 5.5
    for i, (key, name) in enumerate(TOTALS):
        a, b = ends[i], ends[i + 1]
        body += (number(stats[key], a + 20, base, 46, 100, i * .2, "swg" if stats[key] > 9 else "swgs"[i]) + f'<ellipse cx="{b - 42:.1f}" cy="{base + 1:.1f}" rx="32" ry="5" fill="url(#shd)"/>'
                 + k.film("total-" + key, 12, b - 73, base - 57, 62, 62, 3.6, i * .7)
                 + label(name, (a + b) / 2, ly + 1, 15.5, "#FFFFFF", "middle", typo.HEAD).replace("/>", ' opacity=".55"/>') + label(name, (a + b) / 2, ly, 15.5, "#20160B", "middle", typo.HEAD))

    # languages (share of code in public repositories)
    top, total = langs[:5], sum(v for _, v in langs) or 1
    peak = max((v for _, v in top), default=1) or 1
    (lx, ty), (lr, _b) = P(at["left"][0]), P(at["left"][1])
    body += label("Languages, by share of code", lx + 20, ty + 36, 17.5, "#fff", font=typo.HEAD)
    for i, (name, v) in enumerate(top):
        (x0, y), (x1, _y) = (P(p) for p in at["rows"][i])
        ln, size = max(16, (x1 - x0) * v / peak), min(14.5, 14.5 * (x0 - lx - 36) / typo.font(typo.HEAD).width(name, 14.5))
        body += (label(name, lx + 20, y + 5, size, "#fff", font=typo.HEAD)
                 + f'<clipPath id="lc{i}"><rect x="{x0:.1f}" y="{y - 11:.1f}" width="{ln + 1:.1f}" height="22"/></clipPath><g clip-path="url(#lc{i})"><g class="gr" style="--go:-{ln:.0f}px;animation-delay:{.3 + i * .15:.2f}s">{k.put("rod-" + "swg"[i % 3], x0 + ln - 207.8, y - 10, 208, 20)}</g>'
                 f'<rect class="flw" x="{x0:.0f}" y="{y - 7:.1f}" width="60" height="13" fill="url(#shine)" style="animation-delay:-{i * .4:.1f}s"/></g>' + label(f"{100 * v / total:.1f}%", lr - 18, y + 5, 14.5, "#fff", "end", typo.HEAD))

    # the streak: a lamp that has not gone out, before a turning chakra
    (rx, ty), (wx, wy), (fx, fy), lamp = P(at["right"][0]), P(at["wheel"]), P(at["lamp"]), spots("lamp")
    body += label("Contribution streak", rx + 20, ty + 36, 17.5, "#fff", font=typo.HEAD) + f'<g class="whl">{k.put("wheel", wx - 74, wy - 74, 148, 148)}</g>'
    dw, dh = 112, 60
    dx, dy = fx - dw * lamp["foot"][0], fy - dh * lamp["foot"][1] + 3
    qx, qy = dx + dw * lamp["wick"][0], dy + dh * lamp["wick"][1]
    body += (f'<circle class="hot" cx="{qx:.0f}" cy="{qy - 28:.0f}" r="92" fill="url(#hot)"/><ellipse cx="{fx:.0f}" cy="{fy + 1:.0f}" rx="44" ry="6" fill="url(#shd)"/>{k.put("diya", dx, dy, dw, dh)}'
             + k.film("flame", 12, qx - 21, qy - 72, 42, 77, 1.1))
    css += (f"@keyframes whl{{to{{transform:rotate(360deg)}}}}.whl{{transform-origin:{wx:.1f}px {wy:.1f}px;animation:whl 24s linear infinite}}"
            f"@keyframes hot{{0%,100%{{opacity:.7;transform:scale(.96)}}35%{{opacity:1;transform:scale(1.05)}}60%{{opacity:.8;transform:scale(1)}}}}.hot{{transform-origin:{qx:.0f}px {qy - 28:.0f}px;animation:hot 1.1s ease-in-out infinite}}")
    rows = [(streak["current"], "days in a row now"), (streak["longest"], "days, longest run"), (streak["total"], "contributions in total")]
    for i, (v, name) in enumerate(rows):
        x, y = P(at["ledge"][i])
        body += number(v, x + 4, y, 29, 138, .4 + i * .2) + label(name, x + 4, y + 21, 13)
    defs = shade + '<radialGradient id="hot"><stop offset="0" stop-color="#FFB35A" stop-opacity=".75"/><stop offset=".4" stop-color="#FF7A1F" stop-opacity=".3"/><stop offset="1" stop-color="#FF6A10" stop-opacity="0"/></radialGradient>'
    alt = (f'GitHub: {stats["commits"]} commits this year, {stats["prs"]} pull requests, {stats["stars"]} stars, {stats["followers"]} followers; '
           f'current streak {streak["current"]} days, longest {streak["longest"]}, {streak["total"]} contributions in total')
    return doc(W, round(H), body + "</g>", css + k.css, defs + k.defs(), alt)


def main() -> None:
    login = os.environ.get("GITHUB_REPOSITORY_OWNER", OWNER)
    stats, langs = fetch_overview(login)
    streak = compute_streaks(fetch_days(login), dt.datetime.now(dt.timezone.utc).date())
    print(stats, langs[:5], streak)
    for m in MODES:
        write(OUT / "stats" / f"dashboard-{m}.svg", dashboard_svg(m, stats, langs, streak))


if __name__ == "__main__":
    main()
