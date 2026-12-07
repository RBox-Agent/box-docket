#!/usr/bin/env python3
"""The Box Docket builder: pull public RSS feeds and news searches, tag status by keyword,
keep a daily archive, build a static site."""
import os, re, json, html, sys, glob, urllib.request, tempfile, shutil
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from feeds import FEEDS
import parse as P
E = html.escape
os.chdir(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
PST = timezone(timedelta(hours=-8))
now = datetime.now(timezone.utc)
today = now.astimezone(PST).strftime('%Y-%m-%d')
LANES = {'fed':'Federal','state':'State','local':'Local','board':'Boards','org':'Orgs'}

ACC = re.compile(r'arrest|indict|\bcharged\b|charges|\bplead|guilty|convict|sentenc|investigat|\bprobe|subpoena|audit|corrupt|brib|embezzl|fraud|misconduct|ethics|impeach|censure|raid|search warrant|violat|illegal|unlawful|kickback|misus|misappropriat|inspector general|whistleblow|acquit|dismiss|cleared|resign|ousted|lawsuit|sued|grand jury|\bfbi\b|\bdoj\b|scandal|cover-?up|bid.rigging|false claims|open meeting|brown act|public records', re.I)
GOV = re.compile(r'senator|congress|\brep\.|representative|governor|mayor|council|commission|sheriff|school board|board of|trustee|district|county|\bcity\b|state |official|agency|department|administration|white house|trump|biden|\bjudge|attorney general|\bdoj\b|\bfbi\b|police|nonprofit|\bngo\b|lawmaker|legislat|clerk|treasurer|superintendent|prosecutor|senate|\bhouse\b|\bgop\b|democrat|republican|pentagon|\bice\b|\birs\b|\bsec\b|contractor|public funds|taxpayer|\bgao\b|inspector', re.I)
NOISE = re.compile(r'\bNFL\b|\bNBA\b|\bMLB\b|\bNHL\b|pitcher|quarterback|rapper|\bactor\b|actress|singer|celebrity|football|basketball|baseball|hollywood|\bgrammy|reality star|youtuber|influencer|horoscope|recipe', re.I)
FOREIGN = re.compile(r'brazil|mexican|mexico|philippin|\bindia|hong kong|nigeria|pakistan|kenya|\bUK\b|british|canad|australia|south africa|ghana|bangladesh|malaysia|indonesia|korea|china|russia|ukrain|israel|turkey|france|german|spain|italy|argentin|colombia|peru\b|venezuela|zimbabwe|uganda|nepal|sri lanka|\bEU\b|europe|zelensky|netanyahu|\bsenator (?:robin|padilla)|duterte|bolsonaro', re.I)
BADSRC = re.compile(r'facebook|youtube|x\.com|reddit|tiktok|ndtv|\(hk\)|times of india|hindustan|dawn|punch|vanguard|abs-cbn|gma network|inquirer|rappler|mary sue|seyfarth|law firm|llp|canada|cambsnews|\(uk\)', re.I)
ST = [('convicted', re.compile(r'convicted|found guilty|pleaded guilty|pleads guilty|pled guilty|sentenced|guilty plea|jailed for', re.I)),
      ('cleared', re.compile(r'acquitt|cleared of|exonerat|charges (?:dropped|dismissed)|dismissed charges|case dismissed|no charges|not guilty|charges? (?:were )?dropped', re.I)),
      ('charged', re.compile(r'indict|\bcharged\b|\bcharges (?:filed|against|of)|arrest|booked|criminal complaint|\bplead', re.I)),
      ('investigated', re.compile(r'investigat|\bprobe|subpoena|audit|inspector general|under review|raid|search warrant|grand jury|inquiry|looking into|ethics (?:complaint|committee)|whistleblow|watchdog|report finds', re.I)),
      ('alleged', re.compile(r'\bsued\b|lawsuit|accus|alleg|misconduct|corrupt|violat|illegal|unlawful|fraud|embezzl|misus|brib|kickback|scandal|resign|ousted|misappropriat', re.I))]
def status(t):
    for k, rx in ST:
        if rx.search(t): return k
    return 'reported'
STL = {'charged':'CHARGED','convicted':'CONVICTED','investigated':'INVESTIGATED','cleared':'CLEARED','alleged':'ALLEGED','reported':'REPORTED'}

def fetch(url):
    err = None
    for _ in range(2):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=25).read()
        except Exception as e: err = e
    print('FEED FAIL', url[:80], err); return None

def norm(t): return re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()[:70]

os.makedirs('archive', exist_ok=True)
arch = {}; seen_titles = set()
for f in sorted(glob.glob('archive/*.json')):
    for it in json.load(open(f)): arch[it['link']] = it; seen_titles.add(norm(it['title']))
