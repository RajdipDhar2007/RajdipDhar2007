"""Featured projects, driven by what is pinned on the GitHub profile.

    python scripts/featured.py     # needs GITHUB_TOKEN / GH_TOKEN (or `gh auth login` locally)

Pin or unpin repositories on the profile and the next run (hourly in Actions) redraws the project
cards, rewrites the FEATURED block of README.md and refreshes docs/projects.js (Project World).
"""
from __future__ import annotations
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from poster.common import MODES, OUT  # noqa: E402
from poster import work  # noqa: E402
from poster.common import write  # noqa: E402
from cards import gql, OWNER  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
WORLD = ROOT / "docs" / "projects.js"
ICONS = {"python": "python", "typescript": "typescript", "javascript": "javascript", "kotlin": "kotlin", "c": "c", "html": "html",
         "jupyter notebook": "jupyter", "solidity": "solidity", "css": "html", "vue": "vite"}
CURATED_ART = {"ultimatecraft": "ultimatecraft", "loci": "loci", "attendtrack": "attendtrack", "frontlit": "attendtrack", "meridian": "meridian",
               "periodictable": "periodic", "rackuponchainhilo": "rack", "taskflow": "tasks"}
ART_BY_LANG = {"c": "ultimatecraft", "c++": "ultimatecraft", "kotlin": "attendtrack", "java": "attendtrack", "swift": "attendtrack",
               "typescript": "loci", "solidity": "chain", "python": "terminal", "javascript": "terminal", "html": "terminal", "css": "terminal"}

SHORT = {"AUTUMN-INTERNSHIP-PROGRAM-ON-DATA-SCIENCE-2026": "Data Science 2026", "IDEAS_TIH_Quiz_Autumn_26": "IDEAS Quiz", "data-analytics-assignments": "Data Analytics",
         "Red_Tape_Navigator": "Red Tape Navigator", "Python_Crash_Course": "Python Crash Course"}

QUERY = """query($l:String!){user(login:$l){
  pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{...F}}}
  repositories(first:60,privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{...F}}
  }}
fragment F on Repository{name description homepageUrl url isArchived stargazerCount repositoryTopics(first:12){nodes{topic{name}}}
  primaryLanguage{name} languages(first:3,orderBy:{field:SIZE,direction:DESC}){nodes{name}}
  latestRelease{releaseAssets(first:20){nodes{name downloadUrl}}}}"""


def pretty(name: str) -> str:
    if name in SHORT:
        return SHORT[name]
    words = re.sub(r"[_-]+", " ", name).split()
    return " ".join(words[:2]) if len(" ".join(words)) > 16 else " ".join(words)


def pick_asset(assets: list[dict]) -> tuple[str, str] | None:
    """Best installable release asset as (url, link text), or None."""
    def rank(a):
        n = a["name"].lower()
        order = [(n.endswith(".apk"), 0, "Download for Android"), (n.endswith(".msi"), 1, "Download for Windows"),
                 (n.endswith(".exe") and "setup" in n, 1, "Download for Windows"), (n.endswith(".exe"), 2, "Download for Windows"),
                 (n.endswith(".zip") and ("win" in n), 3, "Download for Windows"), (n.endswith(".dmg"), 4, "Download for macOS"),
                 (n.endswith(".zip"), 5, "Download the build"), (n.endswith(".appimage"), 6, "Download for Linux"),
                 (n.endswith((".tar.gz", ".tgz")), 7, "Download for Linux")]
        for ok, r, label in order:
            if ok:
                return r, label
        return 99, ""
    best = min(assets, key=lambda a: rank(a)[0], default=None)
    if not best or rank(best)[0] == 99:
        return None
    return best["downloadUrl"], rank(best)[1]


