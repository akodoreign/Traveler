"""hear.py jobs.json DIR : listens to every DIR/<out>.wav (small English model on the card) -> DIR/heard.json {out: [like, text, seconds]}; prints the poor ones"""
import sys,os,json,re,difflib,time,numpy as np,soundfile as sf,torch
from concurrent.futures import ThreadPoolExecutor
from transformers import pipeline
J=json.load(open(sys.argv[1],encoding="utf8")); D=sys.argv[2]+"/"; N=D+"heard.json"; H=json.load(open(N,encoding="utf8")) if os.path.exists(N) else {}
key=lambda j:"%s:%d"%(j["out"],os.path.getsize(D+j["out"]+".wav"))
L=[j for j in J if os.path.exists(D+j["out"]+".wav") and key(j) not in H]; torch.cuda.set_per_process_memory_fraction(.4); t=time.time()
W=lambda t:re.sub("[^a-z]","",re.sub(r"\d+"," ",t.lower()))
def rd(j):
    x,sr=sf.read(D+j["out"]+".wav",dtype="float32"); m=int(len(x)*16000/sr); return np.interp(np.arange(m)*sr/16000,np.arange(len(x)),x).astype("f4")
p=pipeline("automatic-speech-recognition",model="C:/Users/akodo/Documents/Showdown-Voice-Redesign/asr-base-en",device="cuda:0",torch_dtype=torch.float16)
L.sort(key=lambda j:os.path.getsize(D+j["out"]+".wav"))
with ThreadPoolExecutor(8) as T:
    for k in range(0,len(L),64):
        b=L[k:k+64]; X=list(T.map(rd,b)); long=max(map(len,X))>29*16000
        h=p([{"raw":x,"sampling_rate":16000} for x in X],batch_size=8 if max(map(len,X))>9*16000 else 24,generate_kwargs={"num_beams":1},**({"chunk_length_s":29} if long else {}))
        for j,x,r in zip(b,X,h): H[key(j)]=[round(difflib.SequenceMatcher(None,W(j["target"]),W(r["text"]),autojunk=False).ratio(),3) if W(j["target"]) else 1,r["text"].strip(),round(len(x)/16000,2)]
        json.dump(H,open(N,"w",encoding="utf8"),ensure_ascii=False)
R=[(H[key(j)],j) for j in J if os.path.exists(D+j["out"]+".wav")]; v=np.array([r[0][0] for r in R])
print("%d heard in %.0f s; words right: typical %.2f, below .75: %d of %d"%(len(L),time.time()-t,np.median(v),(v<.75).sum(),len(v)))
for r,j in sorted(R,key=lambda x:x[0][0])[:8]: print(r[0],r[2],"|",j["target"][:70],"|",r[1][:70])
