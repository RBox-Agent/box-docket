#!/usr/bin/env python3
"""Refresh officials.json: name -> party roster for party tags.
Sources:
  - current US Congress: github.com/unitedstates/congress-legislators (CC0)
  - current US governors: Wikipedia "List of current United States governors" (CC BY-SA),
    which sources each row to the National Governors Association
  - a short hand list of recent presidents and vice presidents
Run by hand when the roster should move; builds only read officials.json."""
import json, re, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (box-docket roster refresh)'}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()

PMAP = {'Democrat': 'D', 'Democratic': 'D', 'Republican': 'R', 'Independent': 'I'}
people = []  # dicts: name (display), last, office (sen/rep/gov/prez/vp), party

legs = json.loads(get('https://unitedstates.github.io/congress-legislators/legislators-current.json'))
for p in legs:
    term = sorted(p['terms'], key=lambda t: t['start'])[-1]
    party = PMAP.get(term.get('party'), 'O')
    n = p['name']
    names = set()
    if n.get('official_full'): names.add(n['official_full'])
    if n.get('first') and n.get('last'): names.add((n['first'] + ' ' + n['last']))
    if n.get('nickname') and n.get('last'): names.add((n['nickname'] + ' ' + n['last']))
    for name in names:
        people.append(dict(name=name, last=n['last'], office=term['type'], party=party))

wt = get('https://en.wikipedia.org/w/index.php?title=List_of_current_United_States_governors&action=raw').decode('utf-8', 'replace')
blocks = wt.split('{{sortname|')
for b in blocks[1:]:
    m = re.match(r"([^|}]+)\|([^|}]+)(?:\|([^}]+))?\}\}", b)
    if not m: continue
    first, last, disp = m.group(1).strip(), m.group(2).strip(), (m.group(3) or '').strip()
    name = disp or (first + ' ' + last)
    seg = b[:600]
    pm = re.search(r'\[\[[^\]|]*(?:Republican|Democratic|Independent)[^\]|]*\|(Republican|Democratic|Independent)\]\]', seg)
    if not pm:
        pm = re.search(r'(Republican|Democratic|Independent)', seg)
    if not pm: continue
    people.append(dict(name=name, last=last.split()[-1], office='gov', party=PMAP[pm.group(1)]))

for name, last, office, party in [
    ('Donald Trump', 'Trump', 'prez', 'R'), ('JD Vance', 'Vance', 'vp', 'R'), ('J. D. Vance', 'Vance', 'vp', 'R'),
    ('Joe Biden', 'Biden', 'prez', 'D'), ('Kamala Harris', 'Harris', 'vp', 'D'),
    ('Barack Obama', 'Obama', 'prez', 'D'), ('Mike Pence', 'Pence', 'vp', 'R'),
    ('George W. Bush', 'Bush', 'prez', 'R'), ('Dick Cheney', 'Cheney', 'vp', 'R'),
    ('Bill Clinton', 'Clinton', 'prez', 'D'), ('Hillary Clinton', 'Clinton', 'prez', 'D'),
    ('Marco Rubio', 'Rubio', 'cab', 'R'),
]:
    people.append(dict(name=name, last=last, office=office, party=party))

# de-dupe on (name, office)
seen = set(); out = []
for p in people:
    k = (p['name'], p['office'])
    if k in seen: continue
    seen.add(k); out.append(p)
out.sort(key=lambda p: (p['last'], p['name']))
json.dump(out, open('officials.json', 'w'), ensure_ascii=False, indent=0)
from collections import Counter
print(len(out), Counter(p['party'] for p in out), Counter(p['office'] for p in out))
