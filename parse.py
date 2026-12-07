import xml.etree.ElementTree as ET, re, sys, html, json, glob, os
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
def strip(s):
    s=re.sub(r'<[^>]+>',' ',html.unescape(s or '')); s=html.unescape(s); return re.sub(r'\s+',' ',s).strip()
def dt(s):
    if not s: return None
    try: return parsedate_to_datetime(s).astimezone(timezone.utc)
    except Exception:
        try: return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone.utc)
        except Exception: return None
def parse(path):
    try: root=ET.parse(path).getroot()
    except Exception as e: return None
    out=[]
    for it in root.iter():
        t=it.tag.split('}')[-1]
        if t not in('item','entry'): continue
        d={}
        for c in it:
            n=c.tag.split('}')[-1]
            if n=='title': d['title']=strip(c.text)
            elif n=='link': d['link']=(c.get('href') or c.text or '').strip() if not d.get('link') or c.get('rel')=='alternate' else d['link']
            elif n in('pubDate','published','updated','date'): d.setdefault('date',c.text)
            elif n in('description','summary'): d.setdefault('desc',strip(c.text))
        if d.get('title') and d.get('link'):
            d['dt']=dt(d.get('date')); out.append(d)
    return out
if __name__=='__main__':
    for p in sorted(glob.glob('feeds/*.xml')):
        r=parse(p)
        print(os.path.basename(p), None if r is None else len(r), (r[0]['title'][:70], str(r[0]['dt'])) if r else '')
