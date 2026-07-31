"""Task 5 — put the trips in the database."""
from __future__ import annotations

from typing import Iterable

import psycopg
from psycopg import sql

from trip_ingest.model import Trip

def _flush(conn: psycopg.Connection, batch: list[Trip]) -> int:
    total_inserted_rows = 0
    with conn.cursor() as cur:
        for trip in batch:
            cur.execute(
                "INSERT INTO trips (trip_id, station_id, started_at, distance_m) " \
                "VALUES (%s, %s, %s, %s) " \
                "ON CONFLICT (trip_id) DO NOTHING",
                (trip.trip_id, trip.station_id, trip.started_at, trip.distance_m)
            )
            total_inserted_rows += cur.rowcount
        conn.commit()
        return total_inserted_rows


def load_trips(conn: psycopg.Connection, trips: Iterable[Trip], batch_size: int = 1_000) -> int:
    """Insert `trips`, returning how many rows the database did not already have.

    `trips` is an iterable and may be a generator over a file larger than memory — consume it once,
    in batches, and do not build a list of the whole thing.

    Re-running last night's drop must insert nothing and return 0. The database already knows which
    trips it has; ask it, rather than reading it all back to check.
    """
    inserted, batch = 0, []
    for trip in trips:
        batch.append(trip)
        if len(batch)>=batch_size:
            inserted += _flush(conn, batch)
            batch.clear()
    if batch:
        inserted += _flush(conn, batch)
    return inserted
