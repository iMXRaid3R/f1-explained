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
LAS_VEGAS = FIXTURES / "las_vegas_2026"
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
    assert lines[0] == "Max Verstappen started 17th on the grid, on intermediate tyres."
    assert any(line.startswith("On lap 32, the race was stopped with a red flag") for line in lines)
    assert "Overall that was a no-stop strategy (not counting the tyre change during the red flag)." in lines
    assert "Max Verstappen took the lead on lap 43." in lines
    assert "Max Verstappen finished 1st, up 16 places from 17th on the grid." in lines


def test_real_retired_and_non_starting_drivers(capsys):
    _, sainz, _ = run(capsys, "explain", "--year", "2024", "--race", "Brazil", "--driver", "SAI", "--data-dir", str(SAO_PAULO))
    assert "Carlos Sainz retired from the race after 38 laps (DNF: did not finish)." in sainz
    assert sainz[-1] == "In the championship, Carlos Sainz scored no points (244 in total) and stayed 5th."
    _, albon, _ = run(capsys, "explain", "--year", "2024", "--race", "Brazil", "--driver", "ALB", "--data-dir", str(SAO_PAULO))
    assert albon == ["Alexander Albon did not start the race (DNS), so there is no race to explain."]


def test_real_switch_to_full_wets_is_rain(capsys):
    code, lines, err = run(capsys, "why-pit", "--year", "2024", "--race", "Brazil", "--driver", "PER", "--lap", "27", "--data-dir", str(SAO_PAULO))
    assert code == 0
    assert lines[1].startswith("Heavy rain")
    assert "note: no gap data" in err  # this fixture has no laps/intervals


def test_real_malaysia_race_is_found_by_its_official_name(capsys):
    # OpenF1 files this race under country 'Bahrain'; the official name says "... IN MALAYSIA 2026".
    code, lines, _ = run(capsys, "explain", "--year", "2026", "--race", "Malaysia", "--driver", "VER", "--data-dir", str(KUALA_LUMPUR))
    assert code == 0
    assert lines[0] == "Max Verstappen started 1st on the grid, on intermediate tyres."


def test_real_malaysia_stops_come_from_pit_lane_visits(capsys):
    code, lines, _ = run(capsys, "explain", "--year", "2026", "--race", "Kuala Lumpur", "--driver", "VER", "--data-dir", str(KUALA_LUMPUR))
    assert code == 0
    assert "OpenF1 has no pit stop for this" in lines[2]  # tyres changed on the grid before the start
    assert any(line.startswith("On lap 43, Max Verstappen made a pit stop") for line in lines)
    assert "Overall that was a three-stop strategy." in lines


def test_real_malaysia_safety_car_stop_is_cheap(capsys):
    code, lines, _ = run(capsys, "why-pit", "--year", "2026", "--race", "Kuala Lumpur", "--driver", "VER", "--lap", "9", "--data-dir", str(KUALA_LUMPUR))
    assert code == 0
    assert lines[1].startswith("Cheap stop: the safety car was out")


def test_real_penalty_and_track_limits_appear_in_the_story(capsys):
    code, lines, _ = run(capsys, "explain", "--year", "2024", "--race", "Brazil", "--driver", "PIA", "--data-dir", str(SAO_PAULO))
    assert code == 0
    assert "On lap 29, Oscar Piastri got a 10-second time penalty for causing a collision." in lines
    assert "Oscar Piastri finished 8th, the same place as on the grid." in lines


def test_real_black_and_white_flag_and_deleted_laps(capsys):
    _, lines, _ = run(capsys, "explain", "--year", "2026", "--race", "Kuala Lumpur", "--driver", "BEA", "--data-dir", str(KUALA_LUMPUR))
    assert "On lap 55, Oliver Bearman was shown the black-and-white flag, a last warning before a penalty for track limits." in lines
    assert any(line.startswith("Oliver Bearman had 3 lap times deleted") for line in lines)


