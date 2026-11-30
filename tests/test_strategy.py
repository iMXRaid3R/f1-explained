import pytest

from f1explained.conditions import RED_FLAG, SAFETY_CAR
from f1explained.models import Pit, Stint
from f1explained.strategy import StopContext, damage_reason, fade_reason, rain_evidence, served_penalty, weather_reason, why_pit


def test_worn_soft_tyres_are_flagged(nor_stints):
    reasons = why_pit("Lando Norris", nor_stints, 14)
    assert reasons[0].startswith("Lando Norris came in from soft tyres")
    assert any("Tyre wear" in r for r in reasons)


def test_early_stop_is_called_strategic(ver_stints):
    # 20 laps on mediums (typical life ~28) is under the wear threshold
    reasons = why_pit("Max Verstappen", ver_stints, 20)
    assert any("strategic choice" in r for r in reasons)
    assert not any("Tyre wear" in r for r in reasons)


def test_undercut_and_defence_reasons(nor_stints):
    reasons = why_pit("Lando Norris", nor_stints, 35, StopContext(gap_ahead=1.8, gap_behind=1.2))
    assert any(r.startswith("Undercut") for r in reasons)
    assert any(r.startswith("Defence") for r in reasons)


def test_large_gaps_give_no_undercut(nor_stints):
    reasons = why_pit("Lando Norris", nor_stints, 35, StopContext(gap_ahead=9.0, gap_behind=9.0))
    assert not any(r.startswith(("Undercut", "Defence")) for r in reasons)


def test_lap_within_one_still_matches(nor_stints):
    assert why_pit("Lando Norris", nor_stints, 15)  # stop was on lap 14


def test_lap_with_no_stop_raises(nor_stints):
    with pytest.raises(ValueError, match="No pit stop found"):
        why_pit("Lando Norris", nor_stints, 25)


def stints(*compounds_and_ends):
    """Build stints from (compound, last lap) pairs, each starting the lap after the one before."""
    result, start = [], 1
    for number, (compound, end) in enumerate(compounds_and_ends, start=1):
        result.append(Stint(driver_number=11, number=number, lap_start=start, lap_end=end, compound=compound))
        start = end + 1
    return result


def test_switch_to_full_wets_is_explained_by_rain_not_wear():
    # Perez, Sao Paulo 2024: 27 laps on intermediates, then full wets as the rain got heavier.
    reasons = why_pit("Sergio Perez", stints(("INTERMEDIATE", 27), ("WET", 32)), 27, StopContext(gap_ahead=1.0))
    assert reasons[1].startswith("Heavy rain")
    assert not any("Tyre wear" in r or "Undercut" in r or "trades speed" in r for r in reasons)


def test_weather_reasons_for_each_kind_of_change():
    assert weather_reason("WET", "INTERMEDIATE").startswith("The rain was easing")
    assert weather_reason("SOFT", "INTERMEDIATE").startswith("Rain:")
    assert weather_reason("INTERMEDIATE", "SOFT").startswith("The track was drying")
    assert weather_reason("SOFT", "HARD") is None
    assert weather_reason("INTERMEDIATE", "INTERMEDIATE") is None


def test_red_flag_tyre_change_gets_only_the_red_flag_reason():
    reasons = why_pit("Max Verstappen", stints(("INTERMEDIATE", 32), ("INTERMEDIATE", 69)), 32, StopContext(gap_ahead=1.0, neutral=RED_FLAG))
    assert len(reasons) == 2
    assert reasons[1].startswith("Red flag: the race was stopped")


def test_safety_car_stop_is_cheap_and_ignores_gaps():
    reasons = why_pit("Max Verstappen", stints(("SOFT", 9), ("SOFT", 55)), 9, StopContext(gap_ahead=1.0, gap_behind=0.5, neutral=SAFETY_CAR))
    assert reasons[1].startswith("Cheap stop: the safety car was out")
    assert not any("Undercut" in r or "Defence" in r for r in reasons)


