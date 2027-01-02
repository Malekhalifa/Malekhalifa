<img src="./files/mk-mark.svg" alt="Malek Khalifa" width="22px" style="vertical-align: middle; margin-top: 20px;" />

<a href="https://github.com/Malekhalifa"><img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&pause=1000&color=F3B95F&random=false&width=500&height=35&lines=Malek+Khalifa+%F0%9F%91%8B" alt="Typing SVG" /></a>

---

I'm Malek, a data engineer and computer science graduate in Radès, Tunisia. I work on **data correctness, quantitative research and developer tools**. I like finding the cases where code runs cleanly and the result is still wrong.

## 🧪 [Sift](https://github.com/Malekhalifa/sift) · Testing trading ideas

**17 ideas tested. None passed.** One opening-range breakout strategy looked promising until I repeated the test on 50 fresh stocks. The average result per trade went from a small gain to a loss.

I built Sift in Python to make those checks repeatable. I write down the rules before each test, account for trading costs and compare results with the market. The 2025+ holdout stayed untouched. No real money was traded.

[Explore the code](https://github.com/Malekhalifa/sift) · [See all 17 results](https://github.com/Malekhalifa/sift#all-results) · [Read the paper (PDF)](https://github.com/Malekhalifa/sift/blob/main/docs/Trading-Research-Findings.pdf)

## Open-source contributions

<!-- contributions:start -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./files/contributions-express-dark.svg">
  <img src="./files/contributions-express.svg" alt="Each repo is a train. Merged pull requests ride in the windows, open ones wait on the platform." width="100%">
</picture>

<details>
<summary><b>All 23 pull requests, with what each one does</b></summary>
<br/>

16 of my changes have merged into [SQLFluff](https://github.com/sqlfluff/sqlfluff) (a SQL linter and formatter), [mycli](https://github.com/dbcli/mycli) (a MySQL command-line client), [Hadolint](https://github.com/hadolint/hadolint) (a Dockerfile linter) and [Black](https://github.com/psf/black) (a Python code formatter).

- **[SQLFluff: Spacing inside values · #9863](https://github.com/sqlfluff/sqlfluff/pull/9863)** — Stops the spacing rule from splitting values in Flink, Hive, Db2 and SOQL. In Hive, it turned `my-job` into `my - job`, which changes the setting.
- **[SQLFluff: Spark variables · #9909](https://github.com/sqlfluff/sqlfluff/pull/9909)** — Adds a `spark` style to the placeholder templater, so variables like `${var}` and `${env:VAR}` are filled in before parsing. Also fixes values for names with dots, which were ignored.
- **[SQLFluff: DuckDB `USING KEY` · #9873](https://github.com/sqlfluff/sqlfluff/pull/9873)** — Stops two layout rules from undoing each other's changes on recursive queries with `USING KEY`, which kept `fix` from settling.
- **[mycli: your own colours in history search · #2685](https://github.com/dbcli/mycli/pull/2685)** — Makes the history search preview use the `sql.*` colours from `.myclirc`, so queries look the same there as at the prompt.
- **[SQLFluff: Postgres prefix operators · #9853](https://github.com/sqlfluff/sqlfluff/pull/9853)** — Adds parsing for the `@`, `|/` and `||/` maths operators, and for `!!` in text search without a cast.
- **[SQLFluff: SparkSQL generated columns · #9852](https://github.com/sqlfluff/sqlfluff/pull/9852)** — Lets generated columns use any expression, such as `GENERATED ALWAYS AS (id + 1)`, instead of only function calls.
- **[Hadolint: false warnings in Bash heredocs · #1346](https://github.com/hadolint/hadolint/pull/1346)** — Checks a `RUN` heredoc that starts with `#!/usr/bin/env bash` as Bash. Before, it was checked as plain `sh`, which gave false warnings.
- **[Black: crash on several `# type: ignore` comments · #6063](https://github.com/psf/black/pull/6063)** — Fixes a crash with default options when removing redundant parentheses would put two `# type: ignore` comments on one line before brackets like `f(a)(b)`.
- **[Black: `await` lines one column too long · #6062](https://github.com/psf/black/pull/6062)** — Follows up #6058: fixes the same crash when `a, b = await (` is exactly one column over the limit, because Black measured the line before adding the parenthesis.
- **[Black: crash on long `await` assignments · #6058](https://github.com/psf/black/pull/6058)** — Fixes a crash with `--skip-magic-trailing-comma` on long lines like `a[0], b = await (c)`, where a second formatting pass gave different code than the first.
- **[SQLFluff: Case-insensitive ignore patterns in Rust · #9848](https://github.com/sqlfluff/sqlfluff/pull/9848)** — Makes the Rust engine respect the ignore-case option I added in #9760. Before, `parse` could read files that the Python engine skips.
- **[SQLFluff: `USING` to `ON` joins · #9771](https://github.com/sqlfluff/sqlfluff/pull/9771)** — Flags PostgreSQL and DuckDB joins that can't be safely rewritten with `ON`, instead of turning them into broken SQL.
- **[SQLFluff: Case-insensitive ignore patterns · #9760](https://github.com/sqlfluff/sqlfluff/pull/9760)** — Adds an option to ignore case in `.sqlfluffignore` patterns, for Windows and macOS, where `DATABASE/skip.sql` and `database/skip.sql` are usually the same file.
- **[SQLFluff: ClickHouse string values · #9772](https://github.com/sqlfluff/sqlfluff/pull/9772)** — Stops an automatic fix from removing the quotes around strings, which turned `DROP PARTITION 'JP'` into `DROP PARTITION JP`.
- **[SQLFluff: SparkSQL variable support · #9660](https://github.com/sqlfluff/sqlfluff/pull/9660)** — SQLFluff can now parse expressions like `WHERE bar IN ${foo}`. I also added regression tests to catch the fixer inserting `AS` inside a function call. [Why unchanged SQL can hide a parser bug](https://github.com/Malekhalifa/Malekhalifa/blob/main/notes/sparksql-variables.md)
- **[SQLFluff: URL-only comments · #9661](https://github.com/sqlfluff/sqlfluff/pull/9661)** — Teams can exempt standalone links from line-length checks while keeping the checks for prose and SQL. [How the rule handles templates and trailing comments](https://github.com/Malekhalifa/Malekhalifa/blob/main/notes/sqlfluff-url-comments.md)

Seven more pull requests are open and not merged yet.

- **[SQLFluff: Struct field aliases · #9922](https://github.com/sqlfluff/sqlfluff/pull/9922)** — Stops `fix` from removing a table alias that the query needs to read a struct field in Trino, Athena and Redshift.
- **[Hadolint: missing warning for unquoted arguments · #1351](https://github.com/hadolint/hadolint/pull/1351)** — Warns when an `ARG` without a default is used without quotes in a `RUN` command. Before, declaring the `ARG` hid the warning.
- **[Hadolint: false warnings for combined licenses · #1349](https://github.com/hadolint/hadolint/pull/1349)** — Accepts license labels such as `Apache-2.0 OR MIT`. Before, only a single license name was accepted, so valid labels gave a warning.
- **[Black: format selected lines in Vim · #6064](https://github.com/psf/black/pull/6064)** — Lets the Vim plugin format only the selected lines with `:'<,'>Black`. Before, `:Black` refused a range and always formatted the whole file.
- **[mycli: `--format` with `\G;` · #2684](https://github.com/dbcli/mycli/pull/2684)** — Keeps CSV, TSV and table output when a query run with `--execute` ends in `\G;`. The extra semicolon used to switch it to vertical output.
- **[marimo: relative imports in autoreload · #12585](https://github.com/marimo-team/marimo/pull/12585)** — Lets the Python notebook notice edits to files that a module loads with `from . import x`, so it marks the affected cells as stale. Absolute imports already worked.
- **[T3 Code: skills and MCP servers per thread · #64738](https://github.com/pingdotgg/t3code/pull/64738)** — Proposes a read-only list of the skills and MCP servers enabled for a thread, on web, desktop and mobile.

</details>
<!-- contributions:end -->

### <img src="./files/icon-qualitylab.svg" alt="QualityLab" width="22px" style="vertical-align: middle;" /> QualityLab

Final-year project at **ISET Rades**: a full-stack platform where a **six-step Agno + Gemini pipeline** profiles a PostgreSQL database, runs Statistical, Structural and Relational validators in parallel, deduplicates and ranks findings, and turns them into SQL **fix cards**. Nothing touches the source database until a human approves a card; approved SQL runs in a transactional **sandbox copy** and the pipeline can be re-run to verify the score. The Angular 21 front end ships signals, Tailwind, dark/light themes and **English / French / Arabic** i18n; Django 5 + DRF, Celery and Redis run the backend. 88 stored run reports, ~6.4 min average run.

[![Backend](https://img.shields.io/badge/backend-Django%205%20%2B%20DRF-0c4b33?logo=django&logoColor=white)](https://github.com/Malekhalifa/QualityLab-API) [![Frontend](https://img.shields.io/badge/frontend-Angular%2021-dd0031?logo=angular&logoColor=white)](https://github.com/Malekhalifa/QualityLab-UI) [![Pipeline](https://img.shields.io/badge/pipeline-6%20steps-1fa58f)](https://github.com/Malekhalifa/QualityLab-API#the-pipeline)

### My development setup

I use Claude Code, Codex and OpenCode in T3 Code on an 8 GB M1 MacBook Air.

<!-- usage-badges:start -->
<img src="./files/pixel-tokens-30d-sm.svg" alt="6.71B tokens in the last 30 days" /> <img src="./files/pixel-api-30d-sm.svg" alt="$1,785 API-equivalent in the last 30 days" /> <img src="./files/pixel-streak-sm.svg" alt="8-day active streak" />
<!-- usage-badges:end -->

<img src="./files/claude-code-badge.svg" alt="Claude Code" /> <img src="./files/codex-badge.svg" alt="Codex" /> <img src="./files/opencode-badge.svg" alt="OpenCode" /> ![Python](https://img.shields.io/badge/Python-14354C.svg?logo=python&logoColor=white) ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6.svg?logo=typescript&logoColor=white) ![PHP](https://img.shields.io/badge/PHP-777BB4.svg?logo=php&logoColor=white)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./files/token-card-dark.svg">
  <img src="./files/token-card.svg" alt="Token factory: total tokens in the last 30 days, a lit window for each active day, and one silo per tool filled to its share." width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./files/token-tokens-dark.svg">
  <img src="./files/token-tokens.svg" alt="Token city: one building per day for the last 30 days, taller with more tokens, with floors coloured by tool. Days off are parks." width="100%">
</picture>

<!-- usage:start -->
<sub>Last 30 days from T3 Code's usage scan (Dec 4, 2026 – Jan 2, 2027 UTC): 6.71B tokens across Claude Code, Codex and OpenCode; $1,785 API-equivalent and ≈$11.3K cache-read savings. 19 active days · 8-day streak.</sub>

<sub>Top models: DeepSeek V4.1 Flash 4.06B · Claude Opus 5 6 1.77B · GPT-6.3 Astra 469M · GPT-6 Luna 164M · Claude Sonnet 5 6 127M.</sub>
<!-- usage:end -->

### 🗺 Tech &amp; Interests Map

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./files/tech-map-dark.svg">
  <img src="./files/tech-map.svg" alt="Island map: data engineering, agent engineering, full-stack, quant research, MacBook Air M1 and CS at ISET Rades, all linked to one harbour." width="100%">
</picture>

<sub>Daily driver: MacBook Air M1 · 8 GB unified memory · 4P + 4E cores · 7-core GPU · 256 GB SSD · 2560×1600 Retina · macOS 27.2.1.</sub>

### Project Shelf

<!-- github-stats:start -->
14 public repos · 7 stars · 1763 contributions in the last year.
<!-- github-stats:end -->

| ⚡️ | Project | ⚡️ | Project | ⚡️ | Project |
| :--: | :--: | :--: | :--: | :--: | :--: |
| <img src="./files/icon-sift.svg" alt="Sift" width="32" /> | [`sift`](https://github.com/Malekhalifa/sift) | <img src="./files/icon-qualitylab.svg" alt="QualityLab API" width="32" /> | [`QualityLab API`](https://github.com/Malekhalifa/QualityLab-API) | <img src="./files/icon-qualitylab-ui.svg" alt="QualityLab UI" width="32" /> | [`QualityLab UI`](https://github.com/Malekhalifa/QualityLab-UI) |
| <img src="./files/icon-hubble.svg" alt="HubbleMind" width="32" /> | [`HubbleMind`](https://github.com/Malekhalifa/dynamic-data-visualization-platform) | <img src="./files/icon-techstore.svg" alt="TechStore" width="32" /> | [`TechStore`](https://github.com/Malekhalifa/e-commerce-symfony) | <img src="./files/icon-training.svg" alt="Training Platform" width="32" /> | [`Training Platform`](https://github.com/Tayss1r/Training_Platform) |

**HubbleMind** — SQL query → results grid or zoomable bar / line / pie chart; Angular 19, Chart.js, Tailwind. [Live demo](https://dynamic-data-visualization-platform.vercel.app) · **TechStore** — Symfony 7.2 shop with catalog, cart, orders and admin. · **Training Platform** — team project with courses, enrollment and roles (Symfony 7.2). · **[t3code](https://github.com/Malekhalifa/t3code)** — fork of T3 Code, the app this agent workflow runs through.

<p align="center">
  <a href="https://www.linkedin.com/in/khalifa-malek"><img src="https://img.shields.io/badge/LinkedIn-khalifa--malek-0A66C2?logo=linkedin&logoColor=white" alt="LinkedIn" /></a>
  <a href="mailto:malek.khalifa321@gmail.com"><img src="https://img.shields.io/badge/Email-malek.khalifa321%40gmail.com-EA4335?logo=gmail&logoColor=white" alt="Email" /></a>
  <a href="https://github.com/Malekhalifa"><img src="https://img.shields.io/badge/GitHub-Malekhalifa-181717?logo=github&logoColor=white" alt="GitHub" /></a>
</p>

<br/>
<h1 align='center'><i>Work-Life Balance</i></h1>
