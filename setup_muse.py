"""Optional local fast portrait lab. Requires successful setup_portrait.py test first.

Review MuseTalk, HDTF, Whisper, VAE and MediaPipe licenses before enabling.
No model weights or user images are bundled or uploaded.
"""
from pathlib import Path
import os, subprocess, sys
from huggingface_hub import snapshot_download
ROOT=Path(__file__).resolve().parent
VENDOR=ROOT/'vendor'/'MuseTalk'
MODELS=ROOT/'models'/'musetalk'
CACHE=ROOT/'cache'
COMMIT='69963839c0cdb66f63a6530c98a329dc3015138b'
SPECS=[
('TMElyralab/MuseTalk','b32b9e5e6dcb70f4c9206ca35d094a6e9eec5975',MODELS,['musetalkV15/musetalk.json','musetalkV15/unet.pth']),
('stabilityai/sd-vae-ft-mse','31f26fdeee1355a5c34592e401dd41e45d25a493',MODELS/'sd-vae',['config.json','diffusion_pytorch_model.safetensors']),
('openai/whisper-tiny','169d4a4341b33bc18d8881c4b69c2e104e1cc0af',MODELS/'whisper',['config.json','model.safetensors','preprocessor_config.json','generation_config.json']),
]
def run(*a):subprocess.run(a,cwd=ROOT,check=True)
def main():
    if '--accept-research-terms' not in sys.argv:
        print('Read the upstream licenses and THIRD_PARTY.md; fast weights not approved for commercial deployment. Pass --accept-research-terms only after review.')
        return 2
    if not (CACHE/'avatar_verified.flag').is_file():raise RuntimeError('Run and verify the optional portrait installation first.')
    if not VENDOR.exists():
        run('git','clone','https://github.com/TMElyralab/MuseTalk.git',str(VENDOR))
        run('git','-C',str(VENDOR),'checkout','--detach',COMMIT)
    if subprocess.check_output(['git','-C',str(VENDOR),'rev-parse','HEAD'],text=True).strip()!=COMMIT:
        raise RuntimeError('Unexpected MuseTalk checkout')
    run(sys.executable,'-m','pip','install','--target',str(ROOT/'muse_deps'),'--no-deps','diffusers==0.36.0','accelerate==1.12.0')
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    for repo,rev,dest,files in SPECS:
        snapshot_download(repo,revision=rev,local_dir=dest,allow_patterns=files)
    from server import speak
    wav=CACHE/'muse_smoke.wav';out=CACHE/'muse_smoke.mp4'
    wav.write_bytes(speak('这是一段人工智能测试语音。'))
    run(sys.executable,str(ROOT/'muse_worker.py'),'--portrait',str(ROOT/'vendor'/'Ditto'/'example'/'image.png'),'--audio',str(wav),'--output',str(out),'--fps','12','--batch','4')
    if not out.is_file() or out.stat().st_size<1000:raise RuntimeError('Fast portrait test failed')
    (CACHE/'muse_verified.flag').write_text('Fictional sample test passed; turn-based, not streaming.',encoding='utf-8')
    return 0
if __name__=='__main__':sys.exit(main())
