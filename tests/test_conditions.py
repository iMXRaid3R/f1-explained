from f1explained.conditions import RED_FLAG, SAFETY_CAR, VSC, lap_ranges, neutral_periods, neutralised_at, rain_laps


def msg(date, lap, message, category="SafetyCar", flag=None):
    return {"date": f"2026-10-04T09:{date}:00+00:00", "lap_number": lap, "message": message, "category": category, "flag": flag}


# Shaped like the real 2026 race in Malaysia: SC laps 9-12, VSC on 43 that became an SC on 45-51.
MALAYSIA = [
    msg("01", 9, "SAFETY CAR DEPLOYED"),
    msg("05", 12, "SAFETY CAR IN THIS LAP"),
    msg("40", 43, "VSC DEPLOYED"),
    msg("42", 45, "SAFETY CAR DEPLOYED"),
    msg("50", 51, "SAFETY CAR IN THIS LAP"),
    msg("51", 51, "CLEAR IN TRACK SECTOR 5", category="Flag", flag="CLEAR"),
]


def test_safety_car_and_vsc_periods():
    assert neutral_periods(MALAYSIA) == [(SAFETY_CAR, 9, 12), (VSC, 43, 45), (SAFETY_CAR, 45, 51)]


def test_neutralised_at_finds_the_period_for_a_lap():
    assert neutralised_at(MALAYSIA, 9) == SAFETY_CAR
    assert neutralised_at(MALAYSIA, 43) == VSC
    assert neutralised_at(MALAYSIA, 33) is None


def test_red_flag_covers_a_lap_either_side_and_wins():
    messages = [msg("37", 32, "RED FLAG", category="Flag", flag="RED"), msg("30", 31, "SAFETY CAR DEPLOYED")]
    assert neutralised_at(messages, 31) == RED_FLAG
    assert neutralised_at(messages, 33) == RED_FLAG
    assert neutralised_at(messages, 34) is None


def test_safety_car_with_no_end_counts_only_its_first_lap():
    assert neutral_periods([msg("01", 20, "SAFETY CAR DEPLOYED")]) == [(SAFETY_CAR, 20, 20)]


def test_messages_without_a_lap_are_ignored():
    assert neutral_periods([{"message": "SAFETY CAR DEPLOYED", "category": "SafetyCar"}]) == []


def test_rain_laps_by_the_drivers_lap_clock():
    laps = [{"lap_number": n, "date_start": f"2024-11-03T16:0{n}:00+00:00"} for n in range(1, 6)]
    weather = [
        {"date": "2024-11-03T16:01:30+00:00", "rainfall": 1},
        {"date": "2024-11-03T16:02:30+00:00", "rainfall": 1},
        {"date": "2024-11-03T16:03:30+00:00", "rainfall": 0},
        {"date": "2024-11-03T16:05:30+00:00", "rainfall": 1},
        {"date": "2024-11-03T15:59:00+00:00", "rainfall": 1},  # before lap 1: not a race lap
    ]
    assert rain_laps(weather, laps) == [1, 2, 5]


def test_lap_ranges_reads_naturally():
    assert lap_ranges([5]) == "lap 5"
    assert lap_ranges([1, 2, 3, 7, 8]) == "laps 1-3 and 7-8"
    assert lap_ranges([1, 2, 5, 9, 10]) == "laps 1-2, 5 and 9-10"
