"""Build a portable offline listening page from the local synthetic benchmark."""

import base64
import html
import json
from pathlib import Path

from app.local_tts import LINES, VOICES

folder = Path(__file__).resolve().parents[1] / "runtime/voices"
data = json.loads((folder / "results.json").read_text(encoding="utf-8"))
assert data["lines"] == list(LINES)[:3]
assert [row["voice"] for row in data["rows"]] == list(VOICES)
page = (
    """<!doctype html>
<html lang="en-GB"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; media-src data:">
<title>Life in Eight Songs | Presenter auditions</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f3e9;color:#143a39;font:16px/1.5 system-ui}
header{background:#143a39;color:#fff7e0}main,header div{max-width:970px;margin:auto;padding:28px 24px}
header b{color:#ffbb87;letter-spacing:.16em;font-size:12px}h1,h2,p{margin:0}h1{font:clamp(32px,6vw,56px)/1.2 Georgia;margin:10px 0}
header p{max-width:720px;color:#d1e4dd}
blockquote{border-left:3px solid #d58252;padding-left:20px;margin:0 0 24px;font:21px/1.4 Georgia}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:14px;margin:18px 0}
article{border:1px solid #ced9d1;border-radius:18px;padding:18px;background:#fffdf8}
article:has(button[aria-pressed=true]){outline:2px solid #1b6861}
h2{font:28px Georgia}button{font:600 14px system-ui;color:#144843;border:1px solid #93aca3;border-radius:24px;padding:10px 16px;background:transparent;cursor:pointer}
button[aria-pressed=true]{background:#14534c;color:white}audio{width:100%;margin-top:12px;display:block}
.row{display:flex;justify-content:space-between;align-items:center;gap:6px}
small{color:#44685e}#status{font-weight:600}footer{padding:10px 0 24px;color:#44685e}
</style>
<header><div><b>LIFE IN EIGHT SONGS &nbsp; / &nbsp; VOICE TEST</b>
<h1>Who would you talk to?</h1>
<p>Eight synthetic British English voices, one script. Listen for warmth, space after the question and how naturally the presenter invites a memory.</p></div></header>
<main><blockquote>"""
    + html.escape(" ".join(data["lines"]))
    + """</blockquote>
<div class="row"><span aria-live="polite" id="status">All eight voices</span>
<button id="filter" aria-pressed="false">Shortlist only</button></div><section>"""
)
for row in data["rows"]:
    voice = row["voice"]
    name = voice[3:].capitalize()
    wav = base64.b64encode((folder / (voice + ".wav")).read_bytes()).decode()
    page += f"""<article><div class="row"><div><h2>{name}</h2>
    <small>{float(row["seconds"]):.2f} seconds &middot; {voice}</small></div>
    <button aria-label="Shortlist {name}" aria-pressed="false">Shortlist</button></div>
    <audio aria-label="Listen to {name}" controls preload="metadata" src="data:audio/wav;base64,{wav}"></audio></article>"""
page += """</section><footer>Local evaluation &middot; Kokoro 82M v1.0 &middot; 24 kHz mono<br>
Play a different sample to pause the current one. Your shortlist clears when you close or refresh the page.</footer></main>
<script>
const filter=document.querySelector('#filter'), cards=[...document.querySelectorAll('article')];
function update(){
 const selected=cards.filter(c=>c.querySelector('button').ariaPressed==='true');
 if(!selected.length)filter.ariaPressed='false';
 document.querySelector('#status').textContent=selected.length?selected.map(c=>c.querySelector('h2').textContent).join(', '):'All eight voices';
 filter.disabled=!selected.length;
 for(const card of cards){
 card.hidden=filter.ariaPressed==='true'&&!selected.includes(card);
 if(card.hidden)card.querySelector('audio').pause();
 }
}
for(const b of document.querySelectorAll('button')){
 b.onclick=()=>{b.ariaPressed=b.ariaPressed==='true'?'false':'true';
 if(b!==filter)b.textContent=b.ariaPressed==='true'?'Shortlisted':'Shortlist';
 update()};
}
for(const a of document.querySelectorAll('audio'))a.onplay=()=>{
 for(const other of document.querySelectorAll('audio'))if(other!==a)other.pause();
};
update();
</script></html>"""
(folder / "listen.html").write_text(page, encoding="utf-8")
