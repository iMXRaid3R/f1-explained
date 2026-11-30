"""Race conditions: the laps when the race was neutralised (red flag, safety car, virtual
safety car), from OpenF1 `race_control` messages, and the laps when it rained, from `weather`."""

from __future__ import annotations

from datetime import datetime

from .positions import lap_at

RED_FLAG = "red flag"
SAFETY_CAR = "safety car"
VSC = "virtual safety car"

Period = tuple[str, int, int]  # (kind, first lap, last lap)


def neutral_periods(messages: list[dict]) -> list[Period]:
    """Each neutralised period in the race, from messages like 'SAFETY CAR DEPLOYED' (lap 9)
    and 'SAFETY CAR IN THIS LAP' (lap 12). Lap numbers in these messages are the leader's."""
    periods: list[Period] = []
    started: dict[str, int] = {}  # safety car / VSC deployed but not ended yet: kind -> lap
    for m in sorted(messages, key=lambda m: m.get("date") or ""):
        lap, text = m.get("lap_number"), str(m.get("message") or "").upper()
        if lap is None:
            continue
        if m.get("flag") == "RED":
            # One lap either side: cars a lap down are on a different lap number than the leader.
            periods.append((RED_FLAG, lap - 1, lap + 1))
        elif m.get("category") == "SafetyCar":
            kind = VSC if "VSC" in text or "VIRTUAL" in text else SAFETY_CAR
            if "DEPLOYED" in text:
                for other, start in list(started.items()):  # e.g. a VSC turned into a full safety car
                    periods.append((other, start, lap))
                    del started[other]
                started[kind] = lap
            elif ("IN THIS LAP" in text or "ENDING" in text) and kind in started:
                periods.append((kind, started.pop(kind), lap))
    # A period with no 'ending' message: only count the lap it started on, rather than guess.
    periods += [(kind, start, start) for kind, start in started.items()]
    return periods


def neutralised_at(messages: list[dict], lap: int) -> str | None:
    """RED_FLAG, SAFETY_CAR or VSC if one was out on `lap`, otherwise None. A red flag wins."""
    kinds = {kind for kind, first, last in neutral_periods(messages) if first <= lap <= last}
    for kind in (RED_FLAG, SAFETY_CAR, VSC):
        if kind in kinds:
            return kind
    return None


def rain_laps(weather: list[dict], laps: list[dict]) -> list[int]:
    """The laps (by this driver's lap clock) when OpenF1's weather readings showed rain."""
    rainy = set()
    for reading in weather:
        if reading.get("rainfall") and reading.get("date"):
            lap = lap_at(laps, datetime.fromisoformat(reading["date"]))
            if lap:
                rainy.add(lap)
    return sorted(rainy)


def lap_ranges(laps: list[int]) -> str:
    """[1, 2, 3, 7, 8] -> 'laps 1-3 and 7-8'; [5] -> 'lap 5'."""
    ranges, start = [], None
    for i, lap in enumerate(laps):
        start = lap if start is None else start
        if i + 1 == len(laps) or laps[i + 1] != lap + 1:
            ranges.append(f"{start}-{lap}" if lap != start else f"{lap}")
            start = None
    text = ranges[0] if len(ranges) == 1 else ", ".join(ranges[:-1]) + " and " + ranges[-1]
    return f"{'lap' if laps == [laps[0]] else 'laps'} {text}"
