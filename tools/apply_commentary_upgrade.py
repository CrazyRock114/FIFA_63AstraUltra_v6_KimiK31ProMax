#!/usr/bin/env python3
import json
from pathlib import Path

from build_commentary import GAME, OUT, sha256

HTML = GAME.read_text(encoding="utf-8")
manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
samples = (OUT / "samples-runtime.json").read_text(encoding="utf-8")


def replace_once(source, old, new):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one match, found {count}: {old[:100]}")
    return source.replace(old, new, 1)


runtime = {
    item["text"]: {
        "i": item["id"],
        "d": item["durationMs"],
        "s": item["trimStartMs"],
        "e": item["trimEndMs"],
        "p": item["pauseAfterMs"],
        "h": item["textHash"],
    }
    for item in manifest["clips"]
}
runtime_json = json.dumps(runtime, ensure_ascii=True, separators=(",", ":"))

start = HTML.index("var FE=typeof document")
end = HTML.index("function pE", start)
audio_init = """var FE=typeof document>"u"?null:document.getElementById("striker-voices"),_x=FE?JSON.parse(FE.textContent):{};FE?.remove();var VX=__RUNTIME__,XD=globalThis.StrikerVoiceDiagnostics=globalThis.StrikerVoiceDiagnostics||{events:[]};var $x=new Map,DU=N=>Array.isArray(N)?N.reduce((q,V,A)=>q+DU(V)+(A?(VX[V]?.p??70)/1e3:0),0):N in VX?Math.max(.01,(VX[N].d-(VX[N].s||0)-(VX[N].e||0))/1e3):Math.min(4,1+(N?.length||0)*.065);function rG(N,q){let V=N.sampleRate+"|"+q;if(!$x.has(V)){let A=Uint8Array.from(atob(_x[q]),x=>x.charCodeAt(0));$x.size>=32&&$x.delete($x.keys().next().value),$x.set(V,N.decodeAudioData(A.buffer).then(K=>(VX[q]&&(VX[q].d=Math.round(K.duration*1e3)),K)).catch(x=>{throw $x.delete(V),x}))}return $x.get(V)}"""
audio_init = audio_init.replace("__RUNTIME__", runtime_json)
HTML = HTML[:start] + audio_init + HTML[end:]

