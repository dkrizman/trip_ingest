"""Tasks 2 and 3 — get rows out of a file, and turn them into trips."""
from __future__ import annotations

from pathlib import Path
from typing import Iterator

from trip_ingest.model import RawRow, Trip
import json
from trip_ingest import errors
from datetime import datetime


def read_drop(path: Path) -> Iterator[RawRow]:
    """Yield one raw JSON object per line of a `.jsonl` drop.

    Task 2. A drop is a night's trips: it does not fit in memory, and on a bad night it does not fit
    on the machine. Nothing that reads it may hold more than one line at a time.
    """
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)



def parse_row(raw: RawRow) -> Trip:
    """
    Turn one raw JSON object into a `Trip`, or raise. Task 3.
    """

    required_fields = ["trip_id", "station_id", "distance_m"]
    for field in required_fields:
        if field not in raw:
            raise errors.MissingField(f"Required field missing: {field}")

    try:
        started_at = datetime.fromisoformat(raw["started_at"])
    except:
        raise errors.BadTimestamp(f"started_at is malformed: {raw.get('started_at')}")

    distance_m = float(raw["distance_m"])
    if distance_m<0:
        raise errors.NegativeDistance(f"distance_m is not a valid number: {raw.get('distance_m')}")

    try:
        return Trip(
            trip_id=raw["trip_id"],
            station_id=raw["station_id"],
            started_at=started_at,
            distance_m=distance_m,
        )
    except Exception as e:
        raise errors.JobError(f"Failed to construct Trip: {e}") from e
