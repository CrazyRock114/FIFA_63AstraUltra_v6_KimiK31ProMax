#!/usr/bin/env python3
import argparse
import asyncio
import base64
import json
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path

import edge_tts

from build_commentary import OUT, extract_game, probe, sha256

SAMPLES = [
    {"id": "regular", "title": "常规开场", "key": "preview", "text": "比赛开始了。十号拿球，转身送到边路，队友已经快速跟上。"},
    {"id": "winner", "title": "绝杀", "key": "previewGoal", "text": "球进了！第九十分钟，二比一！这可能就是决定胜负的进球！"},
    {"id": "equalizer", "title": "扳平", "key": "previewLevel", "text": "球进了！二比二！第九十分钟，他们顽强地扳平了比分！"},
    {"id": "penalty", "title": "点球", "key": "previewPK", "text": "扑出来了！门将挡住了最后一个点球，比赛结束，他们赢得了冠军！"},
    {"id": "name-viana", "title": "人名 · 维亚纳", "currentText": "维亚纳！", "text": "这个进球属于维亚纳！他抢到落点，头球破门。"},
    {"id": "name-vinicius", "title": "人名 · 维尼修斯", "currentText": "维尼修斯！", "text": "维尼修斯从左路启动，连续摆脱以后送出传中。"},
    {"id": "name-qubo", "title": "人名 · 曲波", "currentText": "曲波！", "text": "曲波高速前插，甩开了后卫，形成单刀！"},
    {"id": "name-davi", "title": "人名 · 达维", "currentText": "达维！", "text": "进球的是达维！他冷静地把球送进了球门。"},
    {"id": "goal-result", "title": "连播 · 结果", "currentText": "进了！一个漂亮的头球！一比零！", "currentSegments": ["进了！一个漂亮的头球！", "一比零！"], "text": "球进了！一次漂亮的头球，场上比分变成一比零。"},
    {"id": "goal-scorer", "title": "连播 · 人物", "currentText": "七号，把握住了机会！", "text": "进球的是七号迪亚拉，他把握住了这次机会。"},
    {"id": "goal-analysis", "title": "连播 · 复盘", "currentText": "这个直塞一下子就把防线打穿了。", "text": "这脚直塞时机恰到好处，一下子撕开了对方的防线。"},
    {"id": "midfield", "title": "常规中场", "currentText": "两边都在争这块地方。", "text": "双方在中场展开争夺，都在耐心等待向前的机会。"},
]
VARIANTS = [
    {"id": "yunjian", "label": "云健 · 体育 +8%", "voice": "zh-CN-YunjianNeural", "personality": "Sports / Passion", "rate": "+8%", "pitch": "+0Hz"},
]


def audio_properties(path):
    result = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_name,sample_rate,channels,bit_rate",
        "-of", "json", str(path),
    ], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    stream = data["streams"][0]
    return {
        "durationMs": round(float(data["format"]["duration"]) * 1000),
        "codec": stream["codec_name"],
        "sampleRate": int(stream["sample_rate"]),
        "channels": int(stream["channels"]),
        "bitRate": int(stream["bit_rate"]),
    }


def trim_points(path):
    result = subprocess.run([
        "ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "24000",
        "-f", "s16le", "pipe:1",
    ], capture_output=True, check=True)
    samples = array("h")
    samples.frombytes(result.stdout)
    if sys.byteorder != "little":
        samples.byteswap()
    window = 240
    active = []
    for start in range(0, len(samples), window):
        chunk = samples[start:start + window]
        if chunk and max(max(chunk), -min(chunk)) >= 180:
            active.append(start)
    if not active:
        return 0.0, len(samples) / 24000
    start = max(0.0, active[0] / 24000 - 0.025)
    end = min(len(samples) / 24000, (active[-1] + window) / 24000 + 0.045)
    return start, end


async def create_one(sample, variant, semaphore, force=False):
    target = OUT / "audio" / f"{sample['id']}-{variant['id']}.mp3"
    sidecar = target.with_suffix(".json")
    if target.exists() and sidecar.exists() and not force:
        return target
    async with semaphore:
        last_error = None
        for attempt in range(3):
            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    raw = Path(temp_dir) / "raw.mp3"
                    trimmed = Path(temp_dir) / "trimmed.mp3"
                    synthesis_text = sample.get("synthesisTextByVoice", {}).get(variant["voice"], sample["text"])
                    communicate = edge_tts.Communicate(
                        synthesis_text, variant["voice"],
                        rate=variant.get("rate", "+0%"), pitch=variant.get("pitch", "+0Hz"), volume=variant.get("volume", "+0%"),
                        connect_timeout=20, receive_timeout=60,
                    )
                    await communicate.save(str(raw))
                    raw_duration = audio_properties(raw)["durationMs"]
                    start, end = trim_points(raw)
                    subprocess.run([
                        "ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
                        "-i", str(raw), "-map", "0:a", "-c:a", "copy", str(trimmed),
                    ], check=True)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(trimmed.read_bytes())
                    sidecar.write_text(json.dumps({
                        "rawDurationMs": raw_duration,
                        "trimStartMs": round(start * 1000),
                        "trimEndMs": max(0, round(raw_duration - end * 1000)),
                    }, indent=2) + "\n", encoding="utf-8")
                    return target
            except Exception as error:
                last_error = error
                await asyncio.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Failed to generate {sample['id']} / {variant['id']}: {last_error}")


