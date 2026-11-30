import pytest

from f1explained.models import Pit, Stint

GOOD_STINT = {"driver_number": 4, "stint_number": 1, "lap_start": 1, "lap_end": 14, "compound": "soft"}


def test_stint_from_api_parses_and_fills_defaults():
    stint = Stint.from_api(GOOD_STINT)
    assert stint == Stint(driver_number=4, number=1, lap_start=1, lap_end=14, compound="SOFT", tyre_age_at_start=0)
    assert stint.laps == 14


def test_open_stint_has_no_lap_count():
    stint = Stint.from_api({**GOOD_STINT, "lap_end": None})
    assert stint.lap_end is None and stint.laps is None


def test_stint_missing_required_field_names_it():
    row = dict(GOOD_STINT)
    del row["lap_start"]
    with pytest.raises(ValueError, match="missing 'lap_start'"):
        Stint.from_api(row)


def test_stint_null_required_field_names_it():
    # Used to crash with a TypeError traceback from int(None).
    with pytest.raises(ValueError, match="missing 'lap_start'"):
        Stint.from_api({**GOOD_STINT, "lap_start": None})


def test_stint_bad_number_names_field_and_value():
    with pytest.raises(ValueError, match="bad 'lap_end' value 'ten'"):
        Stint.from_api({**GOOD_STINT, "lap_end": "ten"})


def test_pit_duration_is_optional_but_must_be_a_number():
    assert Pit.from_api({"driver_number": 4, "lap_number": 14}).duration is None
    with pytest.raises(ValueError, match="bad 'pit_duration' value 'fast'"):
        Pit.from_api({"driver_number": 4, "lap_number": 14, "pit_duration": "fast"})


def test_pit_reads_stationary_time_when_present():
    from f1explained.models import Pit
    assert Pit.from_api({"driver_number": 6, "lap_number": 26, "pit_duration": 33.1, "stop_duration": 13.4}).stationary == 13.4
    assert Pit.from_api({"driver_number": 6, "lap_number": 26, "pit_duration": 33.1}).stationary is None


def test_pit_keeps_openf1_time():
    from f1explained.models import Pit
    assert Pit.from_api({"driver_number": 4, "lap_number": 14, "date": "2024-09-01T13:23:51+00:00"}).date == "2024-09-01T13:23:51+00:00"
