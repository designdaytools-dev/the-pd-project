# The PD Project — API Documentation

- **Local Base URL:** `http://localhost:8000/api/v1` (or tenant subdomain `http://<school>.localhost:8000/api/v1`)
- **Interactive OpenAPI Docs (local):** `http://localhost:8000/api/v1/docs`
- **OpenAPI Schema JSON:** `http://localhost:8000/api/v1/openapi.json` *(source of truth for frontend `lib/api/schema.d.ts`)*

---

## 1. Multi-Tenant Host Resolution & Caching

Every incoming HTTP request passes through `common.tenancy.SchoolTenantMiddleware`:
1. Normalizes the `Host` header (trimmed, port stripped, trailing dot removed, lowercased).
2. Looks up the active `SchoolDomain` matching that hostname and attaches `request.school` (`School | None`).
3. **Valkey Cache:**
   - Key: `school:domain:<normalized_host>`
   - Value: `<school_uuid>` (or `"__miss__"` sentinel for unknown hosts)
   - TTL: `60` seconds
   - Invalidation: Automatically cleared whenever a `School` or `SchoolDomain` is saved or deleted in Django Admin.
4. Bare `localhost` (with no matching `SchoolDomain`) still serves `/admin/` and `/api/v1/health`.

---

## 1.5. Multi-Tenant RBAC & Server-Side Access Enforcement (`apps/rbac`)

Every authenticated tenant endpoint enforces 3 server-side layers via `apps.rbac.permissions`:
1. **Layer 1 — Module & School Feature Flag (`has_module_access`):**
   - Verifies both `SchoolMember.is_active` and `School.is_active`.
   - Checks `Role.module_permissions[module_key]` (customizable per school) AND `School.feature_flags[module_key]` (when the module is a school-gated flag).
2. **Layer 2 — Tenant & Row-Level `data_scope` (`can_view_table`, `can_access_target`, `scope_queryset`):**
   - Always filters by `school_id=member.school_id` first (cross-school access is unconditionally denied).
   - Enforces `Role.data_scope`: `OWN` (own rows only), `DEPARTMENT` (own department), `DIVISION` (own division), or `SCHOOL` (entire school).
   - Blocks access to any dataset/table where `RoleColumnPolicy.hide_table=True`.
3. **Layer 3 — Server-Side Row/Column Stripping & Teacher Masking (`apply_table_policy`, `mask_teacher_identity`):**
   - Merges `RoleColumnPolicy` for `dataset_key="all"` + specific `dataset_key`.
   - Excludes rows matching declarative `hidden_row_rules` (`eq`, `neq`, `in`, `not_in`), strips `hidden_columns` (e.g., `student_external_id`), and replaces teacher names/emails with deterministic aliases (`Teacher #1`, …) when `Role.mask_teacher_names=True` or `School.feature_flags["deidentified_mode"]=True`.

- **Default Seeded Roles (per school, in order):** `School Admin` (`SCHOOL`), `Division Head` (`DIVISION`), `Supervisor` (`DEPARTMENT`), `Department Chair` (`DEPARTMENT`), `Teacher` (`OWN`) — auto-seeded on `School` creation with `student_external_id` hidden by default. Schools may customize these or add arbitrary custom roles.

---

## 2. Standard Error Envelope

Domain rule violations (`common.errors.RuleViolation`) and API errors return a consistent JSON shape:

```json
{
  "code": "school_not_found",
  "detail": "No active school is configured for this domain."
}
```

---

## 3. Environment Variables & File Storage

| Variable | Required | Description |
| :--- | :--- | :--- |
| `DJANGO_SETTINGS_MODULE` | No | Settings module (`config.settings.local` in dev/Compose, `config.settings.production` in prod). |
| `DJANGO_SECRET_KEY` | Production | Secret key for signing sessions and CSRF tokens (`local.py` generates an ephemeral key if unset). |
| `DJANGO_ALLOWED_HOSTS` | Production | Comma-separated allowed hostnames (`local.py` allows `.localhost, 127.0.0.1, backend, testserver`). |
| `DATABASE_URL` | Production / CI | PostgreSQL 16 URL (e.g. `postgres://pdproject:pdproject@postgres:5432/pdproject`). Falls back to local SQLite in `local.py` when unset. |
| `VALKEY_BROKER_URL` | Production / CI | Celery broker URL (default: `redis://localhost:6379/0`, Docker: `redis://valkey:6379/0`). |
| `VALKEY_CACHE_URL` | Production / CI | Valkey cache & Celery result backend URL (Docker: `redis://valkey:6379/1`). Falls back to in-memory cache in `local.py` when unset. |
| `NEXT_PUBLIC_API_URL` | Frontend | Optional external API base URL (local default uses same-origin `/api/v1/...` via Next.js proxy). |
| `BACKEND_INTERNAL_URL` | Frontend (Server) | Upstream Django origin used by `frontend/src/app/api/[...path]/route.ts` to proxy `/api/*` while preserving the tenant `Host` header and cookies (local default: `http://localhost:8000`, Docker: `http://backend:8000`). |

- **Frontend OpenAPI Type Generation:** Run `cd frontend && pnpm run api:gen` (against a running backend) to regenerate `frontend/src/lib/api/schema.d.ts` from `/api/v1/openapi.json`.

- **Uploaded Media (School Logos, Raw CSVs):**
  - **Local dev:** Stored in `backend/media/` (gitignored) and served at `/media/` when `DEBUG=True`.
  - **Production:** Stored in private **Cloudflare R2 (US)** or **AWS S3 (US)** via `django-storages` (short-lived presigned URLs for private files).

---

## 4. Endpoints

### `GET /api/v1/health`

- **Auth:** None (public liveness/readiness probe used by Docker healthcheck and load balancers).
- **Description:** Verifies active PostgreSQL and Valkey connectivity without exposing internal error details or stack traces.
- **Example:**
  ```bash
  curl -s http://localhost:8000/api/v1/health
  ```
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

---

### `GET /api/v1/schools/current`

- **Auth:** None (public portal branding lookup called by the multi-tenant login page before sign-in).
- **Security Note:** Returns **only** public branding and login-mode options. Never exposes `feature_flags`, `allowed_email_domains`, `extra_config`, or user data. Inactive schools (`is_active=False`) return `404`.
- **Example:**
  ```bash
  curl -s -H "Host: xyz.localhost:8000" http://localhost:8000/api/v1/schools/current
  ```
- **Responses:**
  - `200 OK`:
    ```json
    {
      "id": "edd02bfe-6be4-4400-862d-957466ba93b3",
      "name": "XYZ School",
      "slug": "xyz-school",
      "logo_url": "http://xyz.localhost:8000/media/schools/logos/logo.png",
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
