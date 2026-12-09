"""Track uploads of performers' media to file hosts (Mega, Gofile).

All four tables are in ``management`` and start empty:

- ``upload_accounts``: accounts on a host, supplied by the user or created
  through a temporary mailbox, with the quota the host last reported.
- ``upload_jobs``: one performer's upload to one host, with the filters and
  directory format it was planned with.
- ``upload_parts``: part N of an upload, the files bound for one account.
- ``upload_files``: each media of the upload and its state, unique per job
  so a resumed part skips what already landed.

The management schema's default privileges grant the runtime role these
tables and their sequences, as for ``job_download_budgets``.

Revision ID: d6a2f8c4e1b7
Revises: c3f8a1d6b4e9
Create Date: 2026-12-02 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d6a2f8c4e1b7"
down_revision: Union[str, Sequence[str], None] = "c3f8a1d6b4e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "management"


def _now() -> sa.TextClause:
    return sa.text("now()")


def _ts(name: str, *, nullable: bool = False, default: bool = True) -> sa.Column:
    return sa.Column(
        name,
        sa.TIMESTAMP(timezone=True),
        nullable=nullable,
        server_default=_now() if default else None,
    )


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout='5s'")
    op.create_table(
        "upload_accounts",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=True),
        sa.Column("email", sa.Text(), nullable=True),
        sa.Column("password", sa.Text(), nullable=True),
        sa.Column("token", sa.Text(), nullable=True),
        sa.Column("remote_account_id", sa.String(length=128), nullable=True),
        sa.Column("origin", sa.String(length=16), nullable=False, server_default="manual"),
        sa.Column("temp_mail_provider", sa.String(length=32), nullable=True),
        sa.Column("temp_mail_credentials", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("quota_bytes", sa.BigInteger(), nullable=True),
        sa.Column("used_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("cap_bytes", sa.BigInteger(), nullable=True),
        _ts("last_synced_at", nullable=True, default=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        _ts("created_at"),
        _ts("updated_at"),
        schema=SCHEMA,
    )
    op.create_index(
        "idx_upload_accounts_provider_status",
        "upload_accounts",
        ["provider", "status"],
        schema=SCHEMA,
    )
    op.create_table(
        "upload_jobs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(length=64), nullable=True),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("site", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=False),
        sa.Column("filters", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("directory_format", sa.Text(), nullable=False),
        sa.Column("encode", postgresql.JSONB(), nullable=True),
        sa.Column("options", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("planned_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("uploaded_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("error", sa.Text(), nullable=True),
        _ts("created_at"),
        _ts("updated_at"),
        _ts("finished_at", nullable=True, default=False),
        schema=SCHEMA,
    )
    op.create_index("ix_management_upload_jobs_job_id", "upload_jobs", ["job_id"], schema=SCHEMA)
    op.create_index(
        "idx_upload_jobs_site_user", "upload_jobs", ["site", "user_id"], schema=SCHEMA
    )
    op.create_table(
        "upload_parts",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "upload_job_id",
            sa.BigInteger(),
            sa.ForeignKey(f"{SCHEMA}.upload_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("part_number", sa.Integer(), nullable=False),
        sa.Column(
            "account_id",
            sa.BigInteger(),
            sa.ForeignKey(f"{SCHEMA}.upload_accounts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("task_id", sa.String(length=64), nullable=True),
        sa.Column("backend_id", sa.String(length=128), nullable=True),
        sa.Column("planned_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("uploaded_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("file_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("remote_root", sa.Text(), nullable=True),
        sa.Column("share_link", sa.Text(), nullable=True),
        sa.Column("remote_state", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("error", sa.Text(), nullable=True),
        _ts("created_at"),
        _ts("updated_at"),
        sa.UniqueConstraint("upload_job_id", "part_number", name="uq_upload_parts_job_part"),
        schema=SCHEMA,
    )
    op.create_table(
        "upload_files",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "upload_job_id",
            sa.BigInteger(),
            sa.ForeignKey(f"{SCHEMA}.upload_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "part_id",
            sa.BigInteger(),
            sa.ForeignKey(f"{SCHEMA}.upload_parts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("site", sa.String(length=64), nullable=False),
        sa.Column("media_id", sa.BigInteger(), nullable=False),
        sa.Column("content_type", sa.String(length=32), nullable=False),
        sa.Column("content_value", sa.String(length=16), nullable=False),
        sa.Column("media_type", sa.String(length=32), nullable=False),
        sa.Column("local_path", sa.Text(), nullable=False),
        sa.Column("remote_path", sa.Text(), nullable=False),
        sa.Column("source_bytes", sa.BigInteger(), nullable=False),
        sa.Column("upload_bytes", sa.BigInteger(), nullable=True),
        sa.Column("encoded", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("encode_info", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("error", sa.Text(), nullable=True),
        _ts("updated_at"),
        sa.UniqueConstraint(
            "upload_job_id", "site", "media_id", name="uq_upload_files_job_media"
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "idx_upload_files_part_status", "upload_files", ["part_id", "status"], schema=SCHEMA
    )


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout='5s'")
    op.drop_table("upload_files", schema=SCHEMA)
    op.drop_table("upload_parts", schema=SCHEMA)
    op.drop_table("upload_jobs", schema=SCHEMA)
    op.drop_table("upload_accounts", schema=SCHEMA)