def project(node: dict, idx: int) -> dict:
    langs = [n["name"] for n in node["languages"]["nodes"]] or ([node["primaryLanguage"]["name"]] if node["primaryLanguage"] else [])
    prim = (langs[0] if langs else "").lower()
    key = re.sub(r"[^a-z0-9]+", "", node["name"].lower()) or f"repo{idx}"
    icon = ICONS.get(prim, "github")
    art = CURATED_ART.get(key) or ("chain" if "solidity" in [l.lower() for l in langs] else None) or ART_BY_LANG.get(prim) or ["terminal", "chain", "loci", "meridian"][idx % 4]
    desc = (node["description"] or "No description yet.").strip()
    desc = re.sub(r"\s+", " ", desc)
    desc = re.sub(rf"^{re.escape(node['name'])}\s*[-:\u2014]\s*", "", desc)      # the card already shows the name
    desc = re.sub(r"\s*(A RAJDIP DHAR project\b.*|Star it!\s*)$", "", desc, flags=re.I) or desc           # sign-off, not a description
    desc = desc[:1].upper() + desc[1:]
    if len(desc) > 150:
        desc = desc[:147].rsplit(" ", 1)[0] + "..."
    got = pick_asset((node.get("latestRelease") or {}).get("releaseAssets", {}).get("nodes", []))
    home = node.get("homepageUrl") or ""
    link = got if got else (home, "Open the live site") if home and "/releases" not in home else None
    return dict(key=key, art=art, name=pretty(node["name"]), repo=node["name"], url=node["url"], icon=icon, chips=langs[:3] or ["Code"], desc=desc, link=link)


def build_featured(projects: list[dict]) -> str:
    """Two projects per row: film, words, buttons. No whitespace between the images: 50% + 50% must fit on one line."""
    from poster.readme import buttons, card, film
    rows = []
    for i in range(0, len(projects), 2):
        two = projects[i:i + 2]
        if len(two) == 2:
            rows.append(f'<p>{"".join(map(film, two))}<br>{"".join(map(card, two))}<br>{"".join(map(buttons, two))}</p>')
        else:                                                    # the last of an odd number fills the row: film left, words right
            rows.append(f'<p>{film(two[0])}{card(two[0])}<br>{buttons(two[0], wide=True)}</p>')
    return "\n".join(rows)


def replace_block(text: str, name: str, content: str) -> str:
    pat = re.compile(rf"(<!-- {name}:START -->\n).*?(\n<!-- {name}:END -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"README.md has no {name} block (run scripts/poster/readme.py once)")
    return pat.sub(lambda m: m.group(1) + content + m.group(2), text)


def main() -> None:
    login = os.environ.get("GITHUB_REPOSITORY_OWNER", OWNER)
    u = gql(QUERY, l=login)["user"]
    pinned = [n for n in u["pinnedItems"]["nodes"] if n]
    projects = [project(n, i) for i, n in enumerate(pinned)]
    print("pinned:", [p["repo"] for p in projects])

    keep = set()
    for i, p in enumerate(projects):
        for m in MODES:
            write(OUT / "projects" / f"{p['key']}-{m}.svg", work.caption(p, m, i, tall=len(projects) % 2 == 1 and i == len(projects) - 1))
            keep.add(f"{p['key']}-{m}.svg")
    for f in (OUT / "projects").glob("*.svg"):
        if f.name not in keep:
            f.unlink()

    # docs/explore.html shows every public repository: the pinned ones on the inner ring, the rest further out
    pins = {n["name"] for n in pinned}
    rest = [project(n, i) | dict(node=n) for i, n in enumerate(u["repositories"]["nodes"]) if n["name"] not in pins and n["name"] != login]
    world = [dict(name=p["name"], desc=p["desc"], langs=p["chips"], art=p["art"], url=p["url"], link=list(p["link"]) if p["link"] else None, pin=p["repo"] in pins, stars=n.get("stargazerCount", 0),
                  topics=[t["topic"]["name"] for t in n.get("repositoryTopics", {}).get("nodes", [])]) for p, n in [*zip(projects, pinned), *((r, r["node"]) for r in rest)]]
    WORLD.write_text("window.PROJECTS = " + json.dumps(world, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8", newline="\n")

    text = README.read_text(encoding="utf-8")
    text = replace_block(text, "FEATURED", build_featured(projects))
    README.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
