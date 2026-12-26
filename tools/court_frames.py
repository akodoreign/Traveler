"""Gallery screens, the snow garden and the door in the Hall of Honors."""
from pathlib import Path
from math import sin,cos,pi
import json
import uuid

from borders.mesh import Mesh,pm,smdl
from hoshi_roofs import write
from court_gallery import WORKS

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
TEX={"wood":"mini_m_tail_wood.png","tiles":"bdr_roof_crab.png",
     "silk":"mini_paper.png","mat":"hiruma2_tatami.png","board":"castle_akodo_floor_daylight_palette.png",
     "ink":"cm_white.png","stone":"mini_stone.png","snow":"capital_400_snow.png",
     **{k:"court_"+k+".png" for k in WORKS}}
DARK=(62,39,38)
CHESTNUT=(128,66,39)
BRONZE=(194,129,51)
GOLD=(231,175,84)
GREEN=(34,66,65)
RED=(135,31,51)
BLACK=(32,32,39)
CREAM=(221,210,181)


def save(root,name,m):
    keys=list(m.parts)
    mdl,lo,hi=smdl(m,keys)
    for k in keys:
        if not (root/"tex"/TEX[k]).is_file(): raise FileNotFoundError(TEX[k])
    write(root/(name+".mdl"),mdl)
    write(root/(name+".pm"),pm(name,lo,hi,[(k,.91,TEX[k])for k in keys]).encode())


def screen(key):
    g=Mesh()
    for w,h,z,c in [(2.29,1.54,.0,DARK),(2.24,1.49,-.048,GOLD),
                    (2.2,1.45,-.072,GREEN),(2.096,1.35,-.096,BRONZE),
                    (2.072,1.316,-.12,CREAM)]:
        g.box("ink",-w,w,1.91-h,1.91+h,z,z+.044,col=c)
    for x in (-2.148,2.148):
        for y in range(11):
            v=.695+.242*y
            g.quad("ink",[(x-.039,v,-.083),(x,v+.078,-.083),(x+.039,v,-.083),(x,v-.078,-.083)],col=BRONZE)
    if key:
        g.quad(key,[(-2.,3.16,-.138),(2.,3.16,-.138),(2.,.66,-.138),(-2.,.66,-.138)])
    return g


def gate():
    g=Mesh()
    # Recessed opening. The back edge is embedded into the north shoji.
    g.box("ink",-1.52,1.52,.011,2.63,.08,.27,col=(25,25,29))
    g.box("wood",-1.56,1.56,.008,.041,-.41,.24,col=DARK)
    g.box("ink",-1.29,1.29,.002,.019,-1.86,-.409,col=RED)
    for sign in (-1,1):
        x=sign*1.21
        g.box("ink",x-.026,x+.026,.018,.024,-1.86,-.409,col=GOLD)
    for side in (-1,1):
        x=1.57*side
        g.box("wood",x-.087,x+.087,0.,2.84,-.15,.15,col=DARK)
        for y,c in [(0.,DARK),(.17,BRONZE),(2.57,GOLD)]:
            g.box("ink",x-.109,x+.109,y,y+.115,-.186,.186,col=c)
        g.box("stone",x-.26,x+.26,-.01,.102,-.318,.318)
    for y,w,col in ((2.51,1.83,CHESTNUT),(2.72,1.68,DARK),(2.81,1.91,BRONZE)):
        g.box("wood",-w,w,y,y+.11,-.22,.22,col=col)
    for i in range(4):
        x=-1.44+i*.73
        for j in range(9):
            def v(t,bottom):
                return (x+.076*t,1.13+.08*sin(t*.6+i) if bottom else 2.49,-.08+.038*cos(t*pi/5))
            g.quad("silk",[v(j,1),v(j,0),v(j+1,0),v(j+1,1)],col=RED)
        a=x+.348
        g.tube("ink",(a,1.98,-.131),(a,1.98,-.149),.225,24,col=GOLD)
        for j in range(5):
            u=a+.099*sin(j*pi*.4);y=1.98+.099*cos(j*pi*.4)
            g.tube("ink",(u,y,-.151),(u,y,-.166),.069,10,col=RED)
        g.tube("ink",(a,1.98,-.169),(a,1.98,-.18),.042,10,col=GOLD)
    return g


def post():
    g=Mesh()
    for y,top,r,col in ((0.,.081,.166,BLACK),(.081,.132,.135,BRONZE),
                         (.131,.23,.089,CHESTNUT),(.23,.94,.043,DARK),
                         (.87,.94,.073,GOLD),(.94,1.08,.066,BRONZE),
                         (1.08,1.142,.098,GOLD),(1.14,1.197,.061,BRONZE)):
        g.tube("ink",(0,y,0),(0,top,0),r,14,col=col)
    return g


