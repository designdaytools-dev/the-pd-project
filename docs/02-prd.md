# Product Requirements Document (PRD) — The PD Project

| Field | Details |
| :--- | :--- |
| **Product Name** | The PD Project |
| **Document Version** | v1.0 (Draft for Stakeholder & Team Review) |
| **Date** | December 16, 2026 |
| **Product Owner / Client** | Namman Sachdeva (PD Project Inc.) |
| **Related Document** | [01-feature-specification.md](./01-feature-specification.md) |
| **Primary Pilot Launch** | Crystal Springs Uplands School — **February 2027** (50–100 teachers) |

---

## 1. Executive Summary

**The PD Project** is a multi-tenant B2B SaaS platform that helps US independent schools turn fragmented teacher feedback into personalized, data-backed Professional Development (PD).

Schools invest \$50,000–\$100,000 annually in teacher PD and collect rich feedback (student course surveys, classroom observations, peer feedback), yet these inputs live in disconnected Google Forms, Word/Google Docs, and notebooks. As a result, supervisors become bottlenecks, teachers set goals without objective data, and PD learnings are lost year over year.

This PRD defines the product requirements for:
- **Phase 1 (February Pilot MVP):** Multi-tenant Auth/RBAC, Roster & Custom Index setup, CSV/Excel Survey Import, and the complete **Insights & Visual Analytics** suite for Crystal Springs Uplands School.
- **Phase 2 (Scalable Multi-School Platform):** **Goal Template Importer** (Google Docs/Word/Excel → form builder), full Goal & Supervisor Workflows, Classroom Observation Rubrics, School-Curated PD Catalog & Budget Approvals, and the PD Activity Logger / Teacher Portfolio.
- **Phase 3 (Expansion / Exploratory):** Automated Conference URL Analyzer, Open-Web PD Recommendations, LMS/Gradebook Integrations, PD ROI Tracking, and Cross-School Benchmarking.

---

## 2. Business Context, Target Market & Objectives

### 2.1 Target Market (ICP & TAM)
- **Ideal Customer Profile (ICP):** US non-sectarian private ("independent") schools with **35+ teachers** (part-time & FTE).
- **Initial TAM:** **1,171 schools** (derived from NCES PSS data: 859 named schools out of 22,000 respondents scaled to 30,000 US private schools).
- **Buyer Personas:**
  - *Functional Buyer:* Director of Teaching & Learning / Dean of Academics.
  - *Technical Buyer:* Director of Technology.
  - *Economic Buyer:* Functional/Technical buyers up to ~\$5K–\$10K; Head of School or CFO above threshold.

### 2.2 Product Objectives
1. **Eliminate the Supervisor Bottleneck:** Enable teachers to independently interpret multi-term feedback without needing 1:1 data walkthroughs.
2. **Ground Goals in Objective Evidence:** Connect multi-source teacher data directly to annual growth plans.
3. **Preserve School Autonomy:** Never force a rigid template—allow every school to import its own survey indices, goal forms, and observation rubrics.
4. **Build Institutional Memory:** Centralize PD notes, evidence, and growth history so knowledge persists across supervisor and leadership turnover.

---

## 3. Success Metrics & KPIs

| Category | Metric | Phase 1 Target (Feb Pilot) | Phase 2 Target (Multi-School) |
| :--- | :--- | :--- | :--- |
| **Adoption** | % of invited teachers logging in & viewing Insights within 30 days | ≥ 80% of Crystal Springs faculty (50–100 teachers) | ≥ 80% across onboarded schools |
| **Engagement** | Teachers saving ≥ 2 insights to their Insight Library per term | ≥ 60% of active teachers | ≥ 70% of active teachers |
| **Efficiency** | Admin time to import a full term's survey (~1,700+ rows) | < 15 minutes end-to-end | < 10 minutes end-to-end |
| **Supervisor Relief** | Reduction in supervisor time spent preparing teacher data summaries | Qualitative sign-off from Crystal Springs admin | ≥ 50% time reduction |
| **Workflow Completion** | % of teachers submitting annual goals on time via platform | N/A (Phase 2) | ≥ 90% on-time submission |
| **Performance** | Dashboard load time with 12,000+ survey rows | < 2.0 seconds (p95) | < 2.0 seconds (p95) |

---

## 4. User Personas & Jobs-to-be-Done

1. **Classroom Teacher** *(e.g., Drew Lockridge, Emerson Ingram)*
   - *Job:* Understand what students appreciate and where they struggle across my classes, save key takeaways, build a meaningful annual goal, and log PD notes I can actually find next year.
   - *Pain:* Raw spreadsheets and heat maps are hard to interpret; 300+ open-ended comments are overwhelming; old conference notes disappear.
