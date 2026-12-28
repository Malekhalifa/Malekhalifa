# How much of a SQL comment should a linter ignore?

A long URL is awkward to wrap. Breaking it across two comment lines can make it impossible to click. But disabling every comment length check lets long explanations slip through too.

In [SQLFluff #9661](https://github.com/sqlfluff/sqlfluff/pull/9661), I added an opt-in exception to LT05, the long-line rule. It defaults to off. Here’s the setting for `.sqlfluff`.

```ini
[sqlfluff:rules:layout.long_lines]
ignore_url_comment_lines = True
```

Suppose each of these lines exceeds the configured limit.

```sql
-- https://example.com/docs/query-plans/performance
-- See https://example.com/docs/query-plans/performance
SELECT 1; -- https://example.com/docs/query-plans/performance
```

Only the first line gets the exception. The second contains prose. The third contains executable SQL.

## Why the regex was only part of the fix

SQLFluff already knows which pieces of a file are inline comments. I used that information to strip one dialect-specific comment prefix and check the entire remaining text for a single `scheme://...` URL. That also handles MySQL's `#` and Snowflake's `//`.

The third example shows why a full match still isn't enough. Its **comment** contains only a URL, but its **line** contains a query. So the rule also checks that the comment occupies the whole line apart from whitespace.

Templates add another wrinkle. A Jinja tag can disappear during rendering, leaving a URL alone on a line that originally contained other text. The rule checks the literal comment against both the source line and the rendered line before dropping a violation.

The [test cases](https://github.com/sqlfluff/sqlfluff/blob/999d11129bedd32fb8ddd519915098203abf1005/test/fixtures/rules/std_rule_cases/LT05.yml) cover these boundaries, including two URLs in one comment and Jinja whitespace trimming. One useful case is a file with Jinja elsewhere. An unrelated template tag shouldn't disqualify a perfectly ordinary link.

[See the merged change](https://github.com/sqlfluff/sqlfluff/commit/999d11129bedd32fb8ddd519915098203abf1005) · [Back to my profile](https://github.com/Malekhalifa)