def rope(side):
    g=Mesh()
    def sag(t):
        return (side*1.397*t,.997-.219*sin(t*pi/2),0)
    for j in range(28):
        p,q=sag(j/28),sag((j+1)/28)
        g.tube("ink",p,q,.047,10,col=GOLD if j%4==1 else (167,26,27))
    end=side*1.358
    for a,b,r,c in [(.72,.845,.06,BRONZE),(.54,.74,.036,RED),(.495,.562,.045,GOLD),(.35,.50,.063,RED)]:
        g.tube("ink",(end,a,0),(end,b,0),r,10,col=c)
    return g


def garden():
    g=Mesh()
    g.box("snow",0.,32.,.24,.93,.01,20.,s=4.0)
    g.box("stone",1.94,30.06,.78,1.,8.,15.5,col=(115,100,96))
    g.box("board",2.27,29.73,.98,1.008,8.19,14.99,s=4.)
    g.box("board",9.73,22.27,.95,1.02,4.52,8.19,s=4.)
    # A low runner joins the four bays.
    for x,z,w,d in [(16,11,13.5,.77),(16,7.59,1.7,2.52)]:
        for i,c in enumerate((BRONZE,(87,27,37),GOLD,(108,19,33))):
            r=.042*i
            g.box("ink",x-w+r,x+w-r,1.012,1.027+i*.009,z-d+r,z+d-r,col=c)
    # A patterned hem on the woven runner.
    for x in range(3,30):
        if 14<=x<=18: continue
        for z in (10.44,11.56):
            g.quad("ink",[(x-.088,1.068,z),(x,1.068,z+.063),(x+.088,1.068,z),(x,1.068,z-.063)],col=GOLD)
    for x in (5.5,12.5,19.5,26.5):
        g.box("silk",x-3.5,x+3.5,1.,4.94,14.93,15.13,col=(174,138,99))
        for i in range(-6,7):
            a=x+.5*i
            g.box("wood",a-.023,a+.023,1.,4.82,14.84,14.92,col=DARK)
        for y in (1.14,1.37,1.9,2.4,2.9,3.4,3.9,4.38,4.58):
            g.box("wood",x-3.5,x+3.5,y,y+.043,14.8,14.86,col=CHESTNUT)
        g.box("mat",x-2.16,x+2.16,1.,1.024,12.75,14.51,s=2.)
        for s in (-1,1):
            g.box("wood",x+s*1.84-.08,x+s*1.84+.08,1.,1.9,14.58,14.72,col=DARK)
            g.box("wood",x+s*1.84-.35,x+s*1.84+.35,1.,1.15,14.28,14.82,col=DARK)
    for x in (2.,9.,16.,23.,30.):
        g.box("wood",x-.16,x+.16,1.,4.94,14.42,15.,col=CHESTNUT)
        for y,c in [(1.,BLACK),(1.35,GOLD),(4.5,BLACK),(4.66,BRONZE)]:
            g.box("ink",x-.2,x+.2,y,y+.116,14.38,15.05,col=c)
    g.box("wood",1.5,30.5,4.76,4.98,14.06,15.65,col=DARK)
    g.box("tiles",1.48,30.52,4.98,5.23,14.,15.73,col=(100,117,135))
    g.box("snow",1.49,30.51,5.23,5.298,14.01,15.72,s=4.)
    for i in range(5):
        z=4.52-.62*i
        g.box("stone",14.,18.,.895,.997-i*.013,z-.598,z,col=(172,154,147))
    # Lattice rail and a snow-capped garden lantern at either end.
    for a,b,z in [(2.,10.,8.24),(22.,30.,8.24),(10.,14.,4.8),(18.,22.,4.8)]:
        for i in range(round((b-a)*2)+1):
            x=a+i*.5
            g.box("wood",x-.036,x+.036,1.,1.64,z-.038,z+.038,col=DARK)
        for y in (1.14,1.58):
            g.box("wood",a,b,y,y+.064,z-.06,z+.06,col=DARK)
    for side in (-1,1):
        x=16+side*13.93
        for i in range(7):
            z=8.24+i
            g.box("wood",x-.092,x+.092,1.,1.85,z-.085,z+.085,col=CHESTNUT)
        g.box("wood",x-.109,x+.109,1.73,1.83,8.12,14.81,col=DARK)
        x=16+side*7.96
        for y,w,m,col in [(.93,.368,"stone",CREAM),(1.12,.18,"stone",CREAM),
                      (1.65,.371,"stone",CREAM),(1.81,.257,"ink",GOLD),
                      (2.22,.448,"stone",CREAM),(2.33,.397,"snow",CREAM),
                      (2.38,.245,"snow",CREAM),(2.49,.104,"snow",CREAM)]:
            g.box(m,x-w,x+w,y,y+(.595 if w==.18 else .433 if m=="ink" else .156),5.89-w,5.89+w,col=col)
    return g


