"""One photograph of each location without the interface for tools/cpp/map_colours.cpp.
Use noon except for the dry land bridge, which is accessible at dawn. Set TRAVELER_REMASTER to override the output root.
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
OUT = Path(os.environ.get("TRAVELER_REMASTER", "E:/TravelerStage/remaster")) / ("maps_with" if "--with" in sys.argv else "maps")
MAPS = HERE.parent / "_tools/rpgcobo-tool/project/data/map.json"
EXTRA = ["clock 12.0"] if "--with" in sys.argv else ["plaincolours", "clock 12.0"]                    # --with: as the player sees it, with each map's own colours
PREPARE = """// In this survey process only, wait for interaction before starting a scene.
local map = ::conf.map["%s"];
if( map && map["event"]) foreach( event in map.event){
    if( event && event["page"]) foreach( page in event.page){
        if( page["trigger"] == 5 || page["trigger"] == 6) page.trigger = 0;
    }
}
if( ::rpgstat) ::rpgstat.gvarmap["RTCLOCK"] <- %d.0;
"""
SHOT = """::rpgstage.subthread( function(){
	local st = ::rpgstage, lyr = ::rootview.findChild( "stage"), hid = [];
	if( st.mapid != "%s" || st["battle"]) return;
	foreach( c in lyr.parent.children) if( c != lyr && c.visible){ c.setVisible( false); hid .. c; }
	foreach( c in lyr.children) foreach( d in c.children) if( d != st.view3d && d.visible){ d.setVisible( false); hid .. d; }
	sleep( 350);
	if( st == ::rpgstage && st.mapid == "%s" && !st["battle"]) ::Rokugan.rtshot( "tmp/rt_shot/bot_%s_%s.raw");
	foreach( c in hid) c.setVisible( true);
});
"""


def is_redirect(m):
    """Legacy room IDs that immediately move the party to a castle floor."""
    event = (m.get("event") or {}).get("#1#", {})
    pages = event.get("page") or []
    if len(pages) != 1 or event.get("reqs0") or pages[0].get("reqs") or pages[0].get("trigger") != 6:
        return False
    cmds = pages[0].get("cmdblock") or []
    return len(cmds) == 1 and cmds[0].get("cmd") == "cmd_mapmove" and bool((cmds[0].get("dest") or {}).get("mapid"))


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
    data = {k: m for k, m in data.items() if m.get("size") and k != "M000" and not is_redirect(m)}
    for mid, m in data.items():                                              # (events stand on half-metre blocks)
        at = [(e["pos"][0] / 2, e["pos"][2] / 2) for e in (m.get("event") or {}).values()
              if e.get("pos") and e.get("role") not in ("enemy", "portal")]
        if at:
            cx, cz = m["size"][0] / 4, m["size"][2] / 4
            dest.setdefault(mid, min(at, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cz) ** 2))
        dest.setdefault(mid, (m["size"][0] / 4, m["size"][2] / 4))
        # A return point can be the exit itself. Step inland before the
        # field controller can carry the photographer through the door.
        portals = [(e["pos"][0], e["pos"][2]) for e in (m.get("event") or {}).values()
                   if e.get("role") == "portal" and e.get("pos")]
        x, z = dest[mid]
        for dx, dz in ((0, 0), (0, 3), (0, -3), (-3, 0), (3, 0)):
            bx, bz = 2 * (x + dx), 2 * (z + dz)
            if (0 < bx < m["size"][0] and 0 < bz < m["size"][2]
                    and all((bx-px)**2 + (bz-pz)**2 >= 16 for px, pz in portals)):
                dest[mid] = (x + dx, z + dz)
                break
    # The ordinary arrival tiles here trigger dialogue and a second map move.
    dest.update(M212=(40, 10.5), M236=(15, 10))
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
    # A noon visit to M212 evacuates the party to M236. Use the low tide at dawn.
    items = sorted(items, key=lambda item: item[0] == "M212")
    steps = ["wait 1200"]
    preview = HERE.parent / "_art/preview/bot" / name
    for mid, (x, z) in items:                                               # (metres; the warp counts half-metre blocks)
        f = scripts / f"{name}_{mid}.sk"
        (preview / f"{name}_{mid}.png").unlink(missing_ok=True)
        f.write_text(SHOT % (mid, mid, name, mid), encoding="utf8")
        prepare = scripts / f"{name}_{mid}_prepare.sk"
        prepare.write_text(PREPARE % (mid, 6 if mid == "M212" else 12), encoding="utf8")
        steps += ["evalf " + str(prepare), f"warp {mid} {2 * x:g} {2 * z:g}", "wait 1700", "evalf " + str(f), "wait 650"]
    # playbot computes spawn height via gen_maps.make. Imported maps and
    # interiors have no generator. Start at the garrison and warp to each target.
    playbot.launch(name, "M101", 101, 20, steps, lead="P107", lv="99", party="", secs=40 + 10 * len(items), quiet=True, extra=EXTRA, hidden=True)
    missing = []
    for mid, _ in items:
        f = preview / f"{name}_{mid}.png"
        if f.exists():
            with Image.open(f) as picture:
                temporary = OUT / f"{name}_{mid}.part"
                picture.convert("RGB").save(temporary, format="PNG")
                temporary.replace(OUT / f"{mid}.png")
            f.unlink()
        else:
            missing.append(mid)
        (scripts / f"{name}_{mid}.sk").unlink()
        (scripts / f"{name}_{mid}_prepare.sk").unlink()
    if missing:
        raise RuntimeError("Missing captures for " + ", ".join(missing))
    print(name, len(items), "of", len(items))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    NAMES = [a for a in sys.argv[1:] if a[0] != "-"]
    targets = places()
    unknown = set(NAMES) - targets.keys()
    if unknown:
        sys.exit("Unknown or redirected maps: " + ", ".join(sorted(unknown)))
    todo = [(m, p) for m, p in sorted(targets.items()) if (m in NAMES if NAMES else not (OUT / f"{m}.png").exists())]
    jobs = [(f"mapfoto{i // 14}", todo[i:i + 14]) for i in range(0, len(todo), 14)]
    failed = False
    with ThreadPoolExecutor(2) as pool:
        for line in pool.map(batch, jobs):
            print(*line, flush=True)
            failed |= "FAILED" in line
    if failed:
        sys.exit(1)
