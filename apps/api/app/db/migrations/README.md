# Alembic migrations

Configured at `apps/api/alembic/`. Revisions:

| Revision | Description |
|----------|-------------|
| `001_initial_schema` | Creates all 16 tables + PostgreSQL enums |
| `002_seed_data` | Test user + sample project |

```bash
cd apps/api
alembic upgrade head
python -m app.db.seed   # idempotent re-seed
```
