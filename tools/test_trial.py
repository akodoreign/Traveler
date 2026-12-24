"""Engine test of the Phoenix trial (plugin RokuganTrial.sk, resource/trial/phoenix_trial.json) through playbot.
python -E tools/test_trial.py CASE [CASE ...] | all  [--hard]        (cases below; shots: _art/preview/bot/trial_<case>/)

The bot stands in Kyuden Isawa (M288) and runs ::Rokugan.miniGame("trial") from its thread exactly as an event would
(tools/test_trial.sk). -rtmini picks the self-play route, -rttrialrec the court record (instead of the story flags, so
the investigation's flags need not be set). Each case states the verdict it must reach (G1700: 1 death, 2 exile,
3 atonement, 4 + Haruki shares the blame, 5 + the gallery agent exposed, 6 both) and the lanterns left.
Kills nothing it did not start (engine_lock)."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import playbot  # noqa: E402

FULL = "all"
HARD = "--hard" in sys.argv
if HARD:
    sys.argv.remove("--hard")
NO_VOID = "E02,E04,E06,E07,E08,E11"                    # no splinters / lantern (void), no roster (premed)
NO_LETTER = "E02,E03,E04,E06,E07,E08,E09"              # "The Consumer" never retrieved, no lens: the letter stands
CASES = {   # name: (plan, record, expected result code, expected verdict, expected lanterns or None)
    "perfect": ("perfect", FULL, 1, 6, 5),             # every lie broken, both side paths, the agent unmasked, shared
    "penalty": ("penalty", FULL, 1, 5, 3),             # two wrong objections (two lanterns out), agent, no sharing
    "share": ("share", FULL, 1, 4, 5),                 # keys + side contradictions + Haruki shares the blame
    "atone": ("atone", FULL, 1, 3, 5),                 # keys + side contradictions only
    "exile": ("keys", FULL, 1, 2, 5),                  # only the key contradictions: "herself" not shown enough
    "lose": ("lose", FULL, 2, 1, 0),                   # wrong objections until the lanterns are out; declines a retry
    "retry": ("lose,atone", FULL, 1, 3, 5),            # loses, "Try again?" -> Yes, then wins the atonement route
    "missing_void": ("atone", NO_VOID, 1, 2, 5),       # a thin investigation: no void, no roster -> exile
    "missing_letter": ("atone", NO_LETTER, 2, 1, 5),   # the forged letter can't be broken: the conspiracy stands
}


def run(case):
    plan, rec, want_r, want_v, want_l = CASES[case]
    want_l = max(0, want_l - 2) if HARD and want_l is not None else want_l     # (Hard: three lanterns, not five)
    name = "trial_" + case + ("_hard" if HARD else "")
    bx, bz = playbot.block("M653", 13, 27)              # the Council court, at the defense bench (3D: the cast on it)
    lines = ["wait 1500", "evalf ../../tools/test_trial.sk", "wait 1500", "shot after"]
    kept, timed_out = playbot.launch(name, "M653", bx, bz, lines, vars_="G1731,G1732", lv="40", lead="P104",
                                     secs=600.0, quiet=True, fast="--normal" not in sys.argv,
                                     extra=["mini " + plan, "minishot " + name, "trialrec " + rec] + (["minihard"] if HARD else []))
    res = None
    logp = os.path.join(HERE, "..", "_art", "preview", "bot", name, "log.txt")     # (playbot keeps only its own KEEP
    if os.path.exists(logp):                                                    #  lines: read the whole log)
        kept = [ln[ln.find("[RT]"):] for ln in open(logp, encoding="utf-8", errors="replace").read().splitlines()
                if "[RT]" in ln or "xception" in ln]
    for ln in kept:
        if any(k in ln for k in ("TRIAL", "trial: testimony", "trial: verdict", "trial: penalty", "rror", "xception",
                                 "mini-game")):
            print("  " + ln[:200])
        m = re.search(r"TRIAL RESULT (\d+) verdict (\d+) lanterns (-?\d+)", ln)
        if m:
            res = tuple(int(g) for g in m.groups())
    ok = res is not None and res[0] == want_r and res[1] == want_v and (want_l is None or max(res[2], 0) == want_l)
    print("--", case, "TIMED OUT" if timed_out else "", "PASS" if ok else "FAIL", "got", res, "want",
          (want_r, want_v, want_l), "->", os.path.normpath(os.path.join(HERE, "..", "_art", "preview", "bot", name)))
    return ok


def main():
    args = [a for a in sys.argv[1:] if a != "--normal"]                      # (--normal: with the voices)
    names = list(CASES) if not args or args[0] == "all" else args
    bad = [n for n in names if not run(n)]
    print("ALL PASS" if not bad else "FAILED: " + " ".join(bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
