"""Add ``upload_files.encode_info`` where an earlier ``d6a2f8c4e1b7`` lacked it.

``d6a2f8c4e1b7`` gained the column after some databases had already applied
it; those got it from this revision. A database that applies today's
``d6a2f8c4e1b7`` already has the column, so both directions only act when
needed.

Revision ID: 8787c627a476
Revises: d6a2f8c4e1b7
Create Date: 2026-12-02 17:04:51.692969

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '8787c627a476'
down_revision: Union[str, Sequence[str], None] = 'd6a2f8c4e1b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("SET LOCAL lock_timeout='5s'")
    op.execute("ALTER TABLE management.upload_files ADD COLUMN IF NOT EXISTS encode_info JSONB")


def downgrade() -> None:
    """Downgrade schema: d6a2f8c4e1b7 creates the column itself, so it stays."""
