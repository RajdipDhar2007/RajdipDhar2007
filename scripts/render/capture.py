"""Real pictures for the screens in the 3D scenes: Bug Hunter being played.

    python scripts/render/capture.py

Frames go to preview/render/. The app screenshots in assets/source/shots come from the projects' own repositories.
"""
from __future__ import annotations
import base64
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from snap import launch  # noqa: E402

OUT = ROOT / "preview" / "render"


def game(n=60):
    """Let a simple pilot fly through the third wave, where every kind of bug appears, and keep `n` frames once its title is gone."""
    from playwright.sync_api import sync_playwright
    d = OUT / "game"
    d.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = launch(p)
        pg = b.new_page(viewport={"width": 540, "height": 776})
        pg.goto((ROOT / "docs/index.html").as_uri())
        pg.wait_for_timeout(500)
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


if __name__ == "__main__":
    game()
