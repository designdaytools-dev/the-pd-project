# The PD Project — Complete Feature Specification & Scope Verification

**Document Purpose:** Comprehensive module-by-module feature list for stakeholder review and sign-off.  
**Date:** December 16, 2026  
**Target Beachhead:** US Non-Sectarian Independent Schools (35+ teachers; initial TAM: ~1,171 schools)  
**Immediate Pilot Milestone:** Crystal Springs Uplands School — 50–100 teachers onboarded onto **Data Import & Insights** by **February** (Term 3 survey closes Jan 15 / available Jan 16).

---

## 1. Product Overview

**The PD Project** is a B2B SaaS platform purpose-built for independent schools to personalize, track, and measure teacher Professional Development (PD). It replaces fragmented spreadsheets, Google Docs, paper observation rubrics, and personal notebooks with a connected 4-stage teacher growth loop:

1. **Bring Data In:** Consolidate student course surveys (and later classroom observations, peer feedback, supervisor evaluations, and student assessment data).
2. **Understand It (Insights):** Transform raw feedback into intuitive, role-appropriate visual analytics and verbatim comment themes so teachers can self-serve insights without waiting on a supervisor.
3. **Decide What to Work On (Goals):** Build personalized annual growth plans using each school's own template, linked directly to live data insights and institutional priorities.
4. **Act On It & Retain (PD & Portfolio):** Discover/shortlist aligned PD opportunities, manage approvals/budgets, log session notes and evidence, and build a multi-year teacher growth portfolio.

### 1.1 Product Must-Haves *(From Namman's DesignDay Brainstorming)*
1. **Intuitive for Ages 20–70:** Zero-jargon UX usable by veteran educators and new teachers alike.
2. **Beautiful & Modern UI:** Clean, inspiring design (clear contrast to outdated legacy tools).
3. **Simple, Fast Onboarding:** Avoid complex/time-intensive setup (explicit lesson from Toddle).
4. **Low Time-to-First-Wow (Agentic UX):** Creating, analyzing, identifying insights, and inputting data should feel assisted/agentic rather than manual form-filling.
5. **Cybersecurity, Privacy Compliance & Accessibility:** FERPA/state-privacy alignment, strong security posture, and WCAG 2.1 AA accessibility.
6. **Collaborative by Default:** Built for seamless peer + supervisor collaboration.
7. **Deep School Ecosystem Integrations:** Google Workspace / Microsoft 365 (**SSO + Drive + Meet**), **SIS** (Rostering + Grades), and **LMS** (v2 grades & curriculum fix recommendations).

---

## 2. User Roles & Access Summary

| Role | Primary Responsibilities | Data Visibility Scope |
| :--- | :--- | :--- |
| **Teacher** | View personal insights, bookmark findings, draft/submit annual goals, log PD activities & evidence | Own data, own goals, and insights/goals explicitly shared with them (or school-wide). No access to Student IDs. |
| **Department Chair / Supervisor (HOD)** | Monitor department health, compare courses/teachers, coach teachers, review/comment on goals, nudge pending submissions | Own data + all teachers/courses in their assigned department(s) + assigned direct reports' goals. |
| **Division Head / School Admin** | Oversee division/school-wide trends, manage surveys & data imports, configure templates/indices, oversee PD policies | Entire division or school across all departments (anonymized student responses). |
| **Superadmin** | System administration, school onboarding, data auditing, and sensitive field access | Full access across the school tenant, including raw `Student ID` fields and row-level edit history. |

### 2.1 Role-by-Role Feature Breakdown

