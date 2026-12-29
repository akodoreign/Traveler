"""Portraits for the turn-order bar, photographed in the game itself: everyone who can fight, in their real clothes and light.
Each figure is taken before a dark and a light ground; tools/cpp/portrait_frame.cpp cuts them out and sets them in lacquer frames.

    venv/Scripts/python -X utf8 -E tools/portrait_shots.py [shoot [KEY ...]] [frame]
Shots: E:/TravelerStage/remaster/portraits/shots, results: remaster/out/resource/efx/portrait/_look_<key>[@cast]_<player|enemy>.png
"""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

import human_fit as hf
import playbot

HERE = Path(__file__).resolve().parent
WORK = Path("E:/TravelerStage/remaster/portraits")
OUT = Path("E:/TravelerStage/remaster/out")
SCRIPT = """local st = ::rpgstage, base = Vector3D( 60.0, st.player3d.pos.y, 30.0);
::portraits <- function(){
	sleep( 300);
	foreach( e in st.events) if( e["rp3d"]) try{ e.rp3d.setVisible( false); }catch( ex){}
	st.player3d.setVisible( false);
	local cam = RPGCameraworkFixed( { mkid="-" });
	st.camfade = null; cam.fovy = 24.0;
	local lyr = ::rootview.findChild( "stage");
	foreach( c in lyr.parent.children) if( c != lyr) c.setVisible( false);
	foreach( c in lyr.children) foreach( d in c.children) if( d != st.view3d) d.setVisible( false);
	foreach( c in st.view3d.children) c.setVisible( false);
	local plain = [];
	foreach( f in ["dark", "light"]){ local t = Texture(); t.load( ::getResource( "/tmp/studio_keys/ground_" .. f .. ".png").getContent(), 0); plain .. t; }
	local pass = st.view3d.renderer.bgpass;
	local list = decodeJSON( ::getResource( "/tmp/studio_keys/%(name)s.json").loadData());
	foreach( n, one in list){
		local a = null;
		try{
			if( one.foe) a = ::Rokugan.createNativeFoe( { mdlid=one.key, name=one.name, LV=0 });
			else{ local d = ::rpgstat.playermap["P100"].data; local pc = clone (d["mdl"] || ::rpgres[d.mdlid]); pc.pic3d = "/tmp/studio_keys/" .. one.key .. ".png"; a = ::Rokugan.createNativeChara( { mdl=pc }); }
			if( !a || !a["nativeBody"]){ printf( "TEST none %%s\\n", one.file); continue; }
			a.pos( Vector3D( base)); a.rot.setHPB( one.turn * Math.DTOR, 0, 0); a.matdirty = true;
			st.scn.addObject( a);
			a.nativeBody.rot.setHPB( -Math.HPI, 0, 0);
			local layer = a.anime2( { id="stand" }), at = a.animemap["stand"];
			if( layer && at){ layer.frametime = float( at.st) + 1.0; layer.animating = false; }
			local s = a.nativeBody.scale.y;
			cam.to( Vector3D( base).add( 0, one.y * s, 0)); cam.hpb( 0, one.down * Math.DTOR, 0); cam.zoom = one.size * s;
			st.camwork = cam; st.camfade = null;
			sleep( n ? 200 : 1500);
			foreach( g, t in plain){ pass.m.tex0 = t; sleep( 60); ::Rokugan.rtshot( "tmp/rt_shot/bot_%(name)s_" .. one.file .. "~" .. g .. ".raw"); }
		}catch( ex){ printf( "TEST failed %%s\\n", one.file); printexception( ex); }
		if( a) a.kill();
	}
	printf( "TEST done %%d\\n", length( list));
	printf( "[RT] BOT finished\\n");
};
st.subthread( ::portraits);
"""


def middle(key, people, foes):
    """Where the head is (height, and the height the picture should show), in the units of the model."""
    if key in people:
        m = hf.Mesh(hf.read(f"resource/native_human/{people[key]['face']}.mdl"))
        p = np.asarray(m.stream[0])
        top, low = np.percentile(p[:, 1], 99.5), np.percentile(p[:, 1], 4)
        return float((top + low) / 2 - 1.0), float(min(max((top - low) * 1.36, 27), 38)), -5, -24
    new = OUT / f"resource/native_foe/{key}.mdl"
    m = hf.Mesh(new.read_bytes() if new.exists() else hf.read(f"resource/native_foe/{key}.mdl"))
    p = np.asarray(m.stream[0])
    size = p.max(0) - p.min(0)
    y, tall = float((p[:, 1].max() + p[:, 1].min()) / 2), float(max(size[1], (size[0] + size[2]) / 2 * .9) * 1.06)
    return y, tall, -8, -20


