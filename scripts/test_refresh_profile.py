"""Tests for refresh_profile.py. Run: python3 -m unittest discover scripts"""

import json
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contributions_art as art  # noqa: E402
import draw_static  # noqa: E402
import refresh_profile as rp  # noqa: E402
import usage_art  # noqa: E402

CONFIG = {
    "exclude": ["friend/homework"],
    "projects": {
        "acme/lint": {"name": "Lint", "about": "a linter"},
        "acme/book": {"name": "Book", "about": "a notebook"},
    },
    "pull_requests": {
        "acme/lint#1": {"title": "First fix", "text": "Fixes one."},
        "acme/lint#2": {"title": "Second fix", "text": "Proposes two.", "merged_text": "Adds two."},
    },
}


def pr(repo, number, state, *, title="Some title", draft=False, created="2026-01-01", closed="0001-01-01"):
    return {
        "repository": {"nameWithOwner": repo, "name": repo.split("/")[1]},
        "number": number,
        "title": title,
        "state": state,
        "isDraft": draft,
        "url": f"https://github.com/{repo}/pull/{number}",
        "createdAt": f"{created}T00:00:00Z",
        "closedAt": f"{closed}T00:00:00Z",
    }


def bullets(block):
    return [line for line in block.splitlines() if line.startswith("- ")]


class ContributionsBlock(unittest.TestCase):
    def test_merged_and_open_are_listed_separately_with_counts(self):
        block = rp.contributions_block([pr("acme/lint", 1, "merged"), pr("acme/lint", 2, "open")], CONFIG)
        self.assertEqual(
            block,
            "One of my changes has merged into [Lint](https://github.com/acme/lint), a linter.\n\n"
            "- **[First fix · #1](https://github.com/acme/lint/pull/1)** — Fixes one.\n\n"
            "One more pull request is open and not merged yet.\n\n"
            "- **[Lint: Second fix · #2](https://github.com/acme/lint/pull/2)** — Proposes two.",
        )

    def test_merged_pr_uses_merged_text(self):
        block = rp.contributions_block([pr("acme/lint", 2, "merged")], CONFIG)
        self.assertIn("— Adds two.", block)
        self.assertNotIn("Proposes", block)

    def test_several_merged_projects_are_all_named(self):
        block = rp.contributions_block(
            [pr("acme/lint", 1, "merged"), pr("acme/book", 7, "merged"), pr("acme/book", 8, "open")], CONFIG
        )
        self.assertIn(
            "Two of my changes have merged into [Lint](https://github.com/acme/lint) (a linter) "
            "and [Book](https://github.com/acme/book) (a notebook).",
            block,
        )
        self.assertIn("[Lint: First fix · #1]", block)

    def test_only_open_prs(self):
        block = rp.contributions_block([pr("acme/lint", 1, "open"), pr("acme/lint", 2, "open")], CONFIG)
        self.assertTrue(block.startswith("Two pull requests are open and not merged yet.\n\n- "))

    def test_closed_draft_and_excluded_prs_are_left_out(self):
        block = rp.contributions_block(
            [
                pr("acme/lint", 1, "merged"),
                pr("acme/lint", 3, "closed"),
                pr("acme/lint", 4, "open", draft=True),
                pr("friend/homework", 5, "open"),
            ],
            CONFIG,
        )
        self.assertEqual(len(bullets(block)), 1)
        self.assertNotIn("open", block)

    def test_newest_first_by_merge_date_then_open_date(self):
        block = rp.contributions_block(
            [
                pr("acme/lint", 1, "merged", created="2026-01-09", closed="2026-02-01"),
                pr("acme/lint", 2, "merged", created="2026-01-01", closed="2026-02-02"),
                pr("acme/lint", 3, "open", created="2026-01-01"),
                pr("acme/lint", 4, "open", created="2026-01-02"),
            ],
            CONFIG,
        )
        self.assertEqual([b.split("#")[1].split("]")[0] for b in bullets(block)], ["2", "1", "4", "3"])

    def test_pr_without_description_falls_back_to_its_escaped_title(self):
        block = rp.contributions_block(
            [pr("new/tool", 9, "open", title="fix(core): keep a_b [x] and `c_d` <br>")], CONFIG
        )
        self.assertEqual(
            bullets(block),
            [r"- **[tool: Keep a\_b \[x\] and `c_d` \<br\> · #9](https://github.com/new/tool/pull/9)**"],
        )

    def test_title_prefix_that_is_not_a_commit_type_is_kept(self):
        block = rp.contributions_block([pr("new/tool", 9, "open", title="RF06: keep quotes")], CONFIG)
        self.assertIn("[tool: RF06: keep quotes · #9]", block)

    def test_nothing_to_list_is_an_error_so_the_section_is_not_emptied(self):
        with self.assertRaises(RuntimeError):
            rp.contributions_block([], CONFIG)


