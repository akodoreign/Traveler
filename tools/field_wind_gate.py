"""A clear lifting-gate lane between the wind tunnel and Shiro Iuchi.

Run python -B tools/field_wind_gate.py --apply after the Iuchi camp pass.
The two obsolete outcrops occupied the entire opening in both gate states.
Stone piers finish their side walls. The full width of the original entrance,
the gate's sweep and the landing stay free. All dimensions are in metres.
"""
import argparse
import json
from math import cos, sin, pi

from field_furniture import ENV, Mesh, bar, box, PALE
from field_deep_shrine import slab, BRONZE, GOLD, SLATE, GRAY, DARK
from field_surface import fine_furniture

NAME="field_wind_gate"
ROCK="scorp2_r_warm_lion_west_road_rock_folds"
ORIGINAL=[[ROCK,61.635,1.9,11.25,1.092,1.899],
          [ROCK,64.478,1.9,11.25,.983,4.789]]
POSE=[NAME,63.,2.,9.,1.,0.]
SHALE=(113,99,119)
JASPER=(140,119,128)
SAND=(148,135,125)
SPAR=(181,168,154)
IRON=(48,39,48)
CEDAR=(75,45,36)
VIOLET=(66,39,83)
RECESS=(21,20,27)


def buttress(m,s):
    # The staggered courses clad the exposed metre-wide ends of the wall.
    # A second run of stretchers turns along the outside of each pier.
    x=2.507*s
    slab(m,x,-.043,.366,1.101,.383,.383,.037,SLATE)
    slab(m,x,.331,.386,1.054,.162,.346,.019,SAND)
    slab(m,x,.485,.426,1.012,3.483,.183,.017,IRON)
    for j in range(8):
        y=.482+.43*j
        if j%2:
            slab(m,x,y,.379,1.016,.427,.286,.019,(SAND,JASPER)[j//2%2])
        else:
            for i in (-1,1):
                slab(m,x+.254*i,y,.383,.504,.427,.289,.017,(SHALE,SAND)[(j//2+i//2)%2])
        for i in range(3):
            slab(m,s*3.041,y,.826+.601*i,.123,.427,.598,.013,
                 (JASPER,SAND,SLATE,GRAY)[(j+2*i)%4])
    slab(m,x,3.896,.376,1.072,.128,.337,.017,DARK)
    slab(m,x,4.005,1.209,1.141,.192,2.104,.031,SLATE)
    slab(m,x,4.179,1.209,1.062,.083,1.995,.019,JASPER)
    # Narrow bronze rain channel and a pair of pegged cantilever heads.
    for i in (-1,1):
        u=x+.328*i
        box(m,u,3.704,.205,.144,.236,.401,CEDAR)
        bar(m,(u,3.804,.028),(u,3.804,-.019),.052,BRONZE,9)
    box(m,x,4.057,.153,1.132,.056,.039,BRONZE)


def gatepost(m,s):
    # Iron-bound mounting rails align with the two outer uprights on the
    # original grille. Nothing enters its swept volume at z=0.00..0.14.
    x=1.19*s
    slab(m,x,-.038,.08,.304,.428,.357,.025,SLATE)
    box(m,x,.371,.077,.228,2.811,.285,CEDAR)
    box(m,x,.444,-.071,.081,2.605,.029,IRON)
    for h in (.353,.687,2.512,2.814):
        box(m,x,h,.066,.272,.111,.321,IRON)
        for dx in (-.071,.071):
            bar(m,(x+dx,h+.055,-.094),(x+dx,h+.055,-.119),.019,BRONZE,9)
    for y in (1.164,1.656,2.148):
        bar(m,(x,y,-.085),(x,y,-.117),.029,GOLD,10)
    box(m,x+.088*s,2.912,.016,.483,.166,.323,CEDAR)
    box(m,x+.113*s,3.066,.026,.574,.119,.387,BRONZE)
    # A small relief capping each metal strap.
    bar(m,(x,2.997,-.134),(x,2.997,-.158),.063,GOLD,10)
    bar(m,(x,2.997,-.156),(x,2.997,-.164),.039,IRON,10)


def lintel(m):
    box(m,0,3.019,-.177,3.441,.22,.171,CEDAR)
    box(m,0,3.201,-.166,3.721,.083,.201,IRON)
    box(m,0,3.268,-.171,3.793,.038,.218,BRONZE)
    for s in (-1,1):
        x=1.597*s
        box(m,x,3.013,-.177,.089,.231,.201,IRON)
        bar(m,(x,3.122,-.275),(x,3.122,-.301),.035,GOLD,10)
    # The coiled wind emblem is set into a deep purple field.
    for r,d,c in ((.306,.317,BRONZE),(.277,.333,GOLD),(.26,.346,VIOLET)):
        bar(m,(0,3.35,-.264),(0,3.35,-d),r,c,28)
    for i in range(3):
        def p(t):
            a=i*2*pi/3.+t*2.23
            r=.043+.171*t
            return r*cos(a),3.35+r*sin(a),-.35
        for j in range(10):
            bar(m,p(j*.1),p((j+1)*.1),.018,GOLD,6)
        x,y,z=p(1.)
        bar(m,(x,y,z),(x,y,z-.009),.031,PALE,9)


def steps(m):
    # Behind the transfer plane, the passage turns up toward the great stair.
    # Shade deepens in the reveal and keeps the raw rock face out of sight.
    box(m,0,-.009,1.898,1.997,3.001,.038,RECESS)
    for j in range(4):
        h=.091*(j+1)
        z=1.743+j*.033
        box(m,0,-.011,z,1.99,h+.011,.035,(97-15*j,74-11*j,66-9*j))
        box(m,0,h-.026,z-.018,1.976,.023,.013,(146-20*j,105-16*j,72-11*j))
    for s in (-1,1):
        box(m,s*.977,.017,1.614,.039,2.94,.504,DARK)
        box(m,s*.928,.043,1.789,.097,2.86,.113,IRON)
        for j in range(4):
            box(m,s*.897,.958+j*.345,1.792,.113,.018,.141,BRONZE)
    box(m,0,2.847,1.618,1.934,.129,.521,DARK)


def build():
    m=Mesh()
    for s in (-1,1):
        buttress(m,s)
        gatepost(m,s)
    lintel(m)
    steps(m)
    return m


def files(raw):
    db=json.loads(raw)
    entry=db["M410"]
    gate,=entry["portcullises"]
    if (gate["event"],gate["x"],gate["z"],gate["lift"])!=(2,62.,9.07,2.9):
        raise ValueError("Re-survey Shiro Iuchi portcullis")
    rows=entry["placements"]
    if POSE not in rows:
        if not all(rows.count(p)==1 for p in ORIGINAL):
            raise ValueError("Check for new boulders at M410 #2")
        rows[rows.index(ORIGINAL[0])]=POSE
        rows.remove(ORIGINAL[1])
    if rows.count(POSE)!=1 or any(p in rows for p in ORIGINAL):
        raise ValueError("Check M410 gate for conflicting scenery")
    return {"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode(),
            **fine_furniture(NAME,build())}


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
        temp=dst.with_suffix(".gate.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
