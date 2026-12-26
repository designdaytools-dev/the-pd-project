# Backend Structure Reference (Django 5 + Django Ninja + PostgreSQL 16 + Valkey + Celery)

## Full Tree

```text
backend/
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── local.py
│   │   └── production.py
│   ├── urls.py
│   ├── api.py                        # single NinjaAPI instance; all app routers mounted here
│   ├── asgi.py
│   └── celery.py
│
├── apps/
│   ├── schools/                      # School tenant, AcademicTerm, Department, feature_flags, engine_version
│   ├── users/                        # User (Google SSO), Staff Roster import
│   ├── rbac/                         # Role, RoleModulePermission, RoleColumnPolicy, data_scope enforcement
│   ├── datasets/                     # DatasetDefinition, DatasetUpload, DatasetRow (JSONB), CSV validator
│   ├── analytics/                    # DatasetSummary, Strategy calculators, pandas pivots, scikit-learn ML
│   ├── goals/                        # GoalTemplate (Pydantic JSONB), GoalPlan, ActionSteps, approvals
│   ├── pd_log/                       # PDActivity, budgets, centralized & peer PD suggestions
│   ├── observations/                 # Classroom Observation notes & rubrics
│   ├── feedback/                     # Peer & Supervisor feedback
│   └── ai_insights/                  # Per-school AI-gated LLM synthesis, verbatim quotes, urgent safety flags
│
├── common/
│   ├── errors.py                     # RuleViolation + uniform JSON error handlers
│   ├── pagination.py
│   ├── tenancy.py                    # school_id middleware / PostgreSQL RLS helper
│   └── permissions.py                # shared RBAC & column-stripping helpers
│
├── tests/                            # cross-app E2E & Crystal Springs regression tests
└── manage.py
```

## One App Layout

```text
apps/analytics/
├── models.py          # tables and DB invariants only (always include school FK)
├── schemas.py         # Django Ninja input/output Pydantic schemas
├── selectors.py       # READ queries scoped by school_id + user data_scope
├── services.py        # ALL business rules, writes, calculations
├── calculators.py     # Strategy registry: mean, median, mode, weighted, decaying
├── ml.py              # CPU-only scikit-learn batch helpers (no .joblib files)
├── permissions.py     # module permission, data_scope, column-stripping & masking
├── api.py             # thin endpoints
├── tasks.py           # Celery tasks calling services
├── admin.py
├── migrations/
└── tests/
    ├── test_services.py
    ├── test_permissions.py
    └── test_api.py
```

## Layer Responsibilities

| File | May do | Must not do |
|---|---|---|
| `models.py` | Fields, constraints, indexes, `__str__` | Business rules, external calls |
| `selectors.py` | Tenant- & scope-filtered ORM reads | Writes, side effects |
| `services.py` | Business rules, transactions, writes, calling other services | Return HTTP types, read `request` |
| `permissions.py` | Check module access, `data_scope`, strip hidden columns, mask teacher names | Mutate data |
| `api.py` | Auth, validate input, call one service/selector, return schema | Business rules, raw ORM loops |
| `tasks.py` | Load IDs, call idempotent service, handle retries | Business rules themselves |

## Multi-Tenant, RBAC & Column Security Rules

1. **Tenant isolation:** Every query filters by `school_id=user.school_id`. Never look up a record by raw `pk` alone without `school_id`.
2. **Row-level `data_scope`:**
   - `OWN` → `teacher_id=user.id`
   - `DEPARTMENT` → `department_id__in=user.managed_department_ids`
   - `DIVISION` → `division_id=user.division_id`
   - `SCHOOL` → all rows in `user.school_id`
3. **Column-level stripping & identity masking:** Always run `strip_hidden_columns(payload, role, definition)` and apply `mask_teacher_names` **inside the backend serializer/service** before returning JSON.
4. **AI Gate & Verbatim Evidence:** Never invoke any LLM unless `school.feature_flags.get("ai_enabled")` is `True`. Strip student PII before LLM calls. Store only `comment_id` references from LLM output and hydrate quotes directly from `DatasetRow` in Postgres.

## Analytics, ML & Celery Rules

- Never run `pandas` pivots, `scikit-learn` clustering/regression, or LLM calls inside synchronous API views. Trigger a Celery task on `DatasetUpload` and write pre-computed JSON to `DatasetSummary`.
- Use the Strategy registry (`CALCULATORS`) so adding a new school's formula never edits an existing school's tested calculator.
- Keep `DatasetRow.raw_row` (JSONB) and `DatasetUpload.raw_file_url` untouched so future migrations or V2 engines can always re-process raw data.

## Testing Minimums

- `test_services.py`: every calculation formula, CSV dirty-data rule, and business rule.
- `test_permissions.py`: cross-school denial, Teacher `OWN` denial against another teacher, hidden columns absent from JSON, `mask_teacher_names=True` hides real names.
- `test_api.py`: happy path + 403 forbidden + 404 cross-tenant.
- `backend/tests/test_crystal_springs_regression.py`: regression suite verifying Crystal Springs' core workflows stay green on every deploy.
