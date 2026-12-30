# Architecture decision log

| ID | Status | Decision and rationale |
|---|---|---|
| D01 | User requirement | Broad audience, songs anchor life stories, guest's real voice plus AI presenter, licensed real music when authorised. End user free of AI subscription. |
| D02 | Proposed | Flutter + Python FastAPI; existing user's Flutter/VS Code experience and Python audio ecosystem; reconsider only with evidence. |
| D03 | Proposed | Windows Chrome POC first, mobile later, manual push-to-record; avoids native setup and streaming complexity. |
| D04 | Proposed | SQLite/filesystem, no Docker/cloud mandatory; simple local dev and data containment. |
| D05 | Proposed | Modular speech pipeline and provider ports, deterministic mock first, Ollama/Faster Whisper/local TTS candidates; benchmark and validate licences, hardware before pins. |
| D06 | Proposed | Local-only defaults, per-run token and loopback origin control, no subscription OAuth reuse; cloud opt-in per policy only. |
| D07 | Proposed | Separate interview controller, producer and deterministic FFmpeg; preserve original guest recordings and evidence. |
| D08 | Hard constraint | Real music not included until actual rights and authorised supplied assets verified; independent brand, no protected theme/voice imitation. |
| D09 | Proposed | Adult beta, English first; approved preview before render and delivery. |
| D10 | Open | Actual voice/model licence and Windows machine specs, local latency/quality. |
| D11 | Open | Music rights/catalogue availability, terms, territory, costs and downloads vs streaming. |
| D12 | Open | Long-term funding and maximum infrastructure budget; realistic free-to-user limits. |
| D13 | Open | Hosting region, legal bases, approved cloud processors, retention and age policy for release. |
| D14 | Open | Name/brand clearance, monetisation, accessibility expansion, future voice style selection. |

Record new decision with date, options, choice, evidence, consequences and impacted tickets. Proposed design choices are not final commitments.

## D10 evaluation scope, 30 December 2026

The owner approved evaluating the llama.cpp Windows CPU runtime and official Qwen3 1.7B Q8_0 GGUF for P1-01. The first test uses fixed fictional text on loopback, six threads, one slot and a 2048 token context. Ollama remains a possible alternative. The CPU build can be isolated in the project without a persistent service. Model selection and approval for guest use remain open. Mock operation stays the default. No STT, TTS or external processing approval is implied.

## D10 transcription evaluation, 30 December 2026

The owner approved Faster Whisper with the English base model. Retain the local CPU adapter for P1-04 integration based on the synthetic WAV and WebM results in PROGRESS.md. Keep the mock default. Word timestamps are estimates for review. No approval for remote transcription or a new presenter model is implied.

## D10 British presenter audition, 30 December 2026

Approved for local evaluation only. Used the [Kokoro ONNX conversion](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX) and its eight British styles. The conversion and [original model card](https://huggingface.co/hexgrad/Kokoro-82M) list Apache-2.0. This evaluation uses the existing ONNX runtime with fixed reviewed pronunciations. Voice choice, dynamic phonemization and distribution review remain open. No new copyleft dependency added.
On 30 December 2026 the owner chose Lily and Lewis as the initial female and male options. Retain all other British voices for later evaluation. Store a fixed choice per project.
