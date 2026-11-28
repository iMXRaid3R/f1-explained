import pytest

from f1explained import api


def test_find_session_matches_circuit_case_insensitively(fetch):
    session = api.find_session(2024, "monza", fetch=fetch)
    assert session["session_key"] == 1001


def test_find_session_matches_country(fetch):
    assert api.find_session(2024, "Italy", fetch=fetch)["session_key"] == 1001


def test_find_session_unknown_race_raises(fetch):
    with pytest.raises(api.OpenF1Error, match="No Race session"):
        api.find_session(2024, "Atlantis", fetch=fetch)


def test_find_driver_by_acronym_and_number(fetch):
    drivers = fetch("drivers", session_key=1001)
    assert api.find_driver(drivers, "ver")["driver_number"] == 1
    assert api.find_driver(drivers, "4")["name_acronym"] == "NOR"


def test_find_driver_unknown_raises(fetch):
    with pytest.raises(api.OpenF1Error):
        api.find_driver(fetch("drivers", session_key=1001), "XXX")


def test_file_fetch_missing_endpoint_raises(tmp_path):
    with pytest.raises(api.OpenF1Error):
        api.file_fetch(tmp_path)("stints")
