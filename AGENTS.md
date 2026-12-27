# The PD Project — Agent Rules

These rules are permanent project guidelines and must be followed on every task. This file is always loaded, so it stays short; detail lives in the files it points to.

## 1. Workflow (every task)
1. `/start-task` → branch from `origin/main`, plan, **wait for approval**.
2. Implement, lowest layer first (apply `ponytail` minimalism — smallest complete change, zero bloat).
3. `/run-checks` → must end with `RESULT: ALL PASSED`.
4. `/ship-pr` → self-review, docs sync, commit, push branch, open PR.
5. CI red? `/fix-ci`.

Hard rules:
- **GitHub Account Guard:** Before any `git push` or `gh` command, verify the active `gh` account is `designdaytools-dev` (`gh auth status`) and repo-local `user.email` is `designdaytools@gmail.com`. If another account is active, run `gh auth switch -u designdaytools-dev` first. Never push or open PRs from a personal account.
- Never commit or push to `main`. Never `--no-verify`. Never force-push without asking.
- One feature per branch and PR. Split anything over ~500 changed lines.
- A task is **not done** until `scripts/check.sh` ends with `RESULT: ALL PASSED` and you quote that line.
- Never silence a check (`noqa`, `eslint-disable`, `@ts-ignore`, `any`, skipped tests) without the user's OK.

## 2. Area rules (read before editing that area)
- `frontend/**` → `.agents/rules/frontend.md` (shadcn/ui only, design tokens only, 5-layer structure, React patterns, WCAG)
- `backend/**` → `.agents/rules/backend.md` (Django Ninja layering, `school_id` tenant isolation, RBAC & column stripping, AI gate, Celery, ruff)
- Architecture & folder structure → skill `pd-project-code-standards` (`api/` → `model/` → `hooks/` → `containers/` → `components/`; presentational components take props and never fetch).
- Avoiding over-engineering & mapping multi-file scope → skill `ponytail`.

## 3. Token economy
- Search (grep / code search) before opening files. Open only files you will change and their direct imports; read large files by line range.
- Do not re-read a file you just wrote. Do not paste whole files or long logs into replies.
- Use `scripts/check.sh` (compact output) instead of raw tool commands; `grep` `.check-logs/<step>.log` for detail.
- Load skill `references/` files only when the summary is not enough.
- Replies: what changed, what passed, what is left. No restating the plan.
- One task per conversation. Start a new conversation for the next task.

## 4. Documentation Sync (Strict — Applies to Every Task)
Before a task is considered done, check whether it affects the docs below and update them **in the same change**. Do not wait to be asked.

- **`docs/API_Docs.md`**: update when any API surface or flow changes:
  - New, removed, or renamed endpoints; changed method, path, auth/CSRF/RBAC requirements, request/response shapes, status codes, or error cases.
  - Changes to caching (Valkey keys/TTL), file storage, sessions, feature flags, or env vars needed to run the flow.
- **`docs/ENGINEERING_LOG.md`**: append every PR to the Build Timeline, record any new architecture/product decision (ADR), and log any non-trivial error encountered with its root cause and fix.
- **`docs/diagrams/system-architecture.excalidraw`** / **`docs/diagrams/database-erd.excalidraw`**: update when architecture, services, or database tables change.
- **Skip only when** the change truly doesn't touch either (e.g. pure styling, copy tweaks, refactors with no contract or flow change). When skipping, state briefly: `"Docs: no API/architecture change"`.
- In the final summary of every task, state which doc files were updated.
