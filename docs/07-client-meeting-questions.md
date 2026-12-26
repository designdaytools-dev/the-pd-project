# Discovery Follow-Up Questions — Meeting with Namman

**Date:** December 22, 2026  
**Goal:** Lock down data formats, **cybersecurity/privacy compliance**, tech/AI guardrails, billing/org structure, whiteboard scope items, and exact February pilot boundaries before development begins.

---

## 1. Data Formats, Sample Data & Calculations *(Highest Priority)*
1. **Sample Data Now:** Can you share Crystal Springs' anonymized (or dummy-masked) **Term 1 & Term 2 CSV/Excel files** this week so we don't wait until Jan 15 to validate exact columns and index math?
2. **Exact Index Formulas:** Are all sub-indices simple arithmetic averages of their mapped questions, or do any questions have different weights? Should blank/N/A answers be ignored in averages?
3. **Onboarding Data Formats for Future Schools:** When new schools join, what formats will they bring for surveys, goals, and observations?
   - *Phase 1:* CSV / Excel exports (Google Forms / Microsoft Forms) only?
   - *Phase 2:* Word / Google Docs / digital PDFs for Goal & Observation templates?
   - *Clarify:* Do we actually need **scanned paper PDFs (OCR)** in Phase 2, or can we require digital docs/Excel first?
4. **Varying Rating Scales:** Will all schools use a `1–5` Likert scale, or could other schools use `1–4` or `1–7`? (Affects how we store scales and heat map color bands.)

---

## 2. Tech Stack & Hosting Confirmation
5. **Backend Stack Sign-Off:** Are you aligned with **Next.js (Frontend) + Django / Django Ninja (Backend) + PostgreSQL + Valkey + Celery**? *(Gives us Python's native Excel/PDF/data-analysis stack + built-in Django Admin for Super Admin & subscriptions.)*
6. **US Data Residency & Cloud Preference:** Do US independent schools require data to be hosted strictly in **US regions** (e.g., AWS `us-east-1` / `us-west-2`), and do you have any existing cloud accounts or preferences?

---

## 3. AI / LLM Policy & Guardrails
7. **External LLM API vs. No-LLM / Local ML:** Are we allowed to send anonymized (zero-PII) open-ended student comments and goal templates to external LLM APIs (Gemini / OpenAI), or do school privacy policies forbid external LLMs?
   - *Note to share:* Our core analytics, alerts, and predictions can run **100% locally in Python (`pandas` + `scikit-learn`) with zero LLM**, and LLM features can be an **opt-in toggle per school**.
8. **AI Cost & Ownership:** If we use external LLM APIs, is that bundled into our SaaS pricing (paid via our API key), or limited to higher-tier plans?

---

## 4. Admin Panel & Multi-School Hierarchy
9. **Super Admin vs. School Admin Split:** Confirm what **you/our internal team** will manage in the **Super Admin Panel** (creating school tenants, managing subscriptions, viewing `Student ID`, editing raw rows) vs. what **School Admins** should self-serve (rosters, CSV imports, custom indices, branding).
10. **Multi-School / Multi-Campus Organizations:** Do we need to support a **parent organization** that owns multiple schools/campuses (e.g., a network of sister schools or separate Lower/Middle/Upper campuses under one billing account)?

---

## 5. Pricing, Billing & Subscriptions
11. **Billing Model:** How will schools pay?
    - Annual upfront invoice / Purchase Order / ACH (very common for US private schools)?
    - Monthly/annual self-serve credit card subscription (Stripe)?
    - Pricing unit: Flat annual fee per school, tiered by school size, or per-teacher seat?
12. **When Is Billing Needed?** Do we need automated Stripe billing in Phase 1 (Feb), or is manual invoicing + a simple subscription/status toggle in Django Admin enough until Phase 2?

---

## 6. Cybersecurity, Privacy Compliance & Accessibility *(Must-Have #5)*
13. **Compliance & Certifications Required by Schools:** What formal compliance documents do independent school Directors of Technology ask for during procurement?
    - **FERPA** & Student Data Privacy Agreements (**SDPA / NDPA**)?
    - **California Privacy Laws (SOPIPA / CCPA)** — especially since Crystal Springs is in California?
    - **SOC 2 Type I / Type II** — is SOC 2 required immediately for pilot schools, or only as we scale past 10–20 schools?
14. **Security Questionnaire & VAPT:** Do pilot schools (or Crystal Springs specifically) require a completed **HECVAT / vendor security questionnaire** or third-party **Penetration Testing (VAPT)** before go-live?
15. **Authentication & Access Controls:**
    - Does Crystal Springs use **Google Workspace** or **Microsoft 365** for SSO? Is SSO mandatory for February, or is email magic-link/code acceptable for pilot launch?
    - Is **MFA (Multi-Factor Authentication)** required for Admin / Super Admin accounts (or delegated via Google/Microsoft SSO)?
16. **Student Anonymity & PII Boundaries:**
    - What minimum response count (e.g., `n < 5` students) should hide dot plots and raw quotes in small classes?
    - Should `Student ID` even be stored in the database for normal schools, or strictly hashed/stripped at import unless a school explicitly requests Super Admin audit tracking?
17. **Data Residency, Retention & Offboarding:**
    - Must all data and backups remain strictly in **US cloud regions**?
    - What is the required data retention window and contract-end deletion SLA (e.g., hard-delete within 30 days of termination)?
18. **WCAG Accessibility:** You noted *"Accessibility maybe?"* on the whiteboard — should we target **WCAG 2.1 Level AA** from Day 1 (colorblind-safe heat maps, keyboard navigation, screen-reader labels), which also helps with age 20–70 usability?

---

## 7. New Whiteboard Scope & Ecosystem Questions
19. **Agentic UX ("Low Time-to-First-Wow"):** Which 1–2 workflows matter most to feel *agentic* first (e.g., auto-mapping CSV columns + auto-grouping student quotes in Phase 1, or auto-suggesting draft goals in Phase 2)?
20. **Mission, Values & Standards Docs:** What format do schools keep their Mission & Values / Teaching Standards in (PDF/Doc), and how do you envision "alignment insights" working in practice?
21. **Formal Teacher Evaluations:** For Phase 2 Teacher Evals (*Point, Scale, Rubric, Competency Checklist*), is this separate from Classroom Observation Notes, or part of the same customizable rubric engine?
22. **Google Drive / Meet & SIS Integrations:**
    - Which **SIS** does Crystal Springs (and your target schools) use most — **Blackbaud**, **Veracross**, **PowerSchool**, or **FACTS**?
    - For **Google Drive / Meet** (note: Google requires strict OAuth App Verification + CASA security audit for restricted Drive/Meet scopes, which takes weeks and costs money) — should Drive/Meet wait for Phase 2–3 while Phase 1 uses SSO + file upload?
23. **Public Marketing Website:** Is the public **Website** (#4 on the whiteboard) in our engineering/design scope right now, or a separate quick Webflow/Framer track?

---

## 8. Exact February Pilot Scope & Immediate Assets
24. **February Hard-Deadline Scope:**
    - Confirm **Phase 1 = Data Import + Insights only** (no Goals, Evals, or SIS sync required in Feb).
    - Does Crystal Springs need **PDF export** of teacher Insight reports in February, or is web dashboard + CSV export sufficient?
    - Who will upload the Jan 16 Term 3 CSV — Crystal Springs' admin directly, or our team?
25. **Design & Competitor Assets:** Can you share Crystal Springs' **design guide/logo/colors** and the **Folio / Richard Anderson walkthrough videos** so our designers can start immediately?
