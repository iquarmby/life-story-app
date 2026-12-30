"""Local fixture contracts. No adapter infers words from audio."""

import io
from app.presenters import QUESTIONS
import math
import struct
import wave
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Prompt(Contract):
    question_index: int = Field(ge=0, le=5)
    evidence: tuple[UUID, ...] = ()


class Question(Contract):
    action: Literal["first_question", "ask", "finish_song"]
    spoken_text: str = Field(min_length=1, max_length=300)
    evidence_turn_ids: tuple[UUID, ...] = ()
    topic: str
    reason_code: Literal["opener", "follow_up", "budget"]


class Speech(Contract):
    asset: UUID
    duration_ms: int = Field(gt=0, le=600000)


class Segment(Contract):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)
    text: str

    @model_validator(mode="after")
    def ordered(self):
        if self.start_ms >= self.end_ms:
            raise ValueError("Invalid range")
        return self


class Transcript(Contract):
    segments: tuple[Segment, ...]
    label: Literal[
        "Timing fixture only. No speech recognition.",
        "Local speech recognition. Check words and timing.",
    ] = "Timing fixture only. No speech recognition."


class Voice(Contract):
    text: str = Field(min_length=1, max_length=300)


class PresenterAudio(Contract):
    model_config = ConfigDict(ser_json_bytes="base64", val_json_bytes="base64")
    text: str
    voice: str
    wav: bytes | None


class Tone(Contract):
    model_config = ConfigDict(ser_json_bytes="base64", val_json_bytes="base64")
    label: Literal["Test tone. No presenter speech."] = (
        "Test tone. No presenter speech."
    )
    wav: bytes


class LanguageModel(Protocol):
    async def generate(self, request: Prompt) -> Question: ...


class SpeechToText(Protocol):
    async def transcribe(self, request: Speech) -> Transcript: ...


class TextToSpeech(Protocol):
    async def synthesize(self, request: Voice) -> Tone | PresenterAudio: ...


class Mock:
    async def generate(self, request: Prompt) -> Question:
        questions = QUESTIONS
        i = request.question_index
        if i >= len(questions):
            return Question(
                action="finish_song",
                spoken_text="Thank you for taking part.",
                topic="closing",
                reason_code="budget",
            )
        return Question(
            action="ask" if i else "first_question",
            spoken_text=questions[i],
            evidence_turn_ids=request.evidence[-1:] if i else (),
            topic="memory",
            reason_code="follow_up" if i else "opener",
        )

    async def transcribe(self, request: Speech) -> Transcript:
        return Transcript(
            segments=(Segment(start_ms=0, end_ms=request.duration_ms, text=""),)
        )

    async def synthesize(self, request: Voice) -> Tone:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", ""))
            out.writeframes(
                b"".join(
                    struct.pack("<h", round(2000 * math.sin(i * math.pi / 20)))
                    for i in range(4000)
                )
            )
        return Tone(wav=buf.getvalue())
