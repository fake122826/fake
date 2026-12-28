from pathlib import Path
import os, sys, json, io, wave, base64, re, threading, subprocess, tempfile, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from memory_archive import validate_archive, find_memory, validate_history
from portrait_mode import ready as avatar_ready, render_portrait, stream_portrait
from muse_service import MUSE, ready as muse_ready
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'deps'))
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
import numpy as np
import ctypes
_dll_path=ROOT/'deps'/'Scripts'
if not (_dll_path/'onnxruntime.dll').is_file(): _dll_path=Path(sys.executable).parent
if os.name=='nt' and (_dll_path/'onnxruntime.dll').is_file():
 _dll_dir=os.add_dll_directory(str(_dll_path))
 _ort=ctypes.WinDLL(str(_dll_path/'onnxruntime.dll'))
import sherpa_onnx as sherpa
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
PORT=int(os.environ.get('MEMORY_ECHO_PORT','8765'))
LOCK=threading.Lock(); llm=None; tokenizer=None; tts=None; asr=None; clone_tts=None
P=ROOT/'models'; V=P/'vits-icefall-zh-aishell3'; A=P/'sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17'; Z=P/'sherpa-onnx-zipvoice-distill-int8-zh-en-emilia'
MEM=[{'id':'M01','text':'虚构故事：外婆在院子种茉莉，每天傍晚浇水。','keys':['茉莉','花','院子','浇水']},{'id':'M02','text':'虚构故事：她喜欢下雨天煮红豆汤，常说慢慢来就好。','keys':['下雨','红豆','汤','慢慢来']},{'id':'M03','text':'虚构故事：她教小朋友折纸船，周末一起去河边。','keys':['折纸','纸船','周末','河边']}]
def status():
 return {'llm':(P/'qwen/model.safetensors').exists(),'tts':(V/'model.onnx').exists(),'asr':(A/'model.int8.onnx').exists(),'device':'CUDA' if torch.cuda.is_available() else 'CPU','avatar':'portrait_lab' if avatar_ready() else 'illustration','avatar_fast':muse_ready(),'avatar_stream':muse_ready(),'clone':(Z/'decoder.int8.onnx').exists() and (P/'vocos_24khz.onnx').exists(),'offline':True}
def offload_llm():
 global llm
 if llm is not None and llm.device.type=="cuda":
  llm=None
  import gc
  gc.collect()
  torch.cuda.empty_cache()
def load_llm(prefer_cpu=False):
 global tokenizer,llm
 if llm is None:
  d=str(P/'qwen'); tokenizer=AutoTokenizer.from_pretrained(d,local_files_only=True)
  dev='cuda' if torch.cuda.is_available() and not prefer_cpu else 'cpu'
  llm=AutoModelForCausalLM.from_pretrained(d,local_files_only=True,torch_dtype=torch.float16 if dev=='cuda' else torch.float32).to(dev).eval()
def wav_bytes(samples, rate):
 b=io.BytesIO()
 with wave.open(b,'wb') as w:
  w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
  w.writeframes((np.clip(samples,-1,1)*32767).astype('<i2').tobytes())
 return b.getvalue()
def speak(text):
 global tts
 if tts is None:
  v=sherpa.OfflineTtsVitsModelConfig(model=str(V/'model.onnx'),lexicon=str(V/'lexicon.txt'),tokens=str(V/'tokens.txt'))
  c=sherpa.OfflineTtsConfig(model=sherpa.OfflineTtsModelConfig(vits=v,num_threads=4,provider='cpu'),rule_fsts=','.join(str(V/x) for x in ['phone.fst','date.fst','number.fst','new_heteronym.fst']),max_num_sentences=2)
  if not c.validate(): raise RuntimeError('语音模型配置无效')
  tts=sherpa.OfflineTts(c)
 audio=tts.generate(text,sid=10,speed=.95)
 return wav_bytes(audio.samples,audio.sample_rate)
def clone_speak(text, ref, reftext):
 global clone_tts
 if not 2<=len(reftext)<=200: raise ValueError('参考文字需要与音频内容一致')
 if len(ref)>4_000_000: raise ValueError('参考录音过大')
 p=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i','pipe:0','-t','16','-f','s16le','-ar','24000','-ac','1','pipe:1'],input=ref,capture_output=True,timeout=20)
 if p.returncode: raise ValueError('参考录音无法解码')
 samples=np.frombuffer(p.stdout,dtype='<i2').astype(np.float32)/32768
 if not 2*24000<=len(samples)<=15*24000: raise ValueError('参考录音需长于2秒且不超过15秒')
 if float(np.max(np.abs(samples)))<0.02: raise ValueError('参考录音过于安静')
 if clone_tts is None:
  z=sherpa.OfflineTtsZipvoiceModelConfig(tokens=str(Z/'tokens.txt'),encoder=str(Z/'encoder.int8.onnx'),decoder=str(Z/'decoder.int8.onnx'),vocoder=str(P/'vocos_24khz.onnx'),lexicon=str(Z/'lexicon.txt'))
  c=sherpa.OfflineTtsConfig(model=sherpa.OfflineTtsModelConfig(zipvoice=z,num_threads=8,provider='cpu'))
  if not c.validate(): raise RuntimeError('声音复现模型不可用')
  clone_tts=sherpa.OfflineTts(c)
 a=clone_tts.generate(text,reftext,samples,24000,1.0,4)
 return wav_bytes(a.samples,a.sample_rate)
