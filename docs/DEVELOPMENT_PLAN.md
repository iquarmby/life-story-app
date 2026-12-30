# Development plan

## Milestone 0 — tools and fake vertical slice
Create scaffold and health endpoint, SQLite and local asset store; Flutter Web setup; deterministic fake LLM/STT/TTS and synthetic fixtures. One song, scripted question, record/upload, confirm, next question, persistence, preview and test render. No internet calls. Exit: clean checkout runs with documented Windows commands, tests green; no real interview claimed by mock.

## Milestone 1 — real local one-song experience
Implement local LLM, local STT (faster-whisper), local TTS (benchmarked option), timestamps and bounded routing. Guest asks/answers in browser, hears real presenter speech and records original guest voice, reviews transcript and proposed programme, renders and listens. Use manual recording, no always-on mic, no actual commercial songs. Exit: 5-minute interview, at least three actual answers and two context-specific follow-ups, no invented facts, playable reviewed result, restart/resume and deletion work; record measured latency/hardware/cost and remaining issues.

## Milestone 2 — full product beta
Eight songs, reorder and custom chapters, long-term memory, resumable sessions and corrections, improved capture/voice responsiveness, editorial review, local/cloud policy and budget. Test 3–5 informed adult guests after privacy checks. Exit: complete multi-song programme and review feedback, no privacy/rights hard fails.

## Milestone 3 — private online/mobile beta
Real authentication, ownership, HTTPS, PostgreSQL/object storage adapters, durable jobs, encrypted storage, deletion/backups, rate limits and private sharing, platform recording adapters for Android/iOS. Web first; iOS needs Mac/Xcode or approved build service. Accessibility and privacy evaluation; optional regulated cloud providers only approved. Exit: security threat tests, rights-gated speech-only streaming, costs measured and recoverable jobs.

## Milestone 4 — licensed recorded music and launch
Secure written rights and authorised asset channel in parallel; implement and test per-asset territory/term/export/share checks, reporting and economics. Launch decision explicitly gated. No assumption that downloadable full songs will be permitted. Can offer speech-only product if approved separately. Not a schedule commitment; POC is iterative and platform/provider availability may change.

## Windows implementation sequence (proposed commands, not run)
- Install/validate prerequisites in README. Create Python env, avoid PowerShell execution policy changes:
  ```powershell
  py -3.12 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install --upgrade pip
  # after P0 adds backend/pyproject.toml:
  .\.venv\Scripts\python.exe -m pip install -e "backend[dev]"
  .\.venv\Scripts\python.exe -m pytest backend/tests
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
  ```
  If Python 3.12 incompatible with chosen voice/STT wheels, use 3.11 and record decision. Don't weaken execution policy globally. Follow official provider model install docs after approval.
- P0 creates Flutter `app` scaffold via `flutter create app --platforms web` only when directory does not exist; then:
  ```powershell
  cd app
  flutter pub get
  flutter analyze
  flutter test
  flutter run -d chrome --web-port 5173 --dart-define=API_BASE_URL=http://127.0.0.1:8000
  ```
  Configure explicit allowed origin matching actual Chrome URL (e.g. http://localhost:5173); manually load capability token from backend startup as defined by ticket, never commit token. Record exact working commands in README and update after scaffold exists.
- Local provider onboarding: install approved Ollama/runtime and selected compatible model; separately confirm Faster Whisper and local TTS wheels/model files. Benchmark before selecting model size. Initial downloads can require internet; runtime local-only does not imply offline installation. Configure .env from example (ignored); do not assume any cloud key.
- FFmpeg/ffprobe must be on PATH or configured absolute path. Verify fixture render and original checksum. Do not ship binary until redistribution obligations checked.
- Later create platform targets deliberately with Flutter tools; do not assume one recording plugin behaves identically on Web/iOS/Android.

## Quality gates
Run backend pytest (unit + integration); Flutter analyze/test; end-to-end manual POC described below with synthetic stories first. Add CI only after commands stable; CI uses fakes/offline/no personal data. All real provider smoke tests explicit opt-in and local-only by default.

### One-song manual test
1. Start backend and Chrome app. Test invalid token/origin rejection. Agree to record; choose fictional song metadata. Deny mic first, observe helpful retry.
2. Record 3 actual spoken answers as a consenting developer. Confirm transcript and hear spoken follow-ups. Correct one fact, skip a subject and mark an answer private; next question excludes private information.
3. Restart backend then return to saved project, verify same question/turn history. Simulate timeout, re-upload same idempotency key; verify original unchanged and no duplicate.
4. End; review proposed clips and presenter links. Try invalid source span and unlicensed music; both rejected. Approve valid current version; render speech-only or authorised tone fixture. Listen; verify clip provenance, duration, voice, peak and loudness; compare original SHA-256.
5. Edit/delete a source, verify old approval/output inaccessible. Delete project; ensure no live media, summaries or temp files remain. No personal recordings in Git or logs.

### Measure feasibility
Record Windows hardware/CPU/GPU/RAM, model versions, cold/warm latency phases, STT accuracy, TTS voice quality, file sizes and render time. Costs: estimated tokens + speech seconds + compute + storage/egress + licence terms + support. Compare local GPU needs to hosted inference. Free quotas may change; don't depend on them in budget. Define monthly spending cap, per-session reserve and provider circuit breaker before online beta.
