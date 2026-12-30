import hashlib
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from app.memory import context, remember, validate_evidence
from app.projects import fetch
from app.providers import Prompt, Speech

router = APIRouter(prefix="/v1/projects")


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    action: Literal["open", "pause", "resume", "skip", "confirm", "end"]
    revision: int = Field(ge=1, strict=True)
    text: str = Field(default="", max_length=4000)
    asset: UUID | None = None
    private: StrictBool = False


@router.get("")
def projects(request: Request):
    with request.app.state.store.transaction() as db:
        return [
            dict(row)
            for row in db.execute("""SELECT id,name,revision FROM projects
            JOIN songs ON project=id WHERE recording=1 AND consent_version='local-v1'
            ORDER BY projects.rowid DESC""")
        ]


def summary(db, pid):
    row = db.execute(
        "SELECT state,position,question FROM sessions WHERE project=?", (pid,)
    ).fetchone()
    return {**dict(row), **fetch(db, pid)}


@router.post("/{project}/session")
async def action(
    request: Request,
    project: UUID,
    body: Action,
    idempotency_key: Annotated[UUID, Header()],
):
    pid, key = str(project), str(idempotency_key)
    digest = hashlib.sha256(body.model_dump_json().encode()).hexdigest()
    store = request.app.state.store
    provider = request.app.state.jobs.provider
    with store.transaction() as db:
        current = fetch(db, pid)
        if (
            not current["recording"]
            or not db.execute(
                """SELECT 1 FROM songs JOIN projects ON project=id
                WHERE id=? AND consent_version='local-v1'""",
                (pid,),
            ).fetchone()
        ):
            raise HTTPException(403, "Setup required")
        previous = db.execute(
            "SELECT digest FROM actions WHERE project=? AND key=?", (pid, key)
        ).fetchone()
        if previous:
            if previous[0] != digest:
                raise HTTPException(409, "Conflicting action")
            return summary(db, pid)
        fetch(db, pid, body.revision)
        session = db.execute(
            "SELECT * FROM sessions WHERE project=?", (pid,)
        ).fetchone()
        if body.action == "open":
            if not session:
                first = await provider.generate(Prompt(question_index=0))
                db.execute(
                    "INSERT INTO sessions VALUES (?,'QUESTION_READY',0,?)",
                    (pid, first.spoken_text),
                )
            return summary(db, pid)
        if not session or session["state"] == "COMPLETE":
            raise HTTPException(409, "Session unavailable")
        state, index, question = (
            session["state"],
            session["position"],
            session["question"],
        )
        if body.action == "end":
            state, question = "COMPLETE", ""
        elif body.action == "resume" and state == "PAUSED":
            state = "QUESTION_READY"
        elif body.action == "pause" and state == "QUESTION_READY":
            state = "PAUSED"
        elif body.action in ("confirm", "skip") and state == "QUESTION_READY":
            if body.action == "confirm":
                asset = str(body.asset) if body.asset else None
                if not body.text and not asset:
                    raise HTTPException(422, "Missing answer")
                duration = None
                if asset:
                    row = db.execute(
                        "SELECT duration FROM recordings WHERE project=? AND asset=? AND revision=?",
                        (pid, asset, body.revision),
                    ).fetchone()
                    if not row:
                        raise HTTPException(409, "Recording unavailable")
                    fixture = await provider.transcribe(
                        Speech(asset=body.asset, duration_ms=row[0])
                    )
                    duration = fixture.segments[0].end_ms
                turn = str(uuid4())
                db.execute(
                    "INSERT INTO turns VALUES(?,?,?,?,?,?,?,?,0)",
                    (
                        turn,
                        pid,
                        index,
                        question,
                        body.text,
                        asset,
                        duration,
                        body.private,
                    ),
                )
                if not body.private:
                    remember(db, turn, body.text)
            index += 1
            evidence = tuple(
                UUID(item["evidence_turn_id"]) for item in context(db, pid)
            )
            next_question = await provider.generate(
                Prompt(question_index=index, evidence=evidence)
            )
            validate_evidence(next_question.evidence_turn_ids, evidence)
            question = next_question.spoken_text
            if next_question.action == "finish_song":
                state = "COMPLETE"
        else:
            raise HTTPException(409, "Invalid state")
        db.execute(
            "UPDATE sessions SET state=?,position=?,question=? WHERE project=?",
            (state, index, question, pid),
        )
        db.execute("UPDATE projects SET revision=revision+1 WHERE id=?", (pid,))
        db.execute("INSERT INTO actions VALUES(?,?,?)", (pid, key, digest))
        return summary(db, pid)
