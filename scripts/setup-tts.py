"""Fetch only the pinned Kokoro ONNX weights and eight British styles."""

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "models/kokoro"
REV = "1939ad2a8e416c0acfeecc08a694d14ef25f2231"
FILES = {
    "tokenizer.json": "77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34",
    "onnx/model.onnx": "8fbea51ea711f2af382e88c833d9e288c6dc82ce5e98421ea61c058ce21a34cb",
    "voices/bf_alice.bin": "08afa6ba24da61ea5e8efa139e5aadc938d83f0a6da5a900adaf763ac1da5573",
    "voices/bf_emma.bin": "669fe0647f9dd04fcab92f1439a40eeb4c8b4ab1f82e4996fe3d918ce4a63b73",
    "voices/bf_isabella.bin": "3754352c4aaa46d17f27654ab7518d65b62ad6163a0f55a5f4330c2da2c4e94f",
    "voices/bf_lily.bin": "5e0ee32ebe64a467124976b14e69590746f1c4ce41a12b587a50c862edfea335",
    "voices/bm_daniel.bin": "6b3194bbceffb746733cbc22c8f593dd44e401a71d53895a2dca891bc595a1e8",
    "voices/bm_fable.bin": "f889083196807b4adb15e9204252165f503b8d33d3982e681c52443c49d798f1",
    "voices/bm_george.bin": "c4b235a4c1f2cd3b939fed08b899ce9385638b763f7b73a59616c4fc9bd6c9bc",
    "voices/bm_lewis.bin": "b8f671cef828c30e66fdf0b0756a76bba58f6bb3398cbbf27058642acbcedb97",
}
for name, expected in FILES.items():
    target = ROOT / name
    target.parent.mkdir(parents=True, exist_ok=True)
    path = target if target.exists() else target.with_suffix(".partial")
    if not target.exists():
        if path.exists():
            raise SystemExit(f"Inspect partial download for {name}")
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
                f"https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/{REV}/{name}",
            ],
            check=True,
        )
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise SystemExit(f"Checksum mismatch for {name}")
    if path != target:
        path.rename(target)
    print("Verified", name, flush=True)