def test_one_lap_old_tyres_is_singular():
    reasons = why_pit("Max Verstappen", stints(("INTERMEDIATE", 1), ("SOFT", 55)), 1)
    assert "tyres that were 1 lap old" in reasons[0]


USUAL = [2.2, 2.9, 3.1, 3.4, 3.6, 4.0, 13.4]  # stationary times; the middle one is 3.4s


def test_normal_stop_is_not_damage():
    assert damage_reason(4.0, USUAL) is None
    assert damage_reason(None, USUAL) is None
    assert damage_reason(13.4, []) is None


def test_long_stop_suggests_damage_and_names_an_incident():
    # Hadjar, Las Vegas 2026: 13.4s stationary for a new front wing.
    text = damage_reason(13.4, USUAL, "an incident with George Russell noted on lap 17")
    assert text.startswith("Long stop: the car was stationary for 13.4s, when most stops in this race took about 3.4s.")
    assert "new front wing" in text
    assert text.endswith("It came after an incident with George Russell noted on lap 17, so damage is the likely reason.")


def test_penalty_served_at_the_next_stop():
    # Hamilton, Las Vegas 2026: 10s penalty on lap 17, 13.6s stationary at the lap-20 stop.
    stop = Pit(44, 20, 32.5, stationary=13.6)
    assert served_penalty(stop, [stop], [(17, 10)], USUAL) == (17, 10)


def test_penalty_already_served_at_an_earlier_stop_does_not_count():
    first, second = Pit(44, 18, 32.0, stationary=13.0), Pit(44, 30, 32.5, stationary=13.6)
    assert served_penalty(second, [first, second], [(17, 10)], USUAL) is None


def test_penalty_not_counted_if_the_stop_was_too_short_to_serve_it():
    stop = Pit(44, 20, 22.0, stationary=3.0)
    assert served_penalty(stop, [stop], [(17, 10)], USUAL) is None


def test_long_stop_replaces_wear_and_rival_reasons():
    reasons = why_pit("Isack Hadjar", stints(("MEDIUM", 26), ("SOFT", 50)), 26, StopContext(gap_ahead=1.0, long_stop="Long stop: ...", rivals=("Undercut on ...",)))
    assert reasons[1:] == ["Long stop: ..."]


def test_rival_sentences_come_before_the_compound_line():
    reasons = why_pit("Lando Norris", stints(("MEDIUM", 14), ("HARD", 53)), 14, StopContext(rivals=("Undercut on Charles Leclerc ...",)))
    assert reasons[2] == "Undercut on Charles Leclerc ..."
    assert reasons[3].startswith("Changing compound")


def test_fade_reason_wear_holding_and_faster():
    assert fade_reason("SOFT", 82.3, 83.2).startswith("Tyre wear: lap times on these softs had dropped off by 0.9s a lap (from about 1:22.300")
    assert "only 0.2s a lap slower" in fade_reason("HARD", 82.0, 82.2)
    assert "even 0.4s a lap quicker than early in the stint, as the fuel burned off" in fade_reason("MEDIUM", 83.0, 82.6)


def test_real_lap_times_are_used_instead_of_typical_tyre_life():
    reasons = why_pit("Lando Norris", stints(("SOFT", 14), ("MEDIUM", 53)), 14, StopContext(fade=(82.3, 83.2)))
    assert reasons[1].startswith("Tyre wear: lap times on these softs had dropped off by 0.9s")
    assert not any("usually last about" in r for r in reasons)


def test_rain_evidence_for_each_case():
    assert rain_evidence(None, True) == ""
    assert rain_evidence(True, True) == " OpenF1's weather station was recording rain at the time."
    assert "probably still wet from earlier" in rain_evidence(False, True)
    assert "the rain had stopped" in rain_evidence(False, False)
    assert "still recording some rain" in rain_evidence(True, False)
