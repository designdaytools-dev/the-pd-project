# Low-Level Design (LLD) — The PD Project

| Field | Details |
| :--- | :--- |
| **Product Name** | The PD Project |
| **Document Version** | v1.0 |
| **Date** | December 16, 2026 |
| **Visual Diagram** | [database-erd.excalidraw](./diagrams/database-erd.excalidraw) *(Open with Excalidraw extension)* |
| **Related Docs** | [03-srs-functional-and-nfr.md](./03-srs-functional-and-nfr.md) · [04-high-level-design.md](./04-high-level-design.md) |

---

## 1. Complete Multi-Tenant PostgreSQL Database Schema

Every domain table carries a non-null `school_id` foreign key and composite index `(school_id, ...)` to guarantee strict tenant isolation (enforced via PostgreSQL Row-Level Security + repository-layer scoping) and sub-2s analytics queries.

### 1.1 Tenant, Auth & Session Tables *(Phase 1)*
1. **`schools`** *(Tenant Root)*
   - `id (uuid PK)`, `name`, `slug (unique)`, `sso_provider (GOOGLE | MICROSOFT | NONE)`, `sso_domain`, `logo_url`, `primary_color`, `tagline`, `login_bg_url`, `min_responses_to_display (int default 5)`, `heatmap_bands_json (jsonb)`, `ai_policy_text (text nullable)`, `created_at`, `updated_at`
2. **`users`**
   - `id (uuid PK)`, `school_id (FK -> schools.id)`, `email`, `full_name`, `avatar_url`, `role (TEACHER | DEPT_CHAIR | ADMIN | SUPERADMIN)`, `supervisor_id (FK -> users.id nullable)`, `is_active (bool default true)`, `last_login_at`, `deactivated_at (nullable)`, `created_at`
   - *Indexes:* `UNIQUE (school_id, email)`, `INDEX (school_id, supervisor_id)`, `INDEX (school_id, role)`
3. **`auth_accounts`** *(OIDC SSO Identity Links)*
   - `id (uuid PK)`, `user_id (FK -> users.id ON DELETE CASCADE)`, `provider (GOOGLE | MICROSOFT)`, `provider_account_id`, `created_at` — `UNIQUE (provider, provider_account_id)`
4. **`sessions`** *(Server-Side Revocable Sessions)*
   - `id (uuid PK)`, `user_id (FK -> users.id ON DELETE CASCADE)`, `school_id (FK)`, `token_hash (unique)`, `ip_address`, `user_agent`, `expires_at`, `revoked_at (nullable)`, `created_at`
5. **`login_codes`** *(15-Minute Magic / Sign-In Codes)*
   - `id (uuid PK)`, `school_id (FK)`, `email`, `code_hash`, `attempts (int default 0)`, `expires_at`, `used_at (nullable)`, `created_at`

### 1.2 School Org Structure & Roster Tables *(Phase 1)*
6. **`academic_terms`**
   - `id (uuid PK)`, `school_id (FK)`, `name` (e.g., `Spring 2026`), `academic_year` (e.g., `2025-26`), `sort_order (int)`, `start_date`, `end_date` — `UNIQUE (school_id, name)`
7. **`departments`**
   - `id (uuid PK)`, `school_id (FK)`, `name`, `division (LOWER | MIDDLE | UPPER | ALL)` — `UNIQUE (school_id, name, division)`
8. **`user_departments`**
   - `user_id (FK -> users.id)`, `department_id (FK -> departments.id)`, `is_chair (bool default false)` — `PK (user_id, department_id)`
9. **`courses`**
   - `id (uuid PK)`, `school_id (FK)`, `department_id (FK -> departments.id)`, `code`, `name` (e.g., `Statistics`) — `UNIQUE (school_id, department_id, name)`
10. **`sections`**
    - `id (uuid PK)`, `school_id (FK)`, `course_id (FK -> courses.id)`, `term_id (FK -> academic_terms.id)`, `teacher_id (FK -> users.id)`, `section_label`, `enrolled_count (int nullable)`, `anonymous_survey_token (text unique nullable)` — `INDEX (school_id, term_id, teacher_id)`

