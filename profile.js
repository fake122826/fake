/* Encrypted, user-initiated local memory archive. No photos, audio, or network access. */
(function(root){
const encoder=new TextEncoder(),decoder=new TextDecoder(),ITER=250000;
function cryptoAPI(){if(!root.crypto?.subtle)throw new Error('浏览器不支持本地加密');return root.crypto}
function b64(bytes){let s='';for(let i=0;i<bytes.length;i++)s+=String.fromCharCode(bytes[i]);return btoa(s)}
function unb64(s){return Uint8Array.from(atob(s),c=>c.charCodeAt(0))}
function clean(items){if(!Array.isArray(items)||items.length>20||items.some(x=>typeof x!=='string'||!x.trim()||x.length>300))throw new Error('记忆格式无效');return items.map(s=>s.trim())}
async function key(password,salt,usage){
 if(typeof password!=='string'||password.length<8||password.length>128)throw new Error('请输入8–128位档案密码');
 const c=cryptoAPI(),raw=await c.subtle.importKey('raw',encoder.encode(password),'PBKDF2',false,['deriveKey']);
 return c.subtle.deriveKey({name:'PBKDF2',salt,iterations:ITER,hash:'SHA-256'},raw,{name:'AES-GCM',length:256},false,[usage])
}
async function seal(items,password){
 const c=cryptoAPI(),salt=c.getRandomValues(new Uint8Array(16)),iv=c.getRandomValues(new Uint8Array(12));
 const k=await key(password,salt,'encrypt'),data=encoder.encode(JSON.stringify({memories:clean(items)}));
 const ct=await c.subtle.encrypt({name:'AES-GCM',iv,additionalData:encoder.encode('MemoryEcho-archive-v1')},k,data);
 return JSON.stringify({format:'MemoryEcho-archive',version:1,algorithm:'AES-256-GCM',kdf:'PBKDF2-SHA256',iterations:ITER,salt:b64(salt),iv:b64(iv),ciphertext:b64(new Uint8Array(ct))})
}
async function open(text,password){
 if(typeof text!=='string'||text.length>100000)throw new Error('档案文件过大或格式无效');
 try{
  const e=JSON.parse(text);if(e.format!=='MemoryEcho-archive'||e.version!==1||e.iterations!==ITER||e.algorithm!=='AES-256-GCM'||e.kdf!=='PBKDF2-SHA256')throw Error();
  const salt=unb64(e.salt),iv=unb64(e.iv),ct=unb64(e.ciphertext);if(salt.length!==16||iv.length!==12||ct.length<16)throw Error();
  const k=await key(password,salt,'decrypt'),pt=await cryptoAPI().subtle.decrypt({name:'AES-GCM',iv,additionalData:encoder.encode('MemoryEcho-archive-v1')},k,ct);
  return clean(JSON.parse(decoder.decode(pt)).memories)
 }catch(e){throw new Error('密码错误、文件损坏或版本不受支持')}
}
const api={seal,open};if(typeof module==='object'&&module.exports)module.exports=api;else root.MemoryEchoArchive=api;
})(globalThis)
