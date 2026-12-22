"""Keep the site's thumbnail link next to the media link of the same account.

``media_urls.thumbnail_url`` starts empty in every site's schema. Adding an
empty column doesn't rewrite the table.

Revision ID: c1a9e4f7b3d5
Revises: b7d3f0a6c2e8
Create Date: 2026-12-22 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c1a9e4f7b3d5"
down_revision: Union[str, Sequence[str], None] = "b7d3f0a6c2e8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMAS = ("onlyfans", "fansly", "loyalfans", "privacy", "darkfans")


def upgrade() -> None:
    """Add ``media_urls.thumbnail_url`` for every site."""
    # Fail fast rather than queue live scraper writes behind a long-running query.
    op.execute("SET LOCAL lock_timeout='5s'")
    for schema in SCHEMAS:
        op.add_column(
            "media_urls",
            sa.Column("thumbnail_url", sa.Text(), nullable=True),
            schema=schema,
        )


def downgrade() -> None:
    """Drop ``media_urls.thumbnail_url`` from every site."""
    op.execute("SET LOCAL lock_timeout='5s'")
    for schema in SCHEMAS:
        op.drop_column("media_urls", "thumbnail_url", schema=schema)
