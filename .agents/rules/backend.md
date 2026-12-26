---
trigger: glob
globs: "backend/**/*.py, backend/**/*.html"
description: "The PD Project backend rules: Django Ninja layering, multi-tenant school_id isolation, RBAC, AI gate, Celery, ruff"
---

# Backend Rules (Django 5 + Django Ninja + PostgreSQL 16 + Valkey + Celery)

Full architecture: skill `pd-project-code-standards` (read `references/backend-structure.md` only when you need detail).

## Layers
- `models.py` shape + invariants · `selectors.py` reads · `services.py` all rules and writes · `permissions.py` access & column-visibility checks · `api.py` thin (auth → validate → one service/selector → schema) · `tasks.py` calls services only.
- Services raise `common.errors.RuleViolation`, never `ninja.errors.HttpError`.
- No circular imports between `selectors.py` and `services.py`; shared helpers go in a separate module.
- Before writing a helper, search for an existing one in `backend/common/`.

## Multi-Tenancy, RBAC & Privacy (Never Break)
- **Tenant isolation:** Every domain model has `school_id` (FK to `schools.School`). Every selector and service MUST filter by `school_id=user.school_id` (backed by PostgreSQL RLS). Never leak data across schools.
- **Row-level `data_scope`:** Enforce `OWN` (teacher sees only `teacher_id=user.id`), `DEPARTMENT`, `DIVISION`, and `SCHOOL` strictly on the server.
- **Column-level visibility & masking:** Strip `role_column_policies.hidden_columns` and apply `mask_teacher_names` on the server before returning JSON. Never send hidden columns or masked teacher names to the frontend.
- **Per-school AI gate & Zero-PII:** Check `school.feature_flags.get("ai_enabled", False)` before any LLM call. Never send student names/emails/IDs to external LLMs. Evidence quotes must be fetched verbatim by `comment_id` from PostgreSQL.
- **Feature flags & `engine_version`:** Gate new/experimental features behind `school.feature_flags` and `school.engine_version` (`v1` vs `v2`) so Crystal Springs is never disturbed.

## Analytics, Data & Concurrency
- Preserve untouched uploaded CSVs (storage) and `DatasetRow.raw_row` (JSONB) — never discard raw data.
- Use Strategy/Registry dicts (`CALCULATORS = {"mean": ..., "median": ...}`) so adding a new school formula never modifies an existing school's tested calculator.
- Never run heavy `pandas` / `scikit-learn` / LLM work inside synchronous HTTP request handlers — offload to Celery and save pre-computed JSON to `DatasetSummary`.
- Counters/updates: use `F()` expressions or `select_for_update()` inside `transaction.atomic()`. Handle `IntegrityError` on `get_or_create` races.
- Never trust `X-Forwarded-For` directly; rate-limit unauthenticated endpoints.

## Celery
- Add periodic tasks to `CELERY_BEAT_SCHEDULE` in `config/settings/base.py`. Never assign `app.conf.beat_schedule` in `config/celery.py`.
- Tasks must be idempotent; a single bad row/item in a batch must not crash or lose the entire batch.

## Style (ruff, line length 100, enforced in CI)
- Imports at top of file, sorted; `X | None` not `Optional[X]`; every model has `__str__`.
- Run `ruff check --fix . && ruff format .` in `backend/` after editing.

## Migrations and Tests
- Additive-only migrations for live tables (new columns must be `null=True` or have a safe `default`).
- One migration per app per PR for new, unreleased models (squash before shipping).
- Every service rule and permission check gets `pytest` tests in `apps/<app>/tests/`, including:
  - cross-school tenant isolation (School A cannot read/write School B)
  - `OWN` scope denial (Teacher A cannot see Teacher B's data)
  - hidden columns stripped from API response
  - AI gate respected when `ai_enabled=False`
- Never define two functions or test classes with the same name in one module.
