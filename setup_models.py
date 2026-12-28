"""Download pinned, separately licensed local models. No user media is used."""
import hashlib, os, shutil, tarfile, urllib.request, sys
from pathlib import Path
from huggingface_hub import snapshot_download
ROOT=Path(__file__).resolve().parent
MODELS=ROOT/'models'
MODELS.mkdir(exist_ok=True)
BASE='https://github.com/k2-fsa/sherpa-onnx/releases/download/'
SPECS=[
('asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2','sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2','7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e','sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/model.int8.onnx'),
('tts-models/vits-icefall-zh-aishell3.tar.bz2','vits-icefall-zh-aishell3.tar.bz2','ab468db3a3308cdd861495e0db2f25d79418a0c00639f74944c7cdf5dd8c6ec1','vits-icefall-zh-aishell3/model.onnx'),
('tts-models/sherpa-onnx-zipvoice-distill-int8-zh-en-emilia.tar.bz2','zipvoice.tar.bz2','77219c8b40f4ee8d73a7f902305ff6c1128ef9b54461c41b4ca6ed890b6c2803','sherpa-onnx-zipvoice-distill-int8-zh-en-emilia/decoder.int8.onnx'),
('vocoder-models/vocos_24khz.onnx','vocos_24khz.onnx','bcb3b970e384161c4d634f0bb9e999ff1c471b34c9bc0b1049a5014065ed3cc0',None),
]
def verify(path,expected):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()==expected
def fetch(url,path,expected):
    if path.is_file() and verify(path,expected): return
    tmp=path.with_suffix(path.suffix+'.part')
    print('Downloading',path.name,flush=True)
    with urllib.request.urlopen(url,timeout=120) as r,tmp.open('wb') as f:
        shutil.copyfileobj(r,f)
    if not verify(tmp,expected): raise RuntimeError('SHA-256 mismatch: '+path.name)
    tmp.replace(path)
def extract(path):
    with tarfile.open(path,'r:bz2') as t:
        for m in t:
            target=(MODELS/m.name).resolve()
            if not target.is_relative_to(MODELS.resolve()): raise RuntimeError('Unsafe path')
            if m.isdir(): target.mkdir(parents=True,exist_ok=True)
            elif m.isreg():
                target.parent.mkdir(parents=True,exist_ok=True)
                with t.extractfile(m) as src,target.open('wb') as dest: shutil.copyfileobj(src,dest)
            else: raise RuntimeError('Unexpected archive entry type')
if __name__=='__main__':
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    q=MODELS/'qwen'
    expected='fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe'
    essentials=['config.json','generation_config.json','merges.txt','tokenizer_config.json','tokenizer.json','vocab.json']
    if not all((q/name).is_file() for name in essentials) or not (q/'model.safetensors').is_file() or not verify(q/'model.safetensors',expected):
        snapshot_download('Qwen/Qwen2.5-0.5B-Instruct',revision='7ae557604adf67be50417f59c2c2f167def9a775',local_dir=q,allow_patterns=['*.json','*.safetensors','merges.txt','vocab.json','LICENSE','README.md'])
    if not verify(q/'model.safetensors',expected):raise RuntimeError('Qwen checkpoint SHA-256 mismatch')
    print('Verified Qwen checkpoint SHA-256.',flush=True)
    for url,name,sha,marker in SPECS:
        if name in ("zipvoice.tar.bz2","vocos_24khz.onnx") and "--voice-research-noncommercial" not in sys.argv:
            print("Skipping optional research-only voice clone model:",name);continue
        path=MODELS/name
        fetch(BASE+url,path,sha)
        if marker and not (MODELS/marker).is_file(): extract(path)
    print('Core local models ready.')