2. **Department Chair / Supervisor (HOD)** *(e.g., Reese Lindqvist — Math)*
   - *Job:* Spot department-wide strengths and course-level dips (e.g., Statistics lagging behind Pre-Calculus), coach 10–40 teachers effectively, and track goal review status without opening 30 separate Google Docs.
   - *Pain:* Manual follow-ups over email; no single dashboard of who has submitted goals or who needs help.
3. **Division Head / School Admin** *(e.g., Dana Whitfield)*
   - *Job:* Monitor school/division-wide teaching health across semesters, upload new term surveys, configure school templates/indices, and ensure PD spend aligns with institutional priorities.
4. **Superadmin** *(e.g., Riley Chen)*
   - *Job:* Onboard schools, manage roles/permissions, audit raw data edits, and access restricted fields (e.g., `Student ID`) when investigating anomalies.

---

## 5. Scope Boundaries & Non-Goals

### In-Scope for Phase 1 (Feb Pilot — Hard Deadline)
- Multi-tenant Authentication (Google/Microsoft SSO + fallback sign-in code) & RBAC.
- School Roster, Term, Department, Course/Section setup & Light School Branding.
- Custom Index & Sub-Index configuration (supporting Crystal Springs' *Transformative Teaching Index* and 9 sub-indices).
- 3-Step CSV/Excel Survey Import Wizard + Import History/Undo + Survey Manager & Form Preview.
- Complete **Insights** suite: Spotlight, Snapshots (Individual, Department, Division/School — Table, Dot Plot, Trend Lines, Growth Quadrant), Trends & Comparisons (Teacher & Course/Section Heat Maps), Narrative Feedback Organizer, Insight Library, In-Page Highlighter, and Raw Responses Explorer.

### Explicit Non-Goals for Phase 1 (Deferred to Phase 2 / 3)
- Live integrations with external LMS/SIS platforms (Canvas, Toddle, Blackbaud, PowerSchool).
- Automated scraping of external conference websites (URL Analyzer).
- Open-web PD recommendation engine across all US conferences.
- Cross-school benchmarking or automated PD-to-student-grade ROI attribution.
- Full native student survey distribution (Phase 1 relies on CSV/Excel import of Google Form exports; native anonymous links ship in Phase 2).

---

## 6. Detailed Functional Requirements & Acceptance Criteria

### 6.1 Module 1: Authentication, RBAC & Multi-Tenancy *(Phase 1)*
- **FR-1.1 SSO & Login:** Users must be able to sign in with Google Workspace or Microsoft 365 SSO, with an optional email magic-link or sign-in code fallback.
- **FR-1.2 Tenant Isolation:** All database queries and file storage must be scoped by `school_id`. Cross-tenant data leakage must be impossible at the API/query layer.
- **FR-1.3 Role Permissions:**
  - *Teacher:* View only own analytics, own goals, and items explicitly shared with them. Cannot view `Student ID` or other teachers' private data.
  - *Department Chair:* View own data + all teachers/courses in assigned department(s). Cannot view other departments unless granted.
  - *Admin:* View all departments/divisions in their school; manage imports, surveys, rosters, and branding. Cannot view `Student ID` unless explicitly enabled.
  - *Superadmin:* Full tenant access including `Student ID` and raw-data edit history.
- **FR-1.4 Context Switcher:** Leaders must have a persistent `WHOSE DATA` / `DEPARTMENT` switcher to inspect any authorized teacher or department seamlessly.
- **Acceptance Criteria:**
  - Logging in as a Teacher and manually navigating to another teacher's URL returns `403 Forbidden`.
  - `Student ID` column is stripped from API payloads for all non-Superadmin roles.

---

### 6.2 Module 2: School Setup, Roster & Custom Index Mapper *(Phase 1)*
- **FR-2.1 Org & Roster Import:** Admins can upload or manage Terms, Divisions (Middle/Upper), Departments, Courses, Sections, and Teacher ↔ Supervisor mappings via CSV or UI.
- **FR-2.2 Custom Index Builder:** Admins can group any subset of rated survey questions into named Indices and Sub-Indices (e.g., *Active Learning* = average of 4 specific questions) without code changes.
- **FR-2.3 Light White-Label Branding:** Schools can configure logo, primary accent color, tagline, and login banner image.
- **Acceptance Criteria:**
  - Changing a sub-index question mapping recalculates all Snapshot, Heat Map, and Trend Line scores consistently across the app.

---

### 6.3 Module 3: Survey Management & Data Import *(Phase 1; FR-3.4 Phase 2)*
- **FR-3.1 3-Step Import Wizard:**
  1. *Upload:* Drag-and-drop CSV/XLSX (up to 10,000+ rows).
  2. *Columns:* Map file headers to system fields (`Term`, `Department`, `Course`, `Section`, `Teacher`, `Student ID`, `Q1..Qn`, open-ended text columns) with validation warnings for unmapped/malformed rows.
  3. *Import:* Preview summary counts; commit transactionally (*"Nothing goes into the platform until you import"*).
- **FR-3.2 Import History & Undo:** Display chronological import history with an `Undo` action for the most recent import of a survey, cleanly reverting all rows from that batch.
- **FR-3.3 Survey Manager & Preview:** Create/edit/duplicate surveys and preview the branded student form.
- **FR-3.4 Native Anonymous Survey Links *(Phase 2)*:** Generate unique anonymous links per class section and track student completion rates per class.
- **Acceptance Criteria:**
  - Importing Crystal Springs' 3-term dataset (~5,000–12,000 rows) completes without timeout and is immediately queryable in Insights.
  - Undoing the latest import restores all metrics to their exact pre-import state.

---

### 6.4 Module 4: Insights & Visual Analytics *(Phase 1 — Core Pilot Deliverable)*

#### 4A. Spotlight
- **FR-4.1 KPI Cards:** Show composite Index score (with delta vs. prior term + sparkline) and % Positive Responses (4s & 5s) vs. Division/School benchmark.
- **FR-4.2 Auto-Detected Movers & Suggestions:** Automatically surface `Largest Gains` and `Largest Dips` (`>= 0.10` change vs. prior term), `Top 3 Strengths`, `Top 3 Growth Areas`, and `Suggested Insights` (`>= 0.10` delta vs. prior term or Dept/School average). Every card has a one-click `Save as insight` action.

#### 4B. Snapshots (Individual, Department, Division/School)
- **FR-4.3 Table View:** Expandable rows (Sub-Index → Questions) with drag-to-reorder columns, `+ Edit columns`, sort, prior-term delta, Dept & School benchmarks, `% at 5` through `% at 1`, `n` students, and `Save as insight` / `Saved in N insight` badges.
- **FR-4.4 Dot Plot:** Rating distribution bars for sub-indices; individual student response dots for expanded questions with dashed average line.
- **FR-4.5 Trend Lines:** Multi-term line charts with response counts (`n`) per term and `SHOW ALONGSIDE` benchmark toggles (`None`, `Department`, `Upper School`, `Both`).
- **FR-4.6 Growth Quadrant:** Scatter plot of current term score (X-axis) vs. Pearson correlation with Growth Outcomes / "Tie to growth" (Y-axis), divided by school average crosshairs into quadrants (*Strength*, *Opportunity*, *Already Solid*, etc.), paired with a sortable table and `Save view`.

#### 4C. Trends & Comparisons
- **FR-4.7 Teacher & Course Heat Maps:** Color-coded matrix (Sub-Indices/Questions × Teachers or Courses) using 4 score bands (`< 4.2`, `4.2–4.49`, `4.5–4.69`, `4.7+`) + Department benchmark column. Course Trends includes a `Show sections` toggle. Includes Table, Trend Lines, and Quadrant tabs.
- **FR-4.8 Custom Comparisons *(Phase 2)*:** Ad-hoc cohort comparison builder.

#### 4D. What Students Said & Collaboration
- **FR-4.9 Narrative Feedback Organizer:** Displays verbatim open-ended student quotes grouped under school-defined **Themes** and **Subheadings**.
  - **Strict Rule:** Student quotes must **never** be reworded or paraphrased.
  - Supports AI-assisted initial grouping upon import, plus manual `+ New theme`, `+ New subheading`, `Rename`, `Move to…`, `Doesn't fit`, and `Save as insight`.
- **FR-4.10 Insight Library:** 3-column workspace (`Strengths`, `Growth areas`, `Questions`) with filter by teacher/library, `+ New insight`, bulk actions, focus-area tags, live-tracking status, linked-goal badges, and comments.
- **FR-4.11 Right-Hand Context Rail:** Persistent `This screen` panel with inline `Highlighter` (`Hide highlights` toggle), `Linked goals`, and `Insight library`.
- **FR-4.12 Raw Responses Explorer:** Paginated table (100 rows/page + `Show 100 more`), full-text search, multi-facet filters, `Choose columns`, `Export as CSV`, inline `Edit` mode, and `Row history` audit trail.

#### 4E. Global Filters
- **FR-4.13 Straight-5s Filter:** Every Insights view must support toggling `Straight-5s included` vs. `Straight-5s excluded` (excluding responses where a student answered `5` on every rated question).

---

### 6.5 Module 5: Goal Planning & Template Importer *(Phase 2)*
- **FR-5.1 Goal Template Importer (Doc / Excel / PDF → Form):**
  - Admin uploads an existing school goal template (`.docx`, `.pdf`, `.xlsx`, or pasted Google Doc).
  - An AI/LLM parser extracts sections, prompts, helper descriptions, and field types (`short_text`, `long_text`, `single_select`, `multi_select`, `dropdown`, `checkbox`, `date`, `file_or_link`) into a structured JSON schema.
  - System opens a **Visual Preview & Edit Form Builder** where the admin reviews, edits, reorders, and publishes the template. *(Human-in-the-loop review is mandatory before publishing.)*
- **FR-5.2 Structured Goal Editor:** Supports term selection, template picker (school template, *SMART Goal*, *Use a past goal*), pathway selector, inquiry prompts (with AI opt-out checkbox), one-sentence goal + focus tags, dated action items, annual deliverable, auto-save, and `Submit to Department Chair`.
- **FR-5.3 Live-Linked Insights:** Teachers can attach saved insights from Module 4 to any goal, displaying live metric tracking and a `View live insight` deep link.
- **FR-5.4 Group Goals & Evidence:** Support tagging colleague **Growth partners** (PLCs), attaching progress evidence (links/files, student work samples, observation notes), and accessing a school resource library.
- **FR-5.5 Supervisor Dashboard & Nudges:** Supervisors see a status tracker of all direct reports (*Not started*, *Draft*, *Submitted*, *Needs revision*, *Approved/Locked*), receive alerts for pending reviews, comment inline, and send one-click reminder nudges.
- **FR-5.6 Sharing Controls:** Per-goal visibility (`Private`, `Supervisor only`, `Specific people/PLCs`, `Everyone can view`) and a `Shared with you` list.

---

### 6.6 Module 6: PD Discovery, Shortlisting & Budget Approval *(Phase 2–3)*
- **FR-6.1 School-Curated & Historical PD Catalog *(Phase 2)*:** Admins import pre-approved and historically attended conferences/courses (with tags, dates, estimated costs, and past teacher reviews).
- **FR-6.2 Goal-to-PD Matching *(Phase 2–3)*:** Surface catalog PD aligned with a teacher's goal themes/insights; display a gentle alignment warning when a teacher selects an unrelated PD opportunity.
- **FR-6.3 PD Request, Budget & Policy Guardrails *(Phase 2)*:** Teachers submit PD requests (fee, travel, lodging, dates); supervisors/admins approve against the school's PD budget and can reject/comment if a request violates school policy (e.g., student-facing AI ban).
- **FR-6.4 Conference URL Analyzer *(Phase 3 — Exploratory)*:** Paste a public conference URL to extract sessions, dates, and budget estimates; must gracefully fall back to manual entry when encountering paywalls, logins, or unsupported formats.

---

### 6.7 Module 7: PD Activity Logging & Longitudinal Portfolio *(Phase 2–3)*
- **FR-7.1 PD Activity & Session Notes Logger *(Phase 2)*:** Teachers log attended PD events, sessions, key takeaways, reflections, and attached speaker materials linked to their goals.
- **FR-7.2 Longitudinal Teacher Portfolio *(Phase 2)*:** Multi-year chronological record per teacher combining feedback trends, annual goals, completed PD, evidence, and reflections.
- **FR-7.3 Internal Expert Discovery & Community Sharing *(Phase 2–3)*:** Help leaders identify top-performing teachers per competency, support peer kudos (*Spotlights*), and export end-of-year PD share-out summaries.

---

### 6.8 Module 8: Additional Data Sources & Integrations *(Phase 2–3)*
- **FR-8.1 Classroom Observation Notes & Rubric Import *(Phase 2)*:** Reuse the Template Importer (`FR-5.1`) to digitize each school's 1-page classroom observation rubric so supervisors can record observations directly in the platform.
- **FR-8.2 Peer & Supervisor Feedback *(Phase 2–3)*:** Structured 360/peer feedback forms feeding into the teacher's unified Insights view.
- **FR-8.3 AI Brainstorming & Smart Summaries *(Phase 2–3)*:** Plain-English executive summaries of multi-source teacher data and AI-assisted goal/action-step brainstorming.

---

## 7. Data, Analytics & Privacy Rules

1. **Composite & Sub-Index Math:** Each sub-index score is the arithmetic mean of its mapped Likert questions across filtered responses; composite index (e.g., *Transformative Teaching Index*) is the mean of its 16 mapped questions.
2. **Straight-5s Rule:** A response row is flagged `is_straight_5 = true` if every answered Likert question in that row equals `5` (with ≥ 1 question answered). Toggling this filter recalculates all KPIs, tables, dot plots, trends, quadrants, and heat maps in real time.
3. **Mover Threshold:** Spotlight `Largest gains` / `Largest dips` and `Suggested insights` trigger when `|delta| >= 0.10` vs. prior term or benchmark.
4. **Heat Map Score Bands (Configurable per school):**
   - `< 4.20` (Needs attention)
   - `4.20 – 4.49` (Approaching / Solid)
   - `4.50 – 4.69` (Strong)
   - `>= 4.70` (Exceptional)
5. **Minimum-Response Anonymity Threshold:** Configurable per school (recommended default: `n < 5` suppresses granular distribution/raw quote attribution for non-Superadmins to protect student anonymity).
6. **Verbatim Narrative Integrity:** AI may cluster, tag, and suggest subheadings for open-ended responses, but must **never** alter or fabricate student quote text.

---

## 8. Non-Functional Requirements (NFRs)

- **Security & Privacy:** TLS 1.3 in transit, AES-256 at rest, strict row-level tenant isolation (`school_id`), immutable audit logs for raw response edits (`Row history`), and FERPA-aligned data handling.
- **Performance:** Support up to 50,000 survey rows per school tenant with `< 2s` p95 dashboard load times and `< 15s` CSV import processing for 10,000 rows.
- **Usability & Responsiveness:** Desktop-first (primary usage by teachers/admins on laptops) with clean tablet/mobile readability for viewing Spotlight and Goals.
- **Accessibility:** WCAG 2.1 AA contrast compliance (especially on heat map color bands—pair color with numeric values so charts are colorblind-safe).
- **Reliability:** Automated daily database backups and zero-downtime deployments.

---

## 9. Target Delivery Timeline

| Milestone | Target Date | Key Deliverables |
| :--- | :--- | :--- |
| **M0: Discovery & PRD Sign-Off** | Dec 22–23, 2026 | Stakeholder review of Feature Spec & PRD; lock Feb MVP scope & Crystal Springs data schema. |
| **M1: Architecture & UI/UX Design** | Late Dec – Early Jan | Multi-tenant DB schema, Auth/RBAC design, finalized Figma designs for Insights & Import flows. |
| **M2: Term 3 Data Ingestion Test** | Jan 16–20, 2027 | Ingest Crystal Springs' real 3-term survey data (Term 3 closes Jan 15) into staging; verify index math & narrative clustering. |
| **M3: Phase 1 Pilot Launch (Crystal Springs)** | **Early February 2027** | Production rollout of Modules 1–4 for 50–100 Crystal Springs teachers & admins. |
| **M4: Phase 2 Build (Goals, Importer & PD Log)** | Feb – April 2027 | Goal Template Importer, Goal & Supervisor Workflows, Observation Rubrics, School PD Catalog & Activity Logger. |

---

## 10. Risks, Guardrails & Open Questions

### Key Risks & Mitigations
- **Risk 1: Messy School Templates Breaking Importer (`FR-5.1`)**  
  *Mitigation:* Always route AI-parsed templates through a Visual Preview & Edit Form Builder before publishing.
- **Risk 2: AI Hallucinating or Paraphrasing Student Feedback (`FR-4.9`)**  
  *Mitigation:* Store verbatim `response_id` references only; AI outputs cluster IDs/labels, never rewritten text.
- **Risk 3: Scope Creep Before February Deadline**  
  *Mitigation:* Strictly gate Phase 1 to Modules 1–4 (Data Import + Insights); run Goal Planner & PD workflows on a parallel Phase 2 track.
- **Risk 4: Conference URL Scraping Guardrails (`FR-6.4`)**  
  *Mitigation:* Defer to Phase 3; start Phase 2 with school-curated/historical PD catalogs.

### Open Questions for Next Week's Call
1. Does Crystal Springs use **Google Workspace** or **Microsoft 365** for staff SSO?
2. What exact **minimum-response threshold** (e.g., `< 5` students) should suppress small-class drill-downs?
3. Does Crystal Springs require **PDF export** of individual teacher Insight reports for February, or is web-only + CSV export sufficient?
4. Will Crystal Springs share their anonymized/real Term 1–2 survey CSVs before Jan 15 so we can validate the importer and index math early?
