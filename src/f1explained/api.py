"""OpenF1 access. Network and file-backed fetchers share one signature
(`fetch(endpoint, **params) -> list[dict]`) so tests and CI never need the network."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Callable

import requests

BASE_URL = "https://api.openf1.org/v1"

# OpenF1 treats a session as live from this many minutes before it starts until this many
# after it ends. During that time free users get no data at all, not even past races.
LIVE_MARGIN_MIN = 30

Fetch = Callable[..., list]

# OpenF1's `detail` when a query matches nothing. It sends this with a 404 instead of an empty list.
NO_RESULTS = "No results found."


class OpenF1Error(Exception):
    """Raised when data can't be fetched or something isn't found."""


def _detail(resp) -> str:
    """OpenF1 explains most refusals in a JSON `detail` field; return it in brackets, or ''."""
    try:
        detail = resp.json().get("detail")
    except (AttributeError, ValueError):  # no response, not JSON, or not a dict
        return ""
    return f" ({detail})" if detail else ""


def http_fetch(endpoint: str, **params) -> list:
    try:
        resp = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except requests.HTTPError as exc:
        status = getattr(exc.response, "status_code", None)
        if status == 404 and _detail(exc.response) == f" ({NO_RESULTS})":
            return []  # OpenF1 answers "nothing matched" with a 404, e.g. a driver who never pitted
        message = f"OpenF1 refused '{endpoint}': {exc}{_detail(exc.response)}"
        if status == 429:
            message += "\nOpenF1 allows about 30 requests a minute for free. Wait a minute and try again."
        if status == 401:  # the free API has no logins, so 401 = live lock
            message += (
                f"\nThis usually means an F1 session is live: OpenF1 pauses free access from {LIVE_MARGIN_MIN} "
                f"minutes before a session starts until {LIVE_MARGIN_MIN} minutes after it ends, even for past races. "
                "Try again later, or use saved files, e.g. `f1 menu --data-dir tests/fixtures`."
            )
        raise OpenF1Error(message) from exc
    except (requests.RequestException, ValueError) as exc:
        raise OpenF1Error(f"Could not get '{endpoint}' from OpenF1: {exc}") from exc
    # OpenF1 normally returns a list; an error comes back as a dict like {"detail": "..."}.
    if not isinstance(data, list):
        raise OpenF1Error(f"Unexpected response for '{endpoint}' from OpenF1: {data}")
    return data


def file_fetch(data_dir: str | Path) -> Fetch:
    """Fetcher that reads `<data_dir>/<endpoint>.json` and filters by params."""
    base = Path(data_dir)

    def fetch(endpoint: str, **params) -> list:
        path = base / f"{endpoint}.json"
        if not path.exists():
            raise OpenF1Error(f"No data file for '{endpoint}' in {base}")
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise OpenF1Error(f"{path} is not valid JSON: {exc}") from exc
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise OpenF1Error(f"{path} should contain a JSON list of objects, like an OpenF1 response")
        return [
            item
            for item in items
            if all(str(item.get(k)) == str(v) for k, v in params.items())
        ]

    return fetch


def _plain(text: str) -> str:
    """Lower case without accents, so 'Sao Paulo' matches OpenF1's 'São Paulo'."""
    decomposed = unicodedata.normalize("NFKD", text)  # 'ã' becomes 'a' plus a separate accent mark
    return "".join(c for c in decomposed if not unicodedata.combining(c)).strip().lower()


def _meeting_matches(meeting: dict, wanted: str) -> bool:
    """Does `wanted` name this Grand Prix? 'sao paulo grand prix', 'sao paulo' or a phrase from
    the official name, e.g. 'malaysia' in 'FORMULA 1 ... BAHRAIN GRAND PRIX IN MALAYSIA 2026'."""
    name = _plain(meeting.get("meeting_name") or "")
    official = _plain(meeting.get("meeting_official_name") or "")
    return (bool(name) and wanted in (name, name.removesuffix(" grand prix"))) or f" {wanted} " in f" {official} "


def meeting_names(year: int, fetch: Fetch = http_fetch) -> dict[int, dict]:
    """The season's OpenF1 `meetings` (Grand Prix weekends) by meeting_key, or {} if unavailable."""
    try:
        return {m["meeting_key"]: m for m in fetch("meetings", year=year) if m.get("meeting_key")}
    except OpenF1Error:
        return {}


def find_session(year: int, race: str, session_name: str = "Race", fetch: Fetch = http_fetch) -> dict:
    """Find one session by year and a race name: country, circuit or location first, then the
    Grand Prix name (which costs one more request, so it's only tried when the others miss)."""
    sessions = fetch("sessions", year=year, session_name=session_name)
    wanted = _plain(race)
    matches = [
        s for s in sessions
        if any(n and _plain(n) == wanted for n in (s.get("country_name"), s.get("circuit_short_name"), s.get("location")))
    ]
    if not matches:
        meetings = meeting_names(year, fetch)
        matches = [s for s in sessions if _meeting_matches(meetings.get(s.get("meeting_key"), {}), wanted)]
    if len(matches) == 1:
        return matches[0]
    if matches:  # a country with more than one race, e.g. Italy 2024 (Imola and Monza)
        options = ", ".join(sorted(s.get("location") or "?" for s in matches))
        raise OpenF1Error(f"'{race}' matches more than one {session_name} in {year}: {options}. Use one of those instead.")
    # Race names can surprise you, so list the places to try.
    places = sorted({s["location"] for s in sessions if s.get("location")})
    hint = f" Try one of: {', '.join(places)}." if places else ""
    raise OpenF1Error(f"No {session_name} session found for '{race}' in {year}.{hint}")


def find_driver(drivers: list, ident: str) -> dict:
    """Match a driver by 3-letter acronym (VER) or car number (1)."""
    ident = ident.strip().upper()
    for d in drivers:
        if str(d.get("name_acronym", "")).upper() == ident or str(d.get("driver_number")) == ident:
            return d
    raise OpenF1Error(f"No driver '{ident}' in this session")
