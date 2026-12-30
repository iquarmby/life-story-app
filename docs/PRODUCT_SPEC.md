# Product specification

## Vision and audience
Anyone can capture the stories behind the music of their life, not only older adults. The experience resembles an intimate radio conversation, not a transcription tool or a quiz. The guest is the star; the AI presenter facilitates, recaps and links. The deliverable is a private, replayable audio keepsake people may share with permission. The title is provisional and independent of existing programmes; original branding and presenter voice only.

## Product boundaries
- Guest real audio is the canonical record. AI-created presenter speech is disclosed; never generate speech impersonating the guest.
- About eight tracks for a full interview; configurable 1–8 initially, no artificial requirement for chronology or equal segment lengths.
- Guests do not need an AI subscription or API key. A future operator funds inference, storage, music and support; free public use remains conditional on economics, not a guarantee.
- Initial POC: one consenting adult, one song metadata record, one local Windows browser session, manual press-to-record/stop, no network required with local components, single review/export, local data. English first. Defer multi-user and public sharing.
- Production goal: actual licensed tracks embedded in the audio programme, only if rights allow the intended uses. No actual commercial music in prototype unless independently cleared and supplied; alternative: omit or use original/cleared test audio. Do not substitute an imitation.

## Journey
1. Welcome: explain AI interviewer, data storage/processing, recording, optional external services, and song rights. Guest sets preferred name/pronunciation, voice (later), approximate programme length; accepts recording or exits.
2. Select music: title, artist, version/year if known, significance (optional). Full product: search licensed catalogue, rights status and availability before selection; offer replacement if unavailable. Song metadata does not authorise audio.
3. Prepare: check microphone with short playback, show recording status, input level, volume control; choice of typed answers for accessibility, noting typed text cannot become guest voice. Display clear duration/stop button and guest-controlled start.
4. Interview: short original spoken question; guest answers at their own pace, stops and reviews transcript. AI listens to prior answers, explores specific stories and asks one natural follow-up. Guest may edit transcript (which remains separate from original recording), rerecord, flag private, skip topic, pause or end. Silent or failed audio is retried without treating it as a life event.
5. Preview: show song/chapter ordering, presenter text, guest clips with play buttons, rights status and target length. Listen and approve individual clips and links, remove anything sensitive; generate/re-render without altering originals. Show that AI is a presenter and editorial choices are proposed.
6. Final programme: original presenter opening; alternating presenter links, guest stories and authorised tracks; closing reflection. Play privately, with chapter/track list and optional transcript. Future sharing uses revocable access by default, downloadable MP3 only when permitted. Allow deletion and portable export of guest-owned recordings independently of music rights.
7. Future: family contributions (consent per contributor), optional photo timeline, transcript/book of memories, multiple sessions, multilingual and accessibility enhancements.

## Functional requirements
| ID | Requirement | POC acceptance |
|---|---|---|
| F01 | Project lifecycle | Create one project with opaque ID, user-readable name and recording choice; reopen after restart |
| F02 | Song selection | Store one title/artist/version, optional story seed; editable before production |
| F03 | Audio recording | Browser microphone permission requested only by explicit action; stop yields playable upload and durable original file |
| F04 | STT | Timestamped transcription; review and corrections separated from original text and audio alignment |
| F05 | AI interview | Ask first and >=2 follow-ups linked to actual prior turns; one question at a time; no private leakage |
| F06 | State/resume | Persist every accepted turn; no duplication on retries; pause/reopen at same state |
| F07 | TTS | Play AI presenter speech; replay and text fallback when rendering fails |
| F08 | Memory | Extract claims with turn/clip evidence, certainty flags and explicit corrections; no fabricated facts |
| F09 | Producer | Generate structured proposed timeline anchored to original clips; no edited guest speech from model |
| F10 | Review | Approve selected clips/links and remove or redact; revisions invalidate obsolete approvals |
| F11 | Render | Generate playable speech-only or rights-cleared test-music programme; enforce rights gate |
| F12 | Privacy | Local-only by default; project delete removes live originals/derived assets; no content logs |
| F13 | Provider | Mock/local selectable by config, cloud opt-in; deterministic tests of safe fallback and failure |
| F14 | Accessibility | Keyboard-friendly controls, visible status, labels, meaningful focus, transcript and text display |
| F15 | Export | Local WAV and optional MP3 if permitted; never auto-publish; user chooses destination |

## Quality targets (prototype, to measure/revise)
- Five-minute guest conversation, at least three spoken answers, 2+ personalised follow-ups. Test with informed volunteers only after technical checks.
- Responsive UI: show progress in <1 s; target median <5 s and p95 <12 s after end-of-turn for local transcription + next question + voice on measured hardware (not a promise). Log durations only; graceful wait/cancel if slower.
- Preserve original bytes and checksum. Audio playback intelligible with no clipping; final loudness target -16 LUFS stereo (engineering target) and peak <= -1 dBTP.
- 100% of selected clips have valid source spans and approval for current revision; every substantive presenter fact must reference approved source evidence.
- No private/redacted turns, unsupported statements or external music in final output.
- Resume after process restart, retry after timeout, and delete project without orphan live files.
- Run synthetic scripted interviews on Windows first, then 3–5 adult pilot participants; score warmth, specificity, factuality, discomfort handling, latency and editorial quality.

## Non-goals
No public radio station, social network, live phone calls, celebrity presenter imitation, streaming service ripping, medical/therapy service, AI-written fictional biography or automatic public distribution. No use of the BBC programme name, logo, theme or other protected assets as product assets. No children in first beta; later age-appropriate design and legal review.
