#!/usr/bin/env python3
"""Check that this machine and a workspace are ready. Prints OK / WARN / FAIL with a fix hint; never prints secret values.

  python scripts/doctor.py                       # tools only
  python scripts/doctor.py --workspace ~/my-channels
Exit code 1 when a required item fails.
"""
import argparse
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

REQ, OPT = "required", "optional"


def has_module(name):
    try:
        importlib.import_module(name)
        return True
    except Exception:
        return False


def version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return (out.stdout or out.stderr).splitlines()[0]
    except Exception:
        return ""


def env_keys(ws):
    f = ws / ".env"
    keys = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, _, v = line.partition("=")
                keys[k.strip()] = bool(v.split("#")[0].strip().strip('"'))
    return keys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace")
    a = ap.parse_args()
    rows = []

    def add(level, name, ok, hint=""):
        rows.append((level, name, ok, hint))

    add(REQ, "Python >= 3.9", sys.version_info >= (3, 9), "install Python 3.9+")
    for tool in ("ffmpeg", "ffprobe"):
        add(REQ, tool, shutil.which(tool) is not None, "install FFmpeg and put it on PATH (https://ffmpeg.org)")
    add(REQ, "Pillow", has_module("PIL"), "pip install pillow")
    add(REQ, "NumPy", has_module("numpy"), "pip install numpy")
    add(OPT, "edge-tts (free voice)", has_module("edge_tts"), "pip install edge-tts   (the default free voice engine)")
    add(OPT, "faster-whisper (voice check)", has_module("faster_whisper"), "pip install faster-whisper   (voicecheck.py)")
    add(OPT, "Node.js (collage kit QA)", shutil.which("node") is not None, "install Node 20+   (only for pandora-direction/collage-kit)")
    add(OPT, "git", shutil.which("git") is not None, "install git (needed for the multi-agent rules and fetch_integrations)")

    if a.workspace:
        ws = Path(a.workspace).expanduser().resolve()
        add(REQ, "workspace exists", ws.is_dir(), f"python scripts/init_workspace.py --dest {ws}")
        add(REQ, "CONTEXT.md", (ws / "CONTEXT.md").exists(), "copy templates/workspace/CONTEXT.md")
        add(REQ, "channels/ has a profile", any(p.name != "_template.md" for p in (ws / "channels").glob("*.md")) if (ws / "channels").is_dir() else False,
            "create channels/<slug>.md (run the channel-profile skill)")
        add(REQ, ".env present", (ws / ".env").exists(), "cp .env.example .env")
        keys = env_keys(ws)
        add(OPT, "YT_API_KEY set (trends, metrics)", keys.get("YT_API_KEY", False), "create a free YouTube Data API v3 key and add it to .env")
        add(OPT, "ELEVENLABS_API_KEY set (paid voice)", keys.get("ELEVENLABS_API_KEY", False), "only if you approved the paid voice")
        gi = ws / ".gitignore"
        add(REQ, ".gitignore ignores .env", gi.exists() and ".env" in gi.read_text(encoding="utf-8"), "add .env to .gitignore")
    width = max(len(r[1]) for r in rows)
    bad = 0
    for level, name, ok, hint in rows:
        tag = "OK  " if ok else ("FAIL" if level == REQ else "WARN")
        bad += (not ok and level == REQ)
        print(f"{tag} {name:{width}s}" + ("" if ok else f"   -> {hint}"))
    ff = version(["ffmpeg", "-version"])
    if ff:
        print(f"\n{ff}")
    print("\nAll required checks passed." if not bad else f"\n{bad} required check(s) failed.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
