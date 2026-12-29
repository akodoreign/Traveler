"""Grand Sumai props and a short set of motions for the existing field actors."""
from math import pi,sin
import numpy as np

from borders.mesh import Mesh,smdl,pm
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands


def presentation():
    g=Mesh()
    # Vermilion tray, silk lining, gilt edging and a pair of blade rests.
    for w,d,y,th,c in ((.291,.11,.009,.028,(133,22,16)),(.306,.124,.034,.018,(246,176,47)),
                        (.296,.113,.052,.014,(89,18,23))):
        g.box("paint",-w,w,y,y+th,-d,d,col=c)
    for x in (-.147,.104):
        g.box("paint",x-.013,x+.013,.066,.099,-.046,.046,col=(93,31,16))
    # The miniature's hilt is wrapped in green and gold. Two angled jade
    # bevels converge on a short, upswept point.
    for i in range(15):
        x=-.232+i*.01
        g.tube("paint",(x,.117,0),(x+.01,.117,0),.022,8,
               col=(247,178,48) if i%3==0 or i==14 else (21,72,48))
    g.tube("paint",(-.081,.117,0),(-.061,.117,0),.051,10,col=(241,163,32))
    for x0,x1,width,end in ((-.061,.16,.038,.034),(.16,.253,.034,.001)):
        for side,c in ((1,(67,197,105)),(-1,(16,122,73))):
            pts=[(x0,.133,0),(x1,.131,0),(x1,.108,end*side),(x0,.108,width*side)]
            for face in (pts,pts[::-1]): g.quad("paint",face,col=c)
            g.tube("paint",pts[2],pts[3],.0045,5,col=(157,250,198))
    return g


def ledger():
    g=Mesh()
    g.box("paint",-.218,.218,-.026,.011,-.129,.129,col=(255,242,203))
    for a,b in ((-.226,-.218),(.218,.226)):
        g.box("paint",a,b,-.026,.011,-.14,.14,col=(127,54,18))
    for a,b in ((-.14,-.129),(.129,.14)):
        g.box("paint",-.218,.218,-.026,.011,a,b,col=(189,108,24))
    return g


def pen():
    g=Mesh()
    for y,t,r,col in ((-.159,-.131,.009,(36,21,14)),(-.131,-.078,.016,(232,196,131)),
                      (-.078,.21,.012,(117,53,18)),(-.078,-.059,.015,(236,155,50))):
        g.tube("paint",(0.,y,0.),(0.,t,0.),r,8,col=col)
    return g


def stroke():
    g=Mesh()
    g.tube("paint",(0.,0.,0.),(.033,0.,-.009),.005,6,col=(13,8,3))
    g.tube("paint",(.021,0.,.008),(.012,0.,-.029),.005,6,col=(26,15,6))
    return g


def tracks(parts):
    named={b["name"]:b for b in parts}
    out=[[] for _ in parts]
    for t in range(270):
        receive=40<=t<80
        lean=smooth(t,80,104) if 80<=t<120 else 0.
        listen=smooth(t,120,144) if 120<=t<160 else 0.
        if t>=160: listen=1.-smooth(t,160,176)
        write=smooth(t,165,188)
        u=smooth(t%40,0,30) if t<80 else 0.
        arc=sin(pi*u)
        beat=max(0,min(t-189,63))
        world,target={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            # Both actors incline from the spine to speak quietly. The
            # recipient ducks his head to the writing tablet as they part.
            tilt=0.
            if name=="spine": tilt=-.47*lean-.35*listen-.14*write-.22*u
            if name=="head": tilt=-.25*write-.13*u+.05*listen-.05*lean*sin(.55*t)
            if tilt:
                m=(local_matrix(key)@parent)[:3,:3]
                local=m@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(shoulder[2])
                if t<80:
                    shift=0. if not receive else -1.*(1.-u)
                    goal=(17.+17.*u+shift,69.+6.*u+2.*arc+shift,sign*(12.-2.5*u))
                elif t<120:
                    goal=(5.+23.*lean,63.+30.*lean,sign*(15.-8.*lean)) if sign>0 else (9.,65.,-15.)
                elif name=="upperF":
                    goal=(14.+6.*listen+7.*write,63.+6.*write,14.-6.*write)
                else:
                    row=(beat%32)//8
                    col=beat//32
                    goal=(12.+write*(15.-3.*row)+6.*listen,
                          64.+16.*write+write*sin(beat*pi/8.)**2*1.4,
                          -14.+(7.+6.*col+sin(beat*pi/4.))*write)
                hands(b,named,shoulder,np.array(goal),target)
            if name in target:
                local=target[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if out[i] and out[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            if receive and name=="pelvis": key["p"][1]-=29.
            out[i].append(key)
    return out


def write_props(project):
    root=project/"resource/native_environment"
    parts=load(project/"resource/native_chara/town.mot")["parts"]
    write(root/"jade_ceremony.mot",motion_bytes(parts,tracks(parts)))
    for model in (presentation,ledger,pen,stroke):
        name="jade_"+model.__name__
        mesh,lo,hi=smdl(model(),["paint"])
        write(root/(name+".mdl"),mesh)
        write(root/(name+".pm"),pm(name,lo,hi,[("paint",.86,"cm_white.png")]).encode())
