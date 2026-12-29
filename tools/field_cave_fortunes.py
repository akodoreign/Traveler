"""Seat the twelve Fortune shrines on their original approach lanes.

Run python -B tools/field_cave_fortunes.py --apply after the mine lights
and deep gate. Check the retained roots without --apply.
"""
import argparse
import json
import random

import numpy as np

from field_furniture import ENV, Mesh
from field_mine_lights import QUARRY, chip
from field_surface import fine_furniture

OLD="scorp2_v_iuchi_deep_stone_shrine"
STATUE="field_wayside_fortunes"
SEAM="field_rice_bank_m398"
# Original anchor of the active shrine only. M385 also has three other shrines.
FITTINGS={
    "M215": ((20.25, 2.02, 12.75), (20.0, 2.023, 12.5, 0.847)),
    "M357": ((17.25, 2.02, 7.25), (17.0, 2.023, 7.0, 0.847)),
    "M366": ((48.25, 5.02, 13.25), (48.0, 1.521, 11.55, 0.817)),
    "M375": ((62.07, 2.02, 12.38), (61.31, 2.023, 11.99, 0.785)),
    "M384": ((67.75, 1.52, 16.25), (67.5, 1.523, 16.0, 0.847)),
    "M385": ((46.75, 1.52, 13.75), (46.32, 1.521, 13.365, 0.817)),
    "M397": ((43.25, 1.52, 16.25), (43.0, 1.521, 15.91, 0.847)),
    "M398": ((21.75, 1.52, 26.25), (21.5, 1.523, 26.0, 0.847)),
    "M403": ((55.25, 2.02, 13.25), (55.0, 2.023, 13.0, 0.847)),
    "M405": ((57.75, 1.52, 16.75), (57.5, 1.523, 16.5, 0.847)),
    "M406": ((42.25, 1.52, 16.25), (42.0, 1.523, 16.0, 0.847)),
    "M407": ((45.25, 1.52, 11.25), (45.0, 1.523, 11.0, 0.847)),
}


def ledge():
    """Retain chips in the 12 cm band at the base of the M398 wall."""
    m=Mesh()
    rand=random.Random(398087)
    for i,(x,z) in enumerate(((22.09,27.621),(22.31,27.574),(22.56,27.572),
                              (22.88,27.585),(23.13,27.584),(23.41,27.599),
                              (23.63,27.590),(23.89,27.561),(24.21,27.561))):
        chip(m,rand,np.array((x,z)),np.array((0.,-1.)),rand.uniform(.139,.203),
             rand.uniform(.142,.387),(.114 if i in (7,8) else .129))
    return m


def replace(rows,old,new):
    if rows.count(old)==1:
        rows[rows.index(old)]=new
    if rows.count(new)!=1 or old in rows:
        raise ValueError(f"Check the footprint at {old}")


def files(raw):
    db=json.loads(raw)
    for mid,(before,after) in FITTINGS.items():
        room=db[mid]
        rows=room["placements"]
        replace(rows,[OLD,*before,.7,0.],[STATUE,*after,0.])
        if sum(p[0]==STATUE for p in rows)!=1:
            raise ValueError(f"{mid} needs a single Fortune shrine")
        if mid=="M366":
            # The original freeblock is on top of the cliff, 3.5 m above
            # the interaction. Activate the new footing after any save clears it.
            room["shrineFooting"]=True
    replace(db["M407"]["placements"],[QUARRY,42.196,2.9,10.25,1.662,1.91],
            [QUARRY,40.571,2.9,10.25,.76,1.91])
    replace(db["M398"]["placements"],[QUARRY,23.368,1.4,27.75,1.9,1.436],
            [SEAM,0.,0.,0.,1.,0.])
    return {"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode(),
            **fine_furniture(SEAM,ledge())}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    for name,data in files((ENV/"index.json").read_bytes()).items():
        dst=ENV/name
        if dst.exists() and dst.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit("Rebuild "+name)
        temp=dst.with_suffix(".shrine.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
