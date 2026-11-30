import pytest
import requests

from f1explained import api


class FakeResponse:
    """Stands in for requests.Response so http_fetch tests never touch the network."""

    def __init__(self, data=None, status_error=None, json_error=None, status_code=200):
        self.data = data
        self.status_code = status_code
        self.status_error = status_error
        self.json_error = json_error

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error

    def json(self):
        if self.json_error:
            raise self.json_error
        return self.data


def fake_get_returning(response):
    """Build a replacement for requests.get that records its call and returns `response`."""
    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append((url, params))
        return response

    return fake_get, calls


def test_find_session_matches_circuit_case_insensitively(fetch):
    session = api.find_session(2024, "monza", fetch=fetch)
    assert session["session_key"] == 1001


def test_find_session_matches_country(fetch):
    assert api.find_session(2024, "Italy", fetch=fetch)["session_key"] == 1001


def test_find_session_unknown_race_raises_and_lists_races(fetch):
    with pytest.raises(api.OpenF1Error, match="No Race session") as exc:
        api.find_session(2024, "Atlantis", fetch=fetch)
    assert "Try one of: Monza, Sakhir, Suzuka, Yas Island." in str(exc.value)


def test_find_session_country_with_two_races_asks_which():
    # Real 2024 calendar: Italy hosted Imola and Monza. Picking the first one silently was a bug.
    sessions = [
        {"session_key": 9515, "country_name": "Italy", "circuit_short_name": "Imola", "location": "Imola"},
        {"session_key": 9590, "country_name": "Italy", "circuit_short_name": "Monza", "location": "Monza"},
    ]
    fetch = lambda endpoint, **params: sessions
    with pytest.raises(api.OpenF1Error, match="'Italy' matches more than one Race in 2024: Imola, Monza"):
        api.find_session(2024, "Italy", fetch=fetch)
    assert api.find_session(2024, "Monza", fetch=fetch)["session_key"] == 9590


def test_find_session_ignores_accents():
    sessions = [{"session_key": 9636, "country_name": "Brazil", "circuit_short_name": "Interlagos", "location": "São Paulo"}]
    fetch = lambda endpoint, **params: sessions
    assert api.find_session(2024, "sao paulo", fetch=fetch)["session_key"] == 9636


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


def test_file_fetch_invalid_json_raises(tmp_path):
    (tmp_path / "stints.json").write_text("not json")
    with pytest.raises(api.OpenF1Error, match="not valid JSON"):
        api.file_fetch(tmp_path)("stints")


def test_file_fetch_object_instead_of_list_raises(tmp_path):
    # Used to crash with an AttributeError traceback.
    (tmp_path / "stints.json").write_text('{"oops": 1}')
    with pytest.raises(api.OpenF1Error, match="JSON list of objects"):
        api.file_fetch(tmp_path)("stints")


def test_http_fetch_returns_list_and_sends_params(monkeypatch):
    fake_get, calls = fake_get_returning(FakeResponse(data=[{"stint_number": 1}]))
    monkeypatch.setattr(api.requests, "get", fake_get)
    assert api.http_fetch("stints", session_key=1001) == [{"stint_number": 1}]
    assert calls == [(f"{api.BASE_URL}/stints", {"session_key": 1001})]


def test_http_fetch_connection_error_raises(monkeypatch):
    def broken_get(url, params=None, timeout=None):
        raise requests.ConnectionError("no internet")

    monkeypatch.setattr(api.requests, "get", broken_get)
    with pytest.raises(api.OpenF1Error, match="Could not get 'stints'"):
        api.http_fetch("stints")


def test_http_fetch_http_error_raises(monkeypatch):
    fake_get, _ = fake_get_returning(FakeResponse(status_error=requests.HTTPError("404 Not Found")))
    monkeypatch.setattr(api.requests, "get", fake_get)
    with pytest.raises(api.OpenF1Error, match="404"):
        api.http_fetch("stints")


def test_http_fetch_refusal_includes_openf1_detail(monkeypatch):
    refused = FakeResponse(data={"detail": "Live F1 session in progress"}, status_code=401)
    refused.status_error = requests.HTTPError("401 Client Error: Unauthorized", response=refused)
    fake_get, _ = fake_get_returning(refused)
    monkeypatch.setattr(api.requests, "get", fake_get)
    with pytest.raises(api.OpenF1Error, match=r"401 .*\(Live F1 session in progress\)"):
        api.http_fetch("sessions")


