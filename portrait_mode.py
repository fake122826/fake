"""Experimental, turn-based local portrait rendering. Not a real-time video call."""
from pathlib import Path
import base64, io, os, subprocess, sys, tempfile, wave
ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models'/'ditto'
from muse_service import MUSE, ready as muse_ready
def ready():
    return (ROOT/'cache'/'avatar_verified.flag').is_file() and (ROOT/'vendor'/'Ditto'/'stream_pipeline_offline.py').is_file() and (MODEL/'ditto_cfg'/'v0.4_hubert_cfg_pytorch.pkl').is_file() and (ROOT/'ditto_deps'/'mediapipe').is_dir()

def render_portrait(portrait,wav,engine="expressive"):
    """Input bytes are local. Temporary files are removed on normal exit."""
    if not ready(): raise ValueError('照片模式尚未安装或未通过本机验证')
    if len(portrait)>2_000_000 or not (portrait.startswith(b'\xff\xd8') or portrait.startswith(b'\x89PNG\r\n\x1a\n')):
        raise ValueError('只支持2MB以内的 JPG 或 PNG')
    with wave.open(io.BytesIO(wav),'rb') as w:
        if w.getnframes()/w.getframerate()>8:
            raise ValueError('当前实验仅支持8秒以内的回复音频')
    from PIL import Image, ImageOps
    with Image.open(io.BytesIO(portrait)) as src:
        if src.width*src.height>12_000_000: raise ValueError('照片尺寸过大')
        src=ImageOps.exif_transpose(src).convert('RGB')
        src.thumbnail((512,512))
        if min(src.size)<128: raise ValueError('照片尺寸太小')
        with tempfile.TemporaryDirectory(prefix='portrait-',dir=ROOT/'cache') as tmp:
            d=Path(tmp); image=d/'source.jpg'; audio=d/'speech.wav'; out=d/'avatar.mp4'; marked=d/'marked.mp4'
            src.save(image,'JPEG',quality=90)
            audio.write_bytes(wav)
            if engine=='fast':
                MUSE.render(d)
                if not out.is_file() or not 1000<=out.stat().st_size<=12_000_000:raise RuntimeError('快速视频输出无效')
                return out.read_bytes()
            MUSE.close()
            env=os.environ.copy(); env.update(PYTHONUTF8='1',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
            p=subprocess.run([sys.executable,str(ROOT/'avatar_worker.py'),'--portrait',str(image),'--audio',str(audio),'--output',str(out)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=240)
            if p.returncode or not out.is_file(): raise RuntimeError('照片驱动失败，请尝试清晰正脸照片')
            p=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(out),'-vf',"drawtext=text=AI GENERATED:fontcolor=white:fontsize=18:box=1:boxcolor=black@0.6:boxborderw=5:x=12:y=12",'-c:v','libx264','-preset','fast','-crf','25','-c:a','copy','-movflags','+faststart',str(marked)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=45)
            if p.returncode or not marked.is_file(): raise RuntimeError('AI标识处理失败')
            if marked.stat().st_size>12_000_000: raise RuntimeError('视频输出过大')
            return marked.read_bytes()


def stream_portrait(portrait,wav):
    if not muse_ready(): raise ValueError('快速模型尚未验证')
    if len(portrait)>2_000_000 or not (portrait.startswith(b'\xff\xd8') or portrait.startswith(b'\x89PNG\r\n\x1a\n')):
        raise ValueError('只支持2MB以内的 JPG 或 PNG')
    with wave.open(io.BytesIO(wav),'rb') as w:
        if w.getnframes()/w.getframerate()>8:
            raise ValueError('照片实验支持8秒以内的回复')
    from PIL import Image, ImageOps
    with Image.open(io.BytesIO(portrait)) as src:
        if src.width*src.height>12_000_000:raise ValueError('照片尺寸过大')
        src=ImageOps.exif_transpose(src).convert('RGB');src.thumbnail((512,512))
        if min(src.size)<128:raise ValueError('照片尺寸太小')
        with tempfile.TemporaryDirectory(prefix='portrait-',dir=ROOT/'cache') as tmp:
            d=Path(tmp);src.save(d/'source.jpg','JPEG',quality=90);(d/'speech.wav').write_bytes(wav)
            yield from MUSE.stream(d)
