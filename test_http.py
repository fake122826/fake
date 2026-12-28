from pathlib import Path
import subprocess,sys,time,json,urllib.request,urllib.error,base64
HERE=Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,str(HERE/'server.py')],cwd=HERE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
def get(path,body=None,headers={}):
    r=urllib.request.Request('http://127.0.0.1:8765'+path,data=body,headers=headers)
    with urllib.request.urlopen(r,timeout=90) as f: return f.status,f.read()
try:
    for _ in range(45):
        try: assert get('/api/status')[0]==200;break
        except OSError: time.sleep(1)
    else: raise RuntimeError('server failed to start')
    assert 'fake' in get('/')[1].decode()
    d={'text':'院子里的茉莉花','archive':['院子里种了茉莉花'] }
    status,data=get('/api/reply',json.dumps(d,ensure_ascii=False).encode(),{'Content-Type':'application/json'})
    obj=json.loads(data)
    assert status==200 and obj['sources']==['U01'] and base64.b64decode(obj['audio']).startswith(b'RIFF')
    for headers in [{'Origin':'https://example.com'},{'Host':'example.com'}]:
        try: get('/api/status',headers=headers);raise AssertionError('untrusted request accepted')
        except urllib.error.HTTPError as e: assert e.code==403
    print('HTTP_TEST_OK',obj['sources'],obj['ms'],flush=True)
finally:
    p.terminate()
    p.wait(timeout=10)
