"""Draw the last 30 days of token usage as two scenes for the profile README.

- token-card: a factory. A window is lit for every active day, and each silo is
  filled to one tool's share of the tokens.
- token-tokens: a city with one building per day. Its height is the day's
  tokens, its floors show the tools, and a day off is a park.
"""

from __future__ import annotations

from town import document, pixels, rect, text, themes

TOOLS = (("claude", "Claude Code", "orange"), ("codex", "Codex", "blue"), ("opencode", "OpenCode", "purple"))
COIN = "..####.. .#oooo#. #oo##oo# #oo##oo# #oo##oo# #oo##oo# .#oooo#. ..####.."
TREE = "..##.. .####. ###### ###### .####. ..tt.. ..tt.."
BUSH = "...... ...... ...... ..##.. .####. ###### ######"
FLAG = "#oooo #oooo #ooo. #.... #.... #...."
STYLE = (
    ".puff{animation:puff 5s ease-out infinite}.p1{animation-delay:1.6s}.p2{animation-delay:3.2s}"
    "@keyframes puff{0%{transform:translate(0,8px);opacity:0}25%{opacity:1}100%{transform:translate(16px,-10px);opacity:0}}"
    ".now{animation:now 2s steps(1) infinite}@keyframes now{70%{opacity:.35}}"
)


def day_name(day) -> str:
    return f"{day:%b} {day.day}"


def axis_label(value: float) -> str:
    """Exact, unlike the rounded totals: 1.25B must not read as 1.2B."""
    for limit, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= limit:
            return f"{value / limit:g}{suffix}"
    return f"{value:g}"


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}{'' if count == 1 else 's'}"


