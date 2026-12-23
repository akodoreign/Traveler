# synth.py [--limit N] [--voice v,..] : every spoken line -> out/<hash>.ogg (24 kHz mono), list in done.jsonl; can be stopped and resumed
import os,sys,json,re,time,glob,zlib,hashlib,argparse,torch,numpy as np,soundfile as sf
os.environ["HF_HUB_OFFLINE"]="1"
from qwen_tts import Qwen3TTSModel
os.chdir("E:/TravelerStage/scratch/voice"); 
a=argparse.ArgumentParser(); a.add_argument("--limit",type=int,default=0); a.add_argument("--voice",default=""); a.add_argument("--chars",type=int,default=1500); a.add_argument("--maxb",type=int,default=16); a.add_argument("--block",type=int,default=640); a.add_argument("--plain",action="store_true"); a.add_argument("--seed",type=int,default=0); a.add_argument("--out",default="out"); a=a.parse_args(); os.makedirs(a.out,exist_ok=True)
SNAP=lambda k: glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--Qwen--Qwen3-TTS-12Hz-1.7B-%s/snapshots/*"%k))[0]
C=json.load(open("cast.json",encoding="utf8")); REF=json.load(open("reftext.json")); EMO=json.load(open("emo.json")) if os.path.exists("emo.json") else {}
SAY=json.load(open("say.json",encoding="utf8")) if os.path.exists("say.json") else {}      # written word -> how to say it
def canon(n): return re.sub(r"\s*\(.*?\)\s*$","",n).strip()
def spoken(t):
    t=re.sub(r"\$\{.*?\}|\$\w+","",t).replace("\n"," ").strip()
    t=re.sub(r"^\((.*)\)$",r"\1",t,flags=re.S); t=re.sub(r"\s*\([^)]*\)\s*"," ",t) if len(re.sub(r"\([^)]*\)","",t).strip())>1 else t.strip("()")
    t=t.replace(" - ",", ").replace("--",", ").replace("...","… ").replace("*","")
    for k,v in SAY.items(): t=re.sub(r"\b%s\b"%re.escape(k),v,t)
    return re.sub(r"\s+"," ",t).strip()
STORYP=json.load(open("story_parens.json",encoding="utf8"))
def STORY(t): return any(t.strip().startswith(p) for p in STORYP)
def lines():
    s=set(); every=open("spoken.jsonl","w",encoding="utf8")          # every speaker + text and the recording that belongs to it
    for l in json.load(open("chatter.json",encoding="utf8"))+json.load(open("sumai_lines.json",encoding="utf8"))+json.load(open("new_lines.json",encoding="utf8"))+json.load(open("lines2.json",encoding="utf8")):
        n=canon(l["name"]); t=l["text"]; v=C["map"].get(n,"narrator")
        if v=="narrator" and (re.match(r"Objective|\(?(Got|Received) |Word on the road",t) or ("$" in t) or (re.fullmatch(r"\(.*\)",t.strip(),re.S) and not STORY(t))): continue
        e=l["emo"] if "%s_%s"%(v,l["emo"]) in EMO else None
        k=hashlib.sha1(("%s|%s|%s"%(v,e or "",t)).encode()).hexdigest()[:12]
        if not re.search(r"[A-Za-z]",spoken(t)) or re.search(r"[\u3040-\u30ff]",t): continue
        every.write(json.dumps(dict(id=k,voice=v,name=n,text=t),ensure_ascii=False)+"\n")
        if k in s: continue
        s.add(k); yield dict(id=k,voice=v,emo=e,name=n,text=t,say=spoken(t))
def lean(cp):
    """the 15 finer sound codes of one frame, without starting a whole text generator for each frame"""
    from types import SimpleNamespace
    from transformers.cache_utils import DynamicCache
    emb=cp.model.get_input_embeddings(); n=len(cp.lm_head)
    def pick(h,k,temp,top):
        x=cp.lm_head[k](h[:,-1]).float()/temp
        if top: x=x.masked_fill(x<torch.topk(x,min(top,x.shape[-1]),dim=-1).values[:,-1:],-float("inf"))
        return torch.multinomial(torch.softmax(x,-1),1)
    @torch.inference_mode()
    def generate(inputs_embeds=None,temperature=.9,top_k=50,**_):
        c=DynamicCache(); h=cp.small_to_mtp_projection(inputs_embeds); out=[]
        for k in range(n):
            y=cp.model(input_ids=None,inputs_embeds=h,past_key_values=c,use_cache=True).last_hidden_state
            out.append(pick(y,k,temperature or .9,top_k or 0))
            if k<n-1: h=cp.small_to_mtp_projection(emb[k](out[-1]))
        return SimpleNamespace(sequences=torch.cat(out,-1))
    return generate
def busy():
    """the game is open, or something else needs the graphics card: make room (two PC crashes on 2026-12-22)"""
    import subprocess
    run=lambda *c: subprocess.run(c,capture_output=True,text=True,creationflags=0x08000000).stdout
    if os.path.exists("STOP"): return "asked to stop"
    if "rpgcobo.exe" in run("tasklist","/fi","imagename eq rpgcobo.exe","/fo","csv"): return "the game is open"
    used=int(run("nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits").split()[0])*2**20
    own=torch.cuda.memory_reserved() if torch.cuda.is_initialized() else 0
    if used-own>4.2e9: return "%.1f GB of the card in use by others"%((used-own)/1e9)
if __name__=="__main__":
    if busy(): print("waiting:",busy(),flush=True); sys.exit(3)
    L=[l for l in lines() if not (os.path.exists(a.out+"/%s.ogg"%l["id"]) and os.path.getsize(a.out+"/%s.ogg"%l["id"])>1000) and (not a.voice or l["voice"] in a.voice.split(","))]
    if a.limit: L=L[::max(1,len(L)//a.limit)][:a.limit]
    L=[l for k in range(0,len(L),a.block) for l in sorted(L[k:k+a.block],key=lambda l:-len(l["say"]))]      # story order, in blocks of like lengths
    print(len(L),"lines to record",flush=True)
    torch.cuda.set_per_process_memory_fraction(.62)      # (two PC crashes on 2026-12-22 came with the card full: never run it beside the game)
    m=Qwen3TTSModel.from_pretrained(SNAP("Base"),device_map="cuda:0",dtype=torch.bfloat16)
    if not a.plain: m.model.talker.code_predictor.generate=lean(m.model.talker.code_predictor)
    whole=m.model.speech_tokenizer.decode
    def few(items):                                                          # (codes to sound, a few seconds at a time: all at once fills the card)
        out=[]; i=0
        while i<len(items):
            n=1
            while i+n<len(items) and n<8 and max(len(x["audio_codes"]) for x in items[i:i+n+1])*(n+1)<1200: n+=1
            w,sr=whole(items[i:i+n]); out+=list(w); i+=n
        torch.cuda.empty_cache(); return out,sr
    m.model.speech_tokenizer.decode=few
    P={}
    def prompt(v,e):
        k=(v,e)
        if k not in P:
            n=m.create_voice_clone_prompt(ref_audio="ref/%s.wav"%v,ref_text=REF.get(v,REF["*"]))[0]
            if e:
                x=EMO["%s_%s"%k]; q=m.create_voice_clone_prompt(ref_audio=x["file"],ref_text=x["text"])[0]
                q.ref_spk_embedding=n.ref_spk_embedding; n=q               # the character's own voice, the emotion's delivery
            P[k]=n
        return P[k]
    t0=time.time(); au=0; i=0
    most=a.maxb
    while i<len(L):
        w=busy()
        if w: print("making room:",w,flush=True); os._exit(3)
        n=max(1,min(most,a.chars//max(40,len(L[i]["say"])))); b=L[i:i+n]
        torch.manual_seed(zlib.crc32(b[0]["id"].encode())+a.seed)
        try: w,sr=m.generate_voice_clone(text=[l["say"] for l in b],language=["English"]*len(b),voice_clone_prompt=[prompt(l["voice"],l["emo"]) for l in b],
                                    max_new_tokens=int(12.5*(max(len(l["say"]) for l in b)/9+4)))
        except torch.OutOfMemoryError:
            if n==1: i+=1
            most=max(1,n//2); print("card full: batches of",most,flush=True); torch.cuda.empty_cache(); continue
        i+=n; most=min(a.maxb,most+2)
        with open("done.jsonl" if a.out=="out" else a.out+"/done.jsonl","a",encoding="utf8") as f:
            for l,x in zip(b,w):
                x=np.asarray(x,np.float32); on=np.flatnonzero(np.abs(x)>.01)
                if len(on): x=x[max(0,on[0]-sr//20):on[-1]+sr//8]
                r=np.sqrt(np.mean(x[np.abs(x)>.02]**2)) if (np.abs(x)>.02).any() else 1; x=x*min(.11/r,.97/max(1e-6,np.abs(x).max()))
                sf.write(a.out+"/tmp.part",x,sr,format="OGG",subtype="VORBIS"); os.replace(a.out+"/tmp.part",a.out+"/%s.ogg"%l["id"]); l["sec"]=round(len(x)/sr,2); au+=l["sec"]
                f.write(json.dumps(l,ensure_ascii=False)+"\n")
        el=time.time()-t0; print("%d/%d  %.0f s speech in %.0f s (x%.1f), batch %d, %.1f GB"%(i,len(L),au,el,au/el,n,torch.cuda.max_memory_reserved()/1e9),flush=True)
