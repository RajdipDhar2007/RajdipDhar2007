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
from poster.common import MODES, OUT, doc, screen, typo, write  # noqa: E402
from poster.hero import W, text  # noqa: E402
from poster.fx import equalizer  # noqa: E402
from poster.solid import bar, slab  # noqa: E402
from poster.lettering import letters, solid, width  # noqa: E402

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
MILESTONES = [7, 14, 30, 50, 100, 200, 300, 365, 500, 750, 1000, 2000]


def reel(v: int, x: float, y: float, h: float, room: float, c: dict, uid: str, t0: float = 0) -> tuple[str, str]:
    """A number that rolls into place like an odometer: (svg, css)."""
    s = f"{v:,}"
    h = min(h, h * room / width(s, h, .19, .16))
    out, css, cx = "", "", x
    for i, ch in enumerate(s):
        w = width(ch, h, .19, .16)
        if ch == ",":
            out += solid(ch, cx, y, h, c, 4, .19, .16, uid=f"{uid}{i}", t0=t0 + 1)[0]
        else:
            turns, pitch = [*range(10), *range(int(ch) + 1)], h * 1.5
            strip = "".join(letters(str(d), cx, y - k * pitch, h, f"url(#{uid}f)", .19, .16)[0] for k, d in enumerate(reversed(turns)))
            last = (len(turns) - 1) * pitch
            css += f"@keyframes {uid}{i}{{from{{transform:translateY({last:.1f}px)}}to{{transform:translateY(0)}}}}.{uid}{i}{{animation:{uid}{i} {1.6 + i * .25:.2f}s cubic-bezier(.15,.8,.2,1) {t0}s both}}"
            out += f'<clipPath id="{uid}{i}c"><rect x="{cx - 2:.1f}" y="{y - 4}" width="{w + 6:.1f}" height="{h + 8:.1f}"/></clipPath><g clip-path="url(#{uid}{i}c)"><g class="{uid}{i}">{strip}</g></g>'
        cx += w + h * .16
    return (f'<linearGradient id="{uid}f" gradientUnits="userSpaceOnUse" x1="{x}" y1="0" x2="{cx:.0f}" y2="0"><stop offset="0" stop-color="{c["type"][0]}"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="{c["type"][2]}"/></linearGradient>{out}'), css