class FetchContributions(unittest.TestCase):
    def fetch(self, *, returncode=0, stdout="[]", config=json.dumps(CONFIG)):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "contributions.json"
            path.write_text(config)
            result = subprocess.CompletedProcess([], returncode, stdout, "boom")
            with mock.patch.object(rp, "CONTRIBUTIONS", path), mock.patch.object(
                rp, "run", return_value=result
            ), mock.patch.object(rp, "log") as log:
                return rp.fetch_contributions(), " ".join(str(c.args[0]) for c in log.call_args_list)

    def test_returns_rendered_block(self):
        (block, drawn), _ = self.fetch(stdout=json.dumps([pr("acme/lint", 1, "merged")]))
        self.assertIn("First fix · #1", block)
        self.assertEqual(tuple(drawn), rp.CONTRIBUTION_ART)
        for name in drawn:
            self.assertIn(f"./files/{name}", block)

    def test_github_failure_skips_the_section(self):
        block, logged = self.fetch(returncode=1, stdout="")
        self.assertIsNone(block)
        self.assertIn("boom", logged)

    def test_broken_config_skips_the_section(self):
        block, logged = self.fetch(stdout=json.dumps([pr("acme/lint", 1, "merged")]), config="{oops")
        self.assertIsNone(block)
        self.assertIn("skipped", logged)

    def test_empty_search_result_skips_the_section(self):
        self.assertIsNone(self.fetch(stdout="[]")[0])

    def test_logs_prs_that_need_a_description(self):
        _, logged = self.fetch(stdout=json.dumps([pr("new/tool", 9, "open")]))
        self.assertIn("new/tool#9", logged)


class ReplaceBlock(unittest.TestCase):
    def test_body_with_backslashes_is_inserted_literally(self):
        self.assertEqual(rp.replace_block("<a>old<b>", "<a>", "<b>", r"x\_y \[z\] \1"), "<a>\nx\\_y \\[z\\] \\1\n<b>")


class RefreshContributions(unittest.TestCase):
    README = "intro\n<!-- contributions:start -->\nold\n<!-- contributions:end -->\noutro\n"

    def refresh(self, fetched, *, on_disk="<svg/>\n"):
        """Return (README, picture, whether git synced, whether it pushed)."""
        with tempfile.TemporaryDirectory() as tmp:
            readme, picture = Path(tmp) / "README.md", Path(tmp) / "a.svg"
            readme.write_text(self.README)
            if on_disk:
                picture.write_text(on_disk)
            with mock.patch.object(rp, "README", readme), mock.patch.object(rp, "FILES", Path(tmp)), mock.patch.object(
                rp, "fetch_contributions", return_value=fetched
            ), mock.patch.object(rp, "ensure_clean_and_synced") as sync, mock.patch.object(
                rp, "commit_and_push"
            ) as push, mock.patch.object(rp, "log"):
                rp.refresh_contributions()
            return readme.read_text(), picture.read_text(), sync.called, push.called

    def test_changed_section_is_written_and_pushed(self):
        result = self.refresh(("new", {"a.svg": "<svg/>\n"}))
        self.assertEqual(result, (self.README.replace("old", "new"), "<svg/>\n", True, True))

    def test_changed_or_missing_picture_is_written_and_pushed(self):
        for on_disk in ("<svg/>\n", None):
            result = self.refresh(("old", {"a.svg": "<svg>2</svg>\n"}), on_disk=on_disk)
            self.assertEqual(result, (self.README, "<svg>2</svg>\n", True, True))

    def test_unchanged_section_touches_neither_git_nor_the_readme(self):
        self.assertEqual(self.refresh(("old", {"a.svg": "<svg/>\n"})), (self.README, "<svg/>\n", False, False))

    def test_github_failure_changes_nothing(self):
        self.assertEqual(self.refresh(None), (self.README, "<svg/>\n", False, False))


