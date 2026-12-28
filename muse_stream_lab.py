"""Experimental progressive frame generator, isolated from the stable video mode."""
from muse_worker import Muse,face_crop,cv2,np,torch
from pathlib import Path
import time,base64
class StreamingMuse(Muse):
    @torch.inference_mode()
    def frames(self,portrait,audio,fps=12,batch=2):
        img=cv2.imread(str(portrait))
        if img is None:raise ValueError('Invalid portrait')
        h,w=img.shape[:2];s=min(1,512/max(h,w));w,h=max(2,int(w*s)//2*2),max(2,int(h*s)//2*2)
        img=cv2.resize(img,(w,h))
        x1,y1,x2,y2=face_crop(img)
        crop=cv2.resize(img[y1:y2,x1:x2],(256,256),interpolation=cv2.INTER_LANCZOS4)
        latent=self.vae.get_latents_for_unet(crop)
        feats,count=self.ap.get_audio_feature(str(audio),weight_dtype=self.dtype)
        chunks=self.ap.get_whisper_chunk(feats,self.device,self.dtype,self.whisper,count,fps=fps)
        yy,xx=np.mgrid[0:y2-y1,0:x2-x1].astype(np.float32)
        xx=(xx/(x2-x1)-.5)/.5;yy=yy/(y2-y1)
        mask=(np.clip((yy-.35)*14,0,1)*np.clip((1-np.abs(xx))*8,0,1)*np.clip((1-yy)*14,0,1))[...,None]
        ts=torch.tensor([0],device=self.device)
        for i in range(0,len(chunks),batch):
            a=self.pe(chunks[i:i+batch].to(self.device,dtype=self.dtype))
            lat=latent.repeat(len(a),1,1,1).to(dtype=self.dtype)
            pred=self.unet(lat,ts,encoder_hidden_states=a).sample
            out=self.vae.decode_latents(pred)
            for j,patch in enumerate(out):
                patch=cv2.resize(patch,(x2-x1,y2-y1))
                frame=img.copy()
                frame[y1:y2,x1:x2]=np.clip(patch.astype(np.float32)*mask+frame[y1:y2,x1:x2]*(1-mask),0,255).astype(np.uint8)
                cv2.rectangle(frame,(6,6),(150,32),(28,28,28),-1)
                cv2.putText(frame,'AI GENERATED',(12,25),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1,cv2.LINE_AA)
                ok,buf=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,78])
                if not ok:raise RuntimeError('JPEG encoding failed')
                yield {'index':i+j,'t':(i+j)/fps,'jpg':base64.b64encode(buf.tobytes()).decode('ascii')}
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    p=root/'vendor'/'Ditto'/'example'/'image.png';a=root/'synthetic_clone_test.wav'
    m=StreamingMuse()
    for turn in (1,2):
        start=time.perf_counter();n=0;size=0;first=None
        for f in m.frames(p,a):
            n+=1;size+=len(f['jpg'])
            if first is None:first=time.perf_counter()-start
        elapsed=time.perf_counter()-start
        print('STREAM_BENCH',turn,'first',round(first,3),'total',round(elapsed,3),'frames',n,'rate',round(n/elapsed,2),'base64_bytes',size,flush=True)
