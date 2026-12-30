# Privacy, security and guest agency

Proposed requirements, not legal advice or a compliance certification. Personal life interviews may include extremely sensitive information about the guest and identifiable third parties. UK launch requires a documented data protection assessment and appropriate legal review. Start with adult volunteers only.

## Data inventory and minimum collection
| Data | Purpose | POC location | Default |
|---|---|---|---|
| Guest preferred name, song info | Interview context | local SQLite | collect only necessary info |
| Original voice/audio | Guest's real interview | private local project store | retain until user deletes |
| Transcripts, claims, prompts and EDL | interview continuity and editing | local SQLite | private; no unrelated reuse |
| AI presenter audio, mixed audio | programme | local project store | regenerate/invalidate |
| Safety/skip flags | respect boundaries | local state | minimise detail |
| Usage metrics, job status | reliability/cost | local DB | no content, limited retention |
| Rights records | verify permission | local DB / secure evidence | retain per verified obligations |

Voice recordings are identifiable; not automatically biometric special category data merely because they are audio, but biometric identification features or disclosed health, religion, sexual orientation and other protected characteristics may create heightened obligations. Identify applicable lawful basis and separate special-category condition where relevant before processing; product consent toggles are not a substitute for legal assessment. Consider DPIA before pilot/cloud processing, assess third-party details and cross-border transfers. Provide notices in plain language, controller identity, purposes, providers, retention, rights and contact. No minors until child-access assessment and safeguards.

## Consent and guest controls
- Explicit recording acknowledgement before mic permission, prominent recording indicator, stop/pause always available. No hidden background recording. Explain AI-generated presenter and how text/audio are used.
- Default local-only; external provider requests separately approved based on named recipient, type of data, purpose and terms; no automatic silent consent/fallback. Disclose cloud processing/retention/training before enabling; use approved contracts and jurisdiction. Guest can refuse cloud and keep offline path.
- Granular private/exclude/re-record/skip controls. Private material excluded from prompts, memory, producer and export. Corrections or withdrawals invalidate derived artifacts, jobs and cached speech. Explicit separate approval for sharing; revocable private link in future. No sharing by default.
- Store raw audio locally until project deletion, with clearly explained retention. Proposed production policy for later approval: delete abandoned drafts after 90 days of inactivity with advance notice where feasible; derived render cache expire 30 days unless saved; privacy-safe operational logs 30 days; backups expire within 30 days or clearly stated validated period. Operator must establish actual deletion schedule and backups before launch.
- Delete project: block reads/export/renders immediately, cancel job and revoke links; remove originals, derivatives, transcripts, claims, local drafts, temp files and indexed references; verify no orphan files; track deletion result using minimal non-content receipt. Cloud backups/provider retained data must be handled per contracts; disclose delays and limits, don't claim instant irreversible deletion from backups/downloads. Restore process must reapply deletion tombstones.
- Export guest-owned materials separately, where rights permit. Export deletion controls don't revoke copies already downloaded by recipients.

## Threat model and engineering controls
| Threat | Control/test |
|---|---|
| Localhost cross-origin request | bind loopback; strict CORS/origin; random per-run capability token, no URL query token; verify with hostile-origin test |
| Path traversal / untrusted audio | opaque asset IDs, canonical owned path, server filenames, MIME/probe, reject links, bounded decoder/subprocess, safe argv |
| Guest prompt injection | untrusted data separate from prompt, no tools, validate all output and IDs, strict allowlists |
| Unauthorized asset access | verify owner every operation, including range requests and job IDs; future auth + signed short-lived delivery |
| Logs leaking stories | structured allowlisted metadata only; redact keys/paths/content; disable debug payloads in deployment |
| Provider fallback leakage | enforce privacy policy before every attempt; no remote call in local-only mode; network deny tests |
| API abuse and costs | upload limits, quotas, idempotency, deadline, bounded concurrency, rate limit |
| Data corruption or race | transactions, revision checks, atomic rename, checksums, cancellation and crash recovery |
| Secrets committed | .gitignore, .env.example placeholders, secret scanning, operator-only keys, rotate exposed keys |
| Shared computer | OS account access, app-private directory/permissions; explain local prototype not hardened multi-user, recommend OS disk encryption |
| Unreviewed generated content | provenance graph, explicit approval hash, revalidate current source rev and rights at render/delivery |
| Dependency compromise | reviewed pinned packages, audit updates, SBOM/licence checks before release |

Production blockers: independent authorization tests, encryption in transit/at rest, key management, backup restore and deletion test, rate limits, incident response/notification procedure, contracts and privacy notices, vulnerability scan, age/access design, applicable privacy legal review. Never use customer recordings for training without separate lawful, disclosed arrangement; default no training.

## Official guidance to review
- ICO, data protection by design/default: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default
- ICO, special category data: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/a-guide-to-lawful-basis/special-category-data/
Reviewed 30 Dec 2026; verify guidance before launch.
