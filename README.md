# Life in Eight Songs
**Version 0.1 — starter specification | 30 December 2026**

A personal audio biography: an AI presenter interviews a guest about roughly eight meaningful songs and produces an original radio-style programme with the guest's real recorded voice, presenter links and, where explicitly licensed, the chosen recordings. The working title is provisional; this is an independent product, not affiliated with the BBC.

## Local trial on the prepared PC

Double-click **Try Life in Eight Songs.cmd**. Keep both windows open. Copy the backend session token into Choose a song. Preview Lily and Lewis, select one and save fictional details with consent. Press Start interview and use the speaker button to hear each scripted question. Use synthetic test audio only. Close both windows when finished. The launcher uses the current build. After edits rebuild via scripts/start-frontend.ps1.

For a fresh setup install the STT dependencies below, then run `.\.venv\Scripts\python.exe scripts/setup-tts.py` and `.\.venv\Scripts\python.exe scripts/prepare-presenters.py` after base setup to generate local voice files before testing.

## Windows quick start

Start the backend in a private interactive terminal. The session token changes at every restart. Use only http://localhost:5173 for the UI. The API requires this Origin and a Bearer token even for health checks. Keep the token out of logs, files and URLs. Configuration reads process environment variables only.

Install Git, Chrome, Python 3.12 with the Windows launcher and Flutter stable on PATH. Tested with Python 3.12.10 and Flutter 3.32.8 (Dart 3.8.1). For audio and tests, install the local tools below or set FFMPEG_PATH and FFPROBE_PATH to trusted absolute executable paths. Setup needs package registry access. No cloud account, credentials or .env file are needed.

Run in PowerShell at the repository root. Use a separate PowerShell process as shown so the scripts leave your working directory unchanged.

```powershell
py -3.12 -V
flutter doctor -v
powershell -NoProfile -File scripts/setup.ps1
powershell -NoProfile -File scripts/test.ps1
powershell -NoProfile -File scripts/start-backend.ps1
```

In a second terminal at the same root run

```powershell

powershell -NoProfile -File scripts/start-frontend.ps1
```

