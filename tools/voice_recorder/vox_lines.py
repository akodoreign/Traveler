"""vox_lines.py : every line to speak -> vox_lines.jsonl, with synth.py's rules (run with the TTS python, no graphics card)"""
import sys,types,json
sys.modules["qwen_tts"]=types.SimpleNamespace(Qwen3TTSModel=None); sys.argv=sys.argv[:1]
import synth
L=list(synth.lines()); open("vox_lines.jsonl","w",encoding="utf8").write("".join(json.dumps(l,ensure_ascii=False)+"\n" for l in L)); print(len(L),"lines")
