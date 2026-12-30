import hashlib
from app.presenters import Presenter
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool

router = APIRouter(prefix="/v1/projects")


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)


class Create(Input):
    recording: StrictBool
    voice: Presenter | None = None


class Rename(Input):
    revision: int = Field(strict=True, ge=1)


def fetch(db, project: str, revision: int | None = None) -> dict:
    row = db.execute(
        "SELECT id,name,revision,recording,voice FROM projects WHERE id=?", (project,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Unknown project")
    if revision is not None and row["revision"] != revision:
        raise HTTPException(409, "Project changed")
    return {**dict(row), "recording": bool(row["recording"])}


@router.post("")
def create(request: Request, body: Create, idempotency_key: Annotated[UUID, Header()]):
    digest = hashlib.sha256(
        body.model_dump_json(exclude_none=True).encode()
    ).hexdigest()
    with request.app.state.store.transaction() as db:
        existing = db.execute(
            "SELECT * FROM projects WHERE creation_key=?", (str(idempotency_key),)
        ).fetchone()
        if existing:
            if digest != existing["fingerprint"]:
                raise HTTPException(409, "Conflicting retry")
            return {"id": existing["id"], "revision": 1}
        project = str(uuid4())
        db.execute(
            """INSERT INTO projects(id,name,revision,recording,creation_key,fingerprint,consent_version,voice)
                      VALUES (?,?,1,?,?,?,'local-v1',?)""",
            (
                project,
                body.name,
                body.recording,
                str(idempotency_key),
                digest,
                body.voice,
            ),
        )
        return {"id": project, "revision": 1}


@router.get("/{project}")
def get(request: Request, project: UUID):
    with request.app.state.store.transaction() as db:
        result = fetch(db, str(project))
        row = db.execute(
            "SELECT title,artist,version,seed FROM songs WHERE project=?",
            (str(project),),
        ).fetchone()
        return {**result, "song": dict(row) if row else None}


@router.patch("/{project}")
def rename(request: Request, project: UUID, body: Rename):
    with request.app.state.store.transaction() as db:
        fetch(db, str(project), body.revision)
        db.execute(
            "UPDATE projects SET name=?, revision=revision+1 WHERE id=?",
            (body.name, str(project)),
        )
        result = fetch(db, str(project))
        row = db.execute(
            "SELECT title,artist,version,seed FROM songs WHERE project=?",
            (str(project),),
        ).fetchone()
        return {**result, "song": dict(row) if row else None}


class Song(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=150)
    artist: str = Field(min_length=1, max_length=150)
    version: str = Field(default="", max_length=100)
    seed: str = Field(default="", max_length=500)
    revision: int = Field(strict=True, ge=1)


@router.put("/{project}/song")
def save_song(
    request: Request,
    project: UUID,
    body: Song,
    idempotency_key: Annotated[UUID, Header()],
):
    pid, key = str(project), str(idempotency_key)
    digest = hashlib.sha256(
        body.model_dump_json(exclude_none=True).encode()
    ).hexdigest()
    with request.app.state.store.transaction() as db:
        row = db.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
        if not row or not row["recording"] or row["consent_version"] != "local-v1":
            raise HTTPException(403, "Recording consent required")
        previous = db.execute(
            "SELECT * FROM song_edits WHERE project=? AND key=?", (pid, key)
        ).fetchone()
        if previous:
            if previous["digest"] != digest:
                raise HTTPException(409, "Conflicting retry")
            return {"revision": previous["revision"]}
        fetch(db, pid, body.revision)
        db.execute(
            "INSERT OR REPLACE INTO songs VALUES(?,?,?,?,?)",
            (pid, body.title, body.artist, body.version, body.seed),
        )
        db.execute("UPDATE projects SET revision=revision+1 WHERE id=?", (pid,))
        db.execute(
            "INSERT INTO song_edits VALUES(?,?,?,?)",
            (pid, key, digest, body.revision + 1),
        )
        return {"revision": body.revision + 1}