After the web build finishes, open [the preview](http://localhost:5173/) in Chrome. Stop each server with Ctrl+C. Restart the frontend script to rebuild after changes. If either port is busy, close your previous server first. If setup fails, check the Python version and registry access and rerun setup. Use a fresh project folder if an existing .venv belongs to another interpreter.

For coding assistants, read [AGENTS.md](AGENTS.md) and [the handover](docs/PROGRESS.md) before starting the next ticket.

## Read in this order

| File | Purpose |
|---|---|
| [PRODUCT_SPEC.md](docs/PRODUCT_SPEC.md) | User journey, scope, functional and quality requirements |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, contracts, database, API, audio assets |
| [DEVELOPMENT_PLAN.md](docs/DEVELOPMENT_PLAN.md) | Windows workflow, milestones and testing gates |
| [BACKLOG.md](docs/BACKLOG.md) | Dependency-ordered, individually testable work tickets |
| [AI_ROUTING.md](docs/AI_ROUTING.md) | Provider-independent interfaces, fallbacks and budgets |
| [INTERVIEW_DESIGN.md](docs/INTERVIEW_DESIGN.md) | State machine, memory, quality and production workflow |
| [prompts/](docs/prompts/) | Versioned AI prompts and response contracts |
| [AUDIO_PRODUCTION.md](docs/AUDIO_PRODUCTION.md) | Audio capture, EDL validation, FFmpeg render and QC |
| [PRIVACY_SECURITY.md](docs/PRIVACY_SECURITY.md) | Threats, controls, data handling and release blockers |
| [MUSIC_LICENSING.md](docs/MUSIC_LICENSING.md) | Rights gate, licensed asset ingest and source links |
| [DECISIONS.md](docs/DECISIONS.md) | Architectural assumptions and unresolved decisions |
| [PROGRESS.md](docs/PROGRESS.md) | Running implementation notes |
| [.env.example](.env.example) | Proposed non-secret configuration contract |

## First success
On one Windows PC, a single consenting adult selects one song, hears an original synthetic presenter voice, speaks at least three answers, receives context-aware spoken follow-ups, and reviews a short radio-style audio programme containing their actual words. For test music, use either an original test tone or a user-supplied audio asset with explicit permission for this use; omit music if there is none. Never download protected recordings. No external API or account required for the deterministic baseline. A live AI and local voice components are added behind interfaces before evaluating conversational quality.

## Important constraints
- No customer ChatGPT account, coding-assistant OAuth tokens or user-supplied AI key required.
- A free-to-user goal does not imply free infrastructure or music rights. Start locally; measure cost per completed programme before scaling.
- Real commercial recordings in the product are a hard licensing gate, not part of the POC. Spotify/Apple Music links or subscriptions do not convey recording reuse rights.
- No real guest data in tests, logs, Git or unapproved providers. Review before export or sharing.



### Local audio tools

Run once in the project root. Keep binaries outside Git. Do not distribute the build.

```powershell
winget download --id Gyan.FFmpeg.Essentials --version 9.1 --exact --source winget --disable-interactivity --download-directory .\runtime\tools
Expand-Archive -LiteralPath '.\runtime\tools\FFmpeg (Essentials Build)_9.1_Neutral_portable_en-US.zip' -DestinationPath runtime/tools
```

Choose a song, enter the session token and fictional details, then give recording consent and save. Use synthetic fixtures only. To test without hardware run `.\.venv\Scripts\python.exe scripts/test-recorder.py`.

### Try the mock interview

After saving a fictional song, choose **Start interview**. The three questions are scripted. Use typed fixtures or synthetic audio. Drafts stay in browser memory until confirmation. Pause or skip discards the draft. To resume after restart enter the current token and choose **Open saved project with token**.

When complete, review eligible original clips, approve the selection, render and play the private WAV preview. New projects use the selected presenter. Legacy projects retain test tones. No music is included. Return to the interview and use the bin to withdraw consent and delete. If cleanup is pending, close any file handles and restart the backend. Use one backend instance and one browser tab. Keep this prototype limited to test data.

For automated browser testing, stop both local servers and run these commands from the root after setup.

```powershell
Push-Location app
flutter build web --no-pub --no-web-resources-cdn --pwa-strategy=none
Pop-Location
.\.venv\Scripts\python.exe scripts/smoke.py
```

The smoke test uses Chrome with a fake microphone and temporary project storage.

### Optional local language benchmark

Use the following commands only to reproduce the approved P1-01 evaluation. Setup downloads the pinned Windows CPU build and Qwen3 1.7B model into ignored directories. The benchmark uses fixed synthetic text and a short-lived local server. The app continues to use mocks.

```powershell
powershell -NoProfile -File scripts/setup-llm.ps1
.\.venv\Scripts\python.exe scripts/benchmark-llm.py
```

### Optional English speech recognition benchmark

After the usual setup and local FFmpeg installation, use the commands below to install the additional pinned packages and download the approved English base model. The benchmark requires the Microsoft Hazel Desktop voice for synthetic speech. The app continues to use mock transcription.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r backend/requirements-stt.lock
.\.venv\Scripts\python.exe scripts/setup-stt.py
.\.venv\Scripts\python.exe scripts/benchmark-stt.py
```

The benchmark transcribes synthetic WAV and WebM recordings in a temporary project. It checks word errors, timing relative to the original signal, and original bytes. Results are in [PROGRESS.md](docs/PROGRESS.md).

### Listen to the British presenter auditions

Open `runtime/voices/listen.html` in Chrome. The page works offline and includes every sample. Shortlist favourites and toggle **Shortlist only** to compare them. Refresh to clear your choices. No server is required.

To reproduce after the optional speech recognition setup, run the commands below. The benchmark uses original scripted lines with fixed pronunciations and checks intelligibility with local Faster Whisper. The audition does not change the default app voice.

```powershell
.\.venv\Scripts\python.exe scripts/setup-tts.py
.\.venv\Scripts\python.exe scripts/benchmark-tts.py
.\.venv\Scripts\python.exe scripts/voice-page.py
.\.venv\Scripts\python.exe scripts/test-voice-page.py
```

