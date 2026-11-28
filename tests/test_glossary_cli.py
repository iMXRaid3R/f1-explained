import pytest

from f1explained.cli import main
from f1explained.glossary import lookup


def test_glossary_alias_lookup():
    term, definition = lookup("Tyre")
    assert term == "compound" and "rubber" in definition


def test_glossary_unknown_term_suggests():
    with pytest.raises(KeyError) as exc:
        lookup("undercu")
    assert "undercut" in exc.value.args[0]


def test_cli_explain(capsys, data_dir):
    code = main(["explain", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--data-dir", str(data_dir)])
    out = capsys.readouterr().out
    assert code == 0
    assert "two-stop" in out


def test_cli_why_pit(capsys, data_dir):
    args = ["why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "14",
            "--gap-ahead", "1.5", "--data-dir", str(data_dir)]
    assert main(args) == 0
    assert "Undercut" in capsys.readouterr().out


def test_cli_unknown_driver_returns_error(capsys, data_dir):
    code = main(["explain", "--year", "2024", "--race", "Monza", "--driver", "ZZZ", "--data-dir", str(data_dir)])
    assert code == 1
    assert "error:" in capsys.readouterr().err


def test_cli_glossary_listing(capsys):
    assert main(["glossary"]) == 0
    assert "undercut" in capsys.readouterr().out
