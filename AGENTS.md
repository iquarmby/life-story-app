# Instructions for all coding assistants
Applies across the repository unless a future scoped AGENTS.md is approved. Cline users: explicitly read this file at the start of each task.

## Product and scope
Build Life in Eight Songs, a Flutter client with a Python FastAPI backend, model-independent AI interviewer, original guest audio and a separate radio producer. Phase 1 is a local Windows single-song proof of concept using Flutter Web via localhost. Do not build all eight songs, authentication, mobile packaging, cloud deploy or commercial music catalogue first.

## Work discipline
- Read README, PRODUCT_SPEC, ARCHITECTURE, DEVELOPMENT_PLAN, BACKLOG, PRIVACY_SECURITY and MUSIC_LICENSING; consult relevant prompt/contract files.
- Work on one ticket at a time. State assumptions, touched files, dependencies and test plan first. Ask before irreversible edits, spending money, cloud deployment, provider credentials, exposing personal data, adding unapproved licensing dependencies or relaxing constraints.
- Preserve the user's changes; inspect Git status/diff. Never force reset or delete unknown files. Keep commits small; don't commit unless directed.
- Maintain docs/PROGRESS.md with done/next/blockers, exact commands and test outcomes. Update DECISIONS when an approved decision changes.
- Do not claim a test passed if unrun. Reproduce defects with tests. Provide expected and actual outcomes and platform limitations.
- Use Windows-compatible path handling (pathlib, subprocess argument arrays); don't assume bash for user instructions. Never rely on admin access or global secrets.
- Pin tested dependency versions and record install commands; check current official API docs before implementing new integrations. No secrets in frontend, source, prompts, logs, test fixtures or committed .env.
- Use typed interfaces (Pydantic schemas, Python type hints, Dart models); keep IO, adapters, domain logic and UI separate; validate at trust boundaries.
- Avoid premature infrastructure. SQLite, local files, a single process and bounded jobs are sufficient for POC. Cloud storage, PostgreSQL, queues and vector retrieval are later evolutions.
- Use basic deterministic fake implementations for tests; keep production calls opt-in. All tests use synthetic people and audio. Never read arbitrary guest files or fetch URLs supplied by AI output.
- Use local-only by default; no remote providers until user approved destinations and processing terms. No silent fallback outside permitted destinations. No personal ChatGPT/Codex/Cline auth reuse as app API credentials.
- Guest facts must be grounded, uncertain facts labelled, and guest clips exact excerpts of approved recordings. No cloned voices, invented quotes, synthetic guest answers, or BBC presenter imitation. Users can skip, pause, correct, redact and delete.
- Music: use only authorised supplied assets, or silent/tone test fixtures. No ripping, fetching protected recordings, or generating imitations. Validate license rights for render, stream, download, sharing and territory independently. Fail closed. No actual commercial music until written clearance and authorised delivery mechanism.
- Never publish or share an export automatically. Verify review, privacy and rights flags again at delivery; invalidate derived content on relevant corrections/deletions.

## Definition of done
Ticket acceptance tests pass; no secrets or personal audio committed; error paths and rollback handled; provider/privacy and licensing requirements preserved; docs updated; explain tradeoffs and remaining limitations. Do not advance to the next milestone with a failed exit gate.
