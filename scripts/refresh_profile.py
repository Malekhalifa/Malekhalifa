#!/usr/bin/env python3
"""Refresh the profile README usage charts from T3 Code and GitHub.

Reads the last 30 UTC days from the running T3 Code server via `t3 usage tokens`
(falling back to T3's latest cached summary if the server is down), regenerates
the pixel SVGs under files/, updates the generated README blocks, and commits +
pushes only when something changed.

The open-source section lists public pull requests to other people's repos.
Their descriptions live in contributions.json, keyed by "owner/repo#number"; a
pull request without one is listed by its title. "merged_text" optionally
replaces "text" after the merge, and repos under "exclude" are never listed.
"kind" picks the bug that contributions_art.py draws for a pull request, and a
project's "colour" its train.

With --contributions, only the open-source section is refreshed. That check is
cheap and touches git only when the section changed, so it can run every few
minutes and pick up a merge soon after it happens.

If T3 cannot find the data of a charted provider, for example because the drive
that holds it is unplugged, the last usage stats stay in place.

Designed for user LaunchAgents. Standard library only.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent.parent
CHARTS = ROOT / "scripts" / "usage_charts"
FILES = ROOT / "files"
README = ROOT / "README.md"
CONTRIBUTIONS = ROOT / "scripts" / "contributions.json"
CONTRIBUTION_ART = ("contributions-express.svg", "contributions-express-dark.svg")
STATE = ROOT / ".git" / "profile-refresh-state.json"
LOCK = ROOT / ".git" / "profile-refresh.lock"

sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(CHARTS))
import contributions_art  # noqa: E402
import pixel  # noqa: E402
import pixelplus  # noqa: E402
import render  # noqa: E402

SOURCES = ("claude", "codex", "opencode")
MODEL_NAMES = {
    "claude-opus-5-5": "Claude Opus 5.5",
    "claude-sonnet-5-5": "Claude Sonnet 5.5",
    "claude-haiku-5-5": "Claude Haiku 5.5",
    "gpt-6.3-astra": "GPT-6.3 Astra",
    "gpt-6.2-astra": "GPT-6.2 Astra",
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "gpt-6-luna": "GPT-6 Luna",
    "gpt-6.1-terra": "GPT-6.1 Terra",
    "gpt-5.6-terra": "GPT-5.6 Terra",
    "deepseek-v4.1-flash": "DeepSeek V4.1 Flash",
    "deepseek-v4.1-flash-free": "DeepSeek V4.1 Flash Free",
    "deepseek-v4-pro": "DeepSeek V4 Pro",
    "kimi-k3.1-pro": "Kimi K3.1 Pro",
    "codex-auto-review": "Codex Auto Review",
}


def log(message: str) -> None:
    now = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    print(f"[{now}] {message}", flush=True)


def run(cmd: list[str], *, cwd: Path | None = None, timeout: int = 90) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        text=True,
        capture_output=True,
        timeout=timeout,
        env=os.environ.copy(),
    )


def parse_iso(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state: dict) -> None:
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n")
    os.replace(tmp, STATE)


def t3_binary() -> str:
    candidate = Path.home() / ".t3" / "bin" / "t3"
    if candidate.exists():
        return str(candidate)
    found = shutil.which("t3")
    if found:
        return found
    raise RuntimeError("T3 CLI not found (looked for ~/.t3/bin/t3 and `t3` on PATH)")


def cache_summary() -> dict:
    path = Path.home() / ".t3" / "userdata" / "usage-summary-cache-v1.json"
    data = json.loads(path.read_text())
    entries = data.get("entries") or []
    summaries = [entry.get("summary") for entry in entries if isinstance(entry, dict) and entry.get("summary")]
    if not summaries:
        raise RuntimeError("T3 summary cache has no entries")
    return max(summaries, key=lambda summary: summary.get("readAt", ""))


def fetch_usage() -> dict:
    """Return T3 usage summary from the live server, or fall back to cache."""
    today = dt.datetime.now(dt.timezone.utc).date()
    since = today - dt.timedelta(days=29)
    try:
        result = run(
            [
                t3_binary(),
                "usage",
                "tokens",
                "--since",
                since.isoformat(),
                "--until",
                today.isoformat(),
            ],
            timeout=90,
        )
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "t3 usage failed").strip()[:500])
        summary = json.loads(result.stdout)
        if not isinstance(summary.get("buckets"), list):
            raise RuntimeError("t3 usage output has no buckets")
        log(f"T3 live usage scan OK ({summary.get('sinceDay')}..{summary.get('untilDay')}, {len(summary['buckets'])} buckets)")
        return {"source": "t3-cli", "summary": summary}
    except Exception as exc:
        log(f"T3 live usage scan failed: {exc}; trying summary cache")
        summary = cache_summary()
        log(f"T3 cache summary readAt={summary.get('readAt')} ({summary.get('sinceDay')}..{summary.get('untilDay')})")
        return {"source": "cache", "summary": summary}


def missing_sources(summary: dict) -> list[str]:
    """Charted providers whose data T3 could not find, e.g. because an external drive is unplugged."""
    return sorted(
        {
            source["fingerprint"]["provider"]
            for source in summary.get("sources") or []
            if source.get("status") == "missing" and source["fingerprint"]["provider"] in SOURCES
        }
    )


def build_days(summary: dict) -> dict:
    since = dt.date.fromisoformat(summary["sinceDay"])
    until = dt.date.fromisoformat(summary["untilDay"])
    days: dict = {}
    cur = since
    while cur <= until:
        days[cur.isoformat()] = {}
        cur += dt.timedelta(days=1)

    for bucket in summary.get("buckets", []):
        day = bucket.get("day")
        provider = bucket.get("provider")
        if day not in days or provider not in SOURCES:
            continue
        totals = bucket.get("totals") or {}
        token_total = (
            int(totals.get("uncachedInputTokens", 0) or 0)
            + int(totals.get("cachedInputTokens", 0) or 0)
            + int(totals.get("cacheCreationTokens", 0) or 0)
            + int(totals.get("outputTokens", 0) or 0)
        )
        cost = float(bucket.get("costUsd") or 0.0)
        slot = days[day].setdefault(provider, {"total": 0, "costUSD": 0.0, "models": {}})
        slot["total"] += token_total
        slot["costUSD"] += cost
        model = bucket.get("model") or "unknown"
        model_slot = slot["models"].setdefault(model, {"total": 0, "costUSD": 0.0})
        model_slot["total"] += token_total
        model_slot["costUSD"] += cost

    tz_name = summary.get("timeZone") or "UTC"
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = dt.timezone.utc
    today_local = dt.datetime.now(dt.timezone.utc).astimezone(tz).date()
    if until == today_local:
        days[until.isoformat()]["partial"] = True
    return days


def compact_savings(value: float) -> str:
    if value >= 1000:
        return f"${value / 1000:.1f}K"
    return f"${value:,.0f}"


def compact_model_tokens(value: int) -> str:
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"
    if value >= 10_000_000:
        return f"{value / 1_000_000:.0f}M"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"{value / 1_000:.0f}K"
    return str(value)


def pretty_model(slug: str) -> str:
    return MODEL_NAMES.get(slug, slug.replace("-", " ").title())


def fmt_range(start: dt.date, end: dt.date) -> str:
    if start.year == end.year:
        return f"{start.strftime('%b')} {start.day} – {end.strftime('%b')} {end.day}, {end.year}"
    return f"{start.strftime('%b')} {start.day}, {start.year} – {end.strftime('%b')} {end.day}, {end.year}"


def usage_facts(days: dict, summary: dict) -> dict:
    rows = render.bucket(days, 30)
    tokens = [sum(row[source]["total"] for source in SOURCES) for row in rows]
    total = sum(tokens)
    cost = sum(sum(row[source]["costUSD"] for source in SOURCES) for row in rows)
    savings = sum(float(bucket.get("cacheSavingsUsd") or 0.0) for bucket in summary.get("buckets", []))
    active = sum(1 for value in tokens if value > 0)
    streak = 0
    cur = rows[-1]["start"]
    while cur.isoformat() in days and render.day_total(days[cur.isoformat()]) > 0:
        streak += 1
        cur -= dt.timedelta(days=1)
    model_totals: collections.Counter[str] = collections.Counter()
    for bucket in summary.get("buckets", []):
        if bucket.get("provider") not in SOURCES:
            continue
        totals = bucket.get("totals") or {}
        token_total = (
            int(totals.get("uncachedInputTokens", 0) or 0)
            + int(totals.get("cachedInputTokens", 0) or 0)
            + int(totals.get("cacheCreationTokens", 0) or 0)
            + int(totals.get("outputTokens", 0) or 0)
        )
        model_totals[bucket.get("model") or "unknown"] += token_total
    top_models = model_totals.most_common(5)
    return {
        "rows": rows,
        "total": total,
        "cost": cost,
        "savings": savings,
        "active": active,
        "streak": streak,
        "top_models": top_models,
    }


def generate_assets(days: dict, summary: dict, facts: dict) -> dict[str, str]:
    tz_name = summary.get("timeZone") or "UTC"
    until = dt.date.fromisoformat(summary["untilDay"])
    stamp = f"{until.isoformat()} {tz_name}"
    stats = pixelplus._stats(days)
    rows = render.bucket(days, 30)

    card_svg = pixelplus._build_card(days, stamp)
    bars_svg = pixel._build_pixel(rows, stamp, False)

    hero = render.fmt_hero(stats["total"])
    cost_s = render.compact_cost(stats["cost"])
    streak = stats["streak"]
    streak_s = f"{streak} DAY{'' if streak == 1 else 'S'}"

    specs = [
        (
            "pixel-tokens-30d-sm.svg",
            "TOKENS 30D",
            hero,
            pixelplus.ORANGE,
            pixelplus.PAPER,
            [(pixelplus.DUO_A, pixelplus.ORANGE, 3), (pixelplus.DUO_B, pixelplus.BLUE, 3)],
            f"Tokens, last 30 days: {hero}",
            True,
        ),
        (
            "pixel-api-30d-sm.svg",
            "API 30D",
            cost_s,
            pixelplus.BLUE,
            pixelplus.PAPER,
            [(pixelplus.COIN, pixelplus.GOLD, 1), (pixelplus.COIN_MARK, pixelplus.PAPER, 1)],
            f"API-equivalent value, last 30 days: {cost_s}",
            True,
        ),
        (
            "pixel-streak-sm.svg",
            "STREAK",
            streak_s,
            pixelplus.SAND,
            pixelplus.INK,
            [(pixelplus.HEART, pixelplus.ORANGE, 1)],
            f"Active-day streak: {streak_s.title()}",
            False,
        ),
    ]
    assets = {
        "token-card.svg": card_svg,
        "token-tokens.svg": bars_svg,
    }
    for filename, label, value, vbg, vfg, icons, aria, shadow in specs:
        assets[filename] = pixelplus._badge(
            label, value, vbg, vfg, icons, aria, stamp, shadow, small=True
        )
    return assets


def replace_block(text: str, start: str, end: str, body: str) -> str:
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        raise RuntimeError(f"README markers missing: {start} / {end}")
    # A function, so backslashes in the body are not read as regex escapes.
    return pattern.sub(lambda _: f"{start}\n{body.strip()}\n{end}", text, count=1)


def usage_readme_blocks(summary: dict, facts: dict) -> tuple[str, str]:
    start = dt.date.fromisoformat(summary["sinceDay"])
    end = dt.date.fromisoformat(summary["untilDay"])
    tz_name = summary.get("timeZone") or "UTC"
    period = f"{fmt_range(start, end)} UTC" if tz_name == "UTC" else f"{fmt_range(start, end)}, {tz_name}"
    hero = render.fmt_hero(facts["total"])
    cost_s = render.compact_cost(facts["cost"])
    savings_s = compact_savings(facts["savings"])
    active = facts["active"]
    streak = facts["streak"]
    active_phrase = f"{active} active day" if active == 1 else f"{active} active days"

    badges = (
        f'<img src="./files/pixel-tokens-30d-sm.svg" alt="{hero} tokens in the last 30 days" /> '
        f'<img src="./files/pixel-api-30d-sm.svg" alt="{cost_s} API-equivalent in the last 30 days" /> '
        f'<img src="./files/pixel-streak-sm.svg" alt="{streak}-day active streak" />'
    )
    caption = (
        f"<sub>Last 30 days from T3 Code's usage scan ({period}): {hero} tokens across Claude Code, "
        f"Codex and OpenCode; {cost_s} API-equivalent and ≈{savings_s} cache-read savings. "
        f"{active_phrase} · {streak}-day streak.</sub>"
    )
    if facts["top_models"]:
        models_txt = " · ".join(
            f"{pretty_model(model)} {compact_model_tokens(value)}"
            for model, value in facts["top_models"]
        )
        models = f"<sub>Top models: {models_txt}.</sub>"
    else:
        models = "<sub>Top models: —.</sub>"
    return badges, f"{caption}\n\n{models}"


def fetch_github_stats() -> str | None:
    gh = shutil.which("gh") or "/opt/homebrew/bin/gh"
    if not Path(gh).exists():
        log("GitHub stats skipped: gh CLI not found")
        return None
    try:
        user = json.loads(run([gh, "api", "users/Malekhalifa"], timeout=30).stdout)
        repos = json.loads(run([gh, "api", "users/Malekhalifa/repos?per_page=100"], timeout=30).stdout)
        query = (
            'query { user(login:"Malekhalifa") { contributionsCollection '
            '{ contributionCalendar { totalContributions } } } }'
        )
        graph = json.loads(run([gh, "api", "graphql", "-f", f"query={query}"], timeout=30).stdout)
        stars = sum(int(repo.get("stargazers_count", 0)) for repo in repos)
        contributions = graph["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        return (
            f"{int(user.get('public_repos', 0))} public repos · {stars} stars · "
            f"{contributions} contributions in the last year."
        )
    except Exception as exc:
        log(f"GitHub stats refresh skipped: {exc}")
        return None


def count_word(value: int) -> str:
    words = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
    return words[value] if value < len(words) else str(value)


def pr_key(pr: dict) -> str:
    return f"{pr['repository']['nameWithOwner']}#{pr['number']}"


def plain_title(title: str) -> str:
    """Turn a PR title into Markdown-safe text without its `fix(scope):` prefix."""
    title = re.sub(r"^(feat|fix|docs|chore|ci|test|refactor|perf|build|style|revert)(\([^)]*\))?!?:\s*", "", title)
    title = title[:1].upper() + title[1:]
    # Keep `code spans` whole; escape Markdown characters everywhere else.
    return re.sub(r"`[^`]+`|[\\`*_\[\]<>]", lambda m: m[0] if len(m[0]) > 1 else "\\" + m[0], title)


def listed_prs(prs: list[dict], config: dict) -> list[dict]:
    """Merged and ready-to-review pull requests to repos that are not excluded."""
    return [
        pr
        for pr in prs
        if pr["repository"]["nameWithOwner"] not in config["exclude"]
        and (pr["state"] == "merged" or (pr["state"] == "open" and not pr["isDraft"]))
    ]


def contributions_block(prs: list[dict], config: dict) -> str:
    projects = config["projects"]

    def project_name(pr: dict) -> str:
        repo = pr["repository"]
        return projects.get(repo["nameWithOwner"], {}).get("name", repo["name"])

    def bullet(pr: dict, with_project: bool) -> str:
        entry = config["pull_requests"].get(pr_key(pr), {})
        title = entry.get("title") or plain_title(pr["title"])
        text = entry.get("text")
        if pr["state"] == "merged":
            text = entry.get("merged_text", text)
        prefix = f"{project_name(pr)}: " if with_project else ""
        line = f"- **[{prefix}{title} · #{pr['number']}]({pr['url']})**"
        return f"{line} — {text}" if text else line

    listed = listed_prs(prs, config)
    merged = sorted((pr for pr in listed if pr["state"] == "merged"), key=lambda pr: pr["closedAt"], reverse=True)
    waiting = sorted(
        (pr for pr in listed if pr["state"] == "open"),
        key=lambda pr: pr["createdAt"],
        reverse=True,
    )
    if not merged and not waiting:
        raise RuntimeError("no pull requests to list")

    parts = []
    if merged:
        links = {}
        for pr in merged:
            repo = pr["repository"]["nameWithOwner"]
            links[repo] = (f"[{project_name(pr)}](https://github.com/{repo})", projects.get(repo, {}).get("about"))
        if len(links) == 1:
            [(link, about)] = links.values()
            names = f"{link}, {about}" if about else link
        else:
            items = [f"{link} ({about})" if about else link for link, about in links.values()]
            names = f"{', '.join(items[:-1])} and {items[-1]}"
        verb = "has" if len(merged) == 1 else "have"
        parts.append(f"{count_word(len(merged)).capitalize()} of my changes {verb} merged into {names}.")
        parts.append("\n".join(bullet(pr, len(links) > 1) for pr in merged))
    if waiting:
        more = " more" if merged else ""
        noun = "pull request is" if len(waiting) == 1 else "pull requests are"
        parts.append(f"{count_word(len(waiting)).capitalize()}{more} {noun} open and not merged yet.")
        parts.append("\n".join(bullet(pr, True) for pr in waiting))
    return "\n\n".join(parts)


def themed_picture(name: str, alt: str) -> str:
    """An SVG with a dark twin. GitHub picks the one that fits the visitor's GitHub theme."""
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: dark)" srcset="./files/{name}-dark.svg">\n'
        f'  <img src="./files/{name}.svg" alt="{alt}" width="100%">\n'
        "</picture>"
    )


