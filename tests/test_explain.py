import pytest

from f1explained.explain import explain_race
from f1explained.models import Pit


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


def test_no_stints_raises():
    with pytest.raises(ValueError, match="No stint data"):
        explain_race("Nobody", [], [])
