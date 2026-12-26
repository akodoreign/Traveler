"""Route, event and surface checks for the Doji cove, torii and shrine."""
from pathlib import Path
import re

import numpy as np
from PIL import Image
from io import BytesIO

from borders import world
import coastal_finish as finish
import human_fit as hf
from market_gate import ENV, PLUGIN, gate_set
from terrain_sample import heights


def checked(name):
    m = hf.Mesh(hf.read(ENV+name))
    assert np.isfinite(m.points).all()
    assert all(len(f) and f.max()<len(m.points) for f in m.faces), name
    return m


def test_cove():
    b=world.blocks("M474")
    w,d=b["W"],b["D"]
    m=checked("m474_doji_tide.mdl")
    land=heights(m,[3,4,7],w,d)
    water=heights(checked("m474_doji_tide_water.mdl"),[0],w,d)
    assert np.isfinite(np.maximum(land,water)).all()
    r=b["reach"]
    assert not (r & (land<=water)).any()
    error=abs(land-b["top"]*.5)
    assert error[r].max()<.075, np.argwhere(r & (error>.075))[:10]
    # Gangway, beach landing, cave mouth and both ends of the main road.
    for x,z in [(91,2),(38,5),(90,26),(1,22),(175,22),(180,28)]:
        assert r[z,x] and error[z,x]<.075, (x,z)
    assert np.all(abs(land[24:33,89:92]-2)<.075)
    border=checked("bdr_M474.mdl")
    assert (border.points[border.faces[0]][:,:,2].max(1)>=27.5).all()
    assert Image.open(BytesIO(hf.read(ENV+finish.TILES[0]))).size==(2912,896)
    print("M474",int(r.sum()),"walkable centres, max deviation",round(error[r].max(),5))


def test_shrine():
    m=checked("m794_isawa_ridge_voxels.mdl")
    h=heights(m,[0,1,2],128,128)
    assert np.isfinite(h).all()
    assert abs(h[:84]-.5).max()<.020
    assert (m.points.min(0)>=-.019).all()
    assert (m.points.max(0)<=[64.019,6.019,64.019]).all()
    print("M794",h[:84].size,"level battle floor samples and no gaps behind the gate")


def test_market_gates():
    source=(PLUGIN/"RokuganGateData.sk").read_text(encoding="utf8")
    count,walkable,events=0,0,0
    for mid,terrain,slot,clan,base in gate_set():
        name=base+"_"+clan
        assert f'{mid} = ["{terrain}", {slot}, "{name}"]' in source
        pm=hf.read(ENV+name+".pm").decode()
        assert f'modeldata = "{base}.mdl"' in pm
        for path in re.findall('texture0 = "([^"]+)"',pm):
            assert hf.exists(ENV+path)
        b=world.blocks(mid)
        mesh=checked(base+".mdl")
        feet=np.isfinite(heights(mesh,[2],b["W"],b["D"]))
        assert feet.sum()==4 and not (feet & b["reach"]).any(),mid
        for e in world.MAPS[mid]["event"].values():
            x,_,z,_=e["pos"]
            if 0<=z<b["D"] and 0<=x<b["W"]:
                assert not feet[int(z),int(x)],(mid,e["name"])
                events+=1
        # Market door stands on a solid wall. Check its accessible approach.
        if base=="torii_market":
            assert b["reach"][41,45] and not feet[41,45]
        else:
            assert not feet[20:33,65].any()
        walkable+=int(b["reach"].sum())
        count+=1
    assert count==24
    print(count*2,"torii,",walkable,"walkable centres,",events,"event positions clear of posts")


if __name__=="__main__":
    test_cove()
    test_shrine()
    test_market_gates()
