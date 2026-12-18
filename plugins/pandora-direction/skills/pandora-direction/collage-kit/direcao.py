# nao é l
"""Deterministic direction from local Short specs. No renderer or model needed."""
import os
import json
from pathlib import Path
import re


ROOT = Path(os.environ.get("YTS_WORKSPACE") or os.getcwd()).resolve()   # workspace root
NATIVE = {"house", "church", "wind_face", "water_wave", "dashing_away", "face_with_rolling_eyes",
          "speech_balloon", "thumbs_up"}

# Prefer a concrete object from the opening over reaction icons from later beats.
OBJECTS = [
    (r"\b(vila|casa)\b", "house"),
    (r"\bprédio", "office_building"),
    (r"\bcacto", "cactus"),
    (r"\b(chove|chuva)", "cloud_with_rain"),
    (r"\b(sol|sombra)\b", "alarm_clock"),
    (r"\b(torneira|água)\b", "droplet"),
    (r"\b(ilumin|luz)", "light_bulb"),
    (r"\b(mar|onda)\b", "water_wave"),
]


def split_question(text):
    text = text.strip()
    if not text.endswith(("?", "?!")):
        return text, ""
    pos = max((m.end() for m in re.finditer(r"(?<![.])[.!:](?![.])\s+", text)), default=0)
    return text[:pos].strip(), text[pos:]


def fits_hook(text):
    words = text.split()
    return (3 <= len(words) <= 5 and len(" ".join(words[:2])) <= 20
            and len(" ".join(words[2:])) <= 36)


def opening(line, place):
    cards = [b["text"].strip(" →←") for b in line["beats"]
             if b["scene"] in ("card", "stamp")]
    candidates = []
    if cards:
        candidates.append(cards[0])
        candidates.extend(c for c in cards[1:] if c.endswith("?"))
        if len(cards[0].split()) <= 2 and not cards[0].endswith("?"):
            candidates.append(f"{cards[0]}? COMO ASSIM?")
        candidates.extend(cards[1:])
    candidates.extend(re.split(r"(?<=[.!?])\s+", line["text"]))
    if place:
        candidates.append(f"O QUE ACONTECEU EM {place}?")
    for text in candidates:
        if fits_hook(text):
            return text.upper()
    return "O QUE ACONTECEU AQUI?"


def final_words(body):
    # Only use a suffix of the cached line so the last word stays synchronized.
    parts = re.split(r"(?<=[.!?:…])\s+|,\s+", body.strip())
    phrase = parts.pop()
    while parts and len(phrase.split()) < 3:
        phrase = parts.pop() + " " + phrase
    if len(phrase) > 32:
        words = phrase.split()
        for i in range(max(1, len(words)-5), len(words)-1):
            if len(" ".join(words[i:])) <= 32 and words[i].lower() not in {
                    "que", "de", "da", "do", "pra", "e", "ou", "causa", "você", "vez", "é"}:
                phrase = " ".join(words[i:])
                break
    return phrase.upper()


def proof_credit(beats, spec_path):
    proofs = [b for b in beats if b["scene"] == "proof"]
    if not proofs:
        return ""
    package = spec_path.parent.parent / "upload.md"
    notes = package.read_text(encoding="utf-8-sig").splitlines() if package.exists() else []
    credits = []
    for b in proofs:
        source = b.get("source", "").strip()
        if not source:
            raise ValueError("Prova sem crédito na spec")
        author = source.partition(":")[-1].strip()
        matches = [row.strip() for row in notes if author in row and "https://" in row]
        credits.append(matches[0] if len(matches) == 1 else source)
    return " · ".join(dict.fromkeys(credits))


def generate(spec, spec_path):
    lines = [l for l in spec["lines"] if not l.get("wide")]
    beats = [b for l in lines for b in l.get("beats", [])]
    place = re.split(r"\s*[(：:]", spec.get("chapter", ""), maxsplit=1)[0].strip().upper()
    hook = opening(lines[0], place)
    intro = lines[0]["text"].casefold()
    arts = [b["art"] for b in beats if b["scene"] == "art"]
    choices = [art for pattern, art in OBJECTS if re.search(pattern, intro)] + arts
    obj = next((a for a in choices if a in NATIVE or
                (ROOT/"brand/art/fluent-emoji"/(a+".png")).is_file()), "speech_balloon")
    clips = list(dict.fromkeys(b["clip"] for b in beats if b["scene"] == "clip"))
    if not clips:
        raise ValueError("Falta um clip de abertura na spec")
    photos = [name for name in clips if name.startswith("ph_")]
    # Keep the first landscape behind the moving object. Never crop a proof.
    cut = next((name for name in photos if name != clips[0] and
                any(k in name.split("_") for k in ("casa","cacto","barco","car","tap","lagoa","skyline"))),
               next((name for name in photos if name != clips[0]), clips[0]))
    body, question = split_question(lines[-1]["text"])
    if not body:
        body = lines[-2]["text"] if len(lines)>1 else ""
    if not body:
        raise ValueError("Falta uma fala separada para o fecho")
    labels = {}
    for i, line in enumerate(lines[1:-1], 2):
        if any(b["scene"] in ("stamp","card","number") and not b.get("at")
               for b in line.get("beats", [])):
            continue
        if place and len(place) <= 24 and place in line["text"].upper():
            labels[str(i)] = place
        elif any(b["scene"] == "proof" for b in line.get("beats", [])):
            labels[str(i)] = "FOTO DE ARQUIVO"
    return dict(gancho=hook, objeto=obj, recorte=cut, credito_prova=proof_credit(beats, spec_path),
                rotulos=labels, pergunta=question.upper() if 0 < len(question) <= 24 else "E VOCÊ?",
                fecho=final_words(body))


def ensure_direction(spec, spec_path, out):
    path = out/"direcao.json"
    if not path.exists():
        data = generate(spec, spec_path)
        out.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf8", newline="\n") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
        except FileExistsError:
            pass  # Another local thread supplied direction in the meantime.
    return json.loads(path.read_text(encoding="utf-8-sig"))
