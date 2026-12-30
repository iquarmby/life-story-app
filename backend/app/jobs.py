import asyncio
import hashlib
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel

from app.projects import fetch
from app.providers import Prompt, Speech, Voice
from app.routing import Router
from app.store import Store

router = APIRouter()


class Work(BaseModel):
    request: Prompt | Speech | Voice


class Jobs:
    def __init__(self, store: Store):
        self.store = store
        self.worker = asyncio.Lock()
        self.provider = Router()
        with store.transaction() as db:
            db.execute("""UPDATE jobs SET state='FAILED', error='interrupted'
                          WHERE state IN ('QUEUED','RUNNING')""")

    def submit(
        self,
        project: str,
        revision: int,
        key: str,
        work: Work,
        background: BackgroundTasks,
    ) -> str:
        payload = work.model_dump_json()
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.store.transaction() as db:
            fetch(db, project, revision)
            row = db.execute(
                "SELECT * FROM jobs WHERE project=? AND key=?", (project, key)
            ).fetchone()
            if row:
                if row["digest"] != digest or row["revision"] != revision:
                    raise HTTPException(409, "Conflicting job")
                if row["state"] != "FAILED":
                    return row["id"]
            if (
                db.execute(
                    "SELECT count(*) FROM jobs WHERE state IN ('QUEUED','RUNNING')"
                ).fetchone()[0]
                >= 8
            ):
                raise HTTPException(503, "Worker busy")
            job = row["id"] if row else str(uuid4())
            db.execute(
                """INSERT INTO jobs VALUES (?,?,?,?,?,?,'QUEUED',NULL,NULL)
                          ON CONFLICT(id) DO UPDATE SET state='QUEUED',error=NULL""",
                (job, project, revision, key, digest, payload),
            )
        background.add_task(self.run, job)
        return job

    async def run(self, job: str):
        async with self.worker:
            with self.store.transaction() as db:
                if not db.execute(
                    "UPDATE jobs SET state='RUNNING' WHERE id=? AND state='QUEUED'",
                    (job,),
                ).rowcount:
                    return
                row = db.execute("SELECT * FROM jobs WHERE id=?", (job,)).fetchone()
            try:
                req = Work.model_validate_json(row["payload"]).request
                async with asyncio.timeout(45):
                    if isinstance(req, Prompt):
                        result = await self.provider.generate(req)
                    elif isinstance(req, Speech):
                        with self.store.transaction() as db:
                            allowed = db.execute(
                                "SELECT 1 FROM recordings WHERE project=? AND asset=? AND duration=?",
                                (row["project"], str(req.asset), req.duration_ms),
                            ).fetchone()
                            if not allowed:
                                raise ValueError("Missing recording")
                        result = await self.provider.transcribe(req)
                    else:
                        result = await self.provider.synthesize(req)
                with self.store.transaction() as db:
                    fetch(db, row["project"], row["revision"])
                    db.execute(
                        """UPDATE jobs SET state='SUCCEEDED',result=?
                                  WHERE id=? AND state='RUNNING'""",
                        (result.model_dump_json(), job),
                    )
            except (Exception, asyncio.CancelledError) as error:
                with self.store.transaction() as db:
                    db.execute(
                        """UPDATE jobs SET state='FAILED',error='provider_failed'
                                  WHERE id=? AND state='RUNNING'""",
                        (job,),
                    )
                if isinstance(error, asyncio.CancelledError):
                    raise


@router.get("/v1/jobs/{job}")
def status(request: Request, job: UUID):
    with request.app.state.store.transaction() as db:
        row = db.execute(
            "SELECT id,state,error FROM jobs WHERE id=?", (str(job),)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Unknown job")
        return {**dict(row), "poll_after_ms": 1000}


@router.post("/v1/jobs/{job}/cancel")
def cancel(request: Request, job: UUID):
    with request.app.state.store.transaction() as db:
        db.execute(
            """UPDATE jobs SET state='CANCELLED',result=NULL WHERE id=?
                      AND state IN ('QUEUED','RUNNING')""",
            (str(job),),
        )
    return status(request, job)