def test_real_stop_shows_places_lost_in_the_pits(capsys):
    _, lines, _ = run(capsys, "explain", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--data-dir", str(MONZA))
    assert lines[1] == "After lap 1, Lando Norris was 3rd (down 2 places)."
    assert lines[2].endswith("ending a 14-lap stint on mediums (3rd before the stop, 8th after).")


def test_real_undercut_and_cover_at_monza(capsys):
    _, norris, _ = run(capsys, "why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "14", "--data-dir", str(MONZA))
    assert ("Undercut on Charles Leclerc, the car just ahead: Lando Norris pitted first and Charles Leclerc came in "
            "1 lap later. It worked: Lando Norris came out ahead.") in norris
    assert not any(line.startswith("Undercut: the car ahead") for line in norris)  # the named rival replaces the gap line
    _, piastri, _ = run(capsys, "why-pit", "--year", "2024", "--race", "Monza", "--driver", "PIA", "--lap", "16", "--data-dir", str(MONZA))
    assert any(line.startswith("Cover: Charles Leclerc, the car just behind, pitted on lap 15") and line.endswith("It worked: Oscar Piastri stayed ahead.")
               for line in piastri)


def test_real_front_wing_stop_is_a_long_stop(capsys):
    _, lines, _ = run(capsys, "why-pit", "--year", "2026", "--race", "Las Vegas", "--driver", "HAD", "--lap", "26", "--data-dir", str(LAS_VEGAS))
    assert lines[1].startswith("Long stop: the car was stationary for 13.4s, when most stops in this race took about 3.4s.")
    _, story, _ = run(capsys, "explain", "--year", "2026", "--race", "Las Vegas", "--driver", "HAD", "--data-dir", str(LAS_VEGAS))
    assert any("(3rd before the stop, 19th after). That was a long stop: 13.4s stationary" in line for line in story)


def test_real_penalty_served_at_a_stop(capsys):
    _, lines, _ = run(capsys, "why-pit", "--year", "2026", "--race", "Las Vegas", "--driver", "HAM", "--lap", "20", "--data-dir", str(LAS_VEGAS))
    assert "Penalty served: the 10-second time penalty from lap 17 was served at this stop." in lines[2]
    assert not any(line.startswith("Long stop") for line in lines)


def test_real_story_has_rain_overtakes_fastest_lap_and_championship(capsys):
    _, lines, _ = run(capsys, "explain", "--year", "2024", "--race", "Brazil", "--driver", "VER", "--data-dir", str(SAO_PAULO))
    assert "OpenF1's weather station recorded rain on laps 1-40 and 42-51." in lines
    assert ("On track, Max Verstappen made 12 overtakes and was passed 1 time. "
            "The biggest was passing Esteban Ocon for the lead on lap 43.") in lines
    assert "Max Verstappen set the fastest lap of the race: 1:20.472 on lap 67." in lines
    assert lines[-1] == "In the championship, Max Verstappen scored 26 points (393 in total) and stayed 1st."


def test_real_pit_lane_place_swaps_are_not_overtakes(capsys):
    # OpenF1 lists 23 overtakes involving Norris at Monza; most are cars swapping places while one is in the pits.
    _, lines, _ = run(capsys, "explain", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--data-dir", str(MONZA))
    assert any(line.startswith("On track, Lando Norris made 3 overtakes and was passed 3 times.") for line in lines)


def test_real_lap_times_replace_the_tyre_life_guess(capsys):
    _, lines, _ = run(capsys, "why-pit", "--year", "2024", "--race", "Monza", "--driver", "NOR", "--lap", "14", "--data-dir", str(MONZA))
    assert lines[1].startswith("Lap times on these mediums were still holding up (even 0.4s a lap quicker than early in the stint")
    assert "roughly 28 laps" not in " ".join(lines)


def test_real_rain_switch_is_backed_by_the_weather_station(capsys):
    _, lines, _ = run(capsys, "why-pit", "--year", "2024", "--race", "Brazil", "--driver", "PER", "--lap", "27", "--data-dir", str(SAO_PAULO))
    assert lines[1].endswith("OpenF1's weather station was recording rain at the time.")


def test_real_menu_shows_grand_prix_names():
    from f1explained import api
    from f1explained.menu import run_menu

    answers = iter(["1", "2026", "q"])
    printed = []
    run_menu(api.file_fetch(KUALA_LUMPUR), ask=lambda prompt: next(answers), say=printed.append)
    assert "  1. 2026-10-04  Bahrain Grand Prix (Kuala Lumpur)" in printed
