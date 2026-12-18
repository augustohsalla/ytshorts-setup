"""List public videos that still lack the channel's own (pinned) comment.

Read-only: YouTube Data API (YT_API_KEY from .env, never printed) + upload records.
For each public video published in the last N days without a comment by its own
channel, prints the upload-record lines that mention its video ID, so the agent
takes the approved comment text from the record that owns that ID (never from a
hardcoded ID). A video whose ID appears in no record is flagged NO_RECORD: do not
post, report it (likely re-uploaded without updating the record).

Usage: python missing.py [--days 10] [--json]
"""
import argparse, datetime, glob, json, os, re, sys, urllib.parse, urllib.request

ROOT = os.path.abspath(os.environ.get("YTS_WORKSPACE") or os.getcwd())   # workspace root
# slug -> channel ID: the same file the metrics dashboard uses (dashboard/channels.json)
with open(os.path.join(ROOT, 'dashboard', 'channels.json'), encoding='utf-8') as _f:
    CHANNELS = {k: v for k, v in json.load(_f).items() if not k.startswith('_')}
RECORD_GLOBS = ['runs/**/upload*.md', 'runs/**/package.md']
SKIP_FILE = os.path.join(ROOT, 'dashboard', 'skip-comments.txt')   # optional: '<video id> <reason>' per line


def skipped():
    if not os.path.exists(SKIP_FILE):
        return {}
    out = {}
    for line in open(SKIP_FILE, encoding='utf-8'):
        if line.strip() and not line.startswith('#'):
            vid, _, why = line.strip().partition(' ')
            out[vid] = why.strip()
    return out


def api_key():
    with open(os.path.join(ROOT, '.env'), encoding='utf-8') as f:
        for line in f:
            if line.startswith('YT_API_KEY='):
                return line.split('=', 1)[1].strip().strip('"')
    sys.exit('YT_API_KEY missing in .env')


def call(key, ep, **p):
    p['key'] = key
    url = 'https://www.googleapis.com/youtube/v3/' + ep + '?' + urllib.parse.urlencode(p)
    try:
        return json.load(urllib.request.urlopen(url, timeout=30))
    except urllib.error.HTTPError as e:
        return {'error': e.code}


def record_hits(vid):
    hits = []
    for pat in RECORD_GLOBS:
        for path in glob.glob(os.path.join(ROOT, pat), recursive=True):
            with open(path, encoding='utf-8', errors='replace') as f:
                heading = ''
                for n, line in enumerate(f, 1):
                    if line.startswith('#'):
                        heading = line.strip()
                    if vid in line:
                        hits.append({'file': os.path.relpath(path, ROOT).replace('\\', '/'),
                                     'line': n, 'section': heading, 'text': line.strip()[:200]})
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=10)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    key = api_key()
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)).strftime('%Y-%m-%dT%H:%M:%SZ')
    skip = skipped()
    out = []
    for slug, cid in CHANNELS.items():
        r = call(key, 'playlistItems', part='contentDetails,snippet', playlistId='UU' + cid[2:], maxResults=50)
        if 'error' in r:  # 404 = channel has no public video yet
            continue
        for it in r.get('items', []):
            vid = it['contentDetails']['videoId']
            pub = it['contentDetails'].get('videoPublishedAt', '')
            if not pub or pub < since:
                continue
            if vid in skip:
                print('SKIP %s %s (%s)' % (slug, vid, skip[vid]))
                continue
            ct = call(key, 'commentThreads', part='snippet', videoId=vid, maxResults=100)
            if 'error' in ct:
                status = 'COMMENTS_ERROR'
            else:
                own = any(c['snippet']['topLevelComment']['snippet'].get('authorChannelId', {}).get('value') == cid
                          for c in ct.get('items', []))
                if own:
                    continue
                status = 'MISSING'
            hits = record_hits(vid)
            out.append({'channel': slug, 'id': vid, 'published': pub, 'title': it['snippet']['title'],
                        'status': status if hits else status + ' NO_RECORD', 'records': hits})
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    if not out:
        print('OK: every public video of the last %d days has a channel comment.' % a.days)
    for v in out:
        print('%s %s %s %s | %s' % (v['status'], v['channel'], v['id'], v['published'][:16], v['title']))
        for h in v['records'][:6]:
            print('   %s:%d [%s] %s' % (h['file'], h['line'], h['section'], h['text']))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
