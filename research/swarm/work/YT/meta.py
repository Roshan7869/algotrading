import json, re, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
vids = json.load(open('videos_obscura.json'))
os.makedirs('pages', exist_ok=True)

def get(url):
    r = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9',
                                             'Cookie': 'CONSENT=YES+1; SOCS=CAI'})
    return urllib.request.urlopen(r, timeout=30).read().decode('utf-8', 'ignore')

def one(v):
    vid, title = v[0], v[1]
    p = f'pages/{vid}.html'
    if not os.path.exists(p) or os.path.getsize(p) < 100000:
        open(p, 'w').write(get(f'https://www.youtube.com/watch?v={vid}'))
    h = open(p, errors='ignore').read()
    m = re.search(r'var ytInitialPlayerResponse = (\{.*?\});(?:var |</script>)', h, re.S)
    pr = json.loads(m.group(1)) if m else {}
    vd = pr.get('videoDetails', {}); mf = pr.get('microformat', {}).get('playerMicroformatRenderer', {})
    caps = pr.get('captions', {}).get('playerCaptionsTracklistRenderer', {}).get('captionTracks', [])
    desc = vd.get('shortDescription', '')
    return dict(id=vid, title=title, date=mf.get('publishDate', '')[:10], views=int(vd.get('viewCount', 0) or 0),
                sec=int(vd.get('lengthSeconds', 0) or 0), desc=desc,
                links=sorted(set(re.findall(r'https?://[^\s\)\]]+', desc))),
                captions=[dict(lang=c.get('languageCode'), kind=c.get('kind', ''), url=c['baseUrl']) for c in caps],
                page_bytes=len(h))

with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, vids))
json.dump(res, open('video_meta.json', 'w'), indent=1)
for r in res:
    print(r['id'], r['date'], r['views'], r['sec'], 'desc', len(r['desc']), 'caps', [c['lang'] + c['kind'] for c in r['captions']],
          [l for l in r['links'] if any(k in l for k in ('github', 'gist', 'drive', 'patreon', 'gumroad', 'tradingview'))][:3])
