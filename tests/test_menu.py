import builtins
from datetime import datetime, timezone

from f1explained.api import OpenF1Error
from f1explained.cli import main
from f1explained.menu import choose, race_status, remember, run_menu

NOW = datetime(2024, 12, 1, tzinfo=timezone.utc)  # after Monza, a week before Abu Dhabi (fixtures)


def scripted(*answers):
    """Fake `ask` that gives the answers in order, and a `say` that records the output."""
    remaining = list(answers)
    printed = []

    def ask(prompt):
        printed.append(prompt)
        return remaining.pop(0)

    return ask, printed.append, printed


def run(fetch, *answers, now=NOW):
    ask, say, printed = scripted(*answers)
    code = run_menu(fetch, ask=ask, say=say, now=now)
    return code, "\n".join(printed)


def test_races_are_listed_by_date_and_drivers_by_name(fetch):
    # Season Enter (2024), Monza is race 3, then quit at the driver list.
    code, out = run(fetch, "1", "", "3", "q")
    assert code == 0
    assert out.index("Bahrain") < out.index("Italy (Monza)")
    assert "1. Lando Norris (NOR, McLaren)" in out
    assert "2. Max Verstappen (VER, Red Bull Racing)" in out


def test_race_story_from_menu(fetch):
    code, out = run(fetch, "1", "2024", "3", "1", "1", "q")
    assert code == 0
    assert "Why did they pit? (stops on laps 14, 35)" in out
    assert "Overall that was a two-stop strategy." in out


def test_why_pit_asks_which_stop_and_uses_gap_data(fetch):
    # Lando Norris -> "Why did they pit?" -> second stop (lap 35)
    code, out = run(fetch, "1", "2024", "3", "1", "2", "2", "q")
    assert "Which stop?" in out
    assert "Defence: the car behind was 1.2s back" in out


def test_single_stop_skips_the_stop_question(fetch):
    code, out = run(fetch, "1", "2024", "3", "2", "2", "q")
    assert "Why did they pit? (stop on lap 20)" in out
    assert "Which stop?" not in out
    assert "Max Verstappen came in from medium tyres" in out


def test_glossary_from_menu_suggests_close_terms(fetch):
    code, out = run(fetch, "1", "2024", "3", "1", "3", "undercu", "q")
    assert "Did you mean: undercut?" in out


def test_glossary_comes_first_without_picking_a_race():
    def no_network(endpoint, **params):
        raise AssertionError("looking up a term shouldn't fetch any race data")

    code, out = run(no_network, "2", "undercut", "2", "drs", "q")
    assert code == 0
    assert "undercut: Pitting before a rival" in out
    assert "drs: Drag Reduction System" in out
    assert "Which season?" not in out


def test_bad_answers_are_asked_again():
    ask, say, printed = scripted("0", "abc", "", "3", "2")
    assert choose(ask, say, "Pick one:", ["a", "b", "c"]) == 2
    assert sum("Please type a number from 1 to 3" in line for line in printed) == 3


def test_bad_year_and_empty_season_are_asked_again(fetch):
    code, out = run(fetch, "1", "1999", "2023", "q")  # 1999 is out of range; fixtures have no 2023 races
    assert code == 0
    assert "Please type a year from 2023 to 2024." in out
    assert "No races found for 2023." in out


def test_race_without_data_is_marked_after_trying_it(fetch):
    code, out = run(fetch, "1", "2024", "1", "q")  # Bahrain has no driver data in the fixtures
    assert "OpenF1 has no data for that race" in out
    first_list, second_list = out.split("Races in 2024:")[1:]
    assert "Bahrain (Sakhir)  [no data]" not in first_list
    assert "Bahrain (Sakhir)  [no data]" in second_list


def test_cancelled_race_is_marked_and_explained(fetch):
    code, out = run(fetch, "1", "2024", "2", "q")  # Japan 2024 is cancelled in the fixtures
    assert "2024-04-07  Japan (Suzuka)  [cancelled]" in out
    assert "That race was cancelled" in out
    assert "Drivers:" not in out


def test_upcoming_race_is_marked_and_explained(fetch):
    code, out = run(fetch, "1", "2024", "4", "q")
    assert "2024-12-08  United Arab Emirates (Yas Marina Circuit)  [upcoming, no data yet]" in out
    assert "That race hasn't happened yet (it starts 2024-12-08)" in out
    assert "Drivers:" not in out


