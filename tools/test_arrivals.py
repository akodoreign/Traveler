"""Stand on every arrival point of _art/preview/arrivals.json in the game itself (tools/arrive_near_edge.py): is there open
ground, at what height, and is the way back out free?   python tools/test_arrivals.py [PART PARTS] [--secs N]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import playbot  # noqa: E402
nums = [int(a) for a in sys.argv[1:3] if a.isdigit()]
part, parts = nums if len(nums) == 2 else (0, 1)
secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 540.0
src = sys.argv[sys.argv.index("--list") + 1] if "--list" in sys.argv else os.path.join(HERE, "..", "_art", "preview", "arrivals.json")
rows = json.load(open(src, encoding="utf-8"))
maps = {}
for b, key, pos, i, v in rows:
    p = list(pos); p[i] = v
    h = (p[3] + 2) % 4                                                         # the way the traveler faces: away from the edge
    dx, dz = {0: (0, 1), 1: (1, 0), 2: (0, -1), 3: (-1, 0)}[h]
    maps.setdefault(b, []).append([key, p[0] * .5 + dx, p[1] * .5, p[2] * .5 + dz, -dx, -dz])
names = sorted(maps)[part::parts]
tmp = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "tmp", "bot"); os.makedirs(tmp, exist_ok=True)
sk = "local L = [\n" + ",\n".join('["%s", %s]' % (n, json.dumps(maps[n])) for n in names) + "];\n" + r"""
newthread().start( @(){
	sleep( 1500);
	foreach( m in L){
		try{
			::RPGMain.moveMap( { dest = { mapid = m[0], pos = (m[1][0][1], null, m[1][0][3], 0.0) }, wipe = 0, remap = true });
			local t = 0;
			while( t < 9000 && !(::rpgstage && ::rpgstage.mapid == m[0] && ::rpgstage["player3d"])){ sleep( 50); t += 50; }
			sleep( 150);
			local rp = ::rpgstage.player3d;
			foreach( a in m[1]){
				local f = ::Rokugan.nearestFloor( rp, a[1], a[3], a[2]);
				local off = f ? Math.sqrt( (f.x - a[1]) * (f.x - a[1]) + (f.z - a[3]) * (f.z - a[3])) : 99.0, bad = 0, last = f ? f.y : a[2];
				for( local k = 1; k <= 6; k++){
					local x = a[1] + a[4] * 0.5 * k, z = a[3] + a[5] * 0.5 * k, y = ::Rokugan.floorAt( rp, x, z, last + 1.4, -40.0);
					if( y == null || Math.abs( y - last) > 0.8) bad++; else last = y;
				}
				printf( "[RT] ARR %S %S off %d dy %d bad %d at %d %d %d\n", m[0], a[0], int( off * 100), f ? int( (f.y - a[2]) * 100) : 999, bad,
					f ? int( f.x * 2.0) : -1, f ? int( f.y * 2.0) : -1, f ? int( f.z * 2.0) : -1);
			}
		}catch( ex){ printf( "[RT] ARR %S failed %S\n", m[0], "" .. ex); }
	}
	printf( "[RT] ARR done\n");
	::Rokugan.arrDone <- true;
	::rpgvar["G499"] = true;
});
"""
open(os.path.join(tmp, "arr.sk"), "w", newline="\n", encoding="utf-8").write(sk)
bx, bz = playbot.block("M511", 32, 32)
playbot.launch("arr", "M511", bx, bz, ["evalf tmp/bot/arr.sk", "until G499 %d" % int((secs - 25) * 1000)], vars_="G000", lv="50", secs=secs, quiet=True)
