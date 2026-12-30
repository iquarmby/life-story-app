import asyncio
import io
import wave
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response

from app.audio import tool
from app.presenters import read_line
from app.projects import fetch
from app.production import Approval, current
from app.providers import Voice

router = APIRouter(prefix="/v1/projects/{project}/programme")


class Render(Approval):
    music: Literal["none"] = "none"


def authorized(db, pid, digest):
    review = current(db, pid)
    if not review["approved"] or review["digest"] != digest:
        raise HTTPException(409, "Approval required")
    return review["timeline"]


def decode(data: bytes, duration: int) -> bytes:
    fmt = "wav" if data.startswith(b"RIFF") else "matroska"
    pcm = tool(
        "ffmpeg",
        data,
        [
            "-xerror",
            "-f",
            fmt,
            "-i",
            "pipe:0",
            "-t",
            str(duration / 1000),
            "-ar",
            "48000",
            "-ac",
            "2",
            "-f",
            "s16le",
            "pipe:1",
        ],
    )
    if abs(len(pcm) - duration * 192) > 192:
        raise ValueError("Unexpected duration")
    return pcm


async def produce(jobs, pid, digest, job):
    store = jobs.store

    def check(db):
        row = db.execute("SELECT state FROM jobs WHERE id=?", (job,)).fetchone()
        if not row or row[0] != "RUNNING":
            raise ValueError("Cancelled")
        return authorized(db, pid, digest)

    def publish(db, asset):
        check(db)
        db.execute("UPDATE programmes SET output=? WHERE project=?", (asset, pid))
        db.execute("UPDATE jobs SET state='SUCCEEDED' WHERE id=?", (job,))

    async with jobs.worker:
        try:
            with store.transaction() as db:
                db.execute(
                    "UPDATE jobs SET state='RUNNING' WHERE id=? AND state='QUEUED'",
                    (job,),
                )
                timeline = check(db)
                voice = fetch(db, pid)["voice"]
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wav:
                wav.setparams((2, 2, 48000, 0, "NONE", ""))
                for clip in timeline.clips:
                    with store.transaction() as db:
                        check(db)
                    if voice:
                        sound, duration = read_line(voice, clip.presenter)
                    else:
                        tone = await jobs.provider.synthesize(
                            Voice(text=clip.presenter)
                        )
                        sound, duration = tone.wav, 250
                    wav.writeframes(await asyncio.to_thread(decode, sound, duration))
                    original = await asyncio.to_thread(store.read, pid, str(clip.asset))
                    wav.writeframes(
                        await asyncio.to_thread(decode, original, clip.end_ms)
                    )
            await asyncio.to_thread(store.save, pid, buf.getvalue(), publish)
        except Exception:  # noqa: BLE001 - fail the job without exposing media details
            with store.transaction() as db:
                db.execute(
                    """UPDATE jobs SET state='FAILED',error='render_failed'
                    WHERE id=? AND state='RUNNING'""",
                    (job,),
                )


@router.post("/render", status_code=202)
async def render(
    request: Request, project: UUID, body: Render, background: BackgroundTasks
):
    jobs = request.app.state.jobs
    pid = str(project)
    with jobs.store.transaction() as db:
        timeline = authorized(db, pid, body.digest)
        key = "render-" + body.digest
        row = db.execute(
            "SELECT id,state FROM jobs WHERE project=? AND key=?", (pid, key)
        ).fetchone()
        if row and row["state"] in ("QUEUED", "RUNNING"):
            return {"job": row["id"]}
        if (
            row
            and row["state"] == "SUCCEEDED"
            and db.execute(
                "SELECT output FROM programmes WHERE project=?", (pid,)
            ).fetchone()[0]
        ):
            return {"job": row["id"]}
        if (
            db.execute(
                "SELECT count(*) FROM jobs WHERE state IN ('QUEUED','RUNNING')"
            ).fetchone()[0]
            >= 8
        ):
            raise HTTPException(503, "Worker busy")
        job = str(uuid4())
        db.execute(
            """INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,'QUEUED',NULL,NULL)""",
            (job, pid, timeline.revision, key, body.digest, "render"),
        )
    background.add_task(produce, jobs, pid, body.digest, job)
    return {"job": job}


@router.get("/preview")
def preview(request: Request, project: UUID):
    store = request.app.state.store
    pid = str(project)
    with store.transaction() as db:
        info = current(db, pid)
        asset = db.execute(
            "SELECT output FROM programmes WHERE project=?", (pid,)
        ).fetchone()[0]
        if not info["approved"] or not asset:
            raise HTTPException(409, "Preview unavailable")
    data = store.read(pid, asset)
    with store.transaction() as db:
        authorized(db, pid, info["digest"])
    return Response(data, media_type="audio/wav")
