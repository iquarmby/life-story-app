import hashlib
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4


class Store:
    def __init__(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.root = root.resolve()
        with self.transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                db.execute("""CREATE TABLE projects (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, revision INTEGER NOT NULL,
                    recording INTEGER NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP,
                    creation_key TEXT UNIQUE, fingerprint TEXT NOT NULL)""")
                db.execute("""CREATE TABLE assets (
                    id TEXT PRIMARY KEY, project TEXT REFERENCES projects(id),
                    digest TEXT NOT NULL, size INTEGER NOT NULL)""")
                db.execute("PRAGMA user_version=1")
                version = 1
            if version == 1:
                db.execute("ALTER TABLE projects ADD COLUMN consent_version TEXT")
                db.execute("""CREATE TABLE songs(project TEXT PRIMARY KEY REFERENCES projects(id),
                            title TEXT, artist TEXT, version TEXT, seed TEXT)""")
                db.execute("""CREATE TABLE song_edits(project TEXT REFERENCES projects(id),
                            key TEXT, digest TEXT, revision INTEGER, PRIMARY KEY(project,key))""")
                db.execute("PRAGMA user_version=2")
                version = 2
            if version == 2:
                db.execute("""CREATE TABLE recordings(asset TEXT PRIMARY KEY REFERENCES assets(id),
                    project TEXT REFERENCES projects(id), request_key TEXT, revision INTEGER,
                    mime TEXT, duration INTEGER, UNIQUE(project,request_key))""")
                db.execute("PRAGMA user_version=3")
                version = 3
            if version == 3:
                db.execute("""CREATE TABLE jobs(id TEXT PRIMARY KEY, project TEXT REFERENCES projects(id),
                    revision INTEGER, key TEXT, digest TEXT, payload TEXT, state TEXT, result TEXT,
                    error TEXT, UNIQUE(project,key))""")
                db.execute("PRAGMA user_version=4")
                version = 4
            if version == 4:
                db.execute("""CREATE TABLE sessions(project TEXT PRIMARY KEY REFERENCES projects(id),
                    state TEXT, position INTEGER, question TEXT)""")
                db.execute("""CREATE TABLE actions(project TEXT REFERENCES projects(id),
                    key TEXT, digest TEXT, PRIMARY KEY(project,key))""")
                db.execute("""CREATE TABLE turns(id TEXT PRIMARY KEY, project TEXT REFERENCES projects(id),
                    position INTEGER, question TEXT, text TEXT, asset TEXT UNIQUE REFERENCES assets(id),
                    duration INTEGER, private INTEGER, UNIQUE(project,position))""")
                db.execute("PRAGMA user_version=5")
                version = 5
            if version == 5:
                db.execute("ALTER TABLE turns ADD COLUMN corrected INTEGER DEFAULT 0")
                db.execute("""CREATE TABLE claims(id TEXT PRIMARY KEY, turn TEXT REFERENCES turns(id),
                    text TEXT, status TEXT, supersedes TEXT REFERENCES claims(id), current INTEGER)""")
                db.execute("PRAGMA user_version=6")
                version = 6
            if version == 6:
                db.execute("""CREATE TABLE programmes(project TEXT PRIMARY KEY REFERENCES projects(id),
                    timeline TEXT, digest TEXT, approved INTEGER DEFAULT 0, output TEXT REFERENCES assets(id))""")
                db.execute("""CREATE TRIGGER invalidate AFTER UPDATE OF revision ON projects
                    BEGIN DELETE FROM programmes WHERE project=NEW.id; END""")
                db.execute("PRAGMA user_version=7")
                version = 7
            if version == 7:
                db.execute("CREATE TABLE deletions(id TEXT PRIMARY KEY)")
                db.execute("PRAGMA user_version=8")
                version = 8
            if version == 8:
                db.execute(
                    "CREATE TABLE cleanup_files(project TEXT REFERENCES deletions(id) ON DELETE CASCADE, asset TEXT)"
                )
                db.execute("PRAGMA user_version=9")
                version = 9
            if version == 9:
                db.execute(
                    "ALTER TABLE projects ADD COLUMN voice TEXT CHECK(voice IN ('bf_lily','bm_lewis'))"
                )
                db.execute("PRAGMA user_version=10")
            elif version != 10:
                raise RuntimeError("Unknown storage version")

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.root / "projects.sqlite")
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def path(self, project: str, asset: str) -> Path:
        folder = self.root / str(UUID(project))
        path = folder / str(UUID(asset))
        for item in (folder, path):
            if item.is_symlink() or item.is_junction() or item.resolve() != item:
                raise ValueError("Unsafe asset location")
        return path

    def save(self, project: str, data: bytes, register=None) -> str:
        asset = str(uuid4())
        path = self.path(project, asset)
        tmp = path.with_suffix(".part")
        published = False
        try:
            with self.transaction() as db:
                db.execute(
                    "INSERT INTO assets VALUES (?,?,?,?)",
                    (asset, project, hashlib.sha256(data).hexdigest(), len(data)),
                )
                if register:
                    register(db, asset)
                path.parent.mkdir(exist_ok=True)
                with tmp.open("xb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                tmp.replace(path)
                published = True
            return asset
        except BaseException:
            if published:
                path.unlink(missing_ok=True)
            raise
        finally:
            tmp.unlink(missing_ok=True)

    def read(self, project: str, asset: str) -> bytes:
        with self.transaction() as db:
            row = db.execute(
                "SELECT * FROM assets WHERE project=? AND id=?", (project, asset)
            ).fetchone()
            if not row:
                raise KeyError("Unknown asset")
            data = self.path(project, asset).read_bytes()
            if (
                len(data) != row["size"]
                or hashlib.sha256(data).hexdigest() != row["digest"]
            ):
                raise ValueError("Asset integrity check failed")
            return data
