import os,json,time,base64,urllib.request,urllib.error
B='https://api.eu.mailjet.com/v3/REST/'
AUTH='Basic '+base64.b64encode(os.environ['MAILJET_API_KEY'].encode()).decode()
def get(path,tries=6,timeout=120):
    for t in range(tries):
        try:
            req=urllib.request.Request(B+path,headers={'Authorization':AUTH})
            raw=urllib.request.urlopen(req,timeout=timeout).read().decode()
            if raw[:1]=='{': return json.loads(raw)
        except Exception as e: pass
        time.sleep(2*(t+1))
    return None
