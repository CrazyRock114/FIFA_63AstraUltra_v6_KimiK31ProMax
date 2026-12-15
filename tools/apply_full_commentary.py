#!/usr/bin/env python3
import json
from pathlib import Path

from build_commentary import GAME, OUT, extract_game, sha256

VOICE_DATA = OUT / "yunjian-15.json"


def replace_script(html, marker, replacement):
    start = html.index(marker)
    end = html.index("</script>", start) + len("</script>")
    return html[:start] + replacement + html[end:]


def main():
    html, voices, _ = extract_game()
    production = json.loads(VOICE_DATA.read_text(encoding="utf-8"))
    chinese = {item["text"]: item for item in production["clips"]}
    chinese_texts = {text for text in voices if any("\u3400" <= char <= "\u9fff" for char in text)}
    if set(chinese) != chinese_texts or len(chinese) != 1082:
        raise RuntimeError(f"Chinese text coverage differs: generated={len(chinese)}, required={len(chinese_texts)}")

    for text, clip in chinese.items():
        path = OUT / clip["audio"]
        voices[text] = __import__("base64").b64encode(path.read_bytes()).decode("ascii")

    original_manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    old_clips = {item["text"]: item for item in original_manifest["clips"]}
    final_clips = []
    for text in voices:
        clip = dict(chinese.get(text) or old_clips[text])
        clip["trimStartMs"] = 0
        clip["trimEndMs"] = 0
        clip.setdefault("pauseAfterMs", 70 if clip["lang"] == "zh" else 55)
        final_clips.append(clip)
    final_clips.sort(key=lambda item: item["id"])
    original_manifest["clips"] = final_clips
    original_manifest["production"] = {
        "zh": {"voice": production["voice"], "rate": production["rate"], "pitch": production["pitch"]},
        "en": {"voice": "current"},
    }
    (OUT / "manifest.json").write_text(json.dumps(original_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    voice_tag = '<script id="striker-voices" type="application/json">'
    voice_json = json.dumps(voices, ensure_ascii=False, separators=(",", ":"))
    html = replace_script(html, voice_tag, voice_tag + voice_json + "</script>")

    runtime = {
        item["text"]: {
            "i": item["id"],
            "d": item["durationMs"],
            "s": 0,
            "e": 0,
            "p": item["pauseAfterMs"],
            "h": item["textHash"],
        }
        for item in final_clips
    }
    runtime_json = json.dumps(runtime, ensure_ascii=True, separators=(",", ":"))
    start = html.index("var VX=") + len("var VX=")
    end = html.index(",XD=globalThis.StrikerVoiceDiagnostics", start)
    html = html[:start] + runtime_json + html[end:]

    lab_data = '<script id="striker-voice-lab-data" type="application/json">'
    if lab_data in html:
        html = replace_script(html, lab_data, "")
    lab_script = '<script>\n(() => {\n  const data = JSON.parse(document.getElementById("striker-voice-lab-data")'
    if lab_script in html:
        html = replace_script(html, lab_script, "")
    hide_rule = '#veil[data-kind="setup"] .samples,#veil[data-kind="setup"] .voice-lab{display:none!important}'
    if hide_rule not in html:
        html = html.replace("</head>", "<style>" + hide_rule + "</style>\n</head>", 1)
    GAME.write_text(html, encoding="utf-8")

    build_path = OUT / "build.json"
    build = json.loads(build_path.read_text(encoding="utf-8"))
    for key in ("candidateSamples", "candidateAudio", "candidateVoices", "samplesSha256"):
        build.pop(key, None)
    build.update({
        "schemaVersion": 4,
        "voiceSchema": 4,
        "voiceGeneration": "zh-CN-YunjianNeural +15% for Chinese; original English clips",
        "outputSha256": sha256(GAME.read_bytes()),
        "outputBytes": GAME.stat().st_size,
        "manifestSha256": sha256((OUT / "manifest.json").read_bytes()),
        "fullChineseClips": len(chinese),
        "englishClips": len(voices) - len(chinese),
        "libraryFile": "voice-library.html",
    })
    build_path.write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Applied final voice to {len(chinese)} Chinese clips; kept {len(voices) - len(chinese)} English clips")


if __name__ == "__main__":
    main()
