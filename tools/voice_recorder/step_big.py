"""big.py jobs.json outdir : the full Step-Audio-EditX for thousands of lines, in two rounds so that the card never fills:
 1. words -> sound codes (only the language model on the card), kept in OUT/codes/<out>.npy   2. codes -> sound (only the vocoder), OUT/<out>.wav
job: {"wav","text","target","out","seed"}. Stops for the game or a file STOP in scratch/voice (code 3); goes on where it was. --round 1|2 does one only."""
import sys,os,json,time,subprocess; sys.argv[1:3]=map(os.path.abspath,sys.argv[1:3]); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import clone as C, edit as E, torch, numpy as np, soundfile as sf
J=json.load(open(sys.argv[1],encoding="utf8")); out=sys.argv[2]; D=out+"/codes/"; os.makedirs(D,exist_ok=True); ONLY=sys.argv[sys.argv.index("--round")+1] if "--round" in sys.argv else ""
def stop():
    if os.path.exists("E:/TravelerStage/scratch/voice/STOP"): return "asked to stop"
    if "rpgcobo.exe" in subprocess.run(["tasklist","/fi","imagename eq rpgcobo.exe","/fo","csv"],capture_output=True,text=True,creationflags=0x08000000).stdout: return "the game is open"
def leave():
    w=stop()
    if w: print("waiting:",w,flush=True); sys.exit(3)
leave(); torch.cuda.set_per_process_memory_fraction(.86); t=time.time(); e=E.Ed(); e.llm.to("cpu") if ONLY=="2" else None
sys.modules[type(e.llm).__module__].build_alibi_cache=lambda L,H,dtype,device: C.Rows(L,H,dtype,device)
KEEP=out+"/samples.pt"; V=torch.load(KEEP,map_location="cuda") if os.path.exists(KEEP) else {}      # (each sample is worked out once)
for k in sorted({j["wav"] for j in J}-set(V)):
    c,a,b,f,_,s=e.preprocess_prompt_wav(k); V[k]=(e.audio_tokenizer.merge_vq0206_to_token_str(a,b),torch.tensor([c],dtype=torch.long)-65536,f.to(torch.bfloat16),s.to(torch.bfloat16))
torch.save(V,KEEP); print("ready %.0f s, %d samples"%(time.time()-t,len(V)),flush=True)
cos=e.cosy_model.cosy_impl; mods=[m for m in vars(cos).values() if isinstance(m,torch.nn.Module)]; tok=[m for m in vars(e.audio_tokenizer).values() if isinstance(m,torch.nn.Module)]
if ONLY!="2":
    for m in mods+tok: m.to("cpu")
    e.audio_tokenizer=None; torch.cuda.empty_cache(); print("language model alone: %.1f GB"%(torch.cuda.memory_allocated()/1e9),flush=True)
    ids=lambda j: list(e._encode_audio_edit_clone_prompt(j["target"],j["text"],"debug",V[j["wav"]][0]))
    L=[j for j in J if not os.path.exists(D+j["out"]+".npy") and not os.path.exists(out+"/"+j["out"]+".wav")]
    L=[j for k in range(0,len(L),600) for j in sorted(L[k:k+600],key=lambda j:len(j["target"]))]; a=0; T=time.time(); S=0; B=24
    while a<len(L):
        leave(); n=len(L[min(a+B,len(L))-1]["target"]); k=max(1,min(B,int(3600/(60+n)))); b=L[a:a+k]; torch.manual_seed(b[0].get("seed",1)); t=time.time()
        try: R=C.many(e,[ids(j) for j in b],most=min(2200,150+6*max(len(j["target"]) for j in b)))
        except torch.OutOfMemoryError: C.LAST.clear(); torch.cuda.empty_cache(); B=max(2,k*2//3); print("less at once:",B,flush=True); continue
        C.LAST.clear()
        for j,(o,ended) in zip(b,R):
            if ended and len(o)>5: np.save(D+j["out"]+".npy",np.array(o,dtype=np.int32)); S+=len(o)/41.67
            else: print(j["out"],"never ended",flush=True)
        a+=len(b); print("codes %d/%d  %d lines %.1f s, %.0f s of sound in %.0f s, %.1f GB"%(a,len(L),len(b),time.time()-t,S,time.time()-T,torch.cuda.max_memory_reserved()/1e9),flush=True)
    e.llm.to("cpu"); torch.cuda.empty_cache()
    for m in mods: m.to("cuda")
if ONLY!="1":
    L=[j for j in J if os.path.exists(D+j["out"]+".npy") and not os.path.exists(out+"/"+j["out"]+".wav")]; T=time.time()
    for i,j in enumerate(L):
        if i%50==0: leave(); print("sound %d/%d in %.0f s"%(i,len(L),time.time()-T),flush=True)
        try:
            _,c,f,s=V[j["wav"]]; w=e.cosy_model.token2wav_nonstream(torch.from_numpy(np.load(D+j["out"]+".npy")).long()-65536,c,f,s).float().cpu().numpy().reshape(-1); sf.write(out+"/"+j["out"]+".wav",w,24000)
        except Exception as x: print(j["out"],"FAILED",repr(x)[:200],flush=True)
print("done",flush=True)
