"""A photo studio inside the game: any figures, in any pose, from any side and distance, many pictures per start.

    venv/Scripts/python -X utf8 -E tools/studio.py NAME --who EP200,EP401 [--clips stand,walk@.3,slash1@.5] [--views front,back,side,face]
        [--per 4] [--dressed P107+A209+A128]

who: model ids (EP...), or a traveler (P100: with own gear). A clip's @ is the moment, 0-1. Pictures: _art/preview/studio/NAME/*.png,
and all of them on one sheet: _art/preview/studio/NAME.png
"""
import argparse
from pathlib import Path
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import playbot  # noqa: E402

VIEWS = {  # turn of the camera, how far it looks down, height it looks at, height of the picture (metres)
    "front": (0, -7, .92, 2.1), "back": (180, -7, .92, 2.1), "side": (90, -7, .92, 2.1), "three": (40, -10, .92, 2.1),
    "face": (0, -4, 1.40, .56), "face34": (38, -4, 1.40, .56), "faceside": (90, -4, 1.40, .56), "chest": (0, -6, 1.12, .95), "chestback": (180, -6, 1.12, .95),
    "chestside": (90, -6, 1.12, .95), "legs": (0, -6, .45, 1.0), "legsside": (90, -6, .45, 1.0), "handhigh": (0, -8, .88, .45), "hand": (65, -4, .66, .36), "handback": (-65, -4, .66, .36), "handpalm": (180, -20, .66, .36), "top": (0, -50, .92, 2.1), "wide": (0, -10, 1.1, 3.4), "beast": (55, -12, .9, 3.2)}
SCRIPT = """local st = ::rpgstage, dir = "%(dir)s", base = Vector3D( %(x)s, st.player3d.pos.y, %(z)s);
::studio <- function(){
	sleep( 300);
	foreach( e in st.events) if( e["rp3d"]) try{ e.rp3d.setVisible( false); }catch( ex){}
	st.player3d.setVisible( false);
	local cam = RPGCameraworkFixed( { mkid="-" });
	st.camfade = null; cam.fovy = %(fov)s;
	local n = 0, lyr = ::rootview.findChild( "stage");
	foreach( c in lyr.parent.children) if( c != lyr) c.setVisible( false);
	foreach( c in lyr.children) foreach( d in c.children) if( d != st.view3d) d.setVisible( false);
	foreach( c in st.view3d.children) c.setVisible( false);
	st.camwork = cam; sleep( 400); ::Rokugan.rtshot( "tmp/rt_shot/warm.raw"); sleep( 100);
	foreach( group in %(groups)s){
		local actors = [];
		foreach( i, who in group){
			local a = null;
			try{
				local p = who[0] == 'P' ? ::rpgstat.playermap[who] : null;
				local pc = null; if( who.indexOf( "_") > 0){ local d = ::rpgstat.playermap["P100"].data; pc = clone (d["mdl"] || ::rpgres[d.mdlid]); pc.pic3d = "/tmp/studio_keys/" .. who .. ".png"; }
				a = pc ? ::Rokugan.createNativeChara( { mdl=pc }) : p ? ::Rokugan.createNativeChara( p.data, p) : ::Rokugan.createNativeChara( { mdlid=who }) || ::Rokugan.createNativeFoe( { mdlid=who });
				if( !a){ printf( "STUDIO no model %%s\\n", who); continue; }
				if( p) a.rpgobj = p;
				a.pos( Vector3D( base).add( (i - (length( group) - 1) * .5) * %(apart)s, 0, 0));
				a.rot.setHPB( 0, 0, 0); a.matdirty = true;
				st.scn.addObject( a);
				if( a["nativeBody"]) a.nativeBody.rot.setHPB( -Math.HPI, 0, 0);
				if( %(under)s && a["nativeBody"]){				//	only the body in its wraps
					if( a["nativeOutfit"]) a.nativeOutfit.setVisible( false);
					if( a["nativeDecals"]) foreach( d in a.nativeDecals) d.setVisible( false);
					local fresh = ::getPolygonMesh( ::getResource( "/resource/native_human/" .. a.nativeSkin .. ".pm"));
					foreach( i, f in fresh.face){ a.nativeBody.mesh.face[i].idx = f.idx; a.nativeBody.mesh.face[i].len = f.idx.length; a.nativeBody.mesh.face[i].m.visiblemask = -1; }
				}
				actors .. a;
			}catch( ex){ printf( "STUDIO %%s %%S\\n", who, ex); printexception( ex); }
		}
		foreach( clip in %(clips)s){
			foreach( a in actors){
				a.timescale = 1.0;
				local layer = null;
				try{ layer = a.anime2( { id=clip[0] }); }catch( ex){ printf( "STUDIO clip %%s %%S\\n", clip[0], ex); }
				local at = a.animemap[clip[0]];
				if( layer && at && clip[1] >= 0){ layer.frametime = Math.lerp( float( at.st), float( at.en), clip[1]); layer.animating = false; }
			}
			sleep( 260);
			foreach( v in %(views)s){
				cam.to( Vector3D( base).add( 0, v[2], 0)); foreach( a in actors){ a.rot.setHPB( -v[0] * Math.DTOR, 0, 0); a.matdirty = true; } cam.hpb( 0, v[1] * Math.DTOR, 0); cam.zoom = v[3];
				st.camwork = cam; st.camfade = null;
				sleep( 130);
				if( !n){ sleep( 500); ::Rokugan.rtshot( "tmp/rt_shot/bot_%(name)s_000.raw"); sleep( 200); }
				::Rokugan.rtshot( "tmp/rt_shot/bot_%(name)s_%%03d.raw" %% n);
				n++;
			}
		}
		foreach( a in actors) a.kill();
		sleep( 40);
	}
	printf( "STUDIO done %%d\\n", n);
	::studiodone <- true;
};
st.subthread( ::studio);
"""