class UsageArt(unittest.TestCase):
    @staticmethod
    def draw(tokens):
        """Draw 30 days ending today, from {days ago: {tool: tokens}}."""
        summary = {"untilDay": "2026-01-30", "timeZone": "UTC"}
        days = {}
        for ago in range(30):
            day = (rp.dt.date(2026, 1, 30) - rp.dt.timedelta(days=ago)).isoformat()
            days[day] = {
                s: {"total": tokens.get(ago, {}).get(s, 0), "costUSD": 0.0, "models": {}} for s in rp.SOURCES
            }
        return rp.generate_assets(days, summary, {})

    def test_both_themes_of_every_picture_are_drawn_and_committed(self):
        assets = self.draw({0: {"claude": 5}, 3: {"codex": 2_000_000_000, "claude": 7}})
        self.assertLessEqual(set(rp.USAGE_ART), set(assets))
        for name in rp.USAGE_ART:
            ET.fromstring(assets[name])
            self.assertIn(f"./files/{name}", rp.README.read_text())

    def test_lit_windows_are_the_active_days(self):
        svg = self.draw({0: {"claude": 5}, 3: {"codex": 9}})["token-card.svg"]
        self.assertEqual(svg.count('height="19" rx="2" fill="var(--yellow)"'), 2)
        self.assertIn("2 of 30 days with the lights on", svg)
        self.assertIn("1 day in a row", svg)

    def test_a_month_without_usage_is_all_parks(self):
        assets = self.draw({})
        self.assertIn("0 of 30 days with the lights on", assets["token-card.svg"])
        self.assertNotIn("most on", ET.fromstring(assets["token-tokens.svg"]).get("aria-label"))

    def test_axis_labels_are_not_rounded(self):
        self.assertEqual(usage_art.axis_label(1.25e9), "1.25B")


class StaticArt(unittest.TestCase):
    def test_committed_files_match_the_script(self):
        for name, svg in draw_static.draw().items():
            ET.fromstring(svg)
            self.assertEqual((rp.FILES / name).read_text(), svg, f"{name}: run scripts/draw_static.py")
            self.assertIn(f"./files/{name}", rp.README.read_text())


