"""The three repairs appear as separate loads in front of the same boat."""
from math import cos,sin,pi
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise

TIE=(199,151,93)
SKIN=(108,58,31)
PLANK=(187,102,51)
RIND=(227,154,76)
IRON=(56,63,78)
SHINE=(173,188,190)


def seam():
    m=Mesh()
    for j in range(3):
        for i in range(4):
            y=.034+.069*j
            z=(i-1.5)*.080
            x=.023*cos(i+3*j)
            box(m,x,y,z,.677,.068,.079,(PLANK,SKIN,RIND)[(i+j)%3])
            for end in (-1,1):
                box(m,x+.339*end,y,z,.0024,.059,.071,RIND)
                for a in range(3):
                    box(m,x+.3405*end,y+.014*(a-1),z,.0016,.002,.067,PLANK)
    for x in (-.18,.18):
        for i in range(4):
            xx=x+.011*i
            for s in (-1,1):
                m.tube('ink',(xx,.008,s*.162),(xx,.207,s*.162),.006,6,TIE)
            m.tube('ink',(xx,.208,-.162),(xx,.208,.162),.006,6,TIE)
    return m


def nails():
    m=Mesh()
    box(m,0.,.014,0.,.255,.028,.230,SKIN)
    for s in (-1,1):
        box(m,0.,.081,s*.115,.274,.162,.017,RIND)
        box(m,s*.127,.081,0.,.018,.162,.221,PLANK)
        for i in range(2):box(m,0.,.046+i*.071,s*.124,.265,.017,.003,TIE)
    for i in range(7):
        for j in range(6):
            x,z=.032*(i-3),.033*(j-2.5)
            tip=.162+.034*(1+cos(i+2*j))
            box(m,x,tip*.5+.02,z,.011,tip-.04,.011,IRON)
            m.tube('ink',(x,tip-.004,z),(x,tip+.004,z),.013,7,SHINE if (i+j)%3 else IRON)
    return m


def pitch():
    m=Mesh()
    m.tube('ink',(0.,0.,0.),(0.,.253,0.),.138,20,SKIN)
    for j in range(20):
        x=.137*cos(j*pi/10);z=.137*sin(j*pi/10)
        m.tube('ink',(x,.005,z),(x,.25,z),.006,4,PLANK)
    for y in (.035,.186,.233):
        m.tube('ink',(0.,y,0.),(0.,y+.022,0.),.146,20,IRON)
    m.tube('ink',(0.,.254,0.),(0.,.256,0.),.128,20,(29,21,31))
    for i in range(7):
        x=.043*(-2+cos(i*.87))
        z=.056*sin(i*.87)
        m.tube('ink',(x,.256,z),(x,.258,z),.006+i*.0008,6,(98,79,102))
    return m


ART={'timber':seam,'keg':pitch,'spikes':nails}


def files():
    return ['quay_'+n+ext for n in ART for ext in ('.mdl','.pm')]


def build(root):
    for n,fn in ART.items():save(root,'quay_'+n,precise(fn()))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
