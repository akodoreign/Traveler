"""Walk into a castle rival of Shizue's and let the challenge play itself; photograph it.
    python tools/test_mawashi.py [RIVAL 0-5] [win|fin|lose|slow] [--belt A213] [--hard] [--secs N]
    python tools/test_mawashi.py all A213,A214  one bout with each of these belts, against the rivals in turn
    python tools/test_mawashi.py crown        the bout that wins the Grand Champion's mawashi"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mawashi_quest as mq  # noqa: E402
import playbot  # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
crown = "crown" in sys.argv
many = arg("all", "").split(",") if "all" in sys.argv else []
i = next((int(a) for a in sys.argv[1:] if a.isdigit() and len(a) == 1), 0)
plan = next((a for a in sys.argv if a in ("win", "lose", "fin", "slow", "toss")), "fin")
secs = float(arg("--secs", 150))
r = mq.RIVALS[i]
name = "maw_" + ("all_" + many[0] if many else "crown" if crown else r["id"] + ("_" + arg("--belt", "") if "--belt" in sys.argv else ""))
tmp = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "tmp", "bot")
os.makedirs(tmp, exist_ok=True)
sk = ""
if "--belt" in sys.argv:
    sk += '::Rokugan.mawashiGive( "%s"); ::Rokugan.mawashiPick( "%s");\n' % ((arg("--belt", ""),) * 2)
if not crown and not many:
    belt = arg("--belt", "A211")
    assert belt in {b["id"] for b in mq.BELTS}
    sk += '::Rokugan.mawashiHer().setEquip( 3, RPGObject.create( "%s"));\n' % belt
if crown:
    sk += ('local st = ::Rokugan.mawashiState(); st.hard.sumai_bard <- true; st.hard.sumai_matsu <- true;\nnewthread().start( @(){ sleep( 1000); local r = ::Rokugan.miniGame( "sumai_wall_hard");'
           ' printf( "[RT] mawashi test: %d, belts %d\\n", r, length( ::Rokugan.mawashiOwned())); ::rpgvar["G1231"] = r; });\n')
open(os.path.join(tmp, name + ".sk"), "w", newline="\n").write(sk or "local a = 1;\n")
if many:
    sk += 'newthread().start( @(){ sleep( 1000); local ids = %s, foes = ["sumai_tetsuko", "sumai_genzo", "sumai_omasa", "sumai_gohei", "sumai_rikiko", "sumai_matsu"]; foreach( i, id in ids){ ::Rokugan.mawashiGive( id); ::Rokugan.mawashiPick( id); printf( "[RT] mawashi test: %%S\\n", id); ::Rokugan.miniGame( foes[i %% 6]); sleep( 500); } ::rpgvar["G1231"] = 1; });\n' % str(many).replace("'", '"')
    open(os.path.join(tmp, name + ".sk"), "w", newline="\n").write(sk)
    crown = True
x, _, z = (46, 10, 40) if crown else r["at"]
steps = ["evalf tmp/bot/%s.sk" % name] + ([] if crown else ["goto %d %d 15000" % (x, z + 2)]) + ["until G1231 %d" % int((secs - 40) * 1000), "wait 5000", "shot after", "wait 12000"]
playbot.block = lambda m, a, b: (a, b)
playbot.launch(name, "M511" if crown else r["map"], x, z + (0 if crown else 24), steps, vars_="G491", lv="30", lead="P103", secs=secs, quiet=True, fast="--normal" not in sys.argv,
               extra=["mini " + plan, "minishot " + name] + (["minihard"] if "--hard" in sys.argv else []))
out = os.path.join(HERE, "..", "_art", "preview", "bot", name)
for ln in open(os.path.join(out, "log.txt"), errors="replace"):
    if any(k in ln for k in ("mawashi", "sumai", "xception in", "threw", "MSG", "rror ")) and "waiting" not in ln and "id=" not in ln:
        print(ln.rstrip()[:210])
playbot.convert_shots(name, out)
print(sorted(f for f in os.listdir(out) if f.endswith(".png")))
