"""Save chart results so statistics pages read a snapshot by default.

Charts on the Statistics page and a profile's Statistics tab queried the
archive on every view. Each site schema gets a ``statistics_series`` table
holding one saved result per chart and options; the daily statistics build
refreshes it, and a chart's Live button recalculates and replaces its row.

Revision ID: a9d3e7c1f5b2
Revises: e4b96ba42cde
Create Date: 2026-11-29 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a9d3e7c1f5b2"
down_revision: Union[str, Sequence[str], None] = "e4b96ba42cde"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SITE_SCHEMAS: tuple[str, ...] = ("onlyfans", "fansly", "loyalfans", "privacy", "darkfans")


def upgrade() -> None:
    """Create an empty ``statistics_series`` table in every site schema."""
    for schema in SITE_SCHEMAS:
        op.create_table(
            "statistics_series",
            sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("kind", sa.String(length=32), nullable=False),
            sa.Column("series_key", sa.Text(), nullable=False),
            sa.Column("user_id", sa.BigInteger(), nullable=True),
            sa.Column("bucket_date", sa.Date(), nullable=False),
            sa.Column(
                "calculated_at",
                postgresql.TIMESTAMP(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("series_key", name="uq_statistics_series_key"),
            schema=schema,
        )
        op.create_index(
            "idx_statistics_series_user_id", "statistics_series", ["user_id"], schema=schema
        )
        op.create_index(
            "idx_statistics_series_bucket_date",
            "statistics_series",
            ["bucket_date"],
            schema=schema,
        )


def downgrade() -> None:
    """Drop every site's ``statistics_series`` table."""
    for schema in SITE_SCHEMAS:
        op.drop_table("statistics_series", schema=schema)
