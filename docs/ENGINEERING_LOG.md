# The PD Project — Engineering Log, Decisions & Error Playbook

A living record of **what we built**, **why we made each architecture/product decision**, and **every real error we hit and how we fixed it**. Updated on every PR so anyone can understand or debug the system in minutes.

---

## 1. Build Timeline (Merged PRs)

| PR | Branch | Summary | Key Files |
| :--- | :--- | :--- | :--- |
| **#1** | `chore/scaffold-frontend` | Minimal Next.js 15 (App Router) + TypeScript + Tailwind v4 + shadcn/ui starter; aligned CI to Node 22 / pnpm 11. | `frontend/`, `.github/workflows/ci.yml` |
| **#2** | `chore/scaffold-backend` | Minimal Django 5.2 + Django Ninja + Celery starter, ruff security rules (`E,F,I,UP,B,S`), pytest-django, `GET /api/v1/health`, `common.errors.RuleViolation`, Valkey CI service. | `backend/`, `docs/API_Docs.md` |
| **#3** | `chore/scaffold-docker-stack` | Full Docker Compose stack (`postgres:16-alpine`, `valkey:8-alpine`, `backend`, `celery-worker`, `frontend`) with `name: pd-project`, env-overridable ports, `/api/v1/health` healthcheck, Dockerfiles, `.env.example`, and `gitleaks` CI secret scan. | `docker-compose.yml`, `infra/`, `.env.example`, `.github/workflows/ci.yml` |
| **#4** | `feat/django-admin-theme` | Configured `django-unfold` blue admin theme + `whitenoise` static serving under `uvicorn`, bumped `redis>=6.1,<7.0` for Celery 5.7, fixed `scripts/check.sh --docker` ESLint path on Windows. | `backend/config/settings/base.py`, `backend/requirements/base.txt`, `scripts/check.sh` |
| **#5** | `feat/schools-domain-tenancy` | Flexible multi-tenant `apps/schools` (`School` with logo upload, `engine_version` v1/v2, per-school module `feature_flags`, `extra_config` JSONB, `SchoolDomain`, `Division`, `Department`, `AcademicTerm`), `SchoolTenantMiddleware` + Valkey 60s cache, `GET /api/v1/schools/current`, and polished Unfold Admin (searchable timezone dropdown, comma-separated email domains, 1-click module switches). | `backend/apps/schools/`, `backend/common/tenancy.py`, `docs/API_Docs.md` |
| **#6** | `feat/multi-tenant-login-page` | Next.js multi-tenant login page (`/login`), Figma semantic design tokens + Geist font, typed `openapi-fetch` client + generated `schema.d.ts`, React Query provider, Host-preserving `/api/[...path]` proxy & `/media` rewrite, 5-layer `features/auth/` module with Vitest unit tests. | `frontend/src/features/auth/`, `frontend/src/lib/api/`, `frontend/src/app/api/`, `frontend/src/app/globals.css`, `docs/API_Docs.md` |
| **#7** | `feat/rbac-roles-and-members` | Multi-tenant `apps/rbac` module (`Role` with module permissions, `data_scope` `OWN`/`DEPARTMENT`/`DIVISION`/`SCHOOL`, `mask_teacher_names`; `RoleColumnPolicy` with `hide_table`, `hidden_columns`, `hidden_row_rules`; `SchoolMember`), 3-layer server-side `permissions.py`, idempotent default role seeding (`School Admin`, `Division Head`, `Supervisor`, `Department Chair`, `Teacher`), Django Unfold Admin + grouped sidebar navigation, and cross-tenant isolation tests. | `backend/apps/rbac/`, `backend/apps/schools/admin.py`, `backend/config/settings/base.py` |
| **#8** | `feat/roster-csv-import` | Flexible multi-tenant Staff Roster import & school-wise Roster Table: extended `SchoolMember` with same-school `supervisor` self-FK and `extra_attributes` JSONB + `School.extra_config["roster_extra_columns"]`; 2-step CSV/XLSX `preview_roster_import` & atomic/idempotent `commit_roster_import` (fuzzy header auto-mapping, auto-create `Division`/`Department`, pass-2 supervisor linking); RBAC-protected `/api/v1/roster/*` endpoints (`manage_roster`, `scope_queryset`, core+extra `apply_table_policy`, `mask_teacher_identity`); Django Unfold Admin Roster Table & 2-step upload-preview-commit UI. | `backend/apps/rbac/roster_import.py`, `backend/apps/rbac/api.py`, `backend/apps/rbac/admin.py`, `docs/API_Docs.md` |
| **#9** | `feat/auth-sso-access-code` | Multi-tenant Auth flow (`apps/accounts`): Google Workspace OAuth 2.0 code flow (verifying `email_verified`, `hd` + email domain against `School.allowed_email_domains`, active `SchoolMember`), HMAC-SHA256 hashed single-use `AccessCode` backup login (24h expiry, 5-attempt Valkey rate limit, single + bulk Unfold Admin generation), 5 `/api/v1/auth/*` endpoints with httpOnly cookies + CSRF + 4-layer session-to-school isolation, Next.js `/login` + `/dashboard` live integration, and pytest/Vitest cross-tenant tests. | `backend/apps/accounts/`, `frontend/src/features/auth/`, `frontend/src/lib/api/client.ts`, `frontend/src/app/dashboard/page.tsx`, `docs/API_Docs.md` |
| **#10** | `feat/dashboard-shell` | Multi-tenant Dashboard shell & School Admin portal: pinned two-pane expandable sidebar (`60px` primary rail + `260px` searchable secondary panel) driven by declarative `nav-config.ts` and real Next.js App Router layout/routes; reusable `DataTable` (`@tanstack/react-table` v8), `SearchableCombobox` (`Popover` + `Command`), `StatCard`, `PageHeader`, `FilterTriggerButton`; granular `School.feature_flags` & `Role.module_permissions` (`manage_roster`, `manage_access_codes`, `manage_roles`, `import_surveys`, `admin_setup`); live School Admin CRUD APIs & UIs for Staff Directory (+ CSV import), Backup Access Codes, Roles & Permissions, and School Setup (divisions, departments, terms, auth settings). | `frontend/src/features/dashboard/`, `frontend/src/features/roster/`, `frontend/src/features/school-admin/`, `frontend/src/components/`, `backend/apps/rbac/`, `backend/apps/accounts/api.py`, `backend/apps/schools/api.py`, `docs/API_Docs.md` |