def contributions_section(prs: list[dict], config: dict) -> str:
    """The picture, with every pull request folded below: links inside an SVG don't work on GitHub."""
    block = contributions_block(prs, config)
    total = len(listed_prs(prs, config))
    noun = "The pull request" if total == 1 else f"All {total} pull requests"
    return (
        themed_picture(
            "contributions-express",
            "Each repo is a train. Merged pull requests ride in the windows, open ones wait on the platform.",
        )
        + "\n\n"
        f"<details>\n<summary><b>{noun}, with what each one does</b></summary>\n<br/>\n\n{block}\n\n</details>"
    )


def fetch_contributions() -> tuple[str, dict[str, str]] | None:
    """Return the README section and its pictures by file name."""
    gh = shutil.which("gh") or "/opt/homebrew/bin/gh"
    try:
        config = json.loads(CONTRIBUTIONS.read_text())
        result = run(
            [
                gh, "search", "prs", "--author", "Malekhalifa", "--visibility", "public", "--limit", "1000",
                "--json", "number,title,state,isDraft,url,createdAt,closedAt,repository",
                "--", "-user:Malekhalifa",
            ],
            timeout=60,
        )
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout).strip()[:500])
        prs = json.loads(result.stdout)
        block = contributions_section(prs, config)
        art = contributions_art.draw(listed_prs(prs, config), config)
        for pr in prs:
            if f"]({pr['url']})**" in block and pr_key(pr) not in config["pull_requests"]:
                log(f"{pr_key(pr)} has no description in contributions.json; listed by its title")
        return block, art
    except Exception as exc:
        log(f"Open-source contributions refresh skipped: {exc}")
        return None


