"""Exercise the browser adapter with synthetic media, never a hardware device."""

import base64
import os
import subprocess
import tempfile
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from app.audio import inspect_audio

root = Path(__file__).resolve().parents[1]
chrome = Path(os.environ["ProgramFiles"]) / "Google/Chrome/Application/chrome.exe"
script = (root / "app/web/recorder.js").read_text()
test = """
(async () => {
 const adapter = new LocalRecorder();
 let denied = false;
 Object.defineProperty(navigator,'mediaDevices',{value:{
   getUserMedia: async () => {throw new DOMException('Denied','NotAllowedError');}
 }});
 try {await adapter.start();} catch(e) { denied = e.name === 'NotAllowedError'; }
 if(!denied) throw Error('denial');
 const context = new AudioContext();
 const dest = context.createMediaStreamDestination();
 const oscillator = context.createOscillator();
 oscillator.connect(dest);
 oscillator.start();
 navigator.mediaDevices.getUserMedia = async () => dest.stream;
 await context.resume();
 await adapter.start();
 const until = context.currentTime + 1.2;
 while(context.currentTime < until) await new Promise(resolve=>setTimeout(resolve,50));
 const bytes = await adapter.stop();
 if(dest.stream.getTracks().some(t=>t.readyState!=='ended')) throw Error('track');
 await adapter.play();
 adapter.dispose();
 await context.close();
 document.body.textContent='PASS'+btoa(String.fromCharCode(...bytes));
})().catch(e=>document.body.textContent='FAIL'+e.name+e.message);
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        page = (
            "<body><script>"
            + script
            + test
            + """
        new MutationObserver(()=>fetch('/',{method:'POST',body:document.body.textContent}))
          .observe(document.body,{childList:true});
        </script></body>"""
        )
        self.wfile.write(page.encode())

    def do_POST(self):
        self.server.result = self.rfile.read(
            min(100000, int(self.headers["Content-Length"]))
        )
        self.send_response(204)
        self.end_headers()


with (
    tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
    HTTPServer(("127.0.0.1", 0), Handler) as server,
):
    server.timeout = 1
    server.result = None
    with subprocess.Popen(
        [
            str(chrome),
            "--headless",
            "--disable-background-networking",
            "--no-first-run",
            "--mute-audio",
            "--autoplay-policy=no-user-gesture-required",
            "--use-fake-device-for-media-stream",
            "--user-data-dir=" + folder,
            f"http://127.0.0.1:{server.server_port}",
        ],
        stderr=subprocess.DEVNULL,
    ) as browser:
        try:
            deadline = time.monotonic() + 25
            while server.result is None and time.monotonic() < deadline:
                server.handle_request()
            assert server.result and server.result.startswith(b"PASS"), str(
                server.result
            )[:100]
            duration = inspect_audio(base64.b64decode(server.result[4:]), "audio/webm")
            assert 500 < duration < 3000, duration
            print(
                "PASS denial, retry, playback, stopped tracks, WebM duration", duration
            )
        finally:
            browser.terminate()
