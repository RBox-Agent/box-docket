"""Place detection and story scoring for The Box Docket. Heuristic: a headline either names the place or it doesn't."""
import re, math
STATES = {'AL':'Alabama','AK':'Alaska','AZ':'Arizona','AR':'Arkansas','CA':'California','CO':'Colorado','CT':'Connecticut','DE':'Delaware','FL':'Florida','GA':'Georgia','HI':'Hawaii','ID':'Idaho','IL':'Illinois','IN':'Indiana','IA':'Iowa','KS':'Kansas','KY':'Kentucky','LA':'Louisiana','ME':'Maine','MD':'Maryland','MA':'Massachusetts','MI':'Michigan','MN':'Minnesota','MS':'Mississippi','MO':'Missouri','MT':'Montana','NE':'Nebraska','NV':'Nevada','NH':'New Hampshire','NJ':'New Jersey','NM':'New Mexico','NY':'New York','NC':'North Carolina','ND':'North Dakota','OH':'Ohio','OK':'Oklahoma','OR':'Oregon','PA':'Pennsylvania','RI':'Rhode Island','SC':'South Carolina','SD':'South Dakota','TN':'Tennessee','TX':'Texas','UT':'Utah','VT':'Vermont','VA':'Virginia','WA':'Washington','WV':'West Virginia','WI':'Wisconsin','WY':'Wyoming','DC':'District of Columbia'}
NAME2ABBR = {v: k for k, v in STATES.items()}
_names = sorted((n for n in NAME2ABBR if n not in ('Washington',)), key=len, reverse=True)
NAME_RX = re.compile(r'\b(' + '|'.join(re.escape(n) for n in _names) + r'|Washington State|Washington, D\.?C\.?)\b')
ABBR_RX = re.compile(r',\s*(' + '|'.join(k for k in STATES if k != 'DC') + r')\b(?![a-z])')
def find_state(t):
    m = ABBR_RX.search(t)
    if m: return m.group(1)
    m = NAME_RX.search(t)
    if m:
        n = m.group(1)
        if n.startswith('Washington'): return 'DC' if 'D' in n[10:] else 'WA'
        # "West Virginia" must beat "Virginia": longer names sort first
        return NAME2ABBR[n]
    return None
STOP = set('Former Ex Incoming Suspended Fired Embattled Sheriff Police Local The New Mayor Outgoing Interim Acting Retired Longtime Veteran Top Another Three Two Four Five Six Several Ohio Man Woman State County City Court Judge Deputy Officer Chief Alleged Convicted Arrested Charged DOJ FBI Federal US U.S. Texas'.split())
PLACE_RX = [
 re.compile(r"\b((?:[A-Z][\w.'’-]+ ){0,2}[A-Z][\w.'’-]+),\s*(?:" + '|'.join(k for k in STATES if k != 'DC') + r")\b(?![a-z])"),
 re.compile(r"\bin ((?:[A-Z][\w.'’-]+ ){0,2}[A-Z][\w.'’-]+),\s*(?:[A-Z]{2}\b|" + '|'.join(re.escape(n) for n in _names) + r")"),
 re.compile(r"\b((?:[A-Z][\w.'’-]+ ){0,2}[A-Z][\w.'’-]+) (?:County)\b"),
 re.compile(r"\b(?:City|Town|Village|Borough) of ((?:[A-Z][\w.'’-]+ ){0,2}[A-Z][\w.'’-]+)"),
 re.compile(r"\b((?:[A-Z][\w.'’-]+ ){0,2}[A-Z][\w.'’-]+) (?:[Mm]ayor|[Cc]ity [Cc]ouncil|[Cc]ouncil(?:man|woman|member)|[Cc]ity [Mm]anager|[Cc]ity [Hh]all|[Pp]olice|[Ss]chool [Bb]oard|[Ss]chool [Dd]istrict|[Pp]ublic [Ss]chools|[Ss]chools|[Cc]ommissioners?|[Ss]heriff)\b"),
]
def clean_place(p, state):
    w = [x for x in p.split() if x not in STOP]
    # keep trailing words only (drop leading stop words, already removed)
    p = ' '.join(w).strip(" ,.'’")
    if len(p) < 3 or p in NAME2ABBR or p.upper() in STATES: return None
    if re.fullmatch(r'(?:Board|Education|Public|School|Attorney|General|Governor|Senator|Congress|House|Senate|Supreme|Justice|Homeland|Trump|Biden|Harris|Vance|Pentagon)', p): return None
    return p
def find_place(t, state):
    for i, rx in enumerate(PLACE_RX):
        m = rx.search(t)
        if m:
            p = clean_place(m.group(1), state)
            if p:
                return p + (' County' if i == 2 else '')
    return None
def locate(it):
    t = it['title']
    st = find_state(t) or it.get('qs')
    return st, (find_place(t, st) if st else None)

MAJOR_OUT = re.compile(r'associated press|\bap\b|reuters|new york times|washington post|cnn|fox news|nbc|cbs|abc news|npr|politico|the hill|usa today|wall street journal|bloomberg|los angeles times|chicago tribune|boston globe|axios|the guardian|propublica|justice\.gov|doj', re.I)
OFFICE = re.compile(r'governor|senator|congress|attorney general|white house|president|cabinet|speaker|supreme court|\bjudge|mayor|sheriff|police chief|superintendent|commissioner|\bfbi\b|\bdoj\b|inspector general|treasurer|secretary of', re.I)
BASE = {'convicted':3,'charged':3,'investigated':2,'alleged':1.5,'cleared':1.5,'reported':.5}
def toks(t): return {w for w in re.findall(r"[a-z0-9']{4,}", t.lower())}
def score_all(items, now, eff):
    """Adds sc (score), n (outlets in cluster) and rep (cluster leader) to each item dict (in memory only)."""
    ts = [toks(i['title']) for i in items]
    parent = list(range(len(items)))
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    inv = {}
    for idx, t in enumerate(ts):
        for w in t: inv.setdefault(w, []).append(idx)
    for idx, t in enumerate(ts):
        if len(t) < 4: continue
        cand = {}
        for w in t:
            lst = inv[w]
            if len(lst) > 40: continue
            for j in lst:
                if j != idx: cand[j] = cand.get(j, 0) + 1
        for j, c in cand.items():
            u = len(t | ts[j])
            if c / u >= .45 and c >= 4: parent[find(idx)] = find(j)
    groups = {}
    for idx in range(len(items)): groups.setdefault(find(idx), []).append(idx)
    for g in groups.values():
        for idx in g:
            i = items[idx]; age = max((now - eff(i)).total_seconds() / 3600, 0)
            s = BASE[i['st']] + (1.5 if OFFICE.search(i['title']) else 0) + (1 if MAJOR_OUT.search(i['src']) else 0) + min(len({items[k]['src'] for k in g}) - 1, 4) + 2 * math.exp(-age / 48)
            i['sc'] = round(s, 2)
        lead = max(g, key=lambda k: items[k]['sc'])
        for idx in g:
            items[idx]['rep'] = (idx == lead); items[idx]['n'] = len({items[k]['src'] for k in g})
