#!/usr/bin/env python3
"""Draw the profile pictures that only change by hand: the tech map and the project icons.

Run it after editing the text or sprites below: python3 scripts/draw_static.py
"""

from __future__ import annotations

import math
from html import escape
from pathlib import Path

from town import document, pixels, rect, text, themes

FILES = Path(__file__).resolve().parent.parent / "files"

BEETLE = "..#...#.. ...#.#... ..#####.. .#.###.#. #.#####.# .#######. #.#####.# ..#####.. .#.....#."
ROBOT = "...#... .#####. #o###o# ####### .#ooo#. ..###.. #######"
PALM = "##...## .##.##. ..###.. .##t##. ##.t.## ...t... ..tt..."
BOAT = "....#.... ....##... ....###.. ....####. ....t.... ooooooooo .ooooooo."
FISH = "#..###. ##.#### ####### ##.#### #..###."

# name, centre, size, lines under the name
ISLANDS = (
    ("Data engineering", 168, 112, 146, 88, ("PostgreSQL, Parquet, pandas", "Celery and Redis")),
    ("Agent engineering", 712, 112, 146, 88, ("QualityLab: 6-step Agno pipeline", "Claude Code, Codex, OpenCode")),
    ("Full-stack", 158, 318, 138, 84, ("Angular 21, Vue 3, Symfony", "Django, Tailwind, Chart.js")),
    ("Quant research", 722, 318, 138, 84, ("Sift: 17 ideas tested, 0 passed", "Real money traded: $0")),
    ("MacBook Air M1", 296, 508, 138, 80, ("8 GB, 7-core GPU, 256 GB", "No fan. Still shipping.")),
    ("CS at ISET Rades", 610, 508, 124, 78, ("Oracle SQL", "Cisco Python")),
)
HARBOUR = (440, 268)


def coast(cx: float, cy: float, rx: float, ry: float, seed: float) -> str:
    """A closed, smooth, slightly wobbly outline."""
    points = []
    for i in range(14):
        a = math.tau * i / 14
        wobble = 1 + 0.05 * math.sin(3 * a + seed) + 0.035 * math.sin(5 * a + 2 * seed)
        # A squarish oval leaves more room for text than an ellipse.
        c, s = math.cos(a), math.sin(a)
        points.append((cx + rx * wobble * math.copysign(abs(c) ** 0.75, c), cy + ry * wobble * math.copysign(abs(s) ** 0.75, s)))
    middle = [((x1 + x2) / 2, (y1 + y2) / 2) for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1])]
    start = middle[-1]
    return f"M{start[0]:.0f} {start[1]:.0f}" + "".join(
        f"Q{px:.0f} {py:.0f} {mx:.0f} {my:.0f}" for (px, py), (mx, my) in zip(points, middle)
    ) + "z"


def island(cx: float, cy: float, rx: float, ry: float, seed: float) -> str:
    return (
        f'<path d="{coast(cx, cy, rx, ry, seed)}" fill="var(--sand)"/>'
        f'<path d="{coast(cx, cy - 2, rx - 11, ry - 11, seed)}" fill="var(--grass)"/>'
    )


def tank(x: float, y: float, w: float, h: float, colour: str) -> str:
    return (
        f'<path d="M{x} {y}v{h}a{w / 2} 7 0 0 0 {w} 0v-{h}z" fill="var(--{colour})"/>'
        f'<ellipse cx="{x + w / 2}" cy="{y}" rx="{w / 2}" ry="7" fill="var(--glass)"/>'
        f'<path d="M{x} {y + h / 2}a{w / 2} 7 0 0 0 {w} 0" fill="none" stroke="var(--grass)" stroke-width="2.5"/>'
    )


def house(x: float, y: float, w: float, colour: str) -> str:
    return (
        rect(x, y, w, 26, "plaster") + f'<path d="M{x - 5} {y + 1}L{x + w / 2} {y - 17}L{x + w + 5} {y + 1}z" fill="var(--{colour})"/>'
        + rect(x + 5, y + 7, 7, 7, "yellow") + rect(x + w - 13, y + 10, 8, 16, "roof")
    )


