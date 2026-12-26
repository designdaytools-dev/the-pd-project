# Software Requirements Specification (SRS) — Functional & Non-Functional Requirements

| Field | Details |
| :--- | :--- |
| **Product Name** | The PD Project |
| **Document Version** | v1.0 |
| **Date** | December 16, 2026 |
| **Audience** | Engineering (Frontend/Backend), QA, UI/UX Design, PM |
| **Related Docs** | [01-feature-specification.md](./01-feature-specification.md) · [02-prd.md](./02-prd.md) |

---

## 1. Purpose & Scope

This Software Requirements Specification (SRS) translates the [PRD](./02-prd.md) into unambiguous, testable **Functional Requirements**, an exact **RBAC Permission Matrix**, **edge-case handling**, and measurable **Non-Functional Requirements (NFRs)** for engineering and QA execution.

- **Phase 1 (Feb Pilot — Hard Deadline):** Modules `SRS-1` through `SRS-4` (Crystal Springs Uplands School).
- **Phase 2 (Multi-School Platform):** Modules `SRS-5` and `SRS-6` (Goal Template Importer, Goal/Supervisor Workflows, PD Catalog/Budget, Activity Logger, Observation Rubrics).

---

## 2. RBAC Permission Matrix

All permissions are strictly scoped within a single school tenant (`school_id`). Server-side API middleware **must** enforce these rules on every request (never rely on frontend UI hiding alone).

| Resource / Action | Teacher | Dept Chair (HOD) | Division Head / Admin | Superadmin |
| :--- | :---: | :---: | :---: | :---: |
| **View Own Insights** (Spotlight, Snapshots, Narrative, Library) | Yes | Yes | Yes | Yes |
| **View Department Insights & Teacher/Course Heat Maps** | No | Own Dept(s) | All Depts | All Depts |
| **View Division / School-Wide Snapshots** | Benchmark Only* | Benchmark Only* | Yes | Yes |
| **Use `WHOSE DATA` Context Switcher** | No | Own Dept Teachers | All School Teachers | All School Teachers |
| **View Raw Responses Table** | Own Classes Only (No Student ID) | Own Dept (No Student ID) | All School (No Student ID) | All School (**Includes Student ID**) |
| **Edit Raw Responses & View `Row History`** | No | No | Optional (Config) | Yes |
| **Export Raw Responses as CSV** | Own Classes (No Student ID) | Own Dept (No Student ID) | All School (No Student ID) | All School (With Student ID) |
| **Import Survey CSV / Undo Latest Import** | No | No | Yes | Yes |
| **Create / Edit / Duplicate Surveys & Custom Indices** | No | No | Yes | Yes |
| **Manage Roster, Terms, Departments & School Branding** | No | No | Yes | Yes |
| **Manage User Roles & Tenant Settings** | No | No | Limited (Non-Superadmin) | Yes |
| **Create / Edit Own Insights & Highlighter** | Yes | Yes | Yes | Yes |
| **Create / Edit / Submit Own Goals *(Phase 2)*** | Yes | Yes | Yes | Yes |
| **Review, Comment, Approve/Return Direct Reports' Goals *(Phase 2)*** | No | Assigned Reports | All School | All School |
| **Import / Edit School Goal & Observation Templates *(Phase 2)*** | No | No | Yes | Yes |
| **Submit PD Requests & Log PD Activities *(Phase 2)*** | Yes | Yes | Yes | Yes |
| **Approve PD Budget / Enforce Policy Guardrails *(Phase 2)*** | No | Assigned Reports | Yes | Yes |

*\*Teachers and Dept Chairs see Department and Upper School **aggregate benchmark averages** for comparison, never another individual teacher's private scores unless explicitly shared.*

---

## 3. Detailed Functional Requirements

### SRS-1: Authentication, Sessions & Multi-Tenancy *(Phase 1)*

- **SRS-1.1 SSO Authentication:**
  - Support OAuth 2.0 / OIDC login via **Google Workspace** and **Microsoft Entra ID (365)**.
  - Match incoming SSO email against pre-provisioned school roster (`users.email` + `school_id`). Reject unrecognized domains/emails with a clear contact-admin message (no open self-signup).
