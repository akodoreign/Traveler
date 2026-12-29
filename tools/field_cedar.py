"""Raise the southern canopy of the single roadside cedar on M204.

Run python -B tools/field_cedar.py --apply. The SMDL keeps the original
trunk, root flare, tangent, UV, foliage wind channels and native bindings.
Only complete low branches and their corresponding sprays leave the draw
lists. No other use of the cedar changes.
"""
import argparse
import hashlib
import json
import struct

from borders.world import KIT, read
from field_furniture import ENV

CEDAR="smi_prop_cedar"
PRUNED="field_m204_cedar"
TRUNK=[33.76,1.964,16.68,1.14,-.52,.018]
BARK_SHA="093712f14bf5af42d426297f723fa8aa117eacd0489619043aa76be240271135"

# nature_grow.h, sugi() emits the branch in the wood buffer and its
# foliage cards in the leaf buffer in the same radial order. The first
# 31 branches cover the lower tiers. Each tuple is one run of (limb
# number, first leaf card, number of limbs, end card exclusive).
PRUNE=((0,0,1,10),(4,34,3,61),(10,91,3,120),(16,149,3,179),
       (22,208,4,244),(29,272,2,290))


def prune(data):
    if hashlib.sha256(data).hexdigest()!=BARK_SHA:
        raise ValueError("Re-survey the M204 tree before changing its lower tiers")
    # Keep the entire vertex store and the two material groups.
    # The hash above fixes the five channel layout and leaf card topology.
    at=256493
    out=bytearray(data[:at])
    cut=[[(first*16,(first+count)*16) for first,_,count,_ in PRUNE],
         [(start*4,end*4) for _,start,_,end in PRUNE]]
    for groups,triangles in zip(cut,(2372,2872)):
        size,count=struct.unpack_from(">II",data,at+4)
        if size!=triangles*6 or count!=triangles*3:
            raise ValueError("Unexpected cedar triangle stream")
        words=data[at+12:at+12+size]
        for begin,end in reversed(groups):
            words=words[:begin*6]+words[end*6:]
        out+=data[at:at+4]
        out+=struct.pack(">II",len(words),len(words)//2)
        out+=words
        out+=data[at+12+size:at+16+size]
        at+=16+size
    return bytes(out)+data[at:]


def files(raw):
    db=json.loads(raw)
    rows=db["M204"]["placements"]
    old=[CEDAR,*TRUNK]
    new=[PRUNED,*TRUNK]
    if rows.count(old)==1:
        rows[rows.index(old)]=new
    if old in rows or rows.count(new)!=1:
        raise ValueError("Check the roadside cedar at x33.76")
    pm=read(KIT+CEDAR+".pm")
    original=(CEDAR+".mdl").encode()
    if pm.count(original)!=1:
        raise ValueError("Check the cedar material definition")
    return {"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode(),
            PRUNED+".pm":pm.replace(original,(PRUNED+".mdl").encode()),
            PRUNED+".mdl":prune(read(KIT+CEDAR+".mdl"))}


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
        temp=dst.with_suffix(".cedar.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
