import pytest
from app.config import ORIGIN
from app.main import create_app


@pytest.mark.anyio
async def test_health(client, api):
    assert api.state.settings.mode == "mock"
    assert api.state.token != create_app().state.token
    assert (await client.get("/health")).json() == {"status": "ok"}
    assert (await client.post("/health")).status_code == 405


@pytest.mark.anyio
@pytest.mark.parametrize(
    "key,value",
    [
        ("Origin", None),
        ("Origin", ORIGIN + ".invalid"),
        ("Origin", "null"),
        ("Authorization", None),
        ("Authorization", "Bearer invalid"),
        ("Host", "other"),
    ],
)
async def test_denied(client, api, key, value):
    if value is None:
        del client.headers[key]
    else:
        client.headers[key] = value
    r = await client.get("/health")
    assert r.status_code == 403 and api.state.token not in r.text


@pytest.mark.anyio
async def test_preflight(client):
    del client.headers["Authorization"]
    r = await client.options(
        "/health",
        headers={
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == ORIGIN


@pytest.mark.parametrize(
    "key", ["ALLOW_CLOUD", "APP_HOST", "ALLOWED_ORIGINS", "AI_MODE"]
)
def test_fail_closed(monkeypatch, key):
    monkeypatch.setenv(key, "unsupported")
    with pytest.raises(ValueError):
        create_app()
