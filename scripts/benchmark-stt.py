"""Offline, temporary project. Measures word accuracy and phrase onset error."""

import asyncio
import base64
import io
import os
import re
import socket
import subprocess
import tempfile
import time
import wave
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4

import httpx
import numpy as np
from app.audio import decode_pcm, tool
from app.config import ORIGIN
from app.local_stt import LocalSTT, WhisperCPU
from app.main import create_app
from app.providers import Speech

REFERENCE = (
    "the red train arrives at the station a small boat crosses the river".split()
)


def distance(actual):
    row = list(range(len(actual) + 1))
    for i, word in enumerate(REFERENCE, 1):
        next_row = [i]
        for j, other in enumerate(actual, 1):
            next_row.append(
                min(next_row[-1] + 1, row[j] + 1, row[j - 1] + (word != other))
            )
        row = next_row
    return row[-1]


def fixture():
    output = subprocess.check_output(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(Path(__file__).with_name("fixture-stt.ps1")),
        ]
    )
    pcm = bytearray(bytes(32000))
    onsets = []
    for line in output.splitlines():
        clip = decode_pcm(base64.b64decode(line), "audio/wav")
        samples = np.frombuffer(clip, dtype="<i2").astype(np.int32)
        onset = int(np.flatnonzero(np.abs(samples) > 300)[0])
        onsets.append(round((len(pcm) // 2 + onset) / 16))
        pcm.extend(clip)
        pcm.extend(bytes(48000))
    assert len(onsets) == 2
    buf = io.BytesIO()
    with wave.open(buf, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", ""))
        f.writeframes(pcm)
    wav = buf.getvalue()
    webm = tool(
        "ffmpeg", wav, ["-i", "pipe:0", "-c:a", "libopus", "-f", "webm", "pipe:1"]
    )
    return onsets, [("wav", wav), ("webm", webm)]


async def benchmark():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    onsets, clips = fixture()
    print("Source phrase onsets (ms)", onsets, flush=True)
    started = time.perf_counter()
    engine = WhisperCPU()
    print(
        f"Load {time.perf_counter() - started:.2f}s {engine.model.model.compute_type}",
        flush=True,
    )
    api = create_app()
    failed = False
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api),
        base_url="http://127.0.0.1:8000",
        headers={
            "Origin": ORIGIN,
            "Authorization": "Bearer " + api.state.token,
            "Idempotency-Key": str(uuid4()),
        },
    ) as client:
        pid = (
            await client.post(
                "/v1/projects", json={"name": "Calibration", "recording": True}
            )
        ).json()["id"]
        url = "/v1/projects/" + pid
        await client.put(
            url + "/song",
            json={"title": "Calibration", "artist": "Fixture", "revision": 1},
        )
        recognizer = LocalSTT(api.state.store, UUID(pid), engine)
        for fmt, data in clips:
            response = await client.post(
                url + "/recordings",
                headers={"Idempotency-Key": str(uuid4())},
                data={"revision": 2},
                files={"audio": ("test." + fmt, data, "audio/" + fmt)},
            )
            response.raise_for_status()
            req = Speech.model_validate(response.json())
            for i in range(2):
                start = time.perf_counter()
                result = await recognizer.transcribe(req)
                elapsed = time.perf_counter() - start
                words = result.segments
                text = " ".join(w.text for w in words)
                actual = re.findall("[a-z]+", text.lower())
                errors = distance(actual)
                begins = [
                    w.start_ms
                    for j, w in enumerate(words)
                    if j == 0 or w.start_ms - words[j - 1].end_ms >= 700
                ]
                offsets = [a - b for a, b in zip(begins, onsets)]
                print(
                    f"{fmt} {i + 1}: {req.duration_ms}ms in {elapsed:.2f}s, WER {errors / len(REFERENCE):.1%}, offsets {offsets} ms, {text}",
                    flush=True,
                )
                failed |= (
                    len(begins) != 2 or any(abs(v) > 350 for v in offsets) or errors > 1
                )
            assert api.state.store.read(pid, str(req.asset)) == data
        assert (await client.delete(url)).status_code == 200
    if failed:
        raise SystemExit("Review recognition or timing errors")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ["DATA_DIR"] = folder
        loop = asyncio.new_event_loop()
        try:
            with (
                patch.object(
                    socket.socket,
                    "connect",
                    side_effect=AssertionError("Network disabled"),
                ),
                patch.object(
                    socket, "getaddrinfo", side_effect=AssertionError("DNS disabled")
                ),
            ):
                loop.run_until_complete(benchmark())
        finally:
            loop.close()
