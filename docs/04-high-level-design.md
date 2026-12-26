# High-Level Design (HLD) — The PD Project

| Field | Details |
| :--- | :--- |
| **Product Name** | The PD Project |
| **Document Version** | v1.0 |
| **Date** | December 16, 2026 |
| **Visual Diagram** | [system-architecture.excalidraw](./diagrams/system-architecture.excalidraw) *(Master Excalidraw board: System Architecture + 3 Core Feature Flows)* |
| **Related Docs** | [02-prd.md](./02-prd.md) · [03-srs-functional-and-nfr.md](./03-srs-functional-and-nfr.md) · [05-low-level-design.md](./05-low-level-design.md) |

---

## 1. Architecture Goals & Principles

1. **Fast Time-to-Pilot (Feb Deadline):** Use a cohesive, battle-tested full-stack architecture (modular monolith) rather than premature microservices so a small team can ship Phase 1 reliably by February.
2. **Strict Multi-Tenancy & FERPA Privacy:** Every school's data is isolated by `school_id` at the database layer (PostgreSQL Row-Level Security + repository-level scoping), and `Student ID` is stripped before leaving the API for non-Superadmins.
3. **Dynamic School Autonomy:** Survey indices, goal templates, and observation rubrics are **data-driven** (stored as relational mappings and JSON schemas), never hardcoded per school.
4. **Fast Analytics at Scale:** Serve 15,000–50,000 survey rows per school in `< 2s` p95 using indexed SQL aggregations and optional materialized rollups.
5. **Safe AI Integration:** Zero student PII sent to LLMs; strict verbatim quote preservation; mandatory human-in-the-loop review for imported goal/observation templates.

---

## 2. Recommended Tech Stack

| Layer | Official Choice | Why |
| :--- | :--- | :--- |
| **Frontend (Web App)** | **Next.js (App Router, TypeScript)** + Tailwind CSS + shadcn/ui | Fast UI iteration, clean white-label theming via CSS variables, auto-generated TypeScript API types via `openapi-typescript`. |
| **Data Visualization** | **Apache ECharts** + **TanStack Table** | Handles Heat Maps, Dot Plots, Multi-Term Trend Lines, Sparklines, interactive Growth Quadrant scatter plots, and 10k+ row tables. |
| **Backend API** | **Django 5 + Django Ninja (Python 3.12+)** | FastAPI-style Pydantic v2 validation + auto OpenAPI schema; native Python ecosystem (`pandas`, `openpyxl`, `python-docx`, `pypdf`, LLM SDKs). |
| **Super Admin Console** | **Built-in Django Admin** (`django-unfold`) | Instant production-ready console for school tenant onboarding, raw response auditing, and subscription/billing management. |
| **Database** | **PostgreSQL 16+** (Shared-schema `school_id` + RLS) | Relational integrity, native `CORR(x,y)` for Growth Quadrant, Materialized Views (`term_metric_rollups`), JSONB for Goal Templates; scales to 20,000+ schools without `django-tenants` schema bloat. |
| **Auth & SSO** | **`django-allauth` / OIDC** (Google Workspace + Microsoft Entra ID + Magic Code) | Battle-tested OIDC SSO + revocable server-side sessions + school-scoped RBAC middleware. |
| **Cache & Background Jobs** | **Valkey 8 + Celery** (`redis-py`, `django-redis`) | 100% open-source BSD-3 drop-in for Redis; powers analytics caching, rate limiting (`1 nudge / 24h`, login throttling), and async Celery workers (large CSV imports, AI narrative clustering, template parsing, emails). |
| **File Storage** | **Cloudflare R2** or **AWS S3** (MinIO locally) | AES-256 encrypted storage for uploaded CSV/XLSX imports, Goal/Observation template docs, school logos, and goal evidence files. |
| **AI / LLM Gateway** | **Gemini API / OpenAI API** (Pydantic Structured Output) | Strictly zero student PII; used for (1) verbatim quote theme clustering and (2) parsing Doc/PDF/Excel goal templates into JSON form schemas. |
| **Email & Observability** | **Resend / Postmark** + **Sentry** | Transactional sign-in codes, supervisor nudges, error tracking, and p95 latency alerts. |
| **Containers & DevOps** | **Docker & Docker Compose** | Local dev (`web`, `api`, `worker`, `postgres`, `valkey`, `minio`) + stateless horizontal scaling in production. |

