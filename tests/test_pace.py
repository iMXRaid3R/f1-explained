from f1explained.pace import clean_laps, fastest_lap, format_time, stint_fade


def lap(n, seconds, driver=4, out_lap=False):
    return {"driver_number": driver, "lap_number": n, "lap_duration": seconds, "is_pit_out_lap": out_lap}


# A 14-lap stint: lap 1 is slow (standing start), laps get 0.1s slower each lap, lap 7 is
# behind a safety car, and lap 14 is the in-lap.
STINT = [lap(1, 90.0)] + [lap(n, 82.0 + 0.1 * n) for n in range(2, 14) if n != 7] + [lap(7, 110.0), lap(14, 99.0)]


def test_format_time():
    assert format_time(83.4567) == "1:23.457"
    assert format_time(59.9) == "0:59.900"


def test_clean_laps_skip_lap_1_out_laps_missing_and_slow_laps():
    laps = STINT + [lap(15, 105.0, out_lap=True), lap(16, None)]
    numbers = [n for n, _ in clean_laps(laps, 1, 16)]
    assert 1 not in numbers and 7 not in numbers and 15 not in numbers and 16 not in numbers
    assert numbers[:3] == [2, 3, 4]


def test_stint_fade_compares_the_first_and_last_clean_laps():
    early, late = stint_fade(STINT, 1, 14)  # laps 2-4 against laps 11-13; lap 14 is the in-lap
    assert round(early, 2) == 82.3
    assert round(late, 2) == 83.2


def test_short_stint_has_no_fade():
    assert stint_fade(STINT, 1, 6) is None  # only 4 clean laps


def test_fastest_lap_of_everyone():
    laps = STINT + [lap(30, 81.9, driver=16)]
    assert fastest_lap(laps) == (16, 30, 81.9)
    assert fastest_lap([lap(3, None)]) is None
