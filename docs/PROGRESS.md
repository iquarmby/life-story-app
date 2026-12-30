# Implementation progress

## Current state

Handover checked 30 December 2026. Branch main is pushed to origin/main at 5a420bd. One intentionally untracked file remains: backend/requirements-stt.lock. It contains the approved Faster Whisper evaluation dependency set and was omitted from the commit at the user's request. P1-04 is next.

### Resume guide, 30 December 2026

Start from the synced project root. A new assistant should read AGENTS.md, README.md and this file, then inspect Git status and the latest commit. Preserve untracked local files. Continue ticket P1-04 only. Work autonomously and test each ticket. Ask only for an unresolved material decision, security blocker, cost, destructive operation or genuine dependency. Use synthetic fixtures. Keep model weights, generated audio, runtime archives, local databases and session tokens out of Git.

As checked, branch main tracks origin/main at 5a420bd. The one untracked backend/requirements-stt.lock was deliberately omitted on the user's instruction to exclude questionable items. Review it separately before staging. Model weights and generated audio are ignored under models/ and runtime/.

On this PC, double-click Try Life in Eight Songs.cmd. Keep both windows open and enter the per-run token shown in the backend terminal. Use fictional project details and synthetic audio.

For a clean environment, run from the repository root.

```powershell
powershell -NoProfile -File scripts/setup.ps1
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-stt.lock
.\.venv\Scripts\python.exe scripts/setup-stt.py
.\.venv\Scripts\python.exe scripts/setup-tts.py
.\.venv\Scripts\python.exe scripts/prepare-presenters.py
powershell -NoProfile -File scripts/test.ps1
```

The STT lockfile is intentionally absent from the pushed commit. The command above only works where the local untracked file is available. Review and pin a complete approved lock before making fresh setup reproducible. Optional LLM setup and benchmarks do not change the mock application default.

### Blank page report and launcher fix

User reported Chrome opening the local site with no visible text on both landing and setup pages. Updated scripts/try-local.ps1 to wait for HTTP 200 from the app and Flutter bootstrap before opening Chrome in a fresh window. PowerShell parser check passed. scripts/smoke.py passed again with both presenter samples and the full workflow. The exact user Chrome profile could not be reproduced, so the cause is not confirmed. Close old server windows before retrying the launcher. If the display is still blank, collect Chrome console/page errors and check current port listeners.

### Blank page root cause and offline font fix

Reproduced the blank canvas: Flutter attempted to fetch Roboto from fonts.gstatic.com and the local-only Content-Security-Policy blocked it. Copied Roboto regular, medium and bold with the Flutter SDK's Apache license into app/assets/fonts and declared the family as the app theme font. Updated try-local.ps1 to rebuild on each launch so the local assets cannot be stale. Browser screenshot now shows the landing page, semantics show its controls, and external requests were blocked with no errors. scripts/smoke.py passed the full flow. Launcher PowerShell parse passed. Still ask user to retry because their original Chrome session differs from clean automated Chrome.

### Presenter choice and local trial, 30 December 2026

User chose Female (Lily, preselected) and Male (Lewis). Other six retained for auditions. Flutter setup, presenter, interview, review and tests updated. Backend presenters.py, projects, providers, main, interview dependencies, production, render and store v10 now pin the choice to each new project. Approval binds voice and audio bytes. Existing projects still use tones. Scripted only. P1-04 still pending.

After Kokoro setup ran .\.venv\Scripts\python.exe scripts/prepare-presenters.py (8 local WAVs), then flutter build web --no-pub --no-web-resources-cdn --pwa-strategy=none under app (passed, existing icon warning). From root powershell -NoProfile -File scripts/test.ps1 passed 54 pytest and five widgets with clean analyze. .\.venv\Scripts\python.exe scripts/smoke.py passed with both sample requests and Lewis through preview + deletion after correcting the radio selector. No guest data. Added Try Life in Eight Songs.cmd and scripts/try-local.ps1 for this PC. PowerShell parsed and build files verified. Interactive launcher not run. Uses existing release build. Rebuild after source changes.

### P1-03 Kokoro evaluation, 30 December 2026, Codex

The owner approved evaluation of Kokoro and its British voices. Added backend/app/local_tts.py, extended backend/app/providers.py with a distinct presenter result, tests/test_local_tts.py, scripts/setup-tts.py, scripts/benchmark-tts.py, scripts/voice-page.py and scripts/test-voice-page.py. Uses existing pinned ONNX Runtime 1.32.0 and NumPy 2.6.0 from backend/requirements-stt.lock. No new packages. Downloaded only the ONNX graph, tokenizer and eight British style files into ignored models/kokoro, pinned at 1939ad2a8e416c0acfeecc08a694d14ef25f2231. All ten SHA-256 values verified. No guest data or music. App remains mock-only.

