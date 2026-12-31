# How this profile is built

The big pictures are ray-traced films; the live pieces (introduction, cards, buttons, statistics, contribution chart) are SVGs put together from ray-traced parts. See both below. All of it is generated, so it stays consistent in dark and light mode.

| Command | Regenerates |
|---|---|
| `python scripts/poster/build.py` | introduction, row labels, link buttons, **README.md**, plus the earlier drawn header, titles, keys and banners, which the README no longer shows (no network) |
| `python scripts/ascii/build_svg.py` | the animated ASCII portrait (SVG + GIF), see `scripts/ascii/README.md` |
| `python scripts/featured.py` | project cards from the pinned repositories (needs `GITHUB_TOKEN` or `gh auth login`) |
| `python scripts/city.py` | the 3D contribution chart (same token) |
| `python scripts/cards.py` | the stats dashboard (needs `GITHUB_TOKEN` or `gh auth login`) |
| `python scripts/greeting.py` | the live Kolkata greeting |

Text in every SVG is converted to outlines with `fontTools` (`scripts/typo.py`), because web fonts do not load
inside `<img>` SVGs. Fonts are in `scripts/fonts` (SIL Open Font License); brand icons come from
[simple-icons](https://simpleicons.org) (CC0). Dev aids: `snap.py` (deterministic SVG snapshots through Chrome),
`sheet.py` (contact sheet), `preview_readme.py` (README preview). Tests: `python -m pytest`.

Content lives in `scripts/poster/*.py` (toolbox in `work.ROWS`, intro text in `readme.py`).

Colours are in `scripts/poster/common.py`: flag saffron, white and green on a dark chakra navy. Solids (panels, keys, boxes, spheres) come from `scripts/poster/solid.py`, the extruded lettering from `scripts/poster/lettering.py`.

## Seven looks a day

`scripts/daypart.py` names the parts of the day in Kolkata: sunrise 05, day 07, noon 11, afternoon 14, evening 17, night 20, midnight 23.
The four hourly workflows run `scripts/refresh.py`; the first one to run in a new part of the day points the README at the films lit for it.
The granite panels stay the same all day. The header's skies are `HOURS` in `scripts/render/kolkata.py`, the colour grade of the studio films is `GRADE` in `scripts/render/encode.py`.
GitHub starts scheduled workflows late at busy times, so a change can lag. Preview any look with
`DAYPART=noon python scripts/refresh.py greeting --force`.

## Ray-traced parts for live numbers

Statistics change every hour and GitHub's runners have no renderer, so nothing live can be a finished film. Instead `scripts/render/kit.py`
renders the parts once: granite panels in brass frames, lacquered letters and figures, buttons, the marble shelf, the diya and its flame, the chakra,
the kite, the platform of the chart and its columns. They are in `assets/kit`, with a `.json` beside them that says where things stand.
`scripts/poster/kit.py` embeds the parts a picture needs in its SVG and moves them with CSS; it needs nothing but `fonttools`.

`python scripts/render/kit.py [panels|buttons|glyphs|board|props|chart|day] [--test]` renders them again (about a minute with a GPU).
In the contribution chart the columns run saffron, white and green from the oldest week to the newest; height is the number of contributions that day.

## Ray-traced films

`scripts/render/` holds the 3D scenes. They are modelled in code and rendered with Blender Cycles through the `bpy` package, so no Blender
install is needed (Python 3.13, `pip install bpy pillow playwright`, a GPU helps a lot).

| Command | Makes |
|---|---|
| `python scripts/render/capture.py game` | what plays on the arcade screen: Bug Hunter being played |
| `python scripts/render/capture.py world` | the Project World film, taken from the live page; `parts.py world` renders its lettering first |
| `python scripts/render/capture.py table` | what plays on the laptop of the periodic table: a tour of the live app |
| `py -3.13 scripts/render/sprites.py` | the ship, bugs, boss, power-ups, explosion and logo of Bug Hunter, into `docs/sprites/` |
| `python scripts/render/hero.py [part of the day]` | the header: Howrah Bridge, the river, the name, the flag, under seven skies; the bridge, the far bank, the boats and the sky are in `kolkata.py` |
| `python scripts/render/devices.py [project key]` | one film per project, with its own screenshots from `assets/source/shots`; the walnut desk, brick wall, light tubes and props they share are in `desk.py` |
| `python scripts/render/portfolio.py` | the portfolio film: the laptop from the desk with <https://rajdipdhar2007.github.io/> on it, whose blocks (`blocks.py`, `blocks.npz`) build my face, the game world and the globe |
| `python scripts/render/rooftop.py [part of the day]` | the rooftop beside the introduction: laptop, chai, the ASCII portrait, plants (`quarter.py`), the laptop (`macbook.py`) and an old city where no two houses are alike (`houses.py`); kites by day, fireworks after dark |
| `python scripts/render/ascii_film.py` | the letters on that display, from `preview/portrait-source.webp` (kept out of the repository); run it before `encode.py rooftop` |
| `python scripts/render/parts.py titles\|keys\|world\|arcade\|contact\|footer` | the rest |
| `python scripts/render/encode.py [name]` | animated WebP and a still for each in `assets/films` |

The studio scenes (projects, arcade, contact) are dark at every hour, to match the granite panels; `encode.py` grades them slightly for the hour. `--lit` still renders a daylight version, which nothing uses at present.
Add `--test` to a render for one quick frame in `preview/render`. Finished frames are kept, so delete the folder of a film to render it again.
A newly pinned project shows `default.webp` until `devices.py` has a scene named after its key.

`scripts/poster/panels.py` draws the introduction, the link buttons and the Project World banner. `docs/explore.html` is Project World,
a dependency-free 3D scene: `docs/space.js` is the renderer it shares with Bug Hunter (`docs/index.html`) and `docs/worlds.js` describes each repository's planet; a repository not listed there gets one from its name. The planets come from `docs/projects.js`, which `scripts/featured.py` rewrites from the pinned repositories.

`scripts/poster/fx.py` has the moving parts: typed text, streaks of light, equalizers, the sun and Howrah Bridge.
