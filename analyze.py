"""Join campaigns with their click rows and write data/result-v4.json (data/result-v4-nofast.json with FAST=0).

Each click is timed from the campaign start, within a 72 h window (WIN_H). FAST=1 (default) drops clicks made under
10 s after the open, the mark of link scanners. Send times are placed on the recipient's local clock and on HQ time.
Run from the project folder: python3 analyze.py  (needs data/all-campaigns-v2.json, data/clicks/, data/clicker-country.json)"""
import json, os, re, sys, collections, datetime, statistics
from zoneinfo import ZoneInfo
from common import TZ, HQ, canon, ctype

P = lambda s: datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))

camps = json.load(open('data/all-campaigns-v2.json'))
cc = {int(k): v for k, v in json.load(open('data/clicker-country.json')).items()} if os.path.exists('data/clicker-country.json') else {}

# audience proxy for splitting multi-country sends: median delivered of single-country sends per (list, country)
aud = collections.defaultdict(list)
for c in camps:
    if c['cls'] == 'single': aud[(c['list'], canon(c['countries'][0]))].append(c['delivered'])
aud_any = collections.defaultdict(list)
for (l, k), v in aud.items(): aud_any[k] += v
def size(l, k):
    v = aud.get((l, k)) or aud_any.get(k)
    return statistics.median(v) if v else None

tot = collections.Counter(); units = []           # unit = (campaign, country) with delivered and human clickers
act_local = collections.defaultdict(lambda: [0]*24); act_hq = collections.defaultdict(lambda: [0]*24)
delays = collections.defaultdict(list); dopens = collections.defaultdict(list)
FAST = os.environ.get('FAST', '1') == '1'; WIN = float(os.environ.get('WIN_H', '72')) * 3600
for c in camps:
    fn = f"data/clicks/{c['id']}.json"
    if c['clicked'] == 0 or not os.path.exists(fn): continue
    rows = json.load(open(fn))
    per_sec = collections.Counter((r['ContactID'], r['ClickedAt']) for r in rows)
    human = collections.defaultdict(set)
    countries = [canon(k) for k in c['countries']]
    for r in rows:
        tot['raw'] += 1
        if 'unsubscribe' in (r.get('Url') or '').lower(): tot['unsub'] += 1; continue
        hist = r.get('src') == 'messagehistory'
        dsend = (r.get('ClickedDelay') or 0) if hist else max(0, (P(r['ClickedAt']) - P(c['start'])).total_seconds())
        dopen = None if hist else (r.get('ClickedDelay') or 0)
        if FAST and dopen is not None and dopen < 10: tot['fast'] += 1; continue
        if per_sec[(r['ContactID'], r['ClickedAt'])] >= 3: tot['burst'] += 1; continue
        k = countries[0] if c['cls'] == 'single' else canon(cc.get(r['ContactID']) or '')
        if not k or k not in TZ: tot['nocountry'] += 1; continue
        t = P(r['ClickedAt'])
        if dsend > 3600: act_local[k][t.astimezone(ZoneInfo(TZ[k])).hour] += 1; act_hq[k][t.astimezone(HQ).hour] += 1
        delays[k].append(dsend)
        if dopen is not None: dopens[k].append(dopen)
        tot['hist_rows' if hist else 'stat_rows'] += 1
        if dsend <= WIN and c['cls'] in ('single', 'multi'): human[k].add(r['ContactID'])
    if c['cls'] not in ('single', 'multi'): continue
    if c['cls'] == 'multi' and (len(countries) > 3 or re.search(r'\blang\s*=', c['expr'])): tot['multi_activity_only'] += 1; continue
    start = P(c['start'])
    if c['cls'] == 'single':
        split = {countries[0]: (c['delivered'], False)}
    else:
        sz = {k: size(c['list'], k) for k in countries if k in TZ}
        if not sz or any(v is None for v in sz.values()): tot['multi_unsplittable'] += 1; continue
        s = sum(sz.values()); split = {k: (c['delivered'] * v / s, True) for k, v in sz.items()}
    for k, (d, est) in split.items():
        if k not in TZ or d < 300: continue
        lt = start.astimezone(ZoneInfo(TZ[k])); ct = start.astimezone(HQ)
        units.append(dict(id=c['id'], country=k, est=est, delivered=d, clickers=len(human[k]), ctr=len(human[k]) / d,
                          opened=None if est else c['opened'], open_rate=None if est else c['opened'] / d,
                          cto=None if est or not c['opened'] else len(human[k]) / c['opened'],
                          local_hour=lt.hour, local_min=lt.minute, hq_hour=ct.hour, hq_min=ct.minute, wd=lt.weekday(),
                          start=c['start'], title=c['title'], subject=c['subject'], type=ctype(c['title']),
                          period='v1' if c['start'] < '2026-10-29' else 'new'))

# type-adjusted index: unit ctr / median ctr of the same (country, type)
grp = collections.defaultdict(list)
for u in units: grp[(u['country'], u['type'])].append(u['ctr'])
for u in units:
    m = statistics.median(grp[(u['country'], u['type'])])
    u['tidx'] = (u['ctr'] / m) if m > 0 and len(grp[(u['country'], u['type'])]) >= 3 else None

within1h = {k: sum(1 for d in v if d <= 3600) / len(v) for k, v in delays.items() if len(v) >= 200}
share = lambda v, x: sum(1 for d in v if d <= x) / len(v)
alld = [d for v in delays.values() for d in v]; allo = [d for v in dopens.values() for d in v]
timing = {'send_within1h': share(alld, 3600), 'send_within3h': share(alld, 10800), 'send_within24h': share(alld, 86400),
          'send_median_h': statistics.median(alld) / 3600, 'open_median_s': statistics.median(allo), 'open_within60s': share(allo, 60),
          'open_within10s': share(allo, 10), 'n': len(alld), 'n_open': len(allo),
          'by_country': {k: {'w1h': share(v, 3600), 'w24h': share(v, 86400), 'med_h': statistics.median(v) / 3600, 'n': len(v)} for k, v in delays.items() if len(v) >= 200}}
json.dump({'timing': timing, 'fast_filter': FAST, 'win_h': WIN / 3600, 'units': units, 'act_local': act_local, 'act_hq': act_hq, 'filtered': tot, 'within1h': within1h,
           'median_delay_min': {k: sorted(v)[len(v)//2] / 60 for k, v in delays.items() if v},
           'campaigns_used': len({u['id'] for u in units}), 'clicks_campaigns': sum(1 for c in camps if os.path.exists(f"data/clicks/{c['id']}.json"))},
          open('data/result-v4.json' if FAST else 'data/result-v4-nofast.json', 'w'))
print(dict(tot), 'units', len(units), 'campaigns', len({u['id'] for u in units}))
by = collections.defaultdict(lambda: [0, 0, 0, 0])
for u in units: b = by[u['country']]; b[0] += 1; b[1] += u['delivered']; b[2] += u['clickers']; b[3] += u['est']
for k, v in sorted(by.items(), key=lambda x: -x[1][1])[:22]:
    print(f"{k:14} units {v[0]:4} (est {v[3]:3}) deliv {v[1]/1e6:6.2f}M ctr {100*v[2]/v[1]:.3f}%")
