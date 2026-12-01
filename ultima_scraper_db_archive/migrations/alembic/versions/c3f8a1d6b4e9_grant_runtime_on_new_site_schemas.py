"""Give the Privacy and DarkFans schemas the default grants the others have.

The original site schemas grant every new table and sequence to the runtime
role through default privileges. ``b5e1c9d3a7f2`` copied the grants on
``loyalfans``'s existing objects into the new schemas but not those defaults,
so ``statistics_series`` (``a9d3e7c1f5b2``) came out unreadable there for the
runtime role. This copies ``onlyfans``'s default privileges into both schemas
and grants each site's ``statistics_series`` and its sequence what that
site's ``statistics`` table and sequence grant.

Roles are read from the database, so an installation without a runtime role
gets nothing new.

Revision ID: c3f8a1d6b4e9
Revises: a9d3e7c1f5b2
Create Date: 2026-11-29 06:00:00.000000

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
from sqlalchemy import text
from sqlalchemy.engine import Connection

revision: str = "c3f8a1d6b4e9"
down_revision: Union[str, Sequence[str], None] = "a9d3e7c1f5b2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TEMPLATE = "onlyfans"
NEW_SITES: tuple[str, ...] = ("privacy", "darkfans")
SITE_SCHEMAS: tuple[str, ...] = ("onlyfans", "fansly", "loyalfans", "privacy", "darkfans")
OBJECT_TYPES = {"r": "TABLES", "S": "SEQUENCES"}
# Each new table's grants come from its sibling in the same schema.
SIBLINGS = (
    ("statistics_series", "statistics", "TABLE"),
    ("statistics_series_id_seq", "statistics_id_seq", "SEQUENCE"),
)


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _grantee(name: str | None) -> str:
    return "PUBLIC" if name is None else _quote(name)


def _template_defaults(conn: Connection) -> list[tuple[str, str, str, str | None]]:
    """(owner role, object type, privilege, grantee) for each default
    privilege on the template schema that this role may set."""
    return [
        tuple(row)
        for row in conn.execute(
            text(
                """
                SELECT pg_get_userbyid(d.defaclrole), d.defaclobjtype::text, a.privilege_type,
                       CASE WHEN a.grantee = 0 THEN NULL ELSE pg_get_userbyid(a.grantee) END
                  FROM pg_default_acl d
                  JOIN pg_namespace n ON n.oid = d.defaclnamespace,
                       aclexplode(d.defaclacl) a
                 WHERE n.nspname = :schema
                   AND d.defaclobjtype IN ('r', 'S')
                   AND a.grantee <> d.defaclrole
                   AND pg_has_role(d.defaclrole, 'MEMBER')
                 ORDER BY 1, 2, 3, 4
                """
            ),
            {"schema": TEMPLATE},
        ).all()
    ]


def _sibling_grants(conn: Connection, schema: str, sibling: str) -> list[tuple[str, str | None]]:
    """(privilege, grantee) that *sibling*'s owner granted to other roles."""
    return [
        tuple(row)
        for row in conn.execute(
            text(
                """
                SELECT a.privilege_type,
                       CASE WHEN a.grantee = 0 THEN NULL ELSE pg_get_userbyid(a.grantee) END
                  FROM pg_class c
                  JOIN pg_namespace n ON n.oid = c.relnamespace,
                       aclexplode(c.relacl) a
                 WHERE n.nspname = :schema AND c.relname = :name
                   AND a.grantee <> c.relowner
                 ORDER BY 1, 2
                """
            ),
            {"schema": schema, "name": sibling},
        ).all()
    ]


def _exists(conn: Connection, schema: str, name: str) -> bool:
    return bool(
        conn.execute(
            text("SELECT to_regclass(:name) IS NOT NULL"),
            {"name": f"{_quote(schema)}.{_quote(name)}"},
        ).scalar()
    )


def upgrade() -> None:
    conn = op.get_bind()
    if conn.dialect.name != "postgresql":
        return
    defaults = _template_defaults(conn)
    for site in NEW_SITES:
        if not conn.execute(
            text("SELECT 1 FROM pg_namespace WHERE nspname = :schema"), {"schema": site}
        ).scalar():
            continue
        for owner, kind, privilege, grantee in defaults:
            conn.execute(
                text(
                    f"ALTER DEFAULT PRIVILEGES FOR ROLE {_quote(owner)} IN SCHEMA {_quote(site)}"
                    f" GRANT {privilege} ON {OBJECT_TYPES[kind]} TO {_grantee(grantee)}"
                )
            )
    for schema in SITE_SCHEMAS:
        for name, sibling, kind in SIBLINGS:
            if not (_exists(conn, schema, name) and _exists(conn, schema, sibling)):
                continue
            for privilege, grantee in _sibling_grants(conn, schema, sibling):
                conn.execute(
                    text(
                        f"GRANT {privilege} ON {kind} {_quote(schema)}.{_quote(name)}"
                        f" TO {_grantee(grantee)}"
                    )
                )


def downgrade() -> None:
    conn = op.get_bind()
    if conn.dialect.name != "postgresql":
        return
    defaults = _template_defaults(conn)
    for site in NEW_SITES:
        for name, _sibling, kind in SIBLINGS:
            if not _exists(conn, site, name):
                continue
            for privilege, grantee in _sibling_grants(conn, site, name):
                conn.execute(
                    text(
                        f"REVOKE {privilege} ON {kind} {_quote(site)}.{_quote(name)}"
                        f" FROM {_grantee(grantee)}"
                    )
                )
        if not conn.execute(
            text("SELECT 1 FROM pg_namespace WHERE nspname = :schema"), {"schema": site}
        ).scalar():
            continue
        for owner, kind, privilege, grantee in defaults:
            conn.execute(
                text(
                    f"ALTER DEFAULT PRIVILEGES FOR ROLE {_quote(owner)} IN SCHEMA {_quote(site)}"
                    f" REVOKE {privilege} ON {OBJECT_TYPES[kind]} FROM {_grantee(grantee)}"
                )
            )
