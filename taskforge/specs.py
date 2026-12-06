"""Task specifications for pallets/click.

Each spec is the single source of truth for one task. It declares:
  * instruction   - the requirement document the agent sees (instruction.md)
  * reference     - source edits implementing the feature (becomes solution patch)
  * decoy         - a plausible-but-wrong implementation (mutation probe; must be rejected)
  * tests         - hidden feature tests (fail_to_pass)

Edits are (path, anchor, text, mode) where mode is "after" (insert text after the
unique anchor) or "append" (append text to end of file; anchor ignored).
The pipeline refuses to apply an edit whose anchor is missing or not unique, so a
spec can never silently drift against a different baseline.
"""

TYPES_EXPORT_ANCHOR = "from .types import UUID as UUID\n"
RESULT_ANCHOR = '''        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
'''


def _export(name):
    return ("src/click/__init__.py", TYPES_EXPORT_ANCHOR, f"from .types import {name} as {name}\n", "after")


# ---------------------------------------------------------------------------
# 1. ByteSize: human-readable sizes -> int bytes (decimal vs binary units)
# ---------------------------------------------------------------------------
_BYTESIZE_IMPL = '''

class ByteSize(ParamType[int, t.Any]):
    """Convert a human readable size such as ``10``, ``1.5KB`` or ``2MiB`` into
    an integer number of bytes. Decimal units (KB, MB, GB, TB) are powers of
    1000, binary units (KiB, MiB, GiB, TiB) are powers of 1024. Units are case
    insensitive and a trailing ``B``/``b`` alone means bytes.

    .. versionadded:: 8.6
    """

    name = "bytesize"
    _UNITS = {
        "": 1, "b": 1,
        "kb": 1000, "mb": 1000**2, "gb": 1000**3, "tb": 1000**4,
        "kib": 1024, "mib": 1024**2, "gib": 1024**3, "tib": 1024**4,
    }

    def __init__(self, min: int | None = None, max: int | None = None) -> None:
        self.min = min
        self.max = max

    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> int:
        import re

        if isinstance(value, int) and not isinstance(value, bool):
            result = value
        else:
            m = re.fullmatch(r"\\s*(\\d+(?:\\.\\d+)?)\\s*([A-Za-z]*)\\s*", str(value))
            unit = m.group(2).lower() if m else None
            if m is None or unit not in self._UNITS:
                self.fail(
                    _("{value!r} is not a valid byte size.").format(value=value),
                    param,
                    ctx,
                )
            result = int(float(m.group(1)) * self._UNITS[unit])
        if result < 0 or (self.min is not None and result < self.min) or (
            self.max is not None and result > self.max
        ):
            self.fail(
                _("{value} bytes is out of the allowed range.").format(value=result),
                param,
                ctx,
            )
        return result

    def __repr__(self) -> str:
        return "BYTESIZE"
'''

