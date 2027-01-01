"""Hiruto's black stones, given to Shizue in his private garden."""
from pathlib import Path
from math import sin, cos, pi
import sys
import numpy as np

from human_fit import motion
from desk_pose import desk_keys
from borrowed_body_assets import bank
from chapel_cry_assets import hands
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from kitsuki_hands import FINGERS, orientation, X, Y, Z
from lion_reach import DRESS
from river_charge_assets import art
from borders.mesh import Mesh
from lion_wood import lathe
from broken_shrine_assets import orb

SEAT=.434


def bowl(f):
    # Lord faces -Z. Keep the transfer high enough to clear the board.
    return np.array((0.,.371+.068*sin(pi*smooth(f,12,115)),
                     .19*(1.-smooth(f,15,55)-smooth(f,72,113))))


def present(parts,f,lord):
    scale,width=DRESS[lord]
    size=scale*[width,1.,width]
    center=bowl(f)
    forward=SEAT+center[2]*(1-2*lord)
    grasp=1.-smooth(f,72,104) if lord else smooth(f,20,53)
    reach=smooth(f,14,51)-smooth(f,75,111)
    look=smooth(f,108,133)
    width=np.array([width,1.,width])
    world,solved={},{}
    named={b["name"]:b for b in parts}
    row=[]
    for b,k in desk_keys(parts,lift=11.):
        name=b["name"]
        p=world.get(b["parent"],np.eye(4))
        if lord and name in ("pelvis","sheathed"):
            k["p"][1]+=1.078
        if name in ("spine","head"):
            # Meet the speaker's eyes, looking down as the bowl changes hands.
            angle=-.125-.203*reach if name=="spine" else .363-.459*reach+.021*look
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,angle)
            if name=="head":
                turn=smooth(f,119,134)
                rot=rot@matrix(Y,.785*turn*(-1. if lord else 1.))
            k["q"]=quaternion(rot@np.linalg.inv(p[:3,:3]))
        if name.startswith("foot"):
            k["q"]=quaternion(b["bind"][:3,:3]@matrix(Z,-1.846 if lord else -2.086)@np.linalg.inv(p[:3,:3]))
        if name.startswith("upper"):
            s=1. if name=="upperF" else -1.
            shoulder=(local_matrix(k)@p)[3,:3]
            contact=np.array((forward-.125,center[1]-(.01087 if lord else .00981)-.00052*s,s*.039))
            rest=np.array((.174,.305,s*.162))
            dest=(rest+(contact-rest)*grasp)/size
            hands(b,named,shoulder,dest,solved,.03)
        if name in solved:
            k["q"]=quaternion((solved[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            s=1. if side=="F" else -1.
            rot=orientation([1.,-.12+.14*grasp,-s*.064],[0.,1.,0.])
            if name.startswith(FINGERS):
                rot=matrix(X,s*int(name[-1])*.07)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}

def black():
    g=Mesh()
    oak=(140,83,53); rim=(220,153,75); dark=(84,41,35)
    lathe(g, [(0.,0.),(.069,0.),(.075,.006),(.082,.028),
              (.081,.033),(.082,.035),(.079,.045),(.078,.048),
              (.072,.048),(.07,.044),(.059,.013),(0.,.013)],
          [dark,oak,oak,dark,rim,oak,rim,oak,dark,oak,dark],36)
    for i in range(24):
        a=2*pi*i/24.
        if i%3:continue
        for j in range(4):
            t=a+j*pi*.5
            orb(g,.079*cos(a)+.0048*cos(t),.018+.005*sin(t),.079*sin(a)+.0048*sin(a)*cos(t),
                .0027,.004,.0027,rim,sides=8,rings=5)
    # Domed stones, rubbed lighter across the upper surface.
    for j,n in enumerate((1,6,12)):
        for i in range(n):
            a=i*pi*2/n
            x,z=j*.022*cos(a),j*.022*sin(a)
            for k in range(3):
                y=.019+.012*k
                if j==2 and k==2 and i%3==0:break
                orb(g,x,y,z,.0112,.0062,.0112,(25,27,33),sides=16,rings=7)
                if k>0:
                    orb(g,x-.0022,y+.0054,z+.002,.0035,.00052,.0028,
                        (74,77,84),sides=10,rings=5)
    return g

def bank_stone(g,x,z,r,h,d,phase):
    # Root each weathered stone in the bank, with a faceted cap and dark foot.
    pos,faces,colors=[],[],[]
    for j,(v,w,c) in enumerate(((-.12,.83,(71,72,68)),(.14,1.,(93,96,88)),
                                (.64,.88,(107,114,108)),(.92,.59,(116,127,105)),
                                (1.,.27,(129,138,108)))):
        for i in range(9):
            a=2*pi*i/9.
            f=w*(1.+.086*sin(a*3.+phase)+.047*cos(a*2.+j))
            pos.append((x+r*(f*cos(a)-.16*v),-.235+h*(v+.043*cos(2*a+phase)),z+d*f*sin(a)))
            colors.append(c)
            if j:
                p=9*j+i
                q=9*j+(i+1)%9
                faces.extend(((p-9,p,q),(q,q-9,p-9)))
    for i in range(1,8):
        faces.append((36,37+i,36+i))
    g.tris("ink",pos,faces,[(0.,0.)]*len(pos),col=colors)


def garden():
    g=Mesh()
    def block(x1,x2,y1,y2,z1,z2,c):
        g.box("ink",x1,x2,y1,y2,z1,z2,col=c,faces="nsewtb")
    soil=(90,103,60); wall=(192,158,105); post=(102,59,41); tile=(52,46,51)
    block(-8.,8.,-.49,-.235,-7.,7.,soil)
    # Broad verandah, center mat and two steps down to the garden.
    for i in range(19):
        z=i*.23-2.186
        block(-2.39,2.39,-.093,-.004,z,z+.228,(145+5*(i%3),91,56))
    for i in (-1,1):
        for z in (-1.752,1.75):
            block(2.13*i-.084,2.13*i+.084,-.243,-.073,z-.084,z+.084,post)
    for i in range(2):
        x=2.391+.207*i
        block(x,x+.206,-.241,-.08*(i+1),-.631,.631,post)
    for i in range(59):
        block(-.823,.823,-.006,0.,-.955+i*.032,-.92312+i*.032,
              (213,175+i%3*3,112))
    for s in (-1,1):
        block(.82*s-.043,.82*s+.043,-.003,.005,-.954,.935,(67,62,51))
        for j in range(4):
            z=s*(2.972+j*.954)
            block(.986,1.954,-.242,-.219,z-.31,z+.31,(158,151,134))
    for side in (-1,1):
        z=side*5.45
        block(-7.93,7.93,-.24,2.69,z-.083,z+.083,wall)
        block(-7.93,7.93,2.696,2.858,z-.27,z+.27,tile)
        for i in range(-6,7):
            x=i*1.32
            block(x-.05,x+.05,-.24,2.722,z-.116,z+.116,post)
        x=side*6.58
        block(x-.083,x+.083,-.24,2.69,-5.45,5.45,wall)
        block(x-.27,x+.27,2.696,2.858,-5.45,5.45,tile)
        for i in range(-4,5):
            z=i*1.32
            block(x-.116,x+.116,-.24,2.722,z-.05,z+.05,post)
    for phase,stone in enumerate(((-5.53,-1.27,.52,.571,.58),(-5.39,-1.81,.47,.342,.36),
            (-5.48,1.36,.47,.621,.53),(-5.66,1.93,.61,.927,.48),(-5.13,1.92,.58,.342,.437),
            (-4.94,-2.089,.54,.284,.361),(-2.758,2.777,.42,.351,.52),
            (4.019,-2.021,.52,.537,.71),(3.518,-1.938,.321,.284,.46),
            (-.884,-3.411,.446,.611,.66),(-.561,-3.312,.491,.326,.58))):
        bank_stone(g,*stone,phase)
    # One shared vertex per point on each depth ring, continuous all the
    # way around the bank. Keep the top plane separate from the moving ripples.
    pos,faces,colors=[(-3.83,-.18,0.)],[],[(23,56,67)]
    for ring,(rho,c) in enumerate(((.51,(32,75,81)),(.82,(54,99,99)),(1.,(76,122,116)))):
        for i in range(72):
            a=i*pi/36.
            w=rho*(1.+.055*sin(a*8.)+.026*cos(a*3.))
            x,z=-3.83+w*1.372*cos(a),w*2.017*sin(a)
            p=len(pos)
            q=1+ring*72+(i+1)%72
            pos.append((x,-.18,z))
            colors.append(c)
            if ring==0:faces.append((0,q,p))
            else:faces.extend(((p-72,q,p),(p-72,q-72,q)))
            if ring==2 and i%2==0:
                orb(g,x,-.198,z,.186+.038*cos(i),.099+.037*sin(i),.237+.025*sin(i*3),
                    (109+i%31,108+i%27,92+i%23),sides=9,rings=5)
    g.tris("ink",pos,faces,[(0.,0.)]*len(pos),col=colors,nor=[(0.,1.,0.)]*len(pos))
    for i in range(8):
        a=2*pi*i/8.
        x=-3.83+1.021*cos(a)
        z=1.637*sin(a)
        orb(g,x,-.17,z,.182,.011,.154,(69,111,62),sides=12,rings=5)
        if i%3:
            for j in range(7):
                b=j*2*pi/7.
                orb(g,x+.036*cos(b),-.151,z+.036*sin(b),
                    .032,.026,.032,(245,201,165),sides=9,rings=6)
            orb(g,x,-.133,z,.028,.018,.028,(250,176,78),sides=9,rings=5)
    return g


def ripple():
    g=Mesh()
    for i in range(51):
        def wave(j):
            a=j*2*pi/51.
            return (.648*cos(a),0.,.648*sin(a))
        g.tube("ink",wave(i),wave(i+1),.008,6,
               col=(215,248,208) if i%17<10 else (152,204,187))
    return g


def leaf():
    g=Mesh()
    for i in range(6):
        def edge(j):
            a=j*pi/3.
            return (.032*cos(a),.008*cos(2*a),.06*sin(a))
        g.tris("ink",[(0.,.011,0.),edge(i+1),edge(i)],[(0,1,2),(2,1,0)],
               [(0,0),(1,1),(0,1)],col=[(254,206,78),(184,50,20),(204,76,15)])
    g.tube("ink",(0.,.008,-.088),(0.,.01,.03),.002,5,col=(246,167,73))
    return g


def build(dst):
    dst=Path(dst)
    dst.mkdir(exist_ok=True,parents=True)
    art(dst,"hiruto_black",black())
    art(dst,"hiruto_mat",garden())
    art(dst,"hiruto_leaf",leaf())
    art(dst,"hiruto_ring",ripple())
    parts=motion("native_chara/town")
    # 135 frames per actor. Preserve the joint hold on frames 53 to 72.
    poses=(present(parts,f,lord)[0] for lord in (False,True) for f in range(135))
    (dst/"hiruto_gift.mot").write_bytes(bank(parts,poses))


if __name__=="__main__":
    build(sys.argv[1])
