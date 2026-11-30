from f1explained.penalties import deleted_lap_times, incident_before, penalty_events, time_penalties


def msg(lap, text, driver_number=None):
    return {"lap_number": lap, "message": text, "driver_number": driver_number, "category": "Other"}


# Real message texts from the saved races.
MESSAGES = [
    msg(29, "FIA STEWARDS: 10 SECOND TIME PENALTY FOR CAR 81 (PIA) - CAUSING A COLLISION"),
    msg(21, "FIA STEWARDS: 10 SECOND TIME PENALTY FOR CAR 5 (BOR) - CAUSING A COLLISION (17:01:01)"),
    msg(39, "FIA STEWARDS: PENALTY SERVED - 10 SECOND TIME PENALTY FOR CAR 5 (BOR) - CAUSING A COLLISION (17:01:01)"),
    msg(55, "BLACK AND WHITE FLAG FOR CAR 87 (BEA) - TRACK LIMITS", driver_number=87),
    msg(35, "CAR 4 (NOR) TIME 1:36.887 DELETED - TRACK LIMITS AT TURN 4 LAP 34 14:05:12"),
    msg(44, "CAR 4 (NOR) TIME 1:31.039 DELETED - TRACK LIMITS AT TURN 2 LAP 43 14:20:07"),
    msg(9, "FIA STEWARDS: DRIVE THROUGH PENALTY FOR CAR 55 (SAI) - SPEEDING IN THE PIT LANE"),
    msg(None, "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 81 (PIA) - NO LAP NUMBER"),
]


def test_time_penalty_with_reason():
    assert penalty_events(MESSAGES, 81, "Oscar Piastri") == [
        (29, "On lap 29, Oscar Piastri got a 10-second time penalty for causing a collision.")
    ]


def test_served_message_is_not_counted_twice_and_end_time_is_dropped():
    assert penalty_events(MESSAGES, 5, "Gabriel Bortoleto") == [
        (21, "On lap 21, Gabriel Bortoleto got a 10-second time penalty for causing a collision.")
    ]


def test_black_and_white_flag_is_a_warning():
    [(lap, text)] = penalty_events(MESSAGES, 87, "Oliver Bearman")
    assert lap == 55
    assert text == "On lap 55, Oliver Bearman was shown the black-and-white flag, a last warning before a penalty for track limits."


def test_drive_through_penalty_wording():
    assert "got a drive-through penalty for speeding in the pit lane" in penalty_events(MESSAGES, 55, "Carlos Sainz")[0][1]


def test_car_numbers_must_match_exactly():
    assert penalty_events(MESSAGES, 8, "Nobody") == []  # car 81 and 87 are not car 8
    assert penalty_events(MESSAGES, 1, "Max Verstappen") == []


def test_deleted_lap_times_are_counted_per_driver():
    assert deleted_lap_times(MESSAGES, 4) == 2
    assert deleted_lap_times(MESSAGES, 81) == 0


def test_time_penalties_lists_lap_and_seconds():
    assert time_penalties(MESSAGES, 5) == [(21, 10)]  # the 'SERVED' repeat on lap 39 isn't a second penalty
    assert time_penalties(MESSAGES, 55) == []  # a drive-through isn't a time penalty


INCIDENTS = [
    msg(17, "INCIDENT INVOLVING CARS 6 (HAD) AND 63 (RUS) NOTED - CAUSING A COLLISION"),
    msg(20, "PIT LANE INCIDENT INVOLVING CAR 6 (HAD) NOTED - UNSAFE RELEASE"),
    msg(3, "INCIDENT INVOLVING CAR 6 (HAD) NOTED - LEAVING THE TRACK"),
]


def test_incident_before_finds_the_latest_one_in_range_with_the_other_cars():
    assert incident_before(INCIDENTS, 6, 26) == (17, [63])  # lap 3 is more than 10 laps back; pit lane ones don't count
    assert incident_before(INCIDENTS, 63, 18) == (17, [6])
    assert incident_before(INCIDENTS, 6, 16) is None  # noted after this lap
