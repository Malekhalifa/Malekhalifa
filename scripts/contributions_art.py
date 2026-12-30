"""Draw the open-source section of the profile README as an SVG.

Each repo is a train. Merged pull requests ride in the windows, open ones wait
on the platform. A train never outgrows the picture: older work turns into a
number, and only the MAX_REPOS repos with the most merges are drawn.
Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape

MAX_REPOS = 6
CAR = 5  # windows per carriage
FULL_CARS = 3  # carriages before older work moves into the "+N" one
WAITING = 3  # bugs drawn on a platform

# Each kind of change: colour, label in the key, 9x9 sprite ("#" is drawn).
KINDS = {
    "parse": ("orange", "valid code rejected",
              "..#...#.. ...#.#... ..#####.. .#.###.#. #.#####.# .#######. #.#####.# ..#####.. .#.....#."),
    "wrong": ("blue", "fix that broke code",
              "..#...#.. ...#.#... ###.#.### #.#####.# ######### .###.###. ..##.##.. .###.###. .##...##."),
    "ignored": ("green", "silently ignored",
                "......... .#.#..... ..#...... .###..... #.###.##. ######### ######### .##.##.## ........."),
    "feature": ("purple", "new feature",
                "...###... .#.###.#. .#######. ###...### ###...### ###...### .#######. .#.###.#. ...###..."),
    "crash": ("red", "crash",
              "#..#.#..# .#.#.#.#. ..#####.. ###.#.### ..#####.. #.#####.# .#.###.#. #..#.#..# ........."),
    "slow": ("yellow", "too slow",
             "......... ..####... .#....#.# .#.##.#.# .#.#..### .#.####.# ..####### ######### ........."),
}
UNKNOWN = ("muted", "", KINDS["parse"][2])
TRAIN_COLOURS = ("orange", "blue", "purple", "green", "yellow", "red")

PALETTES = {
    "light": "--paper:#f3f0e6;--ink:#141413;--muted:#66645c;--orange:#d06a41;--blue:#4382c9;--purple:#7f4aa3;--green:#788c5d;"
    "--yellow:#e3b341;--red:#b8413f;--on:#fff;--glass:#bcd6f0;--window:#fffdf7;--platform:#b9b4a3",
    "dark": "--paper:#1b1b19;--ink:#faf9f5;--muted:#a5a399;--orange:#db7448;--blue:#5b95d6;--purple:#a874cc;--green:#93a878;"
    "--yellow:#e3b341;--red:#dd6c68;--on:#141413;--glass:#33506f;--window:#141413;--platform:#57544a",
}
STYLE = """
text{fill:var(--ink)}.m{fill:var(--muted)}.on{fill:var(--on);font-weight:600}.on-yellow{fill:#141413;font-weight:600}
.hop{animation:hop 2.4s ease-in-out infinite}.h1{animation-delay:.3s}.h2{animation-delay:.6s}
@keyframes hop{0%,80%,100%{transform:translateY(0)}90%{transform:translateY(-1px)}}
@media (prefers-reduced-motion:reduce){.hop{animation:none}}
"""


@dataclass
class Repo:
    name: str
    colour: str = "orange"
    merged: list[tuple[int, str]] = field(default_factory=list)  # (number, kind), oldest first
    waiting: list[tuple[int, str]] = field(default_factory=list)


def repos_from(prs: list[dict], config: dict) -> list[Repo]:
    """Group listed pull requests by repo, most merges first."""
    grouped: dict[str, Repo] = {}
    for pr in sorted(prs, key=lambda pr: pr["createdAt"]):
        full = pr["repository"]["nameWithOwner"]
        if full not in grouped:
            project = config["projects"].get(full, {})
            colour = project.get("colour", TRAIN_COLOURS[len(grouped) % len(TRAIN_COLOURS)])
            grouped[full] = Repo(project.get("name", pr["repository"]["name"]), colour)
        kind = config["pull_requests"].get(f"{full}#{pr['number']}", {}).get("kind", "")
        if pr["state"] == "merged":
            grouped[full].merged.append((pr["closedAt"], pr["number"], kind))
        else:
            grouped[full].waiting.append((pr["number"], kind))
    first_seen = list(grouped.values())
    chosen = [grouped[full] for full in grouped if "colour" in config["projects"].get(full, {})]
    for repo in first_seen:
        repo.merged = [(number, kind) for _, number, kind in sorted(repo.merged)]
    # Stable sort: repos with as many merges stay in the order they started.
    ranked = sorted(first_seen, key=lambda repo: (-len(repo.merged), -len(repo.waiting)))
    # A repo keeps its colour over time, unless two drawn repos would share one.
    # Colours chosen in the config go first.
    used: set[str] = set()
    drawn = {id(repo) for repo in ranked[:MAX_REPOS]}
    for repo in sorted((r for r in first_seen if id(r) in drawn), key=lambda r: not any(r is c for c in chosen)):
        if repo.colour in used:
            repo.colour = next(c for c in TRAIN_COLOURS if c not in used)
        used.add(repo.colour)
    return ranked


def text(x: float, y: float, value: object, css: str = "", anchor: str = "start", size: int = 14) -> str:
    return f'<text x="{x}" y="{y}" class="{css}" text-anchor="{anchor}" font-size="{size}">{escape(str(value))}</text>'


def label(repo: Repo, x: float, y: float) -> str:
    """The repo name, shortened and shrunk to fit a 100px plate."""
    name = repo.name if len(repo.name) <= 16 else repo.name[:15] + "…"
    size = 14 if len(name) <= 11 else 11
    return text(x, y, name, on(repo), "middle", size)


def on(repo: Repo) -> str:
    return "on-yellow" if repo.colour == "yellow" else "on"


def sprite(kind: str, x: float, y: float, size: float, css: str = "") -> str:
    colour, _, rows = KINDS.get(kind, UNKNOWN)
    path = "".join(f"M{i} {j}h1v1h-1z" for j, row in enumerate(rows.split()) for i, c in enumerate(row) if c == "#")
    shape = f'<path d="{path}" fill="var(--{colour})" shape-rendering="crispEdges"/>'
    if css:
        shape = f'<g class="{css}">{shape}</g>'
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 9 9" overflow="visible">{shape}</svg>'


def document(height: int, title: str, body: str, theme: str) -> str:
    title = escape(title)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" viewBox="0 0 880 {height}" '
        f'role="img" aria-label="{title}">\n<title>{title}</title>\n'
        f'<style>svg{{{PALETTES[theme]};font-family:Poppins,Arial,"Helvetica Neue",sans-serif}}{STYLE}</style>\n'
        f'<rect width="880" height="{height}" rx="10" fill="var(--paper)"/>\n{body}\n</svg>\n'
    )


def counts(repo: Repo) -> str:
    parts = [f"{len(repo.merged)} merged"] if repo.merged else []
    parts += [f"{len(repo.waiting)} in review"] if repo.waiting else []
    return f"{repo.name}: {', '.join(parts)}"


def summary(repos: list[Repo]) -> str:
    return "; ".join(counts(repo) for repo in repos[:MAX_REPOS]) + (f"; {rest(repos)}" if rest(repos) else "")


def rest(repos: list[Repo]) -> str:
    extra = len(repos) - MAX_REPOS
    return f"and {extra} more {'repo' if extra == 1 else 'repos'}" if extra > 0 else ""


def express(repos: list[Repo], theme: str = "light") -> str:
    front, out = 640, []
    for i, repo in enumerate(repos[:MAX_REPOS]):
        y, fill = 26 + i * 82, f'fill="var(--{repo.colour})"'
        out.append(
            f'<path d="M24 {y + 57}H{front}" stroke="var(--muted)" stroke-width="2.5"/>'
            f'<path d="M24 {y + 61}H{front}" stroke="var(--muted)" stroke-width="4" stroke-dasharray="3 9" opacity=".6"/>'
            f'<path d="M{front - 138} {y + 8}q0-6 6-6h92q28 4 38 34v10q0 6-6 6h-124q-6 0-6-6z" {fill}/>'
            f'<path d="M{front - 36} {y + 10}q18 6 26 24h-26z" fill="var(--glass)"/>' + label(repo, front - 88, y + 34)
        )
        wheels = [front - 116, front - 40]
        shown = repo.merged
        if len(shown) > CAR * FULL_CARS:
            shown = shown[-CAR * (FULL_CARS - 1):]
        hidden = len(repo.merged) - len(shown)
        x = front - 138

        def carriage(width: int) -> str:
            wheels.extend((x + 20, x + width - 20))
            return (
                f'<path d="M{x + width - 2} {y + 44}h10" stroke="var(--ink)" stroke-width="4"/>'
                f'<rect x="{x}" y="{y + 2}" width="{width}" height="50" rx="6" {fill}/>'
            )

        # The newest carriage is next to the engine, and fills up first.
        for end in range(len(shown), 0, -CAR):
            x -= 146
            out.append(carriage(140))
            for j, (_, kind) in enumerate(shown[max(0, end - CAR):end]):
                out.append(f'<rect x="{x + 7 + j * 26}" y="{y + 11}" width="22" height="24" rx="3" fill="var(--window)"/>')
                out.append(sprite(kind, x + 9 + j * 26, y + 14, 18))
        if hidden:
            x -= 84
            out.append(carriage(78) + text(x + 39, y + 34, f"+{hidden}", on(repo), "middle", 17))
        out += [f'<circle cx="{wheel}" cy="{y + 53}" r="6" fill="var(--ink)"/>' for wheel in wheels]
        out.append(f'<rect x="664" y="{y + 52}" width="196" height="9" rx="2" fill="var(--platform)"/>')
        for j, (_, kind) in enumerate(repo.waiting[-WAITING:]):
            out.append(sprite(kind, 672 + j * 34, y + 26, 26, f"hop h{j}"))
        note = f"{len(repo.waiting)} waiting" if repo.waiting else "all aboard"
        out.append(text(856, y + 44, note, "m", "end", 13))

    y = 26 + min(len(repos), MAX_REPOS) * 82
    if rest(repos):
        out.append(text(24, y + 10, rest(repos), "m"))
        y += 24
    # A key for the kinds in the picture.
    present = {kind for repo in repos[:MAX_REPOS] for _, kind in repo.merged + repo.waiting}
    x = 24
    for kind, (_, name, _) in KINDS.items():
        if kind in present:
            out.append(sprite(kind, x, y, 14) + text(x + 21, y + 12, name, "m", "start", 13))
            x += 21 + len(name) * 7 + 18
    return document(y + 30, f"Bug trains, one per repo. {summary(repos)}", "\n".join(out), theme)


def draw(prs: list[dict], config: dict) -> dict[str, str]:
    """The picture for each GitHub theme, by file name."""
    repos = repos_from(prs, config)
    return {"contributions-express.svg": express(repos), "contributions-express-dark.svg": express(repos, "dark")}
