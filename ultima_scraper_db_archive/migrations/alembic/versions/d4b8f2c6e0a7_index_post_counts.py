"""Index the post counts above zero, so creators can be sorted by them.

Nearly every profile has no posts, so the index holds only the others. It is
built concurrently: the site's tables stay readable and writable meanwhile.

Revision ID: d4b8f2c6e0a7
Revises: c1a9e4f7b3d5
"""

import re

import sqlalchemy as sa
from alembic import op

revision = "d4b8f2c6e0a7"
down_revision = "c1a9e4f7b3d5"
branch_labels = None
depends_on = None

SCHEMAS = ("onlyfans", "fansly", "loyalfans", "privacy", "darkfans")


def _normalize_predicate(value: str) -> str:
    value = re.sub(r"::(?:double precision|integer|numeric)", "", value.lower())
    return re.sub(r"[\s()]", "", value)


def _ensure_index(
    schema: str,
    name: str,
    table: str,
    columns: list[str],
    predicate: str,
) -> None:
    # Concurrent DDL commits independently of the Alembic revision. A failed
    # upgrade can therefore leave completed or invalid indexes behind.
    if not op.get_context().as_sql:
        existing = (
            op.get_bind()
            .execute(
                sa.text("""
                SELECT t.relname AS table_name, am.amname AS method,
                       i.indisvalid AS valid, i.indisready AS ready,
                       i.indisunique AS unique_index, i.indnkeyatts AS key_count,
                       pg_get_expr(i.indpred, i.indrelid) AS predicate,
                       ARRAY(SELECT pg_get_indexdef(i.indexrelid, position, true)
                             FROM generate_series(1, i.indnatts) AS position
                             ORDER BY position) AS columns
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                JOIN pg_index i ON i.indexrelid = c.oid
                JOIN pg_class t ON t.oid = i.indrelid
                JOIN pg_am am ON am.oid = c.relam
                WHERE n.nspname = :schema AND c.relname = :name
            """),
                {"schema": schema, "name": name},
            )
            .mappings()
            .one_or_none()
        )
        if existing is not None:
            matches = (
                existing["table_name"] == table
                and existing["method"] == "btree"
                and not existing["unique_index"]
                and existing["key_count"] == len(columns)
                and list(existing["columns"]) == columns
                and _normalize_predicate(existing["predicate"] or "")
                == _normalize_predicate(predicate)
            )
            if not matches:
                raise RuntimeError(
                    f"Existing index {schema}.{name} has an unexpected definition; "
                    "review it before retrying the migration."
                )
            if existing["valid"] and existing["ready"]:
                return
            # Only replace a failed build whose definition matches this revision.
            op.drop_index(
                name, table_name=table, schema=schema, postgresql_concurrently=True
            )

    op.create_index(
        name,
        table,
        columns,
        schema=schema,
        postgresql_where=sa.text(predicate),
        postgresql_concurrently=True,
        if_not_exists=op.get_context().as_sql,
    )


def upgrade() -> None:
    for schema in SCHEMAS:
        with op.get_context().autocommit_block():
            _ensure_index(
                schema,
                "idx_user_infos_post_count_present",
                "user_infos",
                ["post_count"],
                "post_count > 0",
            )


def downgrade() -> None:
    for schema in reversed(SCHEMAS):
        with op.get_context().autocommit_block():
            op.drop_index(
                "idx_user_infos_post_count_present",
                table_name="user_infos",
                schema=schema,
                postgresql_concurrently=True,
                if_exists=True,
            )
