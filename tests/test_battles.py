from datetime import datetime, timedelta

from f1explained.battles import Battle, describe, pit_battles
from f1explained.models import Pit

START = datetime(2024, 9, 1, 13, 0)
LAPS = [{"lap_number": n, "date_start": (START + timedelta(minutes=2 * (n - 1))).isoformat()} for n in range(1, 31)]


def order(*rows):
    """Position rows from (driver, lap, position): `position` from part-way through `lap`, so it
    holds at the end of that lap. Laps are 2 minutes long."""
    return [
        {"driver_number": driver, "position": pos, "date": (START + timedelta(minutes=2 * (lap - 1), seconds=30)).isoformat()}
        for driver, lap, pos in rows
    ]


def pits(*rows):
    return [Pit(driver, lap, 24.0) for driver, lap in rows]


def test_undercut_on_the_car_ahead_that_worked():
    # Leclerc (16) leads Norris (4); Norris pits on lap 14, Leclerc on 15; Norris comes out ahead.
    positions = order((16, 13, 1), (4, 13, 2), (4, 16, 1), (16, 16, 2))
    [battle] = pit_battles(4, 14, pits((4, 14), (16, 15)), positions, LAPS)
    assert battle == Battle(rival=16, rival_stop=15, rival_was="ahead", ahead_after=True)
    assert describe(battle, 14, "Lando Norris", "Charles Leclerc") == (
        "Undercut on Charles Leclerc, the car just ahead: Lando Norris pitted first and Charles Leclerc "
        "came in 1 lap later. It worked: Lando Norris came out ahead."
    )


def test_cover_that_came_too_late():
    # Norris (4) is just behind Leclerc (16) and pits first; Leclerc responds a lap later but loses the place.
    positions = order((16, 13, 1), (4, 13, 2), (4, 16, 1), (16, 16, 2))
    [battle] = pit_battles(16, 15, pits((4, 14), (16, 15)), positions, LAPS)
    assert battle == Battle(rival=4, rival_stop=14, rival_was="behind", ahead_after=False)
    text = describe(battle, 15, "Charles Leclerc", "Lando Norris")
    assert text.startswith("Cover: Lando Norris, the car just behind, pitted on lap 14, so Charles Leclerc came in the next lap")
    assert text.endswith("Too late: Lando Norris got ahead.")


def test_cars_not_next_to_each_other_are_not_a_battle():
    positions = order((16, 13, 1), (4, 13, 3))
    assert pit_battles(4, 14, pits((4, 14), (16, 15)), positions, LAPS) == []


def test_rival_stop_outside_the_window_is_not_a_battle():
    positions = order((16, 13, 1), (4, 13, 2))
    assert pit_battles(4, 14, pits((4, 14), (16, 25)), positions, LAPS) == []


def test_lap_1_stop_has_no_battle():
    positions = order((16, 1, 1), (4, 1, 2))
    assert pit_battles(4, 1, pits((4, 1), (16, 2)), positions, LAPS) == []


def test_one_rival_per_side_the_closest_stop():
    # Two different cars were just behind at different times; keep the one whose stop was closer.
    positions = order((4, 9, 1), (44, 9, 2), (63, 12, 2), (44, 12, 3))
    battles = pit_battles(4, 14, pits((4, 14), (44, 10), (63, 13)), positions, LAPS)
    assert [(b.rival, b.rival_was) for b in battles] == [(63, "behind")]


def test_result_unknown_without_positions_after_the_stops():
    positions = order((16, 13, 1), (4, 13, 2))
    laps = LAPS[:15]  # no lap 17 start, so no end-of-lap-16 position
    [battle] = pit_battles(4, 14, pits((4, 14), (16, 15)), positions, laps)
    assert battle.ahead_after is None
    assert describe(battle, 14, "A", "B").endswith("came in 1 lap later.")


def test_describe_other_kinds_of_battle():
    assert describe(Battle(16, 10, "ahead", True), 14, "A", "B") == (
        "Overcut on B, the car just ahead: B pitted on lap 10 and A stayed out 4 laps longer. It worked: A came out ahead."
    )
    assert describe(Battle(16, 14, "ahead", False), 14, "A", "B") == "A and B, the car just ahead, pitted on the same lap. B stayed ahead."
    assert describe(Battle(16, 10, "behind", False), 14, "A", "B") == (
        "B, the car just behind, tried an undercut by pitting first on lap 10; A waited 4 laps more. The undercut worked: B got ahead."
    )
    assert describe(Battle(16, 17, "behind", True), 14, "A", "B") == (
        "A pitted before B, the car just behind, who stayed out 3 laps longer (an overcut attempt). A stayed ahead."
    )
