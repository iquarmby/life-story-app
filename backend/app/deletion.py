from uuid import UUID

from fastapi import APIRouter, HTTPException, Request

from app.store import Store

router = APIRouter()


def cleanup(store: Store, pid: str):
    """Remove only server-generated names in this tombstoned project's directory."""
    with store.transaction() as db:
        if not db.execute("SELECT 1 FROM deletions WHERE id=?", (pid,)).fetchone():
            return
        folder = store.root / str(UUID(pid))
        if folder.is_symlink() or folder.is_junction() or folder.resolve() != folder:
            raise ValueError("Unexpected storage link")
        if folder.exists():
            owned = {
                r[0]
                for r in db.execute(
                    "SELECT asset FROM cleanup_files WHERE project=?", (pid,)
                )
            }
            for entry in folder.iterdir():
                if entry.is_symlink() or entry.is_junction() or not entry.is_file():
                    raise ValueError("Unexpected storage entry")
                name = entry.name.removesuffix(".part")
                if (
                    name not in owned
                    or name != str(UUID(name))
                    or entry.resolve().parent != folder
                ):
                    raise ValueError("Unexpected storage name")
                entry.unlink()
            folder.rmdir()
        db.execute("DELETE FROM deletions WHERE id=?", (pid,))


def recover(store: Store):
    with store.transaction() as db:
        ids = [row[0] for row in db.execute("SELECT id FROM deletions")]
    for pid in ids:
        try:
            cleanup(store, pid)
        except (OSError, ValueError):
            continue


@router.get("/v1/deletions")
def pending(request: Request):
    with request.app.state.store.transaction() as db:
        return [row[0] for row in db.execute("SELECT id FROM deletions")]


@router.delete("/v1/projects/{project}")
def delete_project(request: Request, project: UUID):
    store = request.app.state.store
    pid = str(project)
    with store.transaction() as db:
        if db.execute("SELECT 1 FROM projects WHERE id=?", (pid,)).fetchone():
            db.execute("INSERT INTO deletions VALUES(?)", (pid,))
            db.execute(
                "INSERT INTO cleanup_files SELECT project,id FROM assets WHERE project=?",
                (pid,),
            )
            db.execute(
                "DELETE FROM claims WHERE turn IN (SELECT id FROM turns WHERE project=?)",
                (pid,),
            )
            for table in (
                "jobs",
                "programmes",
                "actions",
                "sessions",
                "turns",
                "recordings",
                "song_edits",
                "songs",
                "assets",
            ):
                db.execute(f"DELETE FROM {table} WHERE project=?", (pid,))
            db.execute("DELETE FROM projects WHERE id=?", (pid,))
    try:
        cleanup(store, pid)
    except (OSError, ValueError):
        raise HTTPException(503, "Access revoked. File cleanup pending") from None
    return {"deleted": True}
