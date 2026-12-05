"""Country per clicker contact. Sources in order: earlier lookups, single-country campaign membership, ?country=XX in the clicked URL,
then /contactdata/{id}. Usage: python3 join_country.py multi[,none,negated] [max_lookups]"""
import sys, os, json, re, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from mj import get
classes = set(sys.argv[1].split(',')); cap = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
ISO = {'NG':'Nigeria','ID':'Indonesia','TH':'Thailand','ZA':'South Africa','MY':'Malaysia','JP':'Japan','KE':'Kenya','IN':'India','PK':'Pakistan',
       'GH':'Ghana','UG':'Uganda','VN':'Viet Nam','SG':'Singapore','MA':'Morocco','KR':'South Korea','PH':'Philippines','MX':'Mexico','IQ':'Iraq',
       'TZ':'Tanzania','RW':'Rwanda','ZM':'Zambia','ZW':'Zimbabwe','BW':'Botswana','CM':'Cameroon','ET':'Ethiopia','BN':'Brunei','TW':'Taiwan',
       'HK':'Hong Kong','BD':'Bangladesh','LK':'Sri Lanka','AE':'United Arab Emirates','EG':'Egypt','CO':'Colombia','PE':'Peru','BR':'Brazil'}
F = 'data/clicker-country.json'
cc = json.load(open(F)) if os.path.exists(F) else {}
camps = json.load(open('data/all-campaigns-v2.json'))
need = set()
for c in camps:
    fn = f"data/clicks/{c['id']}.json"
    if not os.path.exists(fn): continue
    rows = json.load(open(fn))
    for r in rows:
        cid = str(r['ContactID'])
        if c['cls'] == 'single': cc.setdefault(cid, c['countries'][0]); continue
        m = re.search(r'[?&]country=([A-Za-z]{2})', r.get('Url') or '')
        if m and m.group(1).upper() in ISO: cc.setdefault(cid, ISO[m.group(1).upper()])
        if c['cls'] in classes and (r.get('ClickedDelay') or 0) >= 10 and 'unsubscribe' not in (r.get('Url') or '').lower(): need.add(cid)
todo = [x for x in need if x not in cc][:cap]
print('need', len(need), 'known', len(need) - len([x for x in need if x not in cc]), 'lookups', len(todo), flush=True)
def look(cid):
    r = get(f'contactdata/{cid}', tries=4, timeout=40)
    if not r or not r.get('Data'): return cid, None
    d = {x['Name']: x['Value'] for x in r['Data'][0]['Data']}
    return cid, d.get('country') or ''
n = 0
with cf.ThreadPoolExecutor(5) as ex:
    for cid, k in ex.map(look, todo):
        if k is not None: cc[cid] = k
        n += 1
        if n % 1000 == 0: json.dump(cc, open(F, 'w')); print(n, flush=True)
json.dump(cc, open(F, 'w')); print('done', len(cc))
