import datetime as dt
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cards  # noqa: E402
import daypart  # noqa: E402
import featured  # noqa: E402
import city  # noqa: E402
import greeting  # noqa: E402
from poster.solid import mix  # noqa: E402
from poster import arcade, hero, lettering, panels, work  # noqa: E402

SVG_BUDGET_KB = 500
TOTAL_BUDGET_MB = 20                                 # what one visitor downloads: ray-traced loops are heavy, keep them in check
FILM_BUDGET_MB = 5


def _ok(svg: str):
    ET.fromstring(svg)                                   # well-formed XML
    assert "prefers-reduced-motion" in svg               # every animated SVG respects reduced motion
    assert "<script" not in svg and "javascript:" not in svg.lower()
    assert "@import" not in svg and "http://fonts" not in svg and "https://fonts" not in svg   # no external fonts in <img> SVGs


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_generated_svgs_are_valid(mode):
    _ok(hero.header(mode))
    _ok(hero.footer(mode))
    _ok(hero.section_title("PROJECTS", mode))
    _ok(hero.contact_button("Email", "x@y.z", "gmail", mode))
    _ok(arcade.arcade_card(mode))
    for r, (_, keys) in enumerate(work.ROWS):
        _ok(work.row_label(r, mode))
        _ok(work.key_tile(r, len(keys) - 1, mode))
    for art in work.ART:
        _ok(work.project_card(dict(key="x", name="Sample & Co", desc="A <short> description.", chips=["C"], art=art), mode))
    for tall in (False, True):
        _ok(work.caption(dict(name="Sample & Co", desc="A <short> description.", chips=["C", "Python"]), mode, 1, tall))
    _ok(panels.intro(mode))
    _ok(panels.explore(mode))
    for slug in panels.SIZES:
        _ok(panels.button(slug, mode))
    _ok(cards.dashboard_svg(mode, {"commits": 1, "prs": 2, "stars": 3, "followers": 4}, [("C", 10), ("Python", 5)], {"total": 9, "current": 2, "longest": 3}))
    for scene in hero.SCENES:
        _ok(greeting_svg(mode, scene))


def greeting_svg(mode, scene):
    return hero.greeting_svg(mode, "Night in Kolkata", "updated now", scene)


def test_chart_draws_one_column_per_active_day():
    for grid in ([[0] * 7] * 36, [[0, 1, 2, 3, 0, 500, 9]] * 36, [[0] * 6 + [4]]):
        svg = city.city_svg("dark", grid)
        _ok(svg)
        assert svg.count('clip-path="url(#base)"') == sum(v > 0 for col in grid for v in col)


def test_big_numbers_and_empty_accounts_fit():
    for n in (0, 9, 12345, 1234567):
        svg = cards.dashboard_svg("dark", dict(commits=n, prs=n, stars=n, followers=n), [("Jupyter Notebook", 1)] if n else [], dict(total=n, current=n, longest=n))
        _ok(svg)


def test_kit_has_every_letter_in_every_colour():
    from poster import kit
    for ch in kit.spots("glyphs"):
        for tone in "swg":
            assert (kit.DIR / f"g-{tone}-{ord(ch)}.webp").exists(), ch
    k = kit.Kit()
    k.lettering("AAA", 0, 0, 20, "s")
    assert len(k.used) == 1                              # a part is embedded once, however often it is used


def test_text_is_outlined_not_font_dependent():
    svg = hero.header("dark")
    assert "<text" not in svg                             # stylish fonts are converted to paths


def test_lettering_covers_the_characters_used():
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789,.-'&":
        assert ch in lettering.GLYPHS
    svg, w = lettering.letters("RAJDIP", 0, 0, 60, "#fff")
    assert w == pytest.approx(lettering.width("RAJDIP", 60)) and w > 0


def test_descriptions_are_cleaned():
    node = dict(name="Demo", description="Demo - a small thing. A RAJDIP DHAR project. Star it!", homepageUrl="", url="u",
                primaryLanguage=None, languages={"nodes": []}, latestRelease=None)
    assert featured.project(node, 0)["desc"] == "A small thing."


def test_committed_assets_fit_the_budget():
    files = [p for p in (ROOT / "assets").rglob("*") if p.is_file() and "source" not in p.parts]
    assert files, "run: python scripts/poster/build.py"
    for p in (f for f in files if f.suffix == ".svg"):
        assert p.stat().st_size / 1024 < SVG_BUDGET_KB, f"{p} is over {SVG_BUDGET_KB} KB"
    for p in (f for f in files if f.suffix == ".webp"):
        assert p.stat().st_size / 1e6 < FILM_BUDGET_MB, f"{p} is over {FILM_BUDGET_MB} MB"
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    refs = {r for r in re.findall(r'(?:src|srcset)="(assets/[^"?]+)', text) if "-still." not in r}
    for other in ("light", "dark"):                      # a visitor loads one theme, never both
        loaded = sum((ROOT / r).stat().st_size for r in refs if f"-{other}." not in r)
        assert loaded / 1e6 < TOTAL_BUDGET_MB, f"theme payload is {loaded / 1e6:.1f} MB"
    assert (ROOT / "assets" / "ascii" / "portrait.gif").stat().st_size < 2e6   # GitHub camo limit is 5 MB; keep it < 2 MB


def test_readme_references_existing_files():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for ref in re.findall(r'(?:src|srcset|href)="(?!https?:|mailto:|#)([^"]+)"', text):
        assert (ROOT / ref.split("?")[0]).exists(), f"README references missing file {ref}"
    assert text.count("<picture>") >= 15


