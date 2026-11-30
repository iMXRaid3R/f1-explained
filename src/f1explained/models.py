"""Small data classes parsed from OpenF1 JSON."""

from __future__ import annotations

from dataclasses import dataclass


def _number(d: dict, field: str, kind=int):
    """Read a required number from an API row, with a clear error if it's missing or bad."""
    if d.get(field) is None:
        raise ValueError(f"Data row is missing '{field}': {d}")
    try:
        return kind(d[field])
    except (TypeError, ValueError):
        raise ValueError(f"Data row has a bad '{field}' value {d[field]!r}") from None


def _optional_number(d: dict, field: str, kind=int, default=None):
    """Like _number, but returns `default` when the field is missing or null."""
    if d.get(field) is None:
        return default
    return _number(d, field, kind)


@dataclass(frozen=True)
class Stint:
    driver_number: int
    number: int
    lap_start: int
    lap_end: int | None
    compound: str
    tyre_age_at_start: int = 0

    @property
    def laps(self) -> int | None:
        """Number of laps in the stint, or None if the stint is still open."""
        if self.lap_end is None:
            return None
        return self.lap_end - self.lap_start + 1

    @classmethod
    def from_api(cls, d: dict) -> "Stint":
        return cls(
            driver_number=_number(d, "driver_number"),
            number=_number(d, "stint_number"),
            lap_start=_number(d, "lap_start"),
            lap_end=_optional_number(d, "lap_end"),
            compound=str(d.get("compound") or "UNKNOWN").upper(),
            tyre_age_at_start=_optional_number(d, "tyre_age_at_start", default=0),
        )


@dataclass(frozen=True)
class Pit:
    driver_number: int
    lap: int
    duration: float | None  # seconds in the pit lane, entry to exit
    stationary: float | None = None  # seconds stopped in the pit box (OpenF1 `stop_duration`)
    date: str | None = None  # when OpenF1 recorded the stop (ISO time), to tell pit-lane place swaps from passes

    @classmethod
    def from_api(cls, d: dict) -> "Pit":
        return cls(
            driver_number=_number(d, "driver_number"),
            lap=_number(d, "lap_number"),
            duration=_optional_number(d, "pit_duration", kind=float),
            stationary=_optional_number(d, "stop_duration", kind=float),
            date=d.get("date"),
        )
