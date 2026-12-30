import io
import wave

import pytest
from app.render import produce
from fastapi import BackgroundTasks
from test_production import recorded


@pytest.mark.anyio
async def test_render(client, api):
    base = await recorded(client)
    url = base + "/programme"
    proposal = (await client.post(url)).json()
    body = {"digest": proposal["digest"]}
    assert (await client.post(url + "/render", json=body)).status_code == 409
    await client.post(url + "/approve", json=body)
    assert (
        await client.post(url + "/render", json={**body, "music": "external"})
    ).status_code == 422
    result = await client.post(url + "/render", json=body)
    assert result.status_code == 202
    job = result.json()["job"]
    assert (await client.get("/v1/jobs/" + job)).json()["state"] == "SUCCEEDED"
    assert (await client.post(url + "/render", json=body)).json()["job"] == job
    data = (await client.get(url + "/preview")).content
    with wave.open(io.BytesIO(data)) as wav:
        assert (wav.getnchannels(), wav.getframerate(), wav.getnframes()) == (
            2,
            48000,
            120000,
        )
        assert wav.readframes(12000) != wav.readframes(12000)
    await client.patch(
        base + "/turns/" + proposal["timeline"]["clips"][0]["turn"],
        json={"revision": 5, "action": "redact"},
    )
    assert (await client.get(url + "/preview")).status_code == 409


@pytest.mark.anyio
async def test_cancel(client, api, monkeypatch):
    base = await recorded(client)
    url = base + "/programme"
    body = {"digest": (await client.post(url)).json()["digest"]}
    await client.post(url + "/approve", json=body)
    monkeypatch.setattr(BackgroundTasks, "add_task", lambda *args: None)
    job = (await client.post(url + "/render", json=body)).json()["job"]
    await client.post("/v1/jobs/" + job + "/cancel")
    await produce(api.state.jobs, base.split("/")[-1], body["digest"], job)
    assert (await client.get(url + "/preview")).status_code == 409
    assert not list(api.state.store.root.rglob("*.part"))