new = 0; fstatus = []
for name, lane, url in FEEDS:
    raw = fetch(url)
    if not raw: fstatus.append((name, 0)); continue
    tmp = tempfile.mktemp(); open(tmp, 'wb').write(raw)
    items = P.parse(tmp) or []; os.unlink(tmp)
    fstatus.append((name, len(items)))
    isgn = name.startswith('News search')
    for d in items[:60]:
        title = d['title']; src = name; desc = (d.get('desc') or '')[:300]
        if isgn:
            if ' - ' in title: title, src = title.rsplit(' - ', 1)
            desc = ''
        blob = title + ' ' + desc[:200]
        if not re.match(r'https?://', d['link']) or d['link'] in arch: continue
        if NOISE.search(blob) or FOREIGN.search(blob) or BADSRC.search(src) or not ACC.search(blob) or not GOV.search(blob): continue
        if d.get('dt') and now - d['dt'] > timedelta(days=14): continue
        if status(blob) == 'reported' and lane not in ('fed',): continue
        nt = norm(title)
        if nt in seen_titles: continue
        seen_titles.add(nt)
        arch[d['link']] = dict(link=d['link'], title=title, desc=desc, src=src, lane=lane, st=status(blob),
            pub=d['dt'].isoformat() if d.get('dt') else None, seen=now.isoformat(), day=today)
        new += 1
print('new items', new, 'feeds', fstatus)
byday = defaultdict(list)
for it in arch.values(): byday[it['day']].append(it)
for day, its in byday.items():
    its.sort(key=lambda x: x['link']); json.dump(its, open(f'archive/{day}.json', 'w'), indent=0, ensure_ascii=False)
failed = [n for n, c in fstatus if c == 0]

def eff(it):
    for k in ('pub', 'seen'):
        if it.get(k): return min(datetime.fromisoformat(it[k]), now)
    return now
def ago(it):
    s = (now - eff(it)).total_seconds()
    return f'{int(s//60)}m ago' if s < 3600 else f'{int(s//3600)}h ago' if s < 86400 else f'{int(s//86400)}d ago'
allitems = sorted(arch.values(), key=eff, reverse=True)
recent = [i for i in allitems if now - eff(i) < timedelta(days=10)]
shown = recent[:90]
counts = {k: sum(1 for i in recent if i['st'] == k) for k in STL}
def card(d, day=False):
    when = d['day'] if day else ago(d)
    ds = d.get('desc') or ''
    ds = ds[:170].rsplit(' ', 1)[0] + '...' if len(ds) > 170 else ds
    if ds.startswith(d['title'][:30]): ds = ''
    return (f'<article class="item st-{d["st"]}" data-src="{E(d["src"])}" data-st="{d["st"]}" data-lane="{d["lane"]}"><div class="meta"><span class="tag s-{d["st"]}">{STL[d["st"]]}</span> <span class="lane">[{LANES[d["lane"]]}]</span> <span>{E(d["src"])}</span> <span>{when}</span></div>'
            f'<h3><a href="{E(d["link"],quote=True)}" target="_blank" rel="noopener noreferrer">{E(d["title"])}</a></h3>' + (f'<p>{E(ds)}</p>' if ds else '') + '</article>')
NAV = ('<nav class="topnav panel"><a href="https://rboxdev.neocities.org/rbox-mirror/games">Games</a><a href="https://rbox-agent.github.io/RBox.Agent/">The Box Brief</a>'
       '<a href="https://rbox-agent.github.io/RBox.Agent/security/">Out of the Box Security</a><a href="{h}history/">History</a></nav>')
def head(title, up, extra=''):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'self\'; img-src \'self\' data:; style-src \'self\' \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'self\'; form-action \'none\'; base-uri \'none\'">{extra}<title>{E(title)}</title>'
            f'<link rel="stylesheet" href="{up}assets/style.css"></head><body><div class="scanlines"></div><div class="page-shell">' + NAV.replace('{h}', up))
stamp = now.astimezone(PST).strftime('%Y-%m-%d %H:%M PST')
FOOT = ('<footer class="panel small">Charged is not guilty. Investigated is not charged. Status tags are set automatically from headline keywords and can be wrong, so open the source before you believe a tag. '
        'Headlines belong to their sources. This site links out and keeps only the headline and a short excerpt. Rebuilt automatically by a scheduled job.</footer></div>')
