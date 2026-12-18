// Read YouTube Studio video analytics for several videos in ONE preview_evaluate call.
// Read-only: it loads each analytics page in a hidden same-origin iframe and reads the text;
// it never clicks or edits anything.
//
// How to run (agent): open a preview tab at https://studio.youtube.com (the owner's login), replace __IDS__ below with a JSON list of video IDs, and pass the whole
// file as the preview_evaluate expression. It returns "started" at once (evaluate times out at 15 s);
// then poll with the expression  JSON.stringify(window.__studio)  until status is "done"
// ({status, read_at, videos: {id: {overview, engagement, reach}}}). Do not navigate the tab meanwhile.
// Save that JSON to a file and run studio_ingest.py on it.
// Studio UI is pt-BR. About 10-25 s per video.
window.__studio = { status: "running" };
(async (ids) => {
  const num = (s) => {
    if (s == null) return null;
    s = s.trim().replace(/\u00a0/g, " ");
    const m = s.match(/^([+-]?[\d.,]+)\s*(mil|mi)?$/i);
    if (!m) return null;
    // pt-BR: "1.353" = 1353, "3,6" = 3.6, "1,3 mil" = 1300
    let v = parseFloat(m[1].replace(/\.(?=\d{3}\b)/g, "").replace(",", "."));
    if (m[2]) v *= m[2].toLowerCase() === "mil" ? 1e3 : 1e6;
    return v;
  };
  const pnum = (s) => (s && /%$/.test(s) ? num(s.replace("%", "")) : null);
  const dur = (s) => {
    const m = (s || "").trim().match(/^(?:(\d+):)?(\d+):(\d{2})$/);
    return m ? (+(m[1] || 0)) * 3600 + (+m[2]) * 60 + (+m[3]) : null;
  };

  const parse = (hub, text) => {
    const start = text.indexOf("Principais métricas");
    if (start < 0) return null;
    const L = text.slice(start).split("\n").map((l) => l.replace(/[\u200e\u2066-\u2069]/g, "").trim()).filter(Boolean);
    const after = (label) => { const i = L.indexOf(label); return i >= 0 ? L[i + 1] : null; };
    const before = (label) => { const i = L.indexOf(label); return i > 0 ? L[i - 1] : null; };
    const pairs = (j, isVal) => { const o = {}; for (; j < L.length - 1 && isVal(L[j + 1]); j += 2) o[L[j]] = L[j + 1]; return o; };
    const o = {};
    const src = L.findIndex((l) => l.startsWith("Como os espectadores encontraram"));
    if (hub === "overview") {
      o.watch_hours = num(after("Tempo de exibição (horas)"));
      o.subs_gained = num(after("Inscritos"));
      o.views_last48h = num(after("Visualizações em 48 horas")); // rolling: the LAST 48 h, not the first
      o.stayed_pct = pnum(before("Continuaram assistindo"));
      o.swiped_pct = pnum(before("Ignorado"));
      o.performance = L.find((l) => /^Desempenho /.test(l)) || null;
      if (src >= 0) {
        const p = pairs(src + 2, (v) => num(v) != null);
        o.sources_48h = Object.fromEntries(Object.entries(p).map(([k, v]) => [k, num(v)]));
      }
    } else if (hub === "engagement") {
      o.engaged_views = num(after("Visualizações intencionais"));
      const k = L.lastIndexOf("Duração média da visualização"); // "0:20" then label, in the retention card
      o.avg_view_s = k > 0 ? dur(L[k - 1]) : null;
      o.avg_view_pct = pnum(before("Porcentagem média de visualização"));
      o.stayed_pct = pnum(before("Continuaram assistindo"));
      o.likes = num(after("Marcações Gostei"));
      o.shares = num(after("Compartilhamentos"));
    } else if (hub === "reach") {
      o.unique_viewers = num(after("Espectadores únicos"));
      o.impressions = num(after("Impressões"));
      o.ctr_pct = pnum(after("Taxa de cliques de impressões"));
      if (src >= 0) {
        let j = src + 1;
        if (!/%$/.test(L[j + 1] || "")) j++; // skip the "Visualizações • Desde a publicação" caption
        o.sources_pct = Object.fromEntries(Object.entries(pairs(j, (v) => /%$/.test(v))).map(([k, v]) => [k, pnum(v)]));
      }
      const t = L.indexOf("Termos de pesquisa do YouTube");
      const j = t >= 0 ? L.indexOf("Participação total no tráfego", t) : -1;
      if (j > 0) o.search_terms = Object.fromEntries(Object.entries(pairs(j + 2, (v) => /%$/.test(v))).map(([k, v]) => [k, pnum(v)]));
    }
    return o;
  };

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const load = async (url, hub) => {
    const f = document.createElement("iframe");
    f.style.cssText = "position:fixed;left:-3000px;top:0;width:1280px;height:2400px;";
    f.src = url;
    document.body.appendChild(f);
    let last = null;
    try {
      for (let t = 0; t < 30; t++) {
        await sleep(1000);
        let text = "";
        try { text = f.contentDocument.body.innerText; } catch (e) { return { error: "iframe blocked: " + e.message }; }
        const o = parse(hub, text);
        const filled = o && Object.values(o).some((v) => v != null && !(typeof v === "object" && !Object.keys(v).length));
        if (filled && t >= 4 && JSON.stringify(o) === JSON.stringify(last)) return o; // stable for 1 s
        last = o;
      }
      return last || { error: "not loaded" };
    } finally {
      f.remove();
    }
  };

  const out = { read_at: new Date().toISOString(), videos: {} };
  for (const id of ids) {
    out.videos[id] = {};
    for (const hub of ["overview", "engagement", "reach"]) {
      out.videos[id][hub] = await load(`https://studio.youtube.com/video/${id}/analytics/hub_${hub}`, hub);
    }
  }
  return out;
})(__IDS__).then(
  (r) => { window.__studio = { status: "done", ...r }; },
  (e) => { window.__studio = { status: "error", error: String(e) }; }
);
"started";
