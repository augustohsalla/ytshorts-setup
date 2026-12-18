"""Compile a Fato block offline. No TTS imports, no changes to the source cache."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import wave

import numpy as np

if __package__:
    from . import catalogo
    from .direcao import NATIVE, ensure_direction, fits_hook, split_question
else:
    import catalogo
    from direcao import NATIVE, ensure_direction, fits_hook, split_question

KIT = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("YTS_WORKSPACE") or os.getcwd()).resolve()   # workspace root
FATO = ROOT / "tools/render-poc/fato-v2"
FOOT = ROOT / "brand/footage"
FPS, SR = 24, 44100
CATALOG = "titulo numero lista rotulo destaque linha_do_tempo comparacao".split()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


def run(*args):
    subprocess.run(args, check=True, creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))


def wav(path):
    with wave.open(str(path)) as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (SR, 1, 2):
            raise ValueError(f"Expected 44.1 kHz mono PCM16: {path}")
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float)


def cache_lines(spec, work, isolated=None):
    lines = [dict(l, source_line=i) for i,l in enumerate(
        (l for l in spec["lines"] if not l.get("wide")), 1)]
    voice = dict(voice="pt-BR-FranciscaNeural", rate="+10%", pitch="-2Hz", volume="-5%")
    voice.update(spec["voice"])
    if spec.get("cta_line", True):
        options = read(FATO / "cta.json")
        last = lines[-1]
        body, q = split_question(last["text"])
        spoken, sq = split_question(last.get("say", last["text"]))
        if q and sq:
            tail = options["tail"]
            last.update(text=body, say=spoken, pause=0)
            moved = [b for b in last["beats"] if b.get("at") and str(b["at"]).lower() in q.lower()]
            last["beats"] = [b for b in last["beats"] if b not in moved]
            if not body:
                moved = lines.pop()["beats"] + moved
            cta = dict(text=q+" "+tail["text"], say=sq+" "+tail["say"], beats=moved)
        else:
            opts = options.get(voice["voice_id"]) or options["default"]
            cta = dict(opts[int(hashlib.sha1(spec["id"].encode()).hexdigest(), 16) % len(opts)], beats=[])
        lines.append(dict(cta, cta=True))
    t = .1
    mix = None if isolated else wav(work/"mix.wav")
    for l in lines:
        key = hashlib.sha1(json.dumps([voice, l.get("say", l["text"])], ensure_ascii=False).encode()).hexdigest()[:16]
        source = work/"voice"/(key+".mp3")
        pcm = source.with_suffix(".mp3.44k.wav")
        processed = work/"voice_proc"/("linha%02d_%s.wav"%(l.get("source_line",len(lines)),key))
        if isolated and processed.exists():
            pcm = isolated/(key+".wav")
            run("ffmpeg","-v","error","-y","-i",processed,"-af","loudnorm=I=-16:TP=-1.5","-ar",str(SR),"-ac","1",pcm)
        elif isolated and source.exists() and not pcm.exists():
            pcm = isolated/(key+".wav")
            run("ffmpeg","-v","error","-y","-i",source,"-af",
                "atempo=1.15,silenceremove=stop_periods=-1:stop_duration=0.2:stop_threshold=-42dB:stop_silence=0.18,"
                "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:"
                "start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5","-ar",str(SR),"-ac","1",pcm)
        voice_samples = wav(pcm)
        l.update(start=t, duration=len(voice_samples)/SR, key=key)
        if isolated:
            l["_pcm"] = voice_samples
            t += l["duration"] + .2
            continue
        # The original concatenates gaps truncated to whole samples.
        a = round(t*SR)
        ref = voice_samples[::16]
        match = max(np.corrcoef(ref, mix[a+i:a+i+len(voice_samples):16])[0, 1] for i in range(-3, 4))
        if not np.isfinite(match) or match < .50:
            raise ValueError(f"Mix/cache mismatch: {key} ({match:.2f})")
        l["correlation"] = round(float(match), 3)
        t += l["duration"] + int((spec.get("line_gap", .22)+l.get("pause", 0))*SR)/SR
    if isolated:
        mix = np.zeros(round((t+.3)*SR))
        for l in lines:
            a = round(l["start"]*SR)
            samples = l.pop("_pcm")
            mix[a:a+len(samples)] = samples
    return lines, mix


def cached_pickup(spec, lines, mix, work, out, d):
    """Replace one cached take without modifying the block, its mix or voice cache."""
    take = d.get("fala_cache")
    if not take:
        return mix
    line = next(l for l in lines if l.get("source_line")==take["fala"])
    text = take["texto"]
    if line["text"] == text:
        return mix
    voice = dict(voice="pt-BR-FranciscaNeural",rate="+10%",pitch="-2Hz",volume="-5%")
    voice.update(spec["voice"])
    key = hashlib.sha1(json.dumps([voice,text],ensure_ascii=False).encode()).hexdigest()[:16]
    src = work/"voice"/(key+".mp3")
    dest = out/(key+".wav")
    run("ffmpeg","-v","error","-y","-i",src,"-af",
        "atempo=1.15,silenceremove=stop_periods=-1:stop_duration=0.2:stop_threshold=-42dB:stop_silence=0.18,"
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:"
        "start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5","-ar",str(SR),"-ac","1",dest)
    new = wav(dest)
    raw = wav(work/"mix_raw.wav")
    old = wav(work/"voice"/(line["key"]+".mp3.44k.wav"))
    a = round(line["start"]*SR)
    b = a+len(old)
    if np.corrcoef(raw[a:b],old)[0,1]<.9:
        raise ValueError("Mixagem original incompatível com a fala em cache")
    bed = raw[a:b]-old
    # Preserve the original music at both edges. Crossfade only the bed in the middle.
    n = len(new)
    if n>len(old) or n<SR//2:
        raise ValueError("Fala substituta fora do intervalo da trilha")
    blend = np.clip((np.arange(n)-n/2)/(.08*SR)+.5,0,1)
    raw = np.concatenate([raw[:a],new+bed[:n]*(1-blend)+bed[-n:]*blend,raw[b:]])
    path = out/"mix-pickup.wav"
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,SR,0,"NONE",""))
        f.writeframes(np.clip(raw,-32768,32767).astype("<i2").tobytes())
    run("ffmpeg","-v","error","-y","-i",path,"-af","loudnorm=I=-14:TP=-1.5:LRA=7",
        "-ar",str(SR),out/"mix-local.wav")
    mixed = wav(out/"mix-local.wav")
    for later in lines[lines.index(line)+1:]:
        later["start"] += (n-len(old))/SR
    line.update(key=key,text=text,say=text,duration=n/SR,
                correlation=float(np.corrcoef(mixed[a:a+n],new)[0,1]))
    if line["correlation"]<.9:
        raise ValueError("Falha de alinhamento na nova fala")
    for beat in line["beats"]:
        if beat.get("at") in take.get("deixas",{}):
            beat["at"] = take["deixas"][beat["at"]]
    return mixed


def words(l):
    tokens = l["text"].split()
    scale = l["duration"]/sum(len(w)+2 for w in tokens)
    t = l["t"]
    for w in tokens:
        end = t+(len(w)+2)*scale
        yield [w, t, end]
        t = end


def cue(at, l):
    if not at:
        return l["t"]
    if isinstance(at, (int, float)):
        return l["t"]+at
    if at.endswith("%"):
        return l["t"]+float(at[:-1])*.01*l["duration"]
    norm = lambda x: re.sub(r"\W", "", x.casefold())
    for word, t, _ in l["words"]:
        if norm(at) in norm(word):
            return t
    raise ValueError(f"Missing cue {at} in {l['text']}")


def cold_open(lines, direction, work):
    """Optional teaser from the first sentence of a known cached take."""
    cut = direction.get("abertura")
    if not cut:
        return
    src = next(l for l in lines if l.get("source_line")==cut["fala"])
    if cut.get("cache"):
        if not re.fullmatch("[a-f0-9]{16}", cut["cache"]) or cut.get("cortar_origem"):
            raise ValueError("Invalid separate teaser")
        src = dict(src,key=cut["cache"],text=cut["texto"])
    end = float(cut["fim_s"])
    sentence = re.match(r"^.+?[.!?](?=\s|$)",src["text"])
    if not sentence or not .2 < end < src["duration"]:
        raise ValueError("Corte de abertura inválido")
    samples = wav(work/"voice"/(src["key"]+".mp3.44k.wav"))
    tail = samples[round((end-.025)*SR):round((end+.025)*SR)]
    if np.max(abs(tail))>500:
        raise ValueError("Abertura precisa terminar em uma pausa")
    shot = next(b for b in src["beats"] if b["scene"]=="clip" and not b.get("at"))
    lines.insert(0,dict(src, text=sentence[0], say=sentence[0], duration=end,
                        beats=[dict(shot)], style="colagem", teaser=True))


    if cut.get("cortar_origem"):
        src["start"] += end
        src["duration"] -= end
        src["text"] = src["text"][sentence.end():].strip()
        src["say"] = src["text"]
        src["beats"] = [b for b in src["beats"] if b is not shot]


def prepare_teaser(lines,d,work,mix):
    cold_open(lines,d,work)
    if d.get("abertura",{}).get("cache"):
        teaser = lines[0]
        samples = wav(work/"voice"/(teaser["key"]+".mp3.44k.wav"))
        a = len(mix)+round(.1*SR)
        teaser["start"] = a/SR
        mix = np.concatenate([mix,np.zeros(round(.1*SR)),samples[:round(teaser["duration"]*SR)],np.zeros(round(.1*SR))])
    return mix


def sync_shots(lines,d):
    # Resolve editorial cues after tempo conversion, using the same words as captions.
    lookup = {l.get("source_line","cta"): l for l in lines if not l.get("teaser")}
    def anchor(key,word=None):
        line = lookup[key]
        if not word or word.endswith("%"):
            return cue(word,line)
        return next(t for token,t,_ in line["words"] if token.strip(".,:!?").casefold()==word.casefold())
    shots = d["planos"]
    for shot in shots:
        if isinstance(shot[0],list):
            shot[0] = anchor(*shot[0])
    pause_line, pause_end = d["pausa_musical"]
    d["pausa_musical"] = [anchor(pause_line),anchor(pause_line,pause_end)]
    for line in lines:
        words = line["words"]
        for i in range(1,len(words)-2):
            if [w[0] for w in words[i-1:i+2]]==["no","Rio","de"] and words[i+2][0].startswith("Janeiro"):
                words[i:i+3] = [["RJ"+words[i+2][0][7:],words[i][1],words[i+2][2]]]
                break
    d["mar_leva"] = anchor(8,"mar")
    d["quarteiroes"] = anchor(9,"quarteirões")
    d["marcos"] = [anchor(2),anchor(3,"Guandu"),anchor(4,"Desde"),anchor(6,"foz"),anchor(9,"Centenas")]
    d["quadros_revisao_s"] = [0]+[(shots[i][0]+shots[i+1][0])/2 for i in (1,3,4,5,7,8,9,10,12)]
    d["quadros_revisao_s"] += [anchor(8,"leva"),anchor(9,"menos"),anchor(9,"quarteirões")+.45,
                               anchor(10,"copo"),anchor("cta","50%"),anchor(11,"50%")]


def remix(audio, spec, pause, cta, out, level=None, theme=None):
    # Rebuild the score at its original BPM after changing the speech tempo.
    from runpy import run_path
    bed = run_path(str(FATO/"lib.py"))["music_bed"]
    voice = wav(audio)
    t = np.arange(len(voice))/SR
    chords = [[57,60,64],[53,57,60],[55,59,62],[52,56,59]]
    m = spec["music"]
    def score(beat):
        return bed(len(t)/SR+.01,m.get("chords",chords),m["bpm"],m["seed"],beat)[:len(t)]
    start,end = pause
    tail = np.clip((t-cta+.1)/.1,0,1)
    gain = np.clip((start-t)/.008,0,1)+np.clip((t-end)/.008,0,1)
    track = gain*((1-tail)*score(True)*.10+tail*score(False)*.0631)
    if level:
        # Bell-like wooden attacks, seeded to match the local music bed.
        rng = np.random.default_rng(m["seed"])
        step = 30/m["bpm"]
        for i,when in enumerate(np.arange(0,cta,step)):
            if start<=when<end or i%8 in (3,6):
                continue
            pos = round(when*SR)
            x = np.arange(round(.43*SR))/SR
            note = rng.choice(chords[(i//8)%4])+12
            phase = 2*np.pi*440*2**((note-69)/12)*x
            bell = np.sin(phase)+.27*np.sin(3.98*phase)*np.exp(-14*x)
            track[pos:pos+len(x)] += .022*bell*np.exp(-11*x)*np.minimum(1,x*600)*gain[pos:pos+len(x)]
        x = np.clip(t-start-.30,0,1.85)
        phase = 2*np.pi*(126*x-18*x*x+0.17*np.sin(56*x))
        track += .039*np.sin(np.pi*x/1.85)**2*(np.sin(phase)+.38*np.sin(2*phase))
        x = np.maximum(0,t-level)
        track *= 1-np.clip(x/.26,0,1)
        for hz in (146.83,220,329.63):
            track += .012*np.sin(2*np.pi*hz*x)*np.exp(-1.4*x)*np.minimum(x*40,1)
        track *= np.clip((t[-1]-t)/.08,0,1)
        track.astype("<f4").tofile(out/"trilha.f32")
        run("ffmpeg","-v","error","-y","-f","f32le","-ar",str(SR),"-ac","1","-i",out/"trilha.f32",
            "-af","loudnorm=I=-18:TP=-2","-b:a","160k",out/"Nivel-de-bolha.mp3")
    if theme=="chuva":
        track *= 1+.34*((t>8.4)&(t<13.6))
        track[t>=end] = (score(False)*.068)[t>=end]
    if theme=="sol":
        x=np.maximum(0,t-end+.21)
        track += .045*np.sin(2*np.pi*1210*x)*np.exp(-9*x)
        track *= np.where((t>12)&(t<start),.78,1.)
    for beat in ((0,end) if level or theme else (0,start,end)):
        x = np.maximum(t-beat,0)
        track += (x<.2)*np.sin(2*np.pi*(95*x-110*x*x))*np.exp(-20*x)*.17
        if beat!=start:
            track += np.sin(2*np.pi*1900*x)*np.exp(-150*x)*.09
    with wave.open(str(out/"score.wav"),"wb") as f:
        f.setparams((1,2,SR,0,"NONE",""))
        f.writeframes(np.clip(voice+32767*track,-32768,32767).astype("<i2").tobytes())
    dest = out/"remix.wav"
    run("ffmpeg","-v","error","-y","-i",out/"score.wav","-af","loudnorm=I=-14:TP=-1.5:LRA=7","-ar",str(SR),dest)
    return dest


def sequence(lines, mix, out, cta_last=False):
    # Cut at line boundaries with a short fade only in the cached breathing space.
    if lines[-1].get("cta") and not cta_last:
        lines[-2:] = lines[-2:][::-1]
    chunks = []
    for i, l in enumerate(lines):
        lead = .05 if not i else .06
        a = round((l["start"]-lead)*SR)
        b = round((l["start"]+l["duration"]+.06)*SR)
        if cta_last and l.get("cta") and chunks:
            # Keep the cached conclusion, breathing room and CTA sample-contiguous.
            prev = lines[i-1]
            start = round((prev["start"]-(.05 if i==1 else .06))*SR)
            if not 0 <= l["start"]-prev["start"]-prev["duration"] <= .21:
                raise ValueError("Conferir pausa entre conclusão e CTA")
            joined = mix[start:b].copy()
            joined[:256] *= np.linspace(0,1,256)
            joined[-256:] *= np.linspace(1,0,256)
            chunks[-1] = joined
            l["t"] = prev["t"] + l["start"] - prev["start"]
            l["words"] = list(words(l))
            continue
        clip = mix[a:b].copy()
        clip[:256] *= np.linspace(0, 1, 256)
        clip[-256:] *= np.linspace(1, 0, 256)
        l["t"] = sum(map(len, chunks))/SR+lead
        l["words"] = list(words(l))
        chunks.append(clip)
    audio = np.concatenate(chunks)
    frames = math.ceil(len(audio)*FPS/SR)
    audio = np.pad(audio, (0, round(frames*SR/FPS)-len(audio)))
    with wave.open(str(out/"mix-v1.wav"), "wb") as f:
        f.setparams((1, 2, SR, 0, "NONE", ""))
        f.writeframes(audio.astype("<i2").tobytes())
    return frames


def layout(text, stamp=False):
    if stamp:
        return "carimbo"
    if re.search(r"\bANOS \d{2}$",text.upper()) and len(text)<=24:
        return "rotulo"
    items = [v.strip() for v in text.split("•")]
    pairs = [v.split(":",1) for v in items if v.count(":")==1]
    if len(pairs)==len(items) and all(a.strip() and b.strip() for a,b in pairs):
        if len(items)==2 and all(len(a)<=22 and len(b)<=9 and re.search(r"\d",b) for a,b in pairs):
            return "comparacao"
        if 3<=len(items)<=4 and all(len(a)<=9 and len(b)<=30 for a,b in pairs):
            return "linha_do_tempo"
    if 3 <= len(items) <= 4 and all(0 < len(v) <= 24 for v in items):
        return "lista"
    if re.fullmatch(r".{1,9}\s+.{1,40}", text) and re.match(r"^[~±+]?\d\S{0,7}\s", text):
        return "numero"
    if re.search(r"\d", text) and len(text)<=36 and len(text.split()[-1])<=9:
        return "destaque"
    return "rotulo" if len(text)<=24 else "faixa"


def photo_rules(lines, d):
    """Keep proof frames intact. Omit duplicate cuts and block text-panel assets."""
    last = None
    for l in lines:
        selected = []
        for e in l["events"]:
            if e["kind"] in ("clip","polaroid"):
                name = d.get("fotos",{}).get(e["value"],e["value"])
                if not name:
                    continue
                if re.search(r"(?:^|_)(?:placa|placard|painel|cartaz|text_panel)(?:_|$)",name,re.I):
                    raise ValueError(f"Substitua a foto de texto em direcao.json / fotos: {name}")
                if name==last and e["t"]>l["t"] and not e.get("reenquadrar"):
                    continue
                if name==last:
                    e["reenquadrar"] = True
                e["value"] = last = name
            elif e["kind"] in ("proof","map","strata"):
                last = None
            selected.append(e)
        l["events"]=selected


def compile_lines(lines, d):
    ending = max(i for i,l in enumerate(lines) if not l.get("cta"))
    for i, l in enumerate(lines):
        events = []
        label = d.get("rotulos", {}).get(str(l.get("source_line",i+1)), "")
        if label:
            events.append(dict(t=l["t"], kind=layout(label), value=label))
        for b in l["beats"]:
            if (l.get("source_line") in d.get("plano_unico",[]) and
                    (b["scene"]=="polaroid" or (b["scene"]=="clip" and b.get("at")))):
                continue
            t = cue(b.get("at"), l)
            kind = b["scene"]
            if kind in ("clip", "polaroid", "proof", "art"):
                val = b.get("clip") or b.get("photo") or b.get("img") or b.get("art")
            elif kind=="number":
                val = f"{b.get('prefix','')}{b['value']}{b.get('suffix','')}".strip()
                kind = layout(val)
                if i+1<len(lines):
                    t = max(l["t"],min(t,lines[i+1]["t"]-1.75))
            elif kind=="before_after":
                val = " • ".join(f"{b[k+'_tag']}:{b[k]}" for k in ("before","after"))
                kind = layout(val)
            elif kind=="map":
                for stop in b["stops"]:
                    events.append(dict(t=cue(stop.get("at",b.get("at")),l),kind="map",value=stop["label"],
                                       uf=stop.get("uf"),city=stop.get("city"),sub=stop.get("sub")))
                continue
            elif kind=="strata":
                events.append(dict(t=t,kind="strata",value=b["layers"],step=b.get("step",1)))
                continue
            elif kind in ("card", "stamp"):
                val = d.get("textos",{}).get(b["text"],b["text"])
                kind = layout(val, kind=="stamp")
                if kind=="numero" and i+1<len(lines):
                    t = max(l["t"],min(t,lines[i+1]["t"]-1.75))
            else:
                raise ValueError(f"Unsupported beat {kind} in line {i+1}")
            events.append(dict(t=t, kind=kind, value=val, source=b.get("source","")))
        if l.get("source_line")==1 and i==1 and lines[0].get("teaser") and label:
            events.append(dict(t=l["t"],kind=layout(label),value=label))
        if not i:
            for e in events:
                if e["kind"]=="carimbo" and e["t"]==l["t"]:
                    e["t"]=l["t"]+min(1.55,l["duration"]*.48)
            events.extend([dict(t=l["t"],kind="titulo",value=d["gancho"]),
                           dict(t=l["t"],kind="art",value=d["objeto"])])
        if label and not any(e["kind"] in ("rotulo","carimbo") and e["t"]>l["t"] for e in events):
            for e in events:
                if e["kind"]=="rotulo" and e["value"] in ("ENTÃO…","MAS…"):
                    e["value"]=label
        if l.get("cta"):
            allowed = list(dict.fromkeys(e["value"] for prev in lines[:i] for e in prev["events"]
                           if e["kind"] in ("clip","polaroid")))
            recent = [e["value"] for prev in lines[:i] for e in prev["events"] if e["kind"]=="clip"]
            photos = d.get("fotos_cta")
            if photos is None:
                # Keep CTA imagery in the same local series, skipping the last backdrop.
                family = "_".join(d.get("recorte","").split("_")[:2])+"_"
                photos = [p for p in reversed(allowed) if p.startswith(family)
                          and p not in recent[-1:]][:3]
            if any(photo not in allowed and photo not in {s[1] for s in d.get("planos",[])} for photo in photos):
                raise ValueError("Use apenas fotos do roteiro no CTA")
            for j,(tag, at, art) in enumerate([(d.get("pergunta","E VOCÊ?"),None,"speech_balloon"),
                                 ("COMENTA AQUI","comentários","speech_balloon"),
                                 ("DEIXA O LIKE","like","thumbs_up")]):
                t = cue(at,l)
                if j<len(photos):
                    events.append(dict(t=t,kind="clip",value=photos[j]))
                events += [dict(t=t,kind=layout(tag),value=tag),dict(t=t,kind="art",value=art)]
        if i == ending:
            if d.get("cartela_final"):
                events=[e for e in events if e["kind"] in ("clip","art","polaroid","proof")]
                events.append(dict(t=l["t"],kind="carimbo",value=d["cartela_final"]))
            else:
                events.append(dict(t=l["t"],kind="rotulo",value=d["gancho"]))
                t = l["words"][max(0,len(l["words"])-len(d["fecho"].split()))][1]
                if d.get("foto_fecho"):
                    events.append(dict(t=t,kind="clip",value=d["foto_fecho"]))
                events.append(dict(t=t,kind="carimbo",value=d["fecho"]))
        if "vila_atual" in d.get("extras",{}) and l.get("source_line")==3:
            marker = next(e for e in events if "300" in e["value"])
            events.append(dict(t=marker["t"],kind="clip",value="vila_atual"))
        l["events"] = sorted(events, key=lambda e:e["t"])
        del l["beats"]
    photo_rules(lines,d)


def assets(lines, out, d, pack):
    manifest = read(FOOT/"manifest.json")
    refs = {e["value"] for l in lines for e in l["events"] if e["kind"] in ("clip","polaroid")}
    refs.add(d["recorte"])
    if d.get("planos"):
        shots = d["planos"]
        if any(a[0]>=b[0] or a[1]==b[1] for a,b in zip(shots,shots[1:])):
            raise ValueError("Ordem ou foto repetida em planos")
        refs = {shot[1] for shot in shots}
        if d.get("estacao"):
            names = [shot[1] for shot in shots if not shot[1].startswith("@")]
            refs = set(names)
            if len({manifest[r]["page"] for r in refs})!=len(refs) or any(names.count(r)>2 for r in refs):
                raise ValueError("Repetição de origem")
            if len({row[2] for row in shots})!=len(shots):
                raise ValueError("Título repetido")
    images = {"logo":(ROOT/"brand/overlay_white.png").as_uri()}
    credits = []
    if d.get("trilho_nivel"):
        refs = set(d["imagens_cena"])
        if len(refs)!=len(d["imagens_cena"]) or len({manifest[r]["page"] for r in refs})!=len(refs):
            raise ValueError("Fotos duplicadas")
        images["torres"]=(out.parents[1]/"torres.jpg").resolve(strict=True).as_uri()
        credits.append("- "+d["credito_abertura"])
    for art in {e["value"] for l in lines for e in l["events"] if e["kind"]=="art"}-NATIVE:
        asset = ROOT/"brand/art/fluent-emoji"/(art+".png")
        images[art] = asset.resolve(strict=True).as_uri()
        credits.append(f"- {art} · Microsoft Fluent Emoji, MIT")
    if d.get("extras"):
        credits.append("- "+d["credito_extras"])
        images.update({k:(out.parents[1]/v).resolve(strict=True).as_uri() for k,v in d["extras"].items()})
        refs.difference_update(d["extras"])
    for ref in sorted(refs):
        src = FOOT/(ref+".mp4")
        jpg = out/(ref+".jpg")
        if not jpg.exists() or jpg.stat().st_mtime < src.stat().st_mtime:
            run("ffmpeg","-loglevel","error","-y","-threads","2","-ss","0.15","-i",src,
                "-vf","scale=1440:1440:force_original_aspect_ratio=decrease","-frames:v","1","-q:v","2",jpg)
        if ref in d.get("filmagens",[]):
            sprite = out/(ref+"-motion.jpg")
            if not sprite.exists():
                run("ffmpeg","-v","error","-threads","2","-y","-stream_loop","-1","-i",src,
                    "-vf","fps=15,scale=600:510:force_original_aspect_ratio=increase,crop=600:510,tile=8x8",
                    "-frames:v","1","-q:v","2",sprite)
            images[ref+"_film"] = sprite.name
        images[ref] = jpg.name
        item = manifest[ref]
        credits.append(f"- {item['credit']} · {item['license']} · {item['page']}")
    for l in lines:
        for e in l["events"]:
            if e["kind"]=="proof":
                images[e["value"]] = (ROOT/e["value"]).as_uri()
                credits.append("- "+e["source"]+" · "+d.get("credito_prova",""))
    (out/"creditos.md").write_text("# Créditos\n\n"+"\n".join(credits)+"\n",encoding="utf8")
    for key, name in {"kraft":"page_kraft.jpg","red":"page_red.jpg","news":"news_a.png"}.items():
        images[key] = (pack/"assets"/name).as_uri()
    return images


def compile_page(args, out, spec, lines, frames, d, catalog, decisions):
    pack = args.pandora/"motion_pacotes/mg15.06-collage"
    local = out/"catalogo"
    local.mkdir(exist_ok=True)
    for name in CATALOG:
        shutil.copyfile(pack/"cenas"/(name+".html"),local/(name+".html"))
    shutil.copyfile(pack/"pacote.json",local/"pacote.json")
    engine = (pack/"assets/colagem.js").read_text(encoding="utf8").replace("export ","")
    used = sorted({l["style"] for l in lines})
    sources = {k:{f:catalog[k][f] for f in ("id","license","path")} for k in used}
    save(out/"plano-visual.json",dict(lines=decisions,sources=sources))
    data = dict(lines=lines, images=assets(lines,out,d,pack), direction=d, badge=spec.get("badge",""), brand=spec.get("brand","MY CHANNEL"),
                sources=sources,
                frames=frames, fps=FPS)
    with (out/"creditos.md").open("a",encoding="utf8") as f:
        f.write("\n## Recursos locais do PANDORA\n\n")
        for source in sources.values():
            f.write(f"- {source['id']} · {source['license']}\n")
    if any(e["kind"]=="map" for l in lines for e in l["events"]):
        with (out/"creditos.md").open("a",encoding="utf8") as f:
            f.write("\nMapas: IBGE via geodata-br (municípios) e Click That Hood (estados).\n")
        data["states"] = read(FATO/"geo/br-states.json")["features"]
        data["regions"] = {}
        for l in lines:
            for e in l["events"]:
                if e["kind"]=="map" and e.get("city"):
                    features = read(FATO/"geo"/("mun-"+e["uf"]+".json"))["features"]
                    if not any(f["properties"]["name"]==e["city"] for f in features):
                        raise ValueError("Município ausente na malha local: "+e["city"])
                    data["regions"][e["uf"]] = features
    save(out/"timeline.json",data)
    page = (KIT/"base.html").read_text(encoding="utf-8-sig")
    for key,val in {"DATA":json.dumps(data,ensure_ascii=False).replace("</","<\\/"),
                    "COMMON":(pack.parent/"_comum/pandora.js").as_uri(),
                    "FONTS":(FATO/"fonts").as_uri(),"PACK":(pack/"assets").as_uri(),
                    "ENGINE":engine,
                    "MOTION":"\n".join(catalog[k]["code"] for k in used),
                    "ADAPTERS":(KIT/"estilos.js").read_text(encoding="utf8")}.items():
        page = page.replace("@@"+key+"@@",val)
    if d.get("trilho_nivel"):
        scene = (KIT/"nivel.js").read_text(encoding="utf8")
        page = page.replace("window.renderAt=draw",scene+"\ndraw=drawLevel;window.renderAt=draw")
    if d.get("estacao"):
        scene = (KIT/"estacao.js").read_text(encoding="utf8")
        page = page.replace("window.renderAt=draw",scene+"\ndraw=drawSeason;window.renderAt=draw")
    if d.get("trilho_rio"):
        scene = (KIT/"rio.js").read_text(encoding="utf8")
        page = page.replace("window.renderAt=draw",scene+"\ndraw=drawRiver;window.renderAt=draw")
    (out/"index.html").write_text(page,encoding="utf8")
    chrome = next((args.pandora/"runtime/ms-playwright").glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
    scene = dict(html=str(out/"index.html"),destino=str(out/"motion.mp4"),largura=1080,altura=1920,
                 inicio_s=0,quadros=frames,dur_template=frames/FPS,acelerar=False)
    save(out/"job.json",dict(chrome=str(chrome),ffmpeg=shutil.which("ffmpeg"),fps=FPS,
         codificador=["-c:v","h264_nvenc","-preset","p4","-cq","17","-b:v","0"],cenas=[scene]))


def retime(lines, frames, speed, out):
    """Scale the presentation clock once, keeping all cues on the same time base."""
    if speed == 1:
        return frames, out/"mix-v1.wav"
    frames = math.ceil(frames/speed)
    audio = out/"mix-acelerado.wav"
    run("ffmpeg","-v","error","-y","-i",out/"mix-v1.wav","-af",
        f"atempo={speed},apad,atrim=end={frames/FPS}",audio)
    for l in lines:
        l["t"] /= speed
        l["duration"] /= speed
        l["words"] = [[w,a/speed,b/speed] for w,a,b in l["words"]]
        for e in l["events"]:
            e["t"] /= speed
            if "step" in e:
                e["step"] /= speed
    return frames, audio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec",type=Path)
    parser.add_argument("--pandora",type=Path,default=Path(os.environ.get("PANDORA_HOME","pandora")))
    parser.add_argument("--jobs",type=int,choices=[1,2],default=2)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--render",action="store_true")
    modes.add_argument("--plano",action="store_true",help="Mostra estilos sem gravar arquivos nem carregar voz.")
    parser.add_argument("--classico",action="store_true",help="Mantém apenas a colagem.")
    parser.add_argument("--versao",help="Pasta de revisão separada, por exemplo v2.")
    parser.add_argument("--velocidade",type=float,choices=(1,1.15,1.3225),default=1,
                        help="Multiplicador adicional sobre o cache, preservando o tom.")
    modes.add_argument("--so-direcao",action="store_true",
                       help="Cria apenas direcao.json se ainda não existir, sem voz, QA ou render.")
    args = parser.parse_args()
    if os.name=="nt":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),64)
    spec = read(args.spec)
    ident = spec["id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", ident):
        parser.error("ID de bloco inválido")
    out = ROOT/"runs/estudio-local"/(ident+"-colagem")
    if args.versao:
        if not re.fullmatch(r"v[1-9][0-9]*",args.versao):
            parser.error("Use v2, v3, etc.")
        out = out/args.versao
    if args.plano:
        d = read(out/"direcao.json") if (out/"direcao.json").exists() else {}
    else:
        d = ensure_direction(spec, args.spec, out)
    if args.so_direcao:
        print(out/"direcao.json")
        return
    catalog = catalogo.discover(args.pandora/"motion_pacotes")
    decisions = catalogo.plan(spec,d,catalog)
    if args.classico:
        for row in decisions:
            row.update(style="colagem",package=catalog["colagem"]["id"],reason="modo clássico")
    if args.plano:
        for row in decisions:
            print(row["line"], row["style"], "-", row["reason"])
        return
    out = out/("classica" if args.classico else "adaptativa")
    if args.velocidade!=1:
        out = out/("13225x" if args.velocidade==1.3225 else "115x")
    out.mkdir(parents=True,exist_ok=True)
    work = args.spec.parent/"_work"/("block_"+ident)
    isolated = d.get("sincronizar_planos") or d.get("estacao")
    lines, mix = cache_lines(spec,work,out if isolated else None)
    mix = cached_pickup(spec,lines,mix,work,out,d)
    catalogo.attach(lines,decisions)
    if d.get("pausa_musical") and not isolated:
        mix = np.zeros_like(mix)
        for l in lines:
            voice = wav(work/"voice"/(l["key"]+".mp3.44k.wav"))
            a = round(l["start"]*SR)
            mix[a:a+len(voice)] = voice
    mix = prepare_teaser(lines,d,work,mix)
    frames = sequence(lines,mix,out,d.get("cta_por_ultimo",False))
    compile_lines(lines,d)
    frames,audio = retime(lines,frames,args.velocidade,out)
    if d.get("sincronizar_planos"):
        sync_shots(lines,d)
    if d.get("pausa_musical"):
        level = None
        if d.get("estacao"):
            if ident=="lencois":
                d["pausa_musical"]=[lines[8]["t"], lines[8]["t"]+.25]
            else:
                d["pausa_musical"]=[lines[7]["t"]-1,lines[7]["t"]]
            d["planos"] = [[0 if j==0 else lines[a-1]["t"]+lines[a-1]["duration"]*part,photo,label,fx]
                for j,(a,part,photo,label,fx) in enumerate(d["cortes"])]
            times = [x[0] for x in d["planos"]]+[frames/FPS]
            d["quadros_revisao_s"]=[0]+[(times[j]+times[j+1])/2 for j in d["amostra"]]
        if d.get("trilho_nivel"):
            d["pausa_musical"] = [lines[i]["t"] for i in (6,8)]
            level = lines[-1]["t"]
        audio = remix(audio,spec,d["pausa_musical"],next(l["t"] for l in lines if l.get("cta")),out,level,d.get("estacao"))
    hook = d["gancho"]
    end = next((w[2] for w in lines[0]["words"] if re.search(r"[.!?]$",w[0])),lines[0]["words"][-1][2])
    first = lines[0]["key"]
    voice = wav(out/(first+".wav") if isolated and (out/(first+".wav")).exists() else work/"voice"/(first+".mp3.44k.wav"))
    onset = (.05 + int(np.flatnonzero(abs(voice)>185)[0])/SR)/args.velocidade
    if not fits_hook(hook) or end>d.get("abertura_cache_max_s",2) or onset>.1:
        raise ValueError(f"Abertura: {hook!r}, fim estimado {end:.2f}s (máx. 2s), voz {onset:.3f}s (máx. 0,1s)")
    compile_page(args,out,spec,lines,frames,d,catalog,decisions)
    node = args.pandora/"runtime/node/node.exe"
    motor = args.pandora/"motor_html"
    run(node,KIT/"qa.cjs",out,motor)
    qa = read(out/"qa.json")
    qa.update(first_sentence_over_2s=end>2,voice_start=onset, first_sentence_estimate=end, hook=hook, frames=frames,
              speed=args.velocidade, styles=sorted({l["style"] for l in lines}),
              beats=sum(len(l.get("beats",[])) for l in spec["lines"] if not l.get("wide")))
    save(out/"qa.json",qa)
    if not args.render:
        return
    # The renderer can log a per-scene failure without returning a nonzero exit code.
    started = (out/"job.json").stat().st_mtime_ns
    run(node,motor/"render.mjs",out/"job.json")
    if (out/"motion.mp4.ok").stat().st_mtime_ns < started:
        raise RuntimeError("No fresh completion marker for motion.mp4")
    version = "classica" if args.classico else "adaptativa"
    video = out/(ident.capitalize()+"-"+version+("-13225x" if args.velocidade==1.3225 else "-115x" if args.velocidade!=1 else "")+".mp4")
    run("ffmpeg","-loglevel","error","-y","-i",out/"motion.mp4","-i",audio,
        "-i",ROOT/"brand/kits/fato-esquisito/audio/whoosh.wav","-filter_complex",
        "[2:a]volume=-22dB[sw];[1:a][sw]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=0:latency=1[a]",
        "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",video)
    picks = [0]+[round((frames-1)*i/15) for i in range(1,16)]
    if "quadros_revisao_s" in d:
        picks = [round(t*FPS) for t in d["quadros_revisao_s"]]
        if len(picks)!=16 or sorted(set(picks))!=picks or picks[0]<0 or picks[-1]>=frames:
            raise ValueError("Confira os 16 tempos da folha de revis?o")
    select = "+".join(f"eq(n,{i})" for i in picks)
    run("ffmpeg","-loglevel","error","-y","-threads",str(args.jobs),"-i",video,"-vf",
        f"select='{select}',scale=270:480,tile=4x4","-frames:v","1","-q:v","2",out/"contato.jpg")
    print(video)


if __name__=="__main__":
    main()
