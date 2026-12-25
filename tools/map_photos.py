"""One photograph of every map, taken by the game itself at noon without the interface, for tools/cpp/map_colours.cpp.
    venv/Scripts/python -X utf8 -E tools/map_photos.py [--with] [MAP ...]      -> E:/TravelerStage/remaster/maps/<map>.png (all: only those missing)"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import current_thread

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = Path("E:/TravelerStage/remaster/maps" + ("_with" if "--with" in sys.argv else ""))
MAPS = HERE.parent / "_tools/rpgcobo-tool/project/data/map.json"
EXTRA = ["clock 12.0"] if "--with" in sys.argv else ["plaincolours", "clock 12.0"]                    # --with: as the player sees it, with each map's own colours
SHOT = """::rpgstage.subthread( function(){
	local st = ::rpgstage, lyr = ::rootview.findChild( "stage"), hid = [];
	foreach( c in lyr.parent.children) if( c != lyr && c.visible){ c.setVisible( false); hid .. c; }
	foreach( c in lyr.children) foreach( d in c.children) if( d != st.view3d && d.visible){ d.setVisible( false); hid .. d; }
	sleep( 350);
	::Rokugan.rtshot( "tmp/rt_shot/bot_%s_%s.raw");
	foreach( c in hid) c.setVisible( true);
});
"""


def places():
    data = json.loads(MAPS.read_text(encoding="utf8"))
    dest = {}

    def walk(o):
        if isinstance(o, dict):
            d = o.get("dest")
            if isinstance(d, dict) and d.get("mapid") and d.get("pos"):
                dest.setdefault(d["mapid"], (d["pos"][0], d["pos"][2]))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(data)
    data = {k: m for k, m in data.items() if m.get("size") and k != "M000"}   # (M000: the title, no place)
    for mid, m in data.items():                                              # (events stand on half-metre blocks)
        at = [(e["pos"][0] / 2, e["pos"][2] / 2) for e in (m.get("event") or {}).values() if e.get("pos")]
        if at:
            cx, cz = m["size"][0] / 4, m["size"][2] / 4
            dest.setdefault(mid, min(at, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cz) ** 2))
        dest.setdefault(mid, (m["size"][0] / 4, m["size"][2] / 4))
    return {k: v for k, v in dest.items() if k in data}


def batch(job):
    """In a process of its own: playbot keeps the window it took in a global."""
    name, items = job
    env = dict(os.environ, TRAVELER_WINDOW="w3") if current_thread().name.endswith("_0") and (HERE.parent / "_tools/rpgcobo-tool-w3").exists() else None
    code = f"import sys; sys.path.insert(0, {str(HERE)!r}); import map_photos; map_photos.take({name!r}, {items!r})"
    # (the flag travels along)
    r = subprocess.run([sys.executable, "-X", "utf8", "-E", "-c", code, *[a for a in sys.argv if a == "--with"]], capture_output=True, text=True, cwd=HERE.parent, env=env)
    return r.stdout.strip().splitlines()[-1:] if not r.returncode else [name, "FAILED", *r.stderr.strip().splitlines()[-1:]]


def take(name, items):
    import playbot
    scripts = OUT / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    noon = scripts / f"{name}_noon.sk"                                      # (a scene may have moved the clock on the map before)
    noon.write_text('if( ::rpgstat) ::rpgstat.gvarmap["RTCLOCK"] <- 12.0;\n', encoding="utf8")
    steps = ["wait 1200"]
    for mid, (x, z) in items:                                               # (metres; the warp counts half-metre blocks)
        f = scripts / f"{name}_{mid}.sk"
        f.write_text(SHOT % (name, mid), encoding="utf8")
        steps += ["evalf " + str(noon), f"warp {mid} {2 * x:g} {2 * z:g}", "wait 1700", "evalf " + str(f), "wait 650"]
    first, (x, z) = items[0]
    playbot.launch(name, first, int(2 * x), int(2 * z), steps, lead="P107", party="", secs=40 + 10 * len(items), quiet=True, extra=EXTRA)
    got = 0
    for mid, _ in items:
        f = HERE.parent / "_art/preview/bot" / name / f"{name}_{mid}.png"
        if f.exists():
            Image.open(f).convert("RGB").save(OUT / f"{mid}.png")
            f.unlink()
            got += 1
        (scripts / f"{name}_{mid}.sk").unlink()
    print(name, got, "of", len(items))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    NAMES = [a for a in sys.argv[1:] if a[0] != "-"]
    todo = [(m, p) for m, p in sorted(places().items()) if (m in NAMES if NAMES else not (OUT / f"{m}.png").exists())]
    jobs = [(f"mapfoto{i // 14}", todo[i:i + 14]) for i in range(0, len(todo), 14)]
    with ThreadPoolExecutor(2) as pool:
        for line in pool.map(batch, jobs):
            print(*line, flush=True)