Commands from project root after STT setup

```powershell
.\.venv\Scripts\python.exe scripts/setup-tts.py
.\.venv\Scripts\python.exe scripts/benchmark-tts.py
.\.venv\Scripts\python.exe scripts/voice-page.py
.\.venv\Scripts\python.exe scripts/test-voice-page.py
powershell -NoProfile -File scripts/test.ps1
```

Four CPU threads, 24 kHz mono, 24 clips in total. Startup 1.03 s. Median render time per line 1.406 s (1.14 to 1.676 s). All clips non-silent and below digital peak after peak normalization. Three identical approved lines combined per voice with two 500 ms gaps. Faster Whisper base.en recognised 26/26 words for each voice ignoring case, punctuation and numeric formatting. Python socket and DNS guard active. No subjective listening score. Durations including pauses in seconds: Alice 10.30, Emma 10.43, Isabella 10.75, Lily 10.57, Daniel 10.15, Fable 10.82, George 11.32, Lewis 11.43. Local standalone file runtime/voices/listen.html embeds all samples. No automatic upload. Initial Playwright replay assertion conflicted with the page CSP. Changed the test to a function, kept CSP and passed Chrome playback, switching, shortlist and replay. 51 pytest, clean Flutter analysis and four widgets passed.

Fixed phonetic sequences cover six reviewed lines including all three mock questions. Unknown text and voices rejected. Inference failure returns the exact text with no replacement voice. Owner selected Lily (female) and Lewis (male) as the initial options. P1-04 needs a text-to-phoneme solution for dynamic questions. Suggested local evaluation of eSpeak NG and phonemizer subject to explicit approval of additional GPL dependencies. No redistribution clearance, real guest testing or speech pipeline integration claimed.

### P1-02 local transcription evaluation, 30 December 2026, Codex

Owner approved evaluating and using Faster Whisper with English base weights. Added backend/app/local_stt.py, tests/test_local_stt.py, backend/requirements-stt.lock and scripts/setup-stt.py, fixture-stt.ps1 and benchmark-stt.py. Updated audio.py to share the validated PCM decoder and providers.py to distinguish estimated local words from mock timing. No new endpoints. The app remains mock-only until P1-04. No commits.

Windows CPU with six threads, int8_float32 reported by CTranslate2. SYSTRAN/faster-whisper-base.en revision 3d3d5dee26484f91867d81cb899cfcf72b96be6c. Publisher repository object IDs and model SHA-256 verified. Faster Whisper and model cards list MIT. No redistribution decision. Setup has registry and model downloads. Inference uses local files only. A Python socket and DNS guard was active during the benchmark. Windows Hazel generated two neutral calibration sentences in memory. No personal audio or guest files used.

