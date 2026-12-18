#!/usr/bin/env python3
"""Dossiê de provas de trabalho humano (runs/_provas/).

Só lê o que já existe no repositório (sem gerar mídia, sem API, sem gasto). Para cada vídeo de
dossier/videos.json (in your workspace; see videos.example.json) monta uma pasta AAAA-MM-DD_canal_slug com: README.md (linha do tempo,
quem fez o quê, horas e iterações estimadas), INDICE.md (arquivos por categoria com sha256),
evidencias.json, roteiro (atual + histórico de reescritas), checagem de fatos, direção/montagem,
material e licenças, voz, renders (só hash), capas e o pacote de publicação. Arquivos pequenos de
texto/imagem são COPIADOS (a maioria do material de trabalho não está no git); MP4/áudio só entram
por hash. Tudo que é copiado ou escrito passa por redação (e-mails, IDs de canal/projeto, chaves,
caminho do usuário). Depois escreve runs/_provas/README.md (índice + modelo de contestação).

Uso:
  python collect.py                 # todos os vídeos (run from the workspace root)
  python collect.py <texto> ...     # só pastas que contêm o texto
  python collect.py --descobrir     # IDs/vídeos nos registros que faltam no manifesto
  python collect.py --so-indice     # só refaz runs/_provas/README.md

Output language: pt-BR (reference implementation; translate the CAT_TITULO/L.append strings for another language).
"""
import argparse, datetime as dt, difflib, glob, hashlib, json, os, re, shutil, subprocess, sys, unicodedata
from pathlib import Path

ROOT = Path(os.environ.get('YTS_WORKSPACE') or os.getcwd()).resolve()   # workspace root
OUT = ROOT / 'runs' / '_provas'
CFG = ROOT / 'dossier' / 'videos.json'                                   # your manifest (see videos.example.json)
MODELO = Path(__file__).with_name('dossier-readme.template.md')
HASH_CACHE = OUT / '.hashes.json'
CATS = ['roteiro', 'fatos', 'direcao', 'material', 'voz', 'renders', 'capas', 'publicacao']
CAT_TITULO = {
    'roteiro': '1. Roteiro (versões e reescritas)',
    'fatos': '2. Checagem de fatos e fontes',
    'direcao': '3. Direção e montagem',
    'material': '4. Material, créditos e licenças',
    'voz': '5. Voz',
    'renders': '6. Versões renderizadas, contact sheets e QA',
    'capas': '7. Capas',
    'publicacao': '8. Pacote de publicação',
}
COPY_EXT = {'.md', '.json', '.html', '.txt', '.srt', '.py', '.sh', '.jpg', '.jpeg', '.png', '.csv'}
EXCLUI = re.compile(r'(/_work/|/frames/|__pycache__|\.ok$|/diag_rapido|/catalogo/(?!pacote\.json)|\.f32$|/\.)')
FRAGMENTO = re.compile(r'(^|/)(f\d[\d.]*|motion[^/]*|intro[^/]*|fim[^/]*|abertura[^/]*|mix[^/]*|hook[^/]*|f0)\.(mp4|wav)$')

REDACAO = [
    (re.compile(r'[\w.+-]+@(?:gmail|hotmail|outlook|yahoo)\.[\w.-]+', re.I), '[e-mail omitido]'),
    (re.compile(r'\bUC[\w-]{22}\b'), '[id-canal omitido]'),
    (re.compile(r'AIza[\w-]{30,}'), '[chave omitida]'),
    (re.compile(r'(?i)(Users(?:\\\\|\\|/))[^\\/\s"]+'), r'\1<usuario>'),
    (re.compile(r'("voice_id"\s*:\s*")[A-Za-z0-9]{20}(")'), r'\1[id-voz omitido]\2'),
]
# Extra patterns to hide (account names, project ids, partner names): dossier/redact.txt, one regex per line.
_extra = ROOT / 'dossier' / 'redact.txt'
if _extra.exists():
    for _l in _extra.read_text(encoding='utf-8').splitlines():
        if _l.strip() and not _l.startswith('#'):
            REDACAO.append((re.compile(_l.strip(), re.I), '[omitido]'))


