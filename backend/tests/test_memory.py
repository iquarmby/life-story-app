from uuid import uuid4

import pytest
from app.memory import validate_evidence
from fastapi import HTTPException
from test_interview import setup


def test_evidence():
    with pytest.raises(HTTPException):
        validate_evidence((uuid4(),), (uuid4(),))


@pytest.mark.anyio
async def test_memory(client, api):
    pid = await setup(client)
    url = "/v1/projects/" + pid
    for i, action in enumerate(("open", "confirm", "confirm")):
        client.headers["Idempotency-Key"] = str(uuid4())
        r = await client.post(
            url + "/session",
            json={
                "revision": max(2, i + 1),
                "action": action,
                "text": "Excluded" if i == 1 else "Initial",
                "private": i == 1,
            },
        )
        assert r.status_code == 200
    url += "/turns"

    async def claims():
        return (await client.get(url)).json()["claims"]

    initial = await claims()
    assert len(initial) == 1 and initial[0]["text"] == "Initial"
    target = url + "/" + initial[0]["evidence_turn_id"]
    for rev, action in enumerate(("correct", "uncertain", "redact"), 4):
        r = await client.patch(
            target, json={"revision": rev, "text": "Updated", "action": action}
        )
        assert r.status_code == 200
        current = await claims()
        if action == "redact":
            assert current == []
        else:
            assert len(current) == 1 and current[0]["text"] == "Updated"
            assert current[0]["status"] == ("corrected" if rev == 4 else "uncertain")
    with api.state.store.transaction() as db:
        assert (
            db.execute(
                "SELECT count(*) FROM claims WHERE supersedes IS NOT NULL"
            ).fetchone()[0]
            == 2
        )
