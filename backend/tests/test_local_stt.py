from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from app.local_stt import LocalSTT, WhisperCPU, aligned
from app.providers import Speech
from app.routing import ProviderFailure
from test_audio import fixture
from test_interview import setup

from app import local_stt


def word(start=0.25, end=0.5, text=" Example"):
    return SimpleNamespace(start=start, end=end, word=text)


@pytest.mark.parametrize(
    "words",
    [
        [],
        [word(-1)],
        [word(0.5)],
        [word(end=1.01)],
        [word(float("nan"))],
        [word(), word(0.45, 0.7)],
        [word(text=" ")],
    ],
)
def test_invalid_boundaries(words):
    with pytest.raises(ProviderFailure, match="schema"):
        aligned(words, 1000)


def test_missing_files_no_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(local_stt, "MODEL", tmp_path)
    with pytest.raises(ProviderFailure, match="busy"):
        WhisperCPU()


@pytest.mark.anyio
async def test_transcription_scope(client, api):
    pid = await setup(client)
    url = "/v1/projects/" + pid
    original = fixture()
    response = await client.post(
        url + "/recordings",
        data={"revision": 2},
        files={"audio": ("test.wav", original, "audio/wav")},
    )
    req = Speech.model_validate(response.json())

    class Fake:
        calls = 0

        def transcribe(self, pcm, duration_ms):
            self.calls += 1
            assert len(pcm) == 32000
            return aligned([word()], duration_ms)

    fake = Fake()
    store = api.state.store
    adapter = LocalSTT(store, UUID(pid), fake)
    result = await adapter.transcribe(req)
    segment = result.segments[0]
    assert (segment.start_ms, segment.end_ms, segment.text) == (250, 500, "Example")
    assert store.read(pid, str(req.asset)) == original
    with pytest.raises(ProviderFailure, match="privacy"):
        await LocalSTT(store, uuid4(), fake).transcribe(req)
    with pytest.raises(ProviderFailure, match="privacy"):
        await adapter.transcribe(Speech(asset=req.asset, duration_ms=999))
    await client.delete(url)
    with pytest.raises(ProviderFailure, match="privacy"):
        await adapter.transcribe(req)
    assert fake.calls == 1


@pytest.mark.anyio
async def test_revoked_during_inference(client, api):
    pid = await setup(client)
    response = await client.post(
        "/v1/projects/" + pid + "/recordings",
        data={"revision": 2},
        files={"audio": ("test.wav", fixture(), "audio/wav")},
    )

    class Revoked:
        def transcribe(self, pcm, duration_ms):
            with api.state.store.transaction() as db:
                db.execute("UPDATE projects SET recording=0 WHERE id=?", (pid,))
            return aligned([word()], duration_ms)

    adapter = LocalSTT(api.state.store, UUID(pid), Revoked())
    with pytest.raises(ProviderFailure, match="privacy"):
        await adapter.transcribe(Speech.model_validate(response.json()))