def buildings() -> str:
    """What stands on each island, above its name. Ground level is 14px above the island's centre."""
    out = []
    # Data: storage tanks and a bug that got in.
    out += [tank(104, 58, 34, 34, "blue"), tank(144, 48, 34, 44, "blue"), tank(184, 62, 34, 30, "blue")]
    out.append(pixels(BEETLE, 226, 76, 22, {"#": "orange"}))
    # Agents: three robots, one per tool.
    for x, colour in ((650, "orange"), (694, "blue"), (738, "purple")):
        out.append(pixels(ROBOT, x, 62, 36, {"#": colour, "o": "window"}))
    # Full-stack: a small street.
    out += [house(96, 278, 34, "red"), house(142, 278, 34, "green"), house(188, 278, 34, "purple")]
    # Quant: ideas go into the sieve, none comes out.
    out.append(rect(672, 264, 46, 7, "orange", 2) + '<path d="M675 271h40l-14 17v14h-12v-14z" fill="var(--orange)"/>')
    out += [rect(678 + k * 12, 252 - k % 2 * 6, 6, 6, colour) for k, colour in enumerate(("blue", "purple", "green"))]
    out += [rect(738 + k * 14, 302 - h, 10, h, "roof") for k, h in enumerate((14, 25, 18, 32))]
    out.append('<path d="M736 280l14-12 14 8 18-20" fill="none" stroke="var(--red)" stroke-width="3"/>')
    # Hardware: the chip is the island's power station.
    pins = "".join(f"M{272 + k * 12} 446v-6M{272 + k * 12} 490v6M268 {452 + k * 11}h-6M324 {452 + k * 11}h6" for k in range(4))
    out.append(f'<path d="{pins}" stroke="var(--roof)" stroke-width="4"/>' + rect(268, 446, 56, 44, "ink", 5) + rect(276, 453, 40, 30, "orange", 3))
    out.append(text(296, 473, "M1", "on", "middle", 15))
    # School.
    out.append(rect(566, 466, 88, 28, "plaster") + '<path d="M560 467L610 444L660 467z" fill="var(--red)"/>')
    out += [rect(x, 474, 9, 9, "yellow") for x in (574, 589, 622, 637)] + [rect(605, 476, 11, 18, "roof")]
    return "".join(out)


def tech_map(theme: str) -> str:
    hx, hy = HARBOUR
    out = []
    for x, y in ((348, 60), (520, 84), (376, 172), (548, 176), (330, 392), (556, 398), (440, 440), (446, 560), (108, 456), (786, 470), (60, 560), (840, 214), (24, 214)):
        out.append(f'<path d="M{x - 14} {y}q7-7 14 0t14 0" fill="none" stroke="var(--wave)" stroke-width="3" stroke-linecap="round"/>')
    for _, cx, cy, *_ in ISLANDS:
        bend = (cx + hx) / 2
        out.append(
            f'<path d="M{hx} {hy}Q{bend:g} {hy if abs(cy - hy) > 60 else cy} {cx} {cy}" fill="none" '
            'stroke="var(--ink)" stroke-width="2.5" stroke-dasharray="2 8" stroke-linecap="round" opacity=".7"/>'
        )
    for seed, (_, cx, cy, rx, ry, _) in enumerate(ISLANDS):
        out.append(island(cx, cy, rx, ry, seed * 1.7))
    out.append(buildings())
    for name, cx, cy, _, _, lines in ISLANDS:
        low = 2 if cy > 450 else 0
        out.append(text(cx, cy + 16 + low, name, "b", "middle", 17))
        out += [text(cx, cy + 35 + low + k * 17, line, "", "middle", 13) for k, line in enumerate(lines)]

    # The harbour: a lighthouse with your mark.
    out.append(island(hx, hy + 4, 78, 62, 0.8))
    if theme == "dark":
        out.append(f'<path class="beam" d="M{hx + 4} {hy - 68}L{hx + 120} {hy - 112}v52z" fill="var(--yellow)" opacity=".22"/>')
    out.append(f'<path d="M{hx - 15} {hy + 14}l5-72h20l5 72z" fill="var(--plaster)"/>')
    out.append(f'<path d="M{hx - 13.6:g} {hy - 6}h27.2l1 15h-29.4zM{hx - 11.4:g} {hy - 38}h22.8l1 15h-24.8z" fill="var(--red)"/>')
    out.append(rect(hx - 9, hy - 76, 18, 18, "yellow", 2) + f'<path d="M{hx - 14} {hy - 75}L{hx} {hy - 90}L{hx + 14} {hy - 75}z" fill="var(--roof)"/>')
    out.append(pixels(PALM, hx + 28, hy - 22, 26, {"#": "leaf", "t": "trunk"}))
    out.append(text(hx, hy + 34, "malek@m1", "b", "middle", 15))
    # Ferries with a bug aboard, and some fish.
    for x, y, colour in ((330, 196, "orange"), (420, 384, "green")):
        out.append(f'<g class="float">{pixels(BOAT, x, y, 40, {"#": "plaster", "t": "trunk", "o": "trunk"})}{pixels(BEETLE, x + 3, y + 8, 14, {"#": colour})}</g>')
    out.append(pixels(FISH, 434, 474, 20, {"#": "orange"}) + pixels(FISH, 462, 492, 15, {"#": "blue"}))
    title = "Island map of what I work with. " + ". ".join(f"{name}: {'; '.join(line.rstrip('.') for line in lines)}" for name, *_, lines in ISLANDS)
    style = ".float{animation:float 3.4s ease-in-out infinite alternate}@keyframes float{to{transform:translateY(-3px)}}"
    return document(600, title, "\n".join(out), theme, style=style, ground="sea")


