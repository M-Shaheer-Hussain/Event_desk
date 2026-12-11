# Event Desk

## Apply database migrations

Alembic reads `DATABASE_URL` from the project `.env` file through the app
settings. Create the PostgreSQL database first.

For a new, empty database, create all tables and seed role permissions with:

```bash
uv run --with alembic alembic upgrade head
```

If the database already has the original `users` and `refresh_tokens` tables,
and those tables match revision `0001_auth_tables`, mark that baseline as
applied and then run the newer migration:

```bash
uv run --with alembic alembic stamp 0001_auth_tables
uv run --with alembic alembic upgrade head
```

Only stamp the baseline after confirming the existing schema matches it. The
second migration adds user active/deleted state, role and permission tables,
and assigns existing users the attendee role.
