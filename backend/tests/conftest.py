import socket

import httpx
import pytest
from app.config import ORIGIN
from app.main import create_app


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network access")

    connect = socket.socket.connect

    def local(sock, address):
        if address[0] != "127.0.0.1":
            deny()
        return connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", local)
    monkeypatch.setattr(socket, "getaddrinfo", deny)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    return create_app()


@pytest.fixture
async def client(api):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api),
        base_url="http://127.0.0.1:8000",
        headers={"Origin": ORIGIN, "Authorization": "Bearer " + api.state.token},
    ) as c:
        yield c