def red(s):
    for rx, rep in REDACAO:
        s = rx.sub(rep, s)
    return s


def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def git(*args):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', '-C', str(ROOT), *args],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.stdout


def wr(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(red(text))


# ---------- hash e arquivos ----------
_cache = {}


def sha(rel):
    p = ROOT / rel
    st = p.stat()
    k = f'{rel}|{st.st_size}|{int(st.st_mtime)}'
    if k not in _cache:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''):
                h.update(b)
        _cache[k] = h.hexdigest()
    return _cache[k]


def duracao(rel):
    ff = shutil.which('ffprobe')
    if not ff or not rel.lower().endswith('.mp4'):
        return None
    try:
        r = subprocess.run([ff, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(ROOT / rel)],
                           capture_output=True, text=True, timeout=30)
        return round(float(r.stdout.strip()), 1)
    except Exception:
        return None


def expandir(padroes, ctx):
    """Globs com {bloco}/{trabalho}/...; padrão com variável ausente é ignorado."""
    achados = []
    for pad in padroes:
        try:
            pad = pad.format(**ctx)
        except KeyError:
            continue
        for m in glob.glob(pad, root_dir=ROOT, recursive=True):
            m = m.replace('\\', '/')
            if (ROOT / m).is_file() and not EXCLUI.search('/' + m) and not FRAGMENTO.search(m):
                achados.append(m)
    return sorted(set(achados))