- **SRS-1.2 Fallback Login (Magic Link / Sign-In Code):**
  - Support time-limited (15-minute), single-use email sign-in codes or magic links for schools not yet connected to SSO or pilot accounts.
  - Rate-limit login attempts (max 5 failed attempts per 15 minutes per IP/account).
- **SRS-1.3 Session Management:**
  - Use `HttpOnly`, `Secure`, `SameSite=Lax` cookies; idle timeout 24 hours (configurable), absolute max session 14 days; instant server-side session revocation on `Sign out` or role downgrade.
- **SRS-1.4 Multi-Tenant Isolation:**
  - Every domain table (`users`, `departments`, `courses`, `sections`, `surveys`, `survey_responses`, `insights`, `goals`, etc.) must include a non-null `school_id` indexed as the leading tenant key (enforced via PostgreSQL Row-Level Security or mandatory repository-layer tenant scoping).

---

### SRS-2: School Setup, Roster, Custom Index Builder & Branding *(Phase 1)*

- **SRS-2.1 Org Structure & Roster Import:**
  - CRUD + CSV bulk import for `Terms` (e.g., `Fall 2023` – `Spring 2026`), `Divisions`, `Departments`, `Courses`, `Sections`, and `Users` (with `role`, `department_id`, and `supervisor_id`).
  - *Validation:* Reject duplicate emails within a school; flag circular supervisor references; allow soft-deactivating departed teachers without deleting historical survey data.
- **SRS-2.2 Custom Index & Sub-Index Builder:**
  - Admins define one or more composite Indices (e.g., *Transformative Teaching Index*) and Sub-Indices (e.g., *Active Learning*, *Problem-Based Learning*) by selecting mapped rated questions (`Q1..Qn`).
  - *Rule:* A single question may belong to both a composite Index and a Sub-Index. Changing mappings triggers cache invalidation so all charts reflect updated math immediately.
- **SRS-2.3 Light White-Label Branding:**
  - Upload school logo (`PNG`/`SVG`, max 2 MB), set primary hex color (validated for WCAG AA contrast against white text), tagline (max 120 chars), and optional login background image.

---

### SRS-3: Survey Management & 3-Step Data Import *(Phase 1; SRS-3.5 Phase 2)*

- **SRS-3.1 Survey Configuration:**
  - Define survey metadata (`title`, `status: Open | Closed`, `scale_min: 1`, `scale_max: 5`), ordered rated questions grouped by section, and open-ended narrative questions.
  - Support `Duplicate survey` (copies questions & index mappings to a new survey without copying response data).
- **SRS-3.2 3-Step CSV/XLSX Import Wizard:**
  - **Step 1 (Upload):** Accept `.csv` and `.xlsx` files up to **25 MB / 10,000 rows** per upload. Parse headers client- or server-side and display row/column count.
  - **Step 2 (Map Columns):** Auto-match exact/fuzzy column names to required system fields (`Term`, `Department`, `Course`, `Section`, `Teacher`, `Q1..Qn`, open-ended text) and optional `Student ID`. Highlight unmapped columns, unknown teacher/course names (with option to auto-create or map), and out-of-range ratings (e.g., values outside `1–5`).
  - **Step 3 (Validate & Commit):** Display dry-run summary (valid rows, skipped/warning rows, matched teachers/terms). Commit in a single database transaction tagged with `import_batch_id`. Nothing is persisted if the user cancels before Step 3.
- **SRS-3.3 Import History & Undo:**
  - List all batches newest-first (`imported_by`, `timestamp`, `filename`, `row_count`, `term`).
  - Allow `Undo` **only** for the newest active import batch per survey. Undoing soft- or hard-deletes all `survey_responses` with that `import_batch_id` and invalidates cached analytics.
- **SRS-3.4 Student Form Preview:**
  - Render an interactive, non-submitting preview of the branded student form showing class selector, Likert radio scales, and open-ended textareas.
- **SRS-3.5 Native Anonymous Survey Links *(Phase 2)*:**
  - Generate unique, unguessable per-section URLs; record submissions without linking student identity to teacher views; display per-section completion progress (`submitted_count / enrolled_count`).

---

### SRS-4: Insights & Visual Analytics Engine *(Phase 1 — Core Pilot Deliverable)*

