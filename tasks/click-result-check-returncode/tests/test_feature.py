import click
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
