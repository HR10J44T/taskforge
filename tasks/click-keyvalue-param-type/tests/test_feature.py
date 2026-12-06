import click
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
