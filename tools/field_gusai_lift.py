"""Paired windlasses at the two lifting stone gates in the Gusai caves.

Use after the cave pass. Run this file with --apply to write changed assets.
The original stone is still the moving leaf. The drive is attached on both
sides. The x axis follows the passage, with Z across the threshold.
"""
import argparse
import json
from math import cos, sin, pi

from field_furniture import ENV, Mesh, box, bar
from field_deep_shrine import slab, BRONZE, GOLD, SLATE, DARK
from field_surface import fine_furniture

STONE = (138,153,142)
MOSS = (108,129,121)
RUST = (117,70,42)
IRON = (49,54,56)
STEEL = (85,89,87)
OLD = (187,130,66)
SHADOW = (25,26,27)
TIMBER = (90,57,36)
HUB = 1.29
PITCH = .10
RADIUS = PITCH * 6 / pi
GATES = {"M310": (64.5,10.02,65.5,10.2), "M311": (49.5,12.12,51.5,12.3)}


def plate(m,s,x,y,z,r,depth,color,n=16):
    bar(m,(x,y,z),(x+s*depth,y,z),r,color,n)


def head(m):
    # The two sheaves share an axle behind the rail. Both are modelled so
    # that the pulley and its brass spokes turn from either camera angle.
    bar(m,(-.35,0.,0.),(.35,0.,0.),.048,IRON,12)
    for s in (-1,1):
        plate(m,s,s*.208,0.,0.,RADIUS,.108,IRON,24)
        plate(m,s,s*.307,0.,0.,RADIUS+.008,.017,OLD,24)
        plate(m,s,s*.323,0.,0.,RADIUS-.023,.009,DARK,24)
        for j in range(8):
            a=j*pi*.25
            bar(m,(s*.338,0.,0.),(s*.338,.165*cos(a),.165*sin(a)),.014,BRONZE,6)
        plate(m,s,s*.323,0.,0.,.062,.044,OLD)
        plate(m,s,s*.364,0.,0.,.037,.018,STEEL,7)
        # One key pin lets a player see which way this wheel is turning.
        plate(m,s,s*.335,.138,0.,.023,.029,GOLD,9)
    return m


def rail(m,k):
    z=HUB*k
    slab(m,0.,-.024,z,.902,.269,.559,.034,SLATE)
    slab(m,0.,.242,z,.838,.109,.543,.015,STONE)
    # A deep central bed with outer and inner wrought iron gib strips.
    box(m,0.,.255,z,.399,4.913,.545,IRON)
    for s in (-1,1):
        box(m,s*.206,.304,z,.058,4.783,.527,TIMBER)
        box(m,s*.126,.341,k*1.017,.164,4.828,.018,BRONZE)
        box(m,s*.252,.368,z,.067,4.452,.156,STEEL)
        for j in range(7):
            y=.616+j*.627
            box(m,s*.303,y,z,.091,.146,.2,IRON)
            plate(m,s,s*.349,y+.073,z,.041,.027,OLD,8)
        # Both ends of the moving, repeated links are inside these two
        # housings. Their return run drives a separate iron counterweight.
        box(m,s*.315,.083,z,.156,.372,.534,IRON)
        box(m,s*.394,.15,z,.042,.138,.569,BRONZE)
        plate(m,s,s*.413,.217,z,.052,.024,OLD,9)
        box(m,s*.299,4.79,z,.147,.165,.536,IRON)
        box(m,s*.379,4.819,z,.021,.056,.542,BRONZE)
    # The axle's mounting block and cap span the whole working channel.
    slab(m,0.,5.288,z,.841,.184,.651,.025,SLATE)
    slab(m,0.,5.465,z,.727,.081,.546,.015,STONE)
    for j in range(10):
        y=.019+.496*j
        slab(m,.233,y,1.826*k,1.128,.494,.478,.024,
             (STONE,MOSS,SLATE,STONE)[(j+int(k>0))%4])


def bridge(m):
    for k in (-1,1):
        rail(m,k)
    # A working slot, not a wall through which the leaf has to pass.
    for s in (-1,1):
        x=.625*s
        box(m,x,2.271,0.,.294,.243,3.296,TIMBER)
        box(m,s*.648,2.496,0.,.334,.079,3.51,IRON)
        for k in (-1,1):
            box(m,.397*s,2.248,HUB*k,.42,.198,.099,IRON)
            box(m,x,2.26,.702*k,.312,.263,.108,IRON)
            plate(m,s,.778*s,2.392,.702*k,.029,.027,GOLD,8)
        # Inlaid wave ornament on the transverse lintel.
        plate(m,s,s*.771,2.511,0.,.257,.044,BRONZE,24)
        plate(m,s,s*.815,2.511,0.,.225,.014,(36,67,67),24)
        for i in (-1,0,1):
            for j in range(10):
                def point(t):
                    return s*.838,2.511+i*.061+.028*sin(2*pi*t),-.159+.318*t
                bar(m,point(j/10),point((j+1)/10),.013,GOLD,6)
    slab(m,0.,5.134,0.,.523,.183,2.052,.023,SLATE)
    slab(m,0.,5.311,0.,.617,.112,2.158,.021,STONE)
    for j in range(4):
        slab(m,0.,5.41,-.786+.524*j,.69,.085,.522,.012,(MOSS,STONE)[j%2])
    return m


