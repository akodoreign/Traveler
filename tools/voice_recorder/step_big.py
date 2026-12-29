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
head=e.llm.lm_head.forward; e.llm.lm_head.forward=lambda x: head(x[:,-1:])      # (it worked out the next sound after every word of the prompt: gigabytes for nothing)
KEEP=out+"/samples.pt"; V=torch.load(KEEP,map_location="cuda") if os.path.exists(KEEP) else {}      # (each sample is worked out once)
import onnxruntime as O                                                    # (its own setting is one processor thread: 5 s a sample)
o=O.SessionOptions(); o.intra_op_num_threads=8; e.audio_tokenizer.ort_session=O.InferenceSession(os.path.join(e.audio_tokenizer.funasr_model.repo_path,"speech_tokenizer_v1.onnx"),sess_options=o,providers=["CPUExecutionProvider"])
def sample(k):
    """as tts.preprocess_prompt_wav, step by step"""
    q=[time.time()]; x,sr=E.load(k); x=x.mean(0,keepdim=True); m=x.abs().max(); x=x/m*.6 if m>.6 else x
    f,_=e.cosy_model.frontend.extract_speech_feat(x,sr); q.append(time.time()); s=e.cosy_model.frontend.extract_spk_embedding(x,sr); q.append(time.time())
    c,a,b=e.audio_tokenizer.wav2token(x,sr); q.append(time.time())
    return (e.audio_tokenizer.merge_vq0206_to_token_str(a,b),torch.tensor([c],dtype=torch.long)-65536,f.to(torch.bfloat16),s.to(torch.bfloat16)),[round(b-a,2) for a,b in zip(q,q[1:])]
for n,k in enumerate(sorted({j["wav"] for j in J}-set(V))):
    V[k],q=sample(k)
    if n<4 or n%20==0: print("sample",n,"sound, voice, codes took",q,flush=True); torch.save(V,KEEP)
torch.save(V,KEEP); print("ready %.0f s, %d samples"%(time.time()-t,len(V)),flush=True)
cos=e.cosy_model.cosy_impl; mods=[]; tok=[m for m in vars(e.audio_tokenizer).values() if isinstance(m,torch.nn.Module)]
def look(o,d=0):
    for v in list(vars(o).values()):
        if isinstance(v,torch.nn.Module): mods.append(v)
        elif d<3 and hasattr(v,"__dict__") and type(v).__module__.startswith("stepvocoder"): look(v,d+1)
look(e.cosy_model)
for m in mods:
    for x in m.modules():
        if "att_cache_buffer" in x._buffers: x._buffers["att_cache_buffer"]=torch.zeros(1)      # (1 GB of room for live sound, not used here)