### 1.3 Surveys, Custom Indices, Imports & Materialized Rollups *(Phase 1)*
11. **`surveys`**
    - `id (uuid PK)`, `school_id (FK)`, `title`, `academic_year`, `status (OPEN | CLOSED)`, `scale_min (int default 1)`, `scale_max (int default 5)`, `duplicated_from_id (FK -> surveys.id nullable)`, `created_at`
12. **`survey_questions`**
    - `id (uuid PK)`, `school_id (FK)`, `survey_id (FK -> surveys.id)`, `code` (`Q1`..`Q25`), `section_label`, `prompt_text`, `question_type (LIKERT | OPEN_TEXT)`, `sort_order (int)`
13. **`survey_indices`** *(Dynamic School-Defined Indices & Sub-Indices)*
    - `id (uuid PK)`, `school_id (FK)`, `survey_id (FK -> surveys.id)`, `name` (e.g., `Transformative Teaching Index`, `Active Learning`), `is_composite (bool)`, `is_growth_outcome (bool)`, `sort_order (int)`
14. **`survey_index_questions`**
    - `index_id (FK -> survey_indices.id)`, `question_id (FK -> survey_questions.id)` — `PK (index_id, question_id)`
15. **`import_batches`**
    - `id (uuid PK)`, `school_id (FK)`, `survey_id (FK)`, `term_id (FK)`, `uploaded_by (FK -> users.id)`, `filename`, `file_storage_key`, `row_count (int)`, `status (COMMITTED | UNDONE)`, `undone_by (FK nullable)`, `undone_at (nullable)`, `created_at`
16. **`survey_responses`**
    - `id (uuid PK)`, `school_id (FK)`, `survey_id (FK)`, `import_batch_id (FK nullable)`, `term_id (FK)`, `department_id (FK)`, `course_id (FK)`, `section_id (FK)`, `teacher_id (FK -> users.id)`, `student_external_id (text nullable — Superadmin only)`, `is_straight_5 (bool not null)`, `source (CSV | NATIVE_FORM)`, `submitted_at`, `created_at`
    - *Critical Index:* `INDEX (school_id, survey_id, term_id, department_id, teacher_id, is_straight_5)`
17. **`survey_answers`**
    - `id (uuid PK)`, `school_id (FK)`, `response_id (FK -> survey_responses.id ON DELETE CASCADE)`, `question_id (FK -> survey_questions.id)`, `numeric_value (smallint nullable)`, `text_value (text nullable)`
    - *Critical Indexes:* `INDEX (school_id, question_id, response_id)`, `INDEX (school_id, response_id)`
18. **`response_audit_logs`** *(Immutable `Row history`)*
    - `id (uuid PK)`, `school_id (FK)`, `response_id (FK)`, `question_id (FK nullable)`, `old_value`, `new_value`, `edited_by (FK -> users.id)`, `edited_at`
19. **`term_metric_rollups`** *(Materialized View — Refreshed on Import/Undo/Index Edit)*
    - Grouped by `(school_id, survey_id, term_id, department_id, course_id, section_id, teacher_id, question_id, is_straight_5)` storing `sum_val`, `cnt_val`, `cnt_1`, `cnt_2`, `cnt_3`, `cnt_4`, `cnt_5`. Enables sub-100ms Spotlight, Snapshot, Heat Map, and Trend Line queries.

### 1.4 Narrative Feedback, Insights, Highlights & Saved Views *(Phase 1)*
20. **`narrative_themes`**
    - `id (uuid PK)`, `school_id (FK)`, `survey_id (FK)`, `name`, `sort_order`, `created_by (FK -> users.id)`
21. **`narrative_subheadings`**
    - `id (uuid PK)`, `school_id (FK)`, `theme_id (FK -> narrative_themes.id ON DELETE CASCADE)`, `name`, `sort_order`
22. **`narrative_quote_tags`** *(Strict Verbatim Invariant — Links to `survey_answers.id` Only)*
    - `id (uuid PK)`, `school_id (FK)`, `answer_id (FK -> survey_answers.id ON DELETE CASCADE)`, `theme_id (FK)`, `subheading_id (FK nullable)`, `assigned_by (AI | USER)`, `is_dismissed (bool default false)`
