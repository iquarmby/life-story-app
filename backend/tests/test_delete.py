from pathlib import Path
from uuid import uuid4

import pytest
from app.main import create_app
from test_production import recorded


@pytest.mark.anyio
async def test_end_to_end(client, api, tmp_path):
    base = await recorded(client)
    pid = base.split("/")[-1]
    url = base + "/programme"
    result = (await client.post(url)).json()
    body = {"digest": result["digest"]}
    assert (await client.post(url + "/approve", json=body)).status_code == 200
    job = (await client.post(url + "/render", json=body)).json()["job"]
    assert (await client.get(url + "/preview")).content[:4] == b"RIFF"
    assert len(list((tmp_path / pid).iterdir())) == 4
    assert (await client.delete(base)).json() == {"deleted": True}
    assert (await client.delete(base)).status_code == 200
    assert not (tmp_path / pid).exists()
    for path in (base, url + "/preview", "/v1/jobs/" + job):
        assert (await client.get(path)).status_code == 404
    with create_app().state.store.transaction() as db:
        for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            assert db.execute("SELECT count(*) FROM " + row[0]).fetchone()[0] == 0


@pytest.mark.anyio
async def test_pending(client, api, tmp_path, monkeypatch):
    base = await recorded(client)
    pid = base.split("/")[-1]
    with monkeypatch.context() as m:

        def locked(*args):
            raise PermissionError()

        m.setattr(Path, "unlink", locked)
        assert (await client.delete(base)).status_code == 503
    assert (await client.get(base)).status_code == 404
    assert (await client.get("/v1/deletions")).json() == [pid]
    create_app()
    assert not (tmp_path / pid).exists()
    assert (await client.get("/v1/deletions")).json() == []


@pytest.mark.anyio
async def test_unknown_project(client, tmp_path):
    folder = tmp_path / str(uuid4())
    folder.mkdir()
    marker = folder / "unrelated"
    marker.write_bytes(b"fixture")
    await client.delete("/v1/projects/" + folder.name)
    assert marker.read_bytes() == b"fixture"


@pytest.mark.anyio
async def test_unregistered_file_preserved(client, api, tmp_path):
    base = await recorded(client)
    folder = tmp_path / base.split("/")[-1]
    unknown = folder / str(uuid4())
    unknown.write_bytes(b"unknown")
    assert (await client.delete(base)).status_code == 503
    assert unknown.read_bytes() == b"unknown"
    assert (await client.get(base)).status_code == 404
