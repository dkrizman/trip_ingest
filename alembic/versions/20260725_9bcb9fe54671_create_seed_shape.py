"""create seed shape

Revision ID: 9bcb9fe54671
Revises: 14c54e0ab990
Create Date: 2026-07-25 16:18:50.869941
"""
from __future__ import annotations

from alembic import op

revision = '9bcb9fe54671'
down_revision = '14c54e0ab990'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE job_slots (
        job_name  text    PRIMARY KEY,
        capacity  integer NOT NULL CHECK (capacity > 0),
        in_use    integer NOT NULL DEFAULT 0,
        CONSTRAINT in_use_within_capacity CHECK (in_use >= 0 AND in_use <= capacity)
    )
    """)
    op.execute("INSERT INTO job_slots (job_name, capacity, in_use) VALUES ('ingest', 2, 0)")


def downgrade() -> None:
    op.execute("DROP TABLE job_slots")
