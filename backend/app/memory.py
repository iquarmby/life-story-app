"""Only current, confirmed guest text can enter interview context."""

from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.projects import fetch

router = APIRouter(prefix="/v1/projects")


def remember(db, turn: str, text: str, status: str = "stated", replaces=None):
    if text:
        db.execute(
            "INSERT INTO claims VALUES (?,?,?,?,?,1)",
            (str(uuid4()), turn, text, status, replaces),
        )


def context(db, project: str) -> list[dict]:
    return [
        dict(row)
        for row in db.execute(
            """
        SELECT c.id, c.text, c.status, t.id AS evidence_turn_id
        FROM claims c JOIN turns t ON t.id=c.turn
        WHERE t.project=? AND t.private=0 AND c.current=1
        ORDER BY t.position""",
            (project,),
        )
    ]


def validate_evidence(ids: tuple[UUID, ...], allowed: tuple[UUID, ...]) -> None:
    if not set(ids).issubset(allowed):
        raise HTTPException(422, "Unsupported evidence")


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: int = Field(strict=True, ge=1)
    action: Literal["correct", "private", "redact", "uncertain"]
    text: str = Field(default="", max_length=4000)


@router.get("/{project}/turns")
def review(request: Request, project: UUID):
    pid = str(project)
    with request.app.state.store.transaction() as db:
        current = fetch(db, pid)
        rows = db.execute(
            """SELECT id,position,text,private,asset FROM turns
                           WHERE project=? ORDER BY position""",
            (pid,),
        )
        return {
            "revision": current["revision"],
            "turns": [dict(r) for r in rows],
            "claims": context(db, pid),
        }


@router.patch("/{project}/turns/{turn}")
def revise(request: Request, project: UUID, turn: UUID, body: Change):
    pid, tid = str(project), str(turn)
    with request.app.state.store.transaction() as db:
        fetch(db, pid, body.revision)
        row = db.execute(
            "SELECT * FROM turns WHERE project=? AND id=?", (pid, tid)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Unknown turn")
        old = db.execute(
            "SELECT id FROM claims WHERE turn=? AND current=1", (tid,)
        ).fetchone()
        db.execute("UPDATE claims SET current=0 WHERE turn=?", (tid,))
        if body.action in ("private", "redact"):
            db.execute("UPDATE turns SET private=1 WHERE id=?", (tid,))
            if body.action == "redact":
                db.execute("UPDATE claims SET text='' WHERE turn=?", (tid,))
                db.execute("UPDATE turns SET text='' WHERE id=?", (tid,))
        else:
            if row["private"] or not body.text:
                raise HTTPException(422, "No eligible text")
            db.execute(
                "UPDATE turns SET text=?,corrected=1 WHERE id=?", (body.text, tid)
            )
            remember(
                db,
                tid,
                body.text,
                "uncertain" if body.action == "uncertain" else "corrected",
                old[0] if old else None,
            )
        db.execute("UPDATE projects SET revision=revision+1 WHERE id=?", (pid,))
        db.execute("DELETE FROM jobs WHERE project=?", (pid,))
        return {"revision": body.revision + 1}