23. **`insights`** *(3-Column Insight Library)*
    - `id (uuid PK)`, `school_id (FK)`, `owner_id (FK -> users.id)`, `subject_teacher_id (FK -> users.id nullable)`, `category (STRENGTH | GROWTH_AREA | QUESTION)`, `title`, `notes`, `source_type (KPI | TABLE_ROW | QUADRANT | QUOTE | HIGHLIGHT)`, `source_ref_json (jsonb)`, `is_source_undone (bool default false)`, `focus_tags (text[])`, `visibility (PRIVATE | SHARED_SUPERVISOR | SHARED_SCHOOL)`, `created_at`
24. **`highlights`** *(Right-Hand Rail In-Page Highlighter)*
    - `id (uuid PK)`, `school_id (FK)`, `user_id (FK -> users.id)`, `screen_key`, `target_ref_json (jsonb)`, `note`, `insight_id (FK -> insights.id nullable)`, `created_at`
25. **`saved_views`** *(`Save view` & Custom Table Columns)*
    - `id (uuid PK)`, `school_id (FK)`, `user_id (FK -> users.id)`, `view_type (QUADRANT | SNAPSHOT | HEATMAP | CUSTOM)`, `name`, `filter_state_json (jsonb)`, `columns_json (jsonb)`, `is_shared (bool default false)`, `created_at`
26. **`comments`** *(Threaded Comments on Insights & Goals)*
    - `id (uuid PK)`, `school_id (FK)`, `entity_type (INSIGHT | GOAL)`, `entity_id (uuid)`, `author_id (FK -> users.id)`, `body`, `created_at`
27. **`pilot_feedback`** *(Inline "Tell us how this is working" Pilot Box)*
    - `id (uuid PK)`, `school_id (FK)`, `user_id (FK -> users.id)`, `screen_key`, `section_key (nullable)`, `message`, `created_at`

### 1.5 Goal Templates, Goals, Observations & Sharing *(Phase 2)*
28. **`form_templates`** *(AI-Imported & Custom Goal/Observation Templates)*
    - `id (uuid PK)`, `school_id (FK)`, `template_type (GOAL | OBSERVATION)`, `name`, `division (ALL | LOWER | MIDDLE | UPPER)`, `source_file_id (FK -> file_attachments.id nullable)`, `schema_json (jsonb)`, `status (DRAFT | PUBLISHED | ARCHIVED)`, `version (int)`, `created_by (FK)`, `updated_at`
29. **`goals`**
    - `id (uuid PK)`, `school_id (FK)`, `template_id (FK -> form_templates.id)`, `owner_id (FK -> users.id)`, `term_label`, `pathway`, `goal_statement`, `answers_json (jsonb)`, `focus_tags (text[])`, `status (NOT_STARTED | DRAFT | SUBMITTED | NEEDS_REVISION | APPROVED)`, `visibility (PRIVATE | SUPERVISOR | SPECIFIC | EVERYONE)`, `submitted_at`, `approved_at`, `updated_at`
30. **`goal_partners`** *(PLC / Group Goals)*
    - `goal_id (FK -> goals.id ON DELETE CASCADE)`, `user_id (FK -> users.id)` — `PK (goal_id, user_id)`
31. **`goal_shares`** *(Granular "Specific People" Sharing)*
    - `goal_id (FK -> goals.id ON DELETE CASCADE)`, `shared_with_user_id (FK -> users.id)`, `permission (VIEW | COMMENT)` — `PK (goal_id, shared_with_user_id)`
32. **`goal_insights`** *(Live-Linked Insights on Goals)*
    - `goal_id (FK -> goals.id ON DELETE CASCADE)`, `insight_id (FK -> insights.id ON DELETE CASCADE)` — `PK (goal_id, insight_id)`
33. **`goal_action_items`** *(Quarterly Milestones & Deadlines)*
    - `id (uuid PK)`, `school_id (FK)`, `goal_id (FK -> goals.id ON DELETE CASCADE)`, `title`, `due_date`, `is_completed (bool default false)`, `sort_order (int)`
34. **`observations`** *(Classroom Observation Notes & Rubrics)*
    - `id (uuid PK)`, `school_id (FK)`, `template_id (FK -> form_templates.id)`, `teacher_id (FK -> users.id)`, `observer_id (FK -> users.id)`, `section_id (FK -> sections.id nullable)`, `observed_at`, `answers_json (jsonb)`, `overall_score (numeric nullable)`, `status (DRAFT | SHARED)`, `shared_at`

