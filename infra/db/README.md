# Database infrastructure

- **init/** — SQL run on first Postgres container boot (extensions only; tables via Alembic).
- **backups/** — optional local backup dumps (gitignored at runtime).

Run migrations from `apps/api` once Alembic is configured:

```bash
alembic upgrade head
```
