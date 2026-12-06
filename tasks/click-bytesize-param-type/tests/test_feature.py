import click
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