class ContributionsArt(unittest.TestCase):
    @staticmethod
    def many(repo, merged, waiting=0, start=1):
        return [pr(repo, start + i, "merged", created=f"2026-01-{i % 28 + 1:02}", closed=f"2026-02-{i % 28 + 1:02}") for i in range(merged)] + [
            pr(repo, 900 + i, "open") for i in range(waiting)
        ]

    def texts(self, svg):
        return [e.text for e in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text")]

    def test_merged_and_waiting_are_counted(self):
        svg = art.draw(self.many("acme/lint", 2, 1), CONFIG)["contributions-express.svg"]
        self.assertIn("1 waiting", self.texts(svg))
        self.assertIn("Lint: 2 merged, 1 in review", svg)

    def test_older_work_becomes_a_number(self):
        drawn = art.draw(self.many("acme/lint", 24), CONFIG)
        self.assertIn("+14", self.texts(drawn["contributions-express.svg"]))
        full = art.draw(self.many("acme/lint", 15), CONFIG)["contributions-express.svg"]
        self.assertFalse([t for t in self.texts(full) if t.startswith("+")])

    def test_only_six_repos_are_drawn_each_in_its_own_colour(self):
        prs = [p for i in range(9) for p in self.many(f"org/repo{i}", 9 - i if i != 1 else 1)]
        repos = art.repos_from(prs, CONFIG)
        self.assertEqual(len({repo.colour for repo in repos[:6]}), 6)
        for svg in art.draw(prs, CONFIG).values():
            texts = self.texts(svg)
            self.assertIn("and 3 more repos", texts)
            self.assertEqual(sum(t.startswith("repo") for t in texts), 6)

    def test_configured_colour_wins(self):
        config = {**CONFIG, "projects": {"org/b": {"name": "B", "colour": "orange"}}}
        prs = [pr("org/a", 1, "open", created="2026-01-01"), pr("org/b", 2, "open", created="2026-01-02")]
        self.assertEqual({r.name: r.colour for r in art.repos_from(prs, config)}["B"], "orange")

    def test_everything_stays_inside_the_picture(self):
        prs = [p for i in range(8) for p in self.many(f"org/repo{i}", 60, 9)]
        for svg in art.draw(prs, CONFIG).values():
            root = ET.fromstring(svg)
            for e in root.iter():
                self.assertTrue(0 <= float(e.get("x", 0)) <= 880, e.attrib)
                self.assertTrue(0 <= float(e.get("y", 0)) <= float(root.get("height")), e.attrib)

    def test_repo_names_are_escaped_and_shortened(self):
        config = {**CONFIG, "projects": {"a/b": {"name": "<b>& a very long name"}}}
        for svg in art.draw(self.many("a/b", 1), config).values():
            self.assertIn("<b>& a very lon…", self.texts(svg))


class RefreshAll(unittest.TestCase):
    def refresh(self, **statuses):
        """Run a full refresh; return (usage was rebuilt, open-source section was refreshed, log)."""
        sources = [{"fingerprint": {"provider": name}, "status": status} for name, status in statuses.items()]
        summary = {"readAt": "2026-01-01T00:00:00Z", "sources": sources}

        class Rebuilt(Exception):
            pass

        with mock.patch.object(rp, "fetch_usage", return_value={"source": "t3-cli", "summary": summary}), mock.patch.object(
            rp, "load_state", return_value={}
        ), mock.patch.object(rp, "ensure_clean_and_synced"), mock.patch.object(
            rp, "build_days", side_effect=Rebuilt
        ), mock.patch.object(rp, "refresh_contributions") as light, mock.patch.object(rp, "log") as log:
            try:
                rp.refresh_all()
                rebuilt = False
            except Rebuilt:
                rebuilt = True
            return rebuilt, light.called, " ".join(str(c.args[0]) for c in log.call_args_list)

    def test_missing_source_keeps_the_usage_stats_but_refreshes_contributions(self):
        rebuilt, light, logged = self.refresh(claude="ok", codex="ok", opencode="missing")
        self.assertEqual((rebuilt, light), (False, True))
        self.assertIn("opencode", logged)

    def test_available_sources_refresh_the_usage_stats(self):
        self.assertTrue(self.refresh(claude="ok", codex="partial", opencode="ok")[0])

    def test_missing_source_that_is_not_charted_is_ignored(self):
        self.assertTrue(self.refresh(claude="ok", codex="ok", opencode="ok", grok="missing")[0])


class Main(unittest.TestCase):
    def run_main(self, args, *, locked=False):
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "lock"
            with mock.patch.object(rp, "LOCK", lock), mock.patch.object(
                rp, "refresh_contributions"
            ) as light, mock.patch.object(rp, "refresh_all") as full, mock.patch.object(rp, "log"):
                if not locked:
                    self.assertEqual(rp.main(args), 0)
                    return light.called, full.called
                with open(lock, "w") as holder:
                    rp.fcntl.flock(holder, rp.fcntl.LOCK_EX)
                    thread = threading.Thread(target=rp.main, args=(args,))
                    thread.start()
                    thread.join(0.3)
                    waiting = thread.is_alive()
                thread.join(5)
                return waiting, light.called, full.called

    def test_flag_selects_the_contributions_only_refresh(self):
        self.assertEqual(self.run_main(["--contributions"]), (True, False))
        self.assertEqual(self.run_main([]), (False, True))

    def test_contributions_refresh_skips_when_another_run_holds_the_lock(self):
        self.assertEqual(self.run_main(["--contributions"], locked=True), (False, False, False))

    def test_full_refresh_waits_for_the_lock_instead_of_losing_its_slot(self):
        self.assertEqual(self.run_main([], locked=True), (True, False, True))


class RealConfig(unittest.TestCase):
    def test_every_described_pr_belongs_to_a_described_project(self):
        config = json.loads(rp.CONTRIBUTIONS.read_text())
        for key, entry in config["pull_requests"].items():
            self.assertIn(key.split("#")[0], config["projects"])
            self.assertTrue(entry["title"] and entry["text"])
            self.assertIn(entry["kind"], art.KINDS)


if __name__ == "__main__":
    unittest.main()
