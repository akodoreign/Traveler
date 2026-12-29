"""step_finish.py : out_step/<id>.wav (full Step-Audio) -> out_final/<id>.ogg, even loudness, silence trimmed (processor only; stepx venv)"""
import os,json,time,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
V="E:/TravelerStage/scratch/voice/"; A=V+"out_step/"; B=V+"out_final/"; os.makedirs(B,exist_ok=True)
def tidy(x,sr):
    on=np.flatnonzero(np.abs(x)>.01)
    if len(on): x=x[max(0,on[0]-sr//20):on[-1]+sr//8]
    v=np.abs(x)>.02; r=np.sqrt(np.mean(x[v]**2)) if v.any() else 1
    return x*min(.11/r,.97/max(1e-6,np.abs(x).max()))
def one(i):
    a,b=A+i+".wav",B+i+".ogg"
    if not os.path.exists(a) or (os.path.exists(b) and os.path.getmtime(b)>=os.path.getmtime(a)): return 0
    x,sr=sf.read(a,dtype="float32"); x=tidy(x,sr).astype("f4")
    with sf.SoundFile(b,"w",sr,1,format="OGG",subtype="VORBIS") as f:
        for k in range(0,len(x),4096): f.write(x[k:k+4096])
    return 1
t=time.time(); I=[json.loads(l)["id"] for l in open(V+"vox_lines.jsonl",encoding="utf8")]
with ThreadPoolExecutor(8) as T: n=sum(T.map(one,I))
print(n,"written in %.0f s;"%(time.time()-t),sum(os.path.exists(B+i+".ogg") for i in I),"of",len(I),"ready")
