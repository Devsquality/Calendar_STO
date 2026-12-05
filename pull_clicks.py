import sys,json,os,concurrent.futures as cf; sys.path.insert(0,os.path.dirname(__file__)); from mj import get
camps=json.load(open('data/all-campaigns-v2.json'))
todo=sorted([c for c in camps if c['clicked']>0 and not os.path.exists(f"data/clicks/{c['id']}.json")],key=lambda c:(c['cls'] not in ('single','multi'),c['clicked']))
print('todo',len(todo),flush=True)
def pull(c):
    rows=[];off=0
    while True:
        r=get(f"clickstatistics?CampaignID={c['id']}&Limit=200&Offset={off}",tries=6,timeout=90)
        if r is None: return c['id'],'FAIL',len(rows)
        rows+=r['Data']
        if len(r['Data'])<200: break
        off+=200
    json.dump(rows,open(f"data/clicks/{c['id']}.json.tmp",'w')); os.rename(f"data/clicks/{c['id']}.json.tmp",f"data/clicks/{c['id']}.json")
    return c['id'],'ok',len(rows)
done=0
with cf.ThreadPoolExecutor(5) as ex:
    for i,s,n in ex.map(pull,todo):
        done+=1
        if s!='ok' or done%50==0: print(done,i,s,n,flush=True)
print('finished',flush=True)
