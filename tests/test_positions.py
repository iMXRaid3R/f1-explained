from datetime import datetime

from f1explained.positions import best_position, grid_position, ordinal, places, position_after_lap, position_at


def at(minute):
    return f"2024-11-03T15:{minute:02d}:00+00:00"


# Shaped like Verstappen at Sao Paulo 2024: 17th on the grid, gains places, takes the lead.
POSITIONS = [
    {"date": at(5), "position": 17},  # grid order, sent before lap 1 starts
    {"date": at(12), "position": 12},
    {"date": at(40), "position": 1},
    {"date": at(30), "position": 4},  # out of order on purpose: readings are sorted by time
]
LAPS = [{"lap_number": n, "date_start": at(10 + 2 * (n - 1))} for n in range(1, 21)]  # lap n starts at 10 + 2(n-1) min


def test_ordinal_suffixes():
    assert [ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22)] == ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd"]


def test_places_up_down_and_no_change():
    assert places(17, 12) == "up 5 places"
    assert places(3, 4) == "down 1 place"
    assert places(2, 2) == "no change"


def test_grid_is_the_first_reading():
    assert grid_position(POSITIONS) == 17
    assert grid_position([]) is None


def test_position_at_uses_the_latest_earlier_reading():
    assert position_at(POSITIONS, datetime.fromisoformat(at(35))) == 4
    assert position_at(POSITIONS, datetime.fromisoformat(at(1))) is None  # before any reading


def test_position_after_lap_is_taken_as_the_next_lap_starts():
    assert position_after_lap(POSITIONS, LAPS, 1) == 12  # lap 2 starts at minute 12
    assert position_after_lap(POSITIONS, LAPS, 20) is None  # no lap 21 in the data


def test_best_position_and_the_lap_it_came_on():
    assert best_position(POSITIONS, LAPS) == (1, 16)  # minute 40 is during lap 16
    assert best_position(POSITIONS, []) is None


def test_incomplete_rows_are_skipped():
    assert grid_position([{"date": None, "position": 3}, {"date": at(5), "position": None}, {"date": at(6), "position": 9}]) == 9
