from uuid import uuid4

import pytest
from app.audio import inspect_audio
from app.jobs import Jobs, Work
from app.providers import Mock, Prompt, Speech, Voice
from fastapi import BackgroundTasks


@pytest.mark.anyio
async def test_fixtures():
    mock = Mock()
    segment = (await mock.transcribe(Speech(asset=uuid4(), duration_ms=999))).segments[
        0
    ]
    assert (segment.start_ms, segment.end_ms, segment.text) == (0, 999, "")
    tone = await mock.synthesize(Voice(text="Fixture"))
    assert "Test tone" in tone.label and inspect_audio(tone.wav, "audio/wav") == 250
    prompt = Prompt(question_index=1, evidence=(uuid4(),))
    assert (await mock.generate(prompt)).evidence_turn_ids == prompt.evidence


@pytest.mark.anyio
async def test_jobs(client, api):
    pid = (
        await client.post(
            "/v1/projects",
            headers={"Idempotency-Key": str(uuid4())},
            json={"name": "Demo", "recording": True},
        )
    ).json()["id"]
    jobs = api.state.jobs
    tasks = BackgroundTasks()

    def add(key):
        return jobs.submit(pid, 1, key, Work(request=Prompt(question_index=0)), tasks)

    async def state(job):
        return (await client.get("/v1/jobs/" + job)).json()["state"]

    job = add("one")
    assert job == add("one") and await state(job) == "QUEUED"
    await tasks()
    assert await state(job) == "SUCCEEDED"
    cancelled = add("two")
    await client.post("/v1/jobs/" + cancelled + "/cancel")
    await tasks()
    assert await state(cancelled) == "CANCELLED"
    interrupted = add("three")
    Jobs(api.state.store)
    assert await state(interrupted) == "FAILED"
    assert add("three") == interrupted
    await tasks()
    assert await state(interrupted) == "SUCCEEDED"
