"""Rebuild click rows for campaigns where clickstatistics 504s: list clicked messages (MessageStatus=4) in small pages,
then read /messagehistory per message for sent and click times. Usage: python3 pull_via_messages.py <campaignID> [...]"""
import sys, os, json, datetime, threading, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from mj import get
iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def one(cid):
    msgs = []; off = 0
    while True:
        r = get(f'message?Campaign={cid}&MessageStatus=4&Limit=200&Offset={off}', tries=8, timeout=90)
        if r is None: print(cid, 'list FAIL at', off, flush=True); return
        msgs += [(m['ID'], m['ContactID']) for m in r['Data']]
        if len(r['Data']) < 200: break
        off += 200
    print(cid, 'clicked messages', len(msgs), flush=True)
    rows = []; fails = 0
    def hist(m):
        r = get(f'messagehistory/{m[0]}', tries=6, timeout=40)
        if not r: return m, None
        ev = r['Data']; sent = next((e['EventAt'] for e in ev if e['EventType'] == 'sent'), None)
        return m, [(sent, e['EventAt']) for e in ev if e['EventType'] == 'clicked']
    with cf.ThreadPoolExecutor(6) as ex:
        for i, (m, cl) in enumerate(ex.map(hist, msgs), 1):
            if cl is None: fails += 1; continue
            for sent, at in cl:
                rows.append({'ClickedAt': iso(at), 'ClickedDelay': (at - sent) if sent else 999999, 'ContactID': m[1], 'MessageID': m[0], 'Url': '', 'src': 'messagehistory'})
            if i % 1000 == 0: print(cid, i, 'of', len(msgs), flush=True)
    json.dump(rows, open(f'data/clicks/{cid}.json', 'w'))
    print(cid, 'done rows', len(rows), 'history fails', fails, flush=True)
ids = [int(c) for c in sys.argv[1:] if not os.path.exists(f'data/clicks/{c}.json')]
with cf.ThreadPoolExecutor(int(os.environ.get('CAMP_PAR', '3'))) as ex: list(ex.map(one, ids))
print('all finished', flush=True)
