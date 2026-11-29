"""Checks against real OpenF1 responses saved offline by scripts/capture_fixtures.py:
the 2024 Italian GP (dry), the 2024 Sao Paulo GP (rain, red flag, retirements) and the 2026
race in Malaysia (safety cars, gaps in OpenF1's tyre data). The synthetic fixtures cover
other edge cases; these show the code works on what OpenF1 really sends."""

from pathlib import Path

import pytest

from f1explained import api
from f1explained.cli import main
from f1explained.gaps import gaps_at_lap
from f1explained.race import load_driver_race, stop_laps

FIXTURES = Path(__file__).parent / "fixtures"
MONZA = FIXTURES / "monza_2024"
SAO_PAULO = FIXTURES / "sao_paulo_2024"
KUALA_LUMPUR = FIXTURES / "kuala_lumpur_2026"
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


def run(capsys, *args):
    """Run the CLI and return (exit code, stdout lines, stderr)."""
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err


def test_real_red_flag_tyre_change_is_not_a_stop(capsys):
    code, lines, _ = run(capsys, "explain", "--year", "2024", "--race", "Sao Paulo", "--driver", "VER", "--data-dir", str(SAO_PAULO))
    assert code == 0
    assert lines[1].startswith("On lap 32, the race was stopped with a red flag")
    assert lines[-1] == "Overall that was a no-stop strategy (not counting the tyre change during the red flag)."


def test_real_retired_and_non_starting_drivers(capsys):
    _, sainz, _ = run(capsys, "explain", "--year", "2024", "--race", "Brazil", "--driver", "SAI", "--data-dir", str(SAO_PAULO))
    assert sainz[-1] == "Carlos Sainz retired from the race after 38 laps (DNF: did not finish)."
    _, albon, _ = run(capsys, "explain", "--year", "2024", "--race", "Brazil", "--driver", "ALB", "--data-dir", str(SAO_PAULO))
    assert albon == ["Alexander Albon did not start the race (DNS), so there is no race to explain."]


def test_real_switch_to_full_wets_is_rain(capsys):
    code, lines, err = run(capsys, "why-pit", "--year", "2024", "--race", "Brazil", "--driver", "PER", "--lap", "27", "--data-dir", str(SAO_PAULO))
    assert code == 0
    assert lines[1].startswith("Heavy rain")
    assert "note: no gap data" in err  # this fixture has no laps/intervals


def test_real_malaysia_race_is_found_under_its_location(capsys):
    code, _, err = run(capsys, "explain", "--year", "2026", "--race", "Malaysia", "--driver", "VER", "--data-dir", str(KUALA_LUMPUR))
    assert code == 1
    assert "Try one of: Kuala Lumpur." in err  # OpenF1 files this race under country 'Bahrain'


def test_real_malaysia_stops_come_from_pit_lane_visits(capsys):
    code, lines, _ = run(capsys, "explain", "--year", "2026", "--race", "Kuala Lumpur", "--driver", "VER", "--data-dir", str(KUALA_LUMPUR))
    assert code == 0
    assert "OpenF1 has no pit stop for this" in lines[1]  # tyres changed on the grid before the start
    assert lines[5].startswith("On lap 43, Max Verstappen made a pit stop")
    assert lines[-1] == "Overall that was a three-stop strategy."


def test_real_malaysia_safety_car_stop_is_cheap(capsys):
    code, lines, _ = run(capsys, "why-pit", "--year", "2026", "--race", "Kuala Lumpur", "--driver", "VER", "--lap", "9", "--data-dir", str(KUALA_LUMPUR))
    assert code == 0
    assert lines[1].startswith("Cheap stop: the safety car was out")
