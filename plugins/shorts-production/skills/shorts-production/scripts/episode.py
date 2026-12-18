#!/usr/bin/env python3
"""Plan and check a weekly long video (the spine), before any voice or render.

Rules: <skills>/shorts-writer/assets/longform-block-template.md
Channel values: the `## Long-form spine` section of channels/<slug>.md (copy them into "settings").

  python episode.py plan --channel my-channel --week 2026-W50 [--target 630] [--block 38] [--hub MAP] > episode.json
  python episode.py check runs/<slug>/<week>/episode.json [--draft] [--description]
  python episode.py sync runs/<slug>/<week>/episode.json

A chapter with "block_spec" takes its fact verdict, sources, form, script and files from the block spec and the
week's fact-check.json (the same gate block.py enforces), never from hand-typed fields. `sync` writes them
into episode.json (and "s" from the rendered 16:9 file); `check` re-derives them on every run.

`check` prints errors and warnings, the timeline, and the YouTube chapters list.
It exits 1 on errors. --draft turns the fact-check and TODO errors into warnings.
Durations come from "s" when given (measured after render). Otherwise they are
estimated from the word count at settings.wps words per second.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

DEFAULTS = dict(
    target_s=630, min_s=480, max_s=720,
    block_min=30, block_max=45, bridge_min=5, bridge_max=8,
    promise_min=8, promise_max=12, card_s=1.5, title_card_s=2.0,
    rehook_extra_s=3.0, hook_trim_s=2.5,
    recap_s=(4, 6), take_s=(3, 8), prompt_s=(5, 8), pointer_s=(4, 6), endscreen_s=20,
    chapters_min=10, chapters_max=15, sting_s=1.0, wps=2.9, block_est=38, pad_s=1.0,
    title_max=28, title_card_words=5, history=4,
    ai_line="Narration with a synthetic (AI) voice. Facts verified in 2 or more sources, listed above.",   # description line; set it in the language of the channel
)
BLOCK_FORMS = ("MAP", "BEFORE-AFTER", "QA", "NUMBER", "MYTH-FACT", "STORY")  # same list as engine/block.py
HUBS = ("NONE", "MAP", "TIMELINE", "SCALE", "BOARD")
BRIDGE_KINDS = ("card", "sting", "narrated")  # K-CARD only | K-STING + K-CARD | K-BRIDGE (voice) + K-CARD
# preset = how much spine a video gets; every piece comes from the channel kit (see spine-kit.md)
PRESETS = {
    "lean": dict(narrated_every=0, sting=False, rehooks=False),
    "standard": dict(narrated_every=3, sting=True, rehooks=True),
    "full": dict(narrated_every=1, sting=True, rehooks=True),
}
BRIDGE_TYPES = ("CONTRAST", "QUESTION", "NUMBER", "CLUE", "ESCALATION", "CALLBACK")
PROMPT_TYPES = ("VOTE", "YOUR-PLACE", "GUESS", "WOULD-YOU")
OUTRO_PARTS = ("recap", "take", "prompt", "pointer")  # take = our opinion; pointer = previous episode / series playlist
KNOBS = ("preset", "hub", "prompt_type", "bed", "sting_start")  # must differ from last week in >= 2


def knobs(ep):
    st = ep.get("settings", {})
    return {"preset": ep.get("preset"), "hub": ep.get("hub"), "prompt_type": ep.get("outro", {}).get("prompt_type"),
            "bed": st.get("bed", 1), "sting_start": st.get("sting_start", 1)}
TODO = "TODO"


def words(text):
    return len(re.findall(r"\w+", text or ""))


def norm(text):
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", t).split()


def dur(item, cfg, key="text"):
    if isinstance(item, dict) and item.get("s"):
        return float(item["s"])
    text = item.get(key, "") if isinstance(item, dict) else item
    if key == "script" and (not text or TODO in text):
        return float(cfg["block_est"])  # not written yet: use the planned length
    return words(text) / cfg["wps"]


def n_rehooks(total_s):
    return 1 if total_s < 540 else 2 if total_s <= 690 else 3


def fmt(t):
    t = int(round(t))
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


# ---------------------------------------------------------------- plan
def plan(a):
    cfg = dict(DEFAULTS)
    pre = PRESETS[a.preset]
    ne = pre["narrated_every"]

    def kind(i):  # bridge i (0-based)
        if ne and (i + 1) % ne == 0:
            return "narrated"
        return "sting" if pre["sting"] else "card"

    fixed = 10 + cfg["title_card_s"] + 5 + 5 + 6 + 5 + cfg["endscreen_s"]
    bdur = {"card": 0.0, "sting": cfg["sting_s"], "narrated": 6.5}
    avg_b = sum(bdur[kind(i)] for i in range(12)) / 12
    per = a.block + avg_b + cfg["card_s"] + 5.0  # + 5 s opinion line (take) per chapter
    n = max(cfg["chapters_min"], min(cfg["chapters_max"], round((a.target - fixed) / per)))
    est_total = fixed + n * per - avg_b - cfg["card_s"]
    k = n_rehooks(est_total) if pre["rehooks"] else 0
    rehook_after = sorted({max(1, round(n * (i + 1) / (k + 1))) for i in range(k)})
    # deterministic rotation that keeps types from repeating and spreads them out
    order = ["CONTRAST", "QUESTION", "NUMBER", "CLUE", "ESCALATION", "CALLBACK"]
    ids = [f"c{i + 1:02d}" for i in range(n)]
    ep = {
        "channel": a.channel,
        "week": a.week,
        "theme": TODO,
        "title": TODO,
        "hub": a.hub,
        "preset": a.preset,
        "settings": {"target_s": a.target, "block_est": a.block, "bed": 1, "sting_start": 1},
        "intro": {
            "promise": {"escalation": TODO, "count": TODO, "teaser": TODO, "teases": ids[1] if n > 1 else ids[0]},
            "title_card": TODO,
        },
        "chapters": [
            {"id": c, "title": TODO, "label": TODO, "category": TODO, "strength": 3,
             "form": TODO, "block_spec": None, "script": TODO, "s": None, "hook_trim": False, "take": TODO, "take_in_block": False,
             "fact_check": "PENDING", "sources": [], "short_file": None, "wide_file": None}
            for c in ids
        ],
        "bridges": [
            {"after": ids[i], "kind": kind(i)}
            | ({"type": order[sum(kind(j) == "narrated" for j in range(i)) % len(order)], "text": TODO}
               if kind(i) == "narrated" else {})
            for i in range(n - 1)
        ],
        "rehooks": [
            {"after": ids[i - 1], "teases": ids[min(n - 1, i + 1)] if j < k - 1 else ids[-1], "text": TODO}
            for j, i in enumerate(rehook_after)
        ],
        "thumb": {"text": TODO, "layout": None, "refs": None, "callout": None},
        "outro": {"chapter_title": TODO, "recap": TODO, "take": TODO, "prompt_type": "VOTE", "prompt": TODO, "pointer": TODO},
    }
    print(json.dumps(ep, ensure_ascii=False, indent=2))
    print(f"# {n} chapters, ~{fmt(est_total)} estimated, {k} re-hook(s)", file=sys.stderr)


# ---------------------------------------------------------------- check
class Report:
    def __init__(self, draft):
        self.draft, self.err, self.warn = draft, [], []

    def e(self, msg, soft=False):
        (self.warn if (soft and self.draft) else self.err).append(msg)

    def w(self, msg):
        self.warn.append(msg)


def has_todo(v):
    if isinstance(v, str):
        return TODO in v
    if isinstance(v, dict):
        return any(has_todo(x) for x in v.values())
    if isinstance(v, list):
        return any(has_todo(x) for x in v)
    return False


def previous(path, ep):
    base = ROOT / "runs" / ep.get("channel", "")
    return sorted(p for p in base.glob("*/episode.json") if p.resolve() != path.resolve() and p.parent.name < path.parent.name)


def history(path, ep, cfg):
    """Sentences used by the channel's previous episodes."""
    others = previous(path, ep)
    used = {}
    for p in others[-cfg["history"]:]:
        try:
            o = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for t in spine_texts(o):
            used[" ".join(norm(t))] = p.parent.name
    return used


