"""clone.py jobs.json outdir [--batch N] [--check] : the full Step-Audio-EditX reads new lines in the voice of a sample, several at once.
job: {"wav": sample, "text": what the sample says, "target": what to say, "out": name, "seed": n}. Lines of one sample go together, longest with longest.
--check compares one line alone against the same line in a mixed batch (no chance involved: the likeliest sound each time)."""
import sys,os,json,time; sys.argv[1:3]=map(os.path.abspath,sys.argv[1:3]); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import edit as E, torch, numpy as np, soundfile as sf
torch.set_grad_enabled(False); PAD={"n":None}; LAST={}     # (all 32 layers of a step use one and the same table: made once)
class Rows(E.Rows):
    def __getitem__(s,i):
        key=(s.a[0],i[2].start,id(PAD["n"]))
        if LAST.get("key")!=key: LAST.clear(); LAST.update(key=key,m=s.make(i))
        return LAST["m"]
    def make(s,i):
        r=E.Rows.__getitem__(s,i); n=PAD["n"]
        if n is None or not bool((n>0).any()): return r
        L,H,dtype,dev=s.a; q=-i[2].start; c=torch.arange(L,device=dev); rows=torch.arange(L-q,L,device=dev)
        m=(c[None]<n[:,None])[:,None,None,:]&(c[None]!=rows[:,None])[None,None]      # silence before a shorter line's start is not listened to
        return r.expand(len(n),-1,-1,-1).masked_fill(m,float("-inf"))
def many(e,L,temp=.7,greedy=False,most=1500):
    N=max(map(len,L)); x=torch.zeros(len(L),N,dtype=torch.long,device="cuda"); PAD["n"]=torch.tensor([N-len(a) for a in L],device="cuda")
    for k,a in enumerate(L): x[k,N-len(a):]=torch.tensor(a)
    g=dict(do_sample=False) if greedy else dict(do_sample=True,temperature=temp)
    o=e.llm.generate(x,attention_mask=torch.ones_like(x),max_new_tokens=most,eos_token_id=3,pad_token_id=0,**g)[:,N:].tolist()
    out=[]
    for a in o:
        z=a.index(3) if 3 in a else len(a); out.append((a[:z],3 in a))
    return out
if __name__=="__main__":
    J=json.load(open(sys.argv[1],encoding="utf8")); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
    B=int(sys.argv[sys.argv.index("--batch")+1]) if "--batch" in sys.argv else 8
    torch.cuda.set_per_process_memory_fraction(.86)          # (the PC has crashed with the card full)
    t=time.time(); e=E.Ed(); sys.modules[type(e.llm).__module__].build_alibi_cache=lambda L,H,dtype,device: Rows(L,H,dtype,device)
    print("loaded %.0f s, %.1f GB"%(time.time()-t,torch.cuda.max_memory_allocated()/1e9),flush=True)
    V={}
    def voice(j):
        k=j["wav"]
        if k not in V:
            c,a,b,f,_,s=e.preprocess_prompt_wav(k); V[k]=(e.audio_tokenizer.merge_vq0206_to_token_str(a,b),torch.tensor([c],dtype=torch.long)-65536,f.to(torch.bfloat16),s.to(torch.bfloat16))
        return V[k]
    ids=lambda j: list(e._encode_audio_edit_clone_prompt(j["target"],j["text"],"debug",voice(j)[0]))
    if "--check" in sys.argv:
        A=[ids(j) for j in J[:6]]; many(e,A[:1],greedy=True,most=8)
        for k in range(3):
            one=many(e,[A[k]],greedy=True,most=60)[0][0]; mix=many(e,A,greedy=True,most=60)[k][0]
            print("check",k,"same for",next((i for i,(p,q) in enumerate(zip(one,mix)) if p!=q),len(one)),"of",len(one),flush=True)
    J=[j for j in J if not os.path.exists(os.path.join(out,j["out"]+".wav"))]; J.sort(key=lambda j:(j["wav"],len(j["target"]))); a=0; T=time.time(); S=0.
    while a<len(J):
        b=J[a:a+B]
        t=time.time(); torch.manual_seed(b[0].get("seed",1)); most=int(150+max(len(j["target"]) for j in b)*6)
        try: R=many(e,[ids(j) for j in b],most=min(most,2200))
        except torch.OutOfMemoryError:
            torch.cuda.empty_cache(); B=max(1,B//2); print("less at once:",B,flush=True); continue
        g=time.time()-t; s0=0.; LAST.clear(); torch.cuda.empty_cache()
        for j,(o,ended) in zip(b,R):
            try:
                if not ended: print(j["out"],"never ended",flush=True); continue
                _,c,f,s=voice(j); w=e.cosy_model.token2wav_nonstream(torch.tensor(o)-65536,c,f,s); w=w.float().cpu().numpy().reshape(-1)
                sf.write(os.path.join(out,j["out"]+".wav"),w,24000); s0+=len(w)/24000
            except Exception as x: print(j["out"],"FAILED",repr(x)[:200],flush=True)
        S+=s0; a+=len(b); print("%d/%d  %d lines %.0f s sound: words %.1f s, sound %.1f s, peak %.1f GB"%(a,len(J),len(b),s0,g,time.time()-t-g,torch.cuda.max_memory_reserved()/1e9),flush=True)
    print("done: %.0f s sound in %.0f s"%(S,time.time()-T),flush=True)
