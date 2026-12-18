#!/usr/bin/env python3
"""Daily metrics report: one scoreboard row per Short + a short summary with a recommendation.

Joins three sources:
  dashboard/data/snapshots.jsonl  public views over time (collect.py)  -> views at 1 h / 24 h / 48 h
  dashboard/data/studio.jsonl     Studio numbers (studio_read.js + studio_ingest.py)
                                  -> % continuaram assistindo, retention, traffic sources, 48 h views
  dashboard/videos.json     pipeline data -> block spec (form, chapter, first line = hook), hook type

Writes dashboard/reports/<YYYY-MM-DD>.md (local, outside git) and prints it.
Views at 1 h / 24 h come from snapshots interpolated from 0 at publish time: they are marked "~" when
no snapshot falls within 25% of that age. Studio's "Visualizações em 48 horas" is a rolling window (the LAST 48 h),
so it only stands in for the first 48 h when that read happened within 3 h of the Short turning 48 h old.

Thresholds below are starting points, not YouTube rules; tune them as the channel builds history.

Usage: python report.py --channel <slug> [--date YYYY-MM-DD]
"""
import argparse, datetime as dt, json, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  (ts, value_at, series_of, load)

ROOT = build.ROOT
DATA = build.DATA
SP = build.SP
REPORTS = ROOT / "dashboard" / "reports"

STAYED_GOOD = 60     # % "continuaram assistindo" that reads as a strong hook
STAYED_OK = 45
PUSH_VIEWS_48H = 500  # the feed clearly tested the Short
DEAD_VIEWS_48H = 50   # the feed barely showed it
WEEKDAYS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def latest_studio():
    p = DATA / "studio.jsonl"
    best = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            cur = best.setdefault(r["id"], {})
            for hub in ("overview", "engagement", "reach"):  # newest good read per hub
                if hub in r:
                    cur[hub] = r[hub]
                    cur[hub + "_t"] = r["t"]
    return best


def views_at(pts, pub, h, snaps_t):
    v = build.value_at(pts, pub + h * 3600)
    if v is None:
        return None, False
    near = any(abs(t - (pub + h * 3600)) <= 0.25 * h * 3600 for t in snaps_t)
    return round(v), near


def fmt_v(v, exact):
    return "—" if v is None else (f"{v:,}".replace(",", ".") if exact else f"~{v:,}".replace(",", "."))


def pct(x):
    return "—" if x is None else f"{x:.0f}%".replace(".", ",")


def main_source(st):
    src = (st.get("reach") or {}).get("sources_pct") or {}
    if not src:
        s48 = (st.get("overview") or {}).get("sources_48h") or {}
        tot = sum(v for v in s48.values() if v) or 0
        src = {k: 100 * v / tot for k, v in s48.items() if v} if tot else {}
    if not src:
        return "—", None
    k = max(src, key=src.get)
    return f"{k} {src[k]:.0f}%", src.get("Feed dos Shorts")


def pipeline_info(reg):
    info = {"form": "—", "chapter": "—", "hook_line": "—", "hook_type": reg.get("hook") or "—", "series": reg.get("series") or "—"}
    b = reg.get("block")
    if b and (ROOT / b).exists():
        spec = json.loads((ROOT / b).read_text(encoding="utf-8"))
        info["form"] = spec.get("form") or "—"
        info["chapter"] = spec.get("chapter") or "—"
        lines = spec.get("lines") or []
        if lines:
            first = lines[0]
            info["hook_line"] = first.get("text") if isinstance(first, dict) else str(first)
    return info


def verdict(row):
    """One-line read of a Short, from the feed's two signals: did it get shown, did people stay."""
    v48 = row["v48"] if row["v48"] is not None else row["views"]  # 24-48 h: views so far
    stayed = row["stayed"]
    if row["age_h"] < 24:
        return "cedo demais (menos de 24 h)"
    if stayed is None:
        return "sem dados do Studio"
    shown = v48 is not None and v48 >= PUSH_VIEWS_48H
    dead = v48 is not None and v48 < DEAD_VIEWS_48H
    if shown and stayed >= STAYED_OK:
        return "PEGOU: feed testou e o gancho segurou"
    if shown:
        return "feed testou, mas a maioria deslizou: trocar gancho/1º frame"
    if dead and stayed >= STAYED_GOOD:
        return "gancho bom, mas o feed quase não mostrou (amostra pequena)"
    if dead:
        return "feed quase não mostrou e pouca gente ficou"
    return "no meio: acompanhar"