---

## 2. Key Architecture & Product Decisions (ADRs)

### ADR-001: Single Shared Multi-Tenant Codebase (`school_id` + Host Routing)
- **Decision:** Every school shares one Django + Next.js deployment and one PostgreSQL database, isolated by `school_id` and resolved per request via `SchoolDomain` (`Host` header → `request.school`, cached 60s in Valkey).
- **Why:** Supports both platform subdomains (`school.thepdproject.com`, locally `xyz.localhost`) and custom school domains (`pd.school.edu`) without spinning up per-school containers. Scales cleanly from 1 school to 10,000+ schools (stateless containers + `school_id` shard key).

### ADR-002: Flexible Tables & Zero-Data-Loss Evolution (`engine_version` + JSONB + Soft Deactivation)
- **Decision:** Keep core indexed columns (`id`, `school_id`, `name`, `slug`) fixed, while placing variable/future settings in `JSONField` (`School.feature_flags`, `School.extra_config`, `Division/Department/AcademicTerm.extra_metadata`). Gate major engine changes behind `School.engine_version` (`v1` vs. `v2`). Use `is_active` instead of hard deletes.
- **Why:** Prevents schema rewrites when onboarding new schools with different fields, guarantees live pilot schools pinned to `v1` are never disrupted by `v2` experiments, and preserves historical data.

### ADR-003: Phase 1 (V1) Scope Lock (From Dec 23–24, 2026 Client Calls)
- **Decision:** Target **end of February / first week of March** pilot with:
  - Superadmin-only setup in Django Unfold Admin (no self-serve school setup UI in V1).
  - Login-only auth: **Google Workspace SSO** (primary, one central OAuth client checking `hd` claim against `allowed_email_domains`) + **Pre-generated Access Code** (fail-safe backup). No self-signup, forgot-password, avatars, or Stripe in V1.
  - Core V1 modules ON by default: `insights`, `takeaways` (reflections + supervisor tagging), `support_feedback`.
  - Phase 2 modules OFF by default in `School.feature_flags`: `goals`, `pd_log`, `observations`, `peer_feedback`, `ai_enabled` (AI Agent with credits or BYOK LLM keys), `growth_quadrant`, `deidentified_mode`.

