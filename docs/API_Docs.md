# The PD Project — API Documentation

Base URL (local): `http://localhost:8000/api/v1`  
Interactive OpenAPI docs (local): `http://localhost:8000/api/v1/docs`

## Environment Variables (Backend)

| Variable | Required | Description |
| :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | Production | Secret key for signing sessions and CSRF tokens (`local.py` generates an ephemeral key if unset). |
| `DJANGO_ALLOWED_HOSTS` | No | Comma-separated hostnames (default: `localhost,127.0.0.1,backend`). |
| `DATABASE_URL` | Production / CI | PostgreSQL connection URL (e.g. `postgres://pdproject:pdproject@postgres:5432/pdproject`). Falls back to local SQLite in `local.py` when unset. |
| `VALKEY_BROKER_URL` | Production / CI | Celery broker URL (default: `redis://localhost:6379/0`). |
| `VALKEY_CACHE_URL` | Production / CI | Valkey cache & Celery result backend URL (e.g. `redis://valkey:6379/1`). Falls back to in-memory cache in `local.py` when unset. |

## Endpoints

### `GET /api/v1/health`

- **Auth:** None (public liveness/readiness probe).
- **Description:** Verifies active database and cache (Valkey) connectivity without exposing internal error details.
- **Responses:**
  - `200 OK`:
    ```json
    {
      "status": "ok",
      "database": true,
      "cache": true
    }
    ```
  - `503 Service Unavailable` (when DB or cache is unreachable):
    ```json
    {
      "status": "degraded",
      "database": true,
      "cache": false
    }
    ```