start = HTML.index("function nG(N,q)")
end = HTML.index("var{abs:LW", start)
audio_player = r'''function nG(N,q,V){let A=globalThis.speechSynthesis;if(!A){console.warn("[Striker] Speech synthesis unavailable",q),V?.();return}let x=/[\u3400-\u9FFF]/.test(q)?/^(zh|cmn)/i:/^en/i,i=N.reader=new SpeechSynthesisUtterance(q),C=!1,U=0,M=()=>{if(C)return;C=!0,clearTimeout(U),A.removeEventListener("voiceschanged",M);let s=A.getVoices(),o=s.find(t=>t.localService&&x.test(t.lang))||s.find(t=>x.test(t.lang));if(!o){console.warn("[Striker] No matching system voice",q),N.reader===i&&(N.reader=null),V?.();return}i.voice=o,i.lang=o.lang,i.volume=.84,i.rate=1.03,i.onstart=()=>pE(N,!0),i.onend=i.onerror=()=>{N.reader===i&&(N.reader=null,pE(N,!1),V?.())},A.speak(i)};A.getVoices().length?M():(A.addEventListener("voiceschanged",M,{once:!0}),U=setTimeout(M,450))}function Do(N,q,V=!1,C={}){let A=Array.isArray(q)?q:[q];if(!N?.ctx||N.failed||!N.enabled||!A.length)return!1;let M=A.filter(s=>!_x[s]);if(M.length){console.warn("[Striker] Missing commentary audio",M.map(s=>({id:VX[s]?.i||null,text:s}))),qi(N);let i=N.voiceTicket;return nG(N,A.join(/[\u3400-\u9FFF]/.test(A.join(""))?"":" "),()=>{N.voiceTicket===i&&C.onEnd?.({fallback:!0})}),!0}qi(N);let x=N.ctx,i=N.voiceTicket;return Promise.all(A.map(s=>rG(x,s))).then(s=>{if(N.voiceTicket!==i||!N.enabled)return;let o=x.createGain(),t=s.map(K=>{let l=x.createBufferSource();return l.buffer=K,l.connect(o),l});o.connect(N.master);let M=x.currentTime;o.gain.setValueAtTime(0,M),o.gain.linearRampToValueAtTime(V?1.16:1.07,M+.021),pE(N,!0);let U=t[0],E=M+.008,K=t.at(-1);N.voice={source:U,bus:o,sources:t};let X={eventKey:C.eventKey||"preview",clipIds:A.map(s=>VX[s]?.i||s),texts:A,scheduledStart:E,requestedAt:performance.now()};for(let[Q,L]of t.entries()){let l=VX[A[Q]]||{},c=(l.s||0)/1e3,p=Math.max(.01,L.buffer.duration-c-(l.e||0)/1e3);L.onended=()=>{Q===t.length-1&&o.disconnect();if(N.voiceTicket!==i)return;C.onSegment?.(Q,A[Q]),Q===t.length-1&&(N.voice?.source===U&&(N.voice=null,pE(N,!1)),XD.events.push({...X,actualEnd:performance.now(),audioEnd:x.currentTime,decision:"ended"}),C.onEnd?.({actualEnd:x.currentTime}))},L.start(E,c,p),E+=p+(Q<t.length-1?(l.p??70)/1e3:0)}XD.events.push({...X,actualStart:performance.now(),decision:"played"}),C.onStart?.(X)}).catch(s=>{console.warn("[Striker] Commentary decode failed",A,s),N.voiceTicket===i&&N.enabled&&nG(N,A.join(/[\u3400-\u9FFF]/.test(A.join(""))?"":" "),()=>C.onEnd?.({fallback:!0}))}),!0}'''
HTML = HTML[:start] + audio_player + HTML[end:]

old_say = "I&&Do(this.audio,E,q>=3),!0"
new_say = "I&&Do(this.audio,E,q>=3,{eventKey:N,onEnd:()=>{this.end=this.now,this.until=this.now+.23,this.level=0,this.follow&&this.follow.at==null&&(this.follow.at=this.now+(this.follow.delay??.18))}}),!0"
HTML = replace_once(HTML, old_say, new_say)
HTML = replace_once(
    HTML,
    "this.follow&&this.now>=this.follow.at&&!N.replay",
    "this.follow&&this.follow.at!=null&&this.now>=this.follow.at&&!N.replay",
)
HTML = replace_once(
    HTML,
    'this.follow={at:this.end+.2,key:O,extra:O===K?R:F?.length===2&&O!==S?S:"",focus:this.focus}',
    'this.follow={at:this.prefs.voice==="voice"&&this.prefs.sound?null:this.end+.2,delay:.18,key:O,extra:O===K?R:F?.length===2&&O!==S?S:"",focus:this.focus}',
)
HTML = replace_once(
    HTML,
    "}};var jA=N=>document.getElementById(N)",
    "}};globalThis.StrikerCommentary={stop:()=>MN.stop(),duration:DU,metadata:VX,diagnostics:XD,preview:(...N)=>MN.preview(...N),getState:()=>({voice:!!iN.voice,reader:!!iN.reader,ticket:iN.voiceTicket||0})};var jA=N=>document.getElementById(N)",
)

voice_end = HTML.index("</script>", HTML.index('<script id="striker-voices"')) + len("</script>")
lab_data = '\n<script id="striker-voice-lab-data" type="application/json">' + samples.replace("</", "<\\/") + "</script>"
HTML = HTML[:voice_end] + lab_data + HTML[voice_end:]

