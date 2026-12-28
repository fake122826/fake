from pathlib import Path
import base64,json,os,subprocess,sys,time,urllib.request
R=Path(__file__).resolve().parent
env=os.environ.copy();env['MEMORY_ECHO_PORT']='8766'
p=subprocess.Popen([sys.executable,str(R/'server.py')],cwd=R,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def req(path,body=None):
    data=json.dumps(body,ensure_ascii=False).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8766'+path,data=data,headers={'Content-Type':'application/json'}),timeout=180) as f:return json.load(f)
try:
    for _ in range(45):
        try: st=req('/api/status');break
        except OSError:time.sleep(1)
    else:raise RuntimeError('test server not ready')
    assert st['avatar_fast']
    t=time.perf_counter();assert req('/api/avatar/prepare',{'consent':True})['ok']
    print('PREWARM_OK',round(time.perf_counter()-t,2),flush=True)
    pic=base64.b64encode((R/'vendor'/'Ditto'/'example'/'image.png').read_bytes()).decode()
    d={'text':'花香','archive':['花香满院'],'portrait':pic,'portrait_consent':True,'portrait_engine':'fast'}
    for i in (1,2):
        obj=req('/api/reply',d);assert obj['sources']==['U01']
        assert obj.get('video'),obj.get('video_error')
        b=base64.b64decode(obj['video']);assert b[4:8]==b'ftyp'
        print('FAST_HTTP_OK',i,obj['video_ms'],len(b),flush=True)
    h=req('/api/reply',{'text':'我刚才说了什么','history':[{'role':'user','content':'阳台种着茉莉花'}]})
    assert '阳台种着茉莉花' in h['reply'];print('HISTORY_HTTP_OK',flush=True)
    assert req('/api/avatar/stop',{})['ok'];print('WORKER_STOP_OK',flush=True)
    assert not list((R/'cache').glob('portrait-*'))
finally:
    try:req('/api/avatar/stop',{})
    except Exception:pass
    p.terminate();p.wait(timeout=10)