def test_http_401_explains_the_live_session_lock(monkeypatch):
    refused = FakeResponse(data={}, status_code=401)
    refused.status_error = requests.HTTPError("401 Client Error: Unauthorized", response=refused)
    fake_get, _ = fake_get_returning(refused)
    monkeypatch.setattr(api.requests, "get", fake_get)
    with pytest.raises(api.OpenF1Error, match="30 minutes before a session starts until 30 minutes after it ends"):
        api.http_fetch("sessions")


def test_other_http_errors_have_no_live_session_hint(monkeypatch):
    missing = FakeResponse(data={}, status_code=404)
    missing.status_error = requests.HTTPError("404 Not Found", response=missing)
    fake_get, _ = fake_get_returning(missing)
    monkeypatch.setattr(api.requests, "get", fake_get)
    with pytest.raises(api.OpenF1Error) as exc:
        api.http_fetch("sessions")
    assert "session is live" not in str(exc.value)


def test_http_fetch_bad_json_raises(monkeypatch):
    fake_get, _ = fake_get_returning(FakeResponse(json_error=ValueError("not JSON")))
    monkeypatch.setattr(api.requests, "get", fake_get)
    with pytest.raises(api.OpenF1Error):
        api.http_fetch("stints")


def test_http_fetch_non_list_response_raises(monkeypatch):
    fake_get, _ = fake_get_returning(FakeResponse(data={"detail": "Not found"}))
    monkeypatch.setattr(api.requests, "get", fake_get)
    with pytest.raises(api.OpenF1Error, match="Unexpected response"):
        api.http_fetch("stints")


def _http_error(status_code, data):
    """A fake response that fails with `status_code`, the way requests reports it."""
    response = FakeResponse(data=data, status_code=status_code)
    response.status_error = requests.HTTPError(f"{status_code} Client Error", response=response)
    return response


def test_http_404_no_results_is_an_empty_list(monkeypatch):
    # Real OpenF1 reply for a driver with no pit stops (Stroll, Sao Paulo 2024).
    fake_get, _ = fake_get_returning(_http_error(404, {"detail": "No results found."}))
    monkeypatch.setattr(api.requests, "get", fake_get)
    assert api.http_fetch("pit", session_key=9636, driver_number=18) == []


def test_http_429_says_to_wait(monkeypatch):
    fake_get, _ = fake_get_returning(_http_error(429, {"detail": "Rate limit exceeded. Max 30 requests/minute."}))
    monkeypatch.setattr(api.requests, "get", fake_get)
    with pytest.raises(api.OpenF1Error, match="Wait a minute"):
        api.http_fetch("intervals")


MEETINGS = [
    {"meeting_key": 1282, "year": 2026, "meeting_name": "Bahrain Grand Prix", "meeting_official_name": "FORMULA 1 GULF AIR BAHRAIN GRAND PRIX 2026"},
    {"meeting_key": 1308, "year": 2026, "meeting_name": "Bahrain Grand Prix", "meeting_official_name": "FORMULA 1 GULF AIR BAHRAIN GRAND PRIX IN MALAYSIA 2026"},
]
SESSIONS_2026 = [
    {"session_key": 11261, "meeting_key": 1282, "country_name": "Bahrain", "circuit_short_name": "Sakhir", "location": "Sakhir"},
    {"session_key": 11731, "meeting_key": 1308, "country_name": "Bahrain", "circuit_short_name": "Kuala Lumpur", "location": "Kuala Lumpur"},
]


def fake_fetch(endpoint, **params):
    return {"sessions": SESSIONS_2026, "meetings": MEETINGS}[endpoint]


def test_find_session_by_a_phrase_from_the_official_name():
    assert api.find_session(2026, "Malaysia", fetch=fake_fetch)["session_key"] == 11731


def test_find_session_by_grand_prix_name_is_still_ambiguous_when_two_share_it():
    with pytest.raises(api.OpenF1Error, match="Kuala Lumpur, Sakhir"):
        api.find_session(2026, "Bahrain Grand Prix", fetch=fake_fetch)


def test_meeting_names_are_empty_when_unavailable(fetch):
    assert api.meeting_names(2024, fetch) == {}  # the hand-written fixtures have no meetings.json
