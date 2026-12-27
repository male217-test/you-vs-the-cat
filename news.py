"""Refreshes data.json (players, injuries, moved kick-offs) from the public Fantasy Premier League feed. Needs only Python."""
import datetime as dt, gzip, json, os, re, time, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__))); FPL = 'https://fantasy.premierleague.com/api/'; START = 17
def get(url):
    for i in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Encoding': 'gzip'}), timeout=30).read()
            return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)
        except Exception as e:
            if i == 3: raise SystemExit(f'Could not read {url}: {e}')
            time.sleep(3 + 5 * i)
when = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00').replace(' ', 'T')) if s else None
base = json.load(open('fixtures.json', encoding='utf8')); TEAMS = sorted({m['HomeTeam'] for m in base})
SHORT = {'Coventry City': 'Coventry', 'Hull City': 'Hull', 'Ipswich Town': 'Ipswich'}
with ThreadPoolExecutor(6) as ex:
    fb, ff = ex.submit(get, FPL + 'bootstrap-static/'), ex.submit(get, FPL + 'fixtures/'); boot, fix = fb.result(), ff.result()
    tn = {t['id']: SHORT.get(t['name'], t['name']) for t in boot['teams']}
    if sorted(tn.values()) != TEAMS: raise SystemExit(f'Team names changed: {set(tn.values()) ^ set(TEAMS)}')
    begun = sorted({f['event'] for f in fix if f['started'] and f['event']})[-6:]
    live = dict(zip(begun, ex.map(lambda g: get(f'{FPL}event/{g}/live/'), begun)))
ours = {(m['HomeTeam'], m['AwayTeam']): m for m in base}; byid = {f['id']: f for f in fix}; P = {p['id']: p for p in boot['elements']}
seen = {}
for k, g in enumerate(begun, 1):                       # recent starts count more
    for e in live[g]['elements']:
        for x in e['explain']:
            if byid.get(x['fixture'], {}).get('started'):
                s = seen.setdefault(e['id'], [0, 0]); s[1] += k; s[0] += k * (e['stats']['starts'] > 0)
def norm(s):
    s = s.lower().translate(str.maketrans({'ø': 'o', 'ł': 'l', 'đ': 'd', 'ð': 'd', 'ı': 'i', 'ß': 'ss', 'æ': 'ae'}))
    return re.sub('[^a-z]+', ' ', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()).strip()
G, A = {1: 0, 2: .04, 3: .12, 4: .35}, {1: .003, 2: .07, 3: .14, 4: .1}; players, names = [], {}
for p in P.values():
    if p['status'] == 'u' or p.get('removed') or p['element_type'] not in G: continue
    n, pos = p['minutes'] / 90, p['element_type']; c = p['chance_of_playing_next_round']; s = seen.get(p['id'], [0, 0])
    rate = lambda real, exp, prior: round((.5 * p[real] + .5 * float(p[exp]) + 5 * prior[pos]) / (n + 5), 3)
    players.append([p['id'], p['web_name'], TEAMS.index(tn[p['team']]), pos, p['status'], (100 if p['status'] == 'a' else 0) if c is None else c, p['news'], p['goals_scored'], p['assists'],
                    rate('goals_scored', 'expected_goals', G), rate('assists', 'expected_assists', A), round(s[0] / s[1], 2) if s[1] else 0])
    names[p['id']] = [norm(p['first_name'] + ' ' + p['second_name']), norm(p.get('known_name') or ''), norm(p['web_name'])]
players.sort(key=lambda p: (p[2], p[3], -p[11], p[1]))
stat = lambda f, k: [[x['element'], P[x['element']]['web_name'], x['value'], side] for side in 'ha' for s in f['stats'] if s['identifier'] == k for x in s[side] if x['element'] in P]
res, moved = {}, {}
for f in fix:
    b = ours[tn[f['team_h']], tn[f['team_a']]]
    if b['RoundNumber'] < START: continue
    if (f['finished'] or f['finished_provisional']) and f['team_h_score'] is not None: res[b['MatchNumber']] = {'h': f['team_h_score'], 'a': f['team_a_score'], 's': stat(f, 'goals_scored'), 't': stat(f, 'assists'), 'o': stat(f, 'own_goals')}
    if when(f['kickoff_time']) != when(b['DateUtc']): moved[b['MatchNumber']] = f['kickoff_time'] or 0
if len(players) < 400: raise SystemExit('Too few players, keeping the old file')
out = {'at': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'p': players, 'n': names, 'r': res, 'k': moved}
try: old = json.load(open('data.json', encoding='utf8'))
except (OSError, ValueError): old = {}
age = dt.datetime.now(dt.timezone.utc) - when(old['at']) if old.get('at') else dt.timedelta(9)
if age < dt.timedelta(hours=3) and all(json.loads(json.dumps(out[k])) == old.get(k) for k in 'pnrk'): print('Nothing new'); raise SystemExit
with open('data.json', 'w', encoding='utf8', newline='\n') as h: json.dump(out, h, ensure_ascii=False, separators=(',', ':'))
print(len(players), 'players,', len(res), 'results,', len(moved), 'moved kick-offs')