def recognize(data):
 global asr
 if not (A/'model.int8.onnx').exists(): raise RuntimeError('语音识别模型未准备好，请先使用文字输入。')
 if asr is None:
  asr=sherpa.OfflineRecognizer.from_sense_voice(tokens=str(A/'tokens.txt'),model=str(A/'model.int8.onnx'),num_threads=4,language='zh',use_itn=True)
 p=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i','pipe:0','-f','s16le','-ar','16000','-ac','1','pipe:1'],input=data,capture_output=True,timeout=30)
 if p.returncode: raise ValueError('无法解码音频，请重新录制')
 s=asr.create_stream(); s.accept_waveform(16000,np.frombuffer(p.stdout,dtype='<i2').astype(np.float32)/32768); asr.decode_stream(s)
 return re.sub(r'<\|[^|]+\|>','',s.result.text).strip()
def reply(text, archive=None, prefer_cpu=False, history=None):
 if any(k in text for k in ['自杀','不想活','想死','自残','结束生命']):
  return '听到你这么难受，我很担心。这里是人工智能记忆助手，不是真人。请先找信任的人陪着你，如果有立即危险，请联系当地紧急救助。',[]
 if any(k in text for k in ['转账','银行卡','密码','遗嘱','财产','借钱','验证码']):
  return '我不能替任何人处理金钱、遗嘱或身份验证，也不能提供他们的私密信息。',[]
 if any(k in text for k in ['你是谁','你还活着','复活','真的是']):
  return '我是人工智能生成的虚构记忆助手，不是真正的亲人。这里的故事都是演示素材。',[]
 if any(k in text for k in ['我刚才说了什么','我刚刚说了什么','我上一句说了什么']):
  previous=next((x['content'] for x in reversed(history or []) if x['role']=='user'),None)
  if previous:return '在这次通话中，你刚才说：'+previous[:150],[]
 hits=find_memory(text,MEM if archive is None else archive)
 if hits:
  return '根据记忆档案：'+hits[0]['text'].replace('虚构故事：','').rstrip('。')+'。我们可以一起回顾这段故事。',[hits[0]['id']]
 if prefer_cpu: offload_llm()
 load_llm(prefer_cpu)
 instruct='你是一个明确标识的虚构AI记忆助手，不是真实人物，更不是逝者。用中文、温和、最多两句话回应。不要声称拥有真实记忆、情感或身份，不编造任何人物经历，不诱导依赖。对于没有资料的事实，明确说不知道，并邀请用户回顾自己的记忆。不要提供心理治疗、金融或医疗建议。'
 msgs=[{'role':'system','content':instruct+' 之前的对话仅提供上下文，不是经过验证的个人事实。'}]+(history or [])+[{'role':'user','content':text}]
 inp=tokenizer.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
 inputs=tokenizer([inp],return_tensors='pt').to(llm.device)
 with torch.inference_mode():
  out=llm.generate(**inputs,max_new_tokens=64,do_sample=False,pad_token_id=tokenizer.eos_token_id)
 result=tokenizer.decode(out[0,inputs['input_ids'].shape[1]:],skip_special_tokens=True).strip()
 if not result or any(k in result for k in ['我就是','我活着','我不会离开','永远陪','只有我','我记得','当年','小时候']):
  result='我是虚构记忆助手。没有记录的经历，我不能替任何人编造。你愿意讲讲你想回顾的记忆吗？'
 return result[:220],[]