### 1.6 PD Catalog, Budgets, Activity Logs, Files & Notifications *(Phase 2–3)*
35. **`school_pd_budgets`**
    - `id (uuid PK)`, `school_id (FK)`, `academic_year`, `department_id (FK nullable)`, `total_budget_usd (numeric)`, `per_teacher_cap_usd (numeric nullable)`
36. **`pd_catalog_items`**
    - `id (uuid PK)`, `school_id (FK)`, `title`, `provider`, `url`, `themes (text[])`, `start_date`, `end_date`, `estimated_cost_usd (numeric)`, `is_preapproved (bool default false)`
37. **`pd_requests_and_logs`**
    - `id (uuid PK)`, `school_id (FK)`, `teacher_id (FK -> users.id)`, `goal_id (FK -> goals.id nullable)`, `catalog_item_id (FK -> pd_catalog_items.id nullable)`, `title`, `request_status (DRAFT | PENDING_APPROVAL | APPROVED | REJECTED | COMPLETED)`, `cost_usd (numeric)`, `reviewed_by (FK -> users.id nullable)`, `policy_note`, `session_notes_md`, `attended_at`, `created_at`
38. **`file_attachments`** *(S3/R2 Metadata for Evidence, Templates & School Library)*
    - `id (uuid PK)`, `school_id (FK)`, `uploaded_by (FK -> users.id)`, `entity_type (GOAL | ACTION_ITEM | PD_LOG | TEMPLATE | SCHOOL_LIBRARY)`, `entity_id (uuid nullable)`, `filename`, `mime_type`, `size_bytes (bigint)`, `storage_key`, `created_at`
39. **`notifications`** *(In-App Alerts, Email Logs & 1/24h Nudge Rate-Limit Audit)*
    - `id (uuid PK)`, `school_id (FK)`, `recipient_id (FK -> users.id)`, `sender_id (FK -> users.id nullable)`, `type (GOAL_NUDGE | GOAL_SUBMITTED | GOAL_RETURNED | GOAL_APPROVED | PD_DECISION | IMPORT_DONE)`, `entity_type`, `entity_id`, `channel (EMAIL | IN_APP)`, `read_at (nullable)`, `sent_at`
40. **`spotlights`** *(Optional Peer Kudos / Shout-Outs)*
    - `id (uuid PK)`, `school_id (FK)`, `from_user_id (FK)`, `to_user_id (FK)`, `message`, `tags (text[])`, `created_at`

---

## 2. Dynamic JSONB Schema Example (Goal & Observation Template Importer)

When an admin uploads a school's Google Doc / `.docx` / `.pdf` / `.xlsx`, the LLM parser produces this strict JSON structure (validated via **Pydantic v2** in Django Ninja before saving as a `DRAFT` template):

```json
{
  "version": 1,
  "sections": [
    {
      "id": "sec_pathway",
      "title": "Pathway",
      "fields": [
        {
          "id": "pathway_choice",
          "type": "single_select",
          "label": "Choose your focus pathway",
          "required": true,
          "options": [
            "Differentiated Learning",
            "Experiential / Cross-Disciplinary Learning",
            "The Scenic Route"
          ]
        }
      ]
    },
    {
      "id": "sec_inquiry",
      "title": "Inquiry & Goal Formation",
      "fields": [
        {
          "id": "ai_fit",
          "type": "long_text",
          "label": "How could AI or emerging technology fit here?",
          "helper_text": "Optional — check opt-out if not applicable.",
          "allow_opt_out": true,
          "required": false
        }
      ]
    }
  ]
}
```

---

## 3. Core API Contract & RBAC Enforcement

All routes live under `/api/v1/*` (implemented in **Django Ninja**) and run through `TenantAuthMiddleware` + role permission guards.