def factory(stats: dict, fmt: dict, theme: str) -> str:
    """`stats` comes from pixelplus._stats, `fmt` holds the number formatters."""
    total, floor = stats["total"], 232
    out = [
        text(30, 84, fmt["hero"](total), "b", size=62),
        text(32, 112, "tokens in the last 30 days", "m", size=15),
        pixels(COIN, 32, 134, 26, {"#": "yellow", "o": "yellow"}) + pixels(COIN, 32, 134, 26, {"#": "#8a6414"}),
        text(67, 154, fmt["cost"](stats["cost"]), "b", size=20),
        text(32, 186, "what the API would have cost", "m", size=13),
    ]
    if stats["peak_day"]:
        out.append(text(32, 216, f"Best day: {fmt['tokens'](stats['peak'])} on {day_name(stats['peak_day'])}", size=14))

    # The factory: 3 rows of 10 windows, oldest day top left.
    left, top = 306, 122
    for i, (cx, r) in enumerate(((352, 9), (366, 12), (384, 15))):
        out.append(f'<circle class="puff p{i}" cx="{cx}" cy="{46 - i * 7}" r="{r}" fill="var(--smoke)"/>')
    out += [rect(336, 58, 24, 66, "roof"), rect(332, 54, 32, 9, "red"), rect(376, 76, 20, 48, "roof"), rect(372, 72, 28, 8, "red")]
    out.append("".join(f'<path d="M{left + 100 + k * 46} {top}v-26l46 26z" fill="var(--roof)"/>' for k in range(4)))
    out.append(rect(left, top, 284, floor - top, "wall") + rect(left, top, 284, 7, "roof"))
    for i, value in enumerate(stats["tokens"]):
        x, y = left + 15 + (i % 10) * 26, top + 17 + (i // 10) * 27
        today = ' class="now"' if value and i == len(stats["tokens"]) - 1 and stats["partial"] else ""
        out.append(rect(x, y, 20, 19, "yellow" if value else "off", 2, today))
        out.append(f'<path d="M{x + 10} {y}v19M{x} {y + 9.5}h20" stroke="var(--wall)" stroke-width="2"/>')
    active = f"{stats['active']} of {len(stats['tokens'])} days with the lights on"
    out.append(text(left + 142, floor + 27, active, "b", "middle", 14))
    out.append(text(left + 142, floor + 46, f"{plural(stats['streak'], 'day')} in a row, {fmt['tokens'](stats['avg'])} per active day", "m", "middle", 13))

    # The silos: full would be every token.
    out.append(f'<path d="M590 {floor - 14}H846" stroke="var(--roof)" stroke-width="8"/>')
    shares = []
    for k, (source, name, colour) in enumerate(TOOLS):
        x, body_top, body = 626 + k * 82, 76, floor - 80
        value = stats["by_src"][source]
        share = value / total if total else 0
        shares.append(f"{name} {share:.0%}")
        out.append(f'<path d="M{x} {body_top + 4}q0-30 30-30t30 30z" fill="var(--roof)"/>')
        out.append(rect(x, body_top, 60, body, "wall"))
        filled = body * share
        out.append(rect(x, body_top + body - filled, 60, filled, colour))
        out.append("".join(f'<path d="M{x} {body_top + body * q / 4:g}h60" stroke="var(--paper)" stroke-width="2" opacity=".6"/>' for q in range(1, 4)))
        out.append(rect(x + 6, floor - 4, 8, 6, "roof") + rect(x + 46, floor - 4, 8, 6, "roof"))
        out.append(text(x + 30, 44, f"{share:.0%}", "b", "middle", 17))
        out.append(text(x + 30, floor + 27, name, "b", "middle", 13) + text(x + 30, floor + 46, fmt["tokens"](value), "m", "middle", 13))
    out.insert(0, rect(20, floor, 840, 7, "platform", 2))
    title = (
        f"Token factory, last 30 days: {fmt['hero'](total)} tokens, {fmt['cost'](stats['cost'])} API-equivalent, "
        f"{', '.join(shares)}, {active}, {stats['streak']}-day streak"
    )
    return document(296, title, "\n".join(out), theme, style=STYLE)


def city(stats: dict, ticks: list, fmt: dict, theme: str) -> str:
    rows, tokens = stats["rows"], stats["tokens"]
    left, right, base, top = 66, 856, 326, 92
    scale = (base - top) / ticks[-1] if ticks and ticks[-1] else 0
    step = (right - left) / len(rows)
    width = min(21, step - 5)
    out = ['<circle cx="812" cy="48" r="20" fill="var(--sun)"/>']
    if theme == "dark":
        out.append('<circle cx="803" cy="42" r="18" fill="var(--paper)"/>')
        out += [rect(x, y, 3, 3, "star") for x, y in ((420, 34), (486, 70), (560, 28), (660, 24), (700, 36), (746, 78), (352, 66), (850, 88))]
    else:
        out.append('<path d="M640 58q2-14 17-12 8-14 24-7 14-4 17 9 14 0 13 10z" fill="var(--window)"/>')
    out += [text(30, 40, "Token city", "b", size=20), text(30, 61, "One building per day, taller with more tokens", "m", size=14)]
    for tick in ticks:
        y = base - tick * scale
        if tick:
            out.append(f'<path d="M{left} {y:g}H{right}" stroke="var(--grid)" stroke-width="1.5" stroke-dasharray="4 5"/>')
        out.append(text(left - 10, y + 4, axis_label(tick), "m", "end", 12))
    peak = tokens.index(max(tokens)) if any(tokens) else None
    for i, row in enumerate(rows):
        x = left + step * i + (step - width) / 2
        if not tokens[i]:
            out.append(pixels(TREE if i % 3 else BUSH, x + 1, base - (width - 2) * 7 / 6, width - 2, {"#": "leaf", "t": "trunk"}))
        else:
            y = float(base)
            for source, _, colour in TOOLS:
                height = row[source]["total"] * scale
                if height <= 0:
                    continue
                y -= height
                out.append(rect(round(x, 1), round(y, 1), round(width, 1), round(height, 1), colour))
                # Two windows a floor, a few of them dark.
                for f in range(int((height - 3) // 11)):
                    for side in (0, 1):
                        lit = (i * 7 + f * 5 + side * 3) % 4
                        out.append(rect(round(x + 4 + side * (width - 13), 1), round(y + 4 + f * 11, 1), 5, 6, "yellow" if lit else "off"))
            y = min(y, base - 4)
            if base - y <= 4:
                out.append(rect(round(x, 1), base - 4, round(width, 1), 4, next(c for s, _, c in TOOLS if row[s]["total"])))
            out.append(rect(round(x - 1.5, 1), round(y - 3, 1), round(width + 3, 1), 4, "roof"))
            if i == peak:
                out.append(pixels(FLAG, x + width / 2 - 1, y - 23, 17, {"#": "ink", "o": "red"}))
                out.append(text(x + width / 2 + 3, y - 30, f"{fmt['tokens'](tokens[i])} on {day_name(row['start'])}", "b", "middle", 14))
            elif i == len(rows) - 1 and stats["partial"]:
                # Today is still being built.
                out.append(
                    f'<path d="M{x + 3:g} {base}V{y - 46:g}M{x - 26:g} {y - 40:g}H{x + 17:g}M{x - 20:g} {y - 40:g}v14M{x + 3:g} {y - 46:g}L{x - 24:g} {y - 40:g}" '
                    'stroke="var(--yellow)" stroke-width="3" fill="none"/>' + rect(round(x - 25, 1), round(y - 27, 1), 10, 8, "roof")
                )
        if (len(rows) - 1 - i) % 4 == 0:
            out.append(text(x + width / 2, base + 24, day_name(row["start"]), "m", "middle", 12))
    out.append(rect(left - 6, base, right - left + 12, 6, "platform", 2))
    x = left
    for _, name, colour in TOOLS:
        out.append(rect(x, base + 42, 13, 13, colour, 2) + text(x + 20, base + 53, name, "m", size=13))
        x += 38 + len(name) * 7
    out.append(pixels(TREE, x, base + 39, 15, {"#": "leaf", "t": "trunk"}) + text(x + 22, base + 53, "day off", "m", size=13))
    if stats["partial"]:
        out.append(text(right, base + 53, "The crane is today, still going up", "m", "end", 13))
    title = f"Token city: daily tokens from {day_name(rows[0]['start'])} to {day_name(rows[-1]['start'])}"
    if peak is not None:
        title += f", most on {day_name(rows[peak]['start'])} with {fmt['tokens'](tokens[peak])}"
    return document(394, title, "\n".join(out), theme)


def draw(stats: dict, ticks: list, fmt: dict) -> dict[str, str]:
    return {
        **themes("token-card", lambda theme: factory(stats, fmt, theme)),
        **themes("token-tokens", lambda theme: city(stats, ticks, fmt, theme)),
    }
