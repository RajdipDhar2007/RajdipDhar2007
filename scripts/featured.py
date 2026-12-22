"""Featured projects, driven by what is pinned on the GitHub profile.

    python scripts/featured.py     # needs GITHUB_TOKEN / GH_TOKEN (or `gh auth login` locally)

Pin or unpin repositories on the profile and the next run (hourly in Actions) redraws the project
cards and rewrites the FEATURED block of README.md.
"""
from __future__ import annotations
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
ICONS = {"python": "python", "typescript": "typescript", "javascript": "javascript", "kotlin": "kotlin", "c": "c", "html": "html",
         "jupyter notebook": "jupyter", "solidity": "solidity", "css": "html", "vue": "vite"}
CURATED_ART = {"ultimatecraft": "ultimatecraft", "loci": "loci", "attendtrack": "attendtrack", "meridian": "meridian",
               "periodictable": "periodic", "rackuponchainhilo": "rack", "taskflow": "tasks"}
ART_BY_LANG = {"c": "ultimatecraft", "c++": "ultimatecraft", "kotlin": "attendtrack", "java": "attendtrack", "swift": "attendtrack",
               "typescript": "loci", "solidity": "chain", "python": "terminal", "javascript": "terminal", "html": "terminal", "css": "terminal"}

QUERY = """query($l:String!){user(login:$l){
  pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{...F}}}
  }}
fragment F on Repository{name description homepageUrl url isArchived
  primaryLanguage{name} languages(first:3,orderBy:{field:SIZE,direction:DESC}){nodes{name}}
  latestRelease{releaseAssets(first:20){nodes{name downloadUrl}}}}"""


def pretty(name: str) -> str:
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
    desc = re.sub(r"\s*A RAJDIP DHAR project\b.*$", "", desc, flags=re.I) or desc           # sign-off, not a description
    desc = desc[:1].upper() + desc[1:]
    if len(desc) > 150:
        desc = desc[:147].rsplit(" ", 1)[0] + "..."
    got = pick_asset((node.get("latestRelease") or {}).get("releaseAssets", {}).get("nodes", []))
    home = node.get("homepageUrl") or ""
    link = got if got else (home, "Open the live site") if home and "/releases" not in home else None
    return dict(key=key, art=art, name=pretty(node["name"]), repo=node["name"], url=node["url"], icon=icon, chips=langs[:3] or ["Code"], desc=desc, link=link)


def build_featured(projects: list[dict]) -> str:
    """Two cards per row; with an odd number of pins the first one gets a full-width row, so no cell is left empty."""
    from poster.readme import card
    lead = projects[:len(projects) % 2]
    rest = projects[len(lead):]
    rows = [[card(p, wide=True)] for p in lead] + [[card(a), card(b)] for a, b in zip(rest[::2], rest[1::2])]
    return "<table>\n" + "\n".join("<tr>\n" + "\n".join(r) + "\n</tr>" for r in rows) + "\n</table>"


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
            write(OUT / "projects" / f"{p['key']}-{m}.svg", work.project_card(p, m, wide=i < len(projects) % 2))
            keep.add(f"{p['key']}-{m}.svg")
    for f in (OUT / "projects").glob("*.svg"):
        if f.name not in keep:
            f.unlink()

    text = README.read_text(encoding="utf-8")
    text = replace_block(text, "FEATURED", build_featured(projects))
    README.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
