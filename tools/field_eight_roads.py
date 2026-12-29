"""Model the six outdoor road-markers at their authored end-of-road stones.

Run python -B tools/field_eight_roads.py --apply after field_deep_shrine.py.
Rensei and Gendo receive letters in their castles and have no such stones.
"""
import argparse
import json
from math import pi,cos,sin

from field_deep_shrine import slab, BRONZE, GOLD, GRAY, SLATE, DARK, MOSS
from field_furniture import ENV, Mesh, bar, box, PALE, RED
from field_surface import fine_furniture

STELE="field_eight_roads"
SEAL="field_eight_roads_seal"
ALTAR="scorp2_v_iuchi_deep_stone_shrine"
# Each old marker uses a 2 m square freeblock, 50 cm behind the Check.
SITES={
    "M151": (42.232,2.019,22.5,None),
    "M273": (40.,2.,10.5,(40.25,2.02,10.75)),
    "M297": (42.,2.019,9.,None),
    "M379": (65.,2.,10.47,(65.64,2.02,11.51)),
    "M413": (20.,2.,9.5,(20.25,2.02,9.75)),
    "M438": (20.,2.019,9.,None),
}


def medal(m):
    # Eight radial branches, each terminating in a small gilt stud.
    # The central lightning bolt points down to the unsigned inscription.
    y=1.359
    def roundel(z,d,r,c):
        bar(m,(0,y,z),(0,y,z-d),r,c,28)
    roundel(-.173,.031,.316,DARK)
    roundel(-.202,.017,.298,BRONZE)
    roundel(-.218,.012,.279,GOLD)
    roundel(-.228,.014,.261,(35,77,76))
    # The bronze recess remains plain until the road opens.
    for j in range(8):
        a=2*pi*j/8.
        def point(d,r=0.,z=-.244):
            return d*cos(a)-r*sin(a),y+d*sin(a)+r*cos(a),z
        bar(m,point(.114),point(.221),.011,GOLD,6)
        for s in (-1,1):
            bar(m,point(.157),point(.209,.029*s),.007,BRONZE,5)
        bar(m,point(.222),point(.222,0.,-.263),.017,PALE,7)
    roundel(-.241,.022,.127,BRONZE)
    roundel(-.262,.007,.110,DARK)
    for t in [[(.013,.090),(-.061,-.017),(-.006,-.01)],
              [(.013,.090),(-.006,-.01),(.033,.080)],
              [(.060,.019),(-.005,.017),(-.027,-.091)],
              [(-.005,.017),(-.055,-.017),(.060,.019)]]:
        v=[(u,y+h,-.271) for u,h in t]
        if (v[1][0]-v[0][0])*(v[2][1]-v[0][1])>(v[1][1]-v[0][1])*(v[2][0]-v[0][0]):
            v.reverse()
        m.tris("ink",v,[(0,1,2)],[(0,0)]*3,GOLD)


def sash(m):
    def point(t,s):
        a=t*24*pi+s*pi
        return -.387+.774*t,.894-.039*sin(pi*t)+.009*sin(a),-.204+.01*cos(a)
    for i in range(60):
        for j,tint in enumerate((RED,(238,205,158))):
            bar(m,point(i/60,j),point((i+1)/60,j),.011,tint,5)
    for s in (-1,1):
        x=s*.389
        bar(m,(x,.891,-.182),(x,.891,-.229),.033,BRONZE,10)
        for j in (-1,0,1):
            bar(m,(x,.874,-.211),(x+.017*j,.756-.013*j,-.227),.009,RED,5)
        box(m,s*.29,.788,-.212,.056,.094,.012,PALE)
        box(m,s*.275,.75,-.222,.047,.053,.012,PALE)
        box(m,s*.29,.709,-.231,.05,.052,.012,PALE)


def monument(seal):
    m=Mesh()
    slab(m,0,-.031,0,1.363,.169,.922,.029,SLATE)
    slab(m,0,.131,0,1.274,.079,.862,.018,MOSS)
    slab(m,0,.207,0,1.168,.106,.696,.018,GRAY)
    slab(m,0,.311,0,1.094,.094,.617,.024,SLATE)
    slab(m,0,.397,0,.906,1.316,.362,.047,GRAY)
    for x in (-.409,.409):
        slab(m,x,.390,0,.133,1.312,.399,.024,SLATE)
        for y in (.477,1.595):
            box(m,x,y,0,.143,.048,.406,BRONZE)
    slab(m,0,1.676,0,1.018,.12,.506,.021,MOSS)
    slab(m,0,1.791,0,1.112,.078,.582,.016,SLATE)
    # A shallow, tent-shaped crown with a bronze ridge.
    for s in (-1,1):
        bar(m,(0.,1.994,-.208),(s*.532,1.869,-.208),.046,MOSS)
        bar(m,(0.,1.994,.208),(s*.532,1.869,.208),.046,MOSS)
        p=[(0.,1.993,-.217),(0.,1.993,.217),(s*.52,1.855,.217),(s*.52,1.855,-.217)]
        m.quad("granite",p[::s],col=SLATE)
    for s in (-1,1):
        pts=[(-.516,1.863,s*.216),(.516,1.863,s*.216),(0.,1.992,s*.216)]
        m.tris("granite",pts[::s],[(0,1,2)],[(0,0),(1,0),(.5,.25)],SLATE)
    bar(m,(0.,1.986,-.265),(0.,1.986,.265),.054,BRONZE,14)
    inlay=Mesh()
    for back in (False,True):
        side=Mesh()
        rays=Mesh()
        medal(rays)
        sash(side)
        # Inscription panel. An unsigned trail forks into eight incised paths.
        slab(side,0,.431,-.189,.493,.351,.033,.006,DARK)
        for j in range(8):
            u=.025*(2*j-7)
            bar(rays,(.148*u,.468,-.206),(.258*u,.571,-.206),.006,GOLD,5)
            bar(rays,(.258*u,.571,-.206),(u,.676,-.206),.006,GOLD,5)
            bar(rays,(u,.676,-.206),(u,.739 if j%3 else .712,-.206),.006,GOLD,5)
        m.add(side,yaw=pi if back else 0.)
        inlay.add(rays,yaw=pi if back else 0.)
    return inlay if seal else m


def files(raw):
    db=json.loads(raw)
    for mid,(x,y,z,old) in SITES.items():
        rows=db[mid]["placements"]
        marker=[STELE,x,y,z,1.,0.]
        if old:
            prev=[ALTAR,*old,.7,0.]
            if rows.count(prev)==1:
                rows[rows.index(prev)]=marker
        elif marker not in rows:
            rows.append(marker)
        if [v for v in rows if v[0] in (ALTAR,STELE)]!=[marker]:
            raise ValueError(f"Check the end of the road at {mid}")
    return {"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode(),
            **fine_furniture(STELE,monument(False)),
            **fine_furniture(SEAL,monument(True))}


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
