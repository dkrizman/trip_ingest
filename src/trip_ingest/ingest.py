"""Task 6 — wire it together. Task 7 — and then make sure only two of these run at once."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Iterator

import psycopg

from trip_ingest.model import Report
from trip_ingest.errors import RowError
from trip_ingest.loader import load_trips
from trip_ingest.model import Report, Trip
from trip_ingest.slots import job_slot
from trip_ingest.reader import parse_row, read_drop
from trip_ingest.settings import database_url

log = logging.getLogger("trip_ingest")
log.setLevel(logging.INFO)


def _parsed(path: Path, rejects: Path, counts: dict[str, int]) -> Iterator[Trip]:
    """Yield the parsed rows from `path`, writing any rejects to `rejects` and updating `counts`."""
    with rejects.open("w", encoding="utf-8") as reject_file:
        for row in read_drop(path):
            try:
                trip = parse_row(row)
                counts["good"] += 1
                yield trip
            except RowError as e:
                counts["bad"] += 1
                reject_file.write(json.dumps({"row": row, "reason": str(e), "error": type(e).__name__}) + "\n")

def ingest_drop(conn: psycopg.Connection, path: Path, rejects_dir: Path) -> Report:
    """Read one drop, load the good rows, write the bad ones aside, and report what happened.

    A rejected row must not stop the job, and it must not vanish either: write it to
    `rejects_dir/<drop-name>.rejects.jsonl`, one JSON object per line, each carrying the original row
    and why it was rejected. Somebody will have to fix these in the morning.
    """
    rejects_dir.mkdir(parents=True, exist_ok=True)
    counts = {"good": 0, "bad": 0}
    rejects = rejects_dir / f"{path.stem}.rejects.jsonl"
    loaded = load_trips(conn, _parsed(path, rejects, counts))
    conn.commit()
    if counts["bad"] == 0:
        rejects.unlink(missing_ok=True)
    return Report(read = counts["good"], loaded=loaded, rejected=counts["bad"])

def _ingest_all(conn: psycopg.Connection, drops: list[Path], rejects_dir: Path) -> Report:
    """Ingest every drop in `drops`, returning the totals across all of them."""
    totals = Report(read=0, loaded=0, rejected=0)
    for drop in drops:
        one = ingest_drop(conn, drop, rejects_dir)
        log.info(f"Processed {drop.name}: {one.read} read, {one.loaded} loaded, {one.rejected} rejected")
        totals = Report(read=totals.read + one.read, loaded=totals.loaded + one.loaded, rejected=totals.rejected + one.rejected)
    return totals

def run_job(drop_dir: Path, rejects_dir: Path = Path("rejects")) -> Report:
    """Ingest every `*.jsonl` in `drop_dir` and return the totals across all of them.

    Task 6. Log a structured summary — one line, at INFO, naming the counts — so that a person on
    call at 3am can tell what happened without opening the database.

    Task 7. Two of these may run at once. A third must wait.
    """
    drops = sorted(drop_dir.glob("*.jsonl"))
    log.info(f"Found {len(drops)} drops in {drop_dir}")
    # with psycopg.connect(database_url()) as conn:
    #     report = _ingest_all(conn, drops, rejects_dir)
    with job_slot("ingest", max_slots=2):
        with psycopg.connect(database_url()) as conn:
            report = _ingest_all(conn, drops, rejects_dir)
    log.info(f"Total: {report.read} read, {report.loaded} loaded, {report.rejected} rejected")
    return report
