import hashlib
import wave
from app.presenters import read_line
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.projects import fetch

router = APIRouter(prefix="/v1/projects/{project}/programme")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Clip(Strict):
    turn: UUID
    asset: UUID
    start_ms: int = Field(strict=True, ge=0)
    end_ms: int = Field(strict=True, gt=0)
    presenter: str = Field(max_length=300)


class Timeline(Strict):
    revision: int = Field(strict=True, gt=0)
    clips: list[Clip] = Field(max_length=3)


class Approval(Strict):
    digest: str = Field(pattern="^[a-f0-9]{64}$")


def eligible(db, pid):
    project = fetch(db, pid)
    session = db.execute(
        "SELECT state FROM sessions WHERE project=?", (pid,)
    ).fetchone()
    if not project["recording"] or not session or session[0] != "COMPLETE":
        raise HTTPException(409, "Finish interview first")
    rows = db.execute(
        """SELECT t.id,t.asset,t.question,r.duration FROM turns t
        JOIN recordings r ON t.asset=r.asset AND t.project=r.project
        WHERE t.project=? AND t.private=0 AND t.corrected=0 ORDER BY t.position""",
        (pid,),
    )
    return Timeline(
        revision=project["revision"],
        clips=[
            Clip(
                turn=row["id"],
                asset=row["asset"],
                start_ms=0,
                end_ms=row["duration"],
                presenter=row["question"],
            )
            for row in rows
        ],
    )


def validate(db, pid, timeline):
    allowed = eligible(db, pid)
    if timeline.revision != allowed.revision:
        raise HTTPException(409, "Stale sources")
    last = -1
    for clip in timeline.clips:
        index = next(
            (i for i, item in enumerate(allowed.clips) if item.turn == clip.turn), -1
        )
        if index <= last or clip != allowed.clips[index]:
            raise HTTPException(
                422, "Only approved source ranges and questions are eligible"
            )
        last = index


def approval_digest(db, pid, timeline):
    h = hashlib.sha256((pid + timeline.model_dump_json()).encode())
    voice = fetch(db, pid)["voice"]
    if voice:
        h.update(voice.encode())
        try:
            for clip in timeline.clips:
                h.update(hashlib.sha256(read_line(voice, clip.presenter)[0]).digest())
        except (OSError, ValueError, EOFError, wave.Error):
            raise HTTPException(503, "Presenter audio unavailable") from None
    return h.hexdigest()


def put(db, pid, timeline):
    validate(db, pid, timeline)
    payload = timeline.model_dump_json()
    digest = approval_digest(db, pid, timeline)
    db.execute(
        """INSERT INTO programmes(project,timeline,digest) VALUES (?,?,?)
                  ON CONFLICT(project) DO UPDATE SET timeline=excluded.timeline,
                  digest=excluded.digest,approved=0,output=NULL
                  WHERE programmes.digest!=excluded.digest""",
        (pid, payload, digest),
    )
    return current(db, pid)


def current(db, pid):
    fetch(db, pid)
    row = db.execute("SELECT * FROM programmes WHERE project=?", (pid,)).fetchone()
    if not row:
        raise HTTPException(409, "Review required")
    timeline = Timeline.model_validate_json(row["timeline"])
    validate(db, pid, timeline)
    if approval_digest(db, pid, timeline) != row["digest"]:
        raise HTTPException(409, "Invalid revision")
    return {
        "timeline": timeline,
        "digest": row["digest"],
        "approved": bool(row["approved"]),
    }


@router.post("")
def propose(request: Request, project: UUID):
    with request.app.state.store.transaction() as db:
        pid = str(project)
        if db.execute("SELECT 1 FROM programmes WHERE project=?", (pid,)).fetchone():
            return current(db, pid)
        return put(db, pid, eligible(db, pid))


@router.patch("")
def edit(request: Request, project: UUID, body: Timeline):
    with request.app.state.store.transaction() as db:
        return put(db, str(project), body)


@router.post("/approve")
def approve(request: Request, project: UUID, body: Approval):
    pid = str(project)
    with request.app.state.store.transaction() as db:
        review = current(db, pid)
        if body.digest != review["digest"] or not review["timeline"].clips:
            raise HTTPException(409, "Review required")
        db.execute("UPDATE programmes SET approved=1 WHERE project=?", (pid,))
        return current(db, pid)


@router.get("/clips/{asset}")
def playback(request: Request, project: UUID, asset: UUID):
    store = request.app.state.store
    pid = str(project)
    with store.transaction() as db:
        if not any(c.asset == asset for c in current(db, pid)["timeline"].clips):
            raise HTTPException(404, "Clip unavailable")
        mime = db.execute(
            "SELECT mime FROM recordings WHERE asset=?", (str(asset),)
        ).fetchone()[0]
    return Response(store.read(pid, str(asset)), media_type=mime)
