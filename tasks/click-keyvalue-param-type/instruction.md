# Add a `click.KeyValue` parameter type

Many CLIs accept repeated `--set key=value` flags (e.g. `--label env=prod
--label tier=web`). Add a `click.KeyValue` parameter type for this.

## Requirements

1. `click.KeyValue(value_type=None, separator="=")` is importable from the
   top-level `click` package.
2. Converting `"KEY=VALUE"` returns the tuple `(key, value)`.
   * Split on the **first** separator only: `"url=a=b"` -> `("url", "a=b")`.
   * Leading/trailing whitespace around the key is stripped.
   * The value may be empty: `"k="` -> `("k", "")`.
3. `value_type` accepts anything click accepts as `type=` (e.g. `int`,
   `click.INT`, `click.Choice([...])`); the value part is converted with it and
   conversion errors surface as normal click usage errors. Default is string.
4. A missing separator or an empty key is a usage error (exit code 2).
5. A custom `separator` (e.g. `":"`) must be honoured.
6. With `multiple=True`, `dict(values)` must give the expected mapping.