#### 4.1 Core Calculation & Filter Rules
- **SRS-4.1 Global Filter State:** All Insights views (Spotlight, Snapshots, Trends, Narrative, Raw Data) accept `term_id`, `section_id / course_id`, `teacher_id` (via context switcher), and `exclude_straight_5s` (`boolean`, default `false`).
- **SRS-4.2 Straight-5s Detection:** Computed at import time and stored on each response row (`is_straight_5 = true` iff all non-null rated answers in the row equal `scale_max` AND at least 1 rated question is answered).
- **SRS-4.3 Index & Benchmark Math:**
  - *Question Score:* Arithmetic mean of non-null numeric ratings for that question within the active filter scope, rounded to 2 decimal places.
  - *Sub-Index / Composite Score:* Arithmetic mean of all non-null numeric ratings across its mapped questions within the active filter scope.
  - *Positive Response %:* `(count(rating >= 4) / count(all non-null ratings)) * 100`, rounded to nearest integer.
  - *Prior-Term Delta:* `current_term_score - immediately_preceding_term_score` (show `N/A` if no prior term exists).
- **SRS-4.4 Minimum-Response Anonymity Suppression:**
  - School setting `min_responses_to_display` (default `5`). If a filtered slice has `0 < n < min_responses_to_display`, non-Superadmins see a privacy notice (*"Fewer than 5 responses — details hidden to protect student anonymity"*) instead of dot plots or raw quotes.

#### 4.2 Views & Interactions
- **SRS-4.5 Spotlight:**
  - Render Composite Index KPI card + sparkline, Positive Responses KPI card vs. school benchmark, `Largest gains` (`delta >= +0.10`), `Largest dips` (`delta <= -0.10`), `Top 3 Strengths`, `Top 3 Growth Areas`, and `Suggested Insights` (`|delta vs prior| >= 0.10` or `|delta vs benchmark| >= 0.10`).
- **SRS-4.6 Snapshots (Individual / Department / Division-School):**
  - **Table:** Expandable Sub-Indices → Questions; drag-to-reorder & toggleable columns (`+ Edit columns`); sortable; shows Score, Delta, Dept Index, School Index, `% at 5`..`% at 1`, `n`, and `Save as insight` badge.
  - **Dot Plot:** Stacked/bar distribution for collapsed Sub-Indices; jittered individual student dots (`1–5`) + dashed mean line for expanded questions.
  - **Trend Lines:** Multi-term line series with `n` count per point and toggleable benchmark lines (`None`, `Department`, `Upper School`, `Both`).
  - **Growth Quadrant:** Scatter plot of `X = current_term_score` vs. `Y = Pearson r(question_score, mean_growth_outcomes_score)` across school responses (requires `n >= 10` paired responses; show fallback notice if insufficient data). Crosshairs placed at school averages. Paired sortable table + `Save view`.
- **SRS-4.7 Trends & Comparisons (Teacher & Course Heat Maps):**
  - Matrix of Sub-Indices (expandable to Questions) × Teachers (or Courses, with `Show sections` toggle) + Department benchmark column.
  - 4 configurable score bands (`< 4.2`, `4.2–4.49`, `4.5–4.69`, `4.7+`) displaying **both** color fill and exact numeric score.
  - Include Table, Trend Lines, and Quadrant tabs; `Custom` comparison tab marked `Soon` in Phase 1.
- **SRS-4.8 Narrative Feedback (Strict Verbatim Rule):**
  - Display open-ended student responses grouped under school-defined **Themes** and **Subheadings**.
  - **Hard Invariant:** Verbatim quote text is immutable in the UI and AI pipeline; AI clustering may only assign `theme_id` / `subheading_id` tags to existing `response_id` records.
  - Actions: `+ New theme`, `+ New subheading`, `Rename`, `Move to…`, `Doesn't fit`, `Save as insight`.
- **SRS-4.9 Insight Library & Right-Hand Context Rail:**
  - Persistent right rail (`This screen`) with inline `Highlighter` (`Hide highlights` toggle), `Linked goals`, and `Insight library`.
  - 3-column Insight Library (`Strengths`, `Growth areas`, `Questions`) with `+ New insight`, bulk select/delete, focus tags, `Live tracking` link back to source chart/filter state, and threaded comments.
