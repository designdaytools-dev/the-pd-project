## What and why
<!-- 1–3 sentences. One feature per PR. -->

## Type
- [ ] feat  - [ ] fix  - [ ] refactor  - [ ] chore  - [ ] docs

## Checklist
- [ ] `scripts/check.sh --build` ends with `RESULT: ALL PASSED`
- [ ] `scripts/diff-guards.sh` is clean, or each hit is explained below
- [ ] Multi-tenant & RBAC verified (`school_id` scoped, `data_scope` enforced, hidden columns stripped server-side, `ai_enabled` gate respected)
- [ ] Self-review complete: no duplicated code, sample/mock data in real routes, debug output, or secrets
- [ ] Tests added/updated for new rules (incl. cross-tenant / unauthorized paths)
- [ ] Docs: `docs/API_Docs.md` and `docs/diagrams/*.excalidraw` updated, or "Docs: no API/architecture change"
- [ ] Under ~500 changed lines (excluding lockfiles, migrations, generated schema), or split explained

## Diff-guard exceptions / notes for reviewer
<!-- Optional -->
