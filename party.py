#!/usr/bin/env python3
"""Party tags: which party a headline points at, when the party is known.
A story gets a tag only from (1) party stated in the headline itself, or
(2) a named official from the public roster in officials.json (Congress,
governors, recent presidents and vice presidents). An official's tag is
their registered or caucus party, not a finding about them. No tag when
nothing matches; "other" is only for stated minor-party or nonpartisan."""
import json, re, os

_data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'officials.json')))
FULL = {}
LAST = {}
for o in _data:
    FULL.setdefault(o['name'], o['party'])
    LAST.setdefault(o['last'], set()).add((o['office'], o['party']))

OFFGRP = {'sen': {'sen'}, 'rep': {'rep'}, 'gov': {'gov'}, 'prez': {'prez', 'vp', 'cab'}, 'vp': {'prez', 'vp', 'cab'}, 'cab': {'prez', 'vp', 'cab'}}

def _alt(words):
    return '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))

FULL_RE = re.compile(r'\b(?:' + _alt(FULL) + r")(?:'s)?\b")
OFF_RE = re.compile(r"\b(Senators?|Sen\.|Representatives?|Reps?\.|Rep\.|Congressman|Congresswoman|Congressmember|Gov\.?|Governor|Lt\. Gov\.?|President|Vice President|Attorney General|Mayor)\s+([A-Z][\w'.-]+(?:\s+(?:de |van |von |der )?[A-Z][\w'.-]+){0,2})(?:'s)?\b")
OFFMAP = [('senat', 'sen'), ('sen.', 'sen'), ('rep.', 'rep'), ('represent', 'rep'), ('congress', 'rep'),
          ('gov', 'gov'), ('president', 'prez'), ('attorney general', 'cab'), ('mayor', 'full')]
# 'full' = mayors are not on the roster, so accept only an exact full-name match, never a bare last name
# Headline terms that always point at one official no matter the office word used
BARE = {'Trump': 'R', 'Biden': 'D', 'Obama': 'D', 'Newsom': 'D', 'DeSantis': 'R', 'Pritzker': 'D',
        'Hochul': 'D', 'Abbott': 'R', 'Vance': 'R', 'Pence': 'R', 'Schumer': 'D', 'McConnell': 'R',
        'Pelosi': 'D', 'Schiff': 'D', 'Hawley': 'R', 'Rubio': 'R', 'Kemp': 'R',
        'Walz': 'D', 'Shapiro': 'D', 'DeWine': 'R', 'Kotek': 'D', 'Jeffries': 'D'}
# bare last names stay OFF this list when they ride inside a place name (Cruz -> Santa Cruz)
BARE_RE = re.compile(r'\b(?:' + _alt(BARE) + r")(?:'s)?\b")

PAREN = re.compile(r'\(([RDI])[-–/][A-Z]')
PAREN_O = re.compile(r'\((?:L|G|LIB|GRN)[-–/][A-Z]')
ADJ = re.compile(r"\b(Republican|Democratic|Democrat|GOP|Independent|Libertarian|Green Party|nonpartisan|Nonpartisan)\s+"
                 r"(?:U\.S\. |state |former |ex-|city |county |sitting )?"
                 r"(?:senator|representative|congressman|congresswoman|congressmember|governor|mayor|lawmaker|legislator|"
                 r"assemblyman|assemblywoman|councilman|councilwoman|commissioner|sheriff|treasurer|auditor|prosecutor|"
                 r"attorney general|secretary of state|state treasurer|state auditor|state senator|state representative|"
                 r"state rep\.?|official|candidate|nominee|legislative candidate)\b")
ADJMAP = {'republican': 'R', 'gop': 'R', 'democratic': 'D', 'democrat': 'D', 'independent': 'I'}

def parties(title):
    found = set()
    for m in PAREN.finditer(title): found.add(m.group(1))
    if PAREN_O.search(title): found.add('O')
    for m in ADJ.finditer(title):
        found.add(ADJMAP.get(m.group(1).lower(), 'O'))
    for m in BARE_RE.finditer(title):
        found.add(BARE[m.group(0).removesuffix("'s")])
    for m in OFF_RE.finditer(title):
        off = m.group(1).lower().rstrip('s') if m.group(1).lower() not in ('sen.', 'rep.', 'reps.') else m.group(1).lower()
        grp = None
        for k, g in OFFMAP:
            if off.startswith(k) or m.group(1).lower().startswith(k): grp = g; break
        if not grp: continue
        words = m.group(2).split()
        # try the captured phrase as a full name (3, then 2 words), then the trailing word as a last name
        hit = None
        for cand in (' '.join(words), ' '.join(words[-2:])):
            if cand in FULL: hit = FULL[cand]; break
        if hit: found.add(hit)
        elif grp != 'full':
            last = re.sub(r"[^\w'.-]", '', words[-1])
            cands = {pty for o, pty in LAST.get(last, ()) if o in OFFGRP.get(grp, {grp})}
            if len(cands) == 1: found.add(next(iter(cands)))
    return sorted(found)

if __name__ == '__main__':
    import glob, collections
    c = collections.Counter(); ex = collections.defaultdict(list); n = 0
    for f in sorted(glob.glob('archive/*.json')):
        for i in json.load(open(f)):
            n += 1
            p = parties(i['title'])
            c[','.join(p) or '-'] += 1
            if p and len(ex[','.join(p)]) < 8: ex[','.join(p)].append(i['title'][:110])
    print(n, dict(c))
    for k, v in sorted(ex.items()):
        print('==', k)
        for t in v: print('  ', t)