print("vocoder parts:",[type(m).__name__ for m in mods],flush=True)
if ONLY!="2":
    for m in mods+tok: m.to("cpu")
    f=e.audio_tokenizer.funasr_model
    for o in [f,getattr(f,"model",None),getattr(f,"vad_model",None)]:
        for m in [o]+(list(vars(o).values()) if hasattr(o,"__dict__") else []):
            if isinstance(m,torch.nn.Module): m.to("cpu")
    spare=[]                                              # (1 GB of room for sound made live, which nobody asks for here)
    for o in [cos]+[x for m in mods for x in m.modules()]:
        for k,v in list(vars(o).items()):
            if type(v) is torch.Tensor and v.is_cuda: spare.append((o,k)); setattr(o,k,v.cpu())
    import gc; gc.collect(); torch.cuda.empty_cache(); big=sorted(((x.numel()*x.element_size(),str(x.dtype),tuple(x.shape)) for x in gc.get_objects() if type(x) in (torch.Tensor,torch.nn.Parameter) and x.is_cuda),reverse=True)
    print("on the card, not of the language model: %.2f GB"%((sum(b[0] for b in big)-sum(q.numel()*q.element_size() for q in e.llm.parameters()))/1e9),big[0],flush=True); del big
    print("language model alone: %.1f GB"%(torch.cuda.memory_allocated()/1e9),flush=True)
    AT=type(e.llm.model.layers[0].self_attn); slow=AT.forward; F=torch.nn.functional; TAB={}
    def fast(self,x,past_key_value=None,attention_mask=None,cache_position=None):
        """the same attention; its 48 heads share 4 sets of keys, which the original copies twelve times over for every sound"""
        q,k,v=self.q_proj(x),self.k_proj(x),self.v_proj(x)
        if past_key_value is not None: k,v=past_key_value.update(k,v,self.layer_idx,{"cache_position":cache_position})
        b,n,_=q.shape; H,G,d=self.num_heads,self.num_groups,self.head_dim; r=H//G; L=k.size(1)
        key=(L,n,id(C.PAD["n"]))
        if TAB.get("key")!=key:
            TAB.clear(); m=C.Rows(L,H,q.dtype,q.device).make((slice(None),slice(None),slice(-n,None),slice(None))); TAB.update(key=key,m=m.reshape(m.size(0),G,r*n,L).contiguous())
        y=F.scaled_dot_product_attention(q.view(b,n,G,r,d).permute(0,2,3,1,4).reshape(b,G,r*n,d),k.view(b,L,G,d).transpose(1,2),v.view(b,L,G,d).transpose(1,2),attn_mask=TAB["m"].expand(b,-1,-1,-1))
        return self.o_proj(y.view(b,G,r,n,d).permute(0,3,1,2,4).reshape(b,n,H*d)),None
    ids=lambda j: list(e._encode_audio_edit_clone_prompt(j["target"],j["text"],"debug",V[j["wav"]][0]))
    A=[ids(j) for j in (J[0],J[len(J)//2],J[-1])]; N=max(map(len,A)); X=torch.zeros(3,N,dtype=torch.long,device="cuda"); C.PAD["n"]=torch.tensor([N-len(a) for a in A],device="cuda")
    for k,a in enumerate(A): X[k,N-len(a):]=torch.tensor(a)
    y0=e.llm(X,use_cache=False).logits.float(); C.LAST.clear(); alone=torch.cat([e.llm((C.PAD.update(n=None),torch.tensor([a],device="cuda"))[1],use_cache=False).logits.float() for a in A]); C.LAST.clear()
    C.PAD["n"]=torch.tensor([N-len(a) for a in A],device="cuda"); AT.forward=fast; y1=e.llm(X,use_cache=False).logits.float(); TAB.clear()
    P=[torch.softmax(y[:,0],-1) for y in (y0,alone,y1)]; far=lambda a,b: float((a-b).abs().sum(-1).max()/2)
    print("same sound expected? original in a batch vs alone: %.3f apart, new way vs original: %.3f apart"%(far(P[0],P[1]),far(P[2],P[0])),flush=True)
    if far(P[2],P[0])>max(.08,2*far(P[0],P[1])): AT.forward=slow; print("NOT the same: the original way stays",flush=True)
    del y0,y1,alone,P,X; torch.cuda.empty_cache()
    L=[j for j in J if not os.path.exists(D+j["out"]+".npy") and not os.path.exists(out+"/"+j["out"]+".wav")]
    L=[j for k in range(0,len(L),600) for j in sorted(L[k:k+600],key=lambda j:len(j["target"]))]; a=0; T=time.time(); S=0; B=32
    while a<len(L):
        leave(); n=len(L[min(a+B,len(L))-1]["target"]); k=max(1,min(B,int(5400/(60+n)))); b=L[a:a+k]; torch.manual_seed(b[0].get("seed",1)); t=time.time()
        try: R=C.many(e,[ids(j) for j in b],most=min(2200,150+6*max(len(j["target"]) for j in b)))
        except torch.OutOfMemoryError: C.LAST.clear(); TAB.clear(); torch.cuda.empty_cache(); B=max(2,k*2//3); print("less at once:",B,flush=True); continue
        C.LAST.clear(); TAB.clear()
        for j,(o,ended) in zip(b,R):
            if ended and len(o)>5: np.save(D+j["out"]+".npy",np.array(o,dtype=np.int32)); S+=len(o)/41.67
            else: print(j["out"],"never ended",flush=True)
        a+=len(b); print("codes %d/%d  %d lines %.1f s, %.0f s of sound in %.0f s, %.1f GB"%(a,len(L),len(b),time.time()-t,S,time.time()-T,torch.cuda.max_memory_reserved()/1e9),flush=True)
    e.llm.to("cpu"); torch.cuda.empty_cache()
    for m in mods: m.to("cuda")
    for o,k in spare: setattr(o,k,getattr(o,k).cuda())
if ONLY!="1":
    L=[j for j in J if os.path.exists(D+j["out"]+".npy") and not os.path.exists(out+"/"+j["out"]+".wav")]; T=time.time()
    for i,j in enumerate(L):
        if i%50==0: leave(); print("sound %d/%d in %.0f s"%(i,len(L),time.time()-T),flush=True)
        try:
            _,c,f,s=V[j["wav"]]; w=e.cosy_model.token2wav_nonstream(torch.from_numpy(np.load(D+j["out"]+".npy")).long()-65536,c,f,s).float().cpu().numpy().reshape(-1); sf.write(out+"/"+j["out"]+".wav",w,24000)
        except Exception as x: print(j["out"],"FAILED",repr(x)[:200],flush=True)
print("done",flush=True)
