# Implementation backlog

P0-01 through P0-12 completed on Windows with synthetic fixtures. P1-01 through P1-03 local evaluations complete. P1-04 is next. Work in order, one at a time; acceptance criteria are minimum tests. P0 = fake slice, P1 = real local proof, P2 = full programme, P3 = online/mobile, P4 = licensing. Dependencies are ticket IDs. Use PROGRESS for actual completion.

| ID | Task / dependencies | Acceptance criteria |
|---|---|---|
| P0-01 | Scaffold repo, Python project, Flutter Web, docs/scripts; none | health endpoint, Flutter landing page, clean Windows instructions, pytest/analyze/test run; no secrets |
| P0-02 | Local config and security; 01 | loopback only, validated origins, startup capability token, mock/default no external traffic, invalid origin/token tests |
| P0-03 | Entities, SQLite migrations, asset store; 02 | project create/read/restart, revision checks, atomic file storage, owned UUID paths and SHA-256 verified |
| P0-04 | Song setup and consent UI; 03 | explicit recording consent, one song metadata edit, local-only notice and no music download |
| P0-05 | Browser recorder and upload; 03,04 | mic permission refusal, start/stop/playback, probe native format, original immutable, size/duration/invalid format/idempotency tests |
| P0-06 | Provider protocols, deterministic mock adapters and jobs; 03 | structured envelopes, bounded worker, status, restart recovery, STT fixture timing, fake TTS clearly labelled |
| P0-07 | Interview controller UI and state; 05,06 | initial question, three mock turns, confirm and correction, pause/resume, skip, typed fallback |
| P0-08 | Memory provenance and exclusions; 07 | correction supersedes, private not in prompts, fabricated evidence rejected, no duplicate on retry |
| P0-09 | Policy router and tests; 06,08 | quota/timeout/schema failures, approved fallback only, same state, budget reserved, offline network blocked |
| P0-10 | EDL proposal and review; 08,09 | validate asset ids/clip spans and revision, reject unknown/private clips and unsupported evidence, approval hash changes on edit |
| P0-11 | Rights gate and FFmpeg fixture renderer; 10 | speech-only or tone fixture, denied unverified music, deterministic placement and durations, cancel/error cleanup, original checksum |
| P0-12 | Delete and vertical slice gate; 11 | consent withdrawal cancels jobs; deletion removes live assets/derived rows; complete mocked flow, no external data |
| P1-01 | Local runtime selection and LLM adapter; P0-12 | verify model licence and local inference, typed schema, measured Windows latency, no cloud |
| P1-02 | Faster Whisper adapter; P0-12 | timestamped actual speech transcription CPU baseline, conversion alignment, correction and failure test |
| P1-03 | Local TTS adapter; P0-12 | stable original voice, approved text, actual audible speech, replay/text fallback, compatible voice licensing |
| P1-04 | Real turn integration; P1-01/02/03 | 3 actual answers and >=2 grounded follow-ups; pause/resume; no personal logs |
| P1-05 | Real programme producer and renderer QC; P1-04 | reviewed presenter links and exact guest clips, final playback/MP3 or WAV, loudness/peak checks, no unauthorised music |
| P1-06 | Adult volunteer readiness and acceptance; P1-05 | run documented manual test; privacy and rights controls; benchmark + qualitative rubric, record limitations |
| P2-01 | Multi-song ordering and progress; P1-06 | 1–8 songs, chapter transitions, reorder preserves evidence, no required chronology |
| P2-02 | Bounded cross-song memory; P2-01 | earlier confirmed claims available, corrections/skip invalidate retrieval and renders |
| P2-03 | Programme editor and chapters; P2-02 | full programme with selected clips/links, chapter preview, versioning and approval per revision |
| P2-04 | Interview UX and accessibility; P2-03 | latency indicators, keyboard, transcripts, optional VAD only if consent/control retained, pilot findings |
| P2-05 | Operator opt-in cloud adapter; P2-04 | official credentials backend only, contracts/allowlist consent, fallback/budget/privacy tests; optional if local adequate |
| P3-01 | Auth and owner isolation; P2-04 | no cross-guest access, access expiry, guest data export/deletion, hostile-ID tests |
| P3-02 | Durable persistence and jobs; P3-01 | PostgreSQL/object store adapters, migrations, queue idempotency, backups and restore/deletion drills |
| P3-03 | Secure online delivery; P3-02 | HTTPS, private share links revocable, rights checks at delivery, usage limits and audit, no public default |
| P3-04 | Android/iOS recording/playback; P3-03 | device permission and interruption handling, real device smoke, accessibility; store compliance |
| P3-05 | Beta release gate; P3-04 | documented privacy/legal security reviews, cost and reliability metrics, terms and support/incident plan |
| P4-01 | Rights feasibility; may begin any time | written composition/master scope and licence costs, authorised supply, reporting and territory terms |
| P4-02 | Catalogue and verified asset ingest; P4-01/P2-03 | only authorised recording/version, checksum, rights record proof, no protected external fetch |
| P4-03 | Per-use rights and expiry; P4-02/P3-03 | deny prohibited edit/stream/download/share, territory and revocation tests, clear UI alternatives |
| P4-04 | Reporting and commercial viability; P4-03/P3-05 | accounting reconciles usage, operator budget, approvals and legal launch decision |

Do not silently change scope to a paid end-user AI subscription. If local voice/model quality insufficient, document benchmark and present explicit approved alternative. P4 unknown and potentially lengthy; no timeline guarantee.




