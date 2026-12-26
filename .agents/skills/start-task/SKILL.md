---
name: start-task
description: Begin any feature, bug fix, or refactor in The PD Project. Creates a fresh branch from origin/main, checks the task is one feature, finds existing code to reuse, and writes a short plan for approval before any code is written. Use at the start of every coding task, or when asked to build, add, implement, or fix something.
---

# /start-task

Do these steps in order. Keep messages short.

1. **One-time hook & account check** (safe to repeat): `git config core.hooksPath .githooks`, verify `git config user.email` is `designdaytools@gmail.com`, and verify `gh auth status` has `designdaytools-dev` active (`gh auth switch -u designdaytools-dev` if not).
2. **Clean tree.** Run `git status --porcelain`. If anything is listed, stop and ask the user what to do with it.
3. **Branch from latest main.**
   `git fetch origin && git switch -c <type>/<short-slug> origin/main`
   `<type>` is one of `feat`, `fix`, `chore`, `refactor`, `docs`. Never work on `main`.
4. **Scope check.** One feature per branch. If the request covers several features, or will likely change more than ~500 lines (excluding lockfiles, migrations, generated `schema.d.ts`), propose a split into separate tasks and continue with the first one only.
5. **Find what exists.** Apply `ponytail` minimalism: search before reading, reuse existing helpers (`frontend/src/lib/api/client.ts`, `frontend/src/components/ui/`, `backend/common/errors.py`, `backend/common/permissions.py`).
6. **Plan** in at most 15 lines:
   - Files to add/change, ordered lowest layer first (backend: models → selectors/services → permissions → api → tests; frontend: api → model → hooks → containers → components → page).
   - Security/RBAC checks (`school_id`, `data_scope`, column stripping, `ai_enabled` gate if relevant).
   - Tests to add.
   - Docs to update (`docs/API_Docs.md`, `docs/diagrams/*.excalidraw`) or "none".
   - Risks or open questions.
7. **Stop and wait for approval.** Write no code until the user approves the plan.

After approval: implement, then use `/run-checks`, then `/ship-pr`.
