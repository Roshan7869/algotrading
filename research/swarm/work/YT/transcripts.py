import json, os, time
from youtube_transcript_api import YouTubeTranscriptApi
meta = json.load(open('video_meta.json'))
api = YouTubeTranscriptApi()
os.makedirs('transcripts', exist_ok=True)
for r in meta:
    p = f"transcripts/{r['id']}.txt"
    try:
        t = api.fetch(r['id'], languages=['en'])
        txt = ' '.join(s.text for s in t)
        txt = ' '.join(txt.split())
        st = 'ok'
    except Exception as e:
        txt, st = '', type(e).__name__
    open(p, 'w').write(f"# {r['title']}\n# {r['date']} https://youtu.be/{r['id']}\n\nDESCRIPTION:\n{r['desc']}\n\nTRANSCRIPT:\n{txt}\n")
    print(r['id'], len(txt.split()), st, flush=True)
    time.sleep(1.5)
