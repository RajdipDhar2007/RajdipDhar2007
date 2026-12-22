# How this profile is built

Everything on the README is generated, so it stays consistent in dark and light mode.

| Command | Regenerates |
|---|---|
| `python scripts/poster/build.py` | header, footer, section titles, toolbox, game teaser, contact buttons, **README.md** (no network) |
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

Colours are in `scripts/poster/common.py`: vivid saffron, white, emerald and electric blue. Solids (panels, keys, boxes, spheres) come from `scripts/poster/solid.py`, the extruded lettering from `scripts/poster/lettering.py`.

`scripts/poster/panels.py` draws the introduction, the link buttons and the Project World banner. `docs/explore.html` is Project World,
a dependency-free 3D scene; its islands come from `docs/projects.js`, which `scripts/featured.py` rewrites from the pinned repositories.

`scripts/poster/fx.py` has the moving parts: typed text, streaks of light, equalizers, the sun and Howrah Bridge.
