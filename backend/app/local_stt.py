"""Local-only speech recognition, explicitly loaded outside the mock router."""

import asyncio
import math
from pathlib import Path
from typing import Protocol
from uuid import UUID

from app.audio import decode_pcm
from app.providers import Segment, Speech, Transcript
from app.routing import ProviderFailure
from app.store import Store

MODEL = Path(__file__).resolve().parents[2] / "models/faster-whisper-base.en"


class Engine(Protocol):
    def transcribe(self, pcm: bytes, duration_ms: int) -> Transcript: ...


def aligned(words, duration_ms: int) -> Transcript:
    result = []
    previous = 0
    for word in words:
        if not all(math.isfinite(v) for v in (word.start, word.end)):
            raise ProviderFailure("schema")
        start, end = round(word.start * 1000), round(word.end * 1000)
        if (
            start < previous
            or end <= start
            or end > duration_ms
            or not word.word.strip()
        ):
            raise ProviderFailure("schema")
        result.append(Segment(start_ms=start, end_ms=end, text=word.word.strip()))
        previous = end
    if not result:
        raise ProviderFailure("schema")
    return Transcript(
        segments=tuple(result),
        label="Local speech recognition. Check words and timing.",
    )


class WhisperCPU:
    def __init__(self):
        if not all(
            (MODEL / name).is_file()
            for name in ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
        ):
            raise ProviderFailure("busy")
        from faster_whisper import WhisperModel

        self.model = WhisperModel(
            str(MODEL),
            device="cpu",
            compute_type="int8",
            cpu_threads=6,
            num_workers=1,
            local_files_only=True,
        )

    def transcribe(self, pcm: bytes, duration_ms: int) -> Transcript:
        import numpy as np

        samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
        segments, _ = self.model.transcribe(
            samples,
            language="en",
            task="transcribe",
            word_timestamps=True,
            beam_size=3,
            temperature=0,
            condition_on_previous_text=False,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 150},
        )
        return aligned((w for s in segments for w in (s.words or [])), duration_ms)


class LocalSTT:
    def __init__(self, store: Store, project: UUID, engine: Engine):
        self.store = store
        self.pid = str(project)
        self.engine = engine

    def check(self, req: Speech) -> str:
        with self.store.transaction() as db:
            row = db.execute(
                """SELECT r.mime FROM recordings r JOIN projects p ON p.id=r.project
                WHERE r.project=? AND r.asset=? AND r.duration=? AND r.revision=p.revision
                AND p.recording=1 AND p.consent_version='local-v1'
                AND NOT EXISTS (SELECT 1 FROM turns WHERE asset=r.asset AND private=1)""",
                (self.pid, str(req.asset), req.duration_ms),
            ).fetchone()
        if not row:
            raise ProviderFailure("privacy")
        return row[0]

    def run(self, req: Speech) -> Transcript:
        mime = self.check(req)
        data = self.store.read(self.pid, str(req.asset))
        pcm = decode_pcm(data, mime)
        if len(pcm) // 32 != req.duration_ms:
            raise ProviderFailure("schema")
        result = self.engine.transcribe(pcm, req.duration_ms)
        self.check(req)
        return result

    async def transcribe(self, request: Speech) -> Transcript:
        try:
            async with asyncio.timeout(45):
                return await asyncio.to_thread(self.run, request)
        except TimeoutError:
            raise ProviderFailure("timeout") from None
        except (KeyError, ValueError, RuntimeError, OSError):
            raise ProviderFailure("busy") from None
