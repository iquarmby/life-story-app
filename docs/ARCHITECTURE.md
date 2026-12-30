# Technical architecture

## Decision summary
Flutter/Dart UI for mobile and web (Chrome on Windows POC), Python FastAPI domain backend, SQLite + filesystem for POC. Server-side providers for language model (LLM), transcription (STT), voice (TTS) and music rights/catalogue. Use FFmpeg/ffprobe for deterministic media assembly. Later replace local persistence adapters with PostgreSQL/object storage and durable queue without changing core contracts. Keep a modular monolith, not microservices.

```mermaid
flowchart TD
  UI[Flutter client: recording, review, player] --> API[FastAPI: validation and session API]
  API --> IC[Interview controller: state and memory]
  IC --> LR[Provider router and policy]
  LR --> LLM[LLM adapter: mock / local / approved API]
  API --> STT[STT adapter]
  IC --> TTS[TTS adapter]
  API --> DB[(SQLite + original audio files)]
  IC --> DB
  API --> PROD[Programme producer: timeline proposals]
  PROD --> LR
  PROD --> REVIEW[Review revision and rights checks]
  REVIEW --> RENDER[FFmpeg renderer]
  RENDER --> DB
  DB --> API
```

## Proposed repository layout (create during P0; no runtime files yet)
```
app/                      Flutter Web, mobile later
  lib/
    features/{setup,interview,review,player}/
    services/{api,audio_recorder,audio_player}/
    models/
backend/
  pyproject.toml
  app/
    main.py
    api/                   routes, request models, errors
    domain/                entities, state, validation
    interview/             controller, prompt builder, memory
    providers/             contracts, mocks, local and cloud adapters
    audio/                 ingest, probe, timestamps, render, QC
    music/                 rights service, catalogue port
    persistence/           database, repositories, assets
    production/            producer, EDL, review, jobs
    config.py
  tests/{unit,integration,fixtures}/
docs/
data/                      ignored; local runtime only
```
No need for Docker or Supabase accounts for POC. For deploy, use environment configuration, auth, per-user ownership, TLS, object storage and isolated workers. Keep credentials backend-only.

## Data model (logical)
All IDs random UUIDs, all timestamps UTC ISO 8601, audio positions integer milliseconds measured in original source timeline; never derive positions from corrected words without re-alignment. Use FK constraints, migrations and transactions.
| Entity | Key fields |
|---|---|
| Project | id, owner_id (local pseudo-owner now), display_name, state, revision, consent_id, created_at |
| Consent | version, recording_allowed, external_provider_allowlist, collected_at, withdrawn_at |
| Song | id, project_id, order, title, artist, version, story_seed, optional licensed_asset_id |
| Session | id, project_id, state, active_song_id, turn_index, revision, current_presenter_question |
| Turn | id, session_id, song_id, role, text, original_asset_id, STT_result_id, order, visibility, created_at |
| Transcript | id, asset_id, raw_text, corrected_text, timestamped_segments, language, provider, revision |
| Claim | id, project_id, fact_text, evidence_turn_ids, optional source_ranges, status (stated/uncertain/corrected), supersedes_id |
| Asset | id, project_id, kind, opaque storage key, mime, duration_ms, checksum, created_at, status |
| RightsGrant | id, asset_id, territory, usage flags, validity window, scope, proof reference, status |
| Programme | id, project_id, revision, state, EDL JSON, source_revision, approval_hash, output_asset_id |
| Job | id, project_id, type, state, attempts, progress, safe_error_code, idempotency_key, timestamps |

States: project DRAFT/INTERVIEW/REVIEW/READY/ARCHIVED; deletion is a gated workflow, not merely state. Session READY/QUESTION_READY/RECORDING/PROCESSING/REVIEW_ANSWER/PAUSED/COMPLETE/ERROR. Job QUEUED/RUNNING/SUCCEEDED/FAILED/CANCELLED. Programme DRAFT/APPROVED/RENDERING/READY/STALE/FAILED. Only legal transitions; project revision increment on relevant content/privacy/rights changes. Model output never directly changes project state.

