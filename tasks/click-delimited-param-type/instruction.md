# Add a `click.Delimited` parameter type

Users often want `--ports 80,443,8080` instead of repeating an option. Add a
`click.Delimited` parameter type.

## Requirements

1. `click.Delimited(item_type=None, sep=",", allow_empty=False)` is importable
   from the top-level `click` package.
2. The input string is split on `sep`; every item is whitespace-stripped and
   converted with `item_type` (anything accepted by `type=`; default string).
   The result is a **tuple** in input order.
3. Empty items (e.g. `"1,,2"` or a trailing comma) are a usage error by default.
   With `allow_empty=True` they are silently dropped.
4. If an item fails conversion, the error message must state the **1-based
   position** of the failing item, in the form `Item <n>`, e.g. `Item 2`, and
   the command exits with code 2.
5. A list/tuple passed directly (e.g. as `default=`) has each element converted.
