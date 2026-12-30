import json
from uuid import uuid4

import pytest
from app.local_llm import Evidence, LocalInterviewer
from app.providers import Prompt
from app.routing import ProviderFailure


@pytest.mark.anyio
async def test_local_adapter(monkeypatch):
    first = Evidence(id=uuid4(), text="Fixture")
    excluded = Evidence(id=uuid4(), text="Excluded")
    adapter = LocalInterviewer(8080, "", (first, excluded))
    req = Prompt(question_index=1, evidence=(first.id,))
    assert "Excluded" not in json.dumps(adapter.payload(req))
    question = {"detail": "Fixture", "question": "What about that fixture stands out?"}

    def exchange(payload):
        return json.dumps(
            {
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": json.dumps(question)},
                    }
                ]
            }
        ).encode()

    monkeypatch.setattr(adapter, "_exchange", exchange)
    assert (await adapter.generate(req)).action == "ask"
    for field, value in [
        ("question", "Why that fixture? When?"),
        ("detail", "Excluded"),
        ("question", "What happened next?"),
        ("question", "Which fixture, and how did you feel?"),
        ("evidence_turn_ids", [str(excluded.id)]),
        ("action", "finish_song"),
        ("extra", "unexpected"),
    ]:
        with monkeypatch.context() as m:
            m.setitem(question, field, value)
            with pytest.raises(ProviderFailure, match="schema"):
                await adapter.generate(req)
    with pytest.raises(ProviderFailure, match="privacy"):
        await adapter.generate(Prompt(question_index=1, evidence=(uuid4(),)))


@pytest.mark.anyio
@pytest.mark.parametrize("raw", [b"not json", b"{}", b"x" * 65537])
async def test_invalid_reply(monkeypatch, raw):
    adapter = LocalInterviewer(8080, "", ())
    monkeypatch.setattr(adapter, "_exchange", lambda payload: raw)
    with pytest.raises(ProviderFailure, match="schema"):
        await adapter.generate(Prompt(question_index=0))
