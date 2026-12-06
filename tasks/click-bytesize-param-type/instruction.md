# Add a `click.ByteSize` parameter type

CLI tools frequently accept sizes like `--max-upload 25MB`. Add a new parameter
type `click.ByteSize` to click so these values are converted to an integer
number of bytes.

## Requirements

1. `click.ByteSize` must be importable from the top-level `click` package and
   be usable as `type=click.ByteSize()` on options and arguments.
2. Accepted input: a non-negative integer or decimal number, optional
   whitespace, and an optional unit. Units are case-insensitive:
   * no unit, `B` -> bytes
   * `KB`, `MB`, `GB`, `TB` -> powers of **1000**
   * `KiB`, `MiB`, `GiB`, `TiB` -> powers of **1024**
3. The result is always an `int` (truncate fractional bytes, e.g. `1.5KB` -> `1500`).
4. An `int` value passed directly (for example from `default=`) is returned unchanged.
5. `ByteSize(min=None, max=None)` accepts optional inclusive bounds in bytes.
   Values outside the bounds fail.
6. Any invalid value (unknown unit, empty string, negative number, garbage) must
   produce a normal click usage error (exit code 2), not a traceback.
7. The type's `name` must be `"bytesize"`.
