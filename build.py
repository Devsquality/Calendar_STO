"""Render send-time-optimization.html from data/result-v4.json (RES overrides) and page.tpl.html.
Prose blocks come from data/prose-v5.json, written by hand after reading the numbers.
RECS_OUT=<file> also writes the per-country calls, used to compare runs with and without the 10-second filter.
Campaign titles never reach the page: each send is shown by its type and a running number."""
import os, json, html, collections, datetime, statistics, math
from zoneinfo import ZoneInfo
from common import TZ, HQ

R = json.load(open(os.environ.get('RES', 'data/result-v4.json'))); U = R['units']
PROSE = json.load(open('data/prose-v5.json'))
BINS = [(h, h + 3) for h in range(0, 24, 3)]
LBL = [f'{a:02d}–{b:02d}' for a, b in BINS]

# country order: delivered volume, keep countries with >= 8 units and >= 1M delivered
vol = collections.Counter(); cnt = collections.Counter()
for u in U: vol[u['country']] += u['delivered']; cnt[u['country']] += 1
COUNTRIES = [k for k, v in vol.most_common() if cnt[k] >= 8 and v >= 140e3][:16]

def esc(s): return html.escape(str(s), quote=True)
def pct(v): return f"{100*v:.3f}%" if v < .01 else f"{100*v:.2f}%"
def bin_idx(i): return 'n2' if i < .6 else 'n1' if i < .85 else 'z' if i <= 1.15 else 'p1' if i <= 1.5 else 'p2'

def offset_vs_hq(k, when):
    t = when.replace(tzinfo=datetime.timezone.utc)
    o = (t.astimezone(ZoneInfo(TZ[k])).utcoffset() - t.astimezone(HQ).utcoffset()).total_seconds() / 3600
    return o
WINTER = datetime.datetime(2026, 12, 15, 12); SUMMER = datetime.datetime(2027, 6, 15, 12)
def fmt_off(o):
    s = '+' if o > 0 else '−' if o < 0 else '±'
    a = abs(o); return f"{s}{int(a)}{':30' if a % 1 else ''} h"

def cell_stats(k, key, metric='ctr'):
    us = [u for u in U if u['country'] == k]
    if metric == 'open':
        us = [u for u in us if u.get('opened') is not None]
        if not us: return 0, 0, [None]*8
        avg = sum(u['opened'] for u in us) / sum(u['delivered'] for u in us)
        out = []
        for a, b in BINS:
            x = [u for u in us if a <= u[key] < b]
            if not x: out.append(None); continue
            d = sum(u['delivered'] for u in x); o = sum(u['opened'] for u in x); h = sum(u['clickers'] for u in x)
            out.append({'n': len(x), 'ctr': o / d, 'idx': (o / d) / avg, 'deliv': d, 'clk': o, 'cto': h / o if o else 0,
                        'tidx': None, 'est': 0, 'types': collections.Counter(u['type'] for u in x).most_common(2)})
        return avg, len(us), out
    avg = sum(u['clickers'] for u in us) / sum(u['delivered'] for u in us)
    out = []
    for a, b in BINS:
        x = [u for u in us if a <= u[key] < b]
        if not x: out.append(None); continue
        d = sum(u['delivered'] for u in x); h = sum(u['clickers'] for u in x)
        ti = [u['tidx'] for u in x if u['tidx'] is not None]
        types = collections.Counter(u['type'] for u in x).most_common(2)
        out.append({'n': len(x), 'ctr': h / d, 'idx': (h / d) / avg, 'deliv': d, 'clk': h,
                    'tidx': statistics.median(ti) if len(ti) >= 2 else None, 'est': sum(u['est'] for u in x), 'types': types})
    return avg, len(us), out

