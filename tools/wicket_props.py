"""A small snow-crested wicket between the two guest houses."""
from math import cos, sin, pi
from borders.mesh import Mesh
from court_frames import PROJECT, save, BRONZE, GOLD, CHESTNUT, RED
from stacks_props import INK, IVORY, CEDAR, INDIGO, line, box, BLACK, WALNUT

TILE=(61,67,82)
LIGHT=(176,205,215)


def snow(m,x,y,z,r):
    for i in range(6):
        a=pi*i/3
        def point(t,w):
            return (x+r*(cos(a)*t-sin(a)*w),y+r*(sin(a)*t+cos(a)*w),z)
        line(m,point(0.,0.),point(1.,0.),.011,IVORY)
        for s in (-1,1):
            line(m,point(.57,0.),point(.84,.29*s),.009,IVORY)


def header():
    m=Mesh()
    for s in (-1.,1.):
        x=s*.54
        box(m,x-.061,x+.061,.013,1.92,-.074,.115,WALNUT)
        box(m,x-.032,x+.032,.068,1.756,-.081,-.073,CEDAR)
        for y in (.05,.273,1.58,1.78):
            box(m,x-.074,x+.074,y,y+.068,-.089,.124,BRONZE)
        box(m,x-.07,x+.07,.003,.139,-.105,.141,TILE)
    box(m,-.618,.618,.004,.039,-.096,.09,TILE)
    box(m,-.653,.653,1.743,1.924,-.113,.122,CHESTNUT)
    box(m,-.71,.71,1.906,1.986,-.148,.142,BRONZE)
    box(m,-.793,.793,1.98,2.031,-.279,.264,TILE)
    for x in range(-5,6):
        u=.143*x
        for s in (-1,1):
            line(m,(u,2.156,.0),(u,2.024,s*.303),.046,TILE)
            line(m,(u,2.019,s*.301),(u,2.021,s*.311),.026,BRONZE)
    line(m,(-.728,2.162,0.),(.728,2.162,0.),.054,INK)
    box(m,-.16,.16,1.693,2.025,-.135,-.113,GOLD)
    box(m,-.141,.141,1.715,2.002,-.145,-.133,INDIGO)
    snow(m,0.,1.862,-.155,.113)
    return m


def leaf():
    m=Mesh()
    box(m,-.247,.247,.04,1.774,-.026,.026,WALNUT)
    box(m,-.202,.202,.14,.73,-.033,-.025,CEDAR)
    box(m,-.206,.206,.812,1.66,-.033,-.026,LIGHT)
    for i in range(-1,2):
        x=i*.109
        box(m,x-.012,x+.012,.812,1.66,-.048,-.033,CEDAR)
    for i in range(4):
        y=.97+.177*i
        box(m,-.22,.22,y,y+.018,-.051,-.033,CEDAR)
    for y in (.091,.74,1.66):
        box(m,-.246,.246,y,y+.056,-.059,-.026,CHESTNUT)
    box(m,-.056,.056,.72,.807,-.066,-.059,GOLD)
    line(m,(-.064,.749,-.093),(.064,.749,-.093),.013,BRONZE)
    return m


if __name__=="__main__":
    root=PROJECT/"resource/native_environment"
    for k,model in (("frame",header()),("leaf",leaf())):
        save(root,"wicket_"+k,model)
