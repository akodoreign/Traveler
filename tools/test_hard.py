"""Every mini game on Hard, playing itself: once badly, once well.   python tools/test_hard.py [KIND,KIND..] [--plan lose,win] [--secs N]
Pictures: _art/preview/bot/hard/ ."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import playbot  # noqa: E402
ALL = ["memory", "ink", "kitsuki", "rings", "yumi", "race", "yabusame", "go"]          # (the trial needs its court and its cast: tools/test_trial.py --hard)
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
kinds = sys.argv[1].split(",") if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ALL
tmp = os.path.join(playbot.TOOL, "tmp", "bot"); os.makedirs(tmp, exist_ok=True)
open(os.path.join(tmp, "hard.sk"), "w", newline="\n", encoding="utf-8").write("""
newthread().start( @(){
	sleep( 1500);
	local at = ::arguments.indexOf( "-rtminishot");
	foreach( k in [%s]){
		if( at >= 0) ::arguments[at + 1] = "hard_" .. k;
		local z = int( ::rpgstat.money), t = skGetTime();
		local r = ::Rokugan.miniGame( k);
		printf( "[RT] HARD %%S result %%d zeni %%d secs %%d\\n", k, r, int( ::rpgstat.money) - z, int( (skGetTime() - t) / 1000));
		sleep( 600);
	}
	::rpgvar["G499"] = true;
});
""" % ", ".join('"%s"' % k for k in kinds))
bx, bz = playbot.block("M511", 32, 32); secs = float(opt("--secs", "300"))
_, late = playbot.launch("hard", "M511", bx, bz, ["evalf tmp/bot/hard.sk", "until G499 %d" % int((secs - 20) * 1000)], vars_="G000", lv="22", secs=secs, quiet=True,
                         extra=["mini " + opt("--plan", "lose,win"), "minishot hard", "minihard"])
for ln in open(os.path.join(HERE, "..", "_art", "preview", "bot", "hard", "log.txt"), errors="replace").read().splitlines():
    if re.search(r"HARD |round \d+ (over|starts|begins)|xception|ERROR|stalled|penalty|\.sk:\d+", ln) and not re.search("id=16|sharedstat", ln):
        print(ln[max(0, ln.find("[RT]")):][:170])
print("TIMED OUT" if late else "finished")
