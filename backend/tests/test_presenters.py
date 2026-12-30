import io
import wave
from uuid import uuid4

import pytest
from app import presenters
from app.main import create_app
from app.projects import fetch
from test_production import recorded


@pytest.mark.anyio
@pytest.mark.parametrize("voice", ["bf_lily", "bm_lewis"])
async def test_choice(client, voice):
    headers = {"Idempotency-Key": str(uuid4())}
    body = {"name": "Fixture", "recording": True, "voice": voice}
    project = (await client.post("/v1/projects", headers=headers, json=body)).json()
    pid = project["id"]
    with create_app().state.store.transaction() as db:
        assert fetch(db, pid)["voice"] == voice
    assert (await client.get("/v1/projects/" + pid)).json()["voice"] == voice
    body["voice"] = "bf_emma"
    assert (
        await client.post("/v1/projects", headers=headers, json=body)
    ).status_code == 422
    assert (await client.get("/v1/projects/presenters/bf_emma/0")).status_code == 422


@pytest.mark.anyio
async def test_selected_audio(client, api, monkeypatch, tmp_path):
    monkeypatch.setattr(presenters, "ROOT", tmp_path)
    url = await recorded(client)
    with api.state.store.transaction() as db:
        db.execute("UPDATE projects SET voice='bm_lewis'")
    for text in (presenters.SAMPLE, *presenters.QUESTIONS):
        with wave.open(str(presenters.path("bm_lewis", text)), "wb") as out:
            out.setparams((1, 2, 24000, 0, "NONE", ""))
            out.writeframes(b"\x00\x01\x00\xff" * 6000)
    assert (await client.get("/v1/projects/presenters/bm_lewis/0")).content.startswith(
        b"RIFF"
    )
    assert (await client.get("/v1/projects/presenters/bf_lily/0")).status_code == 503
    url += "/programme"
    digest = (await client.post(url)).json()["digest"]
    await client.post(url + "/approve", json={"digest": digest})
    await client.post(url + "/render", json={"digest": digest})
    with wave.open(io.BytesIO((await client.get(url + "/preview")).content)) as wav:
        assert wav.getnframes() == 3 * 48000
    path = presenters.path("bm_lewis", presenters.QUESTIONS[0])
    path.write_bytes(path.read_bytes()[:-2] + b"\x00\x00")
    assert (await client.get(url + "/preview")).status_code == 409
