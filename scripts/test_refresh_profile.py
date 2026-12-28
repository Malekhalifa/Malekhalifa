"""Tests for refresh_profile.py. Run: python3 -m unittest discover scripts"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refresh_profile as rp  # noqa: E402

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
        block, _ = self.fetch(stdout=json.dumps([pr("acme/lint", 1, "merged")]))
        self.assertIn("First fix · #1", block)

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


class RealConfig(unittest.TestCase):
    def test_every_described_pr_belongs_to_a_described_project(self):
        config = json.loads(rp.CONTRIBUTIONS.read_text())
        for key, entry in config["pull_requests"].items():
            self.assertIn(key.split("#")[0], config["projects"])
            self.assertTrue(entry["title"] and entry["text"])


if __name__ == "__main__":
    unittest.main()