def spine_texts(ep):
    pr = ep.get("intro", {}).get("promise", {})
    out = [pr.get("escalation"), pr.get("count"), pr.get("teaser"), ep.get("intro", {}).get("title_card"),
           *[ep.get("outro", {}).get(k) for k in OUTRO_PARTS]]
    out += [c.get("take") for c in ep.get("chapters", [])]
    out += [b.get("text") for b in ep.get("bridges", [])] + [r.get("text") for r in ep.get("rehooks", [])]
    return [t for t in out if t and TODO not in t]



def block_info(c):
    """Fields of a chapter that come from its block spec + fact-check.json (the render gate)."""
    sys.path.insert(0, str(ROOT / "tools" / "render-poc" / "fato-v2"))
    from block import load, fact_entry, claims_hash
    spec = load(str(ROOT / c["block_spec"]))
    fe = fact_entry(spec) or {}
    if not fe:
        verdict = "PENDING"
    elif fe.get("hash") != claims_hash(spec):
        verdict = "CHANGED"
    else:
        verdict = fe.get("verdict", "PENDING")
    base = os.path.splitext(c["block_spec"])[0]
    out = {"fact_check": verdict, "sources": fe.get("sources", []) if verdict == "VERIFIED" else [],
           "form": spec.get("form"), "script": " ".join(l.get("say", l["text"]) for l in spec["lines"]),
           "short_file": base + "_9x16.mp4", "wide_file": base + "_16x9.mp4"}
    wide = ROOT / out["wide_file"]
    if wide.exists():
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wide)],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            out["s"] = round(float(r.stdout), 2)
    return out