| Endpoint | Method | Roles | Key Behavior / Guardrails |
| :--- | :---: | :--- | :--- |
| `/api/v1/auth/me` | `GET` | All | Returns `{ user, schoolBranding, permittedDepartments, role }`. |
| `/api/v1/imports/preview` | `POST` | Admin, Superadmin | Parses uploaded CSV/XLSX, returns column auto-mappings & row-level validation warnings without writing to DB. |
| `/api/v1/imports/commit` | `POST` | Admin, Superadmin | Transactional insert of `import_batches`, `survey_responses` (with `is_straight_5`), and `survey_answers`; enqueues AI narrative clustering job. |
| `/api/v1/imports/:batchId/undo` | `POST` | Admin, Superadmin | Verifies `batchId` is the newest active batch for that survey; warns if linked insights exist; atomically deletes batch rows. |
| `/api/v1/insights/spotlight` | `GET` | All (Scoped) | Returns KPIs, sparklines, movers (`|delta| >= 0.10`), Top 3 Strengths/Growth Areas, and Suggested Insights. |
| `/api/v1/insights/snapshot` | `GET` | All (Scoped) | Query: `scope=individual|department|school`, `termId`, `excludeStraight5s`. Returns expandable sub-indices, question means, distributions, and benchmarks. Enforces `n < min_responses_to_display` masking. |
| `/api/v1/insights/trends` | `GET` | All (Scoped) | Multi-term time series + optional Dept/School benchmark series. |
| `/api/v1/insights/quadrant` | `GET` | All (Scoped) | Computes X (`question_mean`) and Y (`Pearson r` against `is_growth_outcome` sub-index mean) + school crosshair averages. |
| `/api/v1/insights/heatmap` | `GET` | Chair, Admin, Superadmin | Query: `pivot=teacher|course`, `showSections=bool`. Returns matrix + color band classifications. |
| `/api/v1/insights/narrative` | `GET` | All (Scoped) | Returns Themes → Subheadings → verbatim `survey_answers.text_value` quotes. |
| `/api/v1/insights/responses` | `GET` | All (Scoped) | Paginated raw responses (100/page). **Strips `student_external_id` unless `role === 'SUPERADMIN'`.** |
| `/api/v1/insights/responses/:id` | `PATCH` | Superadmin (or Config Admin) | Updates answer and appends immutable `response_audit_logs` record. |
| `/api/v1/templates/import` | `POST` | Admin, Superadmin | *(Phase 2)* Extracts text from `.docx`/`.pdf`/`.xlsx` (`python-docx`/`pypdf`/`openpyxl`) → LLM JSON parser → Pydantic v2 validation → returns `DRAFT` `form_templates` record for Preview & Edit UI. |
| `/api/v1/goals` & `/api/v1/goals/:id` | `GET/POST/PATCH` | All (Scoped) | *(Phase 2)* Auto-save draft, state transitions (`SUBMIT`, `RETURN`, `APPROVE`), live insight links, and supervisor `nudge`. |

---

## 4. Key Algorithms & Pipelines

### 4.1 Growth Quadrant Correlation (`Pearson r`)
For each question $q$ in the composite index (e.g., 16 questions):
1. For every student response $i$ in the active school + term filter (respecting `excludeStraight5s`), compute:
   - $x_i$ = student's rating on question $q$
   - $y_i$ = student's mean rating across all questions mapped to `is_growth_outcome = true` (excluding $q$ if it overlaps)
2. Compute Pearson correlation $r(x, y)$ directly in PostgreSQL using the native `CORR(x, y)` aggregate function (requires `n >= 10` paired non-null rows; returns `null` otherwise).

### 4.2 AI Narrative Clustering Pipeline (Zero-PII & Verbatim)
1. Background job queries `survey_answers` where `question_type = 'OPEN_TEXT'` and `text_value` is non-empty for the new `import_batch_id`.
2. **PII Scrub:** Payload to LLM contains **only** `{ answer_id, text_value }` + the school's existing `narrative_themes` list (no teacher names, student IDs, or emails).
3. LLM returns strict JSON: `[{ "answer_id": "...", "theme_id": "...", "suggested_subheading": "..." }]`.
4. Backend writes rows to `narrative_quote_tags` with `assigned_by = 'AI'`. Original `survey_answers.text_value` is never touched.

### 4.3 Performance Optimization Strategy
- **Indexed Joins:** Composite indexes on `survey_responses(school_id, term_id, department_id, teacher_id, is_straight_5)` and `survey_answers(school_id, question_id, response_id)`.
- **Precomputed Term Rollups:** Optionally refresh a lightweight `term_metric_rollups` materialized view after each CSV import/undo so Spotlight, Heat Maps, and Trend Lines execute in `< 100ms` even at 50,000+ rows per school.