def lifter(m):
    # The carrier straps overlap the stone from both sides. The paired
    # bearing shoes on each strap engage the lift chains inside each rail.
    for s in (-1,1):
        for k in (-1,1):
            box(m,s*.202,.142,k*.846,.079,1.867,.114,IRON)
            for y in (.586,1.678):
                box(m,s*.236,y,k*.943,.104,.141,.393,STEEL)
                box(m,s*.331,y-.012,k*1.099,.125,.165,.116,IRON)
                plate(m,s,s*.389,y+.071,k*1.099,.046,.031,GOLD,8)
                plate(m,s,s*.285,y+.071,k*.846,.037,.034,OLD,8)
            for y in (.27,1.203,1.923):
                plate(m,s,s*.243,y,k*.846,.037,.016,BRONZE,9)
    return m


def weights(m):
    for s in (-1,1):
        for k in (-1,1):
            z=k*(HUB+RADIUS)
            box(m,s*.352,.715,z,.119,1.143,.139,IRON)
            for j in range(6):
                y=.738+.177*j
                box(m,s*.368,y,z,.128,.163,.154,STEEL)
                box(m,s*.431,y+.027,z,.022,.026,.157,BRONZE)
            for y in (.674,1.809):
                box(m,s*.36,y,z,.153,.068,.18,OLD)
    return m


def links(m,inside):
    # Keep a whole link inside the housing at both ends. Pitch equals
    # one twelfth turn on the drive. Both faces use the same displacement.
    for s in (-1,1):
        for k in (-1,1):
            z=k*(HUB+(-RADIUS if inside else RADIUS))
            for i in range(46):
                y=.307+i*PITCH
                for edge in (-1,1):
                    box(m,s*.293,y,z+.019*edge,.022,.101,.014,OLD)
                plate(m,s,s*.275,y,z,.029,.046,BRONZE,7)
                plate(m,s,s*.321,y,z,.012,.009,GOLD,6)
    return m


def files(raw):
    db=json.loads(raw)
    names={"rail": bridge, "carrier": lifter, "weight": weights, "wheel": head,
           "lift":lambda m:links(m,True), "fall":lambda m:links(m,False)}
    prefix="field_gusai_"
    for area,(x,z,ox,oz) in GATES.items():
        entry=db[area]
        gate,=entry["portcullises"]
        if (gate["model"],gate["event"],gate["x"],gate["z"],gate["y"],gate["lift"])!=(
                "gusai_slide_stone",2,x,z,1.495,2.85):
            raise ValueError("Re-survey Gusai gate at "+area)
        drive={"part":prefix, "hub":HUB, "radius":RADIUS, "pitch":PITCH, "pivot":5.078}
        if gate.get("windlass",drive)!=drive:
            raise ValueError("Check for alternate lift at "+area)
        gate["windlass"]=drive
        rows=entry["placements"]
        rail=[prefix+"rail",x,1.5,z,1.,0.]
        original=[["cm_frame_gusai",ox,1.55,oz,.95,.6],
                  ["cm_in_dark",ox,1.55,oz,.95,.6]]
        fitted=[["cm_frame_gusai",x+.533,1.55,z,.95,pi/2],
                ["cm_in_dark",x+1.19,1.442,z,.95,pi/2]]
        if area=="M310":
            original.append(["cm_jamb_gusai",66.2,1.55,8.3,1.2,1.9])
        if rail not in rows:
            if not all(rows.count(p)==1 for p in original):
                raise ValueError("Changed tunnel mouth at "+area)
            for old,new in zip(original,fitted):
                rows[rows.index(old)]=new
            for old in original[len(fitted):]:
                rows.remove(old)
            rows.append(rail)
        if not all(rows.count(p)==1 for p in [rail,*fitted]) or any(p in rows for p in original):
            raise ValueError("Check for duplicate gates at "+area)
    result={"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode()}
    for name,fn in names.items():
        result.update(fine_furniture(prefix+name,fn(Mesh())))
    return result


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
        temp=dst.with_suffix(".hoist.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
