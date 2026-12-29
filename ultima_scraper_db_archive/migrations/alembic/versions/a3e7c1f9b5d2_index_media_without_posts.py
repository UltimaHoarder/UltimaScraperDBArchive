"""Index the few profiles with media but no posts, for sorting by fewest posts.

It is built concurrently: the site's tables stay readable and writable meanwhile.

Revision ID: a3e7c1f9b5d2
Revises: d4b8f2c6e0a7
"""

import re

import sqlalchemy as sa
from alembic import op

revision = "a3e7c1f9b5d2"
down_revision = "d4b8f2c6e0a7"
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
                "idx_user_infos_media_without_posts",
                "user_infos",
                ["user_id"],
                "post_count <= 0 AND (video_count > 0 OR image_count > 0)",
            )


def downgrade() -> None:
    for schema in reversed(SCHEMAS):
        with op.get_context().autocommit_block():
            op.drop_index(
                "idx_user_infos_media_without_posts",
                table_name="user_infos",
                schema=schema,
                postgresql_concurrently=True,
                if_exists=True,
            )
