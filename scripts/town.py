"""Shared pieces of the profile's pixel town: colours for both GitHub themes, sprites, text.

Every drawing is made twice, once per theme, because the README picks between
the two files with <picture>. Standard library only.
"""

from __future__ import annotations

from html import escape

PALETTES = {
    "light": "--paper:#f3f0e6;--ink:#141413;--muted:#66645c;--orange:#d06a41;--blue:#4382c9;--purple:#7f4aa3;--green:#788c5d;"
    "--yellow:#e3b341;--red:#b8413f;--on:#fff;--glass:#bcd6f0;--window:#fffdf7;--plaster:#fffdf7;--platform:#b9b4a3;"
    "--wall:#d9d3c1;--roof:#8a857a;--off:#aaa593;--smoke:#dedacc;--grid:#dcd8ca;--sun:#e3b341;--star:none;"
    "--sea:#c5dcee;--wave:#94b9d8;--sand:#ecd9a8;--grass:#d3dcb9;--leaf:#788c5d;--trunk:#8a5a3c",
    "dark": "--paper:#1b1b19;--ink:#faf9f5;--muted:#a5a399;--orange:#db7448;--blue:#5b95d6;--purple:#a874cc;--green:#93a878;"
    "--yellow:#e3b341;--red:#dd6c68;--on:#141413;--glass:#33506f;--window:#141413;--plaster:#d3cebf;--platform:#57544a;"
    "--wall:#3a3833;--roof:#6b675d;--off:#1f1e1c;--smoke:#33312c;--grid:#2f2e2a;--sun:#e8e4d4;--star:#8d897c;"
    "--sea:#16232f;--wave:#2f4a62;--sand:#75663f;--grass:#2e3823;--leaf:#6f8554;--trunk:#7d5a42",
}
STYLE = (
    "text{fill:var(--ink)}.m{fill:var(--muted)}.b{font-weight:600}"
    ".on{fill:var(--on);font-weight:600}.on-yellow{fill:#141413;font-weight:600}"
)


def text(x: float, y: float, value: object, css: str = "", anchor: str = "start", size: float = 14) -> str:
    return f'<text x="{x:g}" y="{y:g}" class="{css}" text-anchor="{anchor}" font-size="{size:g}">{escape(str(value))}</text>'


def rect(x: float, y: float, w: float, h: float, colour: str, radius: float = 0, more: str = "") -> str:
    corner = f' rx="{radius:g}"' if radius else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{corner} fill="var(--{colour})"{more}/>'


def pixels(rows: str, x: float, y: float, size: float, colours: dict[str, str], css: str = "") -> str:
    """Draw a sprite. Each character is a square: "." is empty, the others map to a colour."""
    grid = rows.split()
    width = max(len(row) for row in grid)
    paths = []
    for char, colour in colours.items():
        d = "".join(f"M{i} {j}h1v1h-1z" for j, row in enumerate(grid) for i, c in enumerate(row) if c == char)
        if d:
            fill = colour if colour.startswith("#") else f"var(--{colour})"
            paths.append(f'<path d="{d}" fill="{fill}" shape-rendering="crispEdges"/>')
    shape = "".join(paths)
    if css:
        shape = f'<g class="{css}">{shape}</g>'
    height = size * len(grid) / width
    return (
        f'<svg x="{x:g}" y="{y:g}" width="{size:g}" height="{height:g}" viewBox="0 0 {width} {len(grid)}" '
        f'overflow="visible">{shape}</svg>'
    )


def document(height: int, title: str, body: str, theme: str, *, style: str = "", ground: str = "paper") -> str:
    title = escape(title)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" viewBox="0 0 880 {height}" '
        f'role="img" aria-label="{title}">\n<title>{title}</title>\n'
        f'<style>svg{{{PALETTES[theme]};font-family:Poppins,Arial,"Helvetica Neue",sans-serif}}{STYLE}{style}'
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>\n"
        f'<rect width="880" height="{height}" rx="10" fill="var(--{ground})"/>\n{body}\n</svg>\n'
    )


def themes(name: str, draw) -> dict[str, str]:
    """The light and dark file for one drawing, by file name."""
    return {f"{name}.svg": draw("light"), f"{name}-dark.svg": draw("dark")}