def write_if_changed(path: Path, text: str) -> bool:
    if not text.endswith("\n"):
        text += "\n"
    try:
        if path.read_text() == text:
            return False
    except FileNotFoundError:
        pass
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)
    return True


def git(*args: str, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    return run(["git", *args], timeout=timeout)


def ensure_clean_and_synced() -> None:
    status = git("status", "--porcelain").stdout.strip()
    if status:
        raise RuntimeError(f"repo has uncommitted changes; refusing to auto-commit:\n{status}")
    pull = git("pull", "--ff-only", "--quiet", "origin", "main", timeout=120)
    if pull.returncode != 0:
        raise RuntimeError(f"git pull --ff-only failed: {(pull.stderr or pull.stdout).strip()}")


def commit_and_push(message: str = "chore: refresh profile usage charts") -> bool:
    changed = bool(git("status", "--porcelain").stdout.strip())
    if changed:
        add = git(
            "add", "--",
            "README.md",
            "files/token-card.svg",
            "files/token-tokens.svg",
            "files/pixel-tokens-30d-sm.svg",
            "files/pixel-api-30d-sm.svg",
            "files/pixel-streak-sm.svg",
            *(f"files/{name}" for name in CONTRIBUTION_ART if (FILES / name).exists()),
        )
        if add.returncode != 0:
            raise RuntimeError(f"git add failed: {(add.stderr or add.stdout).strip()}")
        if git("diff", "--cached", "--quiet").returncode != 0:
            commit = git("commit", "-m", message, timeout=120)
            if commit.returncode != 0:
                raise RuntimeError(f"git commit failed: {(commit.stderr or commit.stdout).strip()}")
            log(f"Committed: {message}")
        else:
            log("No staged changes after generation")
    ahead = int((git("rev-list", "--count", "origin/main..HEAD").stdout or "0").strip())
    if ahead > 0:
        push = git("push", "origin", "main", timeout=120)
        if push.returncode != 0:
            raise RuntimeError(f"git push failed: {(push.stderr or push.stdout).strip()}")
        log(f"Pushed {ahead} commit(s) to origin/main")
    return changed


def replace_contributions(readme: str, block: str) -> str:
    return replace_block(readme, "<!-- contributions:start -->", "<!-- contributions:end -->", block)


def refresh_contributions() -> None:
    """Update only the open-source section, and only when it changed."""
    fetched = fetch_contributions()
    if not fetched:
        return
    block, art = fetched
    readme = README.read_text()
    drawn = {path.name: path.read_text() for name in art if (path := FILES / name).exists()}
    if replace_contributions(readme, block) == readme and drawn == art:
        return
    ensure_clean_and_synced()
    # Read again: the sync may have pulled a newer README.
    write_if_changed(README, replace_contributions(README.read_text(), block))
    for name, svg in art.items():
        write_if_changed(FILES / name, svg)
    log("Open-source section changed")
    commit_and_push("docs: update open-source contributions")


def refresh_all() -> None:
    fetched = fetch_usage()
    summary = fetched["summary"]
    source = fetched["source"]
    state = load_state()
    last_read = state.get("last_read_at")
    read_at = summary.get("readAt") or ""
    if source == "cache" and last_read and parse_iso(read_at) <= parse_iso(last_read):
        log(f"Cache readAt={read_at} is not newer than last refresh ({last_read}); nothing to do")
        return

    missing = missing_sources(summary)
    if missing:
        log(f"T3 found no usage data for {', '.join(missing)}; keeping the last usage stats")
        refresh_contributions()
        return

    ensure_clean_and_synced()
    days = build_days(summary)
    facts = usage_facts(days, summary)
    assets = generate_assets(days, summary, facts)
    badges_block, usage_block = usage_readme_blocks(summary, facts)

    readme_text = README.read_text()
    new_readme = replace_block(readme_text, "<!-- usage-badges:start -->", "<!-- usage-badges:end -->", badges_block)
    new_readme = replace_block(new_readme, "<!-- usage:start -->", "<!-- usage:end -->", usage_block)
    github_stats = fetch_github_stats()
    if github_stats:
        new_readme = replace_block(
            new_readme,
            "<!-- github-stats:start -->",
            "<!-- github-stats:end -->",
            github_stats,
        )
    contributions = fetch_contributions()
    if contributions:
        block, art = contributions
        new_readme = replace_contributions(new_readme, block)
        assets = {**assets, **art}

    # Validate before writing anything.
    import xml.etree.ElementTree as ET

    for name, svg in assets.items():
        try:
            ET.fromstring(svg)
        except ET.ParseError as exc:
            raise RuntimeError(f"generated invalid SVG {name}: {exc}") from exc

    wrote = 0
    for name, svg in assets.items():
        if write_if_changed(FILES / name, svg):
            wrote += 1
    if write_if_changed(README, new_readme):
        wrote += 1
    log(f"Updated {wrote} file(s); total={facts['total']:,} tokens, cost=${facts['cost']:.2f}, active={facts['active']}, streak={facts['streak']}")
    changed = commit_and_push()
    save_state(
        {
            "last_read_at": read_at,
            "source": source,
            "last_until_day": summary.get("untilDay"),
            "last_time_zone": summary.get("timeZone"),
            "last_run_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
            "last_changed": changed,
        }
    )
    if not changed and not git("status", "--porcelain").stdout.strip():
        log("No profile changes")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Refresh the profile README.")
    parser.add_argument("--contributions", action="store_true", help="only refresh the open-source section")
    args = parser.parse_args(argv)

    lock_fh = open(LOCK, "w")
    try:
        # The frequent check can skip a turn. The full refresh runs a few times
        # a day, so it waits for a running check instead of losing its slot.
        fcntl.flock(lock_fh, fcntl.LOCK_EX | (fcntl.LOCK_NB if args.contributions else 0))
    except BlockingIOError:
        log("Another refresh is already running; exiting")
        return 0

    try:
        if args.contributions:
            refresh_contributions()
        else:
            refresh_all()
        return 0
    except Exception as exc:
        log(f"ERROR: {exc}")
        return 1
    finally:
        try:
            fcntl.flock(lock_fh, fcntl.LOCK_UN)
        except Exception:
            pass
        lock_fh.close()


if __name__ == "__main__":
    sys.exit(main())