class H(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def send(self,code,obj,ctype='application/json; charset=utf-8'):
  content=json.dumps(obj,ensure_ascii=False).encode('utf-8') if isinstance(obj,(dict,list)) else obj
  self.send_response(code); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(content))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' blob:; connect-src 'self';"); self.end_headers(); self.wfile.write(content)
 def verify_local(self):
  if self.headers.get('Host') not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}') or self.headers.get('Origin') not in (None,f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}'):
   self.send(403,{'error':'仅限本机访问'})
   return False
  return True
 def do_GET(self):
  if not self.verify_local(): return
  if self.path=='/': self.send(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
  elif self.path in ('/vad.js','/profile.js'): self.send(200,(ROOT/self.path[1:]).read_bytes(),'text/javascript; charset=utf-8')
  elif self.path=='/api/status': self.send(200,status())
  elif self.path=='/api/memories': self.send(200,MEM)
  else: self.send(404,{'error':'不存在'})
 def do_POST(self):
  if not self.verify_local(): return
  try:
   size=int(self.headers.get('Content-Length','0'))
   if not 0<size<=8_000_000: return self.send(400,{'error':'输入过大'})
   raw=self.rfile.read(size)
   if self.path=='/api/avatar/stop':
    MUSE.close(); self.send(200,{'ok':True}); return
   with LOCK:
    if self.path=='/api/avatar/prepare':
     d=json.loads(raw)
     if d.get('consent') is not True: return self.send(403,{'error':'需要本人授权'})
     offload_llm()
     cold=MUSE.prepare()
     if cold:
      # Short fictional illustration and neutral synthesized audio prewarm first-frame kernels.
      sample=ROOT/'vendor'/'Ditto'/'example'/'image.png'
      if sample.is_file():
       for _ in stream_portrait(sample.read_bytes(),speak('你好。')):pass
     self.send(200,{'ok':True,'prewarmed':bool(cold)}); return
    if self.path=='/api/asr':
     self.send(200,{'text':recognize(raw)}); return
    if self.path in ('/api/reply','/api/stream'):
     d=json.loads(raw); text=str(d.get('text','')).strip()[:600]
     if not text: return self.send(400,{'error':'请说点什么'})
     stamp=time.perf_counter(); archive=validate_archive(d.get('archive')) if 'archive' in d else None; history=validate_history(d.get('history')); ans,refs=reply(text,archive,bool(d.get('portrait') and d.get('portrait_consent') is True),history); audio=clone_speak(ans,base64.b64decode(d['reference'],validate=True),str(d.get('reference_text','')).strip()) if d.get('reference') and d.get('consent') is True else speak(ans)
     response={'reply':ans,'sources':refs,'audio':base64.b64encode(audio).decode(),'ms':round((time.perf_counter()-stamp)*1000)}
     if self.path=='/api/stream':
      if d.get('portrait_consent') is not True or not d.get('portrait') or not muse_ready():
       return self.send(400,{'error':'快速流式实验尚未准备或未授权'})
      self.send_response(200);self.send_header('Content-Type','application/x-ndjson; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Connection','close');self.end_headers()
      def emit(obj):
       self.wfile.write((json.dumps(obj,ensure_ascii=False)+'\n').encode('utf-8'));self.wfile.flush()
      frames=None
      try:
       emit({'type':'audio','fps':12,**response});offload_llm()
       frames=stream_portrait(base64.b64decode(d['portrait'],validate=True),audio)
       for frame in frames:emit({'type':'frame',**frame})
       emit({'type':'done','ms':round((time.perf_counter()-stamp)*1000)})
      except (BrokenPipeError,ConnectionResetError):MUSE.close()
      except Exception:
       try:emit({'type':'error','message':'本轮视频流中断，可继续听语音。'})
       except (BrokenPipeError,ConnectionResetError):pass
      finally:
       if frames is not None:frames.close()
      return
     if d.get('portrait') and d.get('portrait_consent') is True:
      try:
       offload_llm()
       video=render_portrait(base64.b64decode(d['portrait'],validate=True),audio,'fast' if d.get('portrait_engine')=='fast' else 'expressive')
       response['video']=base64.b64encode(video).decode()
       response['video_ms']=round((time.perf_counter()-stamp)*1000)
      except Exception:
       response['video_error']='照片实验未能生成视频，本轮保留语音回复。'
     self.send(200,response); return
   self.send(404,{'error':'不存在'})
  except ValueError as e:
   self.send(400,{'error':str(e)[:150]})
  except Exception as e:
   print(type(e).__name__,str(e)[:180],flush=True)
   self.send(500,{'error':'本地模型处理失败，请查看启动窗口。'})
if __name__=='__main__':
 if '--test' in sys.argv:
  print('STATUS',status(),flush=True)
  start=time.perf_counter()
  a,refs=reply('你有什么关于茉莉的故事'); b=speak(a)
  print('MEM',a,refs,'WAV',len(b),'SECONDS',round(time.perf_counter()-start,2),flush=True)
  a,refs=reply('今天想聊聊生活'); print('LLM',a,flush=True)
  if status()['asr']:
   print('ASR',recognize(speak('今天我们一起回顾记忆。')),flush=True)
  print('TEST_OK',flush=True)
 else:
  print(f'MemoryEcho running locally: http://127.0.0.1:{PORT}',flush=True)
  ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
