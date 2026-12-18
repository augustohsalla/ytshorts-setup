"""Assemble a weekly long video from runs/<slug>/<week>/episode.json and the channel's spine kit.

  python assemble.py runs/<slug>/<week>/episode.json [--out file.mp4] [--skip-check]

What it does (no full render: the blocks already exist as the week's 16:9 Shorts):
  1. runs skills/shorts-production/scripts/episode.py check (it must pass; --skip-check only for tests)
  2. voices the spine lines with Edge TTS (free), cached by text
  3. builds the spine pieces from the kit:
     - K-BG / K-OUTRO loops + voice + big captions (ASS, libass)
     - cards / title / re-hooks rendered in seconds by kit.py
  4. normalizes every piece to one spec, joins them (concat, stream copy), masters the audio at -14 LUFS
  5. writes <out>.chapters.txt and <out>.description.txt with the real timestamps

Rules: skills/shorts-writer/assets/longform-block-template.md
Kit: skills/shorts-production/references/spine-kit.md
"""
import argparse
import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import SR, caption_chunks, mix, voice_from_files, write_wav  # noqa: E402
import kit  # noqa: E402

REPO = os.environ.get("YTS_WORKSPACE") or os.getcwd()  # workspace root: channels/, runs/, brand/ live here
EPISODE_PY = os.path.join(HERE, "..", "scripts", "episode.py")
FONT = os.path.join(HERE, "fonts", "dejavu", "DejaVuSans-Bold.ttf")
SPEC = ["-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "1"]
VOICE = dict(voice="pt-BR-FranciscaNeural", rate="+10%", pitch="-2Hz", volume="-5%")  # same as the Shorts
YEL_ASS, WHITE_ASS = "&H0000D6FF&", "&H00FFFFFF&"


def run(cmd, cwd=None):
    subprocess.run(cmd, check=True, cwd=cwd)


def ff(*args, cwd=None):
    run(["ffmpeg", "-y", "-loglevel", "error", *args], cwd=cwd)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def fmt(t):
    t = int(t)
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def ass_time(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


class Assembler:
    def __init__(self, ep_path, out, voice):
        self.ep_path = os.path.abspath(ep_path)
        self.ep = json.load(open(self.ep_path, encoding="utf-8"))
        self.out = os.path.abspath(out)
        self.work = os.path.join(os.path.dirname(self.out), "_work", "long_" + os.path.splitext(os.path.basename(self.out))[0])
        os.makedirs(os.path.join(self.work, "fonts"), exist_ok=True)
        shutil.copy(FONT, os.path.join(self.work, "fonts"))
        st = self.ep.get("settings", {})
        self.kitdir = os.path.join(REPO, st.get("kit", f"brand/kits/{self.ep['channel']}"))
        if not os.path.exists(os.path.join(self.kitdir, "K-BG.mp4")):
            raise SystemExit(f"kit missing: {self.kitdir} (run kit.py build)")
        self.voice = dict(VOICE, **st.get("voice", {}), **voice)  # episode.json settings.voice (e.g. English), CLI wins
        if self.ep["channel"] in kit.STYLES:
            kit.set_style(self.ep["channel"])
        if kit.STYLE.get("look") == "doodle":
            global YEL_ASS
            r, g, b = kit.STYLE["accent"]
            YEL_ASS = f"&H00{b:02X}{g:02X}{r:02X}&"  # ASS colours are BGR
        self.hook_trim_s = float(st.get("hook_trim_s", 2.5))
        self.ai_line = st.get("ai_line", "Narration with a synthetic (AI) voice. Facts verified in 2 or more sources, listed above.")
        beds = sorted(f for f in os.listdir(os.path.join(self.kitdir, "audio")) if f.startswith("bed_"))
        from lib import read_wav
        self.bed = np.concatenate([read_wav(os.path.join(self.kitdir, "audio", b)) for b in beds])
        # weekly variation knobs (episode.py check makes them change): which bed starts, which sting first
        self.bed_pos = (int(st.get("bed", 1)) - 1) % len(beds) * int(30 * SR)
        self.sting_i = (int(st.get("sting_start", 1)) - 1) % 3
        self.segs = []   # (path, chapter title starting here or None)
        self.n = 0
        self.stop_after = 0  # --preview N: intro + first N chapters only, no outro

    # ------------------------------------------------ helpers
    def path(self, name):
        self.n += 1
        return os.path.join(self.work, f"{self.n:03d}_{name}")

    def tts(self, text):
        key = hashlib.sha1(json.dumps([self.voice, text], ensure_ascii=False).encode()).hexdigest()[:16]
        p = os.path.join(self.work, "voice", key + ".mp3")
        if not os.path.exists(p) and self.voice.get("engine") == "elevenlabs":  # paid credits: one call per new line
            import elevenlabs
            v = self.voice
            elevenlabs.tts([dict(text=text, out=p, voice_id=v.get("voice_id"), model=v.get("model", elevenlabs.DEFAULT_MODEL),
                                 lang=v.get("lang"), settings=v.get("settings", {}))])
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            import edge_tts
            v = self.voice
            for k in range(5):  # Edge TTS drops connections now and then: retry, never cache an empty file
                try:
                    asyncio.run(edge_tts.Communicate(text, v["voice"], rate=v["rate"], pitch=v["pitch"], volume=v["volume"]).save(p))
                    if os.path.getsize(p) > 1000:
                        break
                except Exception as e:  # noqa: BLE001
                    print("tts retry", k + 1, type(e).__name__)
                if os.path.exists(p):
                    os.remove(p)
                import time
                time.sleep(5 * (k + 1))
            else:
                raise SystemExit("Edge TTS failed 5 times: " + text[:60])
        return p

    def music(self, seconds):
        n = int(seconds * SR)
        idx = (self.bed_pos + np.arange(n)) % len(self.bed)
        self.bed_pos = (self.bed_pos + n) % len(self.bed)
        return self.bed[idx]

    def norm(self, src, name, ss=0.0, t=None):
        out = self.path(name)
        args = (["-ss", f"{ss:.3f}"] if ss else []) + ["-i", src] + (["-t", f"{t:.3f}"] if t else [])
        ff(*args, "-vf", "scale=1920:1080,fps=30,setsar=1", *SPEC, out)
        return out

    def write_ass(self, texts, times, path, maxw=4, size=92, align=5, margin_v=0, margin_lr=(140, 140)):
        lines = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "WrapStyle: 2", "",
                 "[V4+ Styles]",
                 "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
                 "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
                 f"Style: Big,DejaVu Sans,{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,3,{align},{margin_lr[0]},{margin_lr[1]},{margin_v},1",
                 "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
        for text, (a, b) in zip(texts, times):
            for g, ga, gb in caption_chunks(text, a, b, maxw=maxw):
                for k, (w, wa, wb) in enumerate(g):
                    end = g[k + 1][1] if k + 1 < len(g) else gb
                    words = [(f"{{\\c{YEL_ASS}}}{x}{{\\c{WHITE_ASS}}}" if j == k else x) for j, (x, _, _) in enumerate(g)]
                    lines.append(f"Dialogue: 0,{ass_time(wa)},{ass_time(end)},Big,,0,0,0,,{' '.join(words)}")
        open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    def voiced(self, texts, lead=0.35, gap=0.3, tail=0.6):
        texts = [t for t in texts if t and t.strip()]
        voice, times = voice_from_files([self.tts(t) for t in texts], lead=lead, gap=gap)
        voice = np.pad(voice, (0, int(tail * SR)))
        return texts, voice, times

    def narrated(self, bg, texts, name, footage=None):
        """Kit loop + voice + music bed + big captions. footage = a brand/footage clip name: real footage (dimmed)
        replaces the empty kit page behind the captions (episode.json: intro.promise.footage, bridges[].footage)."""
        texts, voice, times = self.voiced(texts)
        dur = len(voice) / SR
        a = mix(voice, self.music(dur), music_gain=0.30, duck=0.6)
        wav = os.path.join(self.work, f"{name}_{self.n + 1:03d}.wav")
        write_wav(wav, a)
        ass = f"{name}_{self.n + 1:03d}.ass"
        self.write_ass(texts, times, os.path.join(self.work, ass))
        out = self.path(name + ".mp4")
        if footage:
            src = os.path.join(REPO, "brand", "footage", footage + ".mp4")
            if not os.path.exists(src):
                raise SystemExit(f"footage '{footage}' missing (footage.py restore)")
            vf = ("scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,"
                  f"eq=brightness=-0.12:saturation=1.05,vignette=PI/4,subtitles={ass}:fontsdir=fonts")
            ff("-stream_loop", "-1", "-i", src, "-i", wav, "-map", "0:v", "-map", "1:a",
               "-vf", vf, "-t", f"{dur:.3f}", *SPEC, out, cwd=self.work)
            return out
        ff("-stream_loop", "-1", "-i", os.path.join(self.kitdir, bg), "-i", wav, "-map", "0:v", "-map", "1:a",
           "-vf", f"subtitles={ass}:fontsdir=fonts", "-t", f"{dur:.3f}", *SPEC, out, cwd=self.work)
        return out

    def over(self, video, ss, texts, name, times=None, dur=None, voice=None):
        """Voice + music + captions laid over a stretch of an existing video (stage HUD pieces of the opening).
        Captions go at the top of the block area, clear of the HUD's left column and bottom strip."""
        if voice is None:
            texts, voice, times = self.voiced(texts, lead=0.25, gap=0.3, tail=0.15)
            dur = len(voice) / SR
        a = mix(voice, self.music(dur), music_gain=0.30, duck=0.6)
        wav = os.path.join(self.work, f"{name}_{self.n + 1:03d}.wav")
        write_wav(wav, a)
        ass = f"{name}_{self.n + 1:03d}.ass"
        self.write_ass(texts, times, os.path.join(self.work, ass), size=64, align=8, margin_v=18, margin_lr=(600, 40))
        out = self.path(name + ".mp4")
        ff("-ss", f"{ss:.3f}", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
           "-vf", f"scale=1920:1080,fps=30,setsar=1,subtitles={ass}:fontsdir=fonts", "-t", f"{dur:.3f}", *SPEC, out,
           cwd=self.work)
        return out

    def arena_open(self, ep, ch, wide):
        """rounds format, cold open IN the arena (intro.arena): a few seconds of the best arena moment under the big
        question, the rules in one or two lines while the HUD builds (tiles pop, card appears), and "Round one"
        landing with the ROUND badge, then block 1's stage segment starts with no card in between."""
        import stage
        ar = ep["intro"]["arena"]
        ep_path = self.ep_path
        tz = next(c for c in ch if c["id"] == ar["teaser"])
        a, b = stage.big_window(ep_path, tz["id"], os.path.join(REPO, tz["block_spec"]).replace(".json", "_16x9.mp4"))
        self.add(self.over(wide[tz["id"]], a + 0.5, [ar["question"]], "teaser"), ar.get("chapter", "The question"))
        rules, rnd = [t for t in ar["rules"] if t], [ar["round_line"]]
        rt, rv, rtimes = self.voiced(rules, lead=0.25, gap=0.3, tail=0.15)
        nt, nv, ntimes = self.voiced(rnd, lead=0.1, gap=0.3, tail=0.25)
        R, N = len(rv) / SR, len(nv) / SR
        pre = os.path.join(self.work, "pre_roll.mp4")
        c1 = ch[0]
        stage.render_pre(ep_path, c1["id"], os.path.join(REPO, c1["block_spec"]).replace(".json", "_16x9.mp4"), pre, R + N,
                         tiles=(rtimes[0][0], rtimes[0][1]), card_at=rtimes[min(1, len(rtimes) - 1)][0], badge_at=R)
        self.add(self.over(pre, 0.0, rt, "rules", rtimes, R, rv))
        self.add(self.over(pre, R, nt, "round1", ntimes, N, nv), c1["title"])
        self.add(self.norm(wide[c1["id"]], "block_" + c1["id"] + ".mp4"))

    def add(self, path, chapter=None):
        self.segs.append((path, chapter))

    # ------------------------------------------------ build
    def build(self):
        ep = self.ep
        ch = ep["chapters"]
        ids = [c["id"] for c in ch]
        bridges = {b["after"]: b for b in ep.get("bridges", [])}
        rehooks = {r["after"]: r for r in ep.get("rehooks", [])}
        wide = {c["id"]: os.path.join(REPO, c["wide_file"]) for c in ch}

        def take(c):  # opinion line voiced after the block, unless it is already inside the block
            t = c.get("take") or ""
            return "" if c.get("take_in_block") else t

        pr = ep["intro"]["promise"]
        p = self.path("title.mp4")
        kit.k_title(p, ep["intro"]["title_card"])
        board = None
        if ep.get("format") == "rounds":
            import rounds
            board = rounds.Board(ep["board"], self.work)

        def bridge_piece(b, tk):
            if b.get("lines"):
                return rounds.narrated_lines(self, b["lines"], "bridge", board)
            return self.narrated("K-BG.mp4", [tk, b.get("text")], "bridge", b.get("footage"))

        if ep["intro"].get("cold_open") == "arena":
            self.arena_open(ep, ch, wide)
        elif ep["intro"].get("cold_open") == "narrated":
            # rounds format: narrated cold open (per-sentence visuals), title, the rules, then card #1 + block 1
            self.add(rounds.narrated_lines(self, ep["intro"]["cold"], "cold", board), "The question")
            self.add(self.norm(p, "title_n.mp4"))
            self.add(rounds.narrated_lines(self, ep["intro"]["rules"], "rules", board), "The rules")
            p1 = self.path("card.mp4")
            kit.k_card(p1, 1, ch[0]["title"], ch[0].get("label", ""))
            self.add(self.norm(p1, "card_n.mp4"), ch[0]["title"])
            self.add(self.norm(wide[ids[0]], "block_" + ids[0] + ".mp4"))
        elif ep["intro"].get("cold_open") == "hook" and ch[0].get("block_spec"):
            # hook first: block 1's first line only (~5 s), the promise (what the video is, by ~10 s), the title,
            # then block 1 resumes from its line 2, so the hook isn't heard twice
            import block
            times = block.Block(block.load(os.path.join(REPO, ch[0]["block_spec"])), wide=True).times
            cut = (times[0][1] + times[1][0]) / 2
            self.add(self.norm(wide[ids[0]], "hook_" + ids[0] + ".mp4", t=cut), ch[0]["title"])
            self.add(self.narrated("K-BG.mp4", [pr.get("escalation"), pr.get("teaser")], "promise", pr.get("footage")))
            self.add(self.norm(p, "title_n.mp4"))
            self.add(self.norm(wide[ids[0]], "block_" + ids[0] + ".mp4", ss=cut))
            if take(ch[0]):
                self.add(self.narrated("K-BG.mp4", [take(ch[0])], "take"))
        else:
            # cold open = block 1 in full (+ its opinion line), then the promise and the title card
            self.add(self.norm(wide[ids[0]], "block_" + ids[0] + ".mp4"), ch[0]["title"])
            self.add(self.narrated("K-BG.mp4", [take(ch[0]), pr.get("escalation"), pr.get("count"), pr.get("teaser")], "promise",
                                   pr.get("footage")))
            self.add(self.norm(p, "title_n.mp4"))

        for i in range(1, len(ch)):
            prev, c = ch[i - 1], ch[i]
            b = bridges.get(prev["id"], {"kind": "card"})
            tk = take(prev) if i > 1 else ""  # chapter 1's take went with the promise
            if self.stop_after and i >= self.stop_after:  # preview: stop after N chapters
                break
            if b.get("kind", "narrated") == "narrated":
                self.add(bridge_piece(b, tk))  # opinion + bridge in one piece
            else:
                if tk:
                    self.add(self.narrated("K-BG.mp4", [tk], "take"))
                if b.get("kind") == "sting":
                    self.sting_i = self.sting_i % 3 + 1
                    self.add(self.norm(os.path.join(self.kitdir, f"K-STING_{self.sting_i}.mp4"), "sting.mp4"))
            if prev["id"] in rehooks:
                self.add(self.rehook(rehooks[prev["id"]], wide))
            p = self.path("card.mp4")
            kit.k_card(p, i + 1, c["title"], c.get("label", ""))
            self.add(self.norm(p, "card_n.mp4"), c["title"])
            ss = self.hook_trim_s if c.get("hook_trim") else 0.0
            self.add(self.norm(wide[c["id"]], "block_" + c["id"] + ".mp4", ss=ss))
        if self.stop_after:
            self.join()
            return
        if len(ch) > 1 and take(ch[-1]):
            self.add(self.narrated("K-BG.mp4", [take(ch[-1])], "take"))

        ou = ep["outro"]
        parts = [ou.get("recap"), ou.get("take"), ou.get("prompt"), ou.get("pointer") or ou.get("next")]
        self.add(self.narrated("K-OUTRO.mp4", parts, "outro"), ou.get("chapter_title"))
        self.add(self.norm(os.path.join(self.kitdir, "K-END.mp4"), "end.mp4"))
        self.join()

    def rehook(self, r, wide):
        src = wide[r["teases"]]
        frame = os.path.join(self.work, f"rehook_{r['teases']}.png")
        ff("-ss", f"{probe(src) * 0.4:.2f}", "-i", src, "-frames:v", "1", frame)
        texts, voice, times = self.voiced([r["text"]], lead=0.5)
        dur = max(3.0, len(voice) / SR)
        card = self.path("rehook_card.mp4")
        kit.k_rehook(card, frame, seconds=dur)
        wav = card + ".voice.wav"
        write_wav(wav, voice)
        ass = os.path.basename(card) + ".ass"
        self.write_ass(texts, times, os.path.join(self.work, ass), size=72, align=2, margin_v=150)
        out = self.path("rehook.mp4")
        ff("-i", card, "-i", wav, "-filter_complex",
           f"[0:v]subtitles={ass}:fontsdir=fonts[v];[0:a][1:a]amix=inputs=2:normalize=0:duration=first[a]",
           "-map", "[v]", "-map", "[a]", *SPEC, out, cwd=self.work)
        return out

    def join(self):
        lst = os.path.join(self.work, "concat.txt")
        with open(lst, "w", encoding="utf-8") as f:
            for p, _ in self.segs:
                f.write(f"file '{p.replace(os.sep, '/')}'\n")
        joined = os.path.join(self.work, "joined.mp4")
        ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined)
        ff("-i", joined, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k",
           "-ar", str(SR), "-movflags", "+faststart", self.out)
        # real chapter times
        t, marks = 0.0, []
        for p, title in self.segs:
            if title:
                marks.append((t, title))
            t += probe(p)
        chapters = "\n".join(f"{fmt(a)} {title}" for a, title in marks)
        open(self.out + ".chapters.txt", "w", encoding="utf-8").write(chapters + "\n")
        pr = self.ep["intro"]["promise"]
        src = "\n".join(f"{c['title']}: " + " | ".join(c.get("sources", [])) for c in self.ep["chapters"] if c.get("sources"))
        desc = f"{pr.get('escalation', '')} {pr.get('count', '')}".strip() + "\n\n" + chapters + "\n\n" + self.ep.get("settings", {}).get("sources_label", "Fontes:") + "\n" + src + "\n\n" + self.ai_line + "\n"
        import block  # footage credits (CC BY requires them in the description)
        cred = [x for c in self.ep["chapters"] if c.get("block_spec")
                for x in block.credits(block.load(os.path.join(REPO, c["block_spec"])))]
        if cred:
            desc += "\n" + self.ep.get("settings", {}).get("credits_label", "Imagens reais (licenças livres):") + "\n" + "\n".join(dict.fromkeys(cred)) + "\n"
        open(self.out + ".description.txt", "w", encoding="utf-8").write(desc)
        print(f"wrote {os.path.relpath(self.out, REPO)}  {fmt(probe(self.out))}  ({len(self.segs)} pieces)")
        print(chapters)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("--out")
    ap.add_argument("--skip-check", action="store_true", help="tests only: assemble even if episode.py check fails")
    ap.add_argument("--preview", type=int, default=0, help="render only the intro + the first N chapters (look check)")
    ap.add_argument("--voice", help="Edge TTS voice (default: episode.json settings.voice, else pt-BR Francisca)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.skip_check:
        if subprocess.run([sys.executable, EPISODE_PY, "check", a.episode]).returncode:
            raise SystemExit("episode.py check failed: fix the episode before assembling")
    ep = json.load(open(a.episode, encoding="utf-8"))
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.episode)), f"{ep['channel']}_{ep['week']}_long.mp4")
    asm = Assembler(a.episode, out, {"voice": a.voice} if a.voice else {})
    asm.stop_after = a.preview
    asm.build()


if __name__ == "__main__":
    main()
