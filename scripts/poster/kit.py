"""Puts live pictures together from the ray-traced parts in assets/kit (made by scripts/render/kit.py).

An SVG shown on GitHub cannot load other files, so every part it uses is embedded once and placed as often as needed:

    k = Kit()
    body = k.put("panel-card", 0, 0, 420, 228) + k.lettering("HELLO", 24, 24, 30)[0]
    svg = doc(420, 228, body, k.css, k.defs())
"""
from __future__ import annotations
import base64
import json
from functools import lru_cache

from .common import OUT, typo as typo_

DIR = OUT / "kit"
FACE = "Poppins-ExtraBold"
CAP = .705                                                    # height of a capital in that face, as a share of the type size
TRACK = .05                                                   # air between solid letters, in heights of a capital


@lru_cache(None)
def _load(name: str) -> tuple[str, int, int]:
    from struct import unpack
    raw = (DIR / f"{name}.webp").read_bytes()
    kind = raw[12:16]                                         # size from the header: the workflows have no Pillow
    if kind == b"VP8X":
        w, h = 1 + int.from_bytes(raw[24:27], "little"), 1 + int.from_bytes(raw[27:30], "little")
    elif kind == b"VP8 ":
        w, h = (v & 0x3FFF for v in unpack("<HH", raw[26:30]))
    else:
        bits = int.from_bytes(raw[21:25], "little")
        w, h = 1 + (bits & 0x3FFF), 1 + (bits >> 14 & 0x3FFF)
    return "data:image/webp;base64," + base64.b64encode(raw).decode(), w, h


@lru_cache(None)
def spots(name: str) -> dict:
    """Where things stand in a part, as measured by the renderer."""
    return json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))


def letters_width(text: str, h: float) -> float:
    f = typo_.font(FACE)
    return sum(f.advance(ch, h / CAP) + TRACK * h for ch in text.upper()) - TRACK * h


class Kit:
    CSS = ("@keyframes drp{0%{transform:translateY(-130%);opacity:0}45%{transform:translateY(0);opacity:1}62%{transform:translateY(-16%)}78%{transform:translateY(0)}88%{transform:translateY(-4%)}100%{transform:translateY(0)}}"
           ".drp{transform-box:fill-box;animation:drp 1.1s cubic-bezier(.4,.1,.5,1) both}"
           "@keyframes hop{0%,78%,100%{transform:translateY(0) rotate(0)}84%{transform:translateY(-14%) rotate(-5deg)}90%{transform:translateY(2%) rotate(3deg)}95%{transform:translateY(-3%)}}"
           ".hop{transform-box:fill-box;transform-origin:50% 100%;animation:hop 7s ease-in-out infinite}"
           "@keyframes shn{0%,35%{transform:translateX(0)}80%,100%{transform:translateX(var(--go))}}.shn{animation:shn 7s ease-in-out infinite}")

    def __init__(self):
        self.used: dict[str, str] = {}
        self.css = self.CSS
        self.clips = 0

    def put(self, name: str, x: float, y: float, w: float, h: float, extra: str = "") -> str:
        uri, pw, ph = _load(name)
        self.used.setdefault(name, f'<image id="k-{name}" width="{pw}" height="{ph}" preserveAspectRatio="none" href="{uri}"/>')
        return f'<use href="#k-{name}" transform="translate({x:.2f} {y:.2f}) scale({w / pw:.5f} {h / ph:.5f})" {extra}/>'

    def defs(self) -> str:
        return "".join(self.used.values())

    def panel(self, name: str, w: float, h: float, r: float = 20) -> str:
        """A plate that fills w x h, with light gliding over its polish."""
        return self.put(name, 0, 0, w, h) + self.sheen(6, 6, w - 12, h - 12, r - 6)

    def sheen(self, x: float, y: float, w: float, h: float, r: float, o: float = .16, delay: float = 0) -> str:
        self.clips += 1
        i, band = f"kc{self.clips}", max(40, min(150, h * .5))
        return (f'<clipPath id="{i}"><rect x="{x}" y="{y}" width="{w:.1f}" height="{h:.1f}" rx="{r}"/></clipPath><g clip-path="url(#{i})"><g class="shn" style="--go:{w + 3 * band + h:.0f}px;animation-delay:-{delay}s">'
                f'<rect x="{x - 2 * band:.0f}" y="{y}" width="{band:.0f}" height="{h:.0f}" fill="url(#shine)" opacity="{o}" transform="skewX(-16)"/></g></g>')

    def film(self, name: str, frames: int, x: float, y: float, w: float, h: float, secs: float = 1.6, delay: float = 0) -> str:
        """A strip of frames played by sliding it behind a window, one frame at a time."""
        self.clips += 1
        i = f"kf{self.clips}"
        self.css += f"@keyframes {i}{{to{{transform:translateX(-{w * frames:.2f}px)}}}}.{i}{{animation:{i} {secs}s steps({frames}) -{delay}s infinite}}"
        return f'<clipPath id="{i}c"><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"/></clipPath><g clip-path="url(#{i}c)"><g class="{i}">{self.put(name, x, y, w * frames, h)}</g></g>'

    def lettering(self, text: str, x: float, y: float, h: float, tones: str = "swg", t0: float = 0, room: float = 0) -> tuple[str, float]:
        """Lacquered solid letters, `h` high with their top at y: (svg, width). They drop into place, then hop now and then.

        `room` is the widest they may be; they shrink towards the baseline to fit."""
        if room and letters_width(text, h) > room:
            small = h * room / letters_width(text, h)
            y, h = y + h - small, small
        f, spot, chars = typo_.font(FACE), spots("glyphs"), [ch for ch in text.upper() if ch != " "]
        out, cx, n = "", x, 0
        for ch in text.upper():
            if ch != " ":
                ch = ch if ch in spot else "-"
                ox, oy, w, gh = spot[ch]
                tone = tones[min(len(tones) - 1, n * len(tones) // len(chars))]
                out += (f'<g class="hop" style="animation-delay:{t0 + 1.2 + n * .09:.2f}s"><g class="drp" style="animation-delay:{t0 + n * .06:.2f}s">'
                        f'{self.put(f"g-{tone}-{ord(ch)}", cx + ox * h, y + h + oy * h, w * h, gh * h)}</g></g>')
                n += 1
            cx += f.advance(ch, h / CAP) + TRACK * h
        return out, cx - x - TRACK * h
