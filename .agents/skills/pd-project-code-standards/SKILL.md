---
name: pd-project-code-standards
description: Folder structure and architecture rules for The PD Project (Next.js + shadcn/ui + Django Ninja + PostgreSQL + Valkey + Celery). Keeps business logic, data fetching, RBAC/tenant isolation, and UI strictly separated using a feature-driven, layered structure. Use whenever writing, editing, reviewing, refactoring, or scaffolding ANY code in The PD Project — components, hooks, API calls, pages, forms, Django models, endpoints, services, analytics, ML tasks, tests — or deciding where a file belongs.
---

# The PD Project — Code Standards

These rules decide **where code lives** and **what each layer may do**. Business logic, data fetching, security enforcement, and UI never mix. Follow them for every file you create or change.

Read the reference files when you need detail:
- `references/frontend-structure.md` — full frontend tree, shadcn/ui usage, naming, import boundaries
- `references/backend-structure.md` — full Django tree, multi-tenant/RBAC rules, analytics & Celery patterns
- `references/templates.md` — copy-ready code templates for every frontend and backend layer

---

## 1. Repository Layout

```text
The-pd-project/
├── frontend/          # Next.js (TypeScript + shadcn/ui + Recharts/ECharts)
├── backend/           # Django 5 + Django Ninja + pandas + scikit-learn + Celery
├── infra/             # Dockerfiles, docker-compose.yml, valkey.conf, deploy scripts
├── scripts/           # check.sh, diff-guards.sh, helper scripts
└── docs/              # PRD, SRS, HLD, LLD, API_Docs.md, Excalidraw diagrams
```

Never put backend code in `frontend/` or the reverse. Shared contracts flow one way: Django Ninja generates an OpenAPI spec, and the frontend generates `lib/api/schema.d.ts` from it.

---

## 2. One Direction of Dependency

Frontend layers (lowest → highest). A layer may only import from layers **below** it:

```text
Layer 1  api/          HTTP calls only. No React. No business rules.
Layer 2  model/        Pure TypeScript: rules, mappers, zod schemas, formatters. No React. No HTTP.
Layer 3  hooks/        React Query + model. Computes ready-to-render state. No JSX.
Layer 4  containers/   Calls hooks, handles loading/error/empty, passes props down.
Layer 5  components/   Presentational (built on shadcn/ui). Props in, JSX out. No data hooks, no HTTP.
```

Pages in `app/` sit above all of this and only arrange containers.

Backend layers (lowest → highest):

```text
models.py       data shape and DB invariants only (always include school_id)
selectors.py    read queries scoped by school_id and user data_scope (no side effects)
services.py     ALL business rules, writes, calculations, and AI/ML orchestration
permissions.py  3-layer RBAC: module permissions, row data_scope, column-level hiding & masking
api.py          thin Django Ninja endpoints: auth, validate, call service/selector, return schema
tasks.py        Celery tasks: call services (CSV import, pandas/scikit-learn summaries, LLM jobs)
```

---

## 3. Where Does This Code Go? (Decision Table)

| If the code... | It goes in |
|---|---|
| Calls the backend over HTTP | `features/<f>/api/<name>-api.ts` |
| Decides a pure UI rule or zod form schema | `features/<f>/model/` |
| Uses `useQuery` / `useMutation`, caches, invalidates | `features/<f>/hooks/use-<name>.ts` |
| Calls hooks and handles loading, error, empty, data | `features/<f>/containers/<Name>Container.tsx` |
| Only renders given props (built on shadcn/ui) | `features/<f>/components/<Name>.tsx` |
| Is reused by 2+ features with zero domain knowledge | `components/` (shared) |
| Is a raw shadcn/ui primitive | `components/ui/` |
| Is a route, layout, or page metadata | `app/**` (thin page shell, <50 lines) |
| Is a type generated from Django Ninja OpenAPI | `lib/api/schema.d.ts` (never edit by hand) |
| Is a UI-only type (props, view models) | `features/<f>/types.ts` |
| Is a global singleton (API client, query client) | `lib/` or `providers/` |
| Enforces a business rule or write on the server | `backend/apps/<domain>/services.py` |
| Reads tenant-scoped data for an endpoint | `backend/apps/<domain>/selectors.py` |
| Checks role, data_scope, or hidden columns | `backend/apps/<domain>/permissions.py` |
| Is a Django Ninja endpoint | `backend/apps/<domain>/api.py` |
| Runs async analytics, imports, or LLM jobs | `backend/apps/<domain>/tasks.py` calling a service |