### ADR-004: Django Unfold + WhiteNoise for Internal Admin
- **Decision:** Use `django-unfold` (blue Tailwind palette, native `UnfoldAdminSelect2Widget`, `UnfoldAdminTextInputWidget`, `UnfoldBooleanSwitchWidget`) + `whitenoise` so static admin assets serve cleanly under `uvicorn` (ASGI) in Docker and production.
- **Why:** Modern UI matching our Next.js + shadcn/ui aesthetic, zero template overrides, and no separate Nginx needed for admin static files.

### ADR-005: Production Hosting Direction (US Residency, Zero Vercel)
- **Decision:** Run all app containers (`frontend`, `backend`, `celery-worker`, `valkey`, plus `Caddy` for automatic HTTPS) on a **US SOC 2 VPS** (**AWS Lightsail US** or **DigitalOcean US**, ~\$12–\$24/mo), paired with **Managed US PostgreSQL** (automated daily encrypted backups, PITR, and DB operations dashboard) + **Cloudflare** (DNS/WAF) + **Cloudflare R2 (US)** or **AWS S3 (US)** for raw CSV uploads.
- **Why:** Satisfies US school data residency & SOC 2 requirements at ~\$30–\$45/mo for the first 10–20 schools, avoids Vercel pricing/split hosting, and avoids putting production Postgres on a raw VPS disk.

### ADR-006: Free Open-Source `gitleaks` Binary in CI
- **Decision:** Run the pinned open-source `gitleaks v8.24.2` CLI binary directly in `.github/workflows/ci.yml` with `fetch-depth: 0`.
- **Why:** `gitleaks/gitleaks-action@v2` requires a paid license on GitHub Organization repositories; running the CLI directly provides identical secret scanning for free.

### ADR-007: Per-School Custom RBAC + Server-Side Table/Column/Row Policies
- **Decision:** Store customizable per-school `Role`, `RoleColumnPolicy` (`hide_table`, `hidden_columns`, declarative `hidden_row_rules` with `eq`/`neq`/`in`/`not_in`), and `SchoolMember` in `apps/rbac`, with all 3 layers (module+feature-flag, `school_id`+`data_scope`, table/row/column stripping + teacher-name masking) enforced in `apps/rbac/permissions.py`. Seed 5 starter roles per school starting with `School Admin`.
- **Why:** Gives schools full control over custom roles and table/column/row privacy without per-school code forks, while guaranteeing hidden data never leaves the server.

### ADR-008: Flexible Staff Roster Import (JSONB Extra Attributes + Atomic Two-Pass Upsert)
- **Decision:** Keep core roster fields (`email`, `full_name`, `role`, `division`, `department`, `supervisor`, `is_active`) relational and indexed on `SchoolMember`, while storing any school-specific extra columns in `SchoolMember.extra_attributes` (JSONB) and recording discovered column keys in `School.extra_config["roster_extra_columns"]`. Run `commit_roster_import` inside `@transaction.atomic()` with `School.objects.select_for_update()`, using stdlib `csv` + `openpyxl`, pass-1 idempotent `(school, email)` upserts, and pass-2 same-school supervisor linking.
- **Why:** Supports arbitrary school-specific roster columns with zero dynamic `ALTER TABLE`, guarantees ACID/idempotent re-imports without duplicate records, and remains fully compatible with `pandas` for future survey analytics.

---

## 3. Error & Troubleshooting Log

