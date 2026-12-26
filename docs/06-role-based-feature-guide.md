# Role-Based Feature Guide — The PD Project

| Field | Details |
| :--- | :--- |
| **Product Name** | The PD Project |
| **Document Purpose** | Complete, granular feature-by-feature breakdown organized by User Role (1:1 mapped to all 44 Feature IDs in `01-feature-specification.md`) |
| **Date** | December 17, 2026 |
| **Related Docs** | [01-feature-specification.md](./01-feature-specification.md) · [02-prd.md](./02-prd.md) · [03-srs-functional-and-nfr.md](./03-srs-functional-and-nfr.md) |

---

## How Roles Work

Permissions follow an upward hierarchy scoped strictly inside a single school tenant (`school_id`):

> **`Teacher`** ⊂ **`Department Chair / Supervisor (HOD)`** ⊂ **`Division Head / School Admin`** ⊂ **`Super Admin`**

- Each higher role inherits the personal workspace features of the roles below it, **except** where explicit privacy boundaries apply (for example, `Student ID` and raw response editing are restricted strictly to **Super Admin**).
- Every table below lists the **exact Feature ID** from [01-feature-specification.md](file:///c:/projects/The-pd-project/docs/01-feature-specification.md), what that role specifically does with it, and their exact **Data Scope / Restrictions**.

---

## 1. Teacher *(Personal Growth Workspace)*

**Access Boundary:** Own classes, own survey analytics, own goals/PD logs, and colleague items explicitly shared with them (or school-wide). **Cannot** see `Student ID`, other teachers' private data, or admin setup screens.

### Phase 1 — February Pilot (Data & Insights)

| ID | Feature | What a Teacher Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **1.1** | **School SSO & Login** | Sign in with Google Workspace / Microsoft 365 SSO or a 15-minute single-use email sign-in code. | Pre-provisioned school email only |
| **1.5** | **Student Privacy Safeguards** | View anonymized student feedback without risking student identification in tiny classes. | `n < 5` masked; no `Student ID` |
| **2.3** | **School White-Label Branding** | Experience the app styled with their school's logo, accent colors, and tagline. | Read-only |
| **2.4** | **Onboarding & Pilot Feedback** | Read `How to use this view` contextual chart guides, `About this question` tips, and submit inline pilot feedback. | Own feedback submissions |
| **4.1** | **Spotlight — Headline KPI Cards** | View personal composite index score (e.g., *Transformative Teaching Index*) with sparkline and % Positive Responses (4s & 5s) vs. school average. | Own classes only |
| **4.2** | **Spotlight — Automated Movers & Highlights** | See personal *Largest Gains*, *Largest Dips* (`>= 0.10`), *Top 3 Strengths*, *Top 3 Growth Areas*, and *Suggested Insights* with one-click `Save as insight`. | Own classes only |
| **4.3** | **Global Analytics Filters** | Filter any personal Insights view by Academic Term, Course/Section, and toggle **Straight-5s included / excluded**. | Own classes only |
| **4.4** | **Snapshot — Expandable Index & Question Table** | Expand sub-indices down to individual questions; drag/reorder & toggle columns (`+ Edit columns`); view prior-term delta, Dept & School benchmarks, `% at 5`–`% at 1`, and save rows as insights. | Own data + aggregate Dept/School benchmarks |
| **4.5** | **Snapshot — Dot Plot / Distribution View** | Inspect rating distribution bars for sub-indices and individual student response dots (1–5) with dashed average line to spot outliers. | Own classes (`n < 5` suppressed) |
| **4.6** | **Snapshot — Multi-Term Trend Lines** | Track personal scores across semesters with response counts (`n`) and toggleable benchmark lines (`None`, `Department`, `Upper School`, `Both`). | Own data + aggregate benchmarks |
| **4.7** | **Snapshot — Growth Quadrant** | Explore interactive scatter plot of personal score (X) vs. tie-to-growth correlation (Y) (*Strength*, *Opportunity*, *Already Solid*), sort the paired table, and click `Save view`. | Own data + school crosshairs |
| **4.11** | **Narrative Feedback Organizer** | Read verbatim open-ended student quotes grouped under Themes & Subheadings (never reworded); move quotes, mark *"Doesn't fit"*, create subheadings, and save quotes/themes as insights. | Own classes (`n < 5` suppressed) |
| **4.12** | **Insight Library (3-Column Board)** | Manage personal & shared cards across **Strengths**, **Growth Areas**, and **Questions**; add focus tags, live tracking links, bulk actions, and threaded comments. | Own library + shared cards |
| **4.13** | **In-Page Highlighter & Context Rail** | Use the right-hand `This screen` rail to highlight elements on any chart (`Hide highlights` toggle) and jump to `Linked goals` or `Insight library`. | Own highlights |
| **4.14** | **Raw Responses Explorer** | Search, filter, choose columns, and export CSV of raw student responses from their own classes. | Own classes only; **no `Student ID`**, **read-only** |

### Phase 2 — Goals, Evidence, PD Catalog & Portfolio

| ID | Feature | What a Teacher Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **2.6** | **School Resource Library** | Browse and attach school-provided guides, rubrics, and reference documents directly inside their goal plans. | Read / attach only |
| **5.3** | **Structured Goal Editor** | Create and auto-save annual goals using the school's published template (or *SMART* / *Past Goal*), pathway picker, inquiry prompts (with AI opt-out), one-sentence goal, focus tags, and annual deliverable. | Own goals |
| **5.4** | **Live-Linked Insights on Goals** | Attach Insight Library cards directly to a goal so live metric tracking stays connected to the goal rationale. | Own & shared insights |
| **5.5** | **Group Goals & PLC Collaboration** | Tag colleagues as **Growth partners** to co-own shared team or PLC goals. | Shared with tagged partners |
| **5.6** | **Milestones, Action Items & Evidence Hub** | Add dated action steps/quarterly milestones and attach progress evidence (student work samples, observation reflections, files/links). | Own / partner goals |
| **5.7** | **Goal Submission & Revision Loop** | Submit draft goals to Department Chair, view inline supervisor comments, revise returned goals, and receive reminder nudges. | Own goals |
| **5.8** | **Granular Goal Sharing** | Set per-goal visibility (`Private`, `Supervisor only`, `Specific people/PLCs`, `Everyone can view`) and view colleagues' goals in `Shared with you`. | Controlled per goal |
| **6.1** | **School-Curated & Historical PD Catalog** | Search pre-approved and historically attended school conferences/courses by theme, subject, cost, and dates. | Read / browse |
| **6.2** | **Goal-to-PD Matching & Alignment Alerts** | View recommended catalog PD aligned to personal goals/insights and see gentle warnings if a selected PD doesn't match stated goals. | Personal recommendations |
| **6.3** | **PD Request Submission** | Submit PD requests with registration fees, travel/lodging costs, and dates/class coverage for supervisor/admin approval. | Own requests |
| **7.1** | **PD Activity & Session Notes Logger** | Log attended conferences, courses, specific sessions, reflections, and speaker files so notes are never lost in paper notebooks. | Own logs |
| **7.2** | **Longitudinal Teacher Growth Portfolio** | View multi-year history of personal feedback trends, past goals, completed PD, evidence, and reflections in one place. | Own multi-year portfolio |
| **7.4** | **Community Sharing, Spotlights & PD Day Export** | Share conference takeaways with colleagues, give/receive peer kudos (*Spotlights*), and export an end-of-year summary for the school's annual PD Day. | School community |
| **8.1** | **Classroom Observation Notes** | View scored and narrative classroom observation feedback once shared by their supervisor. | Own shared observations |

### Phase 3 — Expansion & AI Assistance

| ID | Feature | What a Teacher Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **6.4** | **Conference URL Analyzer *(Exploratory)*** | Paste a public conference URL to auto-extract matching sessions, dates, and estimated costs (with manual fallback). | Public URLs only |
| **6.5** | **Open-Web PD Recommendations *(Exploratory)*** | Discover external US conferences, webinars, and courses matched to personal growth areas. | Personal recommendations |
| **8.2** | **Peer & Supervisor Feedback (360)** | Submit and receive structured anonymous or attributed peer feedback feeding into their unified profile. | Per school policy |
| **8.3** | **AI Brainstorming & Smart Summaries** | Use AI to brainstorm goal statements/action steps and generate plain-English summaries of multi-source feedback. | Zero student PII |

---

## 2. Department Chair / Supervisor (HOD)

**Access Boundary:** Includes **all Teacher features** for their own classes, **plus** department-wide analytics, heat maps, goal review queues, nudges, classroom observations, and department PD approvals for their assigned department(s). **Cannot** see other departments (unless granted), admin setup screens, or `Student ID`.

### Phase 1 — February Pilot (Department Leadership Analytics)

| ID | Feature | What a Department Chair / Supervisor Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **1.4** | **Context Switcher (`Whose Data` / `Department`)** | Switch seamlessly into any individual teacher's Insights view or the Department rollup view. | Assigned department(s) only |
| **4.1–4.7** | **Department Snapshots (Spotlight, Table, Dot Plot, Trends, Quadrant)** | View all 4 Snapshot views aggregated across the entire department vs. school benchmarks, with Term, Course/Section, and Straight-5s filters. | Assigned department(s) |
| **4.8** | **Teacher Trends Heat Map** | Compare every teacher in the department side-by-side across sub-indices/questions in a 4-band color-coded heat map (`< 4.2`, `4.2–4.49`, `4.5–4.69`, `4.7+`) alongside the Department benchmark, plus Table, Trend Lines, and Quadrant tabs. | Assigned department(s) |
| **4.9** | **Course & Section Trends Heat Map** | Compare courses (e.g., Statistics vs. Pre-Calculus) with a `Show sections` toggle to pinpoint section-level or teacher-level dips. | Assigned department(s) |
| **4.11–4.12** | **Department Narrative & Shared Insights** | Review verbatim student comment themes across the department and comment on/collaborate with teachers' Insight Libraries. | Assigned department(s); `n < 5` masked |
| **4.14** | **Department Raw Responses Explorer** | Search, filter, and export CSV of raw responses across their department. | Assigned department(s); **no `Student ID`**, **read-only** |

### Phase 2 — Coaching, Goal Reviews, Observations & PD Approvals

| ID | Feature | What a Department Chair / Supervisor Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **5.7** | **Supervisor Goal Review Queue, Statuses & Nudges** | Track all direct reports' goal states (`Not started`, `Draft`, `Submitted`, `Needs revision`, `Approved/Locked`) in one dashboard, comment inline, approve or return goals, and send one-click reminder nudges (1/24h rate limit). | Assigned direct reports |
| **6.3** | **Department PD Request & Policy Review** | Review direct reports' PD requests for goal alignment, school policy compliance (e.g., AI guidelines), and department budget fit; approve, deny, or request revision. | Assigned direct reports |
| **7.2** | **Direct Reports' Longitudinal Portfolios** | View multi-year feedback, past goals, completed PD, and reflections for assigned teachers (preserving institutional memory during leadership transitions). | Assigned direct reports |
| **7.3** | **Internal Expert Discovery** | Identify top-performing teachers in specific competencies (e.g., *Experiential Learning*) within the department to pair peers for coaching. | Assigned department(s) |
| **8.1** | **Classroom Observation Entry** | Complete digitized school observation rubrics during classroom visits and share scored/narrative feedback with the teacher. | Assigned direct reports |

### Phase 3 — Expansion

| ID | Feature | What a Department Chair / Supervisor Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **4.10** | **Custom Ad-Hoc Comparisons** | Build custom side-by-side cohort or course comparisons within their department. | Assigned department(s) |
| **7.5** | **Department End-of-Year Review & PD ROI** | Compare pre/post survey trends and goal completion across the department to evaluate PD impact. | Assigned department(s) |
| **8.2–8.3** | **Peer/Supervisor 360 & AI Executive Summaries** | Submit supervisor evaluations and generate plain-English coaching summaries of a teacher's multi-source data. | Assigned direct reports |

---

## 3. Division Head / School Admin

**Access Boundary:** Includes **all Department Chair / Supervisor features across every department and division in the school**, **plus** school setup, CSV survey imports, custom index mapping, template importing, native survey administration, and school-wide PD budget/catalog governance. **Cannot** see `Student ID` (unless elevated to Super Admin).

### Phase 1 — February Pilot (School Analytics, Imports & Configuration)

| ID | Feature | What a Division Head / School Admin Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **1.4** | **School-Wide Context Switcher** | Switch into any teacher, any department, or the full Division/School rollup view. | Entire school tenant |
| **2.1** | **Org Structure & Roster Management** | Configure academic terms/semesters, divisions (Lower/Middle/Upper), departments, courses, sections, and Teacher ↔ Supervisor reporting lines (including bulk CSV roster import). | Entire school tenant |
| **2.2** | **Custom Index & Sub-Index Builder** | Map the school's survey questions into custom composite Indices and Sub-Indices (e.g., *Transformative Teaching Index* + 9 sub-indices) without engineering changes. | Entire school tenant |
| **2.3** | **School White-Label Branding** | Upload school logo, set primary accent color, tagline, and login banner image. | Entire school tenant |
| **3.1** | **3-Step CSV / Excel Import Wizard** | Upload Google Forms / Excel exports (up to 10,000+ rows), map columns, review validation warnings, and commit atomically. | Entire school tenant |
| **3.2** | **Import History & Atomic Undo** | Inspect chronological import batches and undo the most recent import of a survey (with linked-insight warnings). | Entire school tenant |
| **3.3** | **Survey Template Manager** | Create, edit, and duplicate surveys (Likert + open-ended questions), manage `Open`/`Closed` status, and view response counts per term. | Entire school tenant |
| **3.4** | **Branded Student Form Preview** | Preview the live branded student survey form before opening a term's survey. | Entire school tenant |
| **4.1–4.9** | **Division / School-Wide Snapshots & Heat Maps** | View whole-school and division-level Spotlight, Tables, Dot Plots, Trend Lines, Growth Quadrants, and Teacher/Course Heat Maps across all departments. | Entire school tenant |
| **4.11** | **Narrative Theme Governance** | Define, rename, and govern school-wide default Narrative Feedback Themes & Subheadings. | Entire school tenant |
| **4.14** | **School-Wide Raw Responses Explorer** | Search, filter, and export CSV across the entire school. | Entire school; **no `Student ID`** |

### Phase 2 — Templates, Native Surveys, Resource Library & PD Governance

| ID | Feature | What a Division Head / School Admin Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **2.6** | **School Resource Library Management** | Upload and organize shared school guides, rubrics, and templates available inside teachers' goal editors. | Entire school tenant |
| **3.5** | **Native Anonymous Survey Links & Completion Tracking** | Generate unique anonymous per-class survey links and monitor real-time student completion rates across all classes. | Entire school tenant |
| **5.1** | **Goal & Observation Template Importer** | Upload existing school templates (Google Doc, `.docx`, `.pdf`, `.xlsx`) → AI parses into JSON → review, edit, and publish in the **Visual Preview & Edit Form Builder**. | Entire school tenant |
| **5.2** | **Customizable Goal Form Builder** | Manually create or edit division-specific goal templates (Middle vs. Upper School) and enable *SMART* / *Past Goal* options. | Entire school tenant |
| **6.1 & 6.3** | **School PD Catalog, Budget Rollup & Policy Guardrails** | Curate pre-approved/historical PD catalogs, manage the school's \$50K–\$100K PD budget & per-teacher caps, set school AI/PD policies, and approve/override PD requests. | Entire school tenant |
| **7.3** | **School-Wide Internal Expert Discovery** | Spot top-performing educators across all departments to lead internal workshops and peer mentoring. | Entire school tenant |

### Phase 3 — Strategic Expansion

| ID | Feature | What a Division Head / School Admin Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **4.10** | **Custom Cross-Division Comparisons** | Compare arbitrary divisions, cohorts, or custom filter slices side-by-side. | Entire school tenant |
| **7.5** | **Multi-Year Strategic Planning & PD ROI** | Analyze multi-year whole-school growth trends for 3–5 year strategic planning and PD ROI review. | Entire school tenant |
| **8.5** | **Cross-School Benchmarking** | Compare anonymized school scores against peer US independent schools. | Anonymized peer benchmarks |

---

## 4. Super Admin *(Platform / Full-Tenant Security & Ops)*

**Access Boundary:** Full control across the tenant (and multi-tenant platform ops), including **exclusive access** to `Student ID`, raw response editing, immutable security audit logs, tenant provisioning, and FERPA offboarding.

### Phase 1 — February Pilot (Multi-Tenancy, Security & Auditing)

| ID | Feature | What a Super Admin Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **1.1–1.2** | **Multi-Tenant School Provisioning & SSO Setup** | Create new school tenants, enforce `school_id` isolation, and configure Google Workspace / Microsoft Entra ID SSO domains & magic-code policies. | Platform / Multi-tenant |
| **1.3** | **Full Role & Access Management** | Assign/revoke all roles (`Teacher`, `Dept Chair`, `Admin`, `Superadmin`) and soft-deactivate departed staff without losing historical survey data. | Full tenant |
| **1.5** | **Privacy Threshold & Anonymity Configuration** | Configure `min_responses_to_display` (default `5`), heat map score bands, and inspect small-class (`n < 5`) slices for troubleshooting. | Full tenant (audited) |
| **1.6** | **Session Revocation, Audit Logs & FERPA Offboarding** | Instantly revoke active user sessions, inspect immutable security audit logs (role changes, imports/undos, `Student ID` accesses), and execute full tenant data export or contract-end hard deletion. | Platform / Full tenant |
| **2.5** | **Demo / Sandbox Reset Mode** | Trigger one-click `Reset demo data` and manage showcase modes (`Practice`, `Showcase`, `Branded showcase`) for sales demos and school onboarding. | Demo / Sandbox tenants |
| **4.14** | **Exclusive `Student ID` Access, Raw Editing & `Row History`** | View and export the `student_external_id` column, enable inline `Edit` mode on raw survey responses, and inspect immutable `Row history` audit trails. | **Exclusive to Super Admin** |

### Phase 2–3 — Platform Operations & Integrations

| ID | Feature | What a Super Admin Can Do | Scope & Restrictions |
| :--- | :--- | :--- | :--- |
| **2.4** | **Cross-School Pilot Feedback Triage** | Review all inline *"Tell us how this is working"* pilot feedback submissions across onboarded schools. | Multi-tenant |
| **3.1 / 5.1** | **Background Job Queue & DLQ Monitoring** | Monitor async jobs (large CSV imports, AI narrative clustering, template parsing) and retry failed Dead-Letter Queue jobs. | Platform ops |
| **8.4** | **LMS / SIS Integration Configuration *(Phase 3)*** | Configure API credentials and sync schedules for Toddle, Canvas, Blackbaud, or PowerSchool connectors. | Platform / Tenant |

---

## 5. Complete Master Feature-by-Role Matrix (All 44 Features)

| ID | Feature | Phase | Teacher | Dept Chair / Supervisor | Division Head / Admin | Super Admin |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **1.1** | School SSO & Magic Code Login | P1 | Use | Use | Use | Configure + Use |
| **1.2** | Multi-Tenant Isolation & Provisioning | P1 | Scoped | Scoped | Scoped | **Provision / Manage** |
| **1.3** | Role-Based Access Control (RBAC) | P1 | Enforced | Enforced | Manage Non-Super | **Full Control** |
| **1.4** | Context Switcher (`Whose Data` / `Dept`) | P1 | No | Own Dept | All School | All School |
| **1.5** | Student Privacy & `n < 5` Anonymity | P1 | Protected | Protected | Protected | Configure + Override |
| **1.6** | Session Revocation, Audit Logs & Offboarding | P1 | Own Logout | Own Logout | Limited | **Full Control** |
| **2.1** | Org Structure & Roster Management | P1 | No | View Dept | **Full CRUD / CSV** | **Full CRUD / CSV** |
| **2.2** | Custom Index & Sub-Index Builder | P1 | View | View | **Configure** | **Configure** |
| **2.3** | School White-Label Branding | P1 | View | View | **Configure** | **Configure** |
| **2.4** | Onboarding Guides & Pilot Feedback | P1 | Submit | Submit | Submit | Triage All |
| **2.5** | Demo / Sandbox Reset Mode | P1 | No | No | No | **Full Control** |
| **2.6** | School Resource Library | P2 | Attach | Attach | **Manage** | **Manage** |
| **3.1** | 3-Step CSV / Excel Import Wizard | P1 | No | No | **Import** | **Import** |
| **3.2** | Import History & Atomic Undo | P1 | No | No | **Undo Newest** | **Undo Newest** |
| **3.3** | Survey Template Manager | P1 | No | No | **Create / Edit** | **Create / Edit** |
| **3.4** | Branded Student Form Preview | P1 | No | No | **Preview** | **Preview** |
| **3.5** | Native Anonymous Survey Links & Tracking | P2 | No | View Dept | **Manage / Track** | **Manage / Track** |
| **4.1** | Spotlight — Headline KPI Cards | P1 | Own | Own + Dept | All School | All School |
| **4.2** | Spotlight — Automated Movers & Highlights | P1 | Own | Own + Dept | All School | All School |
| **4.3** | Global Filters & Straight-5s Toggle | P1 | Own | Own + Dept | All School | All School |
| **4.4** | Snapshot — Expandable Index/Question Table | P1 | Own + Benchmarks | Own + Dept | All School | All School |
| **4.5** | Snapshot — Dot Plot / Distribution View | P1 | Own (`n>=5`) | Own + Dept | All School | All School |
| **4.6** | Snapshot — Multi-Term Trend Lines | P1 | Own + Benchmarks | Own + Dept | All School | All School |
| **4.7** | Snapshot — Growth Quadrant & `Save View` | P1 | Own | Own + Dept | All School | All School |
| **4.8** | Teacher Trends Heat Map | P1 | No | Own Dept | All School | All School |
| **4.9** | Course & Section Trends Heat Map | P1 | No | Own Dept | All School | All School |
| **4.10** | Custom Ad-Hoc Comparisons | P2 | No | Own Dept | All School | All School |
| **4.11** | Narrative Feedback Organizer (Verbatim) | P1 | Own (`n>=5`) | Own + Dept | Govern Themes + All | All School |
| **4.12** | Insight Library (3-Column Board) | P1 | Own + Shared | Own + Dept | All School | All School |
| **4.13** | In-Page Highlighter & Context Rail | P1 | Own | Own + Dept | All School | All School |
| **4.14** | Raw Responses Explorer & CSV Export | P1 | Own (No ID) | Dept (No ID) | School (No ID) | **All + Student ID + Edit + Audit** |
| **5.1** | Goal & Observation Template Importer | P2 | No | No | **Import & Publish** | **Import & Publish** |
| **5.2** | Customizable Goal Form Builder | P2 | No | No | **Build / Edit** | **Build / Edit** |
| **5.3** | Structured Goal Editor | P2 | Own | Own | Own | All |
| **5.4** | Live-Linked Insights on Goals | P2 | Own / Shared | View Reports | View All | View All |
| **5.5** | Group Goals & PLC Collaboration | P2 | Own / Partner | View Reports | View All | View All |
| **5.6** | Milestones, Action Items & Evidence Hub | P2 | Own / Partner | View Reports | View All | View All |
| **5.7** | Supervisor Review Queue, Statuses & Nudges | P2 | Submit / Revise | **Review & Nudge** | **Review & Nudge** | **Full Oversight** |
| **5.8** | Granular Goal Sharing (`Shared with you`) | P2 | Configure Own | View Shared | View All | View All |
| **6.1** | School-Curated & Historical PD Catalog | P2 | Browse | Browse / Suggest | **Curate / Manage** | **Curate / Manage** |
| **6.2** | Goal-to-PD Matching & Alignment Alerts | P2–P3 | View Own | View Reports | View All | View All |
| **6.3** | PD Requests, Budget & Policy Approvals | P2 | Submit | **Dept Approve** | **School Budget / Policy** | **Full Control** |
| **6.4** | Conference URL Analyzer *(Exploratory)* | P3 | Use | Use | Use | Monitor |
| **6.5** | Open-Web PD Recommendations *(Exploratory)* | P3 | View Own | View Dept | View School | Monitor |
| **7.1** | PD Activity & Session Notes Logger | P2 | Own | Own + View Dept | All School | All School |
| **7.2** | Longitudinal Teacher Growth Portfolio | P2 | Own | Assigned Reports | All School | All School |
| **7.3** | Internal Expert Discovery | P2 | No | Own Dept | All School | All School |
| **7.4** | Community Sharing, Spotlights & PD Day Export | P2–P3 | Participate / Export | Participate | Moderate / Export | Moderate |
| **7.5** | End-of-Year Review & PD ROI Tracking | P3 | Own Summary | Dept ROI | School Strategic ROI | All |
| **8.1** | Classroom Observation Rubrics & Entry | P2 | View Shared | **Record & Share** | **Import + Record** | **Full Control** |
| **8.2** | Peer & Supervisor Feedback (360) | P2–P3 | Give / Receive | Give / Review | Configure | Configure |
| **8.3** | AI Brainstorming & Smart Summaries | P2–P3 | Own | Reports | School | Guardrails |
| **8.4** | LMS / Gradebook Integrations | P3 | View Own | View Dept | Request | **Configure** |
| **8.5** | Cross-School Benchmarking | P3 | No | No | View | Configure |