def sq(value):
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(sq(v) for v in value) + "]"
    return '"%s"' % value if isinstance(value, str) else str(value)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name")
    ap.add_argument("--who", required=True)
    ap.add_argument("--clips", default="stand")
    ap.add_argument("--views", default="front")
    ap.add_argument("--per", type=int, default=4)
    ap.add_argument("--apart", type=float, default=0)
    ap.add_argument("--map", default="M209")
    ap.add_argument("--at", default="60,30")
    ap.add_argument("--cols", type=int, default=0)
    ap.add_argument("--under", action="store_true", help="without the outfit: the body in its wraps")
    ap.add_argument("--width", type=int, default=0, help="width of one picture on the sheet")
    a = ap.parse_args()
    keys = HERE.parent / "_tools/rpgcobo-tool/project/tmp/studio_keys"              # figures by their name in the roster ("side_goro")
    keys.mkdir(parents=True, exist_ok=True)
    for who in a.who.split(","):
        if "_" in who:
            Image.new("RGBA", (8, 8), (255, 255, 255, 255)).save(keys / f"{who}.png")
    who = a.who.split(",")
    groups = [who[i:i + a.per] for i in range(0, len(who), a.per)]
    clips = [(c.split("@")[0], float(c.split("@")[1]) if "@" in c else -1.0) for c in a.clips.split(",")]
    views = a.views.split(",")
    out = HERE.parent / "_art/preview/studio" / a.name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    x, z = a.at.split(",")
    small = min(VIEWS[v][3] for v in views)
    apart = a.apart or (min(1.0, small * 16 / 9 / a.per) if a.per > 1 else 0)
    text = SCRIPT % {"dir": "", "x": float(x), "z": float(z), "groups": sq(groups), "clips": sq(clips), "views": sq([VIEWS[v] for v in views]),
                     "name": a.name, "under": "true" if a.under else "false", "apart": apart, "fov": 24.0}
    script = out / "studio.sk"
    script.write_text(text, encoding="utf8")
    count = len(groups) * len(clips) * len(views)
    wait = 1500 + len(groups) * 900 + count * 520
    steps = ["wait 2500", "warp %s %s %s" % (a.map, x, z), "wait 2000", "evalf " + str(script.resolve()), "wait %d" % wait]
    kept, timed = playbot.launch(a.name, a.map, *playbot.block(a.map, 40, 20), steps, lead="P107", party="", secs=40 + wait / 1000, quiet=True)
    for line in kept:
        if any(k in line for k in ("STUDIO", "xception in", "rror:")):
            print(line[:200])
    playbot.convert_shots(a.name, str(out))
    files = sorted(out.glob("*.png"))
    if not files:
        sys.exit("no pictures")
    cols = a.cols or max(1, min(len(views), 4))
    width = a.width or 1600 // cols
    sheet = Image.new("RGB", (cols * width, -(-len(files) // cols) * width * 9 // 16))
    draw = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        at = (i % cols * width, i // cols * width * 9 // 16)
        sheet.paste(Image.open(f).convert("RGB").resize((width, width * 9 // 16), Image.LANCZOS), at)
        g, rest = divmod(i, len(clips) * len(views))
        draw.text((at[0] + 5, at[1] + 4), " ".join(groups[g]) + " " + clips[rest // len(views)][0] + " " + views[rest % len(views)], fill=(255, 255, 90))
    sheet.save(out.parent / (a.name + ".png"))
    print(len(files), "of", count, "pictures:", out.parent / (a.name + ".png"))


if __name__ == "__main__":
    main()
