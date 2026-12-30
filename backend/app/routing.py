"""Bounded mock-only dispatch. No configurable URLs or billed providers."""

import asyncio
from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from app.providers import (
    LanguageModel,
    Mock,
    Prompt,
    Question,
    Speech,
    SpeechToText,
    TextToSpeech,
    Tone,
    Transcript,
    Voice,
)


class ProviderFailure(Exception):
    def __init__(
        self,
        code: Literal[
            "timeout", "quota", "schema", "privacy", "auth", "busy", "exhausted"
        ],
    ):
        self.code = code
        super().__init__(code)


class Adapter(LanguageModel, SpeechToText, TextToSpeech):
    pass


@dataclass(frozen=True)
class Candidate:
    adapter: Adapter
    destination: str = "mock"
    cost: int = 0


class Router:
    def __init__(self, candidates=None, seconds: float = 45, attempts: int = 3):
        self.candidates = (
            (Candidate(Mock()),) if candidates is None else tuple(candidates)
        )
        self.seconds = min(seconds, 45)
        self.attempts = min(attempts, 3)

    async def dispatch(self, method, request, schema):
        remaining = self.attempts
        deadline = asyncio.get_running_loop().time() + self.seconds
        last = "exhausted"
        for candidate in self.candidates:
            if candidate.destination != "mock" or candidate.cost != 0:
                continue
            for _ in range(2):
                if remaining <= 0:
                    raise ProviderFailure(last)
                if asyncio.get_running_loop().time() >= deadline:
                    raise ProviderFailure("timeout")
                remaining -= 1
                try:
                    budget = asyncio.timeout_at(deadline)
                    async with budget:
                        raw = await getattr(candidate.adapter, method)(request)
                    result = schema.model_validate(raw)
                    if isinstance(result, Question):
                        if not set(result.evidence_turn_ids).issubset(request.evidence):
                            raise ProviderFailure("privacy")
                        expected = (
                            "first_question"
                            if request.question_index == 0
                            else (
                                "finish_song" if request.question_index >= 3 else "ask"
                            )
                        )
                        if result.action != expected or result.spoken_text.count(
                            "?"
                        ) != int(expected != "finish_song"):
                            raise ProviderFailure("schema")
                    if isinstance(result, Transcript):
                        end = 0
                        for segment in result.segments:
                            if (
                                segment.start_ms < end
                                or segment.end_ms > request.duration_ms
                            ):
                                raise ProviderFailure("schema")
                            end = segment.end_ms
                        if not end:
                            raise ProviderFailure("schema")
                    return result
                except TimeoutError:
                    if budget.expired():
                        raise ProviderFailure("timeout") from None
                    last = "timeout"
                except ValidationError:
                    last = "schema"
                except ProviderFailure as exc:
                    if exc.code in ("privacy", "auth"):
                        raise
                    last = exc.code
                    if last == "quota":
                        break
        raise ProviderFailure(last)

    async def generate(self, request: Prompt) -> Question:
        return await self.dispatch("generate", request, Question)

    async def transcribe(self, request: Speech) -> Transcript:
        return await self.dispatch("transcribe", request, Transcript)

    async def synthesize(self, request: Voice) -> Tone:
        return await self.dispatch("synthesize", request, Tone)
