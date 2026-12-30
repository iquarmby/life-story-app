"""Generate the small local set of fixed presenter lines after Kokoro setup."""

from app.local_tts import KokoroCPU, LINES
from app.presenters import ROOT, SAMPLE, QUESTIONS, path, read_line

ROOT.mkdir(exist_ok=True, parents=True)
engine = KokoroCPU()
for voice in ("bf_lily", "bm_lewis"):
    for text in (SAMPLE, *QUESTIONS):
        dest = path(voice, text)
        if not dest.exists():
            data = engine.render(voice, LINES[text])
            temp = dest.with_suffix(".partial")
            with temp.open("xb") as stream:
                stream.write(data)
            temp.rename(dest)
        print(voice, text, read_line(voice, text)[1], "ms", flush=True)
