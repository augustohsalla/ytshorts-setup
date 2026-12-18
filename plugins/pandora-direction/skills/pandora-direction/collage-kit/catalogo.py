"""Local motion catalog. Only audited Canvas adapters are eligible for automatic use."""
import json
import re

PACKS = {
    "colagem": ("mg15.06-collage", "colagem.js"),
    "arquivo": ("lemo.archive-lighttable", "mesa.js"),
    "mapa": ("lemo.satellite-briefing", "palco.js"),
    "explicacao": ("herk.vox-explainer", "vox.js"),
    "traco": ("mg15.02-line-art", "linha.js"),
    "orbital": ("code2mp4.orbital", "orbital.js"),
    "dados": ("code2mp4.tech", "JetBrainsMono-700.ttf"),
}

# Every adapter uses the local install. Extract only self-contained drawing helpers;
# avoid initializing full-screen players, WebGL backgrounds or extra timelines.
def helpers(style, path):
    if style == "dados":
        return ""
    s = path.read_text(encoding="utf-8-sig")
    if style == "orbital":
        if "O.ponto =" not in s or "O.ceu =" not in s:
            raise ValueError("orbital.js")
        return s
    if style == "explicacao":
        ink = s[s.index("    traco(svg,"):s.index("    grao(tl)")]
        if not all(name in ink for name in ("seta(", "circulo(", "sublinhar(")):
            raise ValueError("vox.js")
        return 'const NS="http://www.w3.org/2000/svg";const VOX={'+ink+'};'
    names, header = {
        "mapa": (["fio","mira","cruz","anel"], "const g=c,C={ink:'#fff5dc'};"),
        "traco": (["laco","cubica"], ""),
        "arquivo": (["papelBase","ponto","anel","linha","placa"],
                    "const ov=c,K=1,ORANGE='#ffba46',lerp=(a,b,k)=>a+(b-a)*k;"),
    }[style]
    functions = []
    for name in names:
        start = s.index("function "+name+"(")
        first = s.index("\n",start)
        stop = first if s[start:first].rstrip().endswith("}") else s.index("\n}",first)+2
        functions.append(s[start:stop])
    return ("const "+style+"=(()=>{"+header+"\n"+"\n".join(functions)
            +"\nreturn {"+",".join(names)+"}})();")


def discover(root):
    found = {}
    for style,(name,asset) in PACKS.items():
        folder = root/name
        try:
            meta = json.loads((folder/"pacote.json").read_text(encoding="utf-8-sig"))
            path = folder/"assets"/asset
            if meta["id"] != name or not path.is_file() or not meta["licenca"]:
                continue
            scenes = [s["nome"] for s in meta["cenas"] if (folder/s["arquivo"]).is_file()]
            if not scenes:
                continue
            found[style] = dict(id=name, license=meta["licenca"], scenes=scenes,
                                path=path.as_uri(), code="" if style=="colagem" else helpers(style,path))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    if "colagem" not in found:
        raise ValueError(f"Pacote base ausente ou incompatível em {root}")
    return found


def choose(line):
    beats = line.get("beats", [])
    kinds = {b["scene"] for b in beats}
    text = line["text"].casefold()
    if "proof" in kinds:
        return "colagem", "foto integral com crédito"
    if "map" in kinds:
        return "mapa", "mapa do roteiro"
    if "strata" in kinds:
        return "traco", "corte em camadas"
    if "before_after" in kinds:
        return "dados", "comparação de valores"
    if re.search(r"\b(órbita\w*|planetas?|galáxia\w*|lua|astronauta\w*|sistema solar|ovni\w*|disco voador)\b",text):
        return "orbital", "astronomia ou espaço"
    if re.search(r"\b(século|história|cemitério|antiga|décadas|(?:1[5-9]\d\d))\b",text):
        return "arquivo", "contexto histórico"
    if "number" in kinds or any(re.search(r"\d", b.get("text","")) for b in beats
                                if b["scene"] in ("stamp","card")):
        return "dados", "valor do roteiro"
    if re.search(r"\b(vento|correnteza|empurr\w+|pressão|camadas?|inclina\w*|evapor\w*)\b",text):
        return "traco", "movimento ou mecanismo"
    if re.search(r"\b(rio|litoral|município|norte|sul|quilômetros|satélite)\b",text):
        return "mapa", "referência geográfica"
    if re.search(r"\b(porque|explicação|segurava|causa|funciona|por quê|por que|descobr\w+)\b",text):
        return "explicacao", "explicação visual"
    return "colagem", "fotografia"


def plan(spec, direction, catalog):
    lines = [l for l in spec["lines"] if not l.get("wide")]
    manual = direction.get("estilos", {})
    result = []
    for i,line in enumerate(lines,1):
        style,reason = choose(line)
        if i in (1,len(lines)):
            style,reason = "colagem","abertura ou loop"
        elif not any(b["scene"]=="proof" for b in line.get("beats",[])) and str(i) in manual:
            style,reason = manual[str(i)],"direção manual"
            if style not in PACKS:
                raise ValueError(f"Estilo desconhecido na fala {i}: {style}")
        if style not in catalog:
            reason = f"{style} indisponível, mantendo a colagem"
            style = "colagem"
        result.append(dict(line=i,style=style,package=catalog[style]["id"],reason=reason))
    return result


def attach(lines, decisions):
    for l in lines:
        if l.get("cta"):
            l["style"]="colagem"
        else:
            l["style"]=decisions[l["source_line"]-1]["style"]
