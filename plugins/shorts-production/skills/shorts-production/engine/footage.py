"""Free real footage for the block scene 'clip': search, download, trim, and record the license.

Only licenses that allow commercial use in a monetized video WITHOUT binding our video to a licence:
  CC0, public domain, CC BY (credit in the description), Pexels License, Pixabay Content License.
Never CC BY-SA (share-alike), never NC/ND, never stock that needs payment. See brand/footage/README.md.

  python footage.py search wikimedia "fireworks"          (no key needed)
  python footage.py search pexels "fireworks night"       (needs PEXELS_API_KEY in .env, free)
  python footage.py search pixabay "fireworks"            (needs PIXABAY_API_KEY in .env, free)
  python footage.py search wikimedia "wood frog" --photo  (photos; also pixabay)
  python footage.py add wood_frog wikimedia:"File:Wood frog.jpg" [--zoom in|out]   (a photo becomes a slow-zoom clip)
  python footage.py add frog_photo pixabay-photo:1234567
  python footage.py add fireworks_night wikimedia:"File:Kamakura underwater fireworks 2.webm" [--start 3 --dur 10]
  python footage.py add rain_street pexels:1234567 | pixabay:7654321
  python footage.py list
  python footage.py restore      (re-download the clips in manifest.json; the .mp4 files are not in git)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("YTS_WORKSPACE") or os.getcwd()  # workspace root: channels/, runs/, brand/ live here
DIR = os.path.join(REPO, "brand", "footage")
MANIFEST = os.path.join(DIR, "manifest.json")
UA = {"User-Agent": "footage-fetch/0.1 (free-license footage for an original video)"}
OK_WM = re.compile(r"^(CC0|Public domain|PD.*|CC BY \d(\.\d)?( \w+)?|Attribution)$", re.I)  # CC BY without -SA/-NC/-ND; "Attribution" = attribution-only template (e.g. Copernicus Sentinel), credit required


def env(name):
    p = os.path.join(REPO, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            k, _, v = line.strip().partition("=")
            if k == name and v:
                return v.strip().strip('"')
    v = os.environ.get(name)
    if not v:
        raise SystemExit(f"{name} is missing in .env (free key: see brand/footage/README.md)")
    return v


def get(url, params=None, headers=None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


# ------------------------------------------------------------------ sources -> uniform records
def wm_info(titles):
    d = get("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "titles": "|".join(titles), "prop": "imageinfo",
        "iiprop": "url|size|extmetadata|mediatype", "iiextmetadatafilter": "LicenseShortName|Artist|AttributionRequired"})
    out = []
    for p in d["query"]["pages"].values():
        if "imageinfo" not in p:
            continue
        ii = p["imageinfo"][0]
        m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "?")
        out.append(dict(src="wikimedia", id=p["title"], url=ii["url"], page=ii.get("descriptionurl"), w=ii.get("width"),
                        h=ii.get("height"), dur=round(ii.get("duration") or 0, 1), license=lic,
                        author=strip_html(m.get("Artist", {}).get("value")), ok=bool(OK_WM.match(lic.strip()))))
    return out


def wm_search(q, n=20, photo=False):
    d = get("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "list": "search", "srnamespace": 6,
        "srsearch": q + (" filetype:bitmap" if photo else " filetype:video"), "srlimit": n})
    titles = [r["title"] for r in d["query"]["search"]]
    return wm_info(titles) if titles else []


def _pexels(v):
    files = sorted([f for f in v["video_files"] if f.get("width")], key=lambda f: -f["width"])
    best = next((f for f in files if f["width"] <= 1920), files[-1])
    return dict(src="pexels", id=str(v["id"]), url=best["link"], page=v["url"], w=best["width"], h=best["height"],
                dur=v["duration"], license="Pexels License", author=v["user"]["name"], ok=True)


def px_search(q, n=15):
    d = get("https://api.pexels.com/videos/search", {"query": q, "per_page": n}, {"Authorization": env("PEXELS_API_KEY")})
    return [_pexels(v) for v in d["videos"]]


def px_one(i):
    return _pexels(get(f"https://api.pexels.com/videos/videos/{i}", headers={"Authorization": env("PEXELS_API_KEY")}))


def _pixabay(v):
    vs = [f for f in v["videos"].values() if f.get("url") and f.get("width")]
    fit = [f for f in vs if f["width"] <= 1920]
    f = max(fit, key=lambda f: f["width"]) if fit else min(vs, key=lambda f: f["width"])  # <= 1080p: smaller downloads
    return dict(src="pixabay", id=str(v["id"]), url=f["url"], page=v["pageURL"], w=f["width"], h=f["height"],
                dur=v["duration"], license="Pixabay Content License", author=v["user"], ok=True)


def pb_search(q, n=15, ident=None):
    p = {"key": env("PIXABAY_API_KEY"), "per_page": max(3, n)}
    p.update({"id": ident} if ident else {"q": q})
    return [_pixabay(v) for v in get("https://pixabay.com/api/videos/", p)["hits"] if any(f.get("width") for f in v["videos"].values())]


def _pixabay_photo(v):
    return dict(src="pixabay", id=str(v["id"]), url=v["largeImageURL"], page=v["pageURL"], w=v["imageWidth"],
                h=v["imageHeight"], dur=0, license="Pixabay Content License", author=v["user"], ok=True, photo=True)


def pb_photo_search(q, n=15, ident=None):
    p = {"key": env("PIXABAY_API_KEY"), "per_page": max(3, n), "image_type": "photo"}
    p.update({"id": ident} if ident else {"q": q})
    return [_pixabay_photo(v) for v in get("https://pixabay.com/api/", p)["hits"]]


def is_photo(rec):
    return rec.get("photo") or (rec["src"] == "wikimedia" and rec["url"].lower().split("?")[0].rsplit(".", 1)[-1] in ("jpg", "jpeg", "png", "tif", "tiff", "webp"))


def resolve(ref):
    src, _, ident = ref.partition(":")
    if src == "pixabay-photo":
        r = pb_photo_search(None, ident=ident)
    elif src == "wikimedia":
        r = wm_info([ident])
    elif src == "pexels":
        r = [px_one(ident)]
    elif src == "pixabay":
        r = pb_search(None, ident=ident)
    else:
        raise SystemExit("source must be wikimedia:, pexels: or pixabay:")
    if not r:
        raise SystemExit(f"not found: {ref}")
    return r[0]


# ------------------------------------------------------------------ commands
def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else {}


def add(name, ref, start, dur, zoom="in", crop=None):
    if not re.fullmatch(r"[a-z0-9_]+", name):
        raise SystemExit("name: lowercase letters, digits and _ only")
    rec = resolve(ref)
    if not rec["ok"]:
        raise SystemExit(f"licence '{rec['license']}' not allowed (only CC0, public domain, CC BY, Pexels, Pixabay)")
    os.makedirs(DIR, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:  # downloads are untrusted data: own empty dir, only ffmpeg reads them
        raw = os.path.join(tmp, "src.bin")
        req = urllib.request.Request(rec["url"], headers=UA)
        with urllib.request.urlopen(req, timeout=300) as r, open(raw, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        out = os.path.join(DIR, name + ".mp4")
        if is_photo(rec):  # real photo -> slow zoom clip (Ken Burns), same licence rules, 1920x1080 30 fps
            n = int(dur * 30)
            z = "1+0.12*on/{n}" if zoom == "in" else "1.12-0.12*on/{n}"
            pre = ""
            if crop:  # x,y,w,h as fractions of the photo: frame the animal when it is small in the shot
                cx, cy, cw, ch = (float(v) for v in crop.split(","))
                pre = f"crop=iw*{cw}:ih*{ch}:iw*{cx}:ih*{cy},"
            vf = (pre + "scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,"
                  f"zoompan=z='{z.format(n=n)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1920x1080:fps=30")
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", raw, "-frames:v", str(n), "-vf", vf,
                   "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", out]
            start = 0
        else:
            # no audio (never someone else's sound), max 1920 wide, 30 fps, trimmed
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-i", raw, "-t", str(dur), "-an",
                   "-vf", "scale='min(1920,iw)':-2,fps=30", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                   "-pix_fmt", "yuv420p", out]
        subprocess.run(cmd, check=True)
    m = load_manifest()
    m[name] = {k: rec[k] for k in ("src", "id", "page", "license", "author")}
    m[name].update(start=start, dur=dur, credit=credit_line(rec))
    if is_photo(rec):
        m[name].update(photo=True, zoom=zoom, **({"crop": crop} if crop else {}))
    json.dump(m, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"saved brand/footage/{name}.mp4  [{rec['license']}]  {rec['page']}")


def credit_line(rec):
    """Text for the video description. CC BY requires it; for the others it's a courtesy we keep anyway."""
    lic = rec["license"]
    who = rec["author"] or "autor desconhecido"
    if lic.upper().startswith("CC BY") or lic.lower() == "attribution":
        return f"Imagem: {who}, {lic}, via Wikimedia Commons ({rec['page']})"
    if lic.upper().startswith(("CC0", "PUBLIC", "PD")):
        return f"Imagem: {who} (domínio público), via Wikimedia Commons"
    site = "Pexels" if rec["src"] == "pexels" else "Pixabay"
    return f"Imagem: {who} via {site}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("source", choices=["wikimedia", "pexels", "pixabay"])
    s.add_argument("query")
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("ref")
    a.add_argument("--start", type=float, default=0)
    a.add_argument("--dur", type=float, default=12)
    a.add_argument("--zoom", choices=["in", "out"], default="in", help="photos only: slow zoom direction")
    a.add_argument("--crop", help="photos only: x,y,w,h fractions to frame the subject, e.g. 0.3,0.2,0.4,0.45")
    s.add_argument("--photo", action="store_true", help="search photos instead of videos (wikimedia, pixabay)")
    sub.add_parser("list")
    sub.add_parser("restore")
    o = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if o.cmd == "search":
        if o.photo:
            if o.source not in ("wikimedia", "pixabay"):
                raise SystemExit("--photo: wikimedia or pixabay")
            res = wm_search(o.query, photo=True) if o.source == "wikimedia" else pb_photo_search(o.query)
        else:
            res = {"wikimedia": wm_search, "pexels": px_search, "pixabay": pb_search}[o.source](o.query)
        for r in res:
            flag = "OK " if r["ok"] else "-- "
            print(f"{flag}{r['src']}:{r['id']}  {r['w']}x{r['h']}  {r['dur']}s  [{r['license']}]  {r['author'][:30]}")
    elif o.cmd == "add":
        add(o.name, o.ref, o.start, o.dur, o.zoom, o.crop)
    elif o.cmd == "restore":
        for k, v in load_manifest().items():
            if not os.path.exists(os.path.join(DIR, k + ".mp4")):
                src = "pixabay-photo" if v.get("photo") and v["src"] == "pixabay" else v["src"]
                add(k, f"{src}:{v['id']}", v["start"], v["dur"], v.get("zoom", "in"), v.get("crop"))
    else:
        for k, v in load_manifest().items():
            print(f"{k:24} [{v['license']}]  {v['page']}")


if __name__ == "__main__":
    main()