BYTESIZE = {
    "id": "click-bytesize-param-type",
    "title": "Add a ByteSize parameter type",
    "difficulty": "medium",
    "tags": ["param-type", "parsing", "units"],
    "instruction": """# Add a `click.ByteSize` parameter type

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
""",
    "reference": [("src/click/types.py", None, _BYTESIZE_IMPL, "append"), _export("ByteSize")],
    "decoy": [
        ("src/click/types.py", None, _BYTESIZE_IMPL.replace('"kb": 1000, "mb": 1000**2, "gb": 1000**3, "tb": 1000**4',
                                                       '"kb": 1024, "mb": 1024**2, "gb": 1024**3, "tb": 1024**4'), "append"),
        _export("ByteSize"),
    ],
    "decoy_description": "Treats decimal units (KB/MB) as binary (1024-based), a common real-world mistake.",
    "tests": '''import click
import pytest
from click.testing import CliRunner


def _run(args, **kw):
    @click.command()
    @click.option("--size", type=click.ByteSize(**kw))
    def cli(size):
        click.echo(repr(size))

    return CliRunner().invoke(cli, args)


@pytest.mark.parametrize(
    "raw,expected",
    [("0", 0), ("512", 512), ("10B", 10), ("1KB", 1000), ("1kb", 1000),
     ("2MB", 2_000_000), ("1GB", 10**9), ("1KiB", 1024), ("3MiB", 3 * 1024**2),
     ("1.5KB", 1500), ("1 GiB", 1024**3)],
)
def test_valid_sizes(raw, expected):
    result = _run(["--size", raw])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(expected)


@pytest.mark.parametrize("raw", ["", "abc", "10XB", "-5", "1.2.3MB"])
def test_invalid_sizes_are_usage_errors(raw):
    result = _run(["--size", raw])
    assert result.exit_code == 2
    assert result.exception is None or isinstance(result.exception, SystemExit)


def test_bounds():
    assert _run(["--size", "1KB"], max=1000).exit_code == 0
    assert _run(["--size", "1KiB"], max=1000).exit_code == 2
    assert _run(["--size", "10"], min=100).exit_code == 2


def test_int_passthrough_and_name():
    t = click.ByteSize()
    assert t.convert(4096, None, None) == 4096
    assert t.name == "bytesize"
    assert isinstance(t.convert("1.9B", None, None), int)
''',
}

# ---------------------------------------------------------------------------
# 2. Duration: compound durations -> datetime.timedelta
# ---------------------------------------------------------------------------
_DURATION_IMPL = '''

class Duration(ParamType["datetime.timedelta", t.Any]):
    """Convert compound durations such as ``90s``, ``1h30m`` or ``2d 4h`` into a
    :class:`datetime.timedelta`. Supported units: ``w``, ``d``, ``h``, ``m``,
    ``s``, ``ms``. Each unit may appear at most once and units must be in
    descending order.

    .. versionadded:: 8.6
    """

    name = "duration"
    _ORDER = ["w", "d", "h", "m", "s", "ms"]

    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> t.Any:
        import re
        from datetime import timedelta

        if isinstance(value, timedelta):
            return value
        text = str(value).replace(" ", "").lower()
        parts = re.findall(r"(\\d+)(ms|w|d|h|m|s)", text)
        if not text or "".join(n + u for n, u in parts) != text:
            self.fail(_("{value!r} is not a valid duration.").format(value=value), param, ctx)
        positions = [self._ORDER.index(u) for _n, u in parts]
        if positions != sorted(set(positions)):
            self.fail(
                _("{value!r} has repeated or out-of-order units.").format(value=value),
                param,
                ctx,
            )
        kw = {"w": "weeks", "d": "days", "h": "hours", "m": "minutes", "s": "seconds", "ms": "milliseconds"}
        return timedelta(**{kw[u]: int(n) for n, u in parts})

    def __repr__(self) -> str:
        return "DURATION"
'''

