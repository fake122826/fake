"""Optional portrait lab setup: downloads experimental third-party code and weights."""
from pathlib import Path
import os, shutil, subprocess, sys
from huggingface_hub import snapshot_download
ROOT=Path(__file__).resolve().parent
VENDOR=ROOT/'vendor'/'Ditto'
MODELS=ROOT/'models'/'ditto'
CACHE=ROOT/'cache'
COMMIT='c3e47eee2e626500017a0556b470d6d4182f85e8'
MODEL_REV='e4a2f60328ee7c32af585ac4b3cce299e4c8e254'
def run(*args):
    subprocess.run(args,cwd=ROOT,check=True)
def main():
    if '--accept-experimental-model-terms' not in sys.argv:
        print('Read THIRD_PARTY.md and upstream code, model and dataset terms first.')
        print('Only after confirming permission, pass --accept-experimental-model-terms.')
        return 2
    if not shutil.which('git') or not shutil.which('ffmpeg'):
        raise RuntimeError('Git and FFmpeg must be available on PATH.')
    import torch
    if not torch.cuda.is_available(): raise RuntimeError('CUDA GPU is required.')
    VENDOR.parent.mkdir(exist_ok=True); CACHE.mkdir(exist_ok=True)
    if not VENDOR.exists():
        run('git','clone','https://github.com/antgroup/ditto-talkinghead.git',str(VENDOR))
        run('git','-C',str(VENDOR),'checkout','--detach',COMMIT)
    actual=subprocess.check_output(['git','-C',str(VENDOR),'rev-parse','HEAD'],text=True).strip()
    if actual!=COMMIT: raise RuntimeError('Unexpected Ditto checkout; use the documented version.')
    run(sys.executable,'-m','pip','install','--target',str(ROOT/'ditto_deps'),'-r',str(ROOT/'requirements-portrait.txt'))
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    snapshot_download('digital-avatar/ditto-talkinghead',revision=MODEL_REV,local_dir=MODELS,allow_patterns=['ditto_pytorch/*','ditto_cfg/v0.4_hubert_cfg_pytorch.pkl'])
    # Smoke test the provider's fictional illustration and a locally generated neutral TTS sample.
    from server import speak
    wav=CACHE/'portrait_smoke.wav'; out=CACHE/'portrait_smoke.mp4'
    wav.write_bytes(speak('这是一段人工智能生成的测试声音。'))
    run(sys.executable,str(ROOT/'avatar_worker.py'),'--portrait',str(VENDOR/'example'/'image.png'),'--audio',str(wav),'--output',str(out))
    if not out.is_file() or out.stat().st_size<1000: raise RuntimeError('Portrait smoke test failed.')
    (CACHE/'avatar_verified.flag').write_text('Local synthetic test completed. Not real-time.',encoding='utf-8')
    return 0
if __name__=='__main__': sys.exit(main())
