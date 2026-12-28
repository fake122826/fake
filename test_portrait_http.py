import base64,json,subprocess,sys,time,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,str(R/'server.py')],cwd=R,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def req(path,body=None):
    data=json.dumps(body,ensure_ascii=False).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8765'+path,data=data,headers={'Content-Type':'application/json'}),timeout=320) as f: return json.load(f)
try:
    for _ in range(45):
        try: st=req('/api/status');break
        except OSError: time.sleep(1)
    else: raise RuntimeError('server failed to start')
    assert st['avatar']=='portrait_lab'
    # Use the provider's fictional sample, not any real user's image.
    picture=base64.b64encode((R/'vendor'/'Ditto'/'example'/'image.png').read_bytes()).decode()
    obj=req('/api/reply',{'text':'花香','archive':['花香满院'],'portrait':picture,'portrait_consent':True})
    assert obj.get('sources')==['U01'],obj.get('sources')
    assert obj.get('video'),obj.get('video_error')
    b=base64.b64decode(obj['video'])
    assert b[4:8]==b'ftyp'
    assert not list((R/'cache').glob('portrait-*'))
    print('PORTRAIT_HTTP_OK',len(b),obj['video_ms'],flush=True)
finally:
    p.terminate();p.wait(timeout=10)
