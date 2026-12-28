"""Single-user local MuseTalk worker. Start on demand and keep model warm briefly."""
from pathlib import Path
import json, os, sys, time, subprocess, threading, queue, contextlib, atexit
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'cache'
MUSE_FLAG=CACHE/'muse_verified.flag'
def ready():
    return MUSE_FLAG.is_file() and (ROOT/'models'/'musetalk'/'musetalkV15'/'unet.pth').is_file() and (ROOT/'muse_deps'/'diffusers').is_dir()
def worker():
    # Only accept files inside the local per-request temp directory.
    with contextlib.redirect_stdout(sys.stderr):
        from muse_stream_lab import StreamingMuse
        engine=StreamingMuse()
    print(json.dumps({'ready':True}),flush=True)
    for line in sys.stdin:
        try:
            d=json.loads(line)
            base=Path(d['directory']).resolve()
            if not base.is_relative_to(CACHE.resolve()) or not base.name.startswith('portrait-'):
                raise ValueError('Unexpected private work directory')
            source=base/'source.jpg'; speech=base/'speech.wav'; output=base/'avatar.mp4'
            if d.get('stream') is True:
                for frame in engine.frames(source,speech,fps=12,batch=2):
                    print(json.dumps({'frame':frame}),flush=True)
            else:
                with contextlib.redirect_stdout(sys.stderr):
                    engine.generate(source,speech,output,fps=12,batch=4)
            print(json.dumps({'ok':True}),flush=True)
        except Exception as exc:
            print(type(exc).__name__,file=sys.stderr,flush=True)
            print(json.dumps({'ok':False,'error':'Portrait rendering failed'}),flush=True)

class LocalMuse:
    def __init__(self):
        self.process=None
        self.events=None
        self.lock=threading.RLock()
        self.timer=None
    @staticmethod
    def _read(proc,events):
        try:
            for line in proc.stdout:
                try:events.put(json.loads(line))
                except json.JSONDecodeError:continue
        finally:events.put({'error':'Worker exited'})
    def close(self):
        # Do not acquire render lock: this can cancel a waiting renderer.
        if self.timer:self.timer.cancel();self.timer=None
        p=self.process;self.process=None
        if p and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
    def _launch(self):
        self.close()
        env=os.environ.copy();env.update(PYTHONUTF8='1',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
        p=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--worker'],cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        q=queue.Queue();self.process=p;self.events=q
        threading.Thread(target=self._read,args=(p,q),daemon=True).start()
        msg=q.get(timeout=90)
        if not msg.get('ready'):raise RuntimeError('Local MuseTalk initialization failed')
    def prepare(self):
        if not ready():raise RuntimeError('MuseTalk not ready')
        with self.lock:
            if self.timer:self.timer.cancel();self.timer=None
            try:
                cold=not self.process or self.process.poll() is not None
                if cold:self._launch()
                self.timer=threading.Timer(180,self.close);self.timer.daemon=True;self.timer.start()
                return cold
            except Exception:
                self.close();raise
    def render(self,directory):
        if not ready():raise RuntimeError('MuseTalk has not passed the local smoke test')
        with self.lock:
            if self.timer:self.timer.cancel();self.timer=None
            try:
                if not self.process or self.process.poll() is not None:self._launch()
                p=self.process;q=self.events
                p.stdin.write(json.dumps({'directory':str(Path(directory).resolve())})+'\n');p.stdin.flush()
                msg=q.get(timeout=120)
                if not msg.get('ok'):raise RuntimeError('Local MuseTalk render failed')
                self.timer=threading.Timer(180,self.close);self.timer.daemon=True;self.timer.start()
            except Exception:
                self.close();raise
    def stream(self,directory):
        if not ready():raise RuntimeError('MuseTalk not ready')
        with self.lock:
            if self.timer:self.timer.cancel();self.timer=None
            ended=False
            try:
                if not self.process or self.process.poll() is not None:self._launch()
                p=self.process;q=self.events
                p.stdin.write(json.dumps({'directory':str(Path(directory).resolve()),'stream':True})+'\n');p.stdin.flush()
                while True:
                    msg=q.get(timeout=90)
                    if 'frame' in msg:yield msg['frame']
                    elif msg.get('ok'):ended=True;break
                    else:raise RuntimeError('Progressive portrait render failed')
                self.timer=threading.Timer(180,self.close);self.timer.daemon=True;self.timer.start()
            finally:
                if not ended:self.close()
MUSE=LocalMuse()
atexit.register(MUSE.close)
if __name__=='__main__' and '--worker' in sys.argv:worker()