#### A. Teacher *(Personal Growth Workspace)*
- **Phase 1 (Feb Pilot):** Google/Microsoft SSO or sign-in code; **Spotlight** KPIs, gains/dips, Top 3 Strengths/Growth Areas & Suggested Insights; **Individual Snapshots** (Table with draggable/editable columns, Dot Plot, Multi-Term Trend Lines with Dept/School benchmarks, Growth Quadrant); **Global Filters** (Term, Section, Straight-5s toggle); **Narrative Feedback** (verbatim quotes grouped by Theme/Subheading); **Insight Library** (`Strengths`, `Growth areas`, `Questions`), right-hand **Highlighter**, & **Save View**; own-class **Raw Responses** search/CSV export (no `Student ID`, `n < 5` anonymity protected); inline **Pilot Feedback** box & `How to use this view` guides.
- **Phase 2–3:** **Goal Editor** (school imported template, *SMART*, or *Past Goal*) with auto-save, **live-linked insights**, quarterly milestones, evidence uploads, **PLC Growth Partners**, and sharing controls; **PD Discovery & Requests** (school catalog, goal-alignment alerts, budget/travel requests, exploratory URL analyzer); **PD Activity & Session Notes Logger**; **Longitudinal Portfolio**; **End-of-Year PD Share-Out Summary**; peer feedback (360), peer kudos (*Spotlights*), and AI goal brainstorming.

