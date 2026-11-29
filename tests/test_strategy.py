import pytest

from f1explained.strategy import why_pit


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
    reasons = why_pit("Lando Norris", nor_stints, 35, gap_ahead=1.8, gap_behind=1.2)
    assert any(r.startswith("Undercut") for r in reasons)
    assert any(r.startswith("Defence") for r in reasons)


def test_large_gaps_give_no_undercut(nor_stints):
    reasons = why_pit("Lando Norris", nor_stints, 35, gap_ahead=9.0, gap_behind=9.0)
    assert not any(r.startswith(("Undercut", "Defence")) for r in reasons)


def test_lap_within_one_still_matches(nor_stints):
    assert why_pit("Lando Norris", nor_stints, 15)  # stop was on lap 14


def test_lap_with_no_stop_raises(nor_stints):
    with pytest.raises(ValueError, match="No pit stop found"):
        why_pit("Lando Norris", nor_stints, 25)
