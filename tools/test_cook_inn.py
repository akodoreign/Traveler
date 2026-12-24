"""The cook at an inn, as the player meets them: Sayo talks, cooks, gets the food (and the robe).   python tools/test_cook_inn.py M967 [--dish 0|1|2] [--lead P100] [--plan win]"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import json
import playbot  # noqa: E402
import cooking_data as C  # noqa: E402
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
m = sys.argv[1]; which, who, mdl, pos = C.COOKS[m][:4]; lead = opt("--lead", "P107"); name = "inn_%s_%s_%s" % (which, lead, opt("--dish", "0"))
tmp = os.path.join(playbot.TOOL, "tmp", "bot"); os.makedirs(tmp, exist_ok=True)
open(os.path.join(tmp, name + ".sk"), "w", newline="\n").write("""::Rokugan.cookPick <- %s; ::rpgstat.money = 500;
foreach( id in ::Rokugan.COOK.%s.item) printf( "[RT] INN have %%S %%d\\n", id, ::rpgstat.countItems( id, false));
local f = ::Rokugan.cookAt.bindenv( ::Rokugan);
::Rokugan.cookAt = function( w){ local r = f( w); printf( "[RT] INN result %%d\\n", r); ::rpgvar["G499"] = true; return r; };""" % (opt("--dish", "0"), which))
open(os.path.join(tmp, name + "_end.sk"), "w", newline="\n").write("""foreach( id in ::Rokugan.COOK.%s.item) printf( "[RT] INN got %%S %%d\\n", id, ::rpgstat.countItems( id, false));
printf( "[RT] INN zeni %%d robe %%d G1231 %%S\\n", int( ::rpgstat.money), ::rpgstat.countItems( "A219", false), "" .. ::rpgvar["G1231"]);""" % which)
key = [k for k, e in json.load(open(C.P("map.json"), encoding="utf8"))[m]["event"].items() if e["name"] == "*custom-cook"][0]
bx, bz = playbot.block(m, pos[0], pos[2] - 2) if m in playbot.gm.ROOM_DIMS or m in playbot.gm.ROOM_OFS or m != "M424" else (pos[0], pos[2] - 2)      # (M424 is out of doors: the built map's own blocks)
kept, late = playbot.launch(name, m, bx, bz, ["evalf tmp/bot/%s.sk" % name, "wait 800", "shot before", "talkto %d %d" % (pos[0], pos[2]), "until G499 %d" % int((float(opt("--secs", "110")) - 25) * 1000), "wait 1500", "shot after", "evalf tmp/bot/%s_end.sk" % name, "wait 400"], lead=lead, lv="20", choice="0", secs=float(opt("--secs", "110")), quiet=True,
                            extra=["mini " + opt("--plan", "win")])
for ln in open(os.path.join(HERE, "..", "_art", "preview", "bot", name, "log.txt"), errors="replace").read().splitlines():
    if re.search(r"INN |cooking|xception|ERROR|\.sk:\d+|message|MSG|talk", ln) and not re.search("sharedstat", ln): print(ln[max(0, ln.find("[RT]")):][:170])
print("TIMED OUT" if late else "finished")
