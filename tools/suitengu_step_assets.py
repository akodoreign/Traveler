"""Sea offerings for the crane port and the shared kneel at both coves."""
from math import cos, sin, pi
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from drop_soup_motion import matrix, quaternion, smooth
from human_fit import motion, frame
from kitsuki_hands import Z
from lion_wood import lathe
from payroll_props import plane
from river_charge_assets import art

BANK="native_environment/pilgrim_rest"


def kneel():
    # Hold the front sole still and let the heel rise under the two longer
    # coats. Propagate the ankle and knee displacements into the pelvis so
    # the guest looks up to listen and Rensei stays bowed in prayer.
    parts=motion(BANK)
    for j in range(378):
        f=j%126
        i=min(j,126+f)
        w=frame(BANK,i)
        row=[dict(part["keys"][i]) for part in parts]
        by={p["name"]:k for p,k in zip(parts,row)}
        s=smooth(f,22.,82.)
        heel=matrix(Z,(-.245 if j<126 else 0. if j<252 else -.139)*s)
        lift=matrix(Z,-0.35*s)
        pivot=np.array([.108,0.,0.])/.01125
        ankle=w["footN"][3,:3]
        delta=(ankle-pivot)@heel+pivot-ankle
        thigh=w["thighN"][3,:3]-w["shinN"][3,:3]
        back=matrix(Z,0.047*s)
        reach=w['shinN'][3,:3]-w['footN'][3,:3]
        delta+=reach@back-reach
        for side in ("N","F"):
            hip,shin,foot=(part+side for part in ("thigh","shin","foot"))
            leg=w[shin][:3,:3]@back
            upper=w[hip][:3,:3]@lift
            by[hip]["q"]=quaternion(upper@np.linalg.inv(w["pelvis"][:3,:3]))
            by[shin]["q"]=quaternion(leg@np.linalg.inv(upper))
            by[foot]["q"]=quaternion(w[foot][:3,:3]@heel@np.linalg.inv(leg))
        by["pelvis"]["p"]=w["pelvis"][3,:3]+delta+thigh@lift-thigh
        # Counterbalance the travelling heel against the fitted sole.
        if j<126:
            lift_mm=.84-1.78*smooth(f,20.,35.)+2.27*smooth(f,38.,52.)-.96*smooth(f,61.,78.)
        elif j<252:
            lift_mm=1.14+.72*smooth(f,35.,54.)-.84*smooth(f,60.,82.)
        else:
            lift_mm=.95-1.03*smooth(f,19.,34.)-.87*smooth(f,61.,80.)
        by["pelvis"]["p"][1]+=lift_mm/11.25
        yield row

def shell(g,cx,cz,h,size,light,shade):
    # Radiating ribs, scalloped lip and the two little ears of the hinge.
    def p(i,j):
        t=i*pi/12
        a=h+.95*(i/14.-1.)
        d=j/6.
        r=size*d*(1.-.025*cos(t*6))
        ridge=(.37+.067*(i%2))*sin(d*pi*.908)**.69
        return cx+r*sin(a),.0008+size*ridge,cz+r*cos(a)
    for i in range(28):
        for j in range(6):
            tint=(242,202,151) if j==5 else light if i%2 else shade
            points=[p(i,j),p(i,j+1),p(i+1,j+1),p(i+1,j)]
            plane(g,points[:3] if not j else points,tint)
    for sign in (-1,1):
        plane(g,[(cx+x*size*cos(h)*sign+z*size*sin(h),y,cz+z*size*cos(h)-x*size*sin(h)*sign)
                 for x,z,y in ((0.,0.,.002),(.32,-.07,.001),(.25,.24,.011))],shade)


def boat(g):
    # One unmarked folded offering. The inspectable crew mark belongs
    # only to the larger boat beside the western lantern.
    def p(x,y,z):
        return -.315+x*.982+z*.189,.00045+y,.046+z*.982-x*.189
    for s in (-1.,1.):
        a,b=p(s*.146,.098,0.),p(s*.069,0.,0.)
        for t in (-1.,1.):
            e=p(0.,.065,.061*t)
            f=p(.014*s,.002,.032*t)
            plane(g,[a,b,f,e],(235,225,194) if s<0 else (252,242,211))
            plane(g,[a,e,p(.041*s,.061,.045*t)],(201,179,152))
            plane(g,[p(0.,.154,0.),p(.093*s,.037,0.),p(0.,.051,.052*t)],
                  (249,240,205) if s*t<0 else (220,203,179))
            plane(g,[p(s*.069,.009,.001),p(s*.072,.014,.002),
                     p(0.,.015,.039*t),p(0.,.009,.036*t)],(43,92,118))


def rope(g):
    # Three fibres coil into a loose eye. Red thread binds the ends.
    for i,tint in enumerate(((145,96,48),(196,145,83),(231,184,109))):
        def loc(t):
            a=-1.3+11.67*t
            r=.052+.060*t
            e=.006*cos(98.*t+i*2*pi/3)
            return (.302+(.014+e+r)*cos(a),.014+.006*sin(98.*t+i*2*pi/3),.048+(.001+e+r*.82)*sin(a))
        for j in range(159):
            g.tube("ink",loc(j/159),loc((j+1)/159),.0074,6,col=tint)
    for t in (.013,.984):
        def binding(s):
            a,_,b=loc(s)
            return a,.0155,b
        g.tube("ink",binding(t-.014),binding(t+.014),.015,10,col=(159,47,31))


def offerings():
    g=Mesh()
    sea=(42,102,101)
    rim=(193,145,77)
    lathe(g,[(0.,0.),(.101,0.),(.108,.008),(.107,.025),(.134,.039),
             (.19,.102),(.197,.136),(.198,.143),(.185,.143),(.18,.13)],
          [sea,rim,sea,rim,sea,(64,133,125),sea,rim,sea],48)
    lathe(g,[(.182,.131),(.17,.131),(.154,.131),(.081,.131),(0.,.131)],
          [(183,229,213),(85,180,176),(53,141,151),(28,90,118)],48)
    for j in (0,1):
        for i in range(12):
            a=.078*i+.74+j*pi
            r=.157-.015*j
            g.tube("ink",(r*cos(a),.1317,r*sin(a)),(r*cos(a+.079),.1317,r*sin(a+.079)),
                   .0012,5,col=(206,237,223))
    boat(g)
    rope(g)
    shell(g,-.303,-.078,3.41,.086,(253,212,177),(177,104,67))
    shell(g,.276,-.086,3.91,.102,(255,225,192),(196,138,107))
    shell(g,.342,-.111,2.33,.076,(252,176,151),(160,74,61))
    shell(g,-.379,-.048,4.40,.083,(232,209,182),(157,125,108))
    return g


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    art(folder,"suitengu_offerings",offerings())
    (folder/"suitengu_kneel.mot").write_bytes(bank(motion(BANK),kneel()))


if __name__=="__main__":
    build(Path(sys.argv[1]))