def brush():
    g=Mesh()
    for a,b,r,c in [(-.29,.86,.047,CHESTNUT),(-.333,-.287,.058,BLACK),
                    (.64,.71,.055,GOLD),(.806,.879,.06,BLACK),(.875,.947,.075,CREAM),
                    (.94,.989,.057,BLACK),(.982,1.,.034,BLACK)]:
        g.tube("ink",(0,a*.58,a),(0,b*.58,b),r,10,col=c)
    return g


def painting_tracks(parts):
    """Reach for the silk, then add three transverse strokes."""
    import numpy as np
    from drop_soup_motion import local_matrix, quaternion, smooth
    from quarry_motion import blend
    from ushimo_motion import hands
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for t in range(60):
        reach=smooth(t,0,10)-smooth(t,53,59)
        u=(t-10)/43.
        world,targets={},{}
        for j,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                if name=="upperF":
                    point=[19.-2.*cos(6.*pi*u),100.-23.*u,27.+9.8*sin(3.*pi*u)]
                else:
                    point=[8.,64.,-18.]
                rest=(1.4,62.,np.sign(shoulder[2])*14.)
                goal=reach*np.array(point)+(1.-reach)*np.array(rest)
                hands(b,named,shoulder,goal,targets)
            if name in targets:
                local=targets[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
        rows[0][-1]["p"][1]-=29.
    return rows


def write_props(project):
    from motfile import load
    from foe_fidgets import motion_bytes
    root=project/"resource/native_environment"
    for k in (*WORKS,"blank"):
        save(root,"court_"+k,screen(k if k!="blank" else None))
    save(root,"court_entry",gate())
    save(root,"court_post",post())
    save(root,"court_left",rope(1))
    save(root,"court_right",rope(-1))
    save(root,"court_brush",brush())
    ink=Mesh()
    ink.tube("ink",(0,0,-.008),(0,0,.008),.024,10,col=(42,32,28))
    save(root,"court_dab",ink)
    parts=load(project/"resource/native_chara/town.mot")["parts"]
    write(root/"court_brush.mot",motion_bytes(parts,painting_tracks(parts)))
    save(root,"court_hall",garden())
    gap=Mesh()
    gap.box("silk",-2.25,2.25,.36,3.42,-.094,.01,col=(241,226,196))
    gap.box("ink",-.053,.053,3.1,3.43,-.17,-.084,col=DARK)
    save(root,"court_gap",gap)
    items=[["court_"+k,5.5+7*i,1.,14.63,1.,0.] for i,k in enumerate(WORKS[:3])]
    for x in (2.5,9.,16.,23.,29.45): items.append(["hoshi_andon",x,1.04,14.02,.89,0.])
    for x,z,size in ((1.59,10.7,1.46),(30.77,10.56,1.25),(4.3,6.2,1.08),(28.2,5.6,1.04),
                     (6.53,4.1,.73),(26.7,1.7,.87),(5.88,18.6,1.55),(21.3,18.8,1.65),(10.,1.46,1.14),(21.67,1.11,1.02)):
        items.append(["castle_snow_pine",x,1.,z,size,x*.14])
    for x in (13.77,18.23): items.append(["hoshi_andon",x,1.,4.98,1.,0.])
    row=dict(terrain="court_hall",hideStockScenery=True,placements=items)
    write(root/"rows/M499.json",(json.dumps(row,indent=2)+"\n").encode())


def floor():
    import playbot
    name="tmp/gallery_"+uuid.uuid4().hex+".bw"
    steps=["wait 1400","evalf "+str(Path(__file__).resolve().with_name("court_floor.sk")),"wait 600"]
    _,late=playbot._launch("court_floor","M512",28,24,steps,vars_="G489",lead="P103",lv="30",
                            quiet=True,hidden=True,extra=["galleryfloor "+name],secs=65)
    file=Path(playbot.TOOL)/name
    if late or not file.exists(): raise RuntimeError("Review the gallery floor build")
    write(PROJECT/"data/mapdata/M499.bw",file.read_bytes())
    file.unlink()


if __name__=="__main__":
    floor()
    write_props(PROJECT)
