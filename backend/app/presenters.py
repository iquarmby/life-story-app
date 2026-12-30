"""Fixed synthetic prompts only. Never accept audio paths or speech text from the client."""

import hashlib
import io
import wave
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Response

Presenter = Literal["bf_lily", "bm_lewis"]
ROOT = Path(__file__).resolve().parents[2] / "runtime/presenters"
SAMPLE = "Welcome to Life in Eight Songs."
QUESTIONS = (
    "What does this song bring you back to?",
    "What detail stands out when you think about that?",
    "What does that memory mean to you today?",
)
router = APIRouter()


def path(voice: Presenter, text: str) -> Path:
    if voice not in ("bf_lily", "bm_lewis") or text not in (SAMPLE, *QUESTIONS):
        raise ValueError("Unknown presenter line")
    return ROOT / f"{voice}-{hashlib.sha256(text.encode()).hexdigest()}.wav"


def read_line(voice: Presenter, text: str) -> tuple[bytes, int]:
    source = path(voice, text)
    if source.is_symlink() or source.stat().st_size > 1441000:
        raise ValueError("Invalid presenter audio")
    data = source.read_bytes()
    with wave.open(io.BytesIO(data)) as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (
            24000,
            1,
            2,
        ):
            raise ValueError("Unexpected format")
        return data, round(wav.getnframes() / 24)


@router.get("/v1/projects/presenters/{voice}/{index}")
def prompt(voice: Presenter, index: int):
    if not 0 <= index <= len(QUESTIONS):
        raise HTTPException(404, "Unknown line")
    try:
        data, _ = read_line(voice, (SAMPLE, *QUESTIONS)[index])
    except (OSError, ValueError, EOFError, wave.Error):
        raise HTTPException(503, "Presenter audio unavailable") from None
    return Response(data, media_type="audio/wav")
