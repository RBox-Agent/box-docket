import urllib.parse
def gn(q): return 'https://news.google.com/rss/search?q=' + urllib.parse.quote(q + ' when:7d') + '&hl=en-US&gl=US&ceid=US:en'
# (name, lane, url)  lanes: fed | state | local | board | org
# 'gn' feeds are Google News searches: the source name comes from each headline.
import geo
def _sq(n, who): return 'when:7d "' + n + '" (' + who + ') (arrested OR indicted OR investigation OR audit OR charged OR misconduct)'
def _g(q): return 'https://news.google.com/rss/search?q=' + urllib.parse.quote(q) + '&hl=en-US&gl=US&ceid=US:en'
STATE_FEEDS = []
for a, n in geo.STATES.items():
    if a == 'DC': continue
    STATE_FEEDS.append((f'State search: {n} (local)', 'st:' + a, _g(_sq(n, 'mayor OR sheriff OR "city council" OR "school board" OR "county commissioner"'))))
    STATE_FEEDS.append((f'State search: {n} (state)', 'st:' + a, _g(_sq(n, 'governor OR "state senator" OR "state representative" OR "school district" OR "city manager"'))))
FEEDS0 = [
 ("DOJ press releases","fed","https://www.justice.gov/news/rss?type=press_release&m=1"),
 ("SEC press releases","fed","https://www.sec.gov/news/pressreleases.rss"),
 ("GAO reports","fed","https://www.gao.gov/rss/reports.xml"),
 ("CREW","fed","https://www.citizensforethics.org/feed/"),
 ("Politico","fed","https://rss.politico.com/politics-news.xml"),
 ("The Hill","fed","https://thehill.com/news/feed/"),
 ("CBS News Politics","fed","https://www.cbsnews.com/latest/rss/politics"),
 ("ABC News Politics","fed","https://abcnews.go.com/abcnews/politicsheadlines"),
 ("Fox News Politics","fed","https://moxie.foxnews.com/google-publisher/politics.xml"),
 ("ProPublica","fed","https://www.propublica.org/feeds/propublica/main"),
 ("Courthouse News","fed","https://www.courthousenews.com/feed/"),
 ("News search: Congress","fed",gn('congressman OR senator OR "member of Congress" indicted OR charged OR investigation OR "ethics" OR probe')),
 ("News search: federal officials","fed",gn('"inspector general" OR "special counsel" OR "grand jury" federal official investigation')),
 ("News search: federal agencies","fed",gn('federal agency illegal OR unlawful OR "violated the law" OR "inspector general" report')),
 ("News search: governors","state",gn('governor OR "lieutenant governor" OR "attorney general" investigation OR indicted OR ethics')),
 ("News search: state lawmakers","state",gn('"state senator" OR "state representative" OR "state lawmaker" OR "assemblyman" arrested OR indicted OR charged OR investigation')),
 ("News search: state agencies","state",gn('state agency audit OR "state auditor" OR "attorney general" fraud OR misconduct OR investigation')),
 ("News search: mayors","local",gn('mayor arrested OR indicted OR charged OR investigation OR resigns')),
 ("News search: city officials","local",gn('"city council" OR councilman OR councilwoman OR "city manager" OR "city clerk" corruption OR indicted OR charged OR embezzlement OR investigation')),
 ("News search: county officials","local",gn('"county commissioner" OR "county supervisor" OR sheriff OR "county clerk" OR "county treasurer" indicted OR charged OR arrested OR investigation OR embezzlement')),
 ("News search: police and sheriffs","local",gn('"police chief" OR sheriff OR "police officer" charged OR indicted OR investigation misconduct')),
 ("News search: school boards","board",gn('"school board" OR "board of education" investigation OR misconduct OR lawsuit OR "open meeting" OR "Brown Act" OR audit')),
 ("News search: school districts","board",gn('"school district" superintendent OR "district official" fraud OR embezzlement OR investigation OR charged OR audit')),
 ("News search: public boards","board",gn('"board of trustees" OR "planning commission" OR "water district" OR "port commission" OR "transit board" OR "hospital district" investigation OR violation OR audit OR misconduct')),
 ("News search: open meetings law","board",gn('"open meetings" OR "Brown Act" OR "public records" violation city OR county OR school board')),
 ("News search: nonprofits and NGOs","org",gn('nonprofit OR NGO fraud OR investigation OR charged OR "misused" OR embezzlement')),
 ("News search: government contractors","org",gn('government contractor fraud OR "false claims" OR indicted OR investigation')),
 ("News search: public funds","org",gn('"misuse of public funds" OR "misappropriation" OR kickbacks OR "bid rigging" government')),
]

COVID_FEEDS = [
 ("News search: COVID relief fraud","fed",gn('(COVID OR pandemic) (relief OR PPP OR "unemployment" OR "EIDL" OR "Medicaid") fraud OR charged OR sentenced OR indicted')),
 ("News search: COVID investigations","fed",gn('COVID (investigation OR probe OR lawsuit OR subpoena OR "inspector general" OR "origins" OR "cover-up" OR audit)')),
 ("News search: COVID mandates and officials","state",gn('COVID (mandate OR vaccine OR lockdown OR "nursing home" OR "public health") (lawsuit OR investigation OR charged OR ruling OR "violated")')),
]
FEEDS = STATE_FEEDS + FEEDS0 + COVID_FEEDS
