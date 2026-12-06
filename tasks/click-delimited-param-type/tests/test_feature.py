import click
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
