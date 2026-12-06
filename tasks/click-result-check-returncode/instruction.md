# Add `Result.check_returncode()` to `click.testing`

Tests written with `CliRunner` often repeat `assert result.exit_code == 0,
result.output`. Add a helper on `click.testing.Result`.

## Requirements

1. New method `Result.check_returncode(expected=0)`.
2. If `result.exit_code == expected` it returns the same `Result` object (so it
   can be chained: `runner.invoke(cli).check_returncode().output`).
3. Otherwise it raises `AssertionError`. The message must contain:
   * the actual exit code and the expected exit code,
   * the captured `output`,
   * `repr()` of `result.exception` when an exception other than `SystemExit`
     was raised.
4. Works for non-zero expectations, e.g. `check_returncode(2)` for usage errors.
