"""ElevenLabs connector (paid plan; spend only with the owner's approval). Standard library only.

  python elevenlabs.py usage                               plan, credits used/left this period
  python elevenlabs.py voices                              voices in the account (id, name, category)
  python elevenlabs.py create-voice NAME file1 [file2 ...] Instant Voice Clone from the owner's own recordings
  python elevenlabs.py tts jobs.json                       jobs = [{"text", "out", "voice_id"?, "model"?, "settings"?,
                                                                   "previous_text"?, "next_text"?, "lang"?}]

Rules:
- Only the owner's own voice (with consent) is ever cloned. Never a third party.
- The key lives in <workspace>/.env as ELEVENLABS_API_KEY and is never printed.
- Credits are limited (e.g. ~30-40k characters/month on a starter plan): `tts` refuses to run when the batch needs more characters
  than are left, and every call is appended to runs/_elevenlabs/usage.log. Callers cache by text, so a re-render of an
  unchanged line costs nothing.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("YTS_WORKSPACE") or os.getcwd()  # workspace root: channels/, runs/, brand/ live here
API = "https://api.elevenlabs.io/v1"
VOICES_FILE = os.environ.get("YTS_VOICES_FILE") or os.path.join(REPO, "voices.json")  # workspace file: name -> voice_id (ids are not secrets; see voices.example.json)
LOG = os.path.join(REPO, "runs", "_elevenlabs", "usage.log")
DEFAULT_MODEL = "eleven_multilingual_v2"
DEFAULT_SETTINGS = {"stability": 0.45, "similarity_boost": 0.8, "style": 0.15, "use_speaker_boost": True, "speed": 1.05}


def key():
    for line in open(os.path.join(REPO, ".env"), encoding="utf-8"):
        if line.startswith("ELEVENLABS_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("ELEVENLABS_API_KEY missing in .env")


def call(method, path, body=None, headers=None, raw=False):
    h = {"xi-api-key": key(), **(headers or {})}
    if isinstance(body, (dict, list)):
        body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=body, headers=h, method=method)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
                return data if raw else json.loads(data or b"{}")
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:400]
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            raise SystemExit(f"ElevenLabs {method} {path} -> HTTP {e.code}: {msg}")


def usage():
    s = call("GET", "/user/subscription")
    used, limit = s.get("character_count", 0), s.get("character_limit", 0)
    return {"tier": s.get("tier"), "used": used, "limit": limit, "left": limit - used,
            "resets": time.strftime("%Y-%m-%d", time.localtime(s.get("next_character_count_reset_unix", 0)))}


def log(entry):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(entry, at=time.strftime("%Y-%m-%dT%H:%M:%S")), ensure_ascii=False) + "\n")


def voices_map():
    return json.load(open(VOICES_FILE, encoding="utf-8")) if os.path.exists(VOICES_FILE) else {}


def voice_id(name_or_id):
    return voices_map().get(name_or_id, name_or_id)


def create_voice(name, files):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in (("name", name), ("description", "Owner's own voice (consent given)"),
                 ("remove_background_noise", "true")):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for p in files:
        parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{os.path.basename(p)}"\r\n'
                      f"Content-Type: audio/mpeg\r\n\r\n").encode() + open(p, "rb").read() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    r = call("POST", "/voices/add", b"".join(parts), {"Content-Type": f"multipart/form-data; boundary={boundary}"})
    m = voices_map()
    m[name] = r["voice_id"]
    json.dump(m, open(VOICES_FILE, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    log({"op": "create-voice", "name": name, "voice_id": r["voice_id"], "files": [os.path.basename(f) for f in files]})
    return r["voice_id"]


def tts(jobs):
    need = sum(len(j["text"]) for j in jobs)
    u = usage()
    if need > u["left"]:
        raise SystemExit(f"Not enough ElevenLabs credits: batch needs {need} characters, {u['left']} left "
                         f"(resets {u['resets']}). Nothing was generated.")
    for j in jobs:
        body = {"text": j["text"], "model_id": j.get("model", DEFAULT_MODEL),
                "voice_settings": dict(DEFAULT_SETTINGS, **j.get("settings", {}))}
        if j.get("lang"):
            body["language_code"] = j["lang"]
        if j.get("seed") is not None:  # same seed on every line of a Short: steadier accent/timbre across separate calls
            body["seed"] = int(j["seed"])
        for k in ("previous_text", "next_text"):  # keeps the intonation continuous across lines
            if j.get(k) and not body["model_id"].startswith("eleven_v3"):  # v3 rejects them (HTTP 400, 10/12/2026)
                body[k] = j[k]
        audio = call("POST", f"/text-to-speech/{voice_id(j.get('voice_id', 'owner'))}?output_format=mp3_44100_128",
                     body, {"Accept": "audio/mpeg"}, raw=True)
        os.makedirs(os.path.dirname(os.path.abspath(j["out"])), exist_ok=True)
        tmp = j["out"] + ".part"
        open(tmp, "wb").write(audio)
        os.replace(tmp, j["out"])
        log({"op": "tts", "chars": len(j["text"]), "model": body["model_id"], "out": os.path.relpath(j["out"], REPO)})
        print("wrote", j["out"], flush=True)
    print(f"used {need} characters; about {u['left'] - need} left until {u['resets']}")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "usage"
    if cmd == "usage":
        print(json.dumps(usage(), indent=2))
    elif cmd == "voices":
        for v in call("GET", "/voices").get("voices", []):
            print(v["voice_id"], v["category"], v["name"])
    elif cmd == "create-voice":
        print(create_voice(sys.argv[2], sys.argv[3:]))
    elif cmd == "tts":
        tts(json.load(open(sys.argv[2], encoding="utf-8")))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
