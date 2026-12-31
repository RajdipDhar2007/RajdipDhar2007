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
PORTFOLIO = "https://rajdipdhar2007.github.io/"
sys.path.insert(0, str(ROOT / "scripts"))
from daypart import current  # noqa: E402


SIDE = "415"          # pixels, not a share: two fit side by side on a full page, and on a phone they stack so the text stays readable


def pic(path: str, alt: str, width: str = "100%", extra: str = "", dark: bool = True) -> str:
    """<picture> with dark/light sources; `path` contains {m} for the mode."""
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{path.format(m="dark")}">'
            f'<source media="(prefers-color-scheme: light)" srcset="{path.format(m="light")}">'
            f'<img alt="{alt}" src="{path.format(m="light")}" width="{width}" {extra}></picture>')


def movie(name: str, alt: str, width: str = "100%", themed: bool = False) -> str:
    """A ray-traced loop from assets/films; visitors who ask for less motion get its still.

    Films lit by the hour come in seven versions (name-noon.webp ...); keys and titles come in two, for dark and light pages (`themed`)."""
    calm, src = "(prefers-reduced-motion: reduce)", "assets/films/" + name + ("" if themed else "-" + current())
    if not themed:
        return f'<picture><source media="{calm}" srcset="{src}-still.webp"><img alt="{alt}" src="{src}.webp" width="{width}"></picture>'
    dark = "(prefers-color-scheme: dark)"
    return (f'<picture><source media="{calm} and {dark}" srcset="{src}-dark-still.webp"><source media="{calm}" srcset="{src}-light-still.webp">'
            f'<source media="{dark}" srcset="{src}-dark.webp"><img alt="{alt}" src="{src}-light.webp" width="{width}"></picture>')


def title(slug: str, alt: str) -> str:
    return f'<h3>{movie("title-" + slug, alt, themed=True)}</h3>'


def keyboard() -> str:
    """Every key opens Project World with the repositories that use that tool."""
    from poster.work import ROWS
    return "\n".join(f'<p>{pic(f"assets/keys/row{r}-{{m}}.svg", label, "16%")}' + "".join(f'<a href="{SITE}explore.html#{quote(name)}">{movie(f"key-{r}{i}", name, "14%", themed=True)}</a>' for i, (_, name) in enumerate(keys)) + "</p>"
                     for r, (label, keys) in enumerate(ROWS))


def button(slug: str, alt: str, href: str, width: str) -> str:
    return f'<a href="{href}">{pic("assets/buttons/" + slug + "-{m}.svg", alt, width)}</a>'


def film(p: dict) -> str:
    name = p["key"] if (ROOT / "assets" / "films" / f'{p["key"]}-{current()}.webp').exists() else "default"
    return f'<a href="{p["url"]}">{movie(name, p["name"] + " in 3D", "50%")}</a>'


def card(p: dict) -> str:
    img = pic("assets/projects/" + p["key"] + "-{m}.svg", (p["name"] + ": " + p["desc"]).replace("&", "&amp;").replace('"', "&quot;"), "50%")
    return f'<a href="{p["url"]}">{img}</a>'


def buttons(p: dict, wide: bool = False) -> str:
    """The row under a card: download (or live site) and source; as wide as the card, or as the page when `wide`."""
    end, w = ("-wide", "50%") if wide else ("", "25%")
    if not p["link"]:
        return button("source-wide", f'{p["name"]} source code', p["url"], "100%" if wide else "50%")
    href, label = p["link"]
    slug = {"Open the live site": "live", "Download the build": "download-build"}.get(label) or label.lower().replace(" for ", "-")
    return button(slug + end, f'{label}: {p["name"]}', href, w) + button("source" + end, f'{p["name"]} source code', p["url"], w)


def main() -> None:
    from poster.panels import ASK, BUILD, INTRO, MAIL
    about = f"Hi, I'm Rajdip. I build {', '.join(BUILD)}. {' '.join(INTRO)} {ASK}. Write to me at {MAIL}."
    owner = REPO.split("/")[0]
    out = f'''<!-- THEME:{current()} -->
<a href="{SITE}explore.html">{movie("hero", "Rajdip Dhar, computer science student in Kolkata: the name standing in the Hooghly at sunset, in front of Howrah Bridge and the Indian flag")}</a>

<a href="{PORTFOLIO}">{movie("portfolio", "Open my portfolio: a laptop on a desk shows the site, and beside it thousands of small blocks build my face, then a game world, then the Earth, and fly back into the screen")}</a>

<p align="center"><a href="https://github.com/{owner}?tab=repositories">{movie("rooftop", "A rooftop in Kolkata: a laptop showing my projects, a clay cup of steaming chai and a display where falling letters form my portrait; behind them potted plants, a string of bulbs, old houses and Howrah Bridge", SIDE)}</a><a href="mailto:{MAIL}">{pic("assets/sections/intro-{m}.svg", about, SIDE)}</a></p>

{pic("assets/live/greeting-{m}.svg", "What time it is in Kolkata and what Rajdip is probably doing")}

{title("work", "Projects")}

<!-- FEATURED:START -->
<!-- filled by scripts/featured.py from the pinned repositories -->
<!-- FEATURED:END -->

<a href="{SITE}explore.html">{movie("world", "Project World: every one of my repositories is a planet in a 3D galaxy, circling a burning sun. Drag to look around and click a planet to see what it is.")}</a>

{title("toolbox", "Tools")}

{keyboard()}

{title("stats", "On GitHub")}

{pic("assets/stats/dashboard-{m}.svg", "GitHub stats: commits, pull requests, stars, followers, languages and contribution streak")}

{pic("assets/3d/contribution-{m}.svg", "3D chart of contributions over the last 36 weeks")}

{title("play", "Play")}

<a href="{SITE}">{movie("arcade", "Bug Hunter, a 3D space shooter that runs in the browser: a cabinet playing the game, and three of its metal bugs. Click to play.")}</a>

{title("connect", "Get in touch")}

<p align="center"><a href="mailto:rajdipdharofficial@gmail.com">{movie("contact-email", "Email Rajdip", "33%")}</a><a href="https://www.linkedin.com/in/rajdip-dhar">{movie("contact-linkedin", "Rajdip on LinkedIn", "33%")}</a><a href="https://github.com/{owner}">{movie("contact-github", "Rajdip on GitHub", "33%")}</a></p>

<a href="https://github.com/{REPO}">{movie("footer", "Thank you for visiting. Please follow me and leave a star: gold calligraphy between saffron, white and green silk ribbons")}</a>
'''
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from bust import carry, carry_blocks
    old = README.read_text(encoding="utf-8") if README.exists() else ""
    README.write_text(carry_blocks(old, carry(old, out)), encoding="utf-8", newline="\n")
    print("README.md written")


if __name__ == "__main__":
    main()
