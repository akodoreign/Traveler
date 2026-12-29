"""Lacquer tray, tea and hot water stand for the west table at the coast inn."""
from math import cos, sin, pi
from borders.mesh import Mesh
from court_frames import PROJECT, save, GOLD, RED
from stacks_props import BLACK, CEDAR, INDIGO, IVORY, JADE, WALNUT, line, box

TEA = (118, 75, 16)


def stand():
    m=Mesh()
    for x in (-.42,.42):
        for z in (-.19,.19):
            box(m,x-.04,x+.04,0.,.78,z-.043,z+.043,WALNUT)
            box(m,x-.045,x+.045,.08,.127,z-.048,z+.048,GOLD)
    for y in (.16,.72):
        box(m,-.5,.5,y,y+.067,-.27,.27,CEDAR)
        box(m,-.51,.51,y+.025,y+.034,-.28,.28,WALNUT)
    # Indigo cloth and a band of cream diamonds.
    box(m,-.47,.47,.787,.796,-.26,.26,INDIGO)
    box(m,-.299,.299,.361,.79,-.283,-.266,INDIGO)
    for x in (-.18,0.,.18):
        for s in (-1,1):
            for q in (-1,1):
                line(m,(x,.569+.094*s,-.289),(x+.07*q,.569,-.289),.008,IVORY)
    for y in (.39,.412):box(m,-.3,.3,y,y+.011,-.291,-.279,IVORY)
    for x in (-.28,.28):
        for j in range(4):
            y=.232+j*.036
            m.tube("ink",(x,y,-.09),(x,y+.035,-.09),.096,20,IVORY)
            m.tube("ink",(x,y+.023,-.09),(x,y+.032,-.09),.097,20,JADE)
    return m


def kettle():
    m=Mesh()
    for y,h,w,c in [(0.,.02,.092,BLACK),(.02,.19,.13,INDIGO),(.044,.055,.132,IVORY),
                     (.155,.163,.132,IVORY),(.19,.208,.1,BLACK),(.208,.23,.034,GOLD)]:
        m.tube("ink",(0,y,0),(0,h,0),w,24,c)
    line(m,(.084,.07,0),(.297,.146,0),.036,INDIGO)
    line(m,(.284,.142,0),(.357,.299,0),.028,INDIGO)
    line(m,(.336,.253,0),(.363,.309,0),.032,GOLD)
    for i in range(12):
        def at(t):return (0.,.183+.171*sin(pi*t/12.),.106*cos(pi*t/12.))
        line(m,at(i),at(i+1),.012,WALNUT)
    return m


def tray():
    m=Mesh()
    box(m,-.253,.253,0.,.024,-.16,.16,BLACK)
    box(m,-.248,.248,.024,.032,-.154,.154,RED)
    for s in (-1,1):
        x=.247*s; z=.157*s
        box(m,x-.012,x+.012,.023,.051,-.159,.159,BLACK)
        box(m,-.257,.257,.022,.048,z-.007,z+.007,WALNUT)
        box(m,-.257,.257,.043,.049,z-.008,z+.008,GOLD)
    for y,h,w,c in [(.031,.052,.114,BLACK),(.051,.066,.051,WALNUT),(.066,.179,.083,IVORY),
                    (.093,.128,.084,INDIGO),(.101,.107,.085,IVORY),(.178,.188,.084,GOLD),
                    (.188,.194,.076,TEA)]:
        m.tube("ink",(0.,y,0.),(0.,h,0.),w,24,c)
    return m


if __name__=="__main__":
    stream=Mesh()
    line(stream,(0.,0.,0.),(0.,1.,0.),.009,(204,155,59))
    for name,m in (("stand",stand()),("pot",kettle()),("tray",tray()),("stream",stream)):
        save(PROJECT/"resource/native_environment","brief_"+name,m)
