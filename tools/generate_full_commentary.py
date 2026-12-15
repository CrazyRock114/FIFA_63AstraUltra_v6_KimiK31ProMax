#!/usr/bin/env python3
import asyncio
import json
import subprocess
import tempfile
from pathlib import Path

import edge_tts

from build_commentary import OUT, build_references, extract_game, sha256
from generate_candidates import audio_properties, trim_points

VOICE = "zh-CN-YunjianNeural"
RATE = "+15%"
PITCH = "+0Hz"
AUDIO_DIR = OUT / "full-audio"
MANIFEST = OUT / "yunjian-15.json"


async def create_one(text, semaphore, force=False):
    from build_commentary import clip_id
    target = AUDIO_DIR / f"{clip_id(text)}.mp3"
    sidecar = target.with_suffix(".json")
    if target.exists() and sidecar.exists() and not force:
        saved = json.loads(sidecar.read_text(encoding="utf-8"))
        if saved.get("voice") == VOICE and saved.get("rate") == RATE:
            return
    async with semaphore:
        last_error = None
        for attempt in range(5):
            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    raw = Path(temp_dir) / "raw.mp3"
                    trimmed = Path(temp_dir) / "trimmed.mp3"
                    communicate = edge_tts.Communicate(
                        text, VOICE, rate=RATE, pitch=PITCH, volume="+0%",
                        connect_timeout=20, receive_timeout=60,
                    )
                    await communicate.save(str(raw))
                    raw_duration = audio_properties(raw)["durationMs"]
                    start, end = trim_points(raw)
                    subprocess.run([
                        "ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
                        "-i", str(raw), "-map", "0:a", "-c:a", "copy", str(trimmed),
                    ], check=True)
                    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(trimmed.read_bytes())
                    sidecar.write_text(json.dumps({
                        "voice": VOICE,
                        "rate": RATE,
                        "pitch": PITCH,
                        "rawDurationMs": raw_duration,
                        "sourceTrimStartMs": round(start * 1000),
                        "sourceTrimEndMs": max(0, round(raw_duration - end * 1000)),
                    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    return
            except Exception as error:
                last_error = error
                await asyncio.sleep(min(10, 1.5 * (attempt + 1)))
        raise RuntimeError(f"Failed to generate {text}: {last_error}")


async def generate(force=False):
    _, voices, library = extract_game()
    references, _ = build_references(library)
    texts = list(dict.fromkeys(ref["text"] for ref in references if ref["lang"] == "zh"))
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    semaphore = asyncio.Semaphore(3)
    jobs = [create_one(text, semaphore, force) for text in texts]
    for completed, result in enumerate(asyncio.as_completed(jobs), 1):
        await result
        if completed % 25 == 0 or completed == len(jobs):
            print(f"Generated {completed}/{len(jobs)} Chinese clips", flush=True)
    clips = []
    for text in texts:
        from build_commentary import clip_id
        path = AUDIO_DIR / f"{clip_id(text)}.mp3"
        sidecar = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        clips.append({
            "id": clip_id(text),
            "text": text,
            "lang": "zh",
            "voice": VOICE,
            "style": "neural-default",
            "rate": RATE,
            "pitch": PITCH,
            "textHash": sha256(text.encode("utf-8")),
            "audioKey": clip_id(text),
            "audioHash": sha256(path.read_bytes()),
            "audio": f"full-audio/{path.name}",
            **audio_properties(path),
            "trimStartMs": 0,
            "trimEndMs": 0,
            **sidecar,
        })
    manifest = {
        "schemaVersion": 3,
        "voice": VOICE,
        "rate": RATE,
        "pitch": PITCH,
        "stats": {"clips": len(clips), "language": "zh"},
        "clips": clips,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {MANIFEST.name}: {len(clips)} clips", flush=True)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Generate the complete Yunjian +15% Chinese commentary")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    asyncio.run(generate(args.force))


if __name__ == "__main__":
    main()
