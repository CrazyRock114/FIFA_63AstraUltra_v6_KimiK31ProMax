#!/usr/bin/env python3
import base64
import json
import subprocess
import tempfile
from pathlib import Path

from build_commentary import GAME, OUT, extract_game, sha256

ROOT = GAME.parent
AUDIO_OUT = OUT / "opus32"
OUTPUT = ROOT / "opus-test.html"
SELECTED = [
    "哨声响了！比赛开始！",
    "进了！一个漂亮的头球！",
    "曲波！",
    "维亚纳！",
    "进啦！九十分钟，二比一！这球可能就是绝杀呀！",
    "扑出来啦！比赛结束！门将立功了！",
    "Here we go! We're under way!",
    "It's in! A towering header!",
]


def properties(path):
    result = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration:stream=sample_rate,channels,bit_rate",
        "-of", "json", str(path),
    ], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    stream = data["streams"][0]
    return {
        "durationMs": round(float(data["format"]["duration"]) * 1000),
        "sampleRate": int(stream["sample_rate"]),
        "channels": int(stream["channels"]),
        "bitRate": int(stream.get("bit_rate") or data["format"].get("bit_rate") or 0),
    }


def main():
    _, voices, _ = extract_game()
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    metadata = {item["text"]: item for item in manifest["clips"]}
    AUDIO_OUT.mkdir(parents=True, exist_ok=True)
    clips = []
    for text in SELECTED:
        source = metadata[text]
        mp3 = base64.b64decode(voices[text])
        target = AUDIO_OUT / f"{source['id']}.ogg"
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "input.mp3"
            input_path.write_bytes(mp3)
            subprocess.run([
                "ffmpeg", "-y", "-v", "error", "-i", str(input_path),
                "-map_metadata", "-1", "-c:a", "libopus", "-b:a", "32k",
                "-vbr", "on", "-application", "audio", "-ar", "48000", "-ac", "1", str(target),
            ], check=True)
            decode = subprocess.run(["ffmpeg", "-v", "error", "-i", str(target), "-f", "null", "-"], capture_output=True)
            if decode.returncode:
                raise RuntimeError(f"Opus decode failed: {text}: {decode.stderr.decode()}")
        opus = target.read_bytes()
        opus_properties = properties(target)
        clips.append({
            "id": source["id"],
            "text": text,
            "lang": source["lang"],
            "mp3Bytes": len(mp3),
            "opusBytes": len(opus),
            "savingPercent": round((1 - len(opus) / len(mp3)) * 100, 1),
            "mp3DurationMs": source["durationMs"],
            "opusDurationMs": opus_properties["durationMs"],
            "opusSampleRate": opus_properties["sampleRate"],
            "effectiveOpusKbps": round(len(opus) * 8 / opus_properties["durationMs"], 1),
            "mp3Sha256": sha256(mp3),
            "opusSha256": sha256(opus),
            "mp3": voices[text],
            "opus": base64.b64encode(opus).decode("ascii"),
        })
    summary = {
        "clips": len(clips),
        "mp3Bytes": sum(item["mp3Bytes"] for item in clips),
        "opusBytes": sum(item["opusBytes"] for item in clips),
    }
    summary["savingPercent"] = round((1 - summary["opusBytes"] / summary["mp3Bytes"]) * 100, 1)
    public = {
        "schemaVersion": 1,
        "codec": "Opus",
        "bitrate": "32k",
        "vbr": True,
        "summary": summary,
        "clips": [{key: value for key, value in item.items() if key not in ("mp3", "opus")} for item in clips],
    }
    (OUT / "opus32.json").write_text(json.dumps(public, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    data = json.dumps({"summary": summary, "clips": clips}, ensure_ascii=False, separators=(",", ":"))
    html = r'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#06141e"><title>Opus 32 kbps · A/B 音频测试</title><style>
:root{color-scheme:dark;--bg:#06141e;--accent:#c3ff26;--muted:#a5b7c0;--line:#ffffff20}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#eff6f8;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",sans-serif}main{width:min(1000px,calc(100% - 32px));margin:50px auto}h1{font-size:clamp(2em,5vw,3.8em);margin:.25em 0}h1 em{color:var(--accent);font-style:normal}.lead{color:var(--muted);line-height:1.7}.summary{display:flex;gap:22px;flex-wrap:wrap;padding:20px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:25px 0}.summary strong{color:var(--accent)}.clip{display:grid;grid-template-columns:1fr auto auto;gap:12px;align-items:center;padding:17px 0;border-bottom:1px solid var(--line)}.text{line-height:1.6;overflow-wrap:anywhere}.meta{color:var(--muted);font-size:.78em;margin-top:6px}.clip button,.stop{border:1px solid var(--line);background:#102630;color:#fff;padding:10px 14px;cursor:pointer;border-radius:5px}.clip button:hover,.stop:hover{border-color:var(--accent);color:var(--accent)}.opus{color:var(--accent)!important}.stop{margin-top:24px}.status{padding:14px;border-left:3px solid var(--accent);background:#0d222d;line-height:1.6;margin:20px 0}.note{color:var(--muted);font-size:.82em;line-height:1.7}@media(max-width:700px){.clip{grid-template-columns:1fr 1fr}.text{grid-column:1/-1}.clip button{width:100%}}
</style></head><body><main><div class="eyebrow">STRIKER 26 / AUDIO LAB</div><h1>MP3 对阵 <em>Opus 32 kbps</em></h1><p class="lead">相同文案、相同内容。比较实际文件大小、解码时长与听感。本页音频全部内嵌，可直接离线播放；正式游戏仍使用当前 MP3。</p><div class="summary" id="summary"></div><div class="status" id="status" role="status">请选择任意版本开始播放</div><section id="list"></section><button class="stop" id="stop">停止播放</button><p class="note">Opus 使用 32 kbps VBR、单声道、48 kHz。识别与听感是两项不同检查；请重点比较人名、喊叫句和句尾清晰度。</p></main><script id="test-data" type="application/json">__DATA__</script><script>
(()=>{const data=JSON.parse(document.getElementById('test-data').textContent),status=document.getElementById('status');let ctx=null,sources=[],ticket=0,cancel=null;const state=globalThis.OpusTestState={decision:'idle'};const summary=document.getElementById('summary');summary.textContent=`${data.summary.clips} 组 · MP3 ${(data.summary.mp3Bytes/1024).toFixed(1)} KiB → Opus ${(data.summary.opusBytes/1024).toFixed(1)} KiB · 减少 `;const strong=document.createElement('strong');strong.textContent=data.summary.savingPercent+'%';summary.append(strong);function stop(){ticket++;const reject=cancel;cancel=null;reject?.(new Error('interrupted'));for(const source of sources){try{source.stop()}catch{}}sources=[];state.decision='stopped'}async function play(id,format){stop();const mine=++ticket,clip=data.clips.find(item=>item.id===id);Object.assign(state,{decision:'loading',id,format,completed:0});try{if(!ctx)ctx=new(window.AudioContext||window.webkitAudioContext)();await ctx.resume();const bytes=Uint8Array.from(atob(clip[format]),c=>c.charCodeAt(0));const buffer=await ctx.decodeAudioData(bytes.buffer);if(mine!==ticket)return;await new Promise((resolve,reject)=>{cancel=reject;const source=ctx.createBufferSource();source.buffer=buffer;source.connect(ctx.destination);sources=[source];state.decision='playing';state.bufferDurationMs=Math.round(buffer.duration*1000);state.startedAt=performance.now();status.textContent=`正在播放 ${format==='opus'?'Opus 32':'MP3'} · ${clip.text}`;source.onended=()=>{if(mine!==ticket)return;cancel=null;sources=[];state.decision='ended';state.completed=1;state.endedAt=performance.now();status.textContent=`播放完成 · ${format==='opus'?'Opus 32':'MP3'} · 实际解码 ${(buffer.duration).toFixed(3)} 秒`;resolve()};source.start()})}catch(error){if(mine!==ticket)return;if(error.message!=='interrupted'){console.error(error);state.decision='error';status.textContent='解码或播放失败：'+error.message}}}const list=document.getElementById('list');for(const clip of data.clips){const row=document.createElement('div');row.className='clip';const text=document.createElement('div');text.className='text';text.textContent=clip.text;const meta=document.createElement('div');meta.className='meta';meta.textContent=`${clip.lang==='zh'?'中文':'English'} · MP3 ${clip.mp3Bytes} B → Opus ${clip.opusBytes} B · 减少 ${clip.savingPercent}% · ${clip.effectiveOpusKbps} kbps`;text.append(meta);const mp3=document.createElement('button');mp3.textContent='MP3 原版';mp3.addEventListener('click',()=>play(clip.id,'mp3'));const opus=document.createElement('button');opus.className='opus';opus.textContent='Opus 32';opus.addEventListener('click',()=>play(clip.id,'opus'));row.append(text,mp3,opus);list.append(row)}document.getElementById('stop').addEventListener('click',()=>stop());document.addEventListener('visibilitychange',()=>document.hidden&&stop());globalThis.OpusTest={play,stop,state,clips:data.clips.map(({id,text,lang,mp3Bytes,opusBytes})=>({id,text,lang,mp3Bytes,opusBytes}))}})();
</script></body></html>'''.replace('__DATA__',data)
    OUTPUT.write_text(html,encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    print(f'Built {OUTPUT.name}')


if __name__ == '__main__':
    main()