- **SRS-4.10 Raw Responses Explorer:**
  - Server-side paginated table (100 rows/page, `Show 100 more`), full-text search across open-ended responses, multi-filter bar, `Choose columns`, CSV export (respecting RBAC `Student ID` exclusion), inline `Edit` mode, and immutable `Row history` audit log (`field`, `old_value`, `new_value`, `edited_by`, `edited_at`).

---

### SRS-5: Goal Template Importer & Goal Workflow *(Phase 2)*

- **SRS-5.1 Goal Template Importer (Doc / Excel / PDF → Form Schema):**
  - Accept `.docx`, `.pdf`, `.xlsx`, or pasted Google Doc text (max 10 MB).
  - Backend AI parser extracts a validated JSON Form Schema (`sections[]` → `fields[]` with `type`: `short_text | long_text | single_select | multi_select | dropdown | checkbox | date | file_link`, `label`, `helper_text`, `options[]`, `required`).
  - **Mandatory Review Gate:** System opens the extracted schema in a **Visual Preview & Edit Form Builder**. Admins must inspect, edit, and explicitly click `Publish Template` before teachers can use it. If parsing partially fails, surface unparsed text in a side panel for manual drag-in.
- **SRS-5.2 Goal Editor & State Machine:**
  - States: `Not Started` → `Draft` (auto-saved every 5s of inactivity) → `Submitted` → `Needs Revision` (returns to teacher with comments) OR `Approved / Locked`.
  - Supports template switcher (school template, *SMART Goal*, *Use a past goal*), pathway selection, AI opt-out checkbox, focus tags, dated action items, **live-linked Insights** from `SRS-4`, colleague **Growth partners** (PLC group goals), evidence uploads/links (max 25 MB/file), and granular sharing (`Private`, `Supervisor`, `Specific people/PLCs`, `Everyone`).
- **SRS-5.3 Supervisor Tracking & Nudges:**
  - Summary dashboard showing counts and list of direct reports by goal status (`Not started`, `Draft`, `Submitted / Pending my review`, `Approved`), inline comment threads, and one-click email/in-app `Nudge` (rate-limited to 1 nudge per 24h per goal).

---

### SRS-6: PD Catalog, Budget Approvals, Activity Log & Observations *(Phase 2–3)*

- **SRS-6.1 School PD Catalog & Requests *(Phase 2)*:**
  - Admin-managed catalog of pre-approved and historically attended PD (title, provider, themes, dates, estimated cost, past ratings).
  - Teachers submit PD requests (linked to a goal, cost breakdown, dates) → routed to Supervisor/Admin for approval against the school's PD budget, with explicit policy-override/rejection reason field.
- **SRS-6.2 PD Activity & Session Notes Logger *(Phase 2)*:**
  - Teachers log attended PD events, individual sessions, notes, reflections, and uploaded resources; searchable across years inside the **Longitudinal Teacher Portfolio**.
- **SRS-6.3 Classroom Observation Rubric Importer *(Phase 2)*:**
  - Reuses the `SRS-5.1` Template Importer to digitize 1-page school observation rubrics so supervisors can record scored/narrative classroom observations directly into the teacher's profile.
- **SRS-6.4 Conference URL Analyzer *(Phase 3 — Exploratory)*:**
  - Accepts public HTTP/HTTPS URLs only; enforces 10s fetch timeout and `robots`/auth-wall detection; falls back cleanly to manual form entry if a site is login-gated or unparseable.

---

## 4. Non-Functional Requirements (NFRs)

### NFR-1: Security & Multi-Tenancy
- **Transport & Storage Encryption:** TLS 1.3 for all traffic; AES-256 encryption at rest for database and uploaded files (S3/R2/GCS).
- **Tenant Isolation:** Zero cross-tenant data access verified by automated integration tests covering every API endpoint.
- **Input Sanitization:** Strict CSV formula-injection neutralization (prefix leading `=`, `+`, `-`, `@` on CSV exports) and XSS sanitization on all open-ended student text and comments.
- **Secrets & Auth:** Zero hardcoded secrets; OAuth tokens encrypted at rest; CSRF protection on state-changing requests.