FILT = '''<script>(function(){var q=document.getElementById("q"),st=null,ln=null;function f(){var v=(q.value||"").toLowerCase();document.querySelectorAll(".item").forEach(function(a){var ok=(!st||a.dataset.st===st)&&(!ln||a.dataset.lane===ln)&&(!v||a.textContent.toLowerCase().indexOf(v)>-1);a.style.display=ok?"":"none"})}
function chip(sel,set){document.querySelectorAll(sel).forEach(function(b){b.addEventListener("click",function(){var cur=set(null,true);var nv=(cur===b.dataset.v)?null:b.dataset.v;set(nv);document.querySelectorAll(sel).forEach(function(x){x.classList.toggle("on",x.dataset.v===nv)});f()})})}
chip(".sc",function(v,g){if(g)return st;st=v});chip(".lc",function(v,g){if(g)return ln;ln=v});
q.addEventListener("input",f);var m={charged:1,convicted:1,investigated:1,cleared:1,alleged:1,federal:"fed",state:"state",local:"local",boards:"board",orgs:"org"};
q.addEventListener("keydown",function(e){if(e.key!=="Enter")return;var v=q.value.trim().toLowerCase();if(v==="clear"||v==="reset"){q.value="";st=ln=null;document.querySelectorAll(".chips button").forEach(function(x){x.classList.remove("on")});f()}})})();</script>'''
def strip():
    return '<div class="strip">' + ''.join(f'<div class="cell s-{k}"><b>{counts[k]}</b><span>{STL[k]}</span></div>' for k in ('investigated','charged','convicted','cleared')) + '</div>'
def chips():
    s = ''.join(f'<button class="sc" data-v="{k}">{STL[k]} {counts[k]}</button>' for k in ('charged','convicted','investigated','cleared','alleged'))
    l = ''.join(f'<button class="lc" data-v="{k}">{v}</button>' for k, v in LANES.items())
    return f'<div class="chips">{s}</div><div class="chips">{l}</div>'
warn = f'<p class="small">Feeds with no results on this run: {E(", ".join(failed))}</p>' if failed else ''
boot = (f'> opening docket... {len(FEEDS)} sources wired\\n> {len(shown)} open files on the desk\\n> charged: {counts["charged"]}  investigated: {counts["investigated"]}  convicted: {counts["convicted"]}  cleared: {counts["cleared"]}\\n> reminder: an allegation is not a verdict\\n> ')
main = (head('The Box Docket // Accountability news', '') +
 f'<div class="tape"></div><header class="panel hero"><div><p class="eyebrow">CASE FILE // auto-refreshing</p><h1>THE BOX DOCKET</h1><p class="tagline">Accountability news. Arrests, investigations and the people and offices behind them. Follow the file.</p></div>'
 f'<div class="status-card"><p>PULLED: <span>{stamp}</span></p><p>OPEN FILES: <span>{len(shown)}</span></p><p>IN THE ARCHIVE: <span>{len(arch)}</span></p><p>CLEARANCE: <span class="redact">LEVEL 5</span></p></div></header>'
 f'<div class="term"><div class="bar">detective@box-docket:~# ./docket --open all</div><pre id="t"></pre>'
 f'<div class="prompt"><label for="q">docket&gt;</label><input id="q" class="srch" placeholder="type a name, city or agency. type clear to reset" autocomplete="off"></div></div>'
 f'<section class="panel"><p class="stamp">EVIDENCE BOARD</p><p class="small">Open files, last 10 days:</p>{strip()}<p class="small"><span class="tag s-charged">CHARGED</span> arrested, indicted or sued. <span class="tag s-convicted">CONVICTED</span> guilty verdict, plea or sentence. <span class="tag s-investigated">INVESTIGATED</span> probe, audit or subpoena. <span class="tag s-cleared">CLEARED</span> dropped, dismissed or acquitted. <span class="tag s-alleged">ALLEGED</span> accused of wrongdoing, no formal action seen. <span class="tag s-reported">REPORTED</span> in the news, status unclear. Tags come from headline keywords. Click one to filter. Older files: <a href="history/">History</a>.</p>{chips()}{warn}</section>'
 f'<section class="panel"><h2>Latest filings <span class="small">(both parties, federal, state, local and public boards)</span></h2><div class="cols">{"".join(card(d) for d in shown)}</div></section>'
 f'<section class="panel"><p class="small"><a href="sources.html">Where the files come from</a></p></section>' + FOOT +
 f'<script>(function(){{var s="{boot}";var el=document.getElementById("t"),i=0;(function n(){{el.textContent=s.slice(0,i)+(i%2?"_":"");if(i<s.length){{i++;setTimeout(n,16)}}else el.innerHTML=el.textContent.replace(/_$/,"")+\'<span class="cursor">_</span>\'}})()}})();</script>' + FILT + '</body></html>')