DURATION = {
    "id": "click-duration-param-type",
    "title": "Add a Duration parameter type",
    "difficulty": "medium",
    "tags": ["param-type", "parsing", "datetime"],
    "instruction": """# Add a `click.Duration` parameter type

Add a parameter type `click.Duration` that parses compound, human-written
durations (for example `--timeout 1h30m`) into `datetime.timedelta` objects.

## Requirements

1. `click.Duration` is importable from the top-level `click` package and usable
   as `type=click.Duration()`.
2. A duration is one or more `<integer><unit>` components. Units:
   `w` (weeks), `d` (days), `h` (hours), `m` (minutes), `s` (seconds),
   `ms` (milliseconds). Units are case-insensitive and spaces between
   components are allowed (`"2d 4h"`).
3. Each unit may appear **at most once** and components must be in
   **descending order** (`1h30m` is valid; `30m1h` and `1m1m` are invalid).
4. A bare number without unit, an empty string, unknown units or any other
   text is invalid.
5. Invalid values produce a click usage error (exit code 2).
6. A `datetime.timedelta` passed directly (e.g. as `default=`) is returned unchanged.
7. The type's `name` is `"duration"`.
""",
    "reference": [("src/click/types.py", None, _DURATION_IMPL, "append"), _export("Duration")],
    "decoy": [
        ("src/click/types.py", None, _DURATION_IMPL.replace("if positions != sorted(set(positions)):", "if False:"), "append"),
        _export("Duration"),
    ],
    "decoy_description": "Parses components correctly but never enforces the uniqueness / descending-order rule.",
    "tests": '''from datetime import timedelta

import click
import pytest
from click.testing import CliRunner


def _run(raw):
    @click.command()
    @click.option("--t", type=click.Duration())
    def cli(t):
        click.echo(int(t.total_seconds() * 1000))

    return CliRunner().invoke(cli, ["--t", raw])


@pytest.mark.parametrize(
    "raw,ms",
    [("90s", 90_000), ("1h30m", 5_400_000), ("2d 4h", (48 + 4) * 3_600_000),
     ("1w", 7 * 86_400_000), ("250ms", 250), ("1M", 60_000), ("1h1m1s1ms", 3_661_001)],
)
def test_valid(raw, ms):
    result = _run(raw)
    assert result.exit_code == 0, result.output
    assert int(result.output) == ms


@pytest.mark.parametrize("raw", ["", "10", "5y", "h", "1h30", "abc"])
def test_invalid_syntax(raw):
    assert _run(raw).exit_code == 2


@pytest.mark.parametrize("raw", ["30m1h", "1m1m", "5s2d"])
def test_order_and_uniqueness_rules(raw):
    assert _run(raw).exit_code == 2


def test_passthrough_and_name():
    d = click.Duration()
    assert d.convert(timedelta(seconds=3), None, None) == timedelta(seconds=3)
    assert d.name == "duration"
''',
}

# ---------------------------------------------------------------------------
# 3. KeyValue: "key=value" pairs, works with multiple=True to build a dict
# ---------------------------------------------------------------------------
_KEYVALUE_IMPL = '''

class KeyValue(ParamType["tuple[str, t.Any]", t.Any]):
    """Parse ``KEY=VALUE`` into a ``(key, value)`` tuple. The value is split on
    the first ``=`` and converted with ``value_type``. Combined with
    ``multiple=True`` the result can be passed straight to ``dict()``.

    .. versionadded:: 8.6
    """

    name = "key=value"

    def __init__(self, value_type: t.Any = None, separator: str = "=") -> None:
        self.value_type = convert_type(value_type)
        self.separator = separator

    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> t.Any:
        if isinstance(value, tuple) and len(value) == 2:
            return value
        key, sep, raw = str(value).partition(self.separator)
        key = key.strip()
        if not sep or not key:
            self.fail(
                _("{value!r} is not in KEY{sep}VALUE form.").format(value=value, sep=self.separator),
                param,
                ctx,
            )
        return key, self.value_type.convert(raw, param, ctx)

    def __repr__(self) -> str:
        return f"KeyValue({self.value_type!r})"
'''

