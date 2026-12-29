"""road_ground.py : asks the game for the ground of every map with a closed road -> tools/_road_ground.json, which tools/road_blocks.py
reads (one character per cell: height 0-9a-z, "-" no entry, "~" water). Run it again when a map's .bw changes, then road_blocks.py."""
import json
import os

import playbot as pb
import road_blocks as rb

SK = r'''
local AB = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ", bb = ByteBuffer();
foreach( id in %s){
	local bw = ObjectInput.decode( ::getResource( "/data/mapdata/" .. id .. ".bw").loadData());
	bb.putt( "@" .. id);
	for( local z = 0; z < bw.d; z++){
		local r = "";
		for( local x = 0; x < bw.w; x++){
			local v = "-";
			if( !(bw.bmp && bw.bmp.get( x, z))) for( local y = bw.h - 1; y >= 0; y--){
				local b = bw.blockat( x, y, z);
				if( !(b & 0xffff)) continue;
				if( !(::Block.getFlags( b) & 4)) v = AB.substring( y, y + 1); else v = "~";
				break;
			}
			r = r .. v;
		}
		bb.putt( r);
	}
}
::Rokugan.updWrite( skGetCodebase() .. "/tmp/bot/road_rows.txt", bb);
printf( "[RT] GROUND done\n");
'''


def main():
    maps = sorted(set(json.loads(rb.GROUND.read_text())) | {k[0] for k in rb.ROADS})
    d = os.path.join(pb.TOOL, "tmp", "bot")
    os.makedirs(d, exist_ok=True)
    txt = os.path.join(pb.TOOL, "project", "tmp", "bot", "road_rows.txt")   # (the game calls project/ its home)
    if os.path.exists(txt):
        os.remove(txt)
    open(os.path.join(d, "ground.sk"), "w", newline="\n").write(SK % json.dumps(maps))
    pb.launch("survey", "M472", 91, 28, ["wait 1200", "evalf tmp/bot/ground.sk", "wait 500"], "", secs=100, quiet=True)
    b, p, out, cur = open(txt, "rb").read(), 0, {}, None
    while p + 2 <= len(b):                                                   # (putt: two bytes of length, then the text)
        n = int.from_bytes(b[p:p + 2], "big")
        r, p = b[p + 2:p + 2 + n].decode(), p + 2 + n
        if r[0] == "@":
            cur = out[r[1:]] = []
        else:
            cur.append(r)
    old = json.loads(rb.GROUND.read_text())
    print(len(out), "maps; changed:", sorted(k for k in out if out[k] != old.get(k)))
    rb.GROUND.write_text(json.dumps(out))
    os.remove(txt)
    os.remove(os.path.join(d, "ground.sk"))


if __name__ == "__main__":
    main()
