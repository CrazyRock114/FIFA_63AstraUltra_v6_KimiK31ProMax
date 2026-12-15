#!/usr/bin/env python3
import argparse
import base64
import concurrent.futures
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = ROOT / "FIFA_63AstraUltra_v6.html"
OUT = ROOT / "commentary"
MANIFEST = OUT / "manifest.json"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def clip_id(text):
    return "clip_" + sha256(text.encode("utf-8"))[:16]


def extract_game(path=GAME):
    html = path.read_text(encoding="utf-8")
    voice_tag = '<script id="striker-voices" type="application/json">'
    voice_start = html.index(voice_tag) + len(voice_tag)
    voice_end = html.index("</script>", voice_start)
    voices = json.loads(html[voice_start:voice_end])

    fa_start = html.index("var fA=") + len("var fA=")
    depth = 0
    quote = None
    escaped = False
    fa_end = None
    for index in range(fa_start, len(html)):
        char = html[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ('"', "'"):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                fa_end = index + 1
                break
    if fa_end is None:
        raise ValueError("Cannot find the end of fA")
    literal = html[fa_start:fa_end]
    script = "let s='';process.stdin.on('data',d=>s+=d);process.stdin.on('end',()=>process.stdout.write(JSON.stringify(eval('('+s+')'))));"
    result = subprocess.run(["node", "-e", script], input=literal, text=True, capture_output=True, check=True)
    return html, voices, json.loads(result.stdout)


def build_references(library):
    references = []
    used = set()
    for event_key, variants in library.items():
        for variant_index, pair in enumerate(variants):
            for lang, text in zip(("zh", "en"), pair):
                if not text:
                    continue
                references.append({
                    "eventKey": event_key,
                    "variantIndex": variant_index,
                    "lang": lang,
                    "clipId": clip_id(text),
                    "text": text,
                })
                used.add(text)
    return references, used


def probe(item):
    text, encoded = item
    audio = base64.b64decode(encoded)
    with tempfile.NamedTemporaryFile(suffix=".mp3") as temp:
        temp.write(audio)
        temp.flush()
        result = subprocess.run([
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration:stream=codec_name,sample_rate,channels,bit_rate,duration",
            "-of", "json", temp.name,
        ], capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError(f"ffprobe failed for {text}: {result.stderr.decode('utf-8', 'replace')}")
    data = json.loads(result.stdout)
    stream = data["streams"][0]
    duration = float(data["format"].get("duration") or stream["duration"])
    return text, {
        "id": clip_id(text),
        "text": text,
        "lang": "zh" if any("\u3400" <= char <= "\u9fff" for char in text) else "en",
        "voice": "current",
        "style": "current",
        "durationMs": round(duration * 1000),
        "trimStartMs": 0,
        "trimEndMs": 0,
        "pauseAfterMs": 70 if any("\u3400" <= char <= "\u9fff" for char in text) else 55,
        "textHash": sha256(text.encode("utf-8")),
        "audioKey": clip_id(text),
        "audioHash": sha256(audio),
        "codec": stream.get("codec_name"),
        "sampleRate": int(stream.get("sample_rate", 0)),
        "channels": int(stream.get("channels", 0)),
        "bitRate": int(stream.get("bit_rate", 0)),
    }


def generate(workers):
    html, voices, library = extract_game()
    references, used = build_references(library)
    missing = sorted(used - voices.keys())
    orphaned = sorted(voices.keys() - used)
    if missing or orphaned:
        raise RuntimeError(f"missing={len(missing)}, orphaned={len(orphaned)}")
    OUT.mkdir(parents=True, exist_ok=True)
    cache_path = OUT / ".duration-cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    clips = []
    pending = []
    for text, encoded in voices.items():
        audio_hash = sha256(base64.b64decode(encoded))
        if cache.get(text, {}).get("audioHash") == audio_hash:
            clips.append(cache[text])
        else:
            pending.append((text, encoded))
    print(f"Probing {len(pending)} clips; reusing {len(clips)} cached durations", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for index, (text, data) in enumerate(pool.map(probe, pending), 1):
            clips.append(data)
            cache[text] = data
            if index % 100 == 0 or index == len(pending):
                print(f"  {index}/{len(pending)}", flush=True)
    clips.sort(key=lambda item: item["id"])
    references.sort(key=lambda item: (item["eventKey"], item["variantIndex"], item["lang"]))
    languages = {lang: sum(item["lang"] == lang for item in clips) for lang in ("zh", "en")}
    manifest = {
        "schemaVersion": 1,
        "source": GAME.name,
        "sourceSha256": sha256(GAME.read_bytes()),
        "stats": {
            "eventKeys": len(library),
            "variants": sum(len(items) for items in library.values()),
            "uniqueClips": len(clips),
            "missingCount": len(missing),
            "orphanedCount": len(orphaned),
            "languages": languages,
        },
        "clips": clips,
        "references": [{key: value for key, value in ref.items() if key != "text"} for ref in references],
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(manifest["stats"], ensure_ascii=False, indent=2))


def validate(decode=False):
    _, voices, library = extract_game()
    references, used = build_references(library)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    clips = {item["text"]: item for item in manifest["clips"]}
    missing = sorted(used - voices.keys())
    orphaned = sorted(voices.keys() - used)
    errors = []
    if missing:
        errors.append(f"missing audio: {len(missing)}")
    if orphaned:
        errors.append(f"orphaned audio: {len(orphaned)}")
    if set(clips) != set(voices):
        errors.append("manifest and audio text sets differ")
    ids = [item["id"] for item in manifest["clips"]]
    if len(ids) != len(set(ids)):
        errors.append("duplicate stable IDs")
    for text, item in clips.items():
        if item["textHash"] != sha256(text.encode("utf-8")):
            errors.append(f"text hash mismatch: {text}")
        if item["id"] != clip_id(text):
            errors.append(f"stable ID mismatch: {text}")
        if item["durationMs"] <= 0:
            errors.append(f"invalid duration: {text}")
        if decode:
            audio = base64.b64decode(voices[text])
            if item["audioHash"] != sha256(audio):
                errors.append(f"audio hash mismatch: {text}")
    if decode:
        def check(text):
            result = subprocess.run([
                "ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "null", "-",
            ], input=base64.b64decode(voices[text]), capture_output=True, timeout=30)
            return text, result.returncode, result.stderr.decode("utf-8", "replace")
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            for text, code, error in pool.map(check, voices):
                if code:
                    errors.append(f"decode failed: {text}: {error}")
    stats = {
        "eventKeys": len(library),
        "variants": sum(len(items) for items in library.values()),
        "uniqueClips": len(clips),
        "references": len(references),
        "missingCount": len(missing),
        "orphanedCount": len(orphaned),
        "decodeChecked": len(voices) if decode else 0,
        "errors": errors,
    }
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Build and validate Striker commentary metadata")
    sub = parser.add_subparsers(dest="command", required=True)
    generate_parser = sub.add_parser("generate")
    generate_parser.add_argument("--workers", type=int, default=12)
    validate_parser = sub.add_parser("validate")
    validate_parser.add_argument("--decode", action="store_true")
    args = parser.parse_args()
    if args.command == "generate":
        generate(args.workers)
    else:
        validate(args.decode)


if __name__ == "__main__":
    main()
