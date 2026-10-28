# Constraints

_Claude: never change anything listed here. If a task needs it, stop and ask. Only the user edits this file._

> **DRAFT, proposed by claude-opus-5-5 on 2026-10-28. Not in force until you confirm or edit it.**
> Until then, Claude treats these as cautions and asks before crossing any of them.

## Never touch
- `backend/.env`, any real API keys or secrets (never commit them)
- `backend/alembic/versions/0001_initial_schema.py` and any other migration already merged to `main` (add new migrations instead)
- Repo settings: visibility, collaborators, branch protection, and the `main` branch directly (work goes through PRs)
- Aditya's Review-1 PPT and anything outside this repo

## Never change without asking
- Public API contract: field names and enum values the web and mobile apps rely on
- Design tokens in `flow/src/styles/global.css` section 1 and the liquid-glass look
- Auth and payment logic once Phase 3 is merged (signature checks, amount calculation)
- Dependencies: adding big new ones (UI frameworks, state libraries) or upgrading majors
- Merging PRs (opening them is pre-approved)

## Always
- Keep `pytest` passing; add tests with every backend change
- Compute money on the server, in paise
- Every web button does something real; no fake numbers in the UI
