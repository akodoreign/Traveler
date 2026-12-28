"""The two surviving cultists retain a grip as they walk uphill at night."""
from court_frames import PROJECT
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load

ROOT=PROJECT/"resource/native_environment"


def walk():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    bear=load(ROOT/"mitsuhide_brand.mot")["parts"]
    assert [b["name"] for b in parts]==[b["name"] for b in bear]
    rows=[]
    for p,b in zip(parts,bear):
        n=p["name"]
        # Town spear walk, one stride of .797 world units. The lower body,
        # skirt and counter-swing are shared by the unburdened leader.
        keys=p["keys"][1918:1951]
        if n in ("upperN","foreN","handN") or n[-2:-1]=="N" and n[-1].isdigit():
            keys=[b["keys"][0]]*33
        rows.append(keys)
    return motion_bytes(parts,rows)


if __name__=="__main__":
    write(ROOT/"ridge_walk.mot",walk())