def heat(key, clock, metric='ctr'):
    cw, ch, lw, top = 50, 34, 112, 28
    W = lw + cw * 8 + 6; H = top + ch * len(COUNTRIES) + 4
    s = [f'<svg viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="Click rate by {clock} send window per country">']
    for j, l in enumerate(LBL):
        s.append(f'<text class="ax" x="{lw + cw*j + cw/2}" y="18" text-anchor="middle">{l}</text>')
    for i, k in enumerate(COUNTRIES):
        y = top + ch * i; avg, n, cells = cell_stats(k, key, metric)
        s.append(f'<text class="rl" x="{lw-10}" y="{y+ch/2+4}" text-anchor="end">{esc(k)}</text>')
        for j, c in enumerate(cells):
            x = lw + cw * j
            if c is None:
                s.append(f'<rect class="empty" x="{x+1}" y="{y+1}" width="{cw-2}" height="{ch-2}" rx="3"/>'); continue
            thin = ' thin' if c['n'] < 3 else ''
            ti = f" · {c['tidx']:.2f}× within the same email type" if c['tidx'] else ''
            ty = ', '.join(f'{t} {m}' for t, m in c['types'])
            if metric == 'open':
                tip = (f'{k} · sent {LBL[j]} {clock}|{pct(c["ctr"])} open rate ({c["idx"]:.2f}× country average)|'
                       f'click-to-open {pct(c["cto"])}|{c["n"]} send{"s" if c["n"] != 1 else ""} · {c["clk"]:,} opens of {int(c["deliv"]):,} delivered')
            else:
                tip = (f'{k} · sent {LBL[j]} {clock}|{pct(c["ctr"])} click rate ({c["idx"]:.2f}× country average{ti})|'
                   f'{c["n"]} send{"s" if c["n"] != 1 else ""} ({ty}) · {c["clk"]:,} clickers of {int(c["deliv"]):,} delivered'
                   + (f'|{c["est"]} of them multi-country, delivered estimated' if c['est'] else ''))
            vtxt = (f'{100*c["ctr"]:.1f}' if metric == 'open' else pct(c["ctr"]).replace("%",""))
            b = bin_idx(c['idx'])
            pick = metric == 'ctr' and key == 'local_hour' and REC_BIN.get(k) == j
            if pick: tip += '|Recommended window'
            s.append(f'<g class="cell{thin}{" pick" if pick else ""}" tabindex="0" data-tip="{esc(tip)}"><rect class="{b}" x="{x+1}" y="{y+1}" width="{cw-2}" height="{ch-2}" rx="3"/>'
                     f'<text class="cv {b}t" x="{x+cw/2}" y="{y+ch/2+1}" text-anchor="middle">{vtxt}</text>'
                     f'<text class="cn {b}t" x="{x+cw/2}" y="{y+ch/2+12}" text-anchor="middle">n{c["n"]}</text></g>')
    s.append('</svg>'); return '\n'.join(s)

def activity(src, clock, countries):
    cw, ch, lw, top = 15, 26, 112, 24
    W = lw + cw * 24 + 6; H = top + ch * len(countries) + 4
    s = [f'<svg viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="Share of clicks by {clock} hour">']
    for h in range(0, 24, 3):
        s.append(f'<text class="ax" x="{lw + cw*h + cw/2}" y="15" text-anchor="middle">{h:02d}</text>')
    for i, k in enumerate(countries):
        hs = R[src][k]; t = sum(hs); mx = max(hs) / t; y = top + ch * i
        s.append(f'<text class="rl" x="{lw-10}" y="{y+ch/2+4}" text-anchor="end">{esc(k)}</text>')
        for h in range(24):
            sh = hs[h] / t; st = f's{min(6, 1 + int(sh / mx * 5.999))}'
            tip = f'{k} · {h:02d}:00–{h:02d}:59 {clock}|{100*sh:.1f}% of the country\'s clicks|{hs[h]:,} of {t:,} clicks'
            s.append(f'<g class="cell" tabindex="0" data-tip="{esc(tip)}"><rect class="{st}" x="{lw+cw*h+1}" y="{y+1}" width="{cw-2}" height="{ch-2}" rx="2"/></g>')
    s.append('</svg>'); return '\n'.join(s)