def test_live_race_is_marked_and_explained(fetch):
    code, out = run(fetch, "1", "2024", "4", "q", now=datetime(2024, 12, 8, 14, 0, tzinfo=timezone.utc))
    assert "[live now, data after the race]" in out
    assert "That race is live right now" in out


def test_race_status_from_dates():
    race = {"date_start": "2024-12-08T13:00:00+00:00", "date_end": "2024-12-08T15:00:00+00:00"}
    at = lambda hour, minute: datetime(2024, 12, 8, hour, minute, tzinfo=timezone.utc)
    assert race_status(race, at(12, 29)) == "upcoming"
    assert race_status(race, at(12, 30)) == "live"  # OpenF1 locks data 30 min before the start
    assert race_status(race, at(15, 29)) == "live"  # ...and until 30 min after the end
    assert race_status(race, at(15, 30)) is None
    assert race_status({}, NOW) is None  # no dates: treat as a normal past race
    assert race_status({"date_start": "soon"}, NOW) is None  # unreadable date
    no_end = {"date_start": "2024-12-08T13:00:00+00:00"}
    assert race_status(no_end, at(13, 29)) == "live" and race_status(no_end, at(13, 30)) is None


def test_cli_menu_command_quits_on_ctrl_d(monkeypatch, capsys, data_dir):
    def end_of_input(prompt):
        raise EOFError

    monkeypatch.setattr(builtins, "input", end_of_input)
    assert main(["menu", "--data-dir", str(data_dir)]) == 0


def test_plain_f1_opens_the_menu(monkeypatch, capsys):
    monkeypatch.setattr(builtins, "input", lambda prompt: "q")
    assert main([]) == 0  # quits at the season question, before any network call
    assert "F1 explained" in capsys.readouterr().out


def test_pick_another_driver_from_the_same_race(fetch):
    # Norris's story, then "Pick another driver" -> Verstappen's story, without restarting.
    code, out = run(fetch, "1", "2024", "3", "1", "1", "4", "2", "1", "q")
    assert code == 0
    assert "Lando Norris started the race on soft tyres." in out
    assert "Max Verstappen started the race on" in out
    assert out.count("Drivers:") == 2
    assert out.count("Races in 2024:") == 1


def test_pick_another_race(fetch):
    code, out = run(fetch, "1", "2024", "3", "1", "5", "q")
    assert out.count("Races in 2024:") == 2


def test_b_goes_back_one_step_at_a_time(fetch):
    # driver questions -> drivers -> races -> season -> first question, then quit there.
    code, out = run(fetch, "1", "2024", "3", "1", "b", "b", "b", "b", "q")
    assert code == 0
    assert out.count("Drivers:") == 2  # once to pick Norris, once after going back from Norris
    assert out.count("Races in 2024:") == 2
    assert out.count("Which season?") == 2
    assert out.count("What would you like to do?") == 2


def test_b_is_not_offered_on_the_first_question():
    ask, say, printed = scripted("b", "q")
    assert choose(ask, say, "Pick one:", ["a", "b"]) is None
    assert "Please type a number from 1 to 2, or q to quit." in printed


def test_remember_makes_each_request_once():
    calls = []

    def counting(endpoint, **params):
        calls.append((endpoint, params))
        return [{"n": len(calls)}]

    fetch = remember(counting)
    assert fetch("pit", session_key=1) == fetch("pit", session_key=1) == [{"n": 1}]
    assert fetch("pit", session_key=2) == [{"n": 2}]  # different params: a new request
    assert len(calls) == 2


def test_remember_does_not_keep_errors():
    attempts = []

    def flaky(endpoint, **params):
        attempts.append(endpoint)
        if len(attempts) == 1:
            raise OpenF1Error("429 Too Many Requests")
        return []

    fetch = remember(flaky)
    try:
        fetch("pit")
    except OpenF1Error:
        pass
    assert fetch("pit") == [] and len(attempts) == 2


def test_another_driver_reuses_the_race_wide_data(fetch):
    calls = []

    def counting(endpoint, **params):
        calls.append(endpoint)
        return fetch(endpoint, **params)

    run(counting, "1", "2024", "3", "1", "4", "2", "q")  # Norris, then Verstappen
    assert calls.count("pit") == 1 and calls.count("race_control") == 1 and calls.count("drivers") == 1
    assert calls.count("stints") == 2  # stints are per driver, so fetched for each
