#!/usr/bin/env python3
import argparse
import json
import re
from datetime import date
from pathlib import Path

from build_commentary import GAME, OUT, sha256

ROOT = GAME.parent
VERSION_FILE = ROOT / "version.json"
BADGE_CLASS = "app-version"
CSS = ".app-version{position:absolute;right:var(--gutter);bottom:max(2.6vh,env(safe-area-inset-bottom));z-index:2;pointer-events:none;color:#ffffff80;font:500 10px/1.2 monospace;letter-spacing:.08em}"


def read_version():
    return json.loads(VERSION_FILE.read_text(encoding="utf-8"))


def parse(version):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        raise ValueError("Version must use MAJOR.MINOR.PATCH, for example 6.1.0")
    major, minor, patch = map(int, match.groups())
    return major * 10000 + minor * 100 + patch


def stamp(data):
    version = data["version"]
    code = parse(version)
    data.update({"versionCode": code, "updatedAt": date.today().isoformat()})
    VERSION_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    html = GAME.read_text(encoding="utf-8")
    meta = f'<meta name="app-version" content="{version}">'
    if '<meta name="app-version"' in html:
        html = re.sub(r'<meta name="app-version" content="[^"]+">', meta, html, count=1)
    else:
        html = html.replace('<meta name="theme-color" content="#06141e">', '<meta name="theme-color" content="#06141e">\n' + meta, 1)
    badge = f'<span id="appVersion" class="app-version" aria-label="游戏版本 {version}">v{version}</span>'
    if 'id="appVersion"' in html:
        html = re.sub(r'<span id="appVersion"[^>]*>[^<]*</span>', badge, html, count=1)
    else:
        html = html.replace('<section id="menu" aria-label="Kick off">', '<section id="menu" aria-label="Kick off">\n    ' + badge, 1)
    if CSS not in html:
        html = html.replace("</head>", "<style>" + CSS + "</style>\n</head>", 1)
    GAME.write_text(html, encoding="utf-8")
    build_path = OUT / "build.json"
    build = json.loads(build_path.read_text(encoding="utf-8"))
    build.update({
        "version": version,
        "versionCode": code,
        "versionUpdatedAt": data["updatedAt"],
        "outputSha256": sha256(GAME.read_bytes()),
        "outputBytes": GAME.stat().st_size,
    })
    build_path.write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def main():
    parser = argparse.ArgumentParser(description="Manage and stamp the Striker game version")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show")
    sub.add_parser("stamp")
    set_parser = sub.add_parser("set")
    set_parser.add_argument("version")
    bump_parser = sub.add_parser("bump")
    bump_parser.add_argument("part", choices=["major", "minor", "patch"])
    args = parser.parse_args()
    data = read_version()
    if args.command == "set":
        data["version"] = args.version
    elif args.command == "bump":
        major, minor, patch = map(int, data["version"].split("."))
        if args.part == "major":
            major, minor, patch = major + 1, 0, 0
        elif args.part == "minor":
            minor, patch = minor + 1, 0
        else:
            patch += 1
        data["version"] = f"{major}.{minor}.{patch}"
    if args.command != "show":
        stamp(data)
    print(json.dumps(read_version(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
