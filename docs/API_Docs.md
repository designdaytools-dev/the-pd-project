# The PD Project — API Documentation

- **Local Base URL:** `http://localhost:8000/api/v1` (or tenant subdomain `http://<school>.localhost:8000/api/v1`)
- **Interactive OpenAPI Docs (local):** `http://localhost:8000/api/v1/docs`
- **OpenAPI Schema JSON:** `http://localhost:8000/api/v1/openapi.json` *(source of truth for frontend `lib/api/schema.d.ts`)*

---

## 1. Multi-Tenant Host Resolution, Caching & Billing Lock Gate

Every incoming HTTP request passes through `common.tenancy.SchoolTenantMiddleware` followed by `common.tenancy.SchoolBillingLockMiddleware`:
1. Normalizes the `Host` header (trimmed, port stripped, trailing dot removed, lowercased).
2. Looks up the active `SchoolDomain` matching that hostname and attaches `request.school` (`School | None`).
3. **Valkey Cache (60s TTL):**
   - `school:domain:<normalized_host>` → `<school_uuid>` (or `"__miss__"` sentinel for unknown hosts)
   - `school:id:<school_uuid>` → cached active `School` snapshot (including `billing_status`)
   - **Instant Invalidation:** Automatically cleared whenever a `School` or `SchoolDomain` is saved/deleted or whenever `set_school_billing_status` / `mark_invoice_paid_and_activate` updates `billing_status` (writing an immutable `BillingAuditLog` entry in the same transaction).
4. **Server-Side Billing Lock Gate (`/api/v1/*`):**
   - `ACTIVE` and `PAST_DUE`: full API access continues.
   - `READ_ONLY`: allows `GET`/`HEAD`/`OPTIONS` reads & exports and `/api/v1/auth/*` session endpoints; blocks `POST`/`PATCH`/`PUT`/`DELETE` mutations elsewhere with `403` (`{"code": "school_read_only", "detail": "..."}`).
   - `SUSPENDED`: blocks all `/api/v1/*` endpoints with `403` (`{"code": "school_suspended", "detail": "..."}`) except `GET /api/v1/schools/current`, `POST /api/v1/auth/logout`, `GET /api/v1/schools/admin/billing*`, and `/api/v1/health` (`/api/v1/openapi.json`).
5. Bare `localhost` (with no matching `SchoolDomain`) still serves `/admin/` and `/api/v1/health`.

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
| `GOOGLE_CLIENT_ID` | Auth (SSO) | Google Cloud OAuth 2.0 Web Application client ID for Google Workspace SSO. |
| `GOOGLE_CLIENT_SECRET` | Auth (SSO) | Google Cloud OAuth 2.0 Web Application client secret. |
| `GOOGLE_OAUTH_REDIRECT_URI` | Auth (Optional) | Optional fixed OAuth callback URI; defaults to current tenant `<scheme>://<host>/api/v1/auth/google/callback`. |
| `AUTH_POST_LOGIN_REDIRECT_PATH` | Auth (Optional) | Post-SSO redirect path (default: `/dashboard`). |