ACT = [k for k in COUNTRIES if sum(R['act_local'].get(k, [0])) >= 250][:14]

# recommendations: best 3h local window with >= 3 sends, judged against the country's most used window
recs = []
for k in COUNTRIES:
    avg, n, cells = cell_stats(k, 'local_hour')
    ok = [(j, c) for j, c in enumerate(cells) if c and c['n'] >= 4]
    if not ok: continue
    used = max(ok, key=lambda t: t[1]['n'])
    best = max(ok, key=lambda t: t[1]['idx'])
    j, c = best; lift = c['ctr'] / used[1]['ctr'] - 1
    tagree = c['tidx'] is None or c['tidx'] >= 1.05
    conf = ('Test first' if c['tidx'] is not None and c['tidx'] < .95 else
            'Moderate' if c['n'] >= 5 and used[1]['n'] >= 5 and lift >= .2 and tagree else
            'Weak' if lift >= .15 else 'Keep current')
    rest = [u for u in U if u['country'] == k and not (BINS[j][0] <= u['local_hour'] < BINS[j][1])]
    rest_ctr = sum(u['clickers'] for u in rest) / max(1, sum(u['delivered'] for u in rest))
    recs.append(dict(country=k, win=BINS[j], best=c, used=(used[0], used[1]), lift=lift, conf=conf, n=n, rest=rest_ctr))

def hq_window(k, a, b, when):
    o = offset_vs_hq(k, when); f = lambda h: f"{int((h - o) % 24):02d}:{'30' if (h - o) % 1 else '00'}"
    return f"{f(a)}–{f(b)}"
def utc_window(k, a, b):
    t = WINTER.replace(tzinfo=datetime.timezone.utc); o = t.astimezone(ZoneInfo(TZ[k])).utcoffset().total_seconds() / 3600
    f = lambda h: f"{int((h - o) % 24):02d}:{'30' if (h - o) % 1 else '00'}"
    return f"{f(a)}–{f(b)}Z"

RANK = {'Test first': 0, 'Keep current': 1, 'Weak': 2, 'Moderate': 3}
if os.environ.get('RECS_OUT'):
    json.dump({r['country']: {'win': list(r['win']), 'conf': r['conf'], 'lift': r['lift'],
               'used': BINS[r['used'][0]][0]} for r in recs}, open(os.environ['RECS_OUT'], 'w'))
ALT = json.load(open('data/recs-v4-nofast.json')) if os.path.exists('data/recs-v4-nofast.json') and not os.environ.get('RECS_OUT') else {}
for r in recs:
    a = ALT.get(r['country']); r['alt'] = a
    if a is None: continue
    same = tuple(a['win']) == tuple(r['win'])
    if not same or RANK.get(a['conf'], 0) < RANK.get(r['conf'], 0):
        r['conf'] = 'Test first' if not same and r['conf'] in ('Moderate', 'Weak') else min(r['conf'], a['conf'], key=lambda x: RANK.get(x, 0))
REC_BIN = {}; SIMPLE = []
for r in recs:
    j = BINS.index(r['win']); uj = r['used'][0]
    if r['conf'] == 'Moderate' and j != uj: st, b = 'move', j
    elif r['conf'] == 'Test first' or (r['conf'] == 'Weak' and j != uj): st, b = 'test', uj
    else: st, b = 'keep', uj
    if st != 'test': REC_BIN[r['country']] = b
    SIMPLE.append((r['country'], BINS[b], st, BINS[uj], r['lift']))
