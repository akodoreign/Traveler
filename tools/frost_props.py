"""Snow garden. A granite lantern and a paper panel which opens to reveal rime."""
from math import cos, sin, pi
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT, save, BRONZE, GOLD
from stacks_props import IVORY, CEDAR, line, box, BLACK, WALNUT

SLATE=(63,72,86)
STONE=(121,133,142)
SNOW=(226,237,245)
PAPER=(222,186,136)
ICE=(168,223,246)
SCALE=8


def shoulder(m,y,r,h,R,col,n=8):
    def ring(k,H,s):
        a=(k+.5)*2*pi/n
        return (cos(a)*s,H,sin(a)*s)
    for i in range(n):
        c=tuple(int(v*(1.-.046*(i%3))) for v in col)
        left=ring(i,y,r); right=ring(i+1,y,r)
        if not R:
            m.tris("ink",[left,(0.,h,0.),right],[(0,1,2)],[(0,0),(.5,1),(1,0)],col=c)
            continue
        top=ring(i,h,R)
        edge=ring(i+1,h,R)
        m.quad("ink",[left,top,edge,right],col=c)
        # Fleck the stone facets in the plane of each face.
        count=24 if col==SNOW else 18
        rand=Random(1000+int(1000*y)+i)
        for _ in range(count):
            u,v=rand.uniform(.08,.92),rand.uniform(.16,.84)
            U,V=rand.uniform(.009,.053),rand.uniform(.02,.085)
            def flake(x,t):
                p=[(1.-t)*((1.-x)*a+x*b)+t*((1.-x)*d+x*e)
                   for a,b,d,e in zip(left,right,top,edge)]
                p[0]*=1.011
                p[2]*=1.011
                return p
            scale=rand.uniform(.91,1.09) if col==SNOW else rand.uniform(.70,1.3)
            fleck=tuple(min(255,int(scale*v_)) for v_ in c)
            m.quad("ink",[flake(u-U,v),flake(u,v+V),flake(u+U,v),flake(u,v-V*.61)],col=fleck)


def lantern():
    m=Mesh()
    # An octagonal lotus plinth and stem, square firebox, and a snow cap.
    for y,r,h,R,col in [
            (.000,.315,.085,.299,SLATE),(.085,.299,.113,.211,STONE),
            (.113,.211,.152,.211,SLATE),(.152,.211,.205,.133,STONE),
            (.205,.133,.51,.114,STONE),(.51,.114,.546,.152,SLATE),
            (.546,.152,.595,.152,STONE),(.595,.152,.684,.354,SLATE),
            (.684,.354,.723,.354,STONE),(.723,.354,.724,.0,SLATE),
            (1.119,.255,1.164,.428,SLATE),(1.164,.428,1.199,.428,STONE),
            (1.199,.428,1.24,.339,SNOW),(1.24,.339,1.355,.116,SNOW),
            (1.355,.116,1.372,.049,SNOW),(1.37,.047,1.417,.071,SLATE),
            (1.417,.071,1.468,.041,STONE),(1.468,.041,1.514,.0,SNOW)]:
        shoulder(m,y,r,h,R,col)
    box(m,-.239,.239,.702,.762,-.235,.235,SLATE)
    box(m,-.242,.242,1.081,1.137,-.24,.24,SLATE)
    for s in (-1.,1.):
        x=s*.198
        box(m,x-.01,x+.01,.75,1.09,-.16,.16,PAPER)
        for z in (-.189,.189):
            box(m,x-.03,x+.03,.737,1.111,z-.034,z+.034,STONE)
        for z in (-.088,.0,.088):
            box(m,x-.021,x+.021,.757,1.092,z-.009,z+.009,WALNUT)
    box(m,-.18,.18,.743,1.107,.184,.199,(117,113,104))
    # Wick, spent wax and shallow brass cup behind the paper.
    for y,h,r,col in ((.758,.783,.091,BRONZE),(.783,.801,.097,GOLD),(.801,.814,.08,IVORY),
                      (.81,.861,.041,IVORY),(.86,.868,.028,(92,81,69))):
        line(m,(0,y,-.092),(0,h,-.092),r,col)
    line(m,(0,.863,-.092),(.027,.914,-.112),.007,BLACK)
    # A thumb lever works the hinge without touching the paper.
    line(m,(-.173,.992,-.214),(-.247,.992,-.153),.014,BRONZE)
    line(m,(-.247,.992,-.153),(-.247,.992,.018),.014,BRONZE)
    line(m,(-.247,.992,.018),(-.366,.992,.018),.014,BRONZE)
    line(m,(-.378,.992,-.016),(-.378,.992,.039),.019,GOLD)
    for y in (.79,1.043):
        box(m,-.204,-.155,y,y+.027,-.247,-.218,BRONZE)
    return m