async def generate(samples, force=False, voice_filter=None):
    voices = await edge_tts.list_voices()
    available = {voice["ShortName"] for voice in voices}
    missing = [variant["voice"] for variant in VARIANTS if variant["voice"] not in available]
    if missing:
        raise RuntimeError(f"Voices unavailable: {missing}")
    semaphore = asyncio.Semaphore(3)
    jobs = [
        create_one(sample, variant, semaphore, force)
        for sample in samples for variant in VARIANTS
        if not voice_filter or variant["id"] == voice_filter
    ]
    for index, result in enumerate(asyncio.as_completed(jobs), 1):
        path = await result
        print(f"  {index}/{len(jobs)} {path.name}", flush=True)


def build_samples():
    _, voices, library = extract_game()
    resolved = []
    for definition in SAMPLES:
        sample = dict(definition)
        if "key" in sample:
            sample["currentText"] = library[sample["key"]][0][0]
        current_segments = sample.get("currentSegments", [sample["currentText"]])
        for text in current_segments:
            if text not in voices:
                raise RuntimeError(f"Current audio is missing: {text}")
        sample["variants"] = []
        for variant in VARIANTS:
            path = OUT / "audio" / f"{sample['id']}-{variant['id']}.mp3"
            trim = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
            data = {
                "id": f"sample_{sample['id']}_{variant['id']}",
                "label": variant["label"],
                "voice": variant["voice"],
                "personality": variant["personality"],
                "style": "neural-default",
                "rate": variant.get("rate", "+0%"),
                "pitch": variant.get("pitch", "+0Hz"),
                "text": sample["text"],
                "synthesisText": sample.get("synthesisTextByVoice", {}).get(variant["voice"], sample["text"]),
                "textHash": sha256(sample["text"].encode("utf-8")),
                "audioKey": path.stem,
                "audioHash": sha256(path.read_bytes()),
                "audio": f"audio/{path.name}",
                **audio_properties(path),
                "trimStartMs": trim["trimStartMs"],
                "trimEndMs": trim["trimEndMs"],
                "rawDurationMs": trim["rawDurationMs"],
            }
            sample["variants"].append(data)
        resolved.append(sample)
    return voices, resolved


def write_data():
    voices, samples = build_samples()
    runtime = {
        "schemaVersion": 3,
        "note": "已选定云健体育声线，语速提高 8%，音高不变；完整句一次合成，首尾静音已裁切，全部音频内嵌后可离线播放。",
        "samples": [],
    }
    public = {"schemaVersion": 3, "note": runtime["note"], "samples": samples}
    for sample in samples:
        item = {key: value for key, value in sample.items() if key not in ("variants", "key")}
        current_segments = sample.get("currentSegments", [sample["currentText"]])
        segment_data = [probe((text, voices[text]))[1] for text in current_segments]
        current = dict(segment_data[0])
        current.update({
            "sourceClipIds": [data["id"] for data in segment_data],
            "id": f"sample_{sample['id']}_current",
            "label": "原版基线",
            "text": sample["currentText"],
            "textHash": sha256(sample["currentText"].encode("utf-8")),
            "durationMs": sum(data["durationMs"] for data in segment_data) + 70 * (len(segment_data) - 1),
        })
        if len(current_segments) == 1:
            current["audio"] = voices[current_segments[0]]
        else:
            current["audioSegments"] = [voices[text] for text in current_segments]
        item["variants"] = [current]
        for variant in sample["variants"]:
            data = dict(variant)
            data["audio"] = base64.b64encode((OUT / variant["audio"]).read_bytes()).decode("ascii")
            item["variants"].append(data)
        runtime["samples"].append(item)
    (OUT / "samples.json").write_text(json.dumps(public, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "samples-runtime.json").write_text(json.dumps(runtime, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {len(samples)} samples and {len(samples) * (1 + len(VARIANTS))} playable versions")


def main():
    parser = argparse.ArgumentParser(description="Generate natural Chinese commentary voice candidates")
    parser.add_argument("--offline", action="store_true", help="Only rebuild metadata from existing audio")
    parser.add_argument("--force", action="store_true", help="Regenerate existing candidate audio")
    parser.add_argument("--sample", action="append", help="Generate only the selected sample ID")
    parser.add_argument("--voice", choices=[variant["id"] for variant in VARIANTS], help="Generate only the selected voice")
    args = parser.parse_args()
    selected = []
    _, _, library = extract_game()
    for definition in SAMPLES:
        if args.sample and definition["id"] not in args.sample:
            continue
        sample = dict(definition)
        if "key" in sample:
            sample["currentText"] = library[sample["key"]][0][0]
        selected.append(sample)
    if not args.offline:
        asyncio.run(generate(selected, args.force, args.voice))
    if not args.sample:
        write_data()


if __name__ == "__main__":
    main()
