"""Download only the approved, revision-pinned model files during setup."""

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "models/faster-whisper-base.en"
REV = "3d3d5dee26484f91867d81cb899cfcf72b96be6c"
FILES = {
    "config.json": "594369787efe617005d199b03739ee0ead7e3ab7",
    "tokenizer.json": "15d7bdf9ba25718ca2504eec6a8f02bc55af0a6a",
    "vocabulary.txt": "ee695b8d3e3c10d488304e04468efec4ca27554a",
    "model.bin": "2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef",
}

ROOT.mkdir(parents=True, exist_ok=True)
for name, expected in FILES.items():
    target = ROOT / name
    path = target if target.exists() else ROOT / (name + ".partial")
    if not target.exists():
        if path.exists():
            raise SystemExit(f"Inspect partial file for {name}")
        subprocess.run(
            [
                "curl.exe",
                "--proto",
                "=https",
                "-fsSL",
                "--retry",
                "2",
                "-o",
                str(path),
                f"https://huggingface.co/Systran/faster-whisper-base.en/resolve/{REV}/{name}",
            ],
            check=True,
        )
    if name == "model.bin":
        with path.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
    else:
        data = path.read_bytes()
        digest = hashlib.sha1(
            f"blob {len(data)}\0".encode() + data, usedforsecurity=False
        ).hexdigest()
    if digest != expected:
        raise SystemExit(f"Unexpected checksum for {name}")
    if path != target:
        path.rename(target)
    print("Verified", name, flush=True)
