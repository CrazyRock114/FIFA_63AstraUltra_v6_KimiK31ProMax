#!/usr/bin/env python3
import json
from pathlib import Path

from build_commentary import GAME, OUT, build_references, extract_game, sha256

ROOT = GAME.parent
TOOLS = Path(__file__).resolve().parent
OUTPUT = ROOT / "voice-library.html"


def main():
    _, voices, library = extract_game()
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    metadata = {item["id"]: item for item in manifest["clips"]}
    references, _ = build_references(library)
    clips = []
    by_id = {}
    for ref in references:
        clip_id = ref["clipId"]
        if clip_id not in by_id:
            item = metadata[clip_id]
            entry = {
                "id": item["id"],
                "text": item["text"],
                "lang": item["lang"],
                "voice": item["voice"],
                "rate": item.get("rate"),
                "pitch": item.get("pitch"),
                "durationMs": item["durationMs"],
                "textHash": item["textHash"],
                "audio": voices[item["text"]],
                "refs": [],
            }
            by_id[clip_id] = entry
            clips.append(entry)
        by_id[clip_id]["refs"].append({
            "eventKey": ref["eventKey"],
            "variantIndex": ref["variantIndex"],
        })
    data = {
        "schemaVersion": 1,
        "stats": {
            "clips": len(clips),
            "zh": sum(item["lang"] == "zh" for item in clips),
            "en": sum(item["lang"] == "en" for item in clips),
            "eventKeys": len(library),
        },
        "clips": clips,
    }
    html = Path(TOOLS / "voice_library_template.html").read_text(encoding="utf-8")
    style = Path(TOOLS / "voice_library.css").read_text(encoding="utf-8")
    script = Path(TOOLS / "voice_library.js").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*__STYLE__*/", style).replace("__DATA__", payload).replace("/*__APP__*/", script)
    OUTPUT.write_text(html, encoding="utf-8")
    build_path = OUT / "build.json"
    build = json.loads(build_path.read_text(encoding="utf-8"))
    build.update({
        "libraryFile": OUTPUT.name,
        "librarySha256": sha256(OUTPUT.read_bytes()),
        "libraryBytes": OUTPUT.stat().st_size,
        "libraryClips": len(clips),
    })
    build_path.write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Built {OUTPUT.name}: {len(clips)} clips, {data['stats']['zh']} zh / {data['stats']['en']} en")


if __name__ == "__main__":
    main()