- **Billing & Remittance Configuration (Zero `.env`):** Issuer identity, optional billing logo (`media/billing/logos/`), billing/support emails, mailing address, check/ACH remittance instructions, invoice footer note, and the **Manual ↔ Automated Billing Mode** toggle (`billing_automation_enabled`, `default_payment_terms_days`, `renewal_invoice_lead_days`, `read_only_grace_days`, `suspend_grace_days`) live in the singleton `PlatformBillingProfile` editable directly in Django Unfold Admin (`/admin/schools/platformbillingprofile/`). Daily Celery Beat task `apps.schools.tasks.run_daily_billing_automation_task` (`06:00 UTC`) honors the toggle and per-school `billing_automation_mode` (`INHERIT` | `AUTOMATED` | `MANUAL`). Zero payment card or bank account numbers are stored for schools.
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
- **Security Note:** Returns **only** public branding, login-mode options, and `billing_status` (`ACTIVE` | `PAST_DUE` | `READ_ONLY` | `SUSPENDED`). Never exposes financial details (`plan_name`, `subscription_ends_at`, `billing_contact_email`, `billing_note`, invoices), `feature_flags`, `allowed_email_domains`, `extra_config`, or user data. Inactive schools (`is_active=False`) return `404`.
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
      "allow_access_code_login": true,
      "billing_status": "ACTIVE"
    }
    ```
  - `404 Not Found` (unknown domain or inactive school):
    ```json
    {
      "code": "school_not_found",
      "detail": "No active school is configured for this domain."
    }
    ```

---

### `GET /api/v1/roster/members`

- **Auth & RBAC:** Django session auth (`django_auth`) + active `SchoolMember` on `request.school`. Enforces `can_view_table(member, "roster")`, `scope_queryset` (`school_id` + `OWN`/`DEPARTMENT`/`DIVISION`/`SCHOOL`), `apply_table_policy` (strips `hidden_columns` on both core fields and `extra_attributes`, plus `hidden_row_rules`), and `mask_teacher_identity` when `role.mask_teacher_names` or `school.feature_flags["deidentified_mode"]` is enabled.
- **Query Params:** `page` (default `1`), `page_size` (default `50`, max `200`), `search` (optional SQL filter across email, full_name, role, division, department).
- **Responses:**
  - `200 OK`:
    ```json
    {
      "total": 22,
      "page": 1,
      "page_size": 50,
      "columns": ["email", "full_name", "role", "division", "department", "supervisor_email", "is_active"],
      "extra_columns": ["Employee ID", "Hire Year"],
      "members": [
        {
          "id": "b6d9f3e2-...",
          "email": "teacher@school.edu",
          "full_name": "Jane Doe",
          "role": "Teacher",
          "division": "Upper School",
          "department": "Math",
          "supervisor_email": "chair@school.edu",
          "is_active": true,
          "extra_attributes": {
            "Employee ID": "E-101",
            "Hire Year": "2022"
          }
        }
      ]
    }
    ```
  - `401 Unauthorized` (not signed in), `403 Forbidden` (no active membership in `request.school` or `roster` table hidden), `404 Not Found` (unknown domain).

---

### `POST /api/v1/roster/import/preview`

- **Auth & RBAC:** Django session auth + active `SchoolMember` on `request.school` with `manage_roster` module permission.
- **Request:** `multipart/form-data` with:
  - `file` (required): `.csv` (UTF-8) or `.xlsx` workbook.
  - `column_mapping` (optional): JSON object mapping core fields (`email`, `full_name`, `role`, `division`, `department`, `supervisor_email`, `is_active`) to uploaded header names or `null`.
- **Behavior:** Auto-maps fuzzy headers, classifies unmapped headers as `extra_columns`, validates rows (invalid/duplicate email, blank role defaulting to `Teacher`, unknown role skip, self/unknown supervisor), and returns up to 25 sample rows without writing to the database.
- **Responses:** `200 OK` (`RosterImportPreviewOut`), `400 Bad Request` (empty/corrupt/unsupported file or invalid `column_mapping`), `403 Forbidden`, `404 Not Found`.

---

### `POST /api/v1/roster/import/commit`

- **Auth & RBAC:** Django session auth + active `SchoolMember` on `request.school` with `manage_roster` module permission.
- **Request:** Same `multipart/form-data` (`file` + optional `column_mapping`) as `/import/preview`.
- **Behavior:** Runs inside `@transaction.atomic()` with `School.objects.select_for_update()`. Auto-creates missing `Division`/`Department` per school, upserts `SchoolMember` idempotently by `(school, email)` with unmapped columns stored in `extra_attributes`, links `supervisor` on pass 2 (same-school only), persists discovered extra column keys on `School.extra_config["roster_extra_columns"]`, and advances `onboarding_status` from `setup` to `roster_imported`.
- **Admin Preview Cache:** The Django Unfold Admin 2-step import flow (`/admin/rbac/schoolmember/import-roster/`) temporarily caches uploaded bytes in Valkey under `roster:import:preview:<token>` (TTL `900s`, deleted on commit so commits are single-use).
- **Responses:** `200 OK` (`{created, updated, skipped, divisions_created, departments_created, supervisors_linked, extra_columns, warnings}`), `400 Bad Request`, `403 Forbidden`, `404 Not Found`.

---

### Authentication & Session Flow (`/api/v1/auth/*`)

- **Cookies & CSRF:** Sessions use Django's `httpOnly` (`SameSite=Lax`) session cookie bound to `request.session["auth_school_id"]`. `GET /api/v1/schools/current` and `GET /api/v1/auth/me` issue the `csrftoken` cookie; mutating endpoints (`POST /api/v1/auth/access-code`, `POST /api/v1/auth/logout`) require `X-CSRFToken`.
- **4-Layer Tenant Isolation:**
  1. `SchoolTenantMiddleware` resolves `request.school` from `Host`.
  2. Session `auth_school_id` must match `request.school.id` (otherwise `403 tenant_mismatch`).
  3. Active `SchoolMember` must exist for `(request.school, request.user)` (otherwise `403 forbidden`).
  4. Role module permissions, `data_scope`, and table/column policies enforced server-side.
- **Valkey Keys:**
  - OAuth CSRF state: `auth:google:state:<state>` (TTL `600s`, single-use).
  - Access code rate limit: `auth:access_code:attempts:<school_id>:<remote_addr>` (max `5` failed attempts per `900s` window → `429 rate_limited`).

#### `GET /api/v1/auth/google/start`
- **Auth:** None (tenant `Host` required).
- **Behavior:** Verifies `request.school` is active, `sso_provider == "google"`, and `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` are configured. Stores single-use CSRF `state` in Valkey + session and redirects `302` to Google OAuth (`scope=openid email profile`, `hd` hint when a single domain is configured). On error, redirects to `/login?error=<code>`.

#### `GET /api/v1/auth/google/callback`
- **Auth:** None (validates `state` against session + Valkey `school_id`).
- **Behavior:** Exchanges authorization `code` with Google, fetches OIDC userinfo, verifies `email_verified=True`, checks both email domain and `hd` claim against `School.allowed_email_domains`, resolves active `SchoolMember` on `request.school`, links/creates Django `User`, establishes session bound to `school_id`, and redirects `302` to `/dashboard` (or `/login?error=<code>` on rejection).

#### `POST /api/v1/auth/access-code`
- **Auth:** None (CSRF required + 5-attempt rate limit per `(school_id, REMOTE_ADDR)`).
- **Request:** `{"code": "ABCD-EFGH"}` (case/hyphen-insensitive).
- **Behavior:** Verifies `school.allow_access_code_login`, looks up HMAC-SHA256 hashed single-use `AccessCode` under `select_for_update()` (24h default expiry), marks `used_at`, establishes session bound to `school_id`, and returns `AuthSessionOut`.
- **Responses:** `200 OK` (`AuthSessionOut`), `401 Unauthorized` (`invalid_access_code`), `403 Forbidden` (`access_code_disabled` / `csrf_failed`), `404 Not Found` (`school_not_found`), `429 Too Many Requests` (`rate_limited`).

#### `GET /api/v1/auth/me`
- **Auth:** Django session cookie + 4-layer tenant check.
- **Responses:** `200 OK` (`{school, member, module_permissions, csrf_token}`), `401 Unauthorized`, `403 Forbidden` (`tenant_mismatch` / `forbidden`), `404 Not Found`.

### `POST /api/v1/auth/logout`
- **Auth:** Django session auth (`django_auth`, CSRF required).
- **Responses:** `200 OK` (`{"ok": true}`), `401 Unauthorized`.

---

### School Admin Management Endpoints

All endpoints below require Django session auth (`django_auth`), 4-layer tenant isolation (`request.school`), `X-CSRFToken` on mutating requests, and the corresponding granular `module_permissions` flag (`School.feature_flags ∩ Role.module_permissions`):

- **Single Staff CRUD (`manage_roster`):**
  - `GET /api/v1/roster/options` — returns `{roles, divisions, departments, supervisors}` for `request.school`.
  - `POST /api/v1/roster/members` — creates a single staff member (`email`, `full_name`, `role_id`, `division_id?`, `department_id?`, `supervisor_id?`, `is_active`).
  - `PATCH /api/v1/roster/members/{member_id}` — updates a staff member's profile, role, org assignment, or active status (cannot deactivate self).
- **Backup Access Codes (`manage_access_codes`):**
  - `GET /api/v1/accounts/access-codes` — lists recent access codes (`code_prefix`, `status`: `active`/`used`/`expired`, `expires_at`, `used_at`; never returns raw code).
  - `POST /api/v1/accounts/access-codes/generate` — generates single-use codes for `{member_ids?, ttl_hours}` (defaults to all active staff when `member_ids` is omitted) and returns plaintext codes once.
  - `DELETE /api/v1/accounts/access-codes/{code_id}` — revokes an active code immediately.
- **Roles & Permissions (`manage_roles`):**
  - `GET /api/v1/rbac/roles` — returns `{school_feature_flags, roles}` with member counts and module permissions.
  - `POST /api/v1/rbac/roles` & `PATCH /api/v1/rbac/roles/{role_id}` — creates/updates roles; server clamps `module_permissions` to `school.feature_flags` and always forces `edit_raw_responses=False`.
  - `DELETE /api/v1/rbac/roles/{role_id}` — deletes a non-system role with zero assigned members.
- **School Setup & Org Structure (`admin_setup`):**
  - `GET /api/v1/schools/admin/settings` & `PATCH /api/v1/schools/admin/settings` — reads/updates `timezone`, `allow_access_code_login`, `allowed_email_domains`, plus lists `divisions`, `departments`, `terms`.
  - `POST/DELETE /api/v1/schools/admin/divisions`, `POST/DELETE /api/v1/schools/admin/departments`, `POST/PATCH/DELETE /api/v1/schools/admin/terms` — CRUD for school divisions, departments, and academic terms (setting `is_current=True` clears previous current term).

---

### School Billing & Invoices (`admin_setup`)

#### `GET /api/v1/schools/admin/billing`
- **Auth & RBAC:** Django session auth (`django_auth`) + 4-layer tenant check + `admin_setup` module permission. Remains accessible even when `school.billing_status == "SUSPENDED"` so school administrators can inspect remittance instructions and download unpaid invoices.
- **Behavior:** Returns the school's contract plan, `billing_status`, `subscription_ends_at`, `billing_contact_email`, server-computed `balance_due_cents` (sum of `SENT` + `OVERDUE` invoices), public `PlatformBillingProfile` remittance details, and all non-draft (`SENT`, `PAID`, `OVERDUE`, `VOID`) invoices for `member.school`. `DRAFT` invoices are strictly excluded.
- **Responses:**
  - `200 OK` (`SchoolBillingOverviewOut`)
  - `401 Unauthorized`, `403 Forbidden` (`forbidden` / `tenant_mismatch`).

#### `GET /api/v1/schools/admin/billing/invoices/{invoice_id}/pdf`
- **Auth & RBAC:** Django session auth (`django_auth`) + `admin_setup` module permission + strict `school_id == member.school_id` and `status != "DRAFT"` check. Also remains accessible when `school.billing_status == "SUSPENDED"`.
- **Behavior:** Compiles and streams a branded vector PDF (`Content-Type: application/pdf`, `Content-Disposition: attachment; filename="PD-YYYY-NNNN.pdf"`) via Typst (`apps/schools/invoice_pdf.py` + `templates/schools/invoice.typ`) combining `PlatformBillingProfile`, `School`, and `SchoolInvoice`.
- **Responses:**
  - `200 OK` (`application/pdf` binary stream)
  - `401 Unauthorized`, `403 Forbidden` (`forbidden`), `404 Not Found` (unknown invoice, `DRAFT` invoice, or invoice belonging to another school).
