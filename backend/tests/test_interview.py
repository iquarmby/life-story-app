from uuid import uuid4

import pytest
from app.interview import summary
from app.main import create_app


async def setup(client):
    client.headers["Idempotency-Key"] = str(uuid4())
    pid = (
        await client.post("/v1/projects", json={"name": "Fixture", "recording": True})
    ).json()["id"]
    url = "/v1/projects/" + pid
    await client.put(
        url + "/song", json={"title": "Demo", "artist": "Demo", "revision": 1}
    )
    return pid


@pytest.mark.anyio
async def test_conversation(client, api):
    pid = await setup(client)
    assert (await client.get("/v1/projects")).json()[0]["id"] == pid
    url = "/v1/projects/" + pid + "/session"

    async def act(action, rev, **kwargs):
        client.headers["Idempotency-Key"] = str(uuid4())
        data = dict(action=action, revision=rev, **kwargs)
        r = await client.post(url, json=data)
        assert r.status_code == 200
        assert (await client.post(url, json=data)).json() == r.json()
        return r.json()

    start = await act("open", 2)
    assert (await act("pause", 2))["state"] == "PAUSED"
    with create_app().state.store.transaction() as db:
        assert summary(db, pid)["state"] == "PAUSED"
    assert (await act("resume", 3))["question"] == start["question"]
    for index in range(3):
        state = await act(
            "confirm", 4 + index, text="Fixture " + str(index), private=index == 1
        )
    assert state["state"] == "COMPLETE"
    with api.state.store.transaction() as db:
        assert db.execute("SELECT count(*) FROM turns").fetchone()[0] == 3


@pytest.mark.anyio
async def test_skip(client, api):
    pid = await setup(client)
    for action in ["open", "skip"]:
        client.headers["Idempotency-Key"] = str(uuid4())
        assert (
            await client.post(
                "/v1/projects/" + pid + "/session",
                json={"action": action, "revision": 2},
            )
        ).status_code == 200
    with api.state.store.transaction() as db:
        assert not db.execute("SELECT * FROM turns").fetchone()