### NFR-2: Student Data Privacy & FERPA Alignment
- **Field-Level Redaction:** `Student ID` is never returned in API responses for Teacher, Dept Chair, or Admin roles (only Superadmin).
- **Anonymity Masking:** Classes below `min_responses_to_display` suppress individual dot plots and raw quotes for non-Superadmins.
- **Data Retention & Deletion:** Support full tenant data export and hard deletion upon school contract termination.

### NFR-3: Performance & Scalability
- **Analytics Latency:** p95 load time `< 2.0 seconds` for Spotlight, Snapshots, Heat Maps, and Trend Lines on a 15,000-row school dataset (scaling to 50,000 rows/school via indexed SQL aggregations or materialized rollups).
- **CSV Import Throughput:** Process and commit a 10,000-row survey file in `< 15 seconds` (with progress indicator; async background job if `> 5,000` rows).
- **Concurrency:** Support at least 100 concurrent active teachers per school (e.g., during an all-faculty PD day) with zero degradation.

### NFR-4: Reliability, Availability & Recovery
- **Uptime Target:** `99.5%` availability during US school hours (Mon–Fri, 6:00 AM – 8:00 PM US Pacific/Eastern).
- **Backups:** Automated daily encrypted database snapshots with 30-day retention and point-in-time recovery (PITR); RPO `< 1 hour`, RTO `< 4 hours`.
- **Transactional Integrity:** All CSV imports and import undos execute atomically (zero partial-import states).

### NFR-5: Auditability & Observability
- **Audit Logs:** Immutable log of all raw response edits (`Row history`), import/undo actions, role changes, and Superadmin `Student ID` accesses.
- **Monitoring:** Structured application logs, error tracking (e.g., Sentry), and p95 latency alerting on analytics endpoints.

### NFR-6: Usability, Accessibility & Browser Support
- **Accessibility:** WCAG 2.1 Level AA compliance—keyboard navigation for core tables/forms, screen-reader labels on charts, and colorblind-safe heat maps (numeric score always visible inside each colored cell).
- **Browsers:** Latest 2 major versions of Chrome, Safari, Edge, and Firefox on macOS, Windows, and Chromebooks.
- **Responsive Layout:** Optimized for desktop/laptop (`>= 1280px`), fully usable on tablets (`>= 768px`), with readable view-only layouts on mobile.

### NFR-7: AI Safety & Determinism Guardrails
- **No Student PII to LLMs:** Strip `Student ID`, student names, and email addresses before sending open-ended text to any LLM for narrative theme clustering.
- **Verbatim Enforcement:** AI outputs for Narrative Feedback are restricted to JSON arrays of `{ response_id, theme_id, subheading_id }`—the application always renders original text directly from the database.
- **Human-in-the-Loop:** AI-generated Goal/Observation templates (`SRS-5.1`) cannot be published without explicit admin review.

---

## 5. Key Edge Cases & QA Checklist

| Scenario | Required System Behavior |
| :--- | :--- |
| **CSV has duplicate or malformed rows** | Flag exact row numbers in Step 2; allow admin to fix or skip invalid rows before Step 3 commit. |
| **Teacher teaches 0 classes in current term** | Show clear empty state with option to view historical terms; do not render broken/NaN charts. |
| **Only 1 term of data exists** | Hide/disable prior-term delta (`—` instead of `0.00`) and suppress `Largest gains/dips` with an explanatory note. |
| **All responses in a class are Straight-5s & filter is ON** | Display `"0 responses after excluding Straight-5s"` empty state with one-click reset to include Straight-5s. |
| **Small class (`n < 5`)** | Show aggregate score only if permitted, or suppress dot plots/quotes per school's anonymity threshold. |
| **Admin undoes an import after teachers saved insights** | Warn admin before Undo if insights reference that batch; mark orphaned insights as `"Source import undone"` rather than crashing. |
| **Uploaded Goal Template PDF is a scanned image** | Detect low text density; inform admin or run OCR, and always route to the Visual Preview & Edit Builder. |
| **User role downgraded mid-session** | Next API call immediately enforces new reduced permissions (no stale JWT privilege retention). |
