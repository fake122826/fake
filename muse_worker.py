"""Local MuseTalk 1.5 benchmark, static portrait + fictional/synthetic speech.
Uses pretrained upstream components and a local MediaPipe crop, no network at runtime.
The face stays static apart from lip/face motion; this is not full head animation.
"""
from pathlib import Path
import argparse, os, sys, time, json, subprocess, tempfile
ROOT=Path(__file__).resolve().parent
for path in (ROOT/'ditto_deps',ROOT/'muse_deps',ROOT/'vendor'/'MuseTalk'):
    if path.is_dir():sys.path.insert(0,str(path))
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
import cv2,numpy as np,torch
from diffusers import UNet2DConditionModel
from musetalk.models.vae import VAE
from musetalk.models.unet import PositionalEncoding
from musetalk.utils.audio_processor import AudioProcessor
from transformers import WhisperModel
from mediapipe.tasks.python import vision,BaseOptions
import mediapipe as mp
P=ROOT/'models'/'musetalk'
def face_crop(img):
    h,w=img.shape[:2]
    task=ROOT/'models'/'ditto'/'ditto_pytorch'/'aux_models'/'face_landmarker.task'
    opts=vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(task)),num_faces=1)
    with vision.FaceLandmarker.create_from_options(opts) as d:
        result=d.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)))
    if not result.face_landmarks:raise ValueError('No face detected in portrait')
    xy=np.array([(l.x*w,l.y*h) for l in result.face_landmarks[0]])
    x1,x2=int(xy[:,0].min()),int(xy[:,0].max())
    chin=int(xy[:,1].max());center=int(xy[4,1]) - int((chin-int(xy[4,1]))*.15)
    y1=max(0,int(2*center-chin));y2=min(h,chin+max(8,int((chin-y1)*.08)))
    pad=max(4,int((x2-x1)*.04)); x1=max(0,x1-pad); x2=min(w,x2+pad)
    if min(x2-x1,y2-y1)<48:raise ValueError('Face too small')
    return x1,y1,x2,y2
class Muse:
    def __init__(self):
        if not torch.cuda.is_available():raise RuntimeError('CUDA required')
        self.device=torch.device('cuda')
        self.dtype=torch.float16
        model_json=P/'musetalkV15'/'musetalk.json'
        self.vae=VAE(model_path=str(P/'sd-vae'),use_float16=True)
        self.unet=UNet2DConditionModel.from_config(json.loads(model_json.read_text()))
        ckpt=torch.load(P/'musetalkV15'/'unet.pth',map_location='cpu',weights_only=True)
        self.unet.load_state_dict(ckpt);del ckpt
        self.unet.to(self.device,dtype=self.dtype).eval()
        self.vae.vae.eval()
        self.pe=PositionalEncoding(d_model=384).to(self.device,dtype=self.dtype).eval()
        self.ap=AudioProcessor(str(P/'whisper'))
        self.whisper=WhisperModel.from_pretrained(P/'whisper',local_files_only=True).to(self.device,dtype=self.dtype).eval()
    @torch.inference_mode()
    def generate(self,portrait,audio,output,fps=25,batch=2):
        t=time.perf_counter()
        img=cv2.imread(str(portrait))
        if img is None:raise ValueError('Invalid portrait')
        h,w=img.shape[:2];s=min(1,512/max(h,w))
        w,h=max(2,int(w*s)//2*2),max(2,int(h*s)//2*2)
        img=cv2.resize(img,(w,h))
        x1,y1,x2,y2=face_crop(img)
        crop=cv2.resize(img[y1:y2,x1:x2],(256,256),interpolation=cv2.INTER_LANCZOS4)
        latent=self.vae.get_latents_for_unet(crop)
        feats,count=self.ap.get_audio_feature(str(audio),weight_dtype=self.dtype)
        chunks=self.ap.get_whisper_chunk(feats,self.device,self.dtype,self.whisper,count,fps=fps)
        torch.cuda.synchronize()
        prepare=time.perf_counter()-t
        print('PREP',round(prepare,2),'frames',len(chunks),flush=True)
        yy,xx=np.mgrid[0:y2-y1,0:x2-x1].astype(np.float32)
        xx=(xx/(x2-x1)-.5)/.5;yy=yy/(y2-y1)
        # feather lower-face composite; do not modify eyes or surrounding hair.
        mask=np.clip((yy-.35)*14,0,1)*np.clip((1-np.abs(xx))*8,0,1)*np.clip((1-yy)*14,0,1)
        mask=mask[...,None]
        t0=time.perf_counter();n=0
        ts=torch.tensor([0],device=self.device)
        with tempfile.TemporaryDirectory(prefix='muse-',dir=Path(output).parent) as tmp:
            silent=Path(tmp)/'silent.mp4'
            enc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0','-an','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p',str(silent)],stdin=subprocess.PIPE)
            try:
                for i in range(0,len(chunks),batch):
                    a=self.pe(chunks[i:i+batch].to(self.device,dtype=self.dtype))
                    lat=latent.repeat(len(a),1,1,1).to(dtype=self.dtype)
                    pred=self.unet(lat,ts,encoder_hidden_states=a).sample
                    out=self.vae.decode_latents(pred)
                    for patch in out:
                        patch=cv2.resize(patch,(x2-x1,y2-y1))
                        frame=img.copy()
                        frame[y1:y2,x1:x2]=np.clip(patch.astype(np.float32)*mask+frame[y1:y2,x1:x2]*(1-mask),0,255).astype(np.uint8)
                        enc.stdin.write(frame.tobytes());n+=1
                    if i==0: print('FIRST_BATCH',round(time.perf_counter()-t0,2),flush=True)
            finally:
                enc.stdin.close();rc=enc.wait()
            if rc:raise RuntimeError('Video encoding failed')
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(silent),'-i',str(audio),'-vf','drawtext=text=AI GENERATED:fontcolor=white:fontsize=18:box=1:boxcolor=black@0.6:x=12:y=12','-c:v','libx264','-preset','fast','-c:a','aac','-shortest',str(output)],check=True)
        elapsed=time.perf_counter()-t0
        print('MUSE_OK',n,round(prepare,2),round(elapsed,2),round(n/elapsed,2),'fps',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--portrait',required=True,type=Path);p.add_argument('--audio',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--fps',default=25,type=int);p.add_argument('--batch',default=2,type=int)
    a=p.parse_args();start=time.perf_counter()
    m=Muse()
    print('MODEL_LOAD',round(time.perf_counter()-start,2),flush=True)
    m.generate(a.portrait,a.audio,a.output,a.fps,a.batch)
