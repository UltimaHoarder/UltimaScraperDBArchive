"""Join the upload-accounts branch and the preferred-account branch.

``d6a2f8c4e1b7`` (upload accounts, jobs and parts) and ``e2b7d4a9c1f3``
(``users.preferred_auth_id``) both revise ``c3f8a1d6b4e9``. A database that
already has ``8787c627a476`` gets ``e2b7d4a9c1f3`` and then this revision; a
new database gets both branches. Nothing to run here.

Revision ID: f4c1e8a2b6d9
Revises: 8787c627a476, e2b7d4a9c1f3
Create Date: 2026-12-09 00:00:00.000000

"""

from typing import Sequence, Union

revision: str = "f4c1e8a2b6d9"
down_revision: Union[str, Sequence[str], None] = ("8787c627a476", "e2b7d4a9c1f3")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Nothing to change: this only joins two branches."""


def downgrade() -> None:
    """Nothing to change: this only splits the branches again."""
