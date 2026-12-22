"""Generate README.md (keeps the content of the workflow-managed marker sections).

    python scripts/poster/readme.py
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
REPO = "RajdipDhar2007/RajdipDhar2007"


def pic(path: str, alt: str, width: str = "100%", extra: str = "", dark: bool = True) -> str:
    """<picture> with dark/light sources; `path` contains {m} for the mode."""
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{path.format(m="dark")}">'
            f'<source media="(prefers-color-scheme: light)" srcset="{path.format(m="light")}">'
            f'<img alt="{alt}" src="{path.format(m="light")}" width="{width}" {extra}></picture>')


def title(slug: str, alt: str) -> str:
    return f'<h3>{pic("assets/titles/" + slug + "-{m}.svg", alt)}</h3>'


def card(p: dict, wide: bool = False) -> str:
    """Table cell: the project card (links to the repo) and plain text links under it."""
    img = pic("assets/projects/" + p["key"] + "-{m}.svg", (p["name"] + ": " + p["desc"]).replace('"', "&quot;"))
    links = ([f'<a href="{p["link"][0]}">{p["link"][1]}</a>'] if p["link"] else []) + [f'<a href="{p["url"]}">Source code</a>']
    return f'<td {"colspan=" + chr(34) + "2" + chr(34) if wide else "width=" + chr(34) + "50%" + chr(34)} valign="top">\n<a href="{p["url"]}">{img}</a><br>\n{" &nbsp;/&nbsp; ".join(links)}\n</td>'


def main() -> None:
    owner = REPO.split("/")[0]
    portrait = pic("assets/ascii/portrait-{m}.svg", "Portrait of Rajdip Dhar drawn in text characters", "320", 'align="left"')
    portrait = portrait.replace('src="assets/ascii/portrait-light.svg"', 'src="assets/ascii/portrait.gif"')
    out = f'''{pic("assets/banners/header-{m}.svg", "Rajdip Dhar, computer science student in Kolkata")}

<a href="scripts/ascii/">{portrait}</a>

Hi, I'm Rajdip. I'm doing my B.Tech in Computer Science at **Heritage Institute of Technology, Kolkata** (2026 to 2030).

I build web apps, Android apps and games. One of them is [UltimateCraft](https://github.com/{owner}/UltimateCraft), a voxel survival game written from scratch in C and OpenGL. I've also made an [attendance tracker](https://github.com/{owner}/AttendTrack) for Android with a bunk calculator, and [Rack Up](https://github.com/{owner}/Rack_Up-Onchain_Hi-Lo), a multiplayer Hi-Lo game on Base Sepolia.

At the moment I'm learning machine learning and data science, and trying out LLM apps and automation.

**I'm looking for an internship.** If you have one, or want to build something together, write to me at [rajdipdharofficial@gmail.com](mailto:rajdipdharofficial@gmail.com).

<br clear="left">

{pic("assets/live/greeting-{m}.svg", "What time it is in Kolkata and what Rajdip is probably doing")}

{title("work", "Projects")}

<!-- FEATURED:START -->
<!-- filled by scripts/featured.py from the pinned repositories -->
<!-- FEATURED:END -->

Everything else is in [my repositories](https://github.com/{owner}?tab=repositories).

{title("toolbox", "Tools")}

{pic("assets/sections/toolbox-{m}.svg", "Languages: Python, TypeScript, JavaScript, Kotlin, C, HTML. Build with: React, Vite, Android, OpenGL, Git, GitHub. Learning: Django, Solidity, Jupyter, machine learning, data science, LLM apps, automation")}

{title("stats", "On GitHub")}

{pic("assets/stats/dashboard-{m}.svg", "GitHub stats: commits, pull requests, stars, followers, languages and contribution streak")}

{pic("assets/3d/contribution-{m}.svg", "3D chart of contributions over the last 36 weeks")}

{title("play", "Play")}

<a href="https://rajdipdhar2007.github.io/RajdipDhar2007/">{pic("assets/sections/arcade-{m}.svg", "Bug Hunter, a small space shooter that runs in the browser. Click to play.")}</a>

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
