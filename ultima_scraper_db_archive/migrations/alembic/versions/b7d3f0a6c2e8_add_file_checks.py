"""Remember what a structure check of a downloaded video found.

``file_checks`` holds one row per checked file, for the size and modified time
the file had. It is a table of its own so ``filepaths``, with millions of rows,
isn't touched. It starts empty in every site's schema, and the schemas' default
privileges grant it to the runtime role.

Revision ID: b7d3f0a6c2e8
Revises: f4c1e8a2b6d9
Create Date: 2026-12-22 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7d3f0a6c2e8"
down_revision: Union[str, Sequence[str], None] = "f4c1e8a2b6d9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMAS = ("onlyfans", "fansly", "loyalfans", "privacy", "darkfans")


def upgrade() -> None:
    """Create ``file_checks`` for every site."""
    # The foreign key briefly locks filepaths; fail fast rather than queue live
    # scraper writes behind a long-running query.
    op.execute("SET LOCAL lock_timeout='5s'")
    for schema in SCHEMAS:
        op.create_table(
            "file_checks",
            sa.Column(
                "filepath_id",
                sa.Integer(),
                sa.ForeignKey(f"{schema}.filepaths.id", ondelete="CASCADE"),
                primary_key=True,
                autoincrement=False,
            ),
            sa.Column("status", sa.String(length=16), nullable=False),
            sa.Column("size", sa.BigInteger(), nullable=False),
            sa.Column("mtime_ns", sa.BigInteger(), nullable=False),
            sa.Column("damaged_at_seconds", sa.Float(), nullable=True),
            sa.Column(
                "checked_at",
                sa.TIMESTAMP(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.CheckConstraint(
                "status IN ('ok', 'damaged', 'unknown')", name="ck_file_checks_status"
            ),
            schema=schema,
        )


def downgrade() -> None:
    """Drop ``file_checks`` from every site."""
    op.execute("SET LOCAL lock_timeout='5s'")
    for schema in SCHEMAS:
        op.drop_table("file_checks", schema=schema)
