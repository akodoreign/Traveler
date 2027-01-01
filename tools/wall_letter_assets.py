"""Natsuko's covered survey case, the sealed Kaiu summons and three acting tracks."""
from math import cos,pi,sin
from pathlib import Path
import sys
import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art
from wall_rites_assets import box,rod

ROLES=("trav_natsuko","side_sachiko","side_h_engineer")
SCALE=np.array([h.table("native_chara/roster.json")[k]["proportions"] for k in ROLES])*.01125
HEIGHT=(-.0016,.00522,.00494)
LENGTH=129
BANK="native_environment/summons_reply"
PAPER=(235,222,181)
INDIGO=(37,53,84)
RUSSET=(143,71,38)
BRASS=(232,175,91)
SEAL=(172,39,31)
START=np.array([-.142,.086,-.106])
AXIS=np.array([.008,.356,.222])
LOOP=.132


def tube():
    # A lacquer case with a bound lid. The loop backs tuck into the scout's
    # upper cuirass at two heights either side of the small map emblem.
    g=Mesh()
    def at(f):return START+f*AXIS
    rod(g,at(0),at(1),.041,RUSSET,24)
    for f,length,rad,col in [(0.,.055,.044,INDIGO),(.885,.119,.044,INDIGO),(.894,.016,.045,BRASS),
                           (.045,.014,.045,BRASS),(.972,.012,.045,BRASS),(.966,.048,.036,BRASS)]:
        rod(g,at(f),at(f+length),rad,col,24)
    for f in (.235,.772):
        rod(g,at(f-.019),at(f+.019),.0445,INDIGO,24)
        a=at(f)
        for s in (-1,1):
            end=a+[LOOP,.004*s,.019*s]
            rod(g,a+[.015,-.016*s,.031*s],end,.0066,(53,33,29),10)
            rod(g,a+[0.,-.021*s,.039*s],a+[.054,-.008*s,.035*s],.0023,BRASS,8)
    center=at(.5)
    rod(g,center-[.038,0,0],center-[.044,0,0],.022,BRASS,20)
    rod(g,center-[.044,0,0],center-[.045,0,0],.015,INDIGO,20)
    for s in (-1,0,1):
        rod(g,center+[-.046,.004*s,-.008],center+[-.046,.004*s,.008],.0012,BRASS,6)
    return g


def letter():
    # The paper's long edges bridge both supporting palms. A Kaiu corner
    # stamp and crossed vermilion cords remain visible under the wax seal.
    g=Mesh()
    box(g,0.,-.009,0.,.146,.009,.211,PAPER)
    for y in (-.0065,-.004,-.0014):
        box(g,0.,y,0.,.1467,.0007,.2116,(182,152,117))
    for s in (-1,1):
        box(g,0.,.0002,.097*s,.143,.001,.004,INDIGO)
        rod(g,(-.071,.001,.091*s),(-.003,.001,0.),.00073,(186,147,103),6)
    for j in range(3):
        for v in range(3+j):box(g,.032+.007*j,.001,.053+.006*v,.004,.001,.003,INDIGO)
    for u in (-.003,.003):
        rod(g,(-.073,.002,u),(.073,.002,u),.0016,SEAL,8)
        rod(g,(u,.002,-.106),(u,.002,.106),.0016,SEAL,8)
    rod(g,(0.,.002,0.),(0.,.008,0.),.019,SEAL,19)
    rod(g,(0.,.008,0.),(0.,.009,0.),.014,(136,29,23),20)
    for s in (-1,1):
        box(g,.006*s,.009,0.,.002,.001,.019,BRASS)
        box(g,0.,.009,.005*s,.016,.001,.002,BRASS)
    box(g,0.,.009,0.,.003,.001,.012,BRASS)
    return g


def paper(f):
    lift=smooth(f,20.,90.)
    return np.array([.261+.082*lift,.882+.116*lift,0.])


def palms(f,s):
    return paper(f)+[-.078,-.0385,s*.047]


def pose(role,f):
    parts,named=rig()
    world,goals={},{}
    y=HEIGHT[role]
    scale=SCALE[role]
    if role==0:
        dip=smooth(f,6,16)-smooth(f,16,35)
        turn=smooth(f,36,64)-smooth(f,65,78)
        point=smooth(f,79,106)
        bend=.032+.067*dip+.091*turn+.043*point
        glance=.085+.133*dip-.197*turn+.289*point-.322*smooth(f,106,127)
        roll=.065*turn-.113*smooth(f,108,126)
    elif role==1:
        notice=smooth(f,2,29)-smooth(f,34,53)
        wave=smooth(f,36,61)-smooth(f,65,90)
        shrug=smooth(f,89,113)
        bend=.038+.152*notice+.067*wave-.062*shrug
        glance=-.041-.061*wave+.138*shrug
        roll=.113*notice+.074*wave-.092*shrug
    else:
        nod=smooth(f,0,20)-smooth(f,22,49)
        bend=.095+.146*nod
        glance=.103+.103*nod-.218*smooth(f,61,91)
        roll=0.
    row=[]
    for b in parts:
        n=b["name"]
        k=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-bend if n=="spine" else -glance)
            if n=="head":rot=rot@matrix(X,roll)
            k["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            s=1 if n.endswith("F") else -1
            if role==2:pt=palms(f,s)
            elif role==0:
                u=point if s>0 else 0.
                pt=[.067+.161*u,.846+.242*u,s*(.196-.105*u)]
            else:
                u=wave if s<0 else notice
                pt=[.132+.223*u,.786+.239*u+.081*shrug,s*(.202-.099*u+.084*shrug)]
            reach(b,named,(local_matrix(k)@p)[3,:3],(pt-y*Y)/scale,goals,
                  np.array([-.54,-.74,.48*s]))
        if n in goals:k["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            if role==2:
                rot=orientation([1.,.07,0.],[0.,-s,0.]);curl=.058
            elif role==0:
                u=point if s>0 else 0.
                rot=orientation([.206-.95*u,-1.+1.39*u,.014],[0.,-.2,-1.]);curl=.148
            else:
                u=wave if s<0 else notice
                rot=orientation([.3+.72*u,-.89+1.213*u,0.],[0.,-.52*u,-1.]);curl=.163-.103*u
            if n.startswith(FINGERS):
                rot=matrix(X,s*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for item in (tube,letter):art(folder,"summons_"+item.__name__,item(),False)
    motion=bank(rig()[0],(pose(i,j) for i in range(3) for j in range(LENGTH)))
    (folder/"summons_reply.mot").write_bytes(motion)


if __name__=="__main__":
    build(Path(sys.argv[1]))
