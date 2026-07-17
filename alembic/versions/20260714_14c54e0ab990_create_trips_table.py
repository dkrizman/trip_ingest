"""create trips table

Revision ID: 14c54e0ab990
Revises:
Create Date: 2026-07-14 20:26:04.206245
"""

from __future__ import annotations

from alembic import op

revision = "14c54e0ab990"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE trips (
    trip_id text PRIMARY KEY,
    station_id text NOT NULL,
    started_at timestamptz NOT NULL,
    distance_m INTEGER NOT NULL CHECK (distance_m >=0)
    )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE trips")