def sync_blocks(ep):
    for c in ep.get("chapters", []):
        if c.get("block_spec"):
            c.update(block_info(c))


def sync(a):
    path = Path(a.file)
    ep = json.loads(path.read_text(encoding="utf-8"))
    sync_blocks(ep)
    path.write_text(json.dumps(ep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for c in ep["chapters"]:
        print(f"{c['id']}  {c.get('fact_check', ''):9s} {c.get('s') or '-':>6}  {c.get('block_spec')}")


def check(a):
    path = Path(a.file)
    ep = json.loads(path.read_text(encoding="utf-8"))
    cfg = dict(DEFAULTS)
    cfg.update(ep.get("settings", {}))
    r = Report(a.draft)
    sync_blocks(ep)  # the gate decides, not the hand-typed fields

    if has_todo(ep):
        r.e("there are TODO fields left", soft=True)
    if ep.get("hub") not in HUBS:
        r.e(f"hub must be one of {HUBS}")

    ch = ep.get("chapters", [])
    n = len(ch)
    ids = [c.get("id") for c in ch]
    pos = {c: i for i, c in enumerate(ids)}
    if len(set(ids)) != n:
        r.e("chapter ids must be unique")
    if not cfg["chapters_min"] <= n <= cfg["chapters_max"]:
        r.e(f"{n} chapters; allowed {cfg['chapters_min']} to {cfg['chapters_max']}")

    # chapters
    for i, c in enumerate(ch):
        tag = f"chapter {i + 1} ({c.get('id')})"
        if len(c.get("title", "")) > cfg["title_max"]:
            r.e(f"{tag}: title over {cfg['title_max']} characters")
        if not 1 <= int(c.get("strength", 0)) <= 5:
            r.e(f"{tag}: strength must be 1 to 5")
        if c.get("fact_check") != "VERIFIED":
            r.e(f"{tag}: fact_check is {c.get('fact_check')}, must be VERIFIED", soft=True)
        if len(c.get("sources", [])) < 2:
            r.e(f"{tag}: fewer than 2 sources", soft=True)
        d = dur(c, cfg, "script")
        if not cfg["block_min"] <= d <= cfg["block_max"]:
            r.w(f"{tag}: block {d:.1f}s, outside {cfg['block_min']} to {cfg['block_max']}s")
        if c.get("hook_trim") and i == 0:
            r.e("chapter 1 can't have hook_trim (it is the cold open)")
    if sum(bool(c.get("hook_trim")) for c in ch) > n // 2:
        r.e("hook_trim on more than half of the blocks")
    # block forms (red line: >= 3 forms per long video, never > 3 in a row the same)
    forms = [c.get("form") for c in ch]
    if any((f or TODO) == TODO for f in forms):
        r.e("every chapter needs a form (" + ", ".join(BLOCK_FORMS) + ")", soft=True)
    else:
        for i, f in enumerate(forms):
            if f not in BLOCK_FORMS:
                r.e(f"chapter {i + 1}: form '{f}' not in {BLOCK_FORMS}")
        if len(set(forms)) < 3:
            r.e(f"only {len(set(forms))} block form(s); a long video needs at least 3")
        run = 1
        for i in range(1, len(forms)):
            run = run + 1 if forms[i] == forms[i - 1] else 1
            if run > 3:
                r.e(f"chapters {i - 2} to {i + 1}: more than 3 '{forms[i]}' blocks in a row")
                break
    # opinion (anti-demonetization rule "ensinar + opinar", CONTEXT.md)
    has_take = [bool(c.get("take_in_block")) or bool(c.get("take") and TODO not in c.get("take")) for c in ch]
    if n and sum(has_take) < n / 2:
        r.e(f"only {sum(has_take)}/{n} chapters carry an opinion (take or take_in_block); at least half", soft=True)
    elif n and not all(has_take):
        r.w(f"{n - sum(has_take)} chapter(s) without an opinion line")
    for i, c in enumerate(ch):
        tk = c.get("take") or ""
        if tk and TODO not in tk and words(tk) / cfg["wps"] + cfg["pad_s"] > cfg["take_s"][1]:
            r.w(f"chapter {i + 1}: take needs {words(tk) / cfg['wps'] + cfg['pad_s']:.1f}s, over {cfg['take_s'][1]}s")

    # order
    st = [int(c.get("strength", 0)) for c in ch]
    if n >= 3 and len(set(st)) > 1:
        if st[0] < max(st):
            r.w("chapter 1 is not the strongest block")
        second = sorted(range(1, n), key=lambda i: -st[i])[0]
        if not 0.35 <= second / n <= 0.45:
            r.w(f"second-strongest block is at position {second + 1} ({second / n:.0%}); target 35 to 45%")
        top3 = sorted(st, reverse=True)[:3]
        if st[-1] < min(top3):
            r.w("last block is not in the top 3")
        med = sorted(st)[n // 2]
        for i in (1, 2):
            if st[i] < med:
                r.w(f"position {i + 1} is below the median strength")
        for i in range(n - 1):
            cat = ch[i].get("category")
            if cat and TODO not in cat and cat == ch[i + 1].get("category"):
                r.w(f"positions {i + 1} and {i + 2} share category '{ch[i]['category']}'")

    # bridges
    br = ep.get("bridges", [])
    if [b.get("after") for b in br] != ids[:-1]:
        r.e("bridges must be one after each chapter except the last, in order")
    for i, b in enumerate(br):
        if b.get("kind", "narrated") not in BRIDGE_KINDS:
            r.e(f"bridge {i + 1}: kind must be one of {BRIDGE_KINDS}")
    nar = [(i, b) for i, b in enumerate(br) if b.get("kind", "narrated") == "narrated"]
    types = [b.get("type") for _, b in nar]
    for j, (i, b) in enumerate(nar):
        if b.get("type") not in BRIDGE_TYPES:
            r.e(f"bridge {i + 1}: type must be one of {BRIDGE_TYPES}")
        d = dur(b, cfg) + cfg["pad_s"]
        if TODO not in b.get("text", "") and d > cfg["bridge_max"]:
            r.w(f"bridge {i + 1}: voice needs {d:.1f}s, over {cfg['bridge_max']}s; cut words")
        if j and types[j] == types[j - 1]:
            r.e(f"narrated bridges {nar[j - 1][0] + 1} and {i + 1} have the same type {types[j]}")
    if len(nar) >= 4:
        for t in set(types):
            if types.count(t) / len(nar) > 0.30:
                r.e(f"bridge type {t} is {types.count(t)}/{len(nar)} narrated (> 30%)")
    starts = {}
    for i, b in nar:
        k2 = " ".join(norm(b.get("text"))[:2])
        if k2 and TODO.lower() not in k2:
            if k2 in starts:
                r.e(f"bridges {starts[k2]} and {i + 1} start with the same words '{k2}'")
            starts.setdefault(k2, i + 1)

    # promise
    pr = ep.get("intro", {}).get("promise", {})
    ptxt = " ".join(pr.get(k, "") for k in ("escalation", "count", "teaser"))
    pd = pr.get("s") or (10.0 if TODO in ptxt else words(ptxt) / cfg["wps"])
    if TODO not in ptxt and not cfg["promise_min"] <= pd <= cfg["promise_max"]:
        r.w(f"promise {pd:.1f}s, outside {cfg['promise_min']} to {cfg['promise_max']}s")
    if pr.get("teases") not in pos or pos.get(pr.get("teases")) == 0:
        r.e("promise.teases must name a chapter after chapter 1")
    tc = ep.get("intro", {}).get("title_card", "")
    if TODO not in tc and words(tc) > cfg["title_card_words"]:
        r.e(f"title card over {cfg['title_card_words']} words")

    # thumbnail (engine/thumb.py)
    th = ep.get("thumb", {}).get("text") or ""
    if not th:
        r.e("thumb.text is required (at most 4 words)", soft=True)
    elif TODO not in th and words(th) > 4:
        r.e("thumb.text over 4 words")

    # outro
    ou = ep.get("outro", {})
    if ou.get("prompt_type") not in PROMPT_TYPES:
        r.e(f"outro.prompt_type must be one of {PROMPT_TYPES}")
    if "next" in ou and "pointer" not in ou:
        ou["pointer"] = ou["next"]
    if not ou.get("take"):
        r.e("outro.take (our opinion on the whole list) is required")
    if not ou.get("pointer"):
        r.e("outro.pointer is required (points to the previous episode or the series playlist)")
    if re.search(r"semana que vem|pr[oó]xima semana|next week", ou.get("pointer", ""), re.I):
        r.w("outro.pointer should point to an episode that exists (previous one or the playlist), not next week")
    for key in OUTRO_PARTS:
        lo, hi = cfg[key + "_s"]
        t = ou.get(key, "")
        if t and TODO not in t and words(t) / cfg["wps"] + cfg["pad_s"] > hi:
            r.w(f"outro.{key} voice needs {words(t) / cfg['wps'] + cfg['pad_s']:.1f}s, over {hi}s; cut words")
    if re.search(r"inscrev", " ".join(str(v) for v in ou.values()), re.I):
        r.e("no verbal 'inscreva-se' in the outro (the end screen asks for it)")

    # timeline
    rh = {x.get("after"): x for x in ep.get("rehooks", [])}
    t, marks, rows = 0.0, [], []

    def add(label, d):
        nonlocal t
        rows.append((t, d, label))
        t += d

    marks.append((0.0, ch[0].get("title", "") if ch else ""))
    for i, c in enumerate(ch):
        if i:
            marks.append((t, c.get("title", "")))
            add(f"K-CARD #{i + 1}", cfg["card_s"])
        bd = dur(c, cfg, "script") - (cfg["hook_trim_s"] if c.get("hook_trim") else 0)
        add(f"block {c.get('id')} (from the Short)", bd)
        if i == 0:
            add("K-PROMISE (voice)", pd)
            add("K-TITLE", cfg["title_card_s"])
        tk = c.get("take") or ""
        if tk and not c.get("take_in_block"):
            add("K-TAKE opinion (voice)",
                max(cfg["take_s"][0], dur({"text": tk}, cfg) + cfg["pad_s"]) if TODO not in tk else 5.0)
        if i < n - 1 and i < len(br):
            kd = br[i].get("kind", "narrated")
            if kd == "sting":
                add("K-STING", cfg["sting_s"])
            elif kd == "narrated":
                bt = br[i].get("text", "")
                add(f"K-BRIDGE {br[i].get('type')} (voice)",
                    max(cfg["bridge_min"], dur(br[i], cfg) + cfg["pad_s"]) if TODO not in bt else 6.5)
            if c.get("id") in rh:
                add("K-REHOOK", cfg["rehook_extra_s"])
    marks.append((t, ou.get("chapter_title", "")))
    for key in OUTRO_PARTS:
        lo, hi = cfg[key + "_s"]
        txt = ou.get(key, "")
        add(f"K-OUTRO {key} (voice)", max(lo, words(txt) / cfg["wps"] + cfg["pad_s"]) if txt and TODO not in txt else (lo + hi) / 2)
    add("K-END", cfg["endscreen_s"])
    total = t

    if not cfg["min_s"] <= total <= cfg["max_s"]:
        r.e(f"total {fmt(total)}, outside {fmt(cfg['min_s'])} to {fmt(cfg['max_s'])}")
    for j in range(len(marks)):
        end = marks[j + 1][0] if j + 1 < len(marks) else total
        if end - marks[j][0] < 10:
            r.e(f"chapter '{marks[j][1]}' is under 10 s (YouTube ignores chapters then)")

    # re-hooks
    reh = ep.get("rehooks", [])
    want = n_rehooks(total) if PRESETS.get(ep.get("preset", "full"), PRESETS["full"])["rehooks"] else 0
    if ep.get("preset", "full") not in PRESETS:
        r.e(f"preset must be one of {tuple(PRESETS)}")
    if len(reh) != want:
        r.w(f"{len(reh)} re-hook(s); for {fmt(total)} the rule is {want}")
    for j, x in enumerate(reh):
        a_, b_ = pos.get(x.get("after")), pos.get(x.get("teases"))
        if a_ is None or b_ is None:
            r.e(f"re-hook {j + 1}: 'after' and 'teases' must be chapter ids")
        elif b_ - a_ < 2:
            r.e(f"re-hook {j + 1}: teases a block less than 2 chapters ahead")
    if reh and pos.get(reh[-1].get("teases")) != n - 1:
        r.w("the last re-hook should tease the last block")

    # variation against the channel's last episodes
    prev = previous(path, ep)
    if prev:
        try:
            last = json.loads(prev[-1].read_text(encoding="utf-8"))
            same = [k for k in KNOBS if knobs(last)[k] == knobs(ep)[k]]
            if len(KNOBS) - len(same) < 2:
                r.e(f"too close to {prev[-1].parent.name}: change at least 2 of {KNOBS} (same now: {same})")
        except Exception:
            pass
    used = history(path, ep, cfg)
    for s in spine_texts(ep):
        k = " ".join(norm(s))
        if k in used:
            r.e(f"sentence already used in {used[k]}: \"{s}\"")

    # output
    print(f"{ep.get('title')} | {n} chapters | {fmt(total)} | hub {ep.get('hub')}\n")
    for st_, d, label in rows:
        print(f"  {fmt(st_)}  {d:5.1f}s  {label}")
    print("\nYouTube chapters:")
    for st_, title in marks:
        print(f"{fmt(st_)} {title}")
    if a.description:
        print("\n--- description ---")
        print(" ".join(x for x in (pr.get("escalation"), pr.get("count")) if x))
        print()
        for st_, title in marks:
            print(f"{fmt(st_)} {title}")
        print("\nFontes:")
        for c in ch:
            if c.get("sources"):
                print(f"{c.get('title')}: " + " | ".join(c["sources"]))
        print(f"\n{cfg['ai_line']}")
    print()
    for m in r.warn:
        print("WARN ", m)
    for m in r.err:
        print("ERROR", m)
    print(f"\n{len(r.err)} error(s), {len(r.warn)} warning(s)")
    return 1 if r.err else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--channel", required=True)
    p.add_argument("--week", required=True)
    p.add_argument("--target", type=float, default=DEFAULTS["target_s"])
    p.add_argument("--block", type=float, default=38)
    p.add_argument("--hub", choices=HUBS, default="NONE")
    p.add_argument("--preset", choices=tuple(PRESETS), default="standard")
    c = sub.add_parser("check")
    c.add_argument("file")
    c.add_argument("--draft", action="store_true")
    c.add_argument("--description", action="store_true")
    y = sub.add_parser("sync")
    y.add_argument("file")
    a = ap.parse_args()
    if a.cmd == "plan":
        plan(a)
    elif a.cmd == "sync":
        sync(a)
    else:
        sys.exit(check(a))


if __name__ == "__main__":
    main()
