from uuid import uuid4

import pytest


@pytest.mark.anyio
@pytest.mark.parametrize("consent", [True, False])
async def test_setup(client, consent):
    headers = {"Idempotency-Key": str(uuid4())}
    data = {"name": "Demo"}
    assert (
        await client.post("/v1/projects", headers=headers, json=data)
    ).status_code == 422
    data["recording"] = consent
    project = (await client.post("/v1/projects", headers=headers, json=data)).json()
    url = "/v1/projects/" + project["id"]
    song = {"title": "Demo", "artist": "Guest", "revision": 1}

    async def save():
        return await client.put(url + "/song", json=song, headers=headers)

    if not consent:
        assert (await save()).status_code == 403
        return
    assert (await save()).json()["revision"] == 2
    assert (await save()).json()["revision"] == 2
    song["title"] = "New"
    assert (await save()).status_code == 409
    headers["Idempotency-Key"] = str(uuid4())
    assert (await save()).status_code == 409
    song["revision"] = 2
    assert (await save()).status_code == 200
    assert (await client.get(url)).json()["song"]["title"] == "New"
    song["url"] = "invalid"
    assert (await save()).status_code == 422