KEYVALUE = {
    "id": "click-keyvalue-param-type",
    "title": "Add a KeyValue parameter type with typed values",
    "difficulty": "medium",
    "tags": ["param-type", "composition", "multiple"],
    "instruction": """# Add a `click.KeyValue` parameter type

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
""",
    "reference": [("src/click/types.py", None, _KEYVALUE_IMPL, "append"), _export("KeyValue")],
    "decoy": [
        ("src/click/types.py", None, _KEYVALUE_IMPL.replace(
            "key, sep, raw = str(value).partition(self.separator)",
            "key, sep, raw = str(value).rpartition(self.separator)"), "append"),
        _export("KeyValue"),
    ],
    "decoy_description": "Splits on the last separator instead of the first (breaks values containing '=').",
    "tests": '''import click
import pytest
from click.testing import CliRunner


def _cli(**kw):
    @click.command()
    @click.option("--set", "pairs", type=click.KeyValue(**kw), multiple=True)
    def cli(pairs):
        click.echo(repr(dict(pairs)))

    return cli


def test_basic_multiple_to_dict():
    r = CliRunner().invoke(_cli(), ["--set", "env=prod", "--set", " tier =web"])
    assert r.exit_code == 0, r.output
    assert r.output.strip() == repr({"env": "prod", "tier": "web"})


def test_split_on_first_separator_and_empty_value():
    r = CliRunner().invoke(_cli(), ["--set", "url=a=b", "--set", "k="])
    assert r.exit_code == 0, r.output
    assert r.output.strip() == repr({"url": "a=b", "k": ""})


def test_typed_values():
    r = CliRunner().invoke(_cli(value_type=int), ["--set", "port=8080"])
    assert r.output.strip() == repr({"port": 8080})
    r = CliRunner().invoke(_cli(value_type=int), ["--set", "port=http"])
    assert r.exit_code == 2


def test_choice_value_type():
    cli = _cli(value_type=click.Choice(["a", "b"]))
    assert CliRunner().invoke(cli, ["--set", "x=a"]).exit_code == 0
    assert CliRunner().invoke(cli, ["--set", "x=c"]).exit_code == 2


@pytest.mark.parametrize("raw", ["novalue", "=x", "  =x"])
def test_invalid(raw):
    assert CliRunner().invoke(_cli(), ["--set", raw]).exit_code == 2


def test_custom_separator():
    r = CliRunner().invoke(_cli(separator=":"), ["--set", "a:1=2"])
    assert r.output.strip() == repr({"a": "1=2"})
''',
}

# ---------------------------------------------------------------------------
# 4. Delimited: one argument -> tuple of typed items (composite interaction)
# ---------------------------------------------------------------------------
_DELIMITED_IMPL = '''

class Delimited(ParamType["tuple[t.Any, ...]", t.Any]):
    """Split a single value on ``sep`` and convert every item with
    ``item_type``, returning a tuple. Items are whitespace-stripped and empty
    items are rejected unless ``allow_empty`` is set, in which case they are
    dropped.

    .. versionadded:: 8.6
    """

    def __init__(self, item_type: t.Any = None, sep: str = ",", allow_empty: bool = False) -> None:
        self.item_type = convert_type(item_type)
        self.sep = sep
        self.allow_empty = allow_empty
        self.name = f"{self.item_type.name}{sep}..."

    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> t.Any:
        if isinstance(value, (list, tuple)):
            items = list(value)
        else:
            items = [part.strip() for part in str(value).split(self.sep)]
        out = []
        for index, item in enumerate(items):
            if item == "":
                if self.allow_empty:
                    continue
                self.fail(_("Item {index} is empty.").format(index=index + 1), param, ctx)
            try:
                out.append(self.item_type.convert(item, param, ctx))
            except BadParameter as e:
                self.fail(
                    _("Item {index} ({item!r}): {message}").format(
                        index=index + 1, item=item, message=e.message
                    ),
                    param,
                    ctx,
                )
        return tuple(out)

    def __repr__(self) -> str:
        return f"Delimited({self.item_type!r}, sep={self.sep!r})"
'''

DELIMITED = {
    "id": "click-delimited-param-type",
    "title": "Add a Delimited list parameter type with per-item errors",
    "difficulty": "medium",
    "tags": ["param-type", "composition", "error-reporting"],
    "instruction": """# Add a `click.Delimited` parameter type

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
""",
    "reference": [("src/click/types.py", None, _DELIMITED_IMPL, "append"), _export("Delimited")],
    "decoy": [
        ("src/click/types.py", None, _DELIMITED_IMPL.replace("index=index + 1, item=item", "index=index, item=item"), "append"),
        _export("Delimited"),
    ],
    "decoy_description": "Reports 0-based item positions in errors (off-by-one).",
    "tests": '''import click
import pytest
from click.testing import CliRunner


def _run(args, **kw):
    @click.command()
    @click.option("--v", type=click.Delimited(**kw))
    def cli(v):
        click.echo(repr(v))

    return CliRunner().invoke(cli, args)


def test_strings_default():
    r = _run(["--v", "a, b ,c"])
    assert r.exit_code == 0, r.output
    assert r.output.strip() == repr(("a", "b", "c"))


def test_typed_items_and_custom_sep():
    r = _run(["--v", "80;443;8080"], item_type=int, sep=";")
    assert r.output.strip() == repr((80, 443, 8080))


def test_error_names_failing_position():
    r = _run(["--v", "1,x,3"], item_type=int)
    assert r.exit_code == 2
    assert "Item 2" in r.output


@pytest.mark.parametrize("raw", ["1,,2", "1,2,"])
def test_empty_items_rejected(raw):
    assert _run(["--v", raw], item_type=int).exit_code == 2


def test_allow_empty_drops_items():
    r = _run(["--v", "1,,2,"], item_type=int, allow_empty=True)
    assert r.output.strip() == repr((1, 2))


def test_sequence_default_converted():
    @click.command()
    @click.option("--v", type=click.Delimited(int), default=["1", "2"])
    def cli(v):
        click.echo(repr(v))

    assert CliRunner().invoke(cli, []).output.strip() == repr((1, 2))
''',
}

