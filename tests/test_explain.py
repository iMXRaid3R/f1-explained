import pytest

from f1explained.explain import StoryData, explain_race
from f1explained.models import Pit, Stint


def test_two_stop_race_story(nor_stints, nor_pits):
    lines = explain_race("Lando Norris", nor_stints, nor_pits)
    assert lines[0] == "Lando Norris started the race on soft tyres."
    assert "On lap 14" in lines[1] and "medium" in lines[1] and "23.1s" in lines[1]
    assert "On lap 35" in lines[2]
    assert lines[-1] == "Overall that was a two-stop strategy."


def test_one_stop_race_without_pit_data(ver_stints):
    lines = explain_race("Max Verstappen", ver_stints, [])
    assert "On lap 21" in lines[1]  # falls back to the stint start lap
    assert lines[-1] == "Overall that was a one-stop strategy."


def test_missing_pit_duration_is_skipped(ver_stints):
    lines = explain_race("Max", ver_stints, [Pit(driver_number=1, lap=20, duration=None)])
    assert "pit lane" not in lines[1]


def test_stint_length_uses_a_or_an():
    from f1explained.explain import a_or_an
    assert [a_or_an(n) for n in (8, 11, 14, 18, 21, 80, 89, 90)] == ["an", "an", "a", "an", "a", "an", "an", "a"]


def test_story_says_an_18_lap_stint():
    stints = [Stint(4, 1, 1, 18, "SOFT"), Stint(4, 2, 19, 53, "HARD")]
    assert "ending an 18-lap stint on softs" in explain_race("Lando Norris", stints, [])[1]


def test_no_stints_raises():
    with pytest.raises(ValueError, match="No stint data"):
        explain_race("Nobody", [], [])


RED_FLAG_LAP_32 = [{"date": "2024-11-03T16:37:22+00:00", "lap_number": 32, "category": "Flag", "flag": "RED", "message": "RED FLAG"}]


def test_red_flag_tyre_change_is_not_a_pit_stop():
    # Verstappen, Sao Paulo 2024: the only tyre change was under the red flag, so no real pit stops.
    stints = [Stint(1, 1, 1, 32, "INTERMEDIATE"), Stint(1, 2, 33, 69, "INTERMEDIATE")]
    lines = explain_race("Max Verstappen", stints, [Pit(1, 32, 1409.3)], StoryData(race_control=RED_FLAG_LAP_32))
    assert lines[1].startswith("On lap 32, the race was stopped with a red flag and Max Verstappen changed to intermediate tyres")
    assert "1409.3s" not in lines[1]
    assert lines[-1] == "Overall that was a no-stop strategy (not counting the tyre change during the red flag)."


def test_tyre_change_without_a_pit_stop_and_pit_stop_without_a_tyre_change():
    # Verstappen, Malaysia 2026: tyres changed on the grid on lap 2; OpenF1 has a stop on lap 33 but no new stint.
    stints = [Stint(3, 1, 1, 1, "INTERMEDIATE"), Stint(3, 2, 2, 9, "SOFT"), Stint(3, 3, 10, 55, "SOFT")]
    pits = [Pit(3, 9, 27.6), Pit(3, 33, 27.8)]
    lines = explain_race("Max Verstappen", stints, pits)
    assert "On lap 2, Max Verstappen changed to soft tyres (OpenF1 has no pit stop for this" in lines[1]
    assert lines[2].startswith("On lap 9, Max Verstappen pitted and switched to soft tyres (about 27.6s")
    assert lines[3] == "On lap 33, Max Verstappen made a pit stop (about 27.8s in the pit lane), but OpenF1 has no record of which tyres were fitted."
    assert lines[-1] == "Overall that was a two-stop strategy."


def test_retired_driver_story_says_dnf():
    stints = [Stint(55, 1, 1, 27, "INTERMEDIATE"), Stint(55, 2, 28, 38, "INTERMEDIATE")]
    result = {"driver_number": 55, "number_of_laps": 38, "dnf": True, "dns": False, "dsq": False}
    lines = explain_race("Carlos Sainz", stints, [Pit(55, 27, 25.9)], StoryData(result=result))
    assert lines[-1] == "Carlos Sainz retired from the race after 38 laps (DNF: did not finish)."


def test_driver_who_did_not_start_gets_one_line_even_without_stints():
    result = {"driver_number": 23, "number_of_laps": 0, "dnf": False, "dns": True, "dsq": False}
    assert explain_race("Alexander Albon", [], [], StoryData(result=result)) == [
        "Alexander Albon did not start the race (DNS), so there is no race to explain."
    ]


def test_disqualified_driver_story_says_dsq():
    result = {"driver_number": 27, "dnf": False, "dns": False, "dsq": True}
    lines = explain_race("Nico Hulkenberg", [Stint(27, 1, 1, 69, "HARD")], [], StoryData(result=result))
    assert lines[-1] == "Nico Hulkenberg was disqualified after the race (DSQ)."


def test_one_pit_stop_is_not_used_for_two_tyre_changes():
    # Bortoleto, Malaysia 2026: softs for lap 1, inters for lap 2, softs again; one 73.9s stop on lap 2.
    stints = [Stint(5, 1, 1, 1, "SOFT"), Stint(5, 2, 2, 2, "INTERMEDIATE"), Stint(5, 3, 3, 9, "SOFT")]
    lines = explain_race("Gabriel Bortoleto", stints, [Pit(5, 2, 73.9)])
    assert sum("73.9s" in line for line in lines) == 1
    assert "On lap 2, Gabriel Bortoleto changed to intermediate tyres (OpenF1 has no pit stop" in lines[1]


