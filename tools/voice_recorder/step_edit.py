"""edit.py jobs.json outdir : Step-Audio-EditX without vLLM (that part has no Windows version): finished recordings in, edited recordings out.
job: {"id","wav","text","type": emotion|style|paralinguistic|speed|clone (reads "target" in the voice of wav, whose words are "text"),"info","target"(text with [Sigh] etc.),"out"}   The input files are never changed."""
import sys,os,json,time,types
R="E:/AI/voices/stepx/"; os.chdir(R+"repo"); sys.path.insert(0,R+"repo")
v=types.ModuleType("vllm"); v.SamplingParams=v.LLM=object; sys.modules["vllm"]=v
import torch,torchaudio,soundfile as sf,numpy as np
torch.set_grad_enabled(False)
def load(p,**k):
    a,sr=sf.read(p if hasattr(p,"read") else str(p),dtype="float32",always_2d=True); return torch.from_numpy(a.T.copy()),sr
torchaudio.load=load                                    # (no FFmpeg libraries here)
import tts; from tokenizer import StepAudioTokenizer
from transformers import AutoTokenizer,AutoModelForCausalLM
from stepvocoder.cosyvoice2.cli.cosyvoice import CosyVoice
M=R+"models/Step-Audio-EditX"
class Rows:
    slopes={}
    def __init__(s,L,H,dtype,device): s.a=(L,H,dtype,device)
    def __getitem__(s,i):
        L,H,dtype,device=s.a; q=-i[2].start
        if H not in s.slopes:
            n=2**int(np.log2(H)); m=[(2.**(-8/n))**k for k in range(1,n+1)]+[(2.**(-4/n))**k for k in range(1,1+2*(H-n),2)]; s.slopes[H]=torch.tensor(m,device=device)
        d=torch.arange(L-q,L,device=device).view(-1,1)-torch.arange(L,device=device).view(1,-1)
        b=-torch.sqrt(d.clamp(min=0).float())*s.slopes[H].view(-1,1,1)
        return b.masked_fill(d<0,float("-inf"))[None].type(dtype)
class Ed(tts.StepAudioTTS):
    def __init__(s):
        s.audio_tokenizer=StepAudioTokenizer(R+"models/Step-Audio-Tokenizer")
        s.tokenizer=AutoTokenizer.from_pretrained(M,trust_remote_code=True)
        s.llm=AutoModelForCausalLM.from_pretrained(M,trust_remote_code=True,dtype=torch.bfloat16,low_cpu_mem_usage=False).to("cuda").eval()
        # its attention builds the whole L x L ALiBi table for every layer and token and uses the last rows only: build those
        sys.modules[type(s.llm).__module__].build_alibi_cache=lambda L,H,dtype,device: Rows(L,H,dtype,device)
        s.cosy_model=CosyVoice(M+"/CosyVoice-300M-25Hz",dtype=torch.bfloat16,enable_cuda_graph=False)
        s.edit_clone_sys_prompt_tpl=tts.AUDIO_EDIT_CLONE_SYSTEM_PROMPT_TPL; s.edit_sys_prompt=tts.AUDIO_EDIT_SYSTEM_PROMPT
    def _generate(s,ids,max_tokens=4096,temperature=.7):
        x=torch.tensor([ids],device="cuda")
        o=s.llm.generate(x,attention_mask=torch.ones_like(x),max_new_tokens=min(max_tokens,1500),do_sample=True,temperature=temperature,eos_token_id=3,pad_token_id=0)[0,len(ids):].cpu()
        return o[:-1] if len(o) and o[-1]==3 else o
if __name__=="__main__":
    J=json.load(open(sys.argv[1],encoding="utf8")); out=sys.argv[2]; os.makedirs(out,exist_ok=True); t=time.time(); e=Ed()
    print("loaded %.0f s, %.1f GB"%(time.time()-t,torch.cuda.max_memory_allocated()/1e9),flush=True)
    for j in J:
        p=os.path.join(out,j["out"]+".wav")
        if os.path.exists(p): continue
        try:
            t=time.time(); torch.manual_seed(j.get("seed",1)); a,sr=e.clone(j["wav"],j["text"],j["target"]) if j["type"]=="clone" else e.edit(j["wav"],j["text"],j["type"],j.get("info"),j.get("target")); a=a.float().cpu().numpy().squeeze()
            sf.write(p,a,sr); print(j["out"],"%.1f s sound in %.1f s, peak %.1f GB"%(len(a)/sr,time.time()-t,torch.cuda.max_memory_allocated()/1e9),flush=True)
        except Exception as x: print(j["out"],"FAILED",repr(x)[:300],flush=True)
