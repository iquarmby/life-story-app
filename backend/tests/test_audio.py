import io
import wave
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app import audio


def fixture():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as writer:
        writer.setparams((1, 2, 16000, 0, "NONE", ""))
        writer.writeframes(b"\x00\x02\x00\xfe" * 8000)
    return buf.getvalue()


def test_formats(monkeypatch):
    wav = fixture()
    webm = audio.tool(
        "ffmpeg", wav, ["-i", "pipe:0", "-c:a", "libopus", "-f", "webm", "pipe:1"]
    )
    assert 990 <= audio.inspect_audio(webm, "audio/webm") <= 1010
    for data, mime in [
        (wav, "audio/webm"),
        (b"junk", "audio/wav"),
        (wav[:20], "audio/wav"),
    ]:
        with pytest.raises(HTTPException) as error:
            audio.inspect_audio(data, mime)
        assert error.value.status_code == 415
    monkeypatch.setattr(audio, "SECONDS", 0)
    with pytest.raises(HTTPException) as error:
        audio.inspect_audio(wav, "audio/wav")
    assert error.value.status_code == 413


@pytest.mark.anyio
async def test_upload(client, api, monkeypatch):
    client.headers["Idempotency-Key"] = str(uuid4())
    pid = (
        await client.post("/v1/projects", json={"name": "Demo", "recording": True})
    ).json()["id"]
    url = "/v1/projects/" + pid

    async def send(data, revision=2):
        return await client.post(
            url + "/recordings",
            data={"revision": revision},
            files={"audio": ("../ignored.wav", data, "audio/wav")},
        )

    wav = fixture()
    assert (await send(wav, 1)).status_code == 403
    await client.put(
        url + "/song", json={"revision": 1, "title": "Song", "artist": "Fixture"}
    )
    result = (await send(wav)).json()
    assert result["duration_ms"] == 1000
    assert (await send(wav)).json() == result
    assert (await send(wav[:-4])).status_code == 409
    assert api.state.store.read(pid, result["asset"]) == wav
    client.headers["Idempotency-Key"] = str(uuid4())
    monkeypatch.setattr(audio, "LIMIT", 20)
    assert (await send(wav)).status_code == 413
