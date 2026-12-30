# Interview design and editorial workflow

## Session outline
A single song is already a meaningful episode. The full series uses about eight chapters. Avoid fixed assumptions about age, family, career, milestones or positive feelings. Invite a guest to reorder or stop. Use open prompts, concrete follow-ups, then reflective closing. Avoid scoring personal decisions or mining painful stories.

For one song, start with 3–6 questions, target ~5 minutes of recorded guest speech; guest can request more or finish anytime. First ask why the song matters, then an answer-specific follow-up, then another distinct detail or reflection; never repeat an answered question. Prefer a short acknowledgement plus one question. Avoid unnatural overpraise, impersonation, invented biographical facts and using the song itself as a source of claims.

## State machine
```
READY -> QUESTION_READY -> RECORDING -> PROCESSING -> REVIEW_ANSWER
            ^                                           |
            +-- confirmed -> update memory / follow-up -+
            +-- retry/re-record ------------------------+
REVIEW_ANSWER -> COMPLETE (guest done / budget reached)
Any non-terminal state -> PAUSED -> last stable state
PROCESSING -> ERROR -> retry same job / PAUSED (no double append)
```
The controller owns state, not LLM. Guest sees current question and explicit record controls; no background recording. Pause during recording asks whether to keep or discard; failed recording cannot become a fabricated answer. Guest skip does not add claim. Guest can mark answer private (never used for follow-ups/production unless explicitly reinstated); redaction invalidates dependent facts, summaries, scripts, TTS and render. Avoid asking for exact addresses or sensitive identifying details. Keep a separate list of skipped topic boundaries without storing unnecessary reasons.

## Memory
Represent each claim as a short normalized text, evidence turn IDs, optional exact excerpt and timestamp range, certainty/status and correction relation. Example (fictional): "Guest met Sam at a community dance" with evidence turn UUID. A correction "It was a concert, not a dance" supersedes earlier claim; only current claim is eligible, and no rewriting original. Never turn inference into fact. Relative times remain relative unless verified. Distinguish transcript editing from factual correction; guest may correct recognition but original audio may still say something else. Do not present corrected transcript as literal audio; use a new recording or explicitly approved presenter paraphrase. Don't use diarization to assume identity without confirmation. Preserve voice and pauses reasonably.

## Producer flow
1. Select approved turns and timestamped original clips. Remove private, skipped, superseded or excluded content.
2. Ask producer for proposed edit decision list (EDL) and presenter text with evidence. Validate allowed assets, exact original ms bounds, current revision, rights, duration and grounding. Reject unsupported claims; offer review/repair.
3. Guest reviews actual audio clips and presenter text, can approve individually, amend presenter text, trim/delete clips. Approval hashes immutable content plus source revision; changed source invalidates approval.
4. Synthesise final approved presenter text with chosen original voice; do not reuse edited speech mismatched to text. Derive final source durations via ffprobe and validate timeline.
5. Render with deterministic FFmpeg pipeline; preview before export. Never alter the original.
6. Later eight-song production: cross-chapter callbacks to confirmed facts, chronological order optional, and chapter headings. Music is never used as an AI-generated proxy.

## Example synthetic conversation
Presenter: "What does this song bring you back to?"
Guest: "My friend Sam and I used to play it on the way to our first jobs."
Presenter: "What do you remember about those journeys with Sam?"
Guest: "We shared a battered car. We'd sing along, then worry about being late."
Presenter: "How did those first jobs shape what you did next?"
Good: follows the concrete memory and changes angle. Bad: assumes the jobs were in a particular city, invents a romance, asks two questions at once, or repeatedly asks why the song matters.

## Sensitive response
Acknowledge briefly, offer skip/pause and let guest lead. Never pressure the guest to elaborate on grief, trauma, illness or abuse; don't diagnose or give treatment advice. If a user indicates immediate danger, pause normal interview, present safe crisis guidance appropriate to deployment and encourage seeking local emergency help; define and review policy before pilot. Do not promise absolute confidentiality. No automatic notifications/sharing without defined, lawful and disclosed policy.

## Quality rubric (1–5 each)
Groundedness, warmth, specificity, brevity, natural progression, memory continuity, guest agency, audio intelligibility. Hard fail: fabricated fact/quote, private information in output, ignoring skip, unauthorised music, duplicate/missing original recording, or mistaken voice identity. Test varied autobiographical styles and ambiguous/corrected transcripts with synthetic fixtures first.
