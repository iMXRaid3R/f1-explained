from f1explained.race import driver_name, load_driver_race, stop_laps


def test_driver_name_fixes_openf1_capital_surname():
    assert driver_name({"full_name": "Lando NORRIS", "first_name": "Lando", "last_name": "Norris"}) == "Lando Norris"
    assert driver_name({"full_name": "Lando NORRIS"}) == "Lando NORRIS"  # no first/last: use what we have
    assert driver_name({"name_acronym": "NOR", "driver_number": 4}) == "NOR"


def test_load_driver_race_collects_name_stints_and_pits(fetch):
    session = fetch("sessions", session_key=1001)[0]
    driver = fetch("drivers", session_key=1001, driver_number=4)[0]
    race = load_driver_race(fetch, session, driver)
    assert race.name == "Lando Norris"
    assert [s.compound for s in race.stints] == ["SOFT", "MEDIUM", "HARD"]
    assert [p.lap for p in race.pits] == [14, 35]


def test_stop_laps_lists_each_stop(fetch):
    session = fetch("sessions", session_key=1001)[0]
    nor = load_driver_race(fetch, session, fetch("drivers", session_key=1001, driver_number=4)[0])
    ver = load_driver_race(fetch, session, fetch("drivers", session_key=1001, driver_number=1)[0])
    assert stop_laps(nor) == [14, 35]
    assert stop_laps(ver) == [20]


def test_load_driver_race_reads_result_and_race_control(fetch):
    session = fetch("sessions", session_key=1001)[0]
    race = load_driver_race(fetch, session, fetch("drivers", session_key=1001, driver_number=4)[0])
    assert race.result["position"] == 1
    assert race.race_control == []


def test_load_driver_race_works_without_result_and_race_control_files(data_dir, tmp_path):
    from f1explained import api
    for name in ("sessions", "drivers", "stints", "pit"):
        (tmp_path / f"{name}.json").write_text((data_dir / f"{name}.json").read_text())
    fetch = api.file_fetch(tmp_path)
    race = load_driver_race(fetch, fetch("sessions", session_key=1001)[0], fetch("drivers", driver_number=4)[0])
    assert race.result is None and race.race_control == []