lab_html = '''</div><details class="voice-lab" id="voiceLab"><summary><span>中文解说 自然人声试听</span><small>云健 +8% · 离线</small></summary><div class="voice-lab-body"><label for="voiceLabSelect">试听场景</label><select id="voiceLabSelect"></select><div class="voice-lab-text" id="voiceLabText"></div><div class="voice-lab-actions"></div><div class="voice-lab-chain"><span>完整进球连播</span></div><div class="voice-lab-meta" id="voiceLabMeta" role="status">选择一种自然人声开始试听</div></div></details><div class="note" role="status" id="explain"></div>'''
HTML = replace_once(HTML, '</div><div class="note" role="status" id="explain"></div>', lab_html)

css = r'''
.voice-lab{margin-top:1.1em;border:1px solid #ffffff1c;background:#071923b8}
.voice-lab summary{cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:1em;padding:.9em 1em;color:var(--accent);font-weight:750;list-style:none}
.voice-lab summary::-webkit-details-marker{display:none}.voice-lab summary:after{content:'+';font-size:1.25em}.voice-lab[open] summary:after{content:'−'}
.voice-lab summary small{margin-left:auto;color:#9fb2bd;font-weight:500}.voice-lab-body{padding:0 1em 1em}
.voice-lab-body>label{display:block;margin:.15em 0 .45em;color:#9fb2bd;font-size:.82em}.voice-lab select{width:100%;padding:.65em;background:#102832;color:#fff;border:1px solid #ffffff24;border-radius:0}
.voice-lab-text{min-height:3.2em;padding:.85em 0;color:#fff;line-height:1.55}.voice-lab-actions,.voice-lab-chain{display:flex;gap:.45em;flex-wrap:wrap;align-items:center}
.voice-lab-chain{margin-top:.7em}.voice-lab-chain span{color:#9fb2bd;margin-right:auto;font-size:.82em}.voice-lab button{border:1px solid #ffffff24;background:#102832;color:#eaf3f5;padding:.58em .8em;cursor:pointer}
.voice-lab button:hover,.voice-lab button.audible{border-color:var(--accent);color:var(--accent)}.voice-lab-meta{min-height:1.5em;margin-top:.8em;color:#9fb2bd;font-size:.76em;line-height:1.5}
@media(max-width:520px){.voice-lab-chain span{flex-basis:100%}.voice-lab-actions button{flex:1;padding:.58em .3em}}
'''
HTML = HTML.replace("</head>", "<style>" + css + "</style>\n</head>", 1)

main_end = HTML.index("</script>", HTML.index("globalThis.StrikerCommentary=")) + len("</script>")

lab_script = "\n<script>\n" + Path(__file__).with_name("voice_lab.js").read_text(encoding="utf-8") + "\n</script>"
HTML = HTML[:main_end] + lab_script + HTML[main_end:]
GAME.write_text(HTML, encoding="utf-8")
build_info = {
    "schemaVersion": 1,
    "sourceFile": "baseline/FIFA_63AstraUltra_v6.html.gz",
    "sourceSha256": manifest["sourceSha256"],
    "outputFile": GAME.name,
    "outputSha256": sha256(GAME.read_bytes()),
    "outputBytes": GAME.stat().st_size,
    "manifestSha256": sha256((OUT / "manifest.json").read_bytes()),
    "samplesSha256": sha256((OUT / "samples-runtime.json").read_bytes()),
    "originalClips": len(manifest["clips"]),
    "candidateSamples": len(json.loads(samples)["samples"]),
    "candidateAudio": len(json.loads(samples)["samples"]) * (len(json.loads(samples)["samples"][0]["variants"]) - 1),
    "candidateVoices": len(json.loads(samples)["samples"][0]["variants"]) - 1,
    "voiceSchema": json.loads(samples)["schemaVersion"],
}
(OUT / "build.json").write_text(json.dumps(build_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Applied commentary upgrade: {len(manifest['clips'])} clips, {len(json.loads(samples)['samples'])} A/B samples")
