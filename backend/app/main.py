import os
import secrets
import sys
from pathlib import Path
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

from app import audio, deletion, interview, jobs, memory, production, render
from app.config import ORIGIN, Settings
from app.projects import router
from app.routing import ProviderFailure
from app.store import Store
from app import presenters


def create_app() -> FastAPI:
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api.state.settings = Settings.load()
    api.state.store = Store(
        Path(os.getenv("DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
    )
    deletion.recover(api.state.store)
    api.include_router(deletion.router)
    api.include_router(presenters.router)
    api.include_router(router)
    api.include_router(audio.router)
    api.state.jobs = jobs.Jobs(api.state.store)
    api.include_router(jobs.router)
    api.include_router(interview.router)
    api.include_router(memory.router)
    api.include_router(production.router)
    api.include_router(render.router)

    @api.exception_handler(ProviderFailure)
    async def provider_failure(request, exc):
        return JSONResponse(
            dict(
                code=exc.code,
                message="Mock provider unavailable",
                retryable=exc.code not in ("privacy", "auth"),
                request_id=str(uuid4()),
            ),
            503,
        )

    @api.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse(
            dict(
                code="invalid",
                message="Check input",
                retryable=False,
                request_id=str(uuid4()),
            ),
            422,
        )

    api.state.token = secrets.token_urlsafe(32)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=[ORIGIN],
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )

    @api.middleware("http")
    async def guard(request: Request, call_next):
        headers = request.headers
        local = (
            request.client
            and request.client.host == "127.0.0.1"
            and headers.getlist("host") == ["127.0.0.1:8000"]
            and headers.getlist("origin") == [ORIGIN]
        )
        auth = headers.getlist("authorization")
        valid = len(auth) == 1 and secrets.compare_digest(
            auth[0].encode(), ("Bearer " + api.state.token).encode()
        )
        preflight = (
            request.method == "OPTIONS" and "access-control-request-method" in headers
        )
        if not local or not (preflight or valid):
            return JSONResponse(
                dict(
                    code="forbidden",
                    message="Access denied",
                    retryable=False,
                    request_id=str(uuid4()),
                ),
                403,
                headers={"Access-Control-Allow-Origin": ORIGIN} if local else {},
            )
        if request.url.path.endswith("/recordings"):
            sizes = headers.getlist("content-length")
            if (
                len(sizes) != 1
                or not sizes[0].isascii()
                or not sizes[0].isdigit()
                or len(sizes[0]) > 9
                or int(sizes[0]) > audio.LIMIT + 65536
            ):
                return JSONResponse(
                    {"code": "size"},
                    413,
                    headers={"Access-Control-Allow-Origin": ORIGIN},
                )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return api


if __name__ == "__main__":
    app = create_app()
    if not sys.stdout.isatty():
        sys.exit("Start in an interactive terminal to display the local token.")
    print("Local session token:", app.state.token, flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False, proxy_headers=False)
