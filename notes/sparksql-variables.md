# When a SQL fixer passes a test by doing nothing

I worked on [SQLFluff’s SparkSQL variable support](https://github.com/sqlfluff/sqlfluff/pull/9660). A user could set a variable successfully, only to get lexer and parser errors when they used it in the next statement.

```sql
SET foo = (1, 3);

SELECT *
FROM t
WHERE bar IN ${foo};
```

Spark substitutes the value at runtime. SQLFluff sees the source text, so its parser needs to recognize the placeholder without knowing what the variable contains.

## Where a token ends matters

I added a lexer rule for standalone variables and a separate rule for names that contain them. In `FROM t_${sfx}`, the whole name belongs together. Splitting it after `t_` gives the parser a chance to interpret the suffix as an alias.

Databricks inherits the SparkSQL dialect and already recognizes `${foo}` as a pipeline parameter. I put the more specific Databricks matcher first so the new Spark rule wouldn't swallow those parameters.

## The missing assertion

Consider `SELECT ${f}(a)`. If the parser mistakes the argument list for an alias, a formatting rule might insert `AS` between the function name and its arguments. Checking that the fixer leaves the input unchanged seems like a good regression test.

There's a catch. The fixer can skip SQL it can't parse. An unchanged string alone would let the original parser failure pass.

For supported expressions, the [regression tests](https://github.com/sqlfluff/sqlfluff/blob/21d6547ddf0b1088584e4384cc12b79184a96187/test/dialects/sparksql_test.py) check both conditions in order. Here's the simplified version using SQLFluff's public API.

```python
import sqlfluff

sql = "SELECT ${f}(a)\n"
for dialect in ("sparksql", "databricks"):
    sqlfluff.parse(sql, dialect=dialect)  # Raises on a parse failure.
    assert sqlfluff.fix(sql, dialect=dialect, rules=["AL01", "AL02"]) == sql
```

For a placeholder like `FROM t ${where_clause}`, the variable could expand into an entire clause. There the narrower promise makes sense. The alias rules should leave it alone even when the parser can't determine its role.

[See the merged change](https://github.com/sqlfluff/sqlfluff/commit/21d6547ddf0b1088584e4384cc12b79184a96187) · [Back to my profile](https://github.com/Malekhalifa)
