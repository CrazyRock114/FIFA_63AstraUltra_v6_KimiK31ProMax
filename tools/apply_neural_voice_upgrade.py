#!/usr/bin/env python3
import json
import re
from pathlib import Path

from build_commentary import GAME, OUT, sha256

html = GAME.read_text(encoding="utf-8")
samples = json.loads((OUT / "samples.json").read_text(encoding="utf-8"))
runtime_text = (OUT / "samples-runtime.json").read_text(encoding="utf-8")
runtime = json.loads(runtime_text)
lab_script = Path(__file__).with_name("voice_lab.js").read_text(encoding="utf-8")

variants = [variant for sample in samples["samples"] for variant in sample["variants"]]
if len(samples["samples"]) != 12 or len(variants) != 12:
    raise RuntimeError("Expected 12 samples and 12 accelerated Yunjian clips")
for variant in variants:
    if not (OUT / variant["audio"]).is_file():
        raise RuntimeError(f"Missing candidate audio: {variant['audio']}")

start_tag = '<script id="striker-voice-lab-data" type="application/json">'
start = html.index(start_tag)
data_start = start + len(start_tag)
data_end = html.index("</script>", data_start)
html = html[:data_start] + runtime_text.replace("</", "<\\/") + html[data_end:]

old_lab_start = '<script>(()=>{let data=JSON.parse(document.getElementById("striker-voice-lab-data")'
new_lab_start = '<script>\n(() => {\n  const data = JSON.parse(document.getElementById("striker-voice-lab-data")'
script_start = html.index(old_lab_start) if old_lab_start in html else html.index(new_lab_start)
script_end = html.index("</script>", script_start) + len("</script>")
html = html[:script_start] + "<script>\n" + lab_script + "\n</script>" + html[script_end:]

html, count = re.subn(
    r"中文解说 (?:A/B 实验室|自然人声试听)</span><small>[^<]*",
    "中文解说 自然人声试听</span><small>云健 +8% · 离线",
    html,
)
if count != 1:
    raise RuntimeError(f"Voice lab heading match count: {count}")
html, count = re.subn(
    r'<div class="voice-lab-actions">.*?</div>',
    '<div class="voice-lab-actions"></div>',
    html,
    count=1,
    flags=re.S,
)
if count != 1:
    raise RuntimeError("Cannot replace voice variant buttons")
html, count = re.subn(
    r'<div class="voice-lab-chain">.*?</div>',
    '<div class="voice-lab-chain"><span>完整进球连播</span></div>',
    html,
    count=1,
    flags=re.S,
)
if count != 1:
    raise RuntimeError("Cannot replace goal chain buttons")
html = html.replace("选择版本开始试听", "选择一种自然人声开始试听")

GAME.write_text(html, encoding="utf-8")
used = {Path(variant["audio"]).stem for variant in variants}
removed = 0
for path in (OUT / "audio").iterdir():
    if path.is_file() and path.suffix in (".mp3", ".json") and path.stem not in used:
        path.unlink()
        removed += 1

build_path = OUT / "build.json"
build = json.loads(build_path.read_text(encoding="utf-8"))
build.update({
    "outputSha256": sha256(GAME.read_bytes()),
    "outputBytes": GAME.stat().st_size,
    "samplesSha256": sha256((OUT / "samples-runtime.json").read_bytes()),
    "candidateSamples": 12,
    "candidateAudio": 12,
    "candidateVoices": 1,
    "voiceSchema": 3,
    "voiceGeneration": "Microsoft Edge neural voices",
})
build_path.write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Applied {build['candidateVoices']} neural voices / {len(variants)} clips; removed {removed} obsolete audio files")
