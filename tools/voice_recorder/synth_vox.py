"""synth_vox.py --refs DIR [--out DIR] [--voice a,b] [--limit N] : every spoken line with VoxCPM2 -> OUT/<id>.ogg, list in OUT/done.jsonl
Run with voxcpm/venv. Can be stopped (file STOP in scratch/voice) and resumed. Leaves with code 3 while the game is open.
The list of lines comes from scratch/voice/vox_lines.jsonl (made by vox_lines.py with synth.py's own rules)."""
import os,sys,json,re,time,zlib,argparse,subprocess,torch,numpy as np,soundfile as sf
sys.path.insert(0,"E:/AI/voices"); V="E:/TravelerStage/scratch/voice/"
a=argparse.ArgumentParser(); a.add_argument("--refs",default=V+"ref"); a.add_argument("--out",default=V+"out_vox"); a.add_argument("--voice",default="")
a.add_argument("--limit",type=int,default=0); a.add_argument("--maxb",type=int,default=32); a.add_argument("--chars",type=int,default=5200); a=a.parse_args()
STYLE={None:"","happy":"smiling, warm and amused","worried":"anxious, hushed","surprised":"startled","sad":"quiet, heavy-hearted, slow","angry":"furious","determined":"resolute, firm","hurt":"in pain, strained, short of breath"}
ALWAYS={"narrator":"calm, warm and unhurried"}
def busy():
    run=lambda *c: subprocess.run(c,capture_output=True,text=True,creationflags=0x08000000).stdout
    if os.path.exists(V+"STOP"): return "asked to stop"
    if "rpgcobo.exe" in run("tasklist","/fi","imagename eq rpgcobo.exe","/fo","csv"): return "the game is open"
    used=int(run("nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits").split()[0])*2**20
    own=torch.cuda.memory_reserved() if torch.cuda.is_initialized() else 0
    if used-own>3.4e9: return "%.1f GB of the card in use by others"%((used-own)/1e9)
def styled(l):
    s=", ".join(x for x in (ALWAYS.get(l["voice"],""),STYLE.get(l["emo"],"")) if x); return ("(%s)"%s if s else "")+l["say"]
def save(p,x,sr):
    """in small pieces: the Ogg writer crashes without a word on a long clip written in one go"""
    with sf.SoundFile(p,"w",sr,1,format="OGG",subtype="VORBIS") as f:
        for k in range(0,len(x),4096): f.write(x[k:k+4096])
def tidy(x,sr):
    on=np.flatnonzero(np.abs(x)>.01)
    if len(on): x=x[max(0,on[0]-sr//20):on[-1]+sr//8]
    v=np.abs(x)>.02; r=np.sqrt(np.mean(x[v]**2)) if v.any() else 1
    return x*min(.11/r,.97/max(1e-6,np.abs(x).max()))
if __name__=="__main__":
    os.makedirs(a.out,exist_ok=True); w=busy()
    if w: print("waiting:",w,flush=True); sys.exit(3)
    L=[json.loads(x) for x in open(V+"vox_lines.jsonl",encoding="utf8")]
    L=[l for l in L if not os.path.exists(a.out+"/%s.ogg"%l["id"]) and (not a.voice or l["voice"] in a.voice.split(","))]
    if a.limit: L=L[::max(1,len(L)//a.limit)][:a.limit]
    L=[l for k in range(0,len(L),1200) for l in sorted(L[k:k+1200],key=lambda l:-len(l["say"]))]
    print(len(L),"lines to record",flush=True)
    if not L: sys.exit(0)
    from voxcpm import VoxCPM; import vox_batch as vb
    torch.cuda.set_per_process_memory_fraction(.72); torch.set_grad_enabled(False)      # (never fill the card: two PC crashes on 2026-12-22)
    m=VoxCPM.from_pretrained("E:/AI/voices/voxcpm/weights",load_denoiser=False,optimize=False).tts_model; sr=m.sample_rate; R={}; tries={}
    t0=time.time(); au=i=0; most=a.maxb
    while i<len(L):
        w=busy()
        if w: print("making room:",w,flush=True); os._exit(3)
        n=max(1,min(most,a.chars//max(40,len(L[i]["say"])))); b=L[i:i+n]
        for l in b:
            if l["voice"] not in R: R[l["voice"]]=m._encode_wav(a.refs+"/%s.wav"%l["voice"])
        torch.manual_seed(zlib.crc32(b[0]["id"].encode())+tries.get(b[0]["id"],0))
        try: W=vb.speak(m,[R[l["voice"]] for l in b],[styled(l) for l in b])
        except torch.OutOfMemoryError:
            most=max(1,n//2); print("card full: batches of",most,flush=True); torch.cuda.empty_cache(); continue
        i+=n
        with open(a.out+"/done.jsonl","a",encoding="utf8") as f:
            for l,x in zip(b,W):
                if x is None or len(x)<sr//5:                                   # it never stopped: once more, at most three times
                    tries[l["id"]]=tries.get(l["id"],0)+1
                    if tries[l["id"]]<4: L.append(l)
                    else: print("gave up:",l["id"],l["say"][:80],flush=True)
                    continue
                x=tidy(x,sr); p=a.out+"/%s.ogg"%l["id"]; save(p+".part",x.astype(np.float32),sr); os.replace(p+".part",p)
                l["sec"]=round(len(x)/sr,2); au+=l["sec"]; f.write(json.dumps(l,ensure_ascii=False)+"\n")
        el=time.time()-t0; print("%d/%d  %.0f s speech in %.0f s (x%.1f), batch %d, %.1f GB"%(i,len(L),au,el,au/el,n,torch.cuda.max_memory_reserved()/1e9),flush=True)
