/* Local PCM voice-activity detector. No remote service and no storage. */
(function(root){
class UtteranceGate {
 constructor(rate, opts={}){
  this.rate=rate;this.startThreshold=opts.startThreshold??.022;this.stopThreshold=opts.stopThreshold??.012;
  this.preFrames=Math.round(rate*.25);this.silenceFrames=Math.round(rate*.7);this.minFrames=Math.round(rate*.3);this.maxFrames=Math.round(rate*12);this.reset();
 }
 reset(){this.pre=[];this.preLength=0;this.recording=false;this.blocks=[];this.frames=0;this.quiet=0;this.loud=0}
 push(samples){
  const data=Float32Array.from(samples);let sum=0;for(const n of data)sum+=n*n;const rms=Math.sqrt(sum/Math.max(1,data.length));let started=false,clip=null;
  if(!this.recording){
   this.pre.push(data);this.preLength+=data.length;
   while(this.pre.length>1&&this.preLength-this.pre[0].length>=this.preFrames){this.preLength-=this.pre.shift().length}
   this.loud=rms>=this.startThreshold?this.loud+data.length:0;
   if(this.loud>=this.rate*.10){this.recording=true;this.blocks=this.pre.slice();this.frames=this.preLength;this.pre=[];this.preLength=0;this.quiet=0;started=true}
   return {started,clip,rms};
  }
  this.blocks.push(data);this.frames+=data.length;this.quiet=rms<this.stopThreshold?this.quiet+data.length:0;
  if(this.quiet>=this.silenceFrames||this.frames>=this.maxFrames){
   if(this.frames-this.quiet>=this.minFrames){clip=new Float32Array(this.frames);let pos=0;for(const b of this.blocks){clip.set(b,pos);pos+=b.length}}
   this.reset()
  }
  return {started,clip,rms};
 }
}
function pcmWav(samples,rate){
 const b=new ArrayBuffer(44+samples.length*2),d=new DataView(b);
 function word(off,s){for(let i=0;i<s.length;i++)d.setUint8(off+i,s.charCodeAt(i))}
 word(0,'RIFF');d.setUint32(4,b.byteLength-8,true);word(8,'WAVE');word(12,'fmt ');d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,1,true);d.setUint32(24,rate,true);d.setUint32(28,rate*2,true);d.setUint16(32,2,true);d.setUint16(34,16,true);word(36,'data');d.setUint32(40,samples.length*2,true);
 for(let i=0;i<samples.length;i++){const v=Math.max(-1,Math.min(1,samples[i]));d.setInt16(44+i*2,v<0?v*32768:v*32767,true)}return b
}
const api={UtteranceGate,pcmWav};if(typeof module==='object'&&module.exports)module.exports=api;else root.MemoryEchoVAD=api;
})(typeof globalThis!=='undefined'?globalThis:this);
