from datetime import timedelta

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