| Date | Error / Symptom | Root Cause | Exact Fix |
| :--- | :--- | :--- | :--- |
| 2026-12-26 | `pnpm install` failed with `[ERR_PNPM_IGNORED_BUILDS] Ignored build scripts: esbuild@0.28.2` | pnpm 11 blocks dependency postinstall scripts by default and ignores the old `"pnpm"` key in `package.json`. | Added `allowBuilds: { esbuild: true }` in `frontend/pnpm-workspace.yaml` and aligned CI to `pnpm` 11 / Node 22. |
| 2026-12-26 | `celery-worker` crash-looped in Docker: `kombu.exceptions.VersionMismatch: Redis transport requires redis-py versions 6.1.0 or later. You have 5.3.1` | `celery>=5.5,<6.0` installed Celery/Kombu 5.7, which requires `redis>=6.1.0`, while `base.txt` pinned `redis>=5.2,<6.0`. | Bumped `redis>=6.1,<7.0` in `backend/requirements/base.txt` and rebuilt `backend` + `celery-worker`. |
| 2026-12-26 | `scripts/check.sh --docker` failed on `eslint`: `Cannot find module '/app/C:/Program Files/Git/app/scripts/eslint-compact.cjs'` | Windows Git Bash (MSYS2) rewrites leading POSIX paths (`/app/...`) passed to `docker compose exec` into Windows paths (`C:/Program Files/Git/app/...`). | Changed `-f /app/scripts/eslint-compact.cjs` to relative `-f ./scripts/eslint-compact.cjs` in `scripts/check.sh`. |
| 2026-12-26 | Local `valkey` container port `6379` conflicted on Windows | A local Windows `redis-server.exe` service was already listening on port `6379`. | Made all host ports env-overridable in `docker-compose.yml` and set `VALKEY_PORT=6380` in gitignored `.env` (internal Docker network still uses `valkey:6379`). |
| 2026-12-27 | `FieldError at /admin/schools/school/add/`: `Unknown field(s) (flag_insights, ...) specified for School` | `SchoolAdminForm` added `flag_*` fields inside `__init__`, but Django's `modelform_factory` validates `ModelAdmin.fieldsets` against class-level `base_fields` before `__init__` runs. | Declared all `flag_*` fields at class level on `SchoolAdminForm` and added a pytest regression test hitting `/admin/schools/school/add/` as superuser (`backend/tests/test_admin.py`). |
| 2026-12-27 | `Timezone` dropdown and `Allowed email domains` input looked unstyled (no border/padding) in Django Unfold Admin | Custom fields declared on a `ModelForm` do not automatically inherit `UnfoldModelAdmin.formfield_overrides` widgets. | Explicitly assigned `UnfoldAdminSelect2Widget` (searchable dropdown) for `timezone`, `UnfoldAdminTextInputWidget` for `allowed_email_domains_text`, and `UnfoldBooleanSwitchWidget` for all `flag_*` fields. |
| 2026-12-27 | Next.js Route Handler proxy sent `Host: localhost:8000` instead of `xyz.localhost:3000`, causing `GET /api/v1/schools/current` to return 404 | Node's built-in `fetch` (undici) silently strips/overwrites custom `Host` headers, and Django's `build_absolute_uri()` emitted `/media/` URLs on port `3000`. | Used `node:http`/`node:https` in `frontend/src/app/api/[...path]/route.ts` to preserve the tenant `Host` header, set `BACKEND_INTERNAL_URL=http://backend:8000` in `docker-compose.yml`, and added a `/media/:path*` rewrite in `frontend/next.config.ts`. |
| 2026-12-27 | `POST /api/v1/auth/access-code` returned 500 in PostgreSQL: `NotSupportedError: FOR UPDATE cannot be applied to the nullable side of an outer join` | Local SQLite tests ignore `FOR UPDATE`, whereas PostgreSQL rejects `select_for_update()` combined with `select_related()` on nullable FKs (`member__division`, `member__department`, `member__user`). | Changed both locks in `backend/apps/accounts/services.py` to `select_for_update(of=("self",))` so PostgreSQL locks only the primary row. |
| 2026-12-28 | `pd-project-frontend-1` crash-looped after adding npm packages: `ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY` | `docker compose up -d --build frontend` reused the stale anonymous `/app/node_modules` volume from before `package.json` changed, causing `pnpm` to prompt to purge `node_modules` without a TTY. | Recreate with `docker compose up -d --build --renew-anon-volumes --force-recreate frontend` whenever `frontend/package.json` changes. |