If a file does two of these jobs, split it.

---

## 4. Hard Rules (Never Break)

1. **UI never fetches.** Components and containers never call `fetch`, `openapi-fetch`, or `axios` directly. Only `api/` files do.
2. **All UI components build on `shadcn/ui`.** Never hand-build inputs, dialogs, tables, selects, or tabs when a shadcn/ui primitive exists.
3. **Business rules live in `model/` (frontend) and `services.py` (backend).** Never in JSX, hooks, or `api.py`.
4. **Strict multi-tenant & RBAC server enforcement:**
   - Every query filters by `school_id` (backed by PostgreSQL RLS).
   - Teachers (`data_scope=OWN`) never receive other teachers' rows.
   - Hidden columns (`role_column_policies`) and `mask_teacher_names` are stripped on the server before returning JSON.
5. **Per-school AI gate & Zero-PII:** Never call an LLM if `school.feature_flags["ai_enabled"]` is `False`. Never send student PII to LLMs. Fetch evidence quotes verbatim by `comment_id` from PostgreSQL.
6. **Feature flags & `engine_version`:** New features roll out behind per-school `feature_flags` (`v1` vs `v2`) so Crystal Springs is never disrupted.
7. **Preserve raw data:** Always store untouched uploaded CSVs (storage) and `DatasetRow.raw_row` (JSONB).
8. **One API client, generated types.** Use `openapi-fetch` with types generated from Django Ninja's OpenAPI spec.
9. **Features do not reach into each other.** Import another feature only through its `index.ts` public API.
10. **Auth lives in httpOnly cookies** (Google SSO / session). Never store tokens in `localStorage`. Handle CSRF.
11. **Semantic design tokens only** (`bg-background`, `bg-card`, `text-foreground`, `border-border`, `bg-primary`), never hardcoded hex/rgb values.

---

## 5. Naming Conventions

| Thing | Convention | Example |
|---|---|---|
| Folders and files | kebab-case | `dataset-summary.ts` |
| React components | PascalCase file and export | `TeacherInsightsContainer.tsx` |
| Hooks | `use-` prefix, camelCase export | `use-teacher-insights.ts` → `useTeacherInsights` |
| API files | `<name>-api.ts` | `analytics-api.ts` |
| Model files | descriptive noun | `score-formatters.ts`, `goal-schemas.ts` |
| Feature public API | `index.ts` | exports only containers & public types |
| Django apps | domain name, lowercase | `schools`, `rbac`, `datasets`, `analytics`, `goals`, `pd_log`, `observations`, `feedback`, `ai_insights` |
| Tests | beside code (`*.test.ts` on frontend, `tests/` in Django) | `test_permissions.py`, `score-formatters.test.ts` |

---

## 6. Final Checklist

- [ ] No fetching inside any component or container
- [ ] Built on `shadcn/ui` primitives + semantic tokens (zero raw hex colors)
- [ ] Every business rule is in `model/` or `services.py`, with a test
- [ ] Tenant (`school_id`), `data_scope`, and hidden columns are enforced on the server
- [ ] AI calls check `ai_enabled` flag and send zero student PII
- [ ] Types come from generated `schema.d.ts`, not duplicated by hand
- [ ] No cross-feature imports except through `index.ts`
- [ ] Loading, error (with retry), and empty states exist
- [ ] Files are under ~200 lines and named per convention
