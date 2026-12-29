"""The "too strong for you yet" warning in the game: Natsuko level 8 on M140, with Togashi Yosai and without, and level 30,
where nobody says a word.   python tools/test_warning.py [yosai|alone|strong]"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import playbot  # noqa: E402
for who in [a for a in sys.argv[1:]] or ["yosai", "alone", "strong"]:
    name = "warn_" + who
    playbot.launch(name, "M101", 40, 40, ["wait 1200", "warp M140 30 30", "wait 1500", "shot w0", "wait 1500", "shot w1", "wait 2000", "shot w2", "wait 6000", "shot w3"], vars_="G040,G054,G2511",
                   lv="30" if who == "strong" else "8", lead="P100", party="" if who == "alone" else "P132", secs=60, quiet=True, fast=False)
    log = open(os.path.join(HERE, "..", "_art", "preview", "bot", name, "log.txt"), errors="replace").read()
    print(who); [print("  ", l[l.find("[RT]"):][:170]) for l in log.splitlines() if re.search(r"too strong|voice \"|xception|\.sk:\d+|BOT shot", l) and "id=16" not in l][:14]