Commands from repository root

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: faster-whisper --disable-pip-version-check
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r backend/requirements-stt.lock --no-index
.\.venv\Scripts\python.exe scripts/setup-stt.py
.\.venv\Scripts\python.exe -m pytest backend/tests -q --tb=short -x
.\.venv\Scripts\python.exe scripts/benchmark-stt.py
powershell -NoProfile -File scripts/test.ps1
```

Final project suite passed 49 backend tests, clean Flutter analysis and four Flutter widgets. Install succeeded and pip check passed. Pip freeze warned about the existing editable backend having no Git HEAD. Filtered 17 STT packages and verified installed pins offline. The initial recognition run hit 0% word error but missed the 350 ms phrase onset tolerance by 40 ms. Reduced VAD speech padding to 150 ms. Repeated runs passed. Last model load 0.52 s. Same 10.072 s signal in WAV and WebM/Opus, two trials each. WAV 1.12/0.91 s, WebM 0.87/0.93 s. No word errors against 13 words ignoring punctuation and case. Phrase starts early by 140/89 ms in WAV and 140/109 ms in WebM. Original byte equality verified. Temporary project deleted.

Limitations include a single synthetic voice, controlled silence, no real-world accuracy estimate or exact clip boundary claim. Strict invalid timestamps fail closed. Async timeout abandons a late result but cannot terminate native work in a thread. Before real turn integration keep bounded worker scheduling and validate consent again before publication. P1-03 presenter voice model and licensing decision still open.

### P1-01 local benchmark

30 December 2026, Codex. Owner approved evaluation of llama.cpp and Qwen3-1.7B-Q8_0. No change to application defaults. Verified fixed CPU runtime b13833. Official Qwen3-1.7B-Q8_0 repository revision 90862c4b9d2787eaed51d12237eafdfe7c5f6077 and official llama.cpp Windows CPU b13833 archive verified against publisher SHA-256 values in scripts/setup-llm.ps1. Added backend/app/local_llm.py, backend/tests/test_local_llm.py, scripts/setup-llm.ps1, scripts/benchmark-llm.py and included the prompt in scripts/test-clean.py. .\.venv\Scripts\python.exe -m pytest backend/tests -q --tb=short passed 39 with offline fixtures. No default app changes. No guest data, keys in logs, remote inference or music. No inference process left running. About 26.1 GiB free on C at last check.

Commands from root in addition to pytest

```powershell
powershell -NoProfile -File scripts/setup-llm.ps1
.\.venv\Scripts\python.exe scripts/test-clean.py
.\.venv\Scripts\python.exe scripts/benchmark-llm.py
.\.venv\Scripts\ruff.exe check --isolated backend/app/local_llm.py backend/tests/test_local_llm.py scripts/benchmark-llm.py
```

Setup verification and Ruff passed. Clean copy before final prompt refinements passed 39 pytest, 4 Flutter widgets and analyze. Final pytest passed 39. The server was launched offline, loopback only, using per-run authentication and six CPU threads. Three synthetic stories each supply two fixed answers. The generic opener repeats. This is a small model-only smoke test, not a free-running conversation or speech pipeline.

- Initial full JSON output median 9.34 s, five follow-ups failed detail checks. Compact JSON without example failed six validations. Adding an example gave nine valid responses, median 3.38 s but redundant questions. A revised prompt failed one schema check.
- Final compact adapter validates a short quoted detail against the latest input and question, then supplies the corresponding source UUID and controller metadata. Startup 2.05 s, first question 7.02 s, nine valid responses with median 4.38 s and maximum 7.02 s. Six follow-ups passed keyword checks. Semantic review still found repeated requests for known information such as the guitar colour. No automatic promotion. Keep the adapter benchmark-only. Before P1-04 resolve repetition, broader context, privacy and question validation outside transactions.
- P1-02 requires separate model licensing approval per AGENTS.md and AI_ROUTING.md. Candidate SYSTRAN faster-whisper base.en, CPU int8 with offline local weights. No speech model installed.

### Prior P1-01 planning

Final P0 verification with powershell -NoProfile -File scripts/test.ps1 passed 35 backend tests, clean Flutter analysis and 4 widgets. README and BACKLOG updated. No Git commits. Use synthetic fixtures only. Review corrections and private marking after confirmation are API-only. Real audio quality, production security and real inference are untested.

Get-CimInstance Win32_Processor, Get-CimInstance Win32_ComputerSystem, Get-CimInstance Win32_VideoController and Get-PSDrive -PSProvider FileSystem reported Core Ultra 7 165U, about 31.5 GiB RAM, Intel Graphics and about 5.6 GiB free on C. Get-Command ollama returned no executable. Proposed D10 benchmark pending explicit model/runtime licensing approval under AGENTS.md and AI_ROUTING.md. Candidate https://github.com/ggml-org/llama.cpp (MIT) with https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/tree/main (Apache-2.0, Q8_0 1.83 GB). No model download, provider traffic, benchmark or decision recorded as approved. Keep mocks default. Check free space again before install. Move actual inference outside SQLite transactions before live use.

### P0-02 handover

backend/app/config.py, main.py, tests, scripts/start-backend.ps1 and README changed. Local environment only, exact host and origin, interactive token per launch, no proxy headers. .\.venv\Scripts\python.exe -m pytest backend/tests -q -x --tb=short passed 12 after allowing the Windows asyncio socket pair on loopback. No external services. Interactive launcher not manually tested.

### P0-03 handover

backend/app/store.py, projects.py, main.py and tests/test_store.py. SQLite v1 and UUID filesystem storage. .\.venv\Scripts\python.exe -m pytest backend/tests -q -x --tb=short passed 13 including restart, conflict, ownership, digest tamper and simulated rename failure. No real data used. Power loss between file publication and SQLite commit still needs orphan recovery.

### P0-04 handover

backend/app/projects.py, store.py, tests/test_song.py, app/lib, test and pubspec files. SQLite v2 adds consent version and one song with revision and retry checks. Ran flutter pub add http in app (1.7.0), dart format lib test and powershell -NoProfile -File scripts/test.ps1 at root. Fixed missing navigation and brace lint after initial failure. 15 pytest, 3 widget tests passed and analyze clean. No manual browser form test. Synthetic only.

### P0-05 handover

backend/app/audio.py, store.py v3, main.py, test_audio.py, pyproject + lock, app/lib, web and pubspec, scripts/test-recorder.py. Ran winget download --id Gyan.FFmpeg.Essentials --version 9.1 --exact --source winget --disable-interactivity --download-directory .\runtime\tools then Expand-Archive on the verified zip into runtime/tools. Local tools only. Ran .\.venv\Scripts\python.exe -m pip install python-multipart (0.0.37), flutter pub add web and flutter pub add http_parser in app. powershell -NoProfile -File scripts/test.ps1 passed 17 pytest, 3 widget tests and clean analyze. flutter build web --no-pub --no-web-resources-cdn --pwa-strategy=none passed with existing icon warning. .\.venv\Scripts\python.exe scripts/test-recorder.py initially decoded 180ms due to AudioContext startup. Waiting on audio time produced 1200ms twice with Chrome simulated denial, playback and release. No real microphone. API and recorder tested separately. Upload route is project-scoped until session wiring.

### P0-06 handover

backend/app/providers.py, jobs.py, store.py v4, main.py and tests/test_jobs.py. .\.venv\Scripts\python.exe -m pytest backend/tests -q -x --tb=short passed 19. Mock STT gives blank timing fixture, TTS labelled tone only. Eight outstanding jobs max, one worker, interrupted jobs require explicit retry. Single backend instance assumed.

### P0-07 handover

backend/app/interview.py, main.py, store.py v5, tests/test_interview.py, app/lib and interview_test.dart. powershell -NoProfile -File scripts/test.ps1 passed 21 pytest, four widgets and clean analysis. Final change retains drafts in RAM until confirm. dart analyze and flutter test --no-pub -r expanded passed after change. Short mocks execute inline only. One session per project. Reopen via token. Interrupted confirmation may leave unattached upload until project deletion.

### P0-08 handover

backend/app/memory.py, interview.py, main.py, store.py v6, tests/test_memory.py. .\.venv\Scripts\python.exe -m pytest backend/tests -q -x --tb=short passed 23. Exact confirmed text only, current evidence IDs filtered before mock prompts. Correction excludes original audio from future automatic selection. Redaction clears textual claims, original audio retained privately until project deletion. Review API only at this stage.

### P0-09 handover

backend/app/routing.py, jobs.py, main.py, tests/test_routing.py. .\.venv\Scripts\python.exe -m pytest backend/tests -q -x --tb=short passed 28 with guarded sockets. Only zero-cost mock candidates, 45s total deadline, three attempts max. Remote destinations and nonzero costs skipped. No live provider requests.

### P0-10 handover

backend/app/production.py, main.py, store.py v7, tests/test_production.py, app/lib and recorder.js. powershell -NoProfile -File scripts/test.ps1 passed 29 pytest, 4 widgets and clean analyze. Review allows exact whole clips and scripted questions only. Corrections and private turns excluded. Timeline changes revoke approval.

### P0-11 handover

backend/app/render.py, main.py, routing.py, tests/test_render.py, app/lib/api.dart and review.dart. powershell -NoProfile -File scripts/test.ps1 passed 31 pytest, 4 widgets and clean analyze after fixing flaky deadline retry via timeout.expired(). FFmpeg 48k stereo WAV with fixed 250 ms tones. Checked cancellation, exact fixture length, private source invalidation, denied music. No export. In-memory assembly for bounded local tests.

### P0-12 handover

Deletion and recovery in backend/app/deletion.py, main.py, store.py v9, production.py, tests/test_delete.py. Flutter bin confirmation in interview.dart, setup copy, web content policy, scripts/smoke.py and test-clean.py. Local consent withdrawal and deletion are one explicit action. Revokes database access first, retries locked file cleanup on startup and preserves unknown files. GET /v1/deletions reports pending IDs. No real guest data or music. No backups or forensic erasure claims.

Ran .\.venv\Scripts\python.exe -m pip install playwright and .\.venv\Scripts\python.exe -m pip install ruff (dev pins 1.66.1 and 0.17.8). Ran .\.venv\Scripts\ruff.exe check --isolated --select I,F --fix backend/app backend/tests scripts then .\.venv\Scripts\ruff.exe format --isolated backend/app backend/tests scripts and .\.venv\Scripts\ruff.exe check --isolated --select I,F,E4,E7,E9 backend/app backend/tests scripts passed. .\.venv\Scripts\python.exe -m pytest backend/tests -q -x --tb=short passed 35 after fixing deleted preview 409 to 404. .\.venv\Scripts\python.exe scripts/test-clean.py passed disposable setup, 34 pytest, clean analyze and 4 widgets before last unknown-file regression test and formatting. Generated source copy from Git-visible files because no baseline commit exists.

From app ran flutter build web --no-pub --no-web-resources-cdn --pwa-strategy=none. Existing icon warning only. From root ran .\.venv\Scripts\python.exe scripts/smoke.py with temporary storage, Playwright and Chrome fake media. Initial form timing failure corrected with focus wait. Two complete passes including setup, pause, resume, 3 recordings, review, approval, render, preview and deletion with no external page requests observed. No human listening test. Browser test runs its own servers on 5173 and 8000.

### P0-01 handover

- Added app/ Flutter Web landing page and widget tests, backend/ FastAPI health endpoint, tests, pyproject and frozen dependencies, scripts/ setup, test and launch commands. Updated README and .gitignore. Root /models/ remains ignored while app/lib/models/song.dart is now visible to Git. Ignored editable install metadata.
- Git 2.45.1, PowerShell 5.1, Chrome 159, Flutter stable 3.32.8, Dart 3.8.1. Python 3.12.10 installed per user alongside default 3.13.5. Android diagnostic warning outside scope. FFmpeg/ffprobe unavailable on PATH, resolve before P0-05. No provider, guest, microphone, music, credentials or export involved.
- Commands from repository root, with scaffolding and initial dependency discovery recorded for history only. Use README to reproduce.

```powershell
git --no-optional-locks status --short
py -0p
flutter doctor -v
flutter devices
dart --version
winget install --id Python.Python.3.12 --exact --scope user --silent --source winget --disable-interactivity
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -q fastapi uvicorn pydantic pytest httpx setuptools
.\.venv\Scripts\python.exe -m pip freeze | Set-Content backend/requirements-dev.lock -Encoding ascii
flutter create app --platforms web --empty --project-name life_in_eight_songs
powershell -NoProfile -File scripts/setup.ps1
powershell -NoProfile -File scripts/test.ps1
.\.venv\Scripts\python.exe -m pip check
git check-ignore -v app/lib/models/song.dart models/sample.bin .env .venv/Scripts/python.exe
Push-Location app
dart format lib test
flutter analyze --no-pub
flutter test --no-pub -r expanded
flutter build web --no-pub --no-web-resources-cdn --pwa-strategy=none
Pop-Location
```

- Setup succeeded against the populated venv. FastAPI TestClient initially emitted a deprecation warning. Switched to HTTPX ASGITransport. Final run passed 2 pytest checks, clean flutter analyze, 2 widget tests (320 and 1280 wide), pip check clean. Build succeeded with a CupertinoIcons warning, no Cupertino icons used. Flutter reported newer packages outside constraints. Retain lockfiles.
- Smoke tested the launchers' underlying server commands via Python subprocesses, equivalent commands below in separate terminals. Actual HTTP 200 with {"status":"ok"} and frontend HTTP 200. Headless Chrome using a temporary profile and --virtual-time-budget=15000 --dump-dom found flutter-view and loaded local CanvasKit. No listeners left on either port. Launch scripts syntax checked. Fresh checkout, manual visual review and outbound network isolation testing remain unverified.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
.\.venv\Scripts\python.exe -m http.server 5173 --bind 127.0.0.1 --directory app/build/web
```

- P0-02 should allow exactly http://localhost:5173 for browser access, add per-run capability handling and test invalid origins/tokens and local defaults. No guest routes yet. Stop servers with Ctrl+C. No DB or migration rollback needed.

## Handover template (append after each ticket)
- Date / assistant:
- Ticket and goal:
- Files created/modified:
- Commands run and actual outcomes:
- Test results (passed/failed/not run, include platform):
- Decisions or deviations:
- Privacy/music rights checks:
- Known issues/blockers:
- Next ticket:

## Source-of-truth links
README.md, AGENTS.md, docs/BACKLOG.md, docs/DECISIONS.md. A different coding model should be able to pick up without previous chat history.



















