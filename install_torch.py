from pathlib import Path
import subprocess,sys
mode=(sys.argv[1].lower() if len(sys.argv)>1 else '') or 'gpu'
if mode=='gpu-cn':
    # Shanghai Jiao Tong University mirror, exact CPython 3.11 Windows x64 and SHA-256 pins.
    base='https://mirror.sjtu.edu.cn/pytorch-wheels/cu130/'
    urls=[
        base+'torch-2.9.1%2Bcu130-cp311-cp311-win_amd64.whl#sha256=8db2814e63f2b365bda88526587ca75a6083a0b957a24b2b0d45ddc5ee350176',
        base+'torchvision-0.24.1%2Bcu130-cp311-cp311-win_amd64.whl#sha256=f564b9fdbc336ac187780931331fb4253f8511deae914dde12dca5bf17b3045f']
    args=['--index-url','https://pypi.tuna.tsinghua.edu.cn/simple',*urls]
elif mode in ('cpu','gpu'):
    index='https://download.pytorch.org/whl/'+('cpu' if mode=='cpu' else 'cu130')
    suffix='+cpu' if mode=='cpu' else '+cu130'
    args=['--index-url',index,'torch==2.9.1'+suffix,'torchvision==0.24.1'+suffix]
else:raise SystemExit('Use gpu, gpu-cn, or cpu.')
subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check',*args],check=True)
import torch
print('Installed Torch:',torch.__version__,'CUDA available:',torch.cuda.is_available())
