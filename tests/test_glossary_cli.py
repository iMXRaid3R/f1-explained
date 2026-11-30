import json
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


def test_cli_why_pit_reads_gaps_from_intervals(capsys, data_dir):
    # NOR led at the start of lap 35 with VER 1.2s behind (fixture data), so no flags needed.
    args = ["why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "35",
            "--data-dir", str(data_dir)]
    assert main(args) == 0
    out = capsys.readouterr().out
    assert "Defence: the car behind was 1.2s back" in out
    assert "Undercut" not in out


def test_cli_gap_flag_overrides_intervals(capsys, data_dir):
    args = ["why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "35",
            "--gap-behind", "9", "--data-dir", str(data_dir)]
    assert main(args) == 0
    assert "Defence" not in capsys.readouterr().out


def test_cli_why_pit_without_intervals_still_works(capsys, data_dir, tmp_path):
    for name in ("sessions", "drivers", "stints", "pit"):  # everything except laps/intervals
        (tmp_path / f"{name}.json").write_text((data_dir / f"{name}.json").read_text())
    args = ["why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "14",
            "--data-dir", str(tmp_path)]
    assert main(args) == 0
    captured = capsys.readouterr()
    assert "Tyre wear" in captured.out
    assert "note: no gap data" in captured.err


def test_cli_bad_data_row_gives_clean_error(capsys, data_dir, tmp_path):
    for name in ("sessions", "drivers", "pit"):
        (tmp_path / f"{name}.json").write_text((data_dir / f"{name}.json").read_text())
    (tmp_path / "stints.json").write_text(
        '[{"session_key": 1001, "driver_number": 4, "stint_number": 1, "lap_start": null}]'
    )
    code = main(["explain", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--data-dir", str(tmp_path)])
    assert code == 1
    assert "error: Data row is missing 'lap_start'" in capsys.readouterr().err


def test_cli_unknown_driver_returns_error(capsys, data_dir):
    code = main(["explain", "--year", "2024", "--race", "Monza", "--driver", "ZZZ", "--data-dir", str(data_dir)])
    assert code == 1
    assert "error:" in capsys.readouterr().err


def test_cli_glossary_listing(capsys):
    assert main(["glossary"]) == 0
    assert "undercut" in capsys.readouterr().out


def test_glossary_has_terms_the_race_story_uses():
    from f1explained.glossary import lookup
    assert lookup("red flag")[0] == "red flag"
    assert lookup("inters")[0] == "intermediate"
    assert lookup("DNS")[0] == "dnf"


def test_cli_explain_on_a_cancelled_race_says_so(capsys, data_dir):
    code = main(["explain", "--year", "2024", "--race", "Japan", "--driver", "NOR", "--data-dir", str(data_dir)])
    assert code == 1
    assert "That race was cancelled" in capsys.readouterr().err


def test_cli_explain_on_an_upcoming_race_says_so(capsys, tmp_path):
    sessions = [{"session_key": 1, "session_name": "Race", "year": 2099, "country_name": "Qatar",
                 "location": "Lusail", "date_start": "2099-11-29T16:00:00+00:00", "date_end": "2099-11-29T18:00:00+00:00"}]
    (tmp_path / "sessions.json").write_text(json.dumps(sessions))
    code = main(["explain", "--year", "2099", "--race", "Qatar", "--driver", "NOR", "--data-dir", str(tmp_path)])
    assert code == 1
    assert "That race hasn't happened yet (it starts 2099-11-29)" in capsys.readouterr().err
