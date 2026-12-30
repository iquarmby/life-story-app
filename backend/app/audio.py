import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, Header, HTTPException, Request, UploadFile

from app.projects import fetch

router = APIRouter()
LIMIT = 50 * 1024 * 1024
SECONDS = 600
BIN = (
    Path(__file__).resolve().parents[2]
    / "runtime/tools/ffmpeg-9.1-essentials_build/bin"
)


def tool(name: str, data: bytes, args: list[str]) -> bytes:
    executable = os.getenv(name.upper() + "_PATH", str(BIN / (name + ".exe")))
    try:
        result = subprocess.run(
            [executable, "-v", "error", "-protocol_whitelist", "pipe", *args],
            input=data,
            timeout=30,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise HTTPException(503, "Audio tools unavailable") from None
    except subprocess.CalledProcessError:
        raise HTTPException(415, "Invalid audio") from None
    return result.stdout


def inspect_audio(data: bytes, mime: str) -> int:
    return len(decode_pcm(data, mime)) // 32


def decode_pcm(data: bytes, mime: str) -> bytes:
    if len(data) > LIMIT:
        raise HTTPException(413, "Answer too large")
    if mime == "audio/webm" and data.startswith(bytes.fromhex("1a45dfa3")):
        fmt, codec = "matroska", "opus"
    elif mime == "audio/wav" and data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        fmt, codec = "wav", "pcm_s16le"
    else:
        raise HTTPException(415, "Unsupported recording")
    source = ["-f", fmt, "-i", "pipe:0"]
    streams = json.loads(
        tool(
            "ffprobe",
            data,
            [
                *source,
                "-show_entries",
                "stream=codec_type,codec_name,channels",
                "-of",
                "json",
            ],
        )
    ).get("streams", [])
    if (
        len(streams) != 1
        or streams[0].get("codec_type") != "audio"
        or streams[0].get("codec_name") != codec
        or streams[0].get("channels") not in (1, 2)
    ):
        raise HTTPException(415, "Expected one audio stream")
    pcm = tool(
        "ffmpeg",
        data,
        [
            "-xerror",
            *source,
            "-t",
            str(SECONDS + 1),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "pipe:1",
        ],
    )
    if len(pcm) > SECONDS * 32000:
        raise HTTPException(413, "Answer too long")
    if len(pcm) < 3200 or not any(pcm):
        raise HTTPException(415, "No usable audio")
    return pcm


@router.post("/v1/projects/{project}/recordings")
def upload(
    request: Request,
    project: UUID,
    audio: UploadFile,
    revision: Annotated[int, Form()],
    idempotency_key: Annotated[UUID, Header()],
):
    store = request.app.state.store
    pid, key = str(project), str(idempotency_key)
    data = audio.file.read(LIMIT + 1)
    mime = (audio.content_type or "").split(";")[0]
    digest = hashlib.sha256(data).hexdigest()
    with store.transaction() as db:
        fetch(db, pid, revision)
        allowed = db.execute(
            """SELECT 1 FROM projects JOIN songs ON projects.id=songs.project
            WHERE id=? AND recording=1 AND consent_version='local-v1'""",
            (pid,),
        ).fetchone()
        if not allowed:
            raise HTTPException(403, "Complete setup first")
        row = db.execute(
            """SELECT * FROM recordings JOIN assets ON assets.id=recordings.asset
                           WHERE assets.project=? AND request_key=?""",
            (pid, key),
        ).fetchone()
        if row:
            if (row["digest"], row["mime"], row["revision"]) != (
                digest,
                mime,
                revision,
            ):
                raise HTTPException(409, "Conflicting upload")
            return {"asset": row["asset"], "duration_ms": row["duration"]}
    duration = inspect_audio(data, mime)

    def register(db, asset):
        fetch(db, pid, revision)
        db.execute(
            "INSERT INTO recordings VALUES (?,?,?,?,?,?)",
            (asset, pid, key, revision, mime, duration),
        )

    asset = store.save(pid, data, register)
    return {"asset": asset, "duration_ms": duration}