order = {'move': 0, 'keep': 1, 'test': 2}
SIMPLE.sort(key=lambda t: (order[t[2]], t[0]))
LAB = {'move': 'Move', 'keep': 'Keep', 'test': 'Testing'}
simple_rows = ''.join(
    f'<tr><th scope="row">{esc(k)}</th><td class="mono hq">{hq_window(k, a, b, WINTER)}</td><td class="mono">{a:02d}:00–{b:02d}:00</td>'
    f'<td><span class="chip {st}">{LAB[st]}</span></td><td>'
    + (f'from {u[0]:02d}:00–{u[1]:02d}:00 local, {100*lift:+.0f} % click rate' if st == 'move' else 'already the best window' if st == 'keep' else 'not settled, keep current timing')
    + '</td></tr>' for k, (a, b), st, u, lift in SIMPLE)
V1 = PROSE.get('v1_calls', {})
rec_rows = []
for r in recs:
    k = r['country']; a, b = r['win']; c = r['best']; uj, uc = r['used']
    ev = (f"{LBL[BINS.index(r['win'])]} local reads {pct(c['ctr'])} (n{c['n']}) against {pct(uc['ctr'])} (n{uc['n']}) "
          f"in the most used slot {LBL[uj]}." if BINS.index(r['win']) != uj else
          f"The most used slot {LBL[uj]} is already the best, {pct(c['ctr'])} (n{c['n']}) against {pct(r['rest'])} for every other window.")
    if c['tidx']: ev += f" Within the same email type it reads {c['tidx']:.2f}× the median."
    alt = r.get('alt')
    if alt and BINS.index(r['win']) != uj:
        ev += (f" Holds without the 10-second filter ({100*alt['lift']:+.0f} %)." if tuple(alt['win']) == tuple(r['win'])
               else f" Without the 10-second filter the best window is {alt['win'][0]:02d}–{alt['win'][1]:02d} instead, so this is not settled.")
    oc = cell_stats(k, 'local_hour', 'open')[2]; ob, ou = oc[BINS.index(r['win'])], oc[uj]
    if ob and ou and BINS.index(r['win']) != uj:
        ev += f" Opens {100*ob['ctr']:.1f} % against {100*ou['ctr']:.1f} %, click-to-open {pct(ob['cto'])} against {pct(ou['cto'])}."
    elif ob:
        ev += f" Opens {100*ob['ctr']:.1f} %, click-to-open {pct(ob['cto'])}."
    conf = r['conf'] if BINS.index(r['win']) != uj else 'Keep current'
    rec_rows.append(
        f'<tr><th scope="row">{esc(k)}</th><td class="mono">{a:02d}:00–{b:02d}:00</td>'
        f'<td class="mono hq">{hq_window(k, a, b, WINTER)}</td><td class="mono">{hq_window(k, a, b, SUMMER)}</td>'
        f'<td class="mono muted">{utc_window(k, a, b)}</td><td>{esc(V1.get(k, "–"))}</td>'
        f'<td><span class="conf c-{conf.split()[0].lower()}">{conf}</span></td><td>{esc(ev)}</td></tr>')

for k in COUNTRIES:
    if k not in {r['country'] for r in recs}:
        rec_rows.append(f'<tr><th scope="row">{esc(k)}</th><td class="mono">–</td><td class="mono hq">–</td><td class="mono">–</td><td class="mono muted">–</td>'
                        f'<td>{esc(V1.get(k, "–"))}</td><td><span class="conf c-no">No call</span></td><td>No 3-hour window has 4 or more sends yet.</td></tr>')
off_rows = ''.join(
    f'<tr><th scope="row">{esc(k)}</th><td class="mono">{TZ[k]}</td><td class="mono num">{fmt_off(offset_vs_hq(k, WINTER))}</td>'
    f'<td class="mono num">{fmt_off(offset_vs_hq(k, SUMMER))}</td><td class="mono">'
    f'{(datetime.datetime(2026,12,15,15,0,tzinfo=HQ)).astimezone(ZoneInfo(TZ[k])).strftime("%H:%M")}</td></tr>' for k in COUNTRIES)