# ---------------------------------------------------------------------------
# 5. Result.check_returncode(): testing-API feature (different module + behaviour)
# ---------------------------------------------------------------------------
_CHECK_IMPL = '''
    def check_returncode(self, expected: int = 0) -> Result:
        """Raise :exc:`AssertionError` if :attr:`exit_code` is not ``expected``.

        The error message contains the actual and expected exit codes, the
        captured output and, if one was raised, the exception. Returns the
        result itself so calls can be chained.

        .. versionadded:: 8.6
        """
        if self.exit_code != expected:
            details = [
                f"exit code {self.exit_code} (expected {expected})",
                "output:",
                self.output,
            ]
            if self.exception is not None and not isinstance(self.exception, SystemExit):
                details.append(f"exception: {self.exception!r}")
            raise AssertionError("\\n".join(details))
        return self
'''

CHECK_RETURNCODE = {
    "id": "click-result-check-returncode",
    "title": "Add Result.check_returncode() to the testing API",
    "difficulty": "easy",
    "tags": ["testing-api", "developer-experience"],
    "instruction": """# Add `Result.check_returncode()` to `click.testing`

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
""",
    "reference": [("src/click/testing.py", RESULT_ANCHOR, _CHECK_IMPL, "after")],
    "decoy": [("src/click/testing.py", RESULT_ANCHOR,
               _CHECK_IMPL.replace("if self.exit_code != expected:", "if self.exception is not None and self.exit_code != expected:"), "after")],
    "decoy_description": "Only fails when an exception was captured, missing plain non-zero exits like ctx.exit(3).",
    "tests": '''import click
import pytest
from click.testing import CliRunner


@click.command()
@click.option("--code", type=int, default=0)
@click.option("--boom", is_flag=True)
def cli(code, boom):
    click.echo("hello-output")
    if boom:
        raise RuntimeError("kaboom")
    click.get_current_context().exit(code)


def test_success_returns_self_for_chaining():
    r = CliRunner().invoke(cli, [])
    assert r.check_returncode() is r
    assert r.check_returncode().output.strip() == "hello-output"


def test_plain_nonzero_exit_raises_with_codes_and_output():
    r = CliRunner().invoke(cli, ["--code", "3"])
    with pytest.raises(AssertionError) as e:
        r.check_returncode()
    msg = str(e.value)
    assert "3" in msg and "0" in msg and "hello-output" in msg


def test_expected_nonzero():
    r = CliRunner().invoke(cli, ["--code", "nope"])
    assert r.check_returncode(2) is r
    with pytest.raises(AssertionError):
        CliRunner().invoke(cli, []).check_returncode(2)


def test_exception_included():
    r = CliRunner().invoke(cli, ["--boom"])
    with pytest.raises(AssertionError) as e:
        r.check_returncode()
    assert "kaboom" in str(e.value)
''',
}

SPECS = [BYTESIZE, DURATION, KEYVALUE, DELIMITED, CHECK_RETURNCODE]
