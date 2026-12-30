import asyncio

import pytest
from app.providers import Mock, Prompt
from app.routing import Candidate, ProviderFailure, Router

pytestmark = pytest.mark.anyio


class Broken(Mock):
    def __init__(self, code):
        self.calls = 0
        self.code = code

    async def generate(self, request):
        self.calls += 1
        if self.code == "schema":
            return {"invalid": True}
        if self.code == "slow":
            await asyncio.sleep(1)
        raise ProviderFailure(self.code)


@pytest.mark.parametrize("code,count", [("schema", 2), ("timeout", 2), ("quota", 1)])
async def test_allowed_fallback(code, count):
    first = Broken(code)
    result = await Router([Candidate(first), Candidate(Mock())]).generate(
        Prompt(question_index=0)
    )
    assert result.action == "first_question" and first.calls == count


async def test_budget_and_privacy():
    forbidden = Broken("quota")
    safe = Broken("privacy")
    router = Router(
        [
            Candidate(forbidden, "remote"),
            Candidate(forbidden, cost=1),
            Candidate(safe),
            Candidate(Mock()),
        ]
    )
    with pytest.raises(ProviderFailure, match="privacy"):
        await router.generate(Prompt(question_index=0))
    assert forbidden.calls == 0 and safe.calls == 1


async def test_deadline_and_limit():
    adapter = Broken("slow")
    with pytest.raises(ProviderFailure, match="timeout"):
        await Router([Candidate(adapter)], seconds=0.01).generate(
            Prompt(question_index=0)
        )
    assert adapter.calls == 1
    broken = Broken("schema")
    with pytest.raises(ProviderFailure, match="schema"):
        await Router([Candidate(broken)] * 5).generate(Prompt(question_index=0))
    assert broken.calls == 3
