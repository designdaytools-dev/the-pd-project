---
name: ship-pr
description: Finish a task in The PD Project and open a pull request. Runs full checks including the production build, scans the diff for common mistakes, self-reviews, syncs docs, commits, pushes the branch, and opens a PR against main. Use when the user says ship, commit, push, open a PR, or the task is complete.
---

# /ship-pr

Never push to `main`, never use `--no-verify`, never force-push without asking.

0. **GitHub account check.** Verify `gh auth status` shows `designdaytools-dev` as `Active account: true` and `git config user.email` is `designdaytools@gmail.com`. If not, run `gh auth switch -u designdaytools-dev` before pushing or creating a PR.
1. **Branch check.** `git branch --show-current` must not be `main`. If it is, stop and run `/start-task` steps 3–4 first.
2. **Full checks.** `scripts/check.sh --build` must end with `RESULT: ALL PASSED` (fix with `/run-checks` if not).
3. **Diff guards.** Run `scripts/diff-guards.sh`. Fix every hit, or explain in the PR body why it is intended.
4. **Self-review.** `git diff origin/main...HEAD --stat`, then read the diff file by file and fix:
   - duplicated functions/blocks, dead code, leftover sample/mock data, `TODO`s, debug output, secrets/env values
   - missing `school_id` tenant scoping, missing `data_scope`/column-stripping checks, or unguarded LLM calls
   - If more than ~800 lines changed (excluding lockfiles, migrations, generated `schema.d.ts`), tell the user and suggest splitting before continuing.
5. **Migrations.** If this branch added multiple migrations for the same new, unreleased app, squash them into one. Ensure all live-table migrations are additive-only.
6. **Docs sync** (`AGENTS.md` rule): update `docs/API_Docs.md` for API changes and `docs/diagrams/*.excalidraw` for architecture/schema changes, or note `"Docs: no API/architecture change"`.
7. **Commit.** Check `git status`; stage only files for this task (never `.env`, `.check-logs/`). Conventional commit: `type(scope): summary` (e.g., `feat(datasets): add reusable CSV definition import`).
8. **Push.** `git push -u origin HEAD` (the pre-push hook re-runs checks).
9. **Open PR.** `gh pr create --base main --title "<commit summary>" --body "<filled .github/pull_request_template.md>"`. If `gh` is unavailable, print the GitHub compare URL instead.
10. **Report** the PR URL and a 2-line summary. Do not merge: it needs a review and green CI.