---

## 3. System Components Overview

*(See [system-architecture.excalidraw](./diagrams/system-architecture.excalidraw) for the full visual block diagram and feature flows.)*

### 3.1 Presentation & Edge Layer
- **Role-Aware Web App:** Renders Teacher, Department Chair, Admin, and Superadmin views with school white-label branding (logo, colors, tagline).
- **Auth & RBAC Middleware:** Validates session cookie on every request, loads current user's `school_id`, `role`, and `department_ids`, and rejects unauthorized routes before hitting business logic.

### 3.2 Core Application Modules
1. **Tenant, Roster & Branding Service:** Manages schools, academic terms, divisions, departments, courses/sections, teacher ↔ supervisor mappings, and custom survey index definitions.
2. **Survey & Import Service:** Runs the 3-step CSV/XLSX import pipeline (parse → map/validate → transactional commit), flags `is_straight_5`, tracks `import_batch_id`, and supports atomic Undo of the newest batch.
3. **Insights & Analytics Engine:** Executes parameterized SQL aggregations for Spotlight KPIs, Snapshot Tables, Dot Plots, Multi-Term Trend Lines, Growth Quadrant (Pearson correlation), and Teacher/Course Heat Maps. Applies Straight-5s and `n < 5` anonymity suppression rules centrally.
4. **Narrative & Insight Library Service:** Manages verbatim student quotes, school themes/subheadings, AI theme clustering jobs, in-page highlights, and the 3-column Insight Library.
5. **Goal & Template Importer Service *(Phase 2)*:** Converts uploaded `.docx`/`.pdf`/`.xlsx` goal & observation templates into JSON Form Schemas via LLM → Visual Preview & Edit Builder; manages goal drafts, submissions, live-linked insights, evidence, and supervisor nudges.
6. **PD Catalog, Budget & Portfolio Service *(Phase 2–3)*:** Manages school-curated PD catalogs, budget/policy approval workflows, PD activity/session logs, and multi-year teacher portfolios.

### 3.3 Data & External Services Layer
- **PostgreSQL (Primary DB):** Stores all multi-tenant relational data, JSONB form schemas/answers, and immutable `response_audit_logs`.
- **Object Storage (S3/R2):** Stores raw uploaded spreadsheets, template files, school logos, and goal evidence attachments.
- **Background Job Queue:** Decouples long-running CSV imports, AI narrative clustering, AI template parsing, and email notifications from HTTP request lifecycles.
- **External Integrations:** Google/Microsoft SSO, LLM API (zero PII), and Transactional Email provider.

---

## 4. Key High-Level Data Flows

### Flow A: Survey CSV Import → Insights Ready
1. Admin uploads CSV/XLSX in Step 1 → temporary file stored in Object Storage (or parsed in memory if `< 5,000` rows).
2. Admin maps columns & previews validation warnings in Step 2.
3. On Step 3 `Import`, backend opens a DB transaction: creates `import_batches` row → inserts `survey_responses` with precomputed `is_straight_5` → commits atomically.
4. Background job triggers **AI Narrative Clustering** (sending only `response_id` + open-ended text, zero PII) → writes `theme_id` / `subheading_id` tags back to DB.
5. Teachers immediately see updated Spotlight, Snapshots, Heat Maps, and grouped verbatim quotes.

### Flow B: Goal Template Import *(Phase 2)*
1. Admin uploads school's existing Google Doc / `.docx` / `.pdf` / `.xlsx` template.
2. Backend extracts raw text/tables (using `python-docx` / `pypdf` / `openpyxl`) and sends to LLM with a strict Pydantic JSON Form Schema output constraint.
3. Draft `goal_template` (`status = 'draft'`) opens in the **Visual Preview & Edit Form Builder**.
4. Admin reviews, adjusts field types/options, and clicks `Publish` (`status = 'published'`).

### Flow C: Role-Scoped Analytics Query
1. User requests `/api/insights/snapshot?term=spring-2026&excludeStraight5s=true`.
2. Auth middleware resolves `{ schoolId, userId, role, departmentIds }`.
3. Policy guard checks whether requested `teacherId` or `departmentId` is permitted for `role`.
4. Analytics Engine runs tenant-scoped SQL aggregation, applies `min_responses_to_display` anonymity masking, and strips `student_id` unless `role === 'SUPERADMIN'`.
