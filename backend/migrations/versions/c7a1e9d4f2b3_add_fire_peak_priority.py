"""add peak priority columns to fires

Revision ID: c7a1e9d4f2b3
Revises: b40fad98c22b
Create Date: 2026-11-28 00:00:00.000000

Highest priority score each fire reached while live (see
app/peak_priority.py) - scores are otherwise computed on the fly and never
stored, so a historical fire had no way to show it was once top-ranked.
Columns start NULL; the app's background loop fills them (live fires
recorded going forward, the pre-revival cohort reconstructed once).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7a1e9d4f2b3'
down_revision: Union[str, Sequence[str], None] = 'b40fad98c22b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('fires', sa.Column('peak_priority_score', sa.Numeric(), nullable=True))
    op.add_column('fires', sa.Column('peak_priority_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        'fires',
        sa.Column('peak_priority_reconstructed', sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('fires', 'peak_priority_reconstructed')
    op.drop_column('fires', 'peak_priority_at')
    op.drop_column('fires', 'peak_priority_score')
