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
from poster.common import PAL, MODES, OUT, doc, typo, write  # noqa: E402
from poster.hero import W, text  # noqa: E402
from poster.solid import bar, slab, wheel3d  # noqa: E402
from poster.lettering import solid, width  # noqa: E402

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


def dashboard_svg(mode: str, stats: dict, langs: list[tuple[str, int]], streak: dict) -> str:
    """Four total tiles, language shares as solid bars, and the streak on a solid 24-spoke gauge."""
    c, H = PAL[mode], 448
    css = "@keyframes gr{from{transform:scaleX(.02)}}.gr{transform-box:fill-box;transform-origin:left;animation:gr 1.8s cubic-bezier(.2,.8,.2,1) both}"
    css += "@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}.fl{animation:fl 8s ease-in-out infinite}"
    body = ""

    def number(v, x, y, h, room, uid, depth=5):
        s = f"{v:,}"
        h = min(h, h * room / width(s, h, .18, .15))
        return solid(s, x, y, h, c, depth, .18, .15, uid=uid)[0]

    # totals
    tiles = [("commits", "commits this year"), ("prs", "pull requests"), ("stars", "stars"), ("followers", "followers")]
    for i, (key, label) in enumerate(tiles):
        x = i * 217
        body += (f'<g class="fl" style="animation-delay:-{i * 2}s">{slab(x, 6, 209, 118, c, 10, 20, uid=f"s{i}")}{number(stats[key], x + 24, 30, 34, 150, f"n{i}")}'
                 f'{text(label, x + 24, 94, 14, c["muted"])}</g>')

    # languages (share of code in public repositories)
    top, total = langs[:5], sum(v for _, v in langs) or 1
    peak = max((v for _, v in top), default=1) or 1
    body += slab(0, 140, 426, 304, c, 11, 22, uid="sl") + text("Languages, by share of code", 26, 178, 16, c["ink"], typo.HEAD)
    for i, (name, v) in enumerate(top):
        y, ln = 208 + i * 43, max(4, 190 * v / peak)
        body += (text(name, 26, y + 13, 14.5, c["ink"]) + f'<rect x="128" y="{y + 12}" width="204" height="4" rx="2" fill="{c["line"]}"/>'
                 f'<g class="gr" style="animation-delay:{i * .12:.2f}s">{bar(128, y, ln, 16, c["saffron"], f"b{i}")}</g>'
                 + text(f"{100 * v / total:.1f}%", 398, y + 13, 13.5, c["muted"], anchor="end"))

    # streak
    cur, x = streak["current"], 434
    nxt = next((m for m in MILESTONES if m > cur), cur + 1)
    lit = max(1, round(24 * cur / nxt)) if cur else 0
    gauge, wcss = wheel3d(x + 112, 318, 82, c, 18, 30, 16, 0, lit, spoke=c["leaf"])
    body += slab(x, 140, 426, 304, c, 11, 22, uid="sr") + text("Contribution streak", x + 26, 178, 16, c["ink"], typo.HEAD) + f'<g class="fl">{gauge}</g>'
    css += wcss
    x += 226
    rows = [(cur, "days in a row now"), (streak["longest"], "days, longest run"), (streak["total"], "contributions in total")]
    for i, (v, label) in enumerate(rows):
        y = 212 + i * 72
        body += number(v, x, y, 25, 150, f"r{i}", 4) + text(label, x, y + 47, 13, c["muted"])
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
