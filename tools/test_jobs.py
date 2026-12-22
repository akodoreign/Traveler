"""Jobs and traits as the game gives them (user 2026-12-21: the balance fights were "not considering job and traits from
jobs in combat"). One engine run asks the game which jobs each traveler can pick and what each changes; the rest checks
the parties tools/balance_encounters.py fights with.
python -E tools/test_jobs.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import balance_encounters as be  # noqa: E402
import encounter_context as ec  # noqa: E402
import playbot  # noqa: E402

SK = """local stat = @( p, tag) printf( "[RT] JT %S %S HP%d MP%d ATK%d DEF%d EVA%d MDEF%d\\n", p.dataid, tag, p.MAXHP, p.MAXMP, p.PATK, p.PDEF, p.PEVA, p.MDEF);
foreach( g in ["G1255", "G1261", "G1267", "G1273", "G1276"]) ::rpgvar[g] = true;
foreach( pid in ["P100","P101","P102","P103","P104","P105","P106","P107","P122","P132"]){
	local p = ::rpgstat.playermap[pid];
	p.setLV( 40);
	::Rokugan.ensureJobs( p);
	stat( p, "plain-0");
	foreach( j in clone p.ownjobs) if( j && j.data["rt_perks"]) foreach( l in [1, 4, 7, 10]){
		j.JOBLV = l; p.setJob( 0, j);
		stat( p, j.dataid .. "-" .. l);
		if( l == 10){
			::Rokugan.ensureJobs( p);
			foreach( o in j.data.lvoption) if( o["opttype"] == "opt_getjob")
				printf( "[RT] JT learn %S %S %S\\n", pid, j.dataid, p.ownjobs.find( @( v) v && v.dataid == o["jobid"]) ? "yes" : "NO");
		}
		j.JOBLV = 1;
	}
}
"""
#   job -> what its perks add to the plain numbers at job Lv 10
GAIN = {"J018": dict(DEF=1.2, ATK=1.15, EVA=10), "J014": dict(MP=1.2), "J020": dict(DEF=1.2, HP=1.15, ATK=1.1),
        "J022": dict(ATK=1.1), "J023": dict(EVA=10, MDEF=1.2), "J001": dict(DEF=1.2)}

bad = done = 0


def check(ok, what):
    global bad, done
    done += 1
    if not ok:
        bad += 1
        print("WRONG", what)


def main():
    folder = os.path.join(be.TOOL, "tmp", "bot")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "jobtest.sk"), "w", newline="\n") as f:
        f.write(SK)
    playbot.launch("jobtest", "M640", 74, 8, ["evalf tmp/bot/jobtest.sk"], "G861", "40", "", "", 50.0, quiet=True, lead="P105")
    log = open(os.path.join(HERE, "..", "_art", "preview", "bot", "jobtest", "log.txt"), errors="replace").read()
    stats = {}
    for pid, jid, lv, rest in re.findall(r"JT (P\d+) (\w+)-(\d+) (HP.*)", log):
        stats[pid, jid, int(lv)] = {k: int(v) for k, v in re.findall(r"([A-Z]+)(-?\d+)", rest)}
    for pid, own in sorted(ec.OWN_JOB.items()):
        check((pid, own, 10) in stats, "%s can wear the own job %s" % (pid, own))
        for jid in ("J001", "J020", "J021", "J022", "J023"):
            check((pid, jid, 10) in stats, "%s can wear the quest job %s once learned" % (pid, jid))
    for (pid, jid, lv), got in stats.items():
        if lv != 10:
            continue
        plain = stats[pid, "plain", 0]
        for k, base in plain.items():
            g = GAIN.get(jid, {}).get(k, 1.0)
            want = base + g if k == "EVA" and g > 1 else base * g
            check(abs(got[k] - want) <= 2, "%s %s: %s is %d, expected %d" % (pid, jid, k, got[k], want))
    check("learn" in log and not re.search(r"JT learn .* NO", log), "every job teaches its trait at Lv 10")
    check("threw" not in log, "no script errors")

    for c in ec.plan(be.PARTY):
        for build in ("min", "typical"):
            plain = ec.spec(c, build)
            spec = ec.jobs_spec(plain, c["level"])
            members = [c["lead"]] + c["party"]
            worn = dict(re.findall(r"(P\d+)\+(J0\d\d)\+\d+", spec))
            want = {p: ec.OWN_JOB[p] for p in members if p in ec.OWN_JOB}
            if worn != want or ec.parse_spec(spec)[:2] != ec.parse_spec(plain)[:2]:
                check(False, "%s %s: %s" % (c["key"], build, spec))
    check(True, "")
    print("%d of %d checks right" % (done - bad, done))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
