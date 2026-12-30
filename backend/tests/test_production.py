from uuid import uuid4

import pytest
from test_audio import fixture
from test_interview import setup


async def recorded(client):
    pid = await setup(client)
    url = "/v1/projects/" + pid
    await client.post(url + "/session", json={"action": "open", "revision": 2})
    for rev in range(2, 5):
        client.headers["Idempotency-Key"] = str(uuid4())
        r = await client.post(
            url + "/recordings",
            data={"revision": rev},
            files={"audio": ("fixture.wav", fixture(), "audio/wav")},
        )
        asset = r.json()["asset"]
        r = await client.post(
            url + "/session",
            json={
                "action": "confirm",
                "revision": rev,
                "asset": asset,
                "private": rev == 3,
            },
        )
        assert r.status_code == 200
    return url


@pytest.mark.anyio
async def test_review(client):
    base = await recorded(client)
    url = base + "/programme"
    review = (await client.post(url)).json()
    timeline = review["timeline"]
    assert len(timeline["clips"]) == 2
    clip = timeline["clips"][0]
    assert (await client.get(url + "/clips/" + clip["asset"])).content == fixture()
    for field, value in [
        ("asset", str(uuid4())),
        ("turn", str(uuid4())),
        ("end_ms", 2000),
        ("start_ms", -1),
        ("presenter", "Unsupported"),
    ]:
        bad = {**timeline, "clips": [{**clip, field: value}]}
        assert (await client.patch(url, json=bad)).status_code == 422
    approval = {"digest": review["digest"]}
    assert (await client.post(url + "/approve", json=approval)).json()["approved"]
    timeline["clips"].pop()
    edited = (await client.patch(url, json=timeline)).json()
    assert not edited["approved"] and edited["digest"] != review["digest"]
    assert (await client.post(url + "/approve", json=approval)).status_code == 409
    await client.patch(
        base + "/turns/" + clip["turn"], json={"revision": 5, "action": "private"}
    )
    assert (await client.get(url + "/clips/" + clip["asset"])).status_code != 200