def info(rel):
    p = ROOT / rel
    st = p.stat()
    d = {'origem': rel, 'tamanho': st.st_size, 'sha256': sha(rel),
         'modificado': dt.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M')}
    if rel.lower().endswith('.mp4'):
        d['duracao_s'] = duracao(rel)
    return d


# ---------- extração de trechos ----------
def secao_md(rel, marcador=None, titulo_re=None):
    """Trecho de um .md: do cabeçalho (qualquer nível >= 2) que casa até o próximo cabeçalho de nível igual ou menor."""
    p = ROOT / rel
    if not p.exists():
        return None
    linhas = p.read_text(encoding='utf-8', errors='replace').splitlines()
    nivel = lambda l: len(l) - len(l.lstrip('#')) if re.match(r'#{1,6} ', l) else 99
    ini = None
    for i, l in enumerate(linhas):
        if 2 <= nivel(l) < 99 and ((marcador and marcador in l) or (titulo_re and re.search(titulo_re, l, re.I))):
            ini = i
            break
    if ini is None:
        return None
    fim = len(linhas)
    for j in range(ini + 1, len(linhas)):
        if nivel(linhas[j]) <= nivel(linhas[ini]):
            fim = j
            break
    return '\n'.join(linhas[ini:fim]).rstrip() + '\n'


def falas_spec(txt):
    try:
        d = json.loads(txt)
    except Exception:
        return None
    return [l.get('text', '').strip() for l in d.get('lines', []) if isinstance(l, dict)]


def historico_spec(rel):
    """Versões da fala de uma spec rastreada no git: commits + diffs só do texto narrado."""
    log = git('log', '--follow', '--name-only', '--format=@@%h|%ad|%s', '--date=format:%Y-%m-%d %H:%M', '--', rel)
    commits, cur = [], None
    for l in log.splitlines():
        if l.startswith('@@'):
            h, d, s = l[2:].split('|', 2)
            cur = {'hash': h, 'data': d, 'assunto': s, 'arquivo': None}
            commits.append(cur)
        elif l.strip() and cur and not cur['arquivo']:
            cur['arquivo'] = l.strip()
    commits.reverse()
    versoes = []
    for c in commits:
        f = falas_spec(git('show', f"{c['hash']}:{c['arquivo']}")) if c['arquivo'] else None
        if f:
            versoes.append((c, f))
    return commits, versoes


def falas_timelines(trabalho):
    """Falas por versão (timeline.json de cada versão do trabalho local), em ordem de data."""
    out = []
    for rel in glob.glob(f'{trabalho}/**/timeline.json', root_dir=ROOT, recursive=True):
        rel = rel.replace('\\', '/')
        try:
            d = json.loads((ROOT / rel).read_text(encoding='utf-8'))
            f = [l.get('text', '').strip() for l in d.get('lines', [])]
        except Exception:
            continue
        out.append(((ROOT / rel).stat().st_mtime, rel, f))
    return sorted(out)


def diffs_falas(versoes):
    """versoes: [(rotulo, [falas])] -> markdown com o diff entre versões consecutivas."""
    out = []
    for (r0, a), (r1, b) in zip(versoes, versoes[1:]):
        if a == b:
            continue
        d = list(difflib.unified_diff(a, b, lineterm='', n=0))[2:]
        if d:
            out.append(f'### {r0} → {r1}\n\n```diff\n' + '\n'.join(d) + '\n```\n')
    return out


def usage_voz(bloco):
    p = ROOT / 'runs' / '_elevenlabs' / 'usage.log'
    if not p.exists() or not bloco:
        return []
    rx = re.compile(r'(?<![a-z0-9])' + re.escape(bloco.lower()) + r'(?![a-z0-9])')
    out = []
    for l in p.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            d = json.loads(l)
        except Exception:
            continue
        if d.get('op') == 'tts' and rx.search(str(d.get('out', '')).lower().replace('\\', '/')):
            out.append({'em': d.get('at'), 'modelo': d.get('model'), 'caracteres': d.get('chars'),
                        'saida': os.path.basename(str(d.get('out', '')).replace('\\', '/'))})
    return out


# ---------- linha do tempo ----------
def sessoes(ts, gap_min, extra_min):
    ts = sorted(set(ts))
    if not ts:
        return 0, 0.0
    grupos, cur = [], [ts[0]]
    for t in ts[1:]:
        if (t - cur[-1]) / 60 > gap_min:
            grupos.append(cur)
            cur = [t]
        else:
            cur.append(t)
    grupos.append(cur)
    horas = sum((g[-1] - g[0]) / 60 + extra_min for g in grupos) / 60
    return len(grupos), round(horas, 1)


def commits_de(paths, termos):
    vistos, out = {}, []
    if paths:
        out.append(git('log', '--format=%h|%ct|%ad|%s', '--date=format:%Y-%m-%d %H:%M', '--', *paths))
    for t in termos:
        out.append(git('log', '-i', '--fixed-strings', '--grep', t, '--format=%h|%ct|%ad|%s', '--date=format:%Y-%m-%d %H:%M'))
    for blob in out:
        for l in blob.splitlines():
            if l.count('|') >= 3:
                h, ct, d, s = l.split('|', 3)
                vistos[h] = (int(ct), d, s)
    return sorted((v[0], h, v[1], v[2]) for h, v in vistos.items())


# ---------- coleta por vídeo ----------
def coletar(v, grupo, cfg):
    ctx = {k: v[k] for k in ('bloco', 'trabalho', 'video_id', 'dir', 'dir2') if k in v}
    ctx.update({k: grupo[k] for k in ('dir', 'dir2') if k in grupo and k not in ctx})
    pasta = OUT / v['pasta']
    if pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir(parents=True)
    arquivos = {c: [] for c in CATS}
    avisos = []
    lim = cfg['limites']['copiar_kb'] * 1024

    def pasta_comp(rel):
        return OUT / '_compartilhado' / v['grupo'] / rel.replace('/', '__')

    def registrar(cat, rel, compartilhado=False):
        d = info(rel)
        ext = Path(rel).suffix.lower()
        d['compartilhado'] = compartilhado
        so_hash_img = ext in {'.jpg', '.jpeg', '.png'} and cat not in {'renders', 'capas'}
        if ext in COPY_EXT and d['tamanho'] <= lim and not so_hash_img:
            if compartilhado:
                dest = pasta_comp(rel)
            else:
                nome = re.sub(r'^runs/([^/]+/)?', '', rel).replace('/', '__')
                dest = pasta / 'arquivos' / cat / nome
            dest.parent.mkdir(parents=True, exist_ok=True)
            if ext in {'.md', '.json', '.html', '.txt', '.srt', '.py', '.sh', '.csv'}:
                txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace')
                wr(dest, txt)
                d['redigido'] = red(txt) != txt
            else:
                shutil.copyfile(ROOT / rel, dest)
            d['copia'] = dest.relative_to(OUT).as_posix()
        else:
            d['copia'] = None
            d['motivo_sem_copia'] = 'imagem de material: só hash (origem e licença em créditos)' if so_hash_img else 'mídia/arquivo grande: só hash e tamanho' if ext not in COPY_EXT or ext in {'.mp4', '.mp3', '.wav'} else f'maior que {cfg["limites"]["copiar_kb"]} KB: só hash'
        arquivos[cat].append(d)

    for cat in CATS:
        g = grupo.get(cat, {})
        for rel in expandir(g.get('proprio', []), ctx):
            registrar(cat, rel)
        for rel in expandir(g.get('compartilhado', []), ctx):
            registrar(cat, rel, True)
    for cat, pads in v.get('extras', {}).items():
        for rel in expandir(pads, ctx):
            registrar(cat, rel)

    # ----- trechos gerados -----
    spec = None
    sp = grupo.get('spec')
    if sp and (ROOT / sp.format(**ctx)).exists():
        spec = sp.format(**ctx)

    # roteiro atual + histórico
    corpo = [f'# Roteiro e reescritas: {v["titulo"]}\n']
    hist_commits = []
    if spec:
        atual = falas_spec((ROOT / spec).read_text(encoding='utf-8'))
        if atual:
            corpo.append(f'## Falas na versão atual ({spec})\n')
            corpo += [f'{i}. {t}' for i, t in enumerate(atual, 1)]
            corpo.append('')
        hist_commits, versoes = historico_spec(spec)
        if hist_commits:
            corpo.append('## Histórico no git (`git log --follow`)\n')
            corpo += [f"- `{c['hash']}` {c['data']}: {c['assunto']}" for c in hist_commits]
            corpo.append('')
        d = diffs_falas([(f"{c['hash']} ({c['data']})", f) for c, f in versoes])
        if d:
            corpo.append('## Diferenças entre versões da fala (diff só do texto narrado)\n')
            corpo += d
        elif len(versoes) == 1:
            corpo.append('_Uma única versão registrada no git para a fala._\n')
    if v.get('trabalho'):
        tl = falas_timelines(v['trabalho'])
        if tl:
            corpo.append('## Falas por versão do trabalho local (timeline.json, por data do arquivo)\n')
            vs = [(dt.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M') + ' ' + Path(r).parent.parent.name + '/' + Path(r).parent.name, f) for t, r, f in tl]
            d = diffs_falas(vs)
            if d:
                corpo += d
            else:
                corpo.append('_As versões do trabalho local têm a mesma fala._\n')
    if len(corpo) > 1:
        wr(pasta / 'roteiro-historico.md', '\n'.join(corpo))

    # checagem de fatos: entrada do bloco no fact-check.json e seção dos .md
    fc = []
    for fj in grupo.get('fatos_json', []):
        fj = fj.format(**ctx)
        if (ROOT / fj).exists() and v.get('bloco'):
            try:
                d = json.loads((ROOT / fj).read_text(encoding='utf-8'))
                d = d.get('blocks', d)
                if v['bloco'] in d:
                    fc.append(f'## {fj} (entrada "{v["bloco"]}")\n\n```json\n{json.dumps(d[v["bloco"]], ensure_ascii=False, indent=1)}\n```\n')
            except Exception as e:
                avisos.append(f'{fj}: {e}')
    for fm in v.get('fatos_md', grupo.get('fatos_md_padrao', [])):
        rel = fm['arquivo'].format(**ctx)
        sec = secao_md(rel, titulo_re=fm.get('titulo'))
        if sec:
            fc.append(f'## Trecho de {rel}\n\n{sec}')
        else:
            avisos.append(f'sem seção em {rel} para "{fm.get("titulo")}"')
    if fc:
        wr(pasta / 'checagem-fatos.md', f'# Checagem de fatos: {v["titulo"]}\n\n' + '\n'.join(fc))

    # pacote de publicação (créditos, fontes, comentário fixado, decisões do dono do canal)
    decisoes = []
    pub = v.get('publicacao', grupo.get('publicacao'))
    if pub:
        rel = pub['arquivo'].format(**ctx)
        mk = pub['marcador'].format(**ctx) if 'marcador' in pub else None
        tre = pub['titulo_re'].replace('{bloco}', re.escape(v.get('bloco', ''))) if 'titulo_re' in pub else None
        sec = secao_md(rel, marcador=mk, titulo_re=tre)
        if sec:
            wr(pasta / 'pacote-publicacao.md', f'# Pacote de publicação: {v["titulo"]}\n\nTrecho de `{rel}`.\n\n{sec}')
            decisoes = [re.sub(r'\s+', ' ', l).strip() for l in sec.splitlines() if re.search(r'owner|dono|aprovad|approved', l, re.I) and not l.startswith('```')]
        else:
            avisos.append(f'sem seção de publicação em {rel} ({mk or tre})')

    # material: licenças do acervo usadas pelo spec
    if spec:
        try:
            d = json.loads((ROOT / spec).read_text(encoding='utf-8'))
            usados = sorted({b.get('clip') for l in d.get('lines', []) for b in l.get('beats', []) if isinstance(b, dict) and b.get('clip')})
            man = json.loads((ROOT / 'brand/footage/manifest.json').read_text(encoding='utf-8'))
            linhas = [f'# Licenças do acervo usadas no spec ({spec})\n', '| clipe | fonte | licença | autor | página |', '|---|---|---|---|---|']
            achou = 0
            for c in usados:
                m = man.get(c)
                if m:
                    achou += 1
                    linhas.append(f"| {c} | {m.get('src','')} | {m.get('license','')} | {m.get('author','')} | {m.get('page','')} |")
                else:
                    linhas.append(f'| {c} | (fora do acervo de vídeo: foto própria do pacote, ver créditos) | | | |')
            if usados:
                wr(pasta / 'material-licencas.md', '\n'.join(linhas) + '\n')
        except Exception as e:
            avisos.append(f'material: {e}')

    # voz
    voz = {}
    if spec:
        try:
            voz['spec'] = json.loads((ROOT / spec).read_text(encoding='utf-8')).get('voice')
        except Exception:
            pass
    voz['geracoes'] = [] if grupo.get('voz_ref') else usage_voz(v.get('bloco'))
    vl = [f'# Voz: {v["titulo"]}\n', grupo.get('voz_nota', '') + '\n']
    if voz.get('spec'):
        s = voz['spec']
        vl.append(f"Configuração no spec: motor `{s.get('engine')}`, voz `{s.get('voice_id')}`, modelo `{s.get('model')}`.\n")
    if voz['geracoes']:
        vl.append(f"Gerações de áudio registradas em `runs/_elevenlabs/usage.log` para este bloco: **{len(voz['geracoes'])}** (regravações incluídas).\n")
        vl += ['| quando | modelo | caracteres | arquivo |', '|---|---|---|---|']
        vl += [f"| {g['em']} | {g['modelo']} | {g['caracteres']} | {g['saida']} |" for g in voz['geracoes']]
    wr(pasta / 'voz.md', '\n'.join(vl) + '\n')

    # linha do tempo
    paths = [spec] if spec else []
    paths += [a['origem'] for c in ('roteiro', 'direcao', 'capas') for a in arquivos[c] if not a['compartilhado']]
    paths = sorted({p for p in paths if git('ls-files', '--', p).strip()})
    cms = commits_de(paths, v.get('termos', []))
    ts = [c[0] for c in cms]
    marcos = []
    for c in ('direcao', 'renders', 'capas', 'roteiro'):
        for a in arquivos[c]:
            if not a['compartilhado'] and not git('ls-files', '--', a['origem']).strip():
                t = (ROOT / a['origem']).stat().st_mtime
                ts.append(int(t))
                if c == 'renders' and a['origem'].lower().endswith('.mp4'):
                    marcos.append((int(t), f"render `{a['origem']}`"))
    ts += [int(g['em'] and dt.datetime.fromisoformat(g['em']).timestamp()) for g in voz['geracoes'] if g.get('em')]
    n_sess, horas = sessoes(ts, cfg['limites']['sessao_gap_min'], cfg['limites']['sessao_extra_min'])
    versoes_render = [a for a in arquivos['renders'] if a['origem'].lower().endswith('.mp4') and not a['compartilhado']]
    iter_total = len(cms) + len(versoes_render) + len(voz['geracoes'])
    stat = {'primeiro': min(ts) if ts else None, 'ultimo': max(ts) if ts else None, 'sessoes': n_sess,
            'horas_estimadas': horas, 'commits': len(cms), 'renders': len(versoes_render),
            'geracoes_voz': len(voz['geracoes']), 'iteracoes': iter_total}

    fmt = lambda t: dt.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M')
    L = [f'# {v["titulo"]}\n']
    L.append(f'- **Canal:** {v["canal_nome"]} ({v["plataforma"]}, {v["tipo"]})')
    L.append(f'- **Data:** {v["data"]}  ·  **Situação:** {v["status"]}')
    vid = v.get('video_id') or (v['url'].rsplit('/', 1)[-1] + ' (ID do post, no endereço abaixo)' if v.get('url') else None)
    L.append(f'- **ID do vídeo:** {vid or "não consta nos registros do repositório"}')
    if v.get('url'):
        L.append(f'- **Endereço público do post:** {v["url"]}')
    if v.get('nota'):
        L.append(f'- **Nota:** {v["nota"]}')
    L.append(f'- **Pasta de prova:** `runs/_provas/{v["pasta"]}/`  ·  índice completo: [INDICE.md](INDICE.md)\n')
    if v.get('ver_tambem'):
        L.append(f'> Mesmo conteúdo do vídeo do YouTube: ver [{v["ver_tambem"]}](../{v["ver_tambem"]}/README.md) (roteiro, checagem de fatos e direção ficam lá).\n')
    L.append('## Quem fez o quê\n')
    L.append('- **Dono do canal (humano): decide e revisa.** ' + grupo.get('papel_dono', ''))
    if decisoes:
        L.append('  - Decisões dele registradas no pacote de publicação:')
        L += [f'    - {d}' for d in decisoes[:6]]
    L.append('- **Ferramentas (executam sob direção dele):** ' + grupo['ferramentas'] + '\n')
    L.append('## Linha do tempo (estimada pelo git e pelas datas dos arquivos)\n')
    if ts:
        L.append(f"- Primeiro registro: {fmt(min(ts))}  ·  último: {fmt(max(ts))}")
    L.append(f'- Sessões de trabalho: {n_sess}  ·  **horas estimadas: {horas} h** (sessões = registros com menos de {cfg["limites"]["sessao_gap_min"]} min entre si, +{cfg["limites"]["sessao_extra_min"]} min por sessão; é piso, não inclui o tempo de revisão do dono do canal fora do repositório)')
    L.append(f'- **Iterações: {iter_total}** = {len(cms)} commits ligados ao vídeo + {len(versoes_render)} versões renderizadas + {len(voz["geracoes"])} gerações de voz registradas\n')
    if cms:
        L.append('### Commits ligados ao vídeo\n')
        L += [f'- `{h}` {d}: {s}' for _, h, d, s in cms[:40]]
        if len(cms) > 40:
            L.append(f'- … mais {len(cms) - 40} no `git log`')
        L.append('')
    if marcos:
        L.append('### Renders (data do arquivo)\n')
        L += [f'- {fmt(t)}: {n}' for t, n in sorted(marcos)[:40]]
        L.append('')
    L.append('## O que há nesta pasta\n')
    for nome, desc in [('roteiro-historico.md', 'falas atuais, commits e diffs entre versões'),
                       ('checagem-fatos.md', 'entrada do fact-check deste bloco + seção do relatório'),
                       ('material-licencas.md', 'licença, autor e página de cada clipe do acervo usado'),
                       ('voz.md', 'motor, voz e gerações/regravações'),
                       ('pacote-publicacao.md', 'título, descrição, fontes, créditos, comentário fixado')]:
        if (pasta / nome).exists():
            L.append(f'- [{nome}]({nome}): {desc}')
    L.append('- `arquivos/`: cópias (com redação) de specs, direção, créditos, contact sheets e QA; MP4 só por hash no INDICE.md')
    if avisos:
        L.append('\n## Lacunas desta coleta\n')
        L += [f'- {a}' for a in avisos]
    wr(pasta / 'README.md', '\n'.join(L) + '\n')

    # INDICE.md
    I = [f'# Índice de evidências: {v["titulo"]}\n',
         'Hash = sha256 do arquivo ORIGINAL (16 primeiros caracteres; completo em `evidencias.json`). "redigido" = a cópia tem e-mail/ID/caminho de usuário omitidos. Itens "compartilhado" valem para o lote inteiro e ficam em `_compartilhado/`.\n']
    for cat in CATS:
        itens = arquivos[cat]
        I.append(f'## {CAT_TITULO[cat]}\n')
        if not itens:
            I.append('_(nada neste item)_\n')
            continue
        I += ['| arquivo | tamanho | modificado | sha256 | cópia |', '|---|---|---|---|---|']
        for a in itens:
            cp = ''
            if a['copia']:
                rotulo = 'compartilhado' if a['compartilhado'] else 'cópia'
                cp = f"[{rotulo}]({os.path.relpath(OUT / a['copia'], pasta).replace(chr(92), '/')})"
            extra = ' (redigido)' if a.get('redigido') else ''
            dur = f" · {a['duracao_s']} s" if a.get('duracao_s') else ''
            I.append(f"| `{a['origem']}`{dur} | {a['tamanho']:,} | {a['modificado']} | `{a['sha256'][:16]}` | {cp or a.get('motivo_sem_copia', '')}{extra} |".replace(',', '.'))
        I.append('')
    wr(pasta / 'INDICE.md', '\n'.join(I))
    wr(pasta / 'evidencias.json', json.dumps({'video': {k: v.get(k) for k in ('pasta', 'canal', 'tipo', 'data', 'titulo', 'video_id', 'status')},
                                              'estatisticas': stat, 'arquivos': arquivos, 'avisos': avisos}, ensure_ascii=False, indent=1))
    n_arq = sum(len(x) for x in arquivos.values())
    return {'pasta': v['pasta'], 'titulo': v['titulo'], 'canal': v['canal_nome'], 'tipo': v['tipo'], 'data': v['data'],
            'video_id': v.get('video_id'), 'status': v['status'], 'horas': horas, 'iteracoes': iter_total,
            'arquivos': n_arq, 'avisos': len(avisos)}


# ---------- índice geral ----------
def indice_geral(resumo, cfg):
    por_canal = {}
    for r in sorted(resumo, key=lambda r: (r['canal'], r['data'], r['pasta'])):
        por_canal.setdefault(r['canal'], []).append(r)
    L = ['<!-- INDICE:INICIO (gerado por collect.py; não edite à mão) -->',
         f'Gerado em {dt.datetime.now().strftime("%Y-%m-%d %H:%M")}. **{len(resumo)} vídeos cobertos.**\n']
    for canal, rs in por_canal.items():
        L += [f'### {canal} ({len(rs)})\n', '| pasta | tipo | data | ID do vídeo | situação | h estimadas | iterações | arquivos |', '|---|---|---|---|---|---|---|---|']
        for r in rs:
            L.append(f"| [{r['pasta']}]({r['pasta']}/README.md) | {r['tipo']} | {r['data']} | {r['video_id'] or '—'} | {r['status']} | {r['horas']} | {r['iteracoes']} | {r['arquivos']} |")
        L.append('')
    L.append(f"Total estimado: **{round(sum(r['horas'] for r in resumo), 1)} h** em {sum(r['iteracoes'] for r in resumo)} iterações (soma por vídeo; trabalho compartilhado entre vídeos conta em cada um, então o total é um teto).")
    pend = cfg.get('pendentes', [])
    if pend:
        L += ['', '### Pendentes (sem agendamento ainda)\n'] + [f'- {p}' for p in pend]
    L.append('<!-- INDICE:FIM -->')
    modelo = MODELO.read_text(encoding='utf-8') if MODELO.exists() else '{{INDICE}}\n'
    wr(OUT / 'README.md', modelo.replace('{{INDICE}}', '\n'.join(L)))


def descobrir(cfg):
    conhecidos = {v.get('video_id') for v in cfg['videos'] if v.get('video_id')}
    achados = {}
    rx = re.compile(r'(?:youtu\.be/|youtube\.com/shorts/|AGENDADO[^|\n]*?,\s*|descobrir:)([A-Za-z0-9_-]{11})\b')
    for pat in ('runs/**/upload*.md', 'runs/**/package.md'):
        for rel in glob.glob(pat, root_dir=ROOT, recursive=True):
            rel = rel.replace('\\', '/')
            if 'raw-' in rel:
                continue
            for linha in (ROOT / rel).read_text(encoding='utf-8', errors='replace').splitlines():
                if re.search(r'Trend source|reference only|referência', linha, re.I):
                    continue  # vídeos de terceiros citados como pesquisa
                for m in rx.finditer(linha):
                    achados.setdefault(m.group(1), set()).add(rel)
    meta = ROOT / 'dashboard' / 'data' / 'videos-meta.json'
    pubs = json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
    for i, rels in sorted(achados.items()):
        if i not in conhecidos:
            t = pubs.get(i, {}).get('title', '?')
            print(f'FALTA no manifesto: {i}  [{t}]  citado em {", ".join(sorted(rels))}')
    for i, m in pubs.items():
        if i not in conhecidos and i not in achados:
            print(f'FALTA no manifesto (só no dashboard): {i}  [{m.get("title")}] {m.get("privacy")}')
    print('Manifesto: dossier/videos.json. Depois: python collect.py <trecho-da-pasta>')


def prioridade_baixa():
    """O PC também é usado para jogar: roda com prioridade ociosa no Windows."""
    if os.name == 'nt':
        try:
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)  # IDLE_PRIORITY_CLASS
        except Exception:
            pass


def main():
    prioridade_baixa()
    ap = argparse.ArgumentParser()
    ap.add_argument('filtro', nargs='*')
    ap.add_argument('--descobrir', action='store_true')
    ap.add_argument('--so-indice', action='store_true')
    a = ap.parse_args()
    cfg = json.loads(CFG.read_text(encoding='utf-8'))
    if a.descobrir:
        return descobrir(cfg)
    OUT.mkdir(parents=True, exist_ok=True)
    if HASH_CACHE.exists():
        _cache.update(json.loads(HASH_CACHE.read_text(encoding='utf-8')))
    resumos = {}
    prev = OUT / '_resumo.json'
    if prev.exists():
        resumos = {r['pasta']: r for r in json.loads(prev.read_text(encoding='utf-8'))}
    for v in cfg['videos']:
        v['grupo_cfg'] = cfg['grupos'][v['grupo']]
        g = cfg['grupos'][v['grupo']]
        v.setdefault('canal_nome', g['canal_nome'])
        v.setdefault('plataforma', g['plataforma'])
        v.setdefault('tipo', g['tipo'])
        v['pasta'] = v.get('pasta') or f"{v['data']}_{g['canal']}_{v['slug']}"
        v.setdefault('titulo', v['slug'])
        v.setdefault('status', 'publicado')
        if a.so_indice or (a.filtro and not any(f in v['pasta'] for f in a.filtro)):
            continue
        r = coletar(v, g, cfg)
        resumos[v['pasta']] = r
        print(f"{r['pasta']}: {r['arquivos']} arquivos, ~{r['horas']} h, {r['iteracoes']} iterações, {r['avisos']} avisos")
    atuais = {v['pasta'] for v in cfg['videos']}
    lista = [r for p, r in resumos.items() if p in atuais]
    wr(prev, json.dumps(lista, ensure_ascii=False, indent=1))
    indice_geral(lista, cfg)
    HASH_CACHE.write_text(json.dumps(_cache, indent=0), encoding='utf-8')
    print(f'{len(lista)} vídeos no índice.')


if __name__ == '__main__':
    main()