files = {'index.html': main}
days = sorted(byday, reverse=True)
for day in days:
    its = sorted(byday[day], key=eff, reverse=True); idx = days.index(day)
    nav = ''.join([f'<a href="{days[idx+1]}.html">&larr; {days[idx+1]}</a> ' if idx + 1 < len(days) else '', f'<a href="{days[idx-1]}.html">{days[idx-1]} &rarr;</a>' if idx > 0 else ''])
    files[f'history/{day}.html'] = (head(f'Box Docket // {day}', '../') +
      f'<header class="panel"><p class="eyebrow">DOCKET // ARCHIVE</p><h1>{day}</h1><p class="small">{len(its)} files first seen this day (Pacific time). <a href="./">All days</a> &middot; {nav}</p></header>'
      f'<section class="panel"><div class="prompt"><label for="q">docket&gt;</label><input id="q" class="srch" placeholder="filter this day..." autocomplete="off"></div></section>'
      f'<section class="panel">{"".join(card(d, True) for d in its)}</section>' + FOOT + FILT.replace('chip(".sc",function(v,g){if(g)return st;st=v});chip(".lc",function(v,g){if(g)return ln;ln=v});','') + '</body></html>')
rows = ''.join(f'<li><a href="{d}.html">{d}</a> <span class="small">{len(byday[d])} files</span></li>' for d in days)
files['history/index.html'] = (head('Box Docket // History', '../') +
  f'<header class="panel hero"><div><p class="eyebrow">DOCKET // ARCHIVE</p><h1>HISTORY</h1><p class="tagline">Every file the docket has pulled, kept by day. {len(arch)} items across {len(days)} days.</p></div></header>'
  f'<section class="panel"><h2>Search everything</h2><div class="prompt"><label for="sq">docket&gt;</label><input id="sq" class="srch" placeholder="search all files (a name, a city, an agency)..." autocomplete="off"></div><p class="small" id="sc"></p><div id="sr"></div></section>'
  f'<section class="panel"><h2>Days</h2><ul class="days">{rows}</ul></section>' + FOOT +
  '''<script>(function(){var D=null,q=document.getElementById("sq"),r=document.getElementById("sr"),c=document.getElementById("sc");function esc(s){return s.replace(/[&<>"]/g,function(x){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[x]})}
function run(){var v=q.value.toLowerCase().trim();if(v.length<2){r.innerHTML="";c.textContent="";return}var out=D.filter(function(i){return(i.t+" "+i.s).toLowerCase().indexOf(v)>-1});c.textContent=out.length+" match"+(out.length==1?"":"es")+(out.length>150?" (showing 150)":"");r.innerHTML=out.slice(0,150).map(function(i){return '<article class="item"><div class="meta"><span class="tag s-'+i.k+'">'+i.k.toUpperCase()+'</span> <span>'+esc(i.s)+'</span> <a href="'+i.d+'.html">'+i.d+'</a></div><h3><a href="'+esc(i.l)+'" target="_blank" rel="noopener noreferrer">'+esc(i.t)+'</a></h3></article>'}).join("")}
q.addEventListener("input",function(){if(D)return run();fetch("search.json").then(function(x){return x.json()}).then(function(j){D=j;run()})})})();</script></body></html>''')
def base(u): return re.match(r'https?://[^/]+', u).group(0)
sl = ''
for k, v in LANES.items():
    sl += f'<h2>{v}</h2><ul class="srcs">' + ''.join(f'<li><a href="{E(base(u),quote=True)}" target="_blank" rel="noopener noreferrer">{E(n)}</a></li>' for n, l, u in FEEDS if l == k) + '</ul>'
files['sources.html'] = (head('Box Docket // Sources', '', '<meta name="robots" content="noindex,nofollow">') +
  '<header class="panel"><p class="eyebrow">DOCKET // INTERNAL</p><h1>SOURCES</h1><p class="small">"News search" lines are news searches that pick up local papers, TV stations and boards across the country. The source name on each file is the outlet that published it.</p></header>'
  f'<section class="panel">{sl}</section>' + FOOT + '</body></html>')
files['history/search.json'] = json.dumps([dict(t=i['title'], s=i['src'], l=i['link'], d=i['day'], k=i['st']) for i in allitems], ensure_ascii=False, separators=(',', ':'))
out = sys.argv[1] if len(sys.argv) > 1 else 'site'
os.makedirs(os.path.join(out, 'assets'), exist_ok=True); shutil.copy('assets/style.css', os.path.join(out, 'assets/style.css'))
for p, c in files.items():
    fp = os.path.join(out, p); os.makedirs(os.path.dirname(fp), exist_ok=True); open(fp, 'w', encoding='utf-8').write(c)
print('built', len(files), 'files into', out)
