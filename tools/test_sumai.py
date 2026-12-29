"""Play one bout of the Ikoma Grand Sumai by itself and photograph it.
    python tools/test_sumai.py [bard|matsu|wall] [win|lose] [--hard] [--secs N]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import playbot
HERE = os.path.dirname(os.path.abspath(__file__))
who = next((a for a in sys.argv[1:] if a in ("bard", "matsu", "wall")), "bard")
plan = next((a for a in sys.argv if a in ("lose", "fin", "toss", "slow")), "win")
secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 75.0
kind = "sumai_" + who
tmp = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "tmp", "bot"); os.makedirs(tmp, exist_ok=True)
open(os.path.join(tmp, "sumai.sk"), "w", newline="\n").write(
    'newthread().start( @(){ sleep( 1200); local r = ::Rokugan.miniGame( "%s"); printf( "[RT] sumai test: result %%d\\n", r); sleep( 500); ::rpgvar["G499"] = true; });\n' % kind)
out = os.path.join(HERE, "..", "_art", "preview", "bot", "sumai")
bx, bz = playbot.block("M511", 32, 32)
playbot.launch("sumai", "M511", bx, bz, ["evalf tmp/bot/sumai.sk", "until G499 %d" % int((secs - 22) * 1000)], vars_="G000", lv="20", lead="P103", secs=secs,
               quiet=True, fast="--normal" not in sys.argv, extra=["mini " + plan, "minishot sumai"] + (["minihard"] if "--hard" in sys.argv else []))
for ln in open(os.path.join(out, "log.txt"), errors="replace"):
    if ("sumai" in ln or "xception" in ln or "rror" in ln) and "waiting" not in ln and "id=16" not in ln:
        print(ln.rstrip()[:200])
playbot.convert_shots("sumai", out)