_seq = {u['id']: i for i, u in enumerate(sorted({u['id']: u for u in U}.values(), key=lambda u: u['start']), 1)}
label = lambda u: f"{u['type']} #{_seq[u['id']]}"
night = sorted([u for u in U if (u['local_hour'] >= 22 or u['local_hour'] < 6) and not u['est']], key=lambda u: -u['delivered'])
night_rows = ''.join(
    f'<tr><td>{esc(u["country"])}</td><td class="mono">{u["start"][:10]}</td><td class="mono">{u["local_hour"]:02d}:{u["local_min"]:02d}</td>'
    f'<td class="mono hq">{u["hq_hour"]:02d}:{u["hq_min"]:02d}</td><td>{esc(label(u))}</td><td class="num">{int(u["delivered"]):,}</td>'
    f'<td class="num">{pct(u["ctr"])}</td></tr>' for u in night[:12])

SPOT = os.environ.get('SPOTLIGHT') or COUNTRIES[0]  # country shown send by send; default: most delivered
indo = sorted([u for u in U if u['country'] == SPOT], key=lambda u: u['start'])
indo_rows = ''.join(
    f'<tr{" class=\"rec\"" if 18 <= u["local_hour"] < 21 else ""}><td class="mono">{u["start"][:10]}</td><td class="mono">{u["local_hour"]:02d}:{u["local_min"]:02d}</td>'
    f'<td class="mono hq">{u["hq_hour"]:02d}:{u["hq_min"]:02d}</td><td>{esc(label(u))}</td><td>{esc(u["type"])}</td><td class="num">{int(u["delivered"]):,}</td>'
    f'<td class="num">{100*u["open_rate"]:.1f}%</td><td class="num">{pct(u["ctr"])}</td><td class="num">{pct(u["cto"]) if u["cto"] is not None else "–"}</td></tr>' for u in indo)
F = R['filtered']
single = [u for u in U if not u['est']]; multi = [u for u in U if u['est']]
VARS = dict(
    SVG_LOCAL=heat('local_hour', 'local time'), SVG_HQ=heat('hq_hour', 'HQ time'),
    OPEN_LOCAL=heat('local_hour', 'local time', 'open'), OPEN_HQ=heat('hq_hour', 'HQ time', 'open'),
    ACT_LOCAL=activity('act_local', 'local time', ACT), ACT_HQ=activity('act_hq', 'HQ time', ACT),
    RECS=''.join(rec_rows), SIMPLE=simple_rows, INDO=indo_rows, SPOT=esc(SPOT), INDO_N=str(len(indo)), INDO_D=f"{sum(u['delivered'] for u in indo)/1e6:.1f}M", OFFSETS=off_rows, NIGHT=night_rows,
    N_CAMPS=f"{R['campaigns_used']:,}", N_SINGLE=f"{len({u['id'] for u in single}):,}", N_MULTI=f"{len({u['id'] for u in multi}):,}",
    DELIV=f"{sum(u['delivered'] for u in U)/1e6:.1f}M", CLICKERS=f"{sum(u['clickers'] for u in U):,}",
    RAW=f"{F['raw']:,}", FAST=f"{F.get('fast',0):,}", FASTPCT=f"{100*F.get('fast',0)/F['raw']:.0f}", UNSUB=f"{F['unsub']:,}", BURST=f"{F.get('burst',0):,}",
    NIGHT_N=f"{len(night)}", NIGHT_D=f"{sum(u['delivered'] for u in night)/1e6:.1f}M",
    WITHIN=f"{100*statistics.median(R['within1h'][k] for k in ACT if k in R['within1h']):.0f}",
)
VARS.update({k: v for k, v in PROSE.items() if isinstance(v, str)})
T = open('page.tpl.html').read()
for k, v in VARS.items(): T = T.replace('{{' + k + '}}', v)
assert '{{' not in T, T[T.index('{{'):T.index('{{') + 40]
open(os.environ.get('OUT', 'send-time-optimization.html'), 'w').write(T)
print('ok', len(T), 'countries', len(COUNTRIES), 'recs', [(r['country'], r['win'], r['conf'], round(r['lift'], 2)) for r in recs])
