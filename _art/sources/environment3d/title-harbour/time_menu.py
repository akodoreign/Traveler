"""Times the title load and exercises the menu: Continue (load screen; the test player skips menu_load), then New
Game (map move to the start map). Polls the run's log for timestamps."""
import subprocess, sys, time
from pathlib import Path
pick = sys.argv[1]
log = Path(__file__).resolve().parents[4] / f"_art/preview/bot/title_menu{pick}/log.txt"
if log.exists():
    log.unlink()
p = subprocess.Popen([sys.executable, "-E", "capture_title.py", "menu" + pick, "--shots", "2", "--first", "6000", "--gap", "8000",
                      "--secs", "60", "--pick", pick])
t0, marks = time.time(), {}
keys = {"arg": "[RT] arg 2 M000", "arrive": "[RT] ARRIVE M000", "env": "[ENV] M000", "skip_load": "skip menu_load",
        "pick": "TITLE picked", "leave": "[RT] ARRIVE"}
while p.poll() is None:
    if log.exists():
        text = log.read_text(errors="replace")
        for k, v in keys.items():
            if k not in marks and v in text and (k != "leave" or text.count("[RT] ARRIVE") > 1):
                marks[k] = round(time.time() - t0, 1)
    time.sleep(.2)
print(marks)
text = log.read_text(errors="replace")
for ln in text.splitlines():
    if any(k in ln for k in ("[RT] ARRIVE", "TITLE", "skip menu", "rror", "[ENV]")):
        print(ln[:160])
