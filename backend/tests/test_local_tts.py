import pytest
from app.local_tts import LINES, VOICES, LocalPresenter
from app.providers import Voice
from app.routing import ProviderFailure


class Fixture:
    def __init__(self):
        self.calls = []

    def render(self, voice, phones):
        self.calls.append((voice, phones))
        return b"synthetic"


@pytest.mark.anyio
async def test_scoped_presenter():
    engine = Fixture()
    for name in VOICES:
        presenter = LocalPresenter(engine, name)
        for line, phones in LINES.items():
            result = await presenter.synthesize(Voice(text=line))
            assert result.voice == name and result.text == line
            assert engine.calls[-1] == (name, phones)
            assert result.wav == b"synthetic"
    before = len(engine.calls)
    with pytest.raises(ProviderFailure, match="privacy"):
        await presenter.synthesize(Voice(text="Unapproved words"))
    with pytest.raises(ProviderFailure, match="privacy"):
        LocalPresenter(engine, "../other")
    assert len(engine.calls) == before


@pytest.mark.anyio
async def test_fallback_keeps_exact_text():
    class Missing:
        def render(self, voice, phones):
            raise OSError()

    presenter = LocalPresenter(Missing(), VOICES[0])
    text = next(iter(LINES))
    result = await presenter.synthesize(Voice(text=text))
    assert result.wav is None and result.text == text and result.voice == VOICES[0]
