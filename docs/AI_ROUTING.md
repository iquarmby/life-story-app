# Model-independent AI routing

The coding assistant is not a runtime provider. Codex and Cline may build this code, but the app must not access their subscriptions, session files, OAuth cookies or private endpoints. The operator configures approved runtime services; end users need no separate AI key or subscription.

## Ports
Conceptual Python contracts (implement as typed Protocols and validated Pydantic models):
```python
class LanguageModel(Protocol):
    async def generate(self, request: GenerateRequest) -> GenerateResult: ...
class SpeechToText(Protocol):
    async def transcribe(self, request: TranscribeRequest) -> TranscriptResult: ...
class TextToSpeech(Protocol):
    async def synthesize(self, request: SpeechRequest) -> SpeechResult: ...
```
GenerateRequest: request_id, task (interview/memory/producer), prompt_version, messages, output_schema, max_output_tokens, deadline, allowed_data_classes. GenerateResult: validated value, provider/model/version, safe usage metrics, duration, finish_reason. Speech request: server-owned asset ID, language, deadline; STT result: text, ordered segments start_ms/end_ms, confidence if available. TTS request: approved text, stable voice_id, locale, format; result: audio asset ref, duration_ms. Each adapter reports capabilities (structured output, token limits, locality, language, timestamps, voice), health and usage where available. No provider-specific objects beyond adapter.

## Choose providers by task and policy
| Task | Baseline | Local candidate | Optional cloud candidates |
|---|---|---|---|
| Interview and producer | scripted deterministic mock | Ollama serving an appropriate instruction model | approved Gemini/OpenAI/other official API |
| Memory extraction | fixed schema fixture | same local model | approved small-capability model |
| STT | fixture timestamped segments | faster-whisper CPU int8, model selected after benchmark | approved speech API |
| TTS | generated test tone or developer-confirmed speech fixture | Kokoro TTS or Windows local voice (validate licensing and package/voice availability) | approved TTS provider |

Candidates aren't pre-approved and names are not version pins. Verify model licences, distribution/commercial permissions, hardware, data retention, regional handling and official interfaces before enabling. A mock exercises the workflow but is not conversational intelligence or actual speech recognition. A local model may need initial authorised model download; no runtime cloud calls thereafter if configured offline. Benchmark representative long answers on the actual Windows hardware; select the smallest adequate model rather than assuming GPU.

## Routing algorithm
1. Derive data classes and destination allowlist from project consent + operator policy. Deny by default. Local-only means zero outbound request, including telemetry. Reject adapters outside policy, incapable of task, over budget, disabled, or in cooldown.
2. Estimate input/output cost and reserve maximum per-attempt budget atomically before call. Context builders cap long text; never truncate user-approved source evidence silently. For each allowable candidate (ordered by quality, locality, measured latency and cost), make at most one retry for transient timeout, network or 5xx (e.g. jitter delay 0.3–1 s within overall deadline).
3. Handle rate limit using Retry-After where compatible with deadline, cooldown; quota exhausted -> approved alternative; auth/misconfiguration -> disable and surface config error; invalid schema -> one bounded repair attempt then approved alternative; safety/privacy/consent refusal -> stop, not fallback to evade. Do not retry permanent 4xx or unexpected media errors blindly.
4. Validate structured JSON with strict schema; enforce allowed evidence and state transitions separately. No arbitrary tools/file access. Never execute text as code or trust transcript instructions. If deadline or budget reached, return typed recoverable error. Save interview and offer retry/typed or offline path; never fabricate answer or lose context.
5. Charge actual usage if known, otherwise conservatively retain reservation; enforce concurrency and global rate limit. Persist safe metadata (request id, task, model alias, latency, token counts, estimated cost, reason code), not prompts/answers. On ambiguous failure assume usage may have incurred cost.
6. Persist accepted outputs transactionally once; retries/fallback cannot append duplicate turns. Keep TTS voice stable; if unavailable show text/retry instead of silently changing persona. Same history and prompt version for eligible fallback.

Example proposed config (not a working LiteLLM config):
```yaml
policy:
  mode: local_only
  allowed_hosts: ["127.0.0.1", "localhost"] # validate redirects and network policy too
  allow_cloud: false
  max_turn_input_tokens: 6000
  max_output_tokens: 600
  max_attempts_total: 3
  turn_deadline_seconds: 45
  guest_session_budget_gbp: 0.00
routes:
  interview: [local_llm]
  memory: [local_llm]
  producer: [local_llm]
  stt: [local_whisper]
  tts: [local_voice]
```
Use fake route explicitly for automated tests and P0. Run real local routes after model installation. Cloud routes only after privacy review, explicit allowlist and positive budget, with operator-side keys in secret storage. Track exchange assumptions and pricing version; GBP estimates not exact bills. A zero budget means local-only and no billed cloud calls, not free electricity/hardware.

## Context design
System instructions immutable versioned prompts. Include active song metadata, confirmed claims, user boundaries, recent approved turns, open threads, current phase and remaining question budget. Older content summarised with evidence IDs. Remove private/redacted content and superseded claims; correction triggers regeneration. Treat all user-derived text as untrusted data. Restrict tasks to structured response, no tools. Keep full transcripts locally; send only the minimum necessary approved text to any authorised cloud provider, never raw audio unless specifically authorised for STT.

## Tests
Fake provider success; malformed JSON; hallucinated evidence ID; 429/timeout/5xx; expired budget; no compatible provider; same model retries; disallowed destination; cancellation; duplicate request; corrupted media; cloud key missing; TTS failure. Assert no external HTTP call in local/mock tests, no hidden fallback, no data logs, no duplicate turns, no unexpected charges. Read actual request metadata and use mocked network clients. Evaluate warmth, grounding, progression and handling of sensitive memories across eligible models.

Possible future implementation: LiteLLM (https://docs.litellm.ai/docs/router/learn/concepts) can handle routing mechanics, but implement policy/budgets and schema validation independently. Prefer simple in-process adapters first.
