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

### `GET /api/v1/schools/current`

- **Auth:** None (public portal branding lookup used by the multi-tenant login page).
- **Tenant Resolution:** Resolves `Host` header against `SchoolDomain` (`school:domain:<host>` cached in Valkey for `60s`, invalidated on School/SchoolDomain admin updates).
- **Local Media:** Uploaded school logos are stored under `backend/media/` (`MEDIA_URL = /media/`) locally and object storage (R2/S3) in production.
- **Responses:**
  - `200 OK` (public branding & login options only — never exposes `feature_flags`, `allowed_email_domains`, or `extra_config`):
    ```json
    {
      "id": "uuid",
      "name": "Crystal Springs Uplands School",
      "slug": "crystal-springs",
      "logo_url": "http://crystalsprings.localhost:8000/media/schools/logos/logo.png",
      "timezone": "America/Los_Angeles",
      "engine_version": "v1",
      "sso_provider": "google",
      "allow_access_code_login": true
    }
    ```
  - `404 Not Found` (unknown domain or inactive school):
    ```json
    {
      "code": "school_not_found",
      "detail": "No active school is configured for this domain."
    }
    ```
