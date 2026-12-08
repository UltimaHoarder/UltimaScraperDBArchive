# Notes for coding agents

`ultima-scraper-db-archive` holds UltimaScraper's PostgreSQL models and the
Alembic migrations of the archive database. The backend uses it; UltimaScraper's
notes (`../../UltimaScraper/AGENTS.md`) cover how the repositories fit together.

## Migrations

- Revisions live in `ultima_scraper_db_archive/migrations/alembic/versions`.
- The backend runs them when its API starts, under asyncpg. asyncpg returns
  Postgres `"char"` columns (such as `pg_default_acl.defaclobjtype`) as
  bytes, unlike psycopg in tests: cast them `::text`.
- New tables reach the runtime role through default privileges. A new site's
  schema needs them too.
- `usdb-archive-migrate check|upgrade` applies revisions ahead of a restart.
  It holds a session advisory lock, so give it a direct PostgreSQL URL, not a
  PgBouncer one.

## Tests

`uv run pytest -q tests` (ruff is configured in `pyproject.toml`). The backend's
tests that use these models live in UltimaScraper's `tests/`.

## Working here

- More than one agent may edit this checkout at the same time. Commit only
  your own files (`git commit -- <paths>`); never commit, stash, revert or
  check out changes you didn't make. Prepare releases in a detached worktree
  from `origin/main`.
- Never log or print credentials, cookies, tokens or signed media URLs. Use
  made-up values in tests and docs (`192.0.2.x`, `example.test`).

## Releases

Tags and PyPI uploads need the maintainer's approval.

- A release is a "Release X.Y.Z" commit (the version in `pyproject.toml` and
  `uv lock`), then an annotated tag `vX.Y.Z` pushed to GitHub. `publish.yml`
  builds it with `uv build --no-sources` and publishes it to PyPI through
  trusted publishing.
- Order: DB archive and API, then the backend (raising its minimums), then
  UltimaScraper, which pins the release commits in
  `release/components.lock.json` for its images.
- Sibling packages come from git in `[tool.uv.sources]`. Plain `uv lock`
  keeps the commits already locked: use `uv lock -P <package>` to move one.
- A new third-party dependency breaks UltimaScraper's image build until this
  package is released and UltimaScraper is relocked.
