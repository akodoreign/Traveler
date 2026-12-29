"""qc_vox.py [--del] : listens to every new recording in out_vox (speech checker on the graphics card), finds wrong words, wrong pace,
gaps, near silence and a voice whose pitch strays. --del removes the bad ones so that synth_vox.py records them again."""
import os,sys,json,re,difflib,time,numpy as np,soundfile as sf,torch
from concurrent.futures import ThreadPoolExecutor
V="E:/TravelerStage/scratch/voice/"; O=V+"out_vox/"; NOTE=O+"heard.json"
torch.cuda.set_per_process_memory_fraction(.4)
H=json.load(open(NOTE,encoding="utf8")) if os.path.exists(NOTE) else {}
L={}
for x in open(O+"done.jsonl",encoding="utf8"): l=json.loads(x); L[l["id"]]=l
def key(i): return "%s:%d"%(i,os.path.getsize(O+i+".ogg"))
L=[l for i,l in L.items() if os.path.exists(O+i+".ogg") and key(i) not in H]; L.sort(key=lambda l:l["sec"])
W=lambda t:re.sub("[^a-z]","",re.sub(r"\d+"," ",t.lower()))
def look(l):
    x,sr=sf.read(O+l["id"]+".ogg",dtype="float32"); n=len(x)//2048*2048; q=[]
    for f in x[:n].reshape(-1,2048)[::3]:
        if np.abs(f).max()<.05: continue
        a=np.fft.irfft(np.abs(np.fft.rfft(f,8192))**2)[:2048]; lo,hi=int(sr/420),int(sr/65); i=lo+a[lo:hi].argmax()
        if a[i]>.5*a[0]: q.append(sr/i)
    s=np.abs(x[:len(x)//480*480].reshape(-1,480)).max(1)>.015; gap=run=0
    for v in s: run=0 if v else run+1; gap=max(gap,run)
    m=int(len(x)*16000/sr); return np.interp(np.arange(m)*sr/16000,np.arange(len(x)),x).astype(np.float32),float(np.median(q)) if q else 0.,gap*480/sr
from transformers import pipeline
p=pipeline("automatic-speech-recognition",model="C:/Users/akodo/Documents/Showdown-Voice-Redesign/asr-base-en",device="cuda:0",torch_dtype=torch.float16); t0=time.time()
with ThreadPoolExecutor(8) as T:
    for k in range(0,len(L),64):
        b=L[k:k+64]; R=list(T.map(look,b)); short=max(len(r[0]) for r in R)<29*16000
        h=p([{"raw":r[0],"sampling_rate":16000} for r in R],batch_size=8 if R and max(len(r[0]) for r in R)>9*16000 else 24,generate_kwargs={"num_beams":1},**({} if short else {"chunk_length_s":29}))
        for l,r,t in zip(b,R,h):
            r2=difflib.SequenceMatcher(None,W(l["say"]),W(t["text"]),autojunk=False).ratio() if W(l["say"]) else 1
            H[key(l["id"])]=dict(id=l["id"],voice=l["voice"],emo=l["emo"],like=round(r2,3),pitch=round(r[1]),gap=round(r[2],2),pace=round(len(l["say"])/max(l["sec"],.1),1),say=l["say"],heard=t["text"].strip())
        json.dump(H,open(NOTE,"w",encoding="utf8"),ensure_ascii=False)
print("%d clips heard in %.0fs"%(len(L),time.time()-t0))
now=[h for k,h in H.items() if os.path.exists(O+h["id"]+".ogg") and key(h["id"])==k]
mid={v:np.median([h["pitch"] for h in now if h["voice"]==v and h["pitch"]]) for v in {h["voice"] for h in now}}
def bad(h):
    n=len(h["say"]); lo,hi=(7,22) if n>40 else (3,26)
    if h["like"]<(.72 if n>25 else .45): return "words"
    if not lo<h["pace"]<hi: return "pace"
    if h["gap"]>1.8: return "gap"
    if h["pitch"] and not .62<h["pitch"]/mid[h["voice"]]<(1.6 if h["emo"] else 1.5): return "pitch"
B=[(bad(h),h) for h in now if bad(h)]
import collections; print(len(now),"clips,",len(B),"doubtful",dict(collections.Counter(b for b,_ in B)),"median words",np.median([h["like"] for h in now]))
for b,h in B[:14]: print(b,h["voice"],h["emo"],h["like"],h["pitch"],"/%d"%mid[h["voice"]],h["pace"],"|",h["say"][:70],"|",h["heard"][:80])
json.dump([h["id"] for _,h in B],open(O+"doubtful.json","w"))
if "--del" in sys.argv:
    for _,h in B: os.remove(O+h["id"]+".ogg")