def recommend(rows):
    # Shorts with 24 h+ and Studio data; between 24 and 48 h the views so far stand in for 48 h
    done = [dict(r, v48=r["v48"] if r["v48"] is not None else r["views"]) for r in rows
            if r["age_h"] >= 24 and r["stayed"] is not None]
    out = []
    if not done:
        return ["Ainda não há Short com 24 h e dados do Studio: manter 1 Short/dia e esperar."]
    hits = [r for r in done if r["v48"] >= PUSH_VIEWS_48H and r["stayed"] >= STAYED_OK]
    last3 = sorted(done, key=lambda r: -r["pub"])[:3]
    med48 = statistics.median([r["v48"] or 0 for r in last3])
    medstay = statistics.median([r["stayed"] for r in last3])
    if len(last3) >= 3 and med48 >= PUSH_VIEWS_48H and medstay >= STAYED_OK:
        out.append(f"Subir para 2 Shorts/dia: mediana dos últimos 3 = {med48:.0f} views em 48 h e {medstay:.0f}% continuaram.")
    else:
        why = f"só {len(last3)} Short(s) com 24 h+ e dados do Studio" if len(last3) < 3 else f"mediana dos últimos 3 = {med48:.0f} views/48 h, {medstay:.0f}% continuaram"
        out.append(f"Manter 1 Short/dia ({why}; regra: subir com mediana ≥ {PUSH_VIEWS_48H} views/48 h e ≥ {STAYED_OK}% continuaram).")
    if hits:
        forms = sorted({r["form"] for r in hits})
        out.append("Repetir o que pegou: " + "; ".join(f"“{r['title']}” (forma {r['form']}, gancho “{r['hook_line'][:60]}”)" for r in hits[:3])
                   + (f". Formas que pegaram: {', '.join(forms)}." if forms != ['—'] else "."))
    weak_hook = [r for r in done if r["stayed"] < STAYED_OK]
    weak_hook = [r for r in weak_hook if r["v48"] >= DEAD_VIEWS_48H]  # tiny samples are noise
    shown_weak = [r for r in weak_hook if r["v48"] >= PUSH_VIEWS_48H]
    if shown_weak:
        out.append("O feed mostrou, mas a maioria deslizou (menos de %d%% ficaram): " % STAYED_OK
                   + "; ".join(f"“{r['title']}” {r['stayed']:.0f}% de {r['v48']} views" for r in shown_weak)
                   + ". Testar gancho mais direto no 1º segundo: afirmação + imagem forte em vez de pergunta.")
    starved = [r for r in done if r["v48"] < DEAD_VIEWS_48H]
    if starved:
        out.append("Sem distribuição (menos de %d views em 48 h): " % DEAD_VIEWS_48H + "; ".join(f"“{r['title']}”" for r in starved)
                   + ". Com poucas impressões o % continuaram é ruído; olhar título/tema e horário, não o gancho.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True, help="channel slug from dashboard/channels.json")
    ap.add_argument("--date", help="report date (default today)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    snaps, meta, reg = build.load()
    snaps = sorted([s for s in snaps if s["channel"] == a.channel], key=lambda s: s["t"])
    if not snaps:
        sys.exit("No snapshots. Run collect.py first.")
    last = snaps[-1]
    now = build.ts(last["t"])
    snaps_t = [build.ts(s["t"]) for s in snaps]
    studio = latest_studio()

    rows = []
    longs = []
    for vid, cur in last["items"].items():
        m = meta.get(vid, {})
        pub = build.ts(m["published"])
        st = studio.get(vid, {})
        ov, en = st.get("overview") or {}, st.get("engagement") or {}
        if (m.get("seconds") or 0) > build.SHORT_MAX_S:
            longs.append(dict(id=vid, title=m.get("title"), views=cur.get("v", 0), watch_h=ov.get("watch_hours"),
                              avg_s=en.get("avg_view_s"), avg_pct=en.get("avg_view_pct"),
                              src=main_source(st)[0], ctr=(st.get("reach") or {}).get("ctr_pct"),
                              impr=(st.get("reach") or {}).get("impressions")))
            continue
        pts = build.series_of(vid, pub, snaps)
        v1, e1 = views_at(pts, pub, 1, snaps_t)
        v24, e24 = views_at(pts, pub, 24, snaps_t)
        v48, e48 = views_at(pts, pub, 48, snaps_t)
        last48 = ov.get("views_last48h", ov.get("views_48h"))
        if last48 is not None and st.get("overview_t") and abs(build.ts(st["overview_t"]) - (pub + 48 * 3600)) <= 3 * 3600:
            v48, e48 = int(last48), True
        src, feed = main_source(st)
        info = pipeline_info(reg.get(vid, {}))
        views = cur.get("v", 0)
        p = dt.datetime.fromtimestamp(pub, SP)
        rows.append(dict(
            id=vid, title=m.get("title", vid), pub=pub, pub_s=f"{WEEKDAYS[p.weekday()]} {p:%d/%m %H:%M}",
            age_h=(now - pub) / 3600, views=views, v1=v1, e1=e1, v24=v24, e24=e24, v48=v48, e48=e48,
            stayed=en.get("stayed_pct", ov.get("stayed_pct")), avg_pct=en.get("avg_view_pct"), avg_s=en.get("avg_view_s"),
            src=src, feed=feed, likes_k=1000 * cur.get("l", 0) / views if views >= 100 else None,
            subs=ov.get("subs_gained"), shares=en.get("shares"), seconds=m.get("seconds"),
            studio_t=st.get("engagement_t") or st.get("overview_t"), **info,
        ))
    rows.sort(key=lambda r: -r["pub"])
    for r in rows:
        r["verdict"] = verdict(r)

    day = a.date or dt.datetime.now(SP).strftime("%Y-%m-%d")
    prev = [s for s in snaps if build.ts(s["t"]) <= now - 86400]
    d_subs = (last.get("subs") or 0) - (prev[-1].get("subs") or 0) if prev else None
    tot = sum(i.get("v", 0) for i in last["items"].values())
    tot_prev = sum(build.value_at(build.series_of(v, build.ts(meta[v]["published"]), snaps), now - 86400) or 0
                   for v in last["items"] if v in meta)

    L = [f"# Métricas {last.get('title', a.channel)} — {day}", ""]
    L.append(f"Snapshot público: {dt.datetime.fromtimestamp(now, SP):%d/%m %H:%M} · inscritos {last.get('subs')}"
             + (f" ({d_subs:+d} em 24 h)" if d_subs is not None else "")
             + f" · views dos vídeos públicos {tot:,} (≈ {tot - tot_prev:+,.0f} em 24 h)".replace(",", "."))
    st_ts = [r["studio_t"] for r in rows if r["studio_t"]]
    L.append(f"Studio lido em: {max(st_ts)[:16].replace('T', ' ')} UTC" if st_ts else "Studio: sem leitura ainda (rodar studio_read.js).")
    L += ["", "## Resumo e recomendação", ""] + [f"- {x}" for x in recommend(rows)]
    L += ["", "## Placar dos Shorts", "",
          "| Short | Publicado | Idade | Views | 1 h | 24 h | 48 h | Continuaram | Retenção média | Origem principal | Likes/1k | Inscr. | Forma · capítulo | Leitura |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ret = "—" if r["avg_pct"] is None else f"{r['avg_pct']:.0f}% ({r['avg_s']} s)"
        L.append(f"| [{r['title']}](https://youtube.com/shorts/{r['id']}) | {r['pub_s']} | {r['age_h']:.0f} h | {fmt_v(r['views'], True)} "
                 f"| {fmt_v(r['v1'], r['e1'])} | {fmt_v(r['v24'], r['e24'])} | {fmt_v(r['v48'], r['e48'])} | {pct(r['stayed'])} | {ret} "
                 f"| {r['src']} | {'—' if r['likes_k'] is None else f'{r['likes_k']:.0f}'} | {'—' if r['subs'] is None else f'{r['subs']:+.0f}'} "
                 f"| {r['form']} · {r['chapter']} | {r['verdict']} |")
    L += ["", "Ganchos (1ª fala):", ""] + [f"- **{r['title']}**: “{r['hook_line']}” (tipo: {r['hook_type']}, {r['seconds']} s)" for r in rows]
    if longs:
        L += ["", "## Vídeos longos", "", "| Vídeo | Views | Horas | Duração média | Impressões | CTR | Origem principal |", "|---|---|---|---|---|---|---|"]
        for v in longs:
            avg = "—" if not v["avg_s"] else f"{v['avg_s'] // 60}:{v['avg_s'] % 60:02d} ({pct(v['avg_pct'])})"
            L.append(f"| [{v['title']}](https://youtu.be/{v['id']}) | {v['views']} | {v['watch_h'] if v['watch_h'] is not None else '—'} | {avg} "
                     f"| {v['impr'] if v['impr'] is not None else '—'} | {pct(v['ctr'])} | {v['src']} |")
    L += ["", f"~ = estimado (sem snapshot perto dessa idade). Limiares: continuaram bom ≥ {STAYED_GOOD}%, ok ≥ {STAYED_OK}%; "
          f"feed testou ≥ {PUSH_VIEWS_48H} views/48 h; sem distribuição < {DEAD_VIEWS_48H}.", ""]

    text = "\n".join(L)
    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / f"{day}.md"
    out.write_text(text, encoding="utf-8")
    print(text)
    print(f"\n(gravado em {out.relative_to(ROOT)})")


if __name__ == "__main__":
    main()