POSITIONS = [  # Norris at Monza 2024 (real timings rounded): pole, 3rd after lap 1, 8th after the first stop
    {"date": "2024-09-01T12:07:46+00:00", "position": 1},
    {"date": "2024-09-01T13:04:00+00:00", "position": 3},
    {"date": "2024-09-01T13:25:00+00:00", "position": 8},
]
LAPS = [{"lap_number": n, "date_start": f"2024-09-01T13:{3 + 2 * (n - 1):02d}:30+00:00"} for n in range(1, 21)]  # 2-minute laps


def test_story_with_grid_positions_penalty_and_result():
    stints = [Stint(4, 1, 1, 10, "MEDIUM"), Stint(4, 2, 11, 53, "HARD")]
    race_control = [
        {"lap_number": 5, "message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 4 (NOR) - CAUSING A COLLISION"},
        {"lap_number": 7, "message": "CAR 4 (NOR) TIME 1:22.000 DELETED - TRACK LIMITS AT TURN 1 LAP 6 13:15:00"},
    ]
    result = {"driver_number": 4, "position": 3, "dnf": False, "dns": False, "dsq": False}
    lines = explain_race("Lando Norris", stints, [Pit(4, 10, 24.1)], StoryData(race_control, result, POSITIONS, LAPS))
    assert lines == [
        "Lando Norris started 1st on the grid, on medium tyres.",
        "After lap 1, Lando Norris was 3rd (down 2 places).",
        "On lap 5, Lando Norris got a 5-second time penalty for causing a collision.",
        "On lap 10, Lando Norris pitted and switched to hard tyres (about 24.1s in the pit lane), "
        "ending a 10-lap stint on mediums (3rd before the stop, 8th after).",
        "Overall that was a one-stop strategy.",
        "Lando Norris had 1 lap time deleted for going outside the track limits (all four wheels over the white lines).",
        "Lando Norris finished 3rd, down 2 places from 1st on the grid.",
    ]


def test_story_says_when_a_driver_took_the_lead():
    positions = [{"date": "2024-09-01T12:00:00+00:00", "position": 5}, {"date": "2024-09-01T13:20:00+00:00", "position": 1}]
    result = {"position": 1, "dnf": False, "dns": False, "dsq": False}
    lines = explain_race("Charles Leclerc", [Stint(16, 1, 1, 53, "HARD")], [], StoryData(result=result, positions=positions, laps=LAPS))
    assert "Charles Leclerc took the lead on lap 9." in lines  # 13:20 is during lap 9 (13:19:30-13:21:30)
    assert lines[-1] == "Charles Leclerc finished 1st, up 4 places from 5th on the grid."


def test_story_without_position_data_keeps_the_old_opening():
    lines = explain_race("Max Verstappen", [Stint(1, 1, 1, 53, "HARD")], [], StoryData(result={"position": 2}))
    assert lines[0] == "Max Verstappen started the race on hard tyres."
    assert lines[-1] == "Max Verstappen finished 2nd."


def test_story_overtakes_fastest_lap_rain_and_championship():
    stints = [Stint(1, 1, 1, 3, "INTERMEDIATE")]
    laps = [{"driver_number": 1, "lap_number": n, "date_start": f"2024-11-03T16:0{n}:00+00:00", "lap_duration": 90.0 - n} for n in range(1, 4)]
    data = StoryData(
        laps=laps,
        all_laps=laps + [{"driver_number": 31, "lap_number": 3, "lap_duration": 80.5}],
        overtakes=[
            {"overtaking_driver_number": 1, "overtaken_driver_number": 31, "position": 1, "date": "2024-11-03T16:02:30+00:00"},
            {"overtaking_driver_number": 1, "overtaken_driver_number": 4, "position": 5, "date": "2024-11-03T16:01:30+00:00"},
            {"overtaking_driver_number": 4, "overtaken_driver_number": 1, "position": 4, "date": "2024-11-03T16:01:40+00:00"},
        ],
        weather=[{"date": "2024-11-03T16:01:10+00:00", "rainfall": 1}, {"date": "2024-11-03T16:02:10+00:00", "rainfall": 0}],
        championship={"position_start": 2, "position_current": 1, "points_start": 360, "points_current": 386},
        names={31: "Esteban Ocon", 4: "Lando Norris"},
    )
    lines = explain_race("Max Verstappen", stints, [], data)
    assert "OpenF1's weather station recorded rain on lap 1." in lines
    assert ("On track, Max Verstappen made 2 overtakes and was passed 1 time. "
            "The biggest was passing Esteban Ocon for the lead on lap 2.") in lines
    assert "Max Verstappen's fastest lap was 1:27.000 on lap 3, 6.5s off the fastest of the race (Esteban Ocon, 1:20.500)." in lines
    assert lines[-1] == "In the championship, Max Verstappen scored 26 points (386 in total) and moved up from 2nd to 1st."


def test_championship_line_with_no_points():
    data = StoryData(championship={"position_start": 8, "position_current": 8, "points_start": 122, "points_current": 122})
    lines = explain_race("Isack Hadjar", [Stint(6, 1, 1, 50, "HARD")], [], data)
    assert lines[-1] == "In the championship, Isack Hadjar scored no points (122 in total) and stayed 8th."
