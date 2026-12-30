"""Produce an offline British English audition with no project or microphone access."""

import asyncio
import io
import json
import os
import re
import socket
import statistics
import time
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np
from app.audio import decode_pcm
from app.local_stt import WhisperCPU
from app.local_tts import LINES, VOICES, KokoroCPU, LocalPresenter
from app.providers import Voice

OUT = Path(__file__).resolve().parents[1] / "runtime/voices"
TEXTS = list(LINES)[:3]


def words(s):
    return re.findall("[a-z]+", s.lower().replace("8", "eight"))


def errors(reference, hypothesis):
    a, b = words(reference), words(hypothesis)
    row = list(range(len(b) + 1))
    for i, w in enumerate(a, 1):
        new = [i]
        for j, v in enumerate(b, 1):
            new.append(min(row[j] + 1, new[j - 1] + 1, row[j - 1] + int(w != v)))
        row = new
    return row[-1]


async def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    OUT.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    engine = KokoroCPU()
    load = time.perf_counter() - start
    verifier = WhisperCPU()
    print(f"Kokoro startup {load:.2f}s", flush=True)
    rows = []
    for name in VOICES:
        presenter = LocalPresenter(engine, name)
        times = []
        pieces = []
        for line in TEXTS:
            start = time.perf_counter()
            audio = await presenter.synthesize(Voice(text=line))
            times.append(time.perf_counter() - start)
            if not audio.wav:
                raise ValueError("Missing audio")
            with wave.open(io.BytesIO(audio.wav)) as wav:
                assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (
                    24000,
                    1,
                    2,
                )
                raw = wav.readframes(wav.getnframes())
                signal = np.frombuffer(raw, dtype="<i2").astype(np.float64)
                assert (
                    np.max(np.abs(signal)) < 32767 and np.sqrt(np.mean(signal**2)) > 100
                )
                pieces.append(raw)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", ""))
            wav.writeframes(bytes(24000).join(pieces))
        data = buf.getvalue()
        pcm = decode_pcm(data, "audio/wav")
        (OUT / (name + ".wav")).write_bytes(data)
        segments, _ = verifier.model.transcribe(
            np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768,
            language="en",
            beam_size=3,
            temperature=0,
            condition_on_previous_text=False,
        )
        heard = " ".join(s.text.strip() for s in segments)
        count = errors(" ".join(TEXTS), heard)
        row = dict(
            voice=name,
            seconds=round(len(pcm) / 32000, 2),
            median=round(statistics.median(times), 3),
            times=[round(t, 3) for t in times],
            errors=count,
            recognition=heard,
        )
        print(row, flush=True)
        rows.append(row)
    (OUT / "results.json").write_text(
        json.dumps(dict(lines=TEXTS, load=load, rows=rows), indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    try:
        with (
            patch.object(
                socket.socket, "connect", side_effect=AssertionError("Network disabled")
            ),
            patch.object(
                socket, "getaddrinfo", side_effect=AssertionError("DNS disabled")
            ),
        ):
            loop.run_until_complete(main())
    finally:
        loop.close()
