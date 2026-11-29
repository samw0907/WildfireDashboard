"""add display-only simplified perimeter to fires

Revision ID: e3b8d5a1c6f7
Revises: c7a1e9d4f2b3
Create Date: 2026-11-29 00:00:00.000000

GET /api/fires was serving full-resolution NIFC perimeters (~55 MB for
~375 fires), which drove most of the backend's Railway memory cost. The
list now serves a simplified copy (app/geo.simplify_for_display). Ingestion
fills it for fires still in the feed. This migration backfills every
existing fire, including historical ones that will never be re-ingested.
It reads one fire at a time to keep the pre-deploy container's memory flat.

Idempotent (IF NOT EXISTS / only NULL rows), so a duplicate concurrent
deploy can't fail on it, which happened with the previous migration.
"""
import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.geo import simplify_for_display


# revision identifiers, used by Alembic.
revision: str = 'e3b8d5a1c6f7'
down_revision: Union[str, Sequence[str], None] = 'c7a1e9d4f2b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE fires ADD COLUMN IF NOT EXISTS perimeter_simplified JSONB")

    conn = op.get_bind()
    ids = [row[0] for row in conn.execute(sa.text("SELECT id FROM fires WHERE perimeter_simplified IS NULL"))]
    for fire_id in ids:
        perimeter = conn.execute(sa.text("SELECT perimeter FROM fires WHERE id = :id"), {"id": fire_id}).scalar()
        if perimeter is None:
            continue
        conn.execute(
            sa.text("UPDATE fires SET perimeter_simplified = CAST(:p AS JSONB) WHERE id = :id"),
            {"p": json.dumps(simplify_for_display(perimeter)), "id": fire_id},
        )


def downgrade() -> None:
    op.drop_column('fires', 'perimeter_simplified')
