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
from poster.common import PAL, MODES, OUT, cham, doc, typo, wheel, write  # noqa: E402
from poster.hero import W, text  # noqa: E402
from poster.lettering import letters, width  # noqa: E402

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
    """One panel: four totals, language shares as bars, and the streak on a 24-step wheel gauge."""
    c, H = PAL[mode], 404
    css = "@keyframes gr{from{transform:scaleX(0)}}.gr{transform-box:fill-box;transform-origin:left;animation:gr 1.1s cubic-bezier(.2,.8,.2,1) both}"
    body = (f'<path d="{cham(1, 1, W - 2, H - 2, 24)}" fill="{c["card"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
            f'<path d="M28 128 H{W - 28} M{W / 2 + 20} 152 V{H - 28}" stroke="{c["line"]}" stroke-width="1.5"/>')

    def number(v, x, y, h, col, room):
        s = f"{v:,}"
        h = min(h, h * room / width(s, h, .17, .14))
        return letters(s, x, y, h, col, .17, .14)[0]

    # totals
    tiles = [("commits", "commits this year"), ("prs", "pull requests"), ("stars", "stars"), ("followers", "followers")]
    for i, (key, label) in enumerate(tiles):
        x = 28 + i * 205
        body += number(stats[key], x, 32, 38, c["ink"], 170) + text(label, x, 100, 15, c["muted"])

    # languages (share of code in public repositories)
    top, total = langs[:5], sum(v for _, v in langs) or 1
    peak = max((v for _, v in top), default=1) or 1
    body += text("Languages, by share of code", 28, 174, 16, c["ink"], typo.HEAD)
    for i, (name, v) in enumerate(top):
        y, bar = 204 + i * 36, max(3, 200 * v / peak)
        body += (text(name, 28, y + 12, 15, c["ink"]) + f'<path d="M136 {y + 7} h200" stroke="{c["line"]}" stroke-width="1.5"/>'
                 f'<rect class="gr" x="136" y="{y}" width="{bar:.1f}" height="14" fill="{c["saffron"]}" style="animation-delay:{i * .08:.2f}s"/>'
                 + text(f"{100 * v / total:.1f}%", W / 2 - 8, y + 12, 14, c["muted"], anchor="end"))

    # streak
    cur, x = streak["current"], W / 2 + 48
    nxt = next((m for m in MILESTONES if m > cur), cur + 1)
    lit = max(1, round(24 * cur / nxt)) if cur else 0
    body += text("Contribution streak", x, 174, 16, c["ink"], typo.HEAD) + wheel(x + 78, 278, 76, c["leaf"], 1.7, lit, c["line"])
    x += 186
    rows = [(cur, "days in a row now"), (streak["longest"], "days, longest run"), (streak["total"], "contributions in total")]
    for i, (v, label) in enumerate(rows):
        y = 198 + i * 62
        body += number(v, x, y, 24, c["ink"], 150) + text(label, x, y + 42, 13.5, c["muted"])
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
