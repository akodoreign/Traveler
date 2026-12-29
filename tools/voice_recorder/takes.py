"""takes.py : the doubtful (and missing) lines, eight takes each; keeps the one nearest the character's own pitch and pace"""
import sys,json,os,re,torch,numpy as np; sys.argv=["x"]; sys.path.insert(0,"E:/AI/voices")
import synth_vox as S; import vox_batch as vb
from voxcpm import VoxCPM
O=S.V+"out_vox/"; w=S.busy()
if w: print("waiting:",w); sys.exit(3)
H=json.load(open(O+"heard.json",encoding="utf8")); now=[h for k,h in H.items() if os.path.exists(O+h["id"]+".ogg")]
mid={v:np.median([h["pitch"] for h in now if h["voice"]==v and h["pitch"]]) for v in {h["voice"] for h in now}}
D=set(json.load(open(O+"doubtful.json"))); L=[json.loads(x) for x in open(S.V+"vox_lines.jsonl",encoding="utf8")]
L=[l for l in L if l["id"] in D or not os.path.exists(O+l["id"]+".ogg")]
torch.cuda.set_per_process_memory_fraction(.72); torch.set_grad_enabled(False)
m=VoxCPM.from_pretrained("E:/AI/voices/voxcpm/weights",load_denoiser=False,optimize=False).tts_model; sr=m.sample_rate
def pitch(x):
    q=[]
    for f in x[:len(x)//2048*2048].reshape(-1,2048):
        if np.abs(f).max()<.05: continue
        a=np.fft.irfft(np.abs(np.fft.rfft(f,8192))**2)[:2048]; lo,hi=int(sr/420),int(sr/65); i=lo+a[lo:hi].argmax()
        if a[i]>.5*a[0]: q.append(sr/i)
    return float(np.median(q)) if q else 0
f=open(O+"done.jsonl","a",encoding="utf8")
for l in L:
    say=dict(l,say=re.sub(r"\bNO-","No!",re.sub(r"\b([A-Z])([A-Z]+)\b",lambda k:k[1]+k[2].lower(),l["say"]).replace("- ",", ")))
    torch.manual_seed(5); W=[S.tidy(x,sr) for x in vb.speak(m,[m._encode_wav(S.a.refs+"/%s.wav"%l["voice"])]*8,[S.styled(say)]*8) if x is not None and len(x)>sr//5]
    n=len(l["say"]); want=14 if n>12 else 8
    def cost(x): p=pitch(x); return abs(np.log2((p or 999)/mid[l["voice"]]))*2+abs(np.log2(max(n/(len(x)/sr),.1)/want))
    x=min(W,key=cost); p=O+l["id"]+".ogg"; S.save(p+".part",x.astype(np.float32),sr); os.replace(p+".part",p); l["sec"]=round(len(x)/sr,2); f.write(json.dumps(l,ensure_ascii=False)+"\n")
    print(l["voice"],"%.0f/%.0f %.1fs"%(pitch(x),mid[l["voice"]],len(x)/sr),l["say"][:60],flush=True)
print("OK",len(L))
