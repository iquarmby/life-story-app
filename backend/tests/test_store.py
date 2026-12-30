from pathlib import Path
from uuid import uuid4

import pytest
from app.main import create_app
from app.projects import fetch


@pytest.mark.anyio
async def test_restart(client, api, tmp_path, monkeypatch):
    body = {"name": "Fixture", "recording": False}
    headers = {"Idempotency-Key": str(uuid4())}

    async def create():
        return await client.post("/v1/projects", json=body, headers=headers)

    result = (await create()).json()
    assert (await create()).json() == result
    body["name"] = "Other"
    assert (await create()).status_code == 409
    project = result["id"]
    url = "/v1/projects/" + project
    assert (await client.get(url)).json()["recording"] is False
    edit = {"name": "Revision", "revision": 1}
    assert (await client.patch(url, json=edit)).json()["revision"] == 2
    assert (await client.patch(url, json=edit)).status_code == 409
    store = api.state.store
    asset = store.save(project, b"abc")
    restarted = create_app().state.store
    with restarted.transaction() as db:
        assert fetch(db, project)["name"] == "Revision"
    assert restarted.read(project, asset) == b"abc"
    with pytest.raises(KeyError):
        store.read(str(uuid4()), asset)
    with pytest.raises(ValueError):
        store.path(project, "../other")
    store.path(project, asset).write_bytes(b"xyz")
    with pytest.raises(ValueError):
        store.read(project, asset)

    def fail(*args):
        raise OSError()

    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(OSError):
        store.save(project, b"failed")
    assert len(list((tmp_path / project).iterdir())) == 1
    with store.transaction() as db:
        assert db.execute("SELECT count(*) FROM assets").fetchone()[0] == 1
