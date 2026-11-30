"""Save real OpenF1 responses for a few races into tests/fixtures/<folder>/, for offline tests.

Run it by hand with `uv run python scripts/capture_fixtures.py [folder ...]` while OpenF1 is open (no live
session); tests never run it. OpenF1 allows about 30 requests a minute, so it pauses between races.
To keep the files small, two endpoints are trimmed (everything else is saved as OpenF1 sent it):
- `laps` keeps only the fields the code reads (LAP_FIELDS), for every driver.
- `intervals` (about 3 MB a race) is only saved for the race with a `gaps_driver`, and only the
  readings from the minute before that driver's stops; that is all `gaps.py` looks at for them.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path

from f1explained.api import http_fetch
from f1explained.gaps import FRESH_S

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

LAP_FIELDS = ("session_key", "driver_number", "lap_number", "date_start", "lap_duration", "is_pit_out_lap")

# folder: (session_key, driver whose gaps to keep, or None to skip intervals)
RACES = {
    "monza_2024": (9590, 4),  # 2024 Italian GP, dry; Lando Norris
    "sao_paulo_2024": (9636, None),  # 2024 Sao Paulo GP: rain, a red flag, retirements, a DSQ
    "kuala_lumpur_2026": (11731, None),  # 2026 race in Malaysia (filed as Bahrain): safety cars, gaps in tyre data
    "las_vegas_2026": (11420, None),  # 2026 Las Vegas GP: Hadjar's long stop for a new front wing
}


def save(folder: Path, endpoint: str, rows: list[dict]) -> None:
    (folder / f"{endpoint}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{folder.name}/{endpoint}: {len(rows)} rows")


def keep_near_stops(intervals: list[dict], laps: list[dict], stints: list[dict]) -> list[dict]:
    """Only the interval readings from the FRESH_S seconds before each stop lap starts."""
    ordered = sorted(stints, key=lambda s: s["stint_number"])
    stop_laps = {s["lap_end"] for s in ordered[:-1]}
    starts = [datetime.fromisoformat(l["date_start"]) for l in laps if l["lap_number"] in stop_laps and l["date_start"]]

    def near_a_stop(row: dict) -> bool:
        if not row.get("date"):
            return False
        at = datetime.fromisoformat(row["date"])
        return any(0 <= (start - at).total_seconds() <= FRESH_S for start in starts)

    return [r for r in intervals if near_a_stop(r)]


def capture(folder_name: str, session_key: int, gaps_driver: int | None) -> None:
    folder = FIXTURES / folder_name
    folder.mkdir(parents=True, exist_ok=True)
    sessions = http_fetch("sessions", session_key=session_key)
    save(folder, "sessions", sessions)
    save(folder, "meetings", http_fetch("meetings", meeting_key=sessions[0]["meeting_key"]))
    for endpoint in ("drivers", "stints", "pit", "race_control", "session_result", "position"):
        save(folder, endpoint, http_fetch(endpoint, session_key=session_key))
    time.sleep(30)  # stay under OpenF1's 30 requests a minute
    for endpoint in ("overtakes", "championship_drivers", "weather"):
        save(folder, endpoint, http_fetch(endpoint, session_key=session_key))
    laps = [{k: lap.get(k) for k in LAP_FIELDS} for lap in http_fetch("laps", session_key=session_key)]
    save(folder, "laps", laps)
    if gaps_driver is not None:
        time.sleep(30)  # intervals is the biggest request; give the rate limit some room
        mine = [lap for lap in laps if lap["driver_number"] == gaps_driver]
        stints = http_fetch("stints", session_key=session_key, driver_number=gaps_driver)
        save(folder, "intervals", keep_near_stops(http_fetch("intervals", session_key=session_key), mine, stints))


def main() -> None:
    wanted = sys.argv[1:] or list(RACES)  # e.g. `capture_fixtures.py sao_paulo_2024` for just one
    for i, folder_name in enumerate(wanted):
        session_key, gaps_driver = RACES[folder_name]
        if i:
            time.sleep(60)  # stay under OpenF1's rate limit
        capture(folder_name, session_key, gaps_driver)


if __name__ == "__main__":
    main()