def sleeve():
    # Dry outer face, a darkened inner lining, with the frost on the inside only.
    m=Mesh()
    box(m,0.,.348,.0,.329,-.013,.008,CEDAR)
    box(m,.012,.336,.016,.309,-.016,-.012,PAPER)
    for i in range(1,4):
        x=i*.087
        box(m,x-.005,x+.005,.01,.32,-.022,-.014,WALNUT)
    box(m,.0,.345,.038,.051,-.023,-.018,WALNUT)
    box(m,.0,.345,.278,.29,-.023,-.018,WALNUT)
    box(m,.018,.33,.016,.31,.007,.011,(78,101,121))
    rng=Random(62)
    # Fine ice dendrites grow inwards from the margins of the sleeve.
    def twig(x,y,a,r,depth):
        u,v=x+r*cos(a),y+r*sin(a)
        if not (.015<u<.333 and .016<v<.308):
            return
        z=.014+depth*.0016
        w=.00088+depth*.00066
        dx,dy=-sin(a)*w,cos(a)*w
        m.quad("ink",[(x-dx,y-dy,z),(u-dx,v-dy,z),(u+dx,v+dy,z),(x+dx,y+dy,z)],
               col=rng.choice([ICE,SNOW,(104,190,235)]))
        if depth:
            for w in (.34,.60,.83):
                for side in (-1.,1.):
                    twig(x+(u-x)*w,y+(v-y)*w,a+side*1.048,r*rng.uniform(.187,.31),depth-1)
    for x,y,r in [(.092,.211,.064),(.25,.095,.058),(.031,.05,.05),(.307,.302,.074),(.18,.306,.062)]:
        for j in range(6):twig(x,y,j*pi/3+.19,r,2)
    for i in range(18):
        x=.028+i*.0171
        twig(x,.017,rng.uniform(.89,1.86),rng.uniform(.011,.051),1)
        twig(x,.306,rng.uniform(-1.99,-.89),rng.uniform(.009,.033),1)
    return m


def bench():
    m=Mesh()
    for x in (-.65,.65):
        for z in (-.167,.167):
            box(m,x-.039,x+.039,.0,.417,z-.038,z+.038,WALNUT)
            box(m,x-.044,x+.044,.035,.102,z-.042,z+.042,SLATE)
        box(m,x-.047,x+.047,.118,.176,-.201,.201,CEDAR)
        box(m,x-.044,x+.044,.35,.419,-.274,.274,BLACK)
    box(m,-.656,.656,.148,.192,-.025,.025,WALNUT)
    for i in range(3):
        z=(i-1)*.18
        box(m,-.81,.81,.415,.47,z-.085,z+.085,CEDAR)
        for x in (-.65,.65):
            line(m,(x,.465,z),(x,.475,z),.013,BRONZE)
    # The two envoys left two dry places in soft, wind-blown snow.
    def drift(x,z,s,w,h,seed):
        def vertex(i,u):
            a=i*pi/9
            r=(1.+.095*cos(5.*a-seed)+.053*sin(7.*a+seed))*u
            return (x+cos(a)*s*r,.47+h*(1.-u*u),z+sin(a)*w*r)
        for u,v in ((.30,.67),(.67,1.12)):
            for i in range(18):
                if u==.3:
                    m.tris("ink",[vertex(i,u),vertex(0,0.),vertex(i+1,u)],[(0,1,2)],[(0,0),(.5,1.),(1.,0)],col=SNOW)
                m.quad("ink",[vertex(i,v),vertex(i,u),vertex(i+1,u),vertex(i+1,v)],col=SNOW)
    drift(-.712,.058,.096,.192,.049,.6)
    drift(-.645,-.127,.139,.086,.032,2.3)
    drift(-.052,.145,.151,.119,.044,1.6)
    drift(-.035,.007,.084,.098,.029,2.8)
    drift(.741,.034,.082,.196,.054,1.4)
    drift(.674,-.093,.135,.093,.035,3.4)
    drift(-.326,.208,.365,.050,.028,1.5)
    drift(.398,.198,.295,.053,.032,2.6)
    return m


def handle_motion():
    """The shared town rig kneels, works the brass thumb piece, then withdraws."""
    import numpy as np
    from motfile import load
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from quarry_motion import blend
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    if len(parts) not in (50,66) or parts[0]["name"]!="pelvis":
        raise ValueError("Check the garden actor rig")
    named={b["name"]:b for b in parts}
    tracks=[[] for b in parts]
    for t in range(80):
        kneel=smooth(t,0,31)
        reach=smooth(t,25,49)
        turn=smooth(t,49,78)
        world,aims={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            a=b["keys"][2186]
            r=b["keys"][2360]
            key=blend(a,r,kneel)
            tilt={"spine":-.126*kneel,"head":-.17*kneel+.126*reach}.get(n)
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                start=np.array((7.,64.,side*18.))
                low=np.array((13.,32.,side*12.))
                dest=np.array((27.+turn*1.2,51.,-12.8+turn*1.4)) if side<0 else np.array((15.,34.,13.))
                target=start+(low-start)*kneel+(dest-low)*reach
                hands(b,named,shoulder,target,aims)
            if n in aims:
                local=aims[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if tracks[i] and tracks[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            tracks[i].append(key)
    return motion_bytes(parts,tracks)


if __name__=="__main__":
    from hoshi_roofs import write
    write(PROJECT/"resource/native_environment/frost_handle.mot",handle_motion())
    root=PROJECT/"resource/native_environment"
    for k,m in (("stone",lantern()),("paper",sleeve()),("seat",bench())):
        # SMDL quantizes to 1/128 m. Preserve the frost and the cold wick.
        if k!="seat":
            for part in m.parts.values():
                for p in part[0]:
                    p*=SCALE
        save(root,"frost_"+k,m)
