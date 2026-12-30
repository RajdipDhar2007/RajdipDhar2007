"""Moving pictures taken from live pages: Bug Hunter being played, for the screen in the arcade scene, the galaxy of Project World,
and the periodic table being explored, for the laptop in its film.

    python scripts/render/capture.py [game world table]     # world needs the lettering first: py -3.13 scripts/render/parts.py world

Frames go to preview/render/. The app screenshots in assets/source/shots come from the projects' own repositories.
"""
from __future__ import annotations
import base64
import functools
import http.server
import io
import math
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from snap import launch  # noqa: E402

OUT = ROOT / "preview" / "render"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    """The pages over http: a canvas that shows files opened from disk may not be read back."""
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "docs")))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}/"


def world(n=72, only=None):
    """The galaxy, frame by frame: planets turn, moons circle and the camera sways, so that the end meets the beginning."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    d = OUT / "world"
    d.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = launch(p)
        pg = b.new_page(viewport={"width": 1280, "height": 540}, device_scale_factor=2)
        pg.goto(serve() + "explore.html")
        pg.wait_for_function("__world.ready", timeout=60000)
        for i in only or range(n):
            q = 2 * math.pi * i / n
            raw = pg.evaluate("""([time, view, turn]) => { __world.still(time, view, turn); return document.getElementById('c').toDataURL('image/png'); }""",
                              [34 + 7 * math.sin(q), {"yaw": .62 + .10 * math.sin(q), "pitch": .30 + .025 * math.cos(q), "dist": 40, "x": 0, "y": 0, "z": 0, "f": 3.0, "off": [.36, .02]}, i / n])
            im = Image.open(io.BytesIO(base64.b64decode(raw.split(",")[1]))).convert("RGBA").resize((1280, 540), Image.LANCZOS)
            dim = Image.linear_gradient("L").rotate(-90).resize((560, 540)).point(lambda v: round(v * .72))          # quieter stars behind the words
            im.paste((4, 4, 7), (0, 0, 560, 540), dim)
            words = OUT / "world-text" / f"{i:03d}.png"
            if words.exists():
                im.alpha_composite(Image.open(words).convert("RGBA"))
            im.convert("RGB").save(d / f"{i:03d}.png")
        b.close()


def game(n=60):
    """Let a simple pilot fly through the third wave, where every kind of bug appears, and keep `n` frames once its title is gone."""
    from playwright.sync_api import sync_playwright
    d = OUT / "game"
    d.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = launch(p)
        pg = b.new_page(viewport={"width": 540, "height": 776})
        pg.goto(serve() + "index.html")
        pg.wait_for_function("__bh.ready", timeout=60000)
        pg.keyboard.press("Enter")
        pg.evaluate("__bh.god(); __bh.setWave(3)")
        pg.keyboard.down("Space")
        skip = 48
        for i in range(skip + n):
            key = "ArrowLeft" if (i // 7) % 2 else "ArrowRight"
            pg.keyboard.down(key)
            pg.wait_for_timeout(70)
            pg.keyboard.up(key)
            if i >= skip:
                raw = pg.evaluate("document.getElementById('c').toDataURL('image/png')")
                (d / f"{i - skip:03d}.png").write_bytes(base64.b64decode(raw.split(",")[1]))
        b.close()


# moment of the loop -> what happens in the app: from the wall into gold, down to its nucleus, across to bismuth and back
TOUR = ((.10, "location.hash = '#element/79'"), (.27, "PT.ui.level(1)"), (.40, "PT.ui.level(2)"), (.53, "PT.ui.level(3)"), (.66, "location.hash = '#element/83'"), (.84, "location.hash = '#'"))


def table(n=80, url="https://rajdipdhar2007.github.io/Periodic-Table/periodic-table.html"):
    """A tour of the periodic table on a clock that only moves between pictures, so every frame is drawn in full."""
    from playwright.sync_api import sync_playwright
    d = OUT / "table"
    d.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.add_init_script("""localStorage.setItem('pt3d-settings', '{"quality":"ultra","sound":false,"motion":true}');
            const seen = {}; for (let i = 1; i < 119; i++) seen[i] = 31;
            localStorage.setItem('pt3d-game', JSON.stringify({ xp: 900, seen, days: [], badges: { first: 1, ten: 1, half: 1, all: 1, noble: 1, fam: 1, melt: 1, dive: 1, master: 1 }, best: {}, lessons: {}, stats: {}, q: null }));""")
        pg.goto(url)
        pg.wait_for_function("window.ready", timeout=60000)
        pg.wait_for_timeout(3500)
        pg.clock.install()
        pg.clock.pause_at(pg.evaluate("Date.now()") / 1000 + 3)
        for _ in range(180):                                       # let the lights of the wall come on
            pg.clock.run_for(17)
        steps = {round(at * n): js for at, js in TOUR}
        for i in range(n):
            if i in steps:
                pg.evaluate(steps[i])
            for _ in range(7):
                pg.clock.run_for(17)
            pg.screenshot(path=str(d / f"{i:03d}.png"))
        b.close()


if __name__ == "__main__":
    for job in sys.argv[1:] or ("game", "world"):
        {"game": game, "world": world, "table": table}[job]()
