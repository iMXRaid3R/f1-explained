"""Checks against real OpenF1 responses for the 2024 Italian GP (session 9590), saved offline
by scripts/capture_monza_2024.py. The synthetic fixtures cover edge cases; these show the
code works on what OpenF1 really sends."""

from pathlib import Path

import pytest

from f1explained import api
from f1explained.cli import main
from f1explained.gaps import gaps_at_lap
from f1explained.race import load_driver_race, stop_laps

MONZA = Path(__file__).parent / "fixtures" / "monza_2024"
NOR = 4


@pytest.fixture
def fetch():
    return api.file_fetch(MONZA)


@pytest.fixture
def nor_race(fetch):
    session = api.find_session(2024, "Monza", fetch=fetch)
    driver = api.find_driver(fetch("drivers", session_key=9590), "NOR")
    return load_driver_race(fetch, session, driver)


def test_real_norris_race_has_two_stops(nor_race):
    assert nor_race.name == "Lando Norris"  # real full_name is 'Lando NORRIS'
    assert [s.compound for s in nor_race.stints] == ["MEDIUM", "HARD", "HARD"]
    assert stop_laps(nor_race) == [14, 32]
    assert [p.duration for p in nor_race.pits] == [24.1, 24.8]


def test_real_gaps_at_norris_stops(fetch):
    intervals, laps = fetch("intervals"), fetch("laps")
    assert gaps_at_lap(intervals, laps, NOR, 14) == (0.953, 3.106)
    assert gaps_at_lap(intervals, laps, NOR, 32) == (4.905, 0.848)


def test_real_cli_explain_tells_the_story(capsys):
    code = main(["explain", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--data-dir", str(MONZA)])
    out = capsys.readouterr().out
    assert code == 0
    assert "an 18-lap stint on hards" in out
    assert "two-stop strategy" in out


def test_real_cli_why_pit_lap_32_is_defence(capsys):
    args = ["why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "32", "--data-dir", str(MONZA)]
    assert main(args) == 0
    assert "Defence: the car behind was 0.8s back" in capsys.readouterr().out


def test_real_why_pit_on_a_lap_without_a_stop_fails(capsys):
    args = ["why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "20", "--data-dir", str(MONZA)]
    assert main(args) == 1
    assert "error:" in capsys.readouterr().err
