from pathlib import Path
import os,sys,subprocess,urllib.request,json,time,base64
R=Path(__file__).resolve().parent
env=os.environ.copy();env['MEMORY_ECHO_PORT']='8766'
p=subprocess.Popen([sys.executable,str(R/'server.py')],cwd=R,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def request(path,body=None):
    b=json.dumps(body,ensure_ascii=False).encode() if body is not None else None
    return urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8766'+path,data=b,headers={'Content-Type':'application/json'}),timeout=180)
def read(path,body=None):
    with request(path,body) as f:return json.load(f)
try:
    for _ in range(45):
        try:st=read('/api/status');break
        except OSError:time.sleep(1)
    else:raise RuntimeError('Server not ready')
    assert st['avatar_stream']
    print('STREAM_PREPARE',read('/api/avatar/prepare',{'consent':True}),flush=True)
    pic=base64.b64encode((R/'vendor'/'Ditto'/'example'/'image.png').read_bytes()).decode()
    d={'text':'花香','archive':['花香满院'],'portrait':pic,'portrait_consent':True,'portrait_engine':'stream'}
    for i in (1,2):
        start=time.perf_counter();frames=0;first=None;audio=None;done=False
        with request('/api/stream',d) as f:
            for l in f:
                x=json.loads(l)
                if x['type']=='audio':
                    assert x['sources']==['U01'];assert base64.b64decode(x['audio']).startswith(b'RIFF');audio=round(time.perf_counter()-start,3)
                elif x['type']=='frame':
                    assert x['index']==frames;assert base64.b64decode(x['jpg']).startswith(b'\xff\xd8')
                    frames+=1
                    if first is None:first=round(time.perf_counter()-start,3);print('FIRST_FRAME',i,first,flush=True)
                elif x['type']=='done':done=True
                else:raise RuntimeError(x)
        assert done and frames>5
        print('STREAM_HTTP_OK',i,'audio',audio,'first',first,'elapsed',round(time.perf_counter()-start,3),'frames',frames,flush=True)
    with request('/api/stream',d) as f:
        for line in f:
            x=json.loads(line)
            if x.get('type')=='frame':
                assert read('/api/avatar/stop',{})['ok'];break
    for _ in range(30):
        if not list((R/'cache').glob('portrait-*')):break
        time.sleep(.25)
    assert not list((R/'cache').glob('portrait-*'))
    print('STREAM_CANCEL_AND_CLEANUP_OK',flush=True)
finally:
    try:read('/api/avatar/stop',{})
    except Exception:pass
    p.terminate();p.wait(timeout=10)
