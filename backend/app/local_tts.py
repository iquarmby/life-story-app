"""Opt-in Kokoro evaluation. Only pre-reviewed presenter lines can be spoken."""

import asyncio
import io
import json
import wave
from pathlib import Path
from typing import Protocol

from app.providers import PresenterAudio, Voice
from app.routing import ProviderFailure

ROOT = Path(__file__).resolve().parents[2] / "models/kokoro"
VOICES = (
    "bf_alice",
    "bf_emma",
    "bf_isabella",
    "bf_lily",
    "bm_daniel",
    "bm_fable",
    "bm_george",
    "bm_lewis",
)
LINES = {
    "Welcome to Life in Eight Songs.": "wˈɛlkəm tə lˈIf ɪn ˈAt sˈɒŋz.",
    "Take your time. What does this song bring you back to?": "tˈAk jɔː tˈIm. wɒt dəz ðɪs sˈɒŋ bɹˈɪŋ juː bˈæk tuː?",
    "What detail stands out when you think about that?": "wɒt dˈiːtAl stˈændz ˈWt wɛn juː θˈɪŋk əbˈWt ðæt?",
    "What does this song bring you back to?": "wɒt dəz ðɪs sˈɒŋ bɹˈɪŋ juː bˈæk tuː?",
    "What does that memory mean to you today?": "wɒt dəz ðæt mˈɛməɹi mˈiːn tə juː tədˈA?",
    "Thank you for taking part.": "θˈæŋk juː fə tˈAkɪŋ pˈɑːt.",
}


class Engine(Protocol):
    def render(self, voice: str, phones: str) -> bytes: ...


class KokoroCPU:
    def __init__(self):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(ROOT / "onnx/model.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self.vocab = json.loads((ROOT / "tokenizer.json").read_text(encoding="utf-8"))[
            "model"
        ]["vocab"]

    def render(self, voice: str, phones: str) -> bytes:
        import numpy as np

        if voice not in VOICES or phones not in LINES.values():
            raise ProviderFailure("privacy")
        tokens = [self.vocab[c] for c in phones]
        styles = np.fromfile(ROOT / "voices" / (voice + ".bin"), dtype="<f4").reshape(
            510, 256
        )
        inputs = {
            "input_ids": np.array([[0, *tokens, 0]], dtype=np.int64),
            "style": styles[len(tokens) : len(tokens) + 1],
            "speed": np.array([1.0], dtype=np.float32),
        }
        signal = self.session.run(None, inputs)[0].reshape(-1)
        if not 2400 <= signal.size <= 24000 * 30 or not np.isfinite(signal).all():
            raise ProviderFailure("schema")
        peak = float(np.max(np.abs(signal)))
        if peak < 0.001:
            raise ProviderFailure("schema")
        pcm = (signal * (0.85 * 32767 / peak)).astype("<i2")
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out:
            out.setparams((1, 2, 24000, 0, "NONE", ""))
            out.writeframes(pcm.tobytes())
        return buf.getvalue()


class LocalPresenter:
    def __init__(self, engine: Engine, voice: str):
        if voice not in VOICES:
            raise ProviderFailure("privacy")
        self._voice = voice
        self._engine = engine

    async def synthesize(self, request: Voice) -> PresenterAudio:
        phones = LINES.get(request.text)
        if phones is None:
            raise ProviderFailure("privacy")
        try:
            async with asyncio.timeout(45):
                wav = await asyncio.to_thread(self._engine.render, self._voice, phones)
        except (
            Exception
        ):  # Text-only fallback on inference failure, including timeouts.
            return PresenterAudio(text=request.text, voice=self._voice, wav=None)
        return PresenterAudio(text=request.text, voice=self._voice, wav=wav)