## API contracts (proposed /v1)
Use OpenAPI generated from Pydantic. JSON error shape: {code, message, retryable, request_id}; no media content/path leakage. Upload multipart; configured size/duration MIME checks with ffprobe; never accept path/URL from client as source. POC loopback only, origin allowlist, random per-run capability token; reject requests with invalid origin/token, even on localhost. Mutations and upload use Idempotency-Key; return previous result on replay, reject conflicting payloads. Client handles HTTP 409 revisions, 413/415 bad media, 429 budgets and 503 unavailable.
| Method | Endpoint | Result |
|---|---|---|
| GET | /health | readiness (no secret/config values) |
| POST | /v1/projects | project id, revision |
| GET/DELETE | /v1/projects/{id} | current state / deletion result or job |
| PUT | /v1/projects/{id}/song | song + revision |
| POST | /v1/projects/{id}/sessions | session + initial question job |
| GET | /v1/sessions/{id} | current state + turn refs |
| POST | /v1/sessions/{id}/answers | multipart audio, turn_id, revision -> accepted job id |
| POST | /v1/turns/{id}/confirm | corrected transcript, include/skip/private, revision -> next question job |
| POST | /v1/sessions/{id}/actions | pause/resume/end/skip/retry |
| GET | /v1/jobs/{id} | status/progress/poll_after_ms |
| POST | /v1/projects/{id}/programmes | propose EDL -> job |
| GET/PATCH | /v1/programmes/{id} | review/update draft with expected revision |
| POST | /v1/programmes/{id}/approve | approval hash for exact version |
| POST | /v1/programmes/{id}/render | validate approval/rights -> job |
| GET | /v1/assets/{id} | authorized original/presenter/render media with range support |
| POST | /v1/programmes/{id}/export | authorize delivery; local download when permitted |

For long-running STT/TTS/render: persist inputs and job first; respond 202; run bounded worker(s), polling at ~1 s initially. Persist job outcomes and handle interrupted jobs on startup safely. Use temp assets + atomic finalization, prevent duplicate turns via unique (session_id, order) and idempotency. A retry must not append a second accepted answer or overwrite original bytes. Job cancellation checks revision and deletion before publishing results.

## Flow: one interview turn
1. API validates state and recording consent. Persist unique original upload (content hash); ffprobe validates duration/audio stream.
2. STT normalises audio into a derivative; returns timestamped segments. Save raw transcript. User reviews/edits, chooses inclusion. Any correction invalidates dependent claims and EDL.
3. Memory builder provides only allowed facts and recent public turns to LLM. Controller supplies active song, goals, bounded history, question count. LLM returns structured next action and suggested memory candidates; schema validation and evidence checks.
4. Persist next question and approval-free AI interview audio; TTS adapter synthesises same text and stable voice. Play or present text if voice unavailable. Record status so restart does not invent a new question.
5. End interview by guest action or question budget; never force continuation.

## Provider boundaries
Domain uses LLM.generate, STT.transcribe, TTS.synthesize, MusicRights.check and AssetStore.open. Backend maps provider responses into one stable schema. Implement internal router first, integrate LiteLLM later if useful; it does not replace policy checks. See AI_ROUTING.md for errors, validation and fallbacks.

## Platform details
Flutter Web browser MediaRecorder outputs vary (WebM/Opus, other formats). Probe MIME capabilities and store native original rather than assuming WAV. Flutter uses compatible plugin or thin JS interop adapter; do not couple core app to browser APIs. localhost secure-context microphone support must be tested. Bind backend to 127.0.0.1:8000, frontend predictable localhost port for CORS; choose consistent host/port in setup. Flutter compile-time config contains endpoint only, not keys; per-run token manually bootstrap for POC and keep in memory, not URL/logs. Real auth and HTTPS for later deployment.

## Testing and evolution
Unit tests fake I/O; contracts tested against all adapters; integration via temporary SQLite and synthetic fixtures; Flutter widget tests; Windows manual browser/mic checks. Deploy later with authenticated REST, encrypted storage, per-user quotas, durable workers, migrations, backup restore/deletion drills. Do not expose local prototype on LAN or internet.
