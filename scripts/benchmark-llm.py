"""Opt-in CPU benchmark with fixed synthetic inputs and a temporary loopback process."""

import asyncio
import hashlib
import http.client
import os
import secrets
import socket
import statistics
import subprocess
import time
from uuid import UUID

from app.local_llm import ROOT, Evidence, LocalInterviewer
from app.providers import Prompt
from app.routing import ProviderFailure

MODEL = ROOT / "models/Qwen3-1.7B-Q8_0.gguf"
SERVER = ROOT / "runtime/tools/llama-b13833/llama-server.exe"
SHA = "061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a"
CASES = (
    (
        (
            "I heard the song on the bus to my first job at a bakery.",
            "I remember the smell of cinnamon as I opened the bakery door.",
        ),
        ((), ("bus", "bakery", "first job"), ("cinnamon", "smell", "door")),
    ),
    (
        (
            "I played it on a blue guitar with my cousin.",
            "My cousin taught me the chords in a greenhouse during a thunderstorm.",
        ),
        ((), ("guitar", "cousin"), ("greenhouse", "thunder", "storm", "chord")),
    ),
    (
        (
            "I first heard it on a ferry to a small island.",
            "I watched a red kite above the harbour from the deck.",
        ),
        ((), ("ferry", "island"), ("kite", "harbour", "harbor", "deck")),
    ),
)


async def measure(port, token):
    times = []
    failures = 0
    for iteration, (answers, cues) in enumerate(CASES):
        turns = tuple(
            Evidence(id=UUID(int=i + 1), text=text) for i, text in enumerate(answers)
        )
        adapter = LocalInterviewer(port, token, turns)
        for index in range(3):
            prompt = Prompt(
                question_index=index, evidence=tuple(t.id for t in turns[:index])
            )
            start = time.perf_counter()
            try:
                answer = await adapter.generate(prompt)
            except ProviderFailure as error:
                print(
                    f"round {iteration + 1} question {index + 1} failure {error.code}",
                    flush=True,
                )
                failures += 1
                continue
            elapsed = time.perf_counter() - start
            times.append(elapsed)
            matched = not index or any(
                cue in answer.spoken_text.lower() for cue in cues[index]
            )
            failures += int(not matched)
            # This script has no user input and never opens the project database.
            print(
                f"round {iteration + 1} question {index + 1} {elapsed:.2f}s cue={matched} {answer.spoken_text}",
                flush=True,
            )
    if times:
        print(
            f"valid={len(times)}/9 median={statistics.median(times):.2f}s max={max(times):.2f}s"
        )
    if failures:
        raise SystemExit(f"{failures} failed schema, availability or detail checks")


def main():
    with MODEL.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA:
            raise SystemExit("Unexpected model checksum")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    token = secrets.token_urlsafe(32)
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper()
        in (
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "USERPROFILE",
            "LOCALAPPDATA",
            "APPDATA",
        )
    }
    env["LLAMA_API_KEY"] = token
    args = [
        str(SERVER),
        "-m",
        str(MODEL),
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--offline",
        "--no-webui",
        "--no-slots",
        "--log-disable",
        "--reasoning",
        "off",
        "--ctx-size",
        "2048",
        "--parallel",
        "1",
        "--threads",
        "6",
        "--n-gpu-layers",
        "0",
    ]
    start = time.perf_counter()
    with subprocess.Popen(
        args,
        cwd=SERVER.parent,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    ) as process:
        try:
            while time.perf_counter() - start < 90:
                if process.poll() is not None:
                    raise SystemExit(f"Server exited {process.returncode}")
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                try:
                    conn.request("GET", "/health")
                    if conn.getresponse().status == 200:
                        break
                except OSError:
                    pass
                finally:
                    conn.close()
                time.sleep(0.2)
            else:
                raise SystemExit("Server startup timed out")
            print(f"startup={time.perf_counter() - start:.2f}s", flush=True)
            asyncio.run(measure(port, token))
        finally:
            if process.poll() is None:
                process.terminate()


if __name__ == "__main__":
    main()
