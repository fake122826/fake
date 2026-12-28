"""Local experimental portrait renderer; runs in a separate Python process.

Only use a fictional portrait or a consenting adult's own photo and voice.
Model files are downloaded separately; this module never sends user media online.
"""
from pathlib import Path
import os, sys, argparse, ctypes, time
ROOT=Path(__file__).resolve().parent
DEPS=ROOT/'ditto_deps'
VENDOR=ROOT/'vendor'/'Ditto'
MODELS=ROOT/'models'/'ditto'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
if DEPS.exists():
    sys.path.insert(0,str(DEPS))
    capi=DEPS/'onnxruntime'/'capi'
    if os.name=='nt' and (capi/'onnxruntime.dll').is_file():
        _dll_dir=os.add_dll_directory(str(capi))
        _ort=ctypes.WinDLL(str(capi/'onnxruntime.dll'))
sys.path.insert(0,str(VENDOR))
def render(portrait,audio,output):
    import torch
    # Portable NumPy blend replacement avoids building upstream Cython on Windows.
    import types, numpy as np
    blend=types.ModuleType('core.utils.blend')
    def blend_images_cy(mask,foreground,background,result):
        m=mask[...,None].clip(0,1)
        result[:]=np.clip(m*foreground+(1-m)*background,0,255).astype(np.uint8)
    blend.blend_images_cy=blend_images_cy
    sys.modules['core.utils.blend']=blend
    from stream_pipeline_offline import StreamSDK
    from inference import run
    if not torch.cuda.is_available():
        raise RuntimeError('Experimental portrait rendering requires NVIDIA CUDA.')
    cfg=MODELS/'ditto_cfg'/'v0.4_hubert_cfg_pytorch.pkl'
    model=MODELS/'ditto_pytorch'
    # Keep auxiliary ONNX models on CPU; CUDA is reserved for PyTorch rendering.
    sdk=StreamSDK(str(cfg),str(model))
    started=time.perf_counter()
    run(sdk,str(audio),str(portrait),str(output),{
        'setup_kwargs':{'max_size':512,'sampling_timesteps':20},
    })
    if not Path(output).is_file() or Path(output).stat().st_size<1000:
        raise RuntimeError('Output video was not created.')
    print('RENDER_OK',round(time.perf_counter()-started,2),'seconds',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--portrait',type=Path,required=True)
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    render(a.portrait.resolve(),a.audio.resolve(),a.output.resolve())