def head_crop(key, y, tall):
    """The part of a creature's picture that shows its head and shoulders: size and height of the middle (0 top, 1 bottom)."""
    new = OUT / f"resource/native_foe/{key}.mdl"
    m = hf.Mesh(new.read_bytes() if new.exists() else hf.read(f"resource/native_foe/{key}.mdl"))
    names = [b.lower() for b in m.bones]
    p, joint, weight = np.asarray(m.stream[0]), np.asarray(m.stream[6]), np.asarray(m.stream[7])
    main = np.take_along_axis(joint, weight.argmax(1)[:, None], 1)[:, 0]
    head = np.isin(main, [i for i, b in enumerate(names) if "head" in b or "skull" in b])
    if head.sum() < 30:
        return 1.0, .5
    h = p[head]
    size = min(1.0, max(float(np.ptp(h[:, 1])) * 1.75, float(np.ptp(h[:, 2])) * 1.25, tall * .42) / tall)
    return size, .5 - (float(h[:, 1].max() + h[:, 1].min()) / 2 - y - size * tall * .06) / tall


def subjects():
    people = json.load(open(HERE.parent / "_tools/rpgcobo-tool/project/resource/native_human/index.json", encoding="utf8"))
    foes = json.loads(hf.read("resource/native_foe/index.json"))
    out = []
    for key in sorted(set(people) | set(foes)):
        y, size, down, turn = middle(key, people, foes)
        out.append({"key": key, "file": key, "name": "", "foe": key in foes, "y": y, "size": size, "down": down, "turn": turn})
        for name, cast in foes.get(key, {}).get("castForName", {}).items():
            out.append({**out[-1], "file": f"{key}@{cast}", "name": name})
    return out


def shoot(which):
    everyone = [s for s in subjects() if not which or any(w == s["key"] or w == s["file"] for w in which)]
    keys = HERE.parent / "_tools/rpgcobo-tool/project/tmp/studio_keys"
    keys.mkdir(parents=True, exist_ok=True)
    for name, c in (("dark", 24), ("light", 150)):
        Image.new("RGB", (16, 8), (c, c, c)).save(keys / f"ground_{name}.png")
    for s in everyone:
        Image.new("RGBA", (8, 8), (255, 255, 255, 255)).save(keys / f"{s['key']}.png")
    (WORK / "shots").mkdir(parents=True, exist_ok=True)
    from concurrent.futures import ProcessPoolExecutor
    half = [everyone[0::2], everyone[1::2]] if len(everyone) > 8 else [everyone]
    with ProcessPoolExecutor(len(half)) as pool:
        for lines in pool.map(run, [f"portraits{i}" for i in range(len(half))], half):
            print("\n".join(lines))


def run(name, half):
    keys = HERE.parent / "_tools/rpgcobo-tool/project/tmp/studio_keys"
    (keys / f"{name}.json").write_text(json.dumps(half), encoding="utf8")
    script = WORK / f"{name}.sk"
    script.write_text(SCRIPT % {"name": name}, encoding="utf8")
    wait = 6000 + len(half) * 2500
    playbot.launch(name, "M209", *playbot.block("M209", 40, 20), ["wait 2500", "warp M209 60 30", "wait 2000", "evalf " + str(script), "wait %d" % wait],
                   lead="P107", party="", secs=40 + wait / 1000, quiet=True)
    shots = HERE.parent / "_art/preview/bot" / name                          # (playbot turned the raw pictures into PNG there)
    n = 0
    for f in shots.glob(f"{name}_*.png"):
        f.replace(WORK / "shots" / f.name[len(name) + 1:])
        n += 1
    log = (shots / "log.txt").read_text(errors="replace").splitlines()
    return [x[:160] for x in log if x.startswith("TEST ") or "xception in" in x][:12] + [f"{n} pictures of {len(half)} figures"]


def frame():
    jobs, res = [], HERE.parent / "_tools/rpgcobo-tool/project/resource"
    to = OUT / "resource/efx/portrait"
    to.mkdir(parents=True, exist_ok=True)
    for s in subjects():
        dark, light = (WORK / "shots" / f"{s['file']}~{i}.png" for i in (0, 1))
        if not light.exists():
            print("no picture of", s["file"])
            continue
        crop = (1, .5) if s["turn"] == -24 else head_crop(s["key"], s["y"], s["size"])
        for side in ("enemy",) if s["foe"] else ("player", "enemy"):
            jobs.append(f"{to}/_look_{s['file']}_{side}.png\t{side}\t{dark}\t{light}\t{crop[0]:.3f}\t{crop[1]:.3f}")
    for f in sorted((res / "efx/portrait").glob("_bust_*.png")):              # who has a painted face keeps it
        key, side = f.stem[6:].rsplit("_", 1)
        face = OUT / f"resource/efx/memory_faces/{key}.webp"
        jobs.append(f"{to / f.name}\t{side}\t{face}\t-")
    (WORK / "jobs.txt").write_text("\n".join(jobs).replace("\\", "/") + "\n", encoding="utf8")
    import subprocess
    print(subprocess.run([HERE / "cpp/bin/portrait_frame.exe", WORK / "jobs.txt", "6"], capture_output=True, text=True).stdout[-600:])


if __name__ == "__main__":
    if sys.argv[1:2] == ["shoot"]:
        shoot(sys.argv[2:])
    else:
        frame()