@pytest.mark.parametrize("page", ["index.html", "explore.html"])
def test_pages_are_self_contained(page):
    html = (ROOT / "docs" / page).read_text(encoding="utf-8")
    assert "<canvas" in html and "requestAnimationFrame" in html
    assert not re.search(r'(?:src|href)="https?://(?!github\.com/RajdipDhar2007)', html), "game must not load third-party resources"
    for f in re.findall(r"url\((fonts/[^)]+)\)", html):
        assert (ROOT / "docs" / f).exists(), f


def test_readme_has_no_code_poster_leftovers():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "```" not in text and "ls projects" not in text and "./play" not in text


def test_every_download_label_has_a_button():
    from poster.readme import buttons
    names = ["a.apk", "a.msi", "a.exe", "a-win.zip", "a.dmg", "a.zip", "a.AppImage", "a.tar.gz"]
    links = [featured.pick_asset([dict(name=n, downloadUrl="https://x/" + n)]) for n in names] + [("https://x", "Open the live site"), None]
    for link in links:
        for wide, total in ((False, 50), (True, 100)):
            html = buttons(dict(name="A", url="https://y", link=link), wide)
            for slug in re.findall(r'src="assets/buttons/([\w-]+)-light\.svg"', html):
                assert slug in panels.SIZES, slug
            assert sum(map(int, re.findall(r'width="(\d+)%"', html))) == total


def test_projects_fill_every_row():
    p = dict(key="nofilm", name="A", desc="d", url="https://y", link=None)
    for n in (1, 2, 3, 6):
        for row in featured.build_featured([p] * n).split("\n"):
            for line in row.split("<br>"):
                assert sum(map(int, re.findall(r'width="(\d+)%"', line))) == 100
        assert "assets/films/default-" in featured.build_featured([p] * n)


def test_every_film_has_a_still():
    films = [f for f in (ROOT / "assets" / "films").glob("*.webp") if not f.stem.endswith("-still")]
    assert films, "run: python scripts/render/encode.py"
    for f in films:
        assert f.with_name(f.stem + "-still.webp").exists(), f.name


def test_streak_math():
    day = dt.date(2026, 10, 16)
    days = {(day - dt.timedelta(days=i)).isoformat(): c for i, c in enumerate([0, 2, 1, 1, 0, 3, 4, 1])}
    s = cards.compute_streaks(days, day)               # today empty -> streak counts back from yesterday
    assert s["current"] == 3 and s["longest"] == 3 and s["total"] == 12
    days[day.isoformat()] = 1
    assert cards.compute_streaks(days, day)["current"] == 4


@pytest.mark.parametrize("utc_hour,word", [(0, "morning"), (6, "morning"), (12, "evening"), (18, "Night"), (23, "Night")])
def test_greeting_uses_ist(utc_hour, word):
    # 00:00 UTC = 05:30 IST ; 06:00 UTC = 11:30 IST ; 12:00 UTC = 17:30 IST ; 18:00 UTC = 23:30 IST
    text, scene = greeting.greeting(dt.datetime(2026, 1, 1, utc_hour, tzinfo=dt.timezone.utc))
    assert word in text and (scene == "night") == (word == "Night")


@pytest.mark.parametrize("day,scene", [(3, "saturday"), (4, "sunday"), (5, "morning")])
def test_greeting_weekend_scenes(day, scene):
    # 2026-01-03 is a Saturday, 01-04 a Sunday, 01-05 a Monday; 06:00 UTC = 11:30 IST
    assert greeting.greeting(dt.datetime(2026, 1, day, 6, tzinfo=dt.timezone.utc))[1] == scene
    assert greeting.greeting(dt.datetime(2026, 1, day, 12, tzinfo=dt.timezone.utc))[1] == (scene if scene != "morning" else "evening")


@pytest.mark.parametrize("ist_hour,part", [(0, "midnight"), (4, "midnight"), (5, "sunrise"), (7, "day"), (11, "noon"), (14, "afternoon"), (17, "evening"), (20, "night"), (23, "midnight")])
def test_theme_follows_the_clock_in_kolkata(ist_hour, part):
    assert daypart.at(dt.datetime(2026, 1, 1, ist_hour, 1, tzinfo=daypart.IST)) == part


def _contrast(a, b):
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


@pytest.mark.parametrize("part", daypart.PARTS)
def test_every_theme_is_complete(part, monkeypatch):
    monkeypatch.setenv("DAYPART", part)
    from poster.common import screen
    c = screen("dark")
    glow = mix(mix(c["face"], c["indigo"], .3), c["indigo"], .55)          # the lightest spot of a panel
    assert _contrast(c["face"], c["muted"]) > 4.5 and _contrast(glow, "#FFFFFF") > 4.5
    _ok(panels.intro("dark"))
    for name in ("hero", "rooftop", "world", "arcade", "footer", "default", "contact-email", "contact-linkedin", "contact-github"):
        assert (ROOT / "assets" / "films" / f"{name}-{part}.webp").exists(), f"{name}-{part}"


def test_stamp_is_ist():
    assert greeting.stamp(dt.datetime(2026, 1, 1, 0, 0, tzinfo=dt.timezone.utc)) == "updated 2026-01-01 05:30 IST"


@pytest.mark.parametrize("name", ["greeting", "stats", "3d-chart", "featured"])
def test_workflows_are_valid_yaml_and_publish(name):
    yaml = pytest.importorskip("yaml")
    flow = yaml.safe_load((ROOT / ".github" / "workflows" / f"{name}.yml").read_text(encoding="utf-8"))
    steps = next(iter(flow["jobs"].values()))["steps"]
    assert "publish.sh" in steps[-1]["run"] and "refresh.py" in steps[-1]["run"]