def dashboard_svg(mode: str, stats: dict, langs: list[tuple[str, int]], streak: dict) -> str:
    """Rolling totals, language bars with light flowing through them, and the streak as a burning ring."""
    c, H = screen(mode), 448
    tones = (c["saffron"], c["leaf"], c["indigo"], "#FFB37A", "#7DF5C4")
    css = ("@keyframes gr{from{transform:scaleX(.02)}}.gr{transform-box:fill-box;transform-origin:left;animation:gr 1.6s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}.fl{animation:fl 3.6s ease-in-out infinite}"
           "@keyframes flw{from{transform:translateX(-70px)}to{transform:translateX(230px)}}.flw{animation:flw 1.9s linear infinite}")
    body = ""

    def number(v, x, y, h, room, uid, t0=0.0):
        nonlocal css
        svg, more = reel(v, x, y, h, room, c, uid, t0)
        css += more
        return svg

    # totals
    tiles = [("commits", "commits this year"), ("prs", "pull requests"), ("stars", "stars"), ("followers", "followers")]
    for i, (key, label) in enumerate(tiles):
        x, tone = i * 217, tones[i % 3]
        body += (f'<g class="fl" style="animation-delay:-{i * .9}s">{slab(x, 8, 209, 118, c, 10, 20, side=tone, uid=f"s{i}")}{number(stats[key], x + 24, 32, 36, 150, f"n{i}", i * .15)}'
                 f'{text(label, x + 24, 98, 14, "#fff", typo.HEAD)}</g>')
        eq, ecss = equalizer(x + 146, 60, 6, c, 24, i + 2)
        body += f'<g class="fl" style="animation-delay:-{i * .9}s">{eq}</g>'
    css += ecss

    # languages (share of code in public repositories)
    top, total = langs[:5], sum(v for _, v in langs) or 1
    peak = max((v for _, v in top), default=1) or 1
    body += slab(0, 140, 426, 304, c, 11, 22, uid="sl", side=c["leaf"]) + text("Languages, by share of code", 26, 178, 17, "#fff", typo.HEAD)
    for i, (name, v) in enumerate(top):
        y, ln = 208 + i * 43, max(6, 190 * v / peak)
        body += (text(name, 26, y + 13, 14.5, "#fff", typo.HEAD) + f'<rect x="128" y="{y + 12}" width="204" height="4" rx="2" fill="{c["line"]}"/>'
                 f'<clipPath id="lc{i}"><rect x="128" y="{y}" width="{ln:.1f}" height="16"/></clipPath><g class="gr" style="animation-delay:{i * .12:.2f}s">{bar(128, y, ln, 16, tones[i], f"b{i}")}'
                 f'<g clip-path="url(#lc{i})"><rect class="flw" x="128" y="{y}" width="60" height="16" fill="url(#shine)" style="animation-delay:-{i * .4:.1f}s"/></g></g>'
                 + text(f"{100 * v / total:.1f}%", 402, y + 13, 14, ("#8E9BFF" if tones[i] == c["indigo"] else tones[i]), typo.HEAD, "end"))

    # streak: a ring of light towards the next milestone, sparks on two orbits and a flame in the middle
    cur, x = streak["current"], 434
    nxt = next((m for m in MILESTONES if m > cur), cur + 1)
    share, cx, cy, r = min(1, cur / nxt), x + 112, 312, 70
    dots = "".join(f'<g class="orb" style="animation-delay:-{k * 1.1:.1f}s;animation-duration:{3 + k % 3}s"><circle cx="{cx}" cy="{cy - r - 14 + k % 2 * 28}" r="{2 + k % 2}" fill="{tones[k % 3]}"/></g>' for k in range(6))
    flame = (f'<g class="fm"><path d="M{cx} {cy - 44} C{cx + 8} {cy - 22} {cx + 34} {cy - 14} {cx + 30} {cy + 12} C{cx + 28} {cy + 32} {cx + 12} {cy + 40} {cx} {cy + 40} C{cx - 14} {cy + 40} {cx - 30} {cy + 30} {cx - 30} {cy + 10} C{cx - 30} {cy - 6} {cx - 18} {cy - 12} {cx - 16} {cy - 26} C{cx - 8} {cy - 22} {cx - 4} {cy - 32} {cx} {cy - 44}Z" fill="url(#fm)"/></g>'
             f'<g class="fm" style="animation-delay:-.3s"><path d="M{cx + 1} {cy - 12} C{cx + 6} {cy} {cx + 17} {cy + 6} {cx + 15} {cy + 20} C{cx + 13} {cy + 34} {cx - 13} {cy + 34} {cx - 15} {cy + 20} C{cx - 16} {cy + 8} {cx - 4} {cy + 2} {cx + 1} {cy - 12}Z" fill="#fff"/></g>')
    arc = f'M{cx} {cy - r} A{r} {r} 0 1 1 {cx - .01} {cy - r}'
    body += (slab(x, 140, 426, 304, c, 11, 22, uid="sr", side=c["saffron"]) + text("Contribution streak", x + 26, 178, 17, "#fff", typo.HEAD) +
             f'<circle class="hot" cx="{cx}" cy="{cy}" r="100" fill="url(#hot)"/><path d="{arc}" fill="none" stroke="{c["line"]}" stroke-width="12"/>'
             f'<path class="ar" d="{arc}" pathLength="100" fill="none" stroke="url(#rg)" stroke-width="12" stroke-linecap="round" stroke-dasharray="{100 * share:.1f} 100"/>{dots}{flame}')
    body += (f'<defs><linearGradient id="rg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c["leaf"]}"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="{c["saffron"]}"/></linearGradient>'
             f'<linearGradient id="fm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFC48F"/><stop offset=".5" stop-color="{c["saffron"]}"/><stop offset="1" stop-color="#FF4B12"/></linearGradient>'
             f'<radialGradient id="hot"><stop offset="0" stop-color="{c["saffron"]}" stop-opacity=".8"/><stop offset="1" stop-color="{c["saffron"]}" stop-opacity="0"/></radialGradient></defs>')
    css += ("@keyframes ar{from{stroke-dasharray:0 100}}.ar{animation:ar 2.2s cubic-bezier(.3,.8,.2,1) both}"
            f"@keyframes orb{{to{{transform:rotate(360deg)}}}}.orb{{transform-origin:{cx}px {cy}px;animation:orb 4s linear infinite}}"
            "@keyframes fm{0%,100%{transform:scale(1,1) skewX(0)}25%{transform:scale(.94,1.1) skewX(3deg)}50%{transform:scale(1.05,.95)}75%{transform:scale(.96,1.07) skewX(-4deg)}}.fm{transform-box:fill-box;transform-origin:50% 100%;animation:fm .9s ease-in-out infinite}"
            "@keyframes hot{0%,100%{opacity:.5}50%{opacity:1}}.hot{animation:hot 1.8s ease-in-out infinite}")
    x += 226
    rows = [(cur, "days in a row now"), (streak["longest"], "days, longest run"), (streak["total"], "contributions in total")]
    for i, (v, label) in enumerate(rows):
        y = 210 + i * 72
        body += number(v, x, y, 27, 160, f"r{i}", .3 + i * .2) + text(label, x, y + 47, 13, c["muted"])
    label = (f'GitHub: {stats["commits"]} commits this year, {stats["prs"]} pull requests, {stats["stars"]} stars, {stats["followers"]} followers; '
             f'current streak {cur} days, longest {streak["longest"]}, {streak["total"]} contributions in total')
    return doc(W, H, body, css, "", label)


def main() -> None:
    login = os.environ.get("GITHUB_REPOSITORY_OWNER", OWNER)
    stats, langs = fetch_overview(login)
    streak = compute_streaks(fetch_days(login), dt.datetime.now(dt.timezone.utc).date())
    print(stats, langs[:5], streak)
    for m in MODES:
        write(OUT / "stats" / f"dashboard-{m}.svg", dashboard_svg(m, stats, langs, streak))


if __name__ == "__main__":
    main()