# Each icon is a train window: a coloured frame around a 12x12 picture.
ICONS = {
    # A sieve holding ideas back.
    "sift": ("Sift", "#d06a41", "..b..p...g.. ....g..b.... ############ #oooooooooo# .#o#o#o#o##. ..########.. ...######... ....####.... .....##..... .....##..... ............ ............",
             {"#": "#d06a41", "o": "#f2cdb9", "b": "#4382c9", "p": "#7f4aa3", "g": "#788c5d"}),
    # A bug under study in a flask.
    "qualitylab": ("QualityLab API", "#4382c9", "...######... ....#..#.... ....#..#.... ....#..#.... ...#....#... ..#.o..o.#.. ..#..oo..#.. .#.oooooo.#. .#bboooobb#. #bboboobobb# #bbbbbbbbbb# .##########.",
                   {"#": "#141413", "b": "#9cc3ea", "o": "#d06a41"}),
    # The same bug, on a screen.
    "qualitylab-ui": ("QualityLab UI", "#4382c9", "############ #bbbbbbbbbb# #bbobbbbobb# #bbbobbobbb# #bbboooobbb# #bboooooobb# #bobooooobo# #bbooooobbb# ############ .....##..... ...######... ............",
                      {"#": "#141413", "b": "#cfe2f5", "o": "#d06a41"}),
    # A ringed planet.
    "hubble": ("HubbleMind", "#788c5d", "..........y. ...####..... ..######..oo .########oo. .######oo#.. .####oo###.. .##oo#####.. .oo#######.. oo.######... o...####.... .y.......... ............",
               {"#": "#788c5d", "o": "#e3b341", "y": "#4382c9"}),
    # A shop with a striped awning.
    "techstore": ("TechStore", "#7f4aa3", "............ .##########. #oo##oo##oo# #oo##oo##oo# .oo..oo..oo. .t........t. .t.bbb.tt.t. .t.bbb.tt.t. .t.bbb.tt.t. .t.....tt.t. .tttttttttt. ............",
                  {"#": "#7f4aa3", "o": "#cdb3e0", "t": "#141413", "b": "#e3b341"}),
    # A bug that graduated.
    "training": ("Training Platform", "#b8413f", "......##.... ....######.. ..########## ....######.y ....o##o...y ...oooooo..y ..o.oooo.o.. ...oooooo... ..o.oooo.o.. ....oooo.... ...o....o... ............",
                 {"#": "#141413", "o": "#b8413f", "y": "#e3b341"}),
}


def icon(name: str, frame: str, rows: str, colours: dict[str, str]) -> str:
    """32x32, with its own background, so one file suits both themes."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" role="img" aria-label="{escape(name)}">'
        f'<title>{escape(name)}</title><rect width="32" height="32" rx="7" fill="{frame}"/>'
        f'<rect x="3" y="3" width="26" height="26" rx="4" fill="#fffdf7"/>{pixels(rows, 4, 4, 24, colours)}</svg>\n'
    )


def draw() -> dict[str, str]:
    return {**themes("tech-map", tech_map), **{f"icon-{key}.svg": icon(*spec) for key, spec in ICONS.items()}}


if __name__ == "__main__":
    for file, svg in draw().items():
        (FILES / file).write_text(svg)
        print(file)
