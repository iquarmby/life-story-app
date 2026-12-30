"""Build a disposable source tree from Git-visible scaffold files."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
tools = root / "runtime/tools/ffmpeg-9.1-essentials_build/bin"
for name in ("ffmpeg", "ffprobe"):
    os.environ.setdefault(name.upper() + "_PATH", str(tools / (name + ".exe")))
paths = (
    subprocess.check_output(
        [
            "git",
            "ls-files",
            "-co",
            "--exclude-standard",
            "-z",
            "--",
            "app",
            "backend",
            "scripts",
            "docs/prompts/interviewer_v1.md",
        ],
        cwd=root,
    )
    .decode()
    .split("\0")
)
with tempfile.TemporaryDirectory(prefix="life test ") as temp:
    for path in filter(None, paths):
        source = root / path
        if source.is_symlink() or not source.resolve().is_relative_to(root):
            raise ValueError("Invalid source path")
        dest = Path(temp) / path
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, dest)
    for script in ["setup", "test"]:
        subprocess.run(
            ["powershell", "-NoProfile", "-File", f"scripts/{script}.ps1"],
            cwd=temp,
            check=True,
        )
    print("PASS disposable source tree")

