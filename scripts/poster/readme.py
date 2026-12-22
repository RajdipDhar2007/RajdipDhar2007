"""Generate README.md (keeps the content of the workflow-managed marker sections).

    python scripts/poster/readme.py
"""
from __future__ import annotations
import sys
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
REPO = "RajdipDhar2007/RajdipDhar2007"
SITE = "https://rajdipdhar2007.github.io/RajdipDhar2007/"
sys.path.insert(0, str(ROOT / "scripts"))


def pic(path: str, alt: str, width: str = "100%", extra: str = "", dark: bool = True) -> str:
    """<picture> with dark/light sources; `path` contains {m} for the mode."""
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{path.format(m="dark")}">'
            f'<source media="(prefers-color-scheme: light)" srcset="{path.format(m="light")}">'
            f'<img alt="{alt}" src="{path.format(m="light")}" width="{width}" {extra}></picture>')


def title(slug: str, alt: str) -> str:
    return f'<h3>{pic("assets/titles/" + slug + "-{m}.svg", alt)}</h3>'


def keyboard() -> str:
    """Every key opens Project World with the repositories that use that tool."""
    from poster.work import ROWS
    return "\n".join(f'<p>{pic(f"assets/keys/row{r}-{{m}}.svg", label, "16%")}' + "".join(f'<a href="{SITE}explore.html#{quote(name)}">{pic(f"assets/keys/{r}{i}-{{m}}.svg", name, "14%")}</a>' for i, (_, name) in enumerate(keys)) + "</p>"
                     for r, (label, keys) in enumerate(ROWS))


def button(slug: str, alt: str, href: str, width: str) -> str:
    return f'<a href="{href}">{pic("assets/buttons/" + slug + "-{m}.svg", alt, width)}</a>'


def card(p: dict) -> str:
    img = pic("assets/projects/" + p["key"] + "-{m}.svg", (p["name"] + ": " + p["desc"]).replace("&", "&amp;").replace('"', "&quot;"), "50%")
    return f'<a href="{p["url"]}">{img}</a>'


def buttons(p: dict) -> str:
    """The row under a card: download (or live site) and source; together exactly as wide as the card."""
    if not p["link"]:
        return button("source-wide", f'{p["name"]} source code', p["url"], "50%")
    href, label = p["link"]
    slug = {"Open the live site": "live", "Download the build": "download-build"}.get(label) or label.lower().replace(" for ", "-")
    return button(slug, f'{label}: {p["name"]}', href, "25%") + button("source", f'{p["name"]} source code', p["url"], "25%")


def main() -> None:
    from poster.panels import ASK, BUILD, INTRO, MAIL
    about = f"Hi, I'm Rajdip. I build {', '.join(BUILD)}. {' '.join(INTRO)} {ASK}. Write to me at {MAIL}."
    owner = REPO.split("/")[0]
    portrait = pic("assets/ascii/portrait-{m}.svg", "Portrait of Rajdip Dhar drawn in text characters", "320")
    portrait = portrait.replace('src="assets/ascii/portrait-light.svg"', 'src="assets/ascii/portrait.gif"')
    out = f'''<a href="{SITE}explore.html">{pic("assets/banners/header-{m}.svg", "Rajdip Dhar, computer science student in Kolkata")}</a>

<p align="center"><a href="scripts/ascii/">{portrait}</a><a href="mailto:{MAIL}">{pic("assets/sections/intro-{m}.svg", about, "520")}</a></p>

{pic("assets/live/greeting-{m}.svg", "What time it is in Kolkata and what Rajdip is probably doing")}

{title("work", "Projects")}

<!-- FEATURED:START -->
<!-- filled by scripts/featured.py from the pinned repositories -->
<!-- FEATURED:END -->

<a href="{SITE}explore.html">{pic("assets/sections/explore-{m}.svg", "Project World: all my repositories as islands in a 3D galaxy. Drag to look around and click one to see what it is.")}</a>

{title("toolbox", "Tools")}

{keyboard()}

{title("stats", "On GitHub")}

{pic("assets/stats/dashboard-{m}.svg", "GitHub stats: commits, pull requests, stars, followers, languages and contribution streak")}

{pic("assets/3d/contribution-{m}.svg", "3D chart of contributions over the last 36 weeks")}

{title("play", "Play")}

<a href="{SITE}">{pic("assets/sections/arcade-{m}.svg", "Bug Hunter, a small space shooter that runs in the browser. Click to play.")}</a>

{title("connect", "Get in touch")}

<p>
<a href="mailto:rajdipdharofficial@gmail.com">{pic("assets/contact/email-{m}.svg", "Email Rajdip", "32%")}</a>
<a href="https://www.linkedin.com/in/rajdip-dhar">{pic("assets/contact/linkedin-{m}.svg", "Rajdip on LinkedIn", "32%")}</a>
<a href="https://github.com/{owner}">{pic("assets/contact/github-{m}.svg", "Rajdip on GitHub", "32%")}</a>
</p>

{pic("assets/banners/footer-{m}.svg", "")}
'''
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from bust import carry, carry_blocks
    old = README.read_text(encoding="utf-8") if README.exists() else ""
    README.write_text(carry_blocks(old, carry(old, out)), encoding="utf-8", newline="\n")
    print("README.md written")


if __name__ == "__main__":
    main()