#### B. Supervisor *(Department Chair / HOD & Division Head / School Admin)*
*(Includes all Teacher features for their own classes, plus leadership & school setup tools.)*
- **Phase 1 (Feb Pilot):** `WHOSE DATA` / `DEPARTMENT` context switcher; **Department & Division/School Snapshots**; **Teacher & Course/Section Heat Maps** (4 score bands + `Show sections` toggle); Department/School **Raw Responses** search & CSV export (no `Student ID`); **Admin Setup** — 3-Step CSV/XLSX Import Wizard + Atomic Undo, Survey Manager & Branded Student Form Preview, **Custom Index & Sub-Index Builder**, **Narrative Theme Governance**, Org/Roster Management, and Light School Branding.
- **Phase 2–3:** **Goal & Observation Template Importer** (`Doc/Word/PDF/Excel → AI Schema → Preview & Edit Builder`); **Supervisor Goal Review Dashboard** (all direct reports' statuses, inline comments, approve/return, rate-limited 1/24h nudges); **Classroom Observations** entry & sharing; **PD Catalog, Budget Rollup & Policy Approvals** (\$50K–\$100K budget tracking & AI policy guardrails); **School Resource Library** management; **Custom Ad-Hoc Comparisons**; **Internal Expert Discovery**; Native anonymous student survey links & completion tracking; multi-year strategic planning / PD ROI & cross-school benchmarking.

#### C. Super Admin *(Platform / Full-Tenant Control)*
*(Includes all Supervisor/Admin features, plus security, auditing & multi-tenant ops.)*
- **Phase 1 (Feb Pilot):** Multi-tenant school provisioning & SSO/domain setup; tenant configuration (`min_responses_to_display` anonymity threshold, heat map color bands, AI policy); full role management, soft-deactivation of departed staff, & instant session revocation; **exclusive `Student ID` visibility** in Raw Explorer & CSV exports; inline **Raw Data Editing** & immutable **`Row history` / security audit logs**; anonymity override for troubleshooting; **Demo / Sandbox Data Reset**; full tenant data export & contract-end hard deletion (FERPA).
- **Phase 2–3:** Background job queue & Dead-Letter Queue (DLQ) monitoring (large imports, AI clustering, template parsing); cross-school pilot feedback triage; LMS/SIS integration configuration (Toddle, Canvas, Blackbaud, PowerSchool).

---

## 3. Module-by-Module Feature List

> **Legend:**  
> - **Phase 1 (Feb MVP):** Required for Crystal Springs pilot launch.  
> - **Phase 2 (Core Platform):** Required to scale across independent schools.  
> - **Phase 3 (Expansion / Exploratory):** High-value roadmap items requiring further discovery or guardrails.

---

### Module 1: Authentication, Roles, Permissions & Multi-Tenancy

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **1.1** | **School SSO & Login** | Sign in via Google Workspace or Microsoft 365 SSO (matching independent school ecosystems), with magic-link or sign-in code fallback. | Phase 1 | Easy |
| **1.2** | **Multi-Tenant Isolation** | Strict tenant-level data separation ensuring every school's surveys, responses, goals, and users are completely isolated. | Phase 1 | Easy |
| **1.3** | **Role-Based Access Control (RBAC)** | Granular permissions across Teacher, Department Chair, Division Head/Admin, and Superadmin roles, including field-level restrictions (e.g., hiding `Student ID` from non-Superadmins). | Phase 1 | Easy |
| **1.4** | **Context Switcher (`Whose Data` / `Department`)** | Allows authorized leaders (Chairs, Admins, Superadmins) to seamlessly switch between their own view, any teacher's view, or any department's view. | Phase 1 | In Demo · Easy |
| **1.5** | **Student Privacy & Anonymity Safeguards** | Keeps student survey responses anonymous to teachers, supports minimum-response thresholds (to prevent identifying students in tiny classes), and aligns with FERPA expectations. | Phase 1 | Easy–Medium |
| **1.6** | **Session Revocation, Audit Logs & Tenant Offboarding** | Instant server-side session revocation on role downgrade/sign-out, immutable audit logs (role changes, imports, `Student ID` access), and full tenant data export / contract-end hard deletion (FERPA). | Phase 1 | Easy |

---

### Module 2: School Setup, Roster & Branding

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **2.1** | **Org Structure & Roster Management** | Configure academic terms/semesters, divisions (Lower/Middle/Upper School), departments, courses, sections, and Teacher ↔ Supervisor reporting relationships (with bulk CSV roster import). | Phase 1 | Easy |
| **2.2** | **Custom Index & Sub-Index Builder** | Allows each school to map its own survey questions into custom indices and sub-indices (e.g., Crystal Springs' *Transformative Teaching Index* and its 9 sub-indices) with automated averaging and weighting. | Phase 1 | Medium |
| **2.3** | **Basic School White-Label Branding** | Optional school logo in navigation/login screens, school color accents, login screen hero photo, and school tagline (nice-to-have for pilot, standard for onboarding). | Phase 1 (Light) | In Demo · Easy |
| **2.4** | **In-App Onboarding & Pilot Feedback** | Built-in `How to use this view` contextual guides on analytics screens, `About this question` tips in goal forms, and inline pilot feedback boxes. | Phase 1 | In Demo · Easy |
| **2.5** | **Demo / Sandbox Reset Mode** | One-click `Reset demo data` and synthetic showcase mode (`Practice`, `Showcase`, `Branded showcase`) for sales demos and school onboarding training. | Phase 1 | In Demo · Easy |
| **2.6** | **School Resource Library** | Admin-managed repository of shared school guides, rubrics, and templates that teachers can attach directly inside their goal plans. | Phase 2 | Partial in Demo · Easy |
| **2.7** | **Mission, Values & Teaching Standards Ingestion** | Import each school's Mission & Values, Teaching Standards, and Teacher Curriculum docs so Insights and Goals can be checked for institutional alignment. | Phase 2 | Medium |

---

### Module 3: Survey Management & Data Import

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **3.1** | **3-Step CSV / Excel Import Wizard** | Drag-and-drop upload (`Upload` → `Map Columns` → `Import`) for Google Forms / spreadsheet exports (up to 10,000+ rows) with validation before committing data. | Phase 1 | In Demo · Easy |
| **3.2** | **Import History & Undo** | Chronological log of past data imports with one-click undo for the most recent import of a survey to safely recover from upload errors. | Phase 1 | In Demo · Easy |
| **3.3** | **Survey Template Manager** | Create, edit, and duplicate surveys containing Likert-scale (e.g., 1–5) rated questions grouped by section and open-ended narrative questions, with status (`Open`/`Closed`) and term response counts. | Phase 1 | In Demo · Easy–Medium |
| **3.4** | **Branded Student Form Preview** | Live preview of the student-facing survey form showing school branding, class/teacher selector, rating scales, and open-ended prompts. | Phase 1 | In Demo · Easy |
| **3.5** | **Native Survey Administration & Completion Tracking** | Generate anonymous per-class survey links so students submit directly into the platform, with admin dashboards to track completion rates across classes (reducing reliance on external add-ons). | Phase 2 | Medium |

---

### Module 4: Insights & Visual Analytics *(Primary Feb Pilot Deliverable)*

#### 4A. Spotlight (Executive Summary)
| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **4.1** | **Headline KPI Cards** | Displays overall composite score (e.g., *Transformative Teaching Index*) with term-over-term delta and sparkline, plus *% Positive Responses* (4s and 5s) vs. school average. | Phase 1 | In Demo · Easy |
| **4.2** | **Automated Movers & Highlights** | Surfaces *Largest Gains* and *Largest Dips* since the prior term (e.g., `>= 0.10` change), *Top 3 Strengths*, *Top 3 Growth Areas*, and *Suggested Insights* based on deltas vs. Department/School averages. | Phase 1 | In Demo · Easy |
| **4.3** | **Global Analytics Filters** | Filter any Insights view by Section/Course, Academic Term, and **Straight-5s toggle** (include/exclude responses where a student selected 5 on every question). | Phase 1 | In Demo · Easy |

#### 4B. Snapshots (Individual, Department & Division/School Levels)
| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **4.4** | **Expandable Index & Question Table** | Hierarchical table of sub-indices expanding to individual questions. Includes sortable/draggable columns (`+ Edit columns`), prior-term delta, Dept & School benchmarks, `% at 5` through `% at 1`, response counts, and row-level `Save as insight`. | Phase 1 | In Demo · Easy |
| **4.5** | **Dot Plot / Distribution View** | Shows rating distribution bars for sub-indices and individual student response dots for expanded questions, overlaid with a dashed average line to highlight outliers/low ratings. | Phase 1 | In Demo · Easy |
| **4.6** | **Multi-Term Trend Lines** | Longitudinal line charts tracking indices and questions across terms with response counts (`n`) and toggleable benchmark overlays (`None`, `Department`, `Upper School`, `Both`). | Phase 1 | In Demo · Easy |
| **4.7** | **Growth Quadrant (Impact Matrix)** | Interactive scatter plot mapping current term score (X-axis) against correlation with Growth Outcomes / "Tie to growth" (Y-axis), categorizing items into *Strength*, *Opportunity*, *Already Solid*, etc., paired with a sortable table and `Save view`. | Phase 1 | In Demo · Easy–Medium |

#### 4C. Trends & Comparisons (Leadership Views)
| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **4.8** | **Teacher Trends (Heat Map + Views)** | Color-coded heat map (4 score bands: `< 4.2`, `4.2–4.49`, `4.5–4.69`, `4.7+`) comparing all teachers across sub-indices/questions alongside a Department benchmark column, plus Table, Trend Lines, and Quadrant tabs. | Phase 1 | In Demo · Easy |
| **4.9** | **Course & Section Trends** | Same 4-tab comparison view pivoted by **Courses** (e.g., Statistics vs. Pre-Calculus) with a `Show sections` toggle to drill into individual class sections and teachers. | Phase 1 | In Demo · Easy |
| **4.10** | **Custom Ad-Hoc Comparisons** | Flexible comparison builder allowing leaders to compare arbitrary cohorts, divisions, or custom filter groups side-by-side. | Phase 2 | Medium |

#### 4D. "What Students Said" & Collaboration Tools
| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **4.11** | **Narrative Feedback Organizer** | Groups verbatim open-ended student quotes under customizable **Themes** and **Subheadings** (never rewriting student words). Supports creating/renaming themes, moving quotes, marking "Doesn't fit", and saving quotes/themes as insights. Includes AI-assisted initial clustering. | Phase 1 | In Demo · Medium |
| **4.12** | **Insight Library** | 3-column personal and shared board (**Strengths**, **Growth Areas**, **Questions**) storing bookmarked charts, metrics, and quotes with live tracking, focus-area tags, linked-goal counts, bulk actions, and threaded comments. | Phase 1 | In Demo · Easy |
| **4.13** | **In-Page Highlighter & Context Rail** | Persistent right-hand rail (`This screen`) offering an inline Highlighter (`Hide highlights` toggle), quick access to `Linked goals`, and `Insight library` without leaving the chart. | Phase 1 | In Demo · Easy |
| **4.14** | **Raw Responses Explorer** | Searchable, filterable raw response table (paginated for 10,000+ rows) with `Choose columns`, CSV export, inline `Edit` mode, and `Row history` audit trail. | Phase 1 | In Demo · Easy |
| **4.15** | **Mission & Values / Curriculum Alignment Insights** | Synthesizes teacher feedback against the school's Mission & Values and Teaching Standards to highlight institutional alignment and gaps. | Phase 2 | Medium |
| **4.16** | **Supervisor Action Recommendations & Red-Flag Alerts** | Proactively raises flags (e.g., dipping courses, overdue milestones, misaligned PD) and recommends concrete coaching actions for supervisors. | Phase 2 | Medium |

---

### Module 5: Goal Planning, Template Importer & Supervisor Workflows

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **5.1** | **Goal Template Importer (Doc / Excel / PDF → Form)** | Allows a new school to upload their existing goal template (Google Doc, `.docx`, `.pdf`, or `.xlsx`). An AI parser converts it into a structured form schema (sections, prompts, text fields, single/multi-select, dropdowns, dates, file uploads) and opens a **Visual Preview & Edit Form Builder** for admin review before publishing. | Phase 2 | **New Proposal · Medium (High Value)** |
| **5.2** | **Customizable Goal Form Builder** | Manual form editor allowing admins to create or adjust templates per school/division (e.g., Middle School vs. Upper School), plus built-in options like *SMART Goal Template* and *Use a past goal*. | Phase 2 | Medium |
| **5.3** | **Structured Goal Editor** | Guided editor supporting term selection, pathway/theme choice (e.g., *Differentiated Learning*, *Experiential Learning*, *Scenic Route*), inquiry prompts (with AI opt-out checkbox), one-sentence goal statement, focus-area tags, annual deliverable selector, and auto-save. | Phase 2 | In Demo · Easy–Medium |
| **5.4** | **Live-Linked Insights on Goals** | Attach saved insights from Module 4 directly to a goal with live metric tracking so both teacher and supervisor see the data rationale behind every goal. | Phase 2 | In Demo · Easy |
| **5.5** | **Group Goals & PLC Collaboration** | Tag colleagues as **Growth partners** to co-own shared team or Professional Learning Community (PLC) goals. | Phase 2 | In Demo · Easy–Medium |
| **5.6** | **Milestones, Action Items & Evidence Hub** | Track dated action steps/quarterly milestones and attach centralized progress evidence (student work samples, observation reflections, peer collaboration links/files) plus a school resource library. | Phase 2 | Partial in Demo · Easy–Medium |
| **5.7** | **Supervisor Review Queue, Statuses & Nudges** | Dashboard for supervisors showing all direct reports' goal states (*Not started*, *Draft*, *Submitted*, *Needs revision*, *Approved/Locked*), inline comments, review prompts, and one-click reminder nudges for overdue teachers. | Phase 2 | Medium |
| **5.8** | **Granular Goal Sharing** | Per-goal visibility controls (*Private*, *Supervisor only*, *Specific people / PLCs*, *Everyone can view*) plus a `Shared with you` colleague feed. | Phase 2 | In Demo · Easy |
| **5.9** | **Agentic Suggested Goals** | Automatically proposes draft goal statements and action steps based on a teacher's Spotlight insights, growth areas, and school pathways to lower time-to-first-wow. | Phase 2 | Medium |

---

### Module 6: PD Discovery, Shortlisting & Budget Approval

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **6.1** | **School-Curated & Historical PD Catalog** | Repository of pre-approved PD opportunities and conferences/courses the school's teachers have attended in prior years, searchable by theme, subject, cost, and dates. | Phase 2 | Easy–Medium |
| **6.2** | **Goal-to-PD Matching & Alignment Alerts** | Recommends relevant catalog PD based on a teacher's insights and goal themes, and flags when a requested PD opportunity does not align with the teacher's stated goals. | Phase 2–3 | Medium |
| **6.3** | **PD Request, Budget & Policy Guardrail Workflow** | Teachers submit PD requests (registration cost, travel/lodging, dates/class coverage); leaders approve/deny against the school's \$50K–\$100K PD budget, enforce school policies (e.g., AI usage policies), and handle feedback/overrides. | Phase 2 | Medium |
| **6.4** | **Conference URL Analyzer *(Exploratory)*** | Paste a public conference/course link to auto-extract matching sessions, dates, and estimated costs. *(Requires strict guardrails for login-gated/private sites and PDFs.)* | Phase 3 | Hard / Guardrails Needed |
| **6.5** | **Open-Web PD Recommendation Engine *(Exploratory)*** | Broad, continuously refreshed marketplace/recommendation engine across external US conferences, webinars, and courses. | Phase 3 | Hard |
| **6.6** | **School & Geo-Specific PD Community Discovery** | Discover relevant PD events, PLCs, and educator communities specific to the school's region/geography or peer network. | Phase 3 | Medium–Hard |
| **6.7** | **PD Budgeting & Spend Analysis Dashboard (Leaders)** | Executive spend analytics for school leaders tracking total PD budget utilization, spend by department/theme, cost per teacher, and alignment with school goals. | Phase 2 | Easy–Medium |

---

### Module 7: PD Activity Logging, Reflections & Longitudinal Portfolio

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **7.1** | **PD Activity & Session Notes Logger** | Simple, centralized interface for teachers to log attended conferences, webinars, PLCs, specific sessions, takeaways, reflections, and speaker resources—replacing paper notebooks. | Phase 2 | Easy (High Value) |
| **7.2** | **Longitudinal Teacher Growth Portfolio** | Multi-year profile combining a teacher's historical feedback trends, past goals, completed PD, evidence, and reflections—preserving institutional memory across supervisor/leader turnover. | Phase 2 | Easy–Medium |
| **7.3** | **Internal Expert Discovery** | Helps leaders identify top-performing teachers in specific competencies (e.g., *Experiential Learning*) so colleagues can learn from internal experts. | Phase 2 | Easy |
| **7.4** | **Community Learning Sharing & Spotlights** | Forum/feed to share conference takeaways, resources, and peer shout-outs/kudos (*Spotlights*), plus exportable summaries for end-of-year school PD share-out days. | Phase 2–3 | Easy–Medium |
| **7.5** | **End-of-Year Review & PD ROI Tracking** | Year-end review workflow comparing pre/post survey trends and goal completion to assess whether attended PD improved classroom practice. | Phase 3 | Medium–Hard |

---

### Module 8: Additional Data Sources & Future Integrations

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **8.1** | **Classroom Observation Notes & Rubric Import** | Import each school's 1-page observation rubric (via the same template importer in `5.1`) so supervisors can record classroom observations and scores directly on the platform instead of Google Docs/paper. | Phase 2 | Medium |
| **8.2** | **Formal Teacher Evaluations (Multi-Modal)** | Create and run formal teacher evaluations supporting **Point**, **Scale**, **Rubric**, and **Competency Checklist** formats feeding into the teacher's unified profile. | Phase 2 | Medium |
| **8.3** | **Peer & Supervisor Feedback Forms** | Structured anonymous or attributed 360/peer feedback and annual evaluation inputs feeding into the teacher's unified profile. | Phase 2–3 | Medium |
| **8.4** | **AI Brainstorming & Agentic Data Assistance** | Agentic creation, analysis, and input assistance (goal drafting, action-plan brainstorming, plain-English executive summaries) inspired by Toddle/Flint. | Phase 2–3 | Medium |
| **8.5** | **Google Workspace & Microsoft 365 Deep Integration** | Beyond SSO: connect **Google Drive / OneDrive** (importing docs/evidence) and **Google Meet / Teams** (scheduling & capturing 1:1 coaching/check-in notes). | Phase 2–3 | Medium–Hard |
| **8.6** | **SIS Rostering & Grade Pull + LMS v2 Curriculum Fixes** | Sync rosters & student grades from SIS (e.g., Blackbaud, Veracross, PowerSchool); in LMS v2, recommend course/curriculum adjustments based on teacher feedback. | Phase 3 | Hard |
| **8.7** | **Cross-School Benchmarking** | Anonymized benchmarking showing how a school's scores compare against peer independent schools. | Phase 3 | Hard (Data + Privacy) |

---

### Module 9: Public Marketing Website *(Separate Workstream)*

| ID | Feature | Description | Phase | Status / Feasibility |
| :--- | :--- | :--- | :--- | :--- |
| **9.1** | **Public Product & Marketing Website** | Clean public-facing website for independent school buyers (Head of School, Dean of Academics, Director of Tech) showcasing product value, security/privacy posture, and demo booking. | Phase 1–2 | Easy |

---

## 4. Recommended Phased Delivery Roadmap

1. **Phase 1 — February Pilot Launch (Crystal Springs Hard Deadline):**  
   Modules **1** (Auth/RBAC/Tenancy), **2** (Roster, Custom Index Mapper, Light Branding), **3** (`3.1–3.4` Import Wizard & Surveys), and **4** (Full Insights Suite: Spotlight, Snapshots, Heat Maps, Narrative Feedback, Insight Library, Raw Data).
2. **Phase 2 — Multi-School Scalable Platform (Post-Feb):**  
   Module **5** (Goal Template Importer + Full Goal & Supervisor Workflow), Module **6** (`6.1–6.3` School Catalog & Budget/Policy Workflow), Module **7** (`7.1–7.4` PD Logger, Portfolio, Expert Discovery), Module **8** (`8.1` Observation Rubrics), and Native Survey Distribution (`3.5`).
3. **Phase 3 — Advanced Intelligence & Ecosystem (Future):**  
   URL Conference Analyzer (`6.4`), Open-Web PD Recommendations (`6.5`), LMS Integrations (`8.4`), PD ROI Attribution (`7.5`), and Cross-School Benchmarking (`8.5`).

---

## 5. Stakeholder Verification Checklist (For Sign-Off)

Please review and confirm or mark any adjustments needed before we move to detailed design & technical architecture:

- [ ] **Feb Pilot Scope:** Are Modules 1–4 (Data Import + Insights for 50–100 Crystal Springs teachers) the exact scope committed for February, with Goals (`Module 5`) running in parallel?
- [ ] **Authentication:** Does Crystal Springs use Google Workspace or Microsoft 365 for SSO? Is sign-in code fallback still needed for production?
- [ ] **Minimum Response Threshold:** Should small classes (e.g., `< 5` responses) hide or mask certain breakdowns to protect student anonymity?
- [ ] **Narrative Feedback:** Should AI automatically pre-group open-ended comments into school themes upon CSV import (while keeping quotes 100% verbatim)?
- [ ] **Goal Template Importer (`5.1`):** Does supporting Google Doc / Word / Excel upload → AI parsing → Admin review/edit match how you want to onboard new schools' goal and observation templates?
- [ ] **PD Recommendations (`Module 6`):** Are you aligned with starting Phase 2 using each school's **pre-approved & historical PD catalog** before tackling open-web scraping/recommendations in Phase 3?
- [ ] **Missing Requirements:** Are there any specific compliance rules, report exports (e.g., PDF teacher report cards), or Crystal Springs-specific features not listed above?
