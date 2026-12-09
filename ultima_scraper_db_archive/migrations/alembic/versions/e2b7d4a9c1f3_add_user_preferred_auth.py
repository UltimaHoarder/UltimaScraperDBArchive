"""Remember which account to use for a creator.

When several accounts subscribe to the same creator, jobs that name no
account use ``users.preferred_auth_id`` first if that account is active. It
holds the account's site user id (``user_auths.user_id``), the ``auth_id``
jobs carry. The column is nullable with no default, so adding it rewrites no
table. It has no foreign key: a removed account is skipped, not an error.

Revision ID: e2b7d4a9c1f3
Revises: c3f8a1d6b4e9
Create Date: 2026-12-09 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e2b7d4a9c1f3"
down_revision: Union[str, Sequence[str], None] = "c3f8a1d6b4e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMAS = ("onlyfans", "fansly", "loyalfans", "privacy", "darkfans")


def upgrade() -> None:
    """Add a nullable ``preferred_auth_id`` to every site's ``users``."""
    # Each ADD COLUMN takes a brief ACCESS EXCLUSIVE lock; fail fast rather
    # than queue live scraper writes behind a long-running query.
    op.execute("SET LOCAL lock_timeout='5s'")
    for schema in SCHEMAS:
        op.add_column(
            "users",
            sa.Column("preferred_auth_id", sa.BigInteger(), nullable=True),
            schema=schema,
        )


def downgrade() -> None:
    """Drop ``preferred_auth_id`` from every site's ``users``."""
    op.execute("SET LOCAL lock_timeout='5s'")
    for schema in SCHEMAS:
        op.drop_column("users", "preferred_auth_id", schema=schema)
