"""A jasper scorpion and the separate keepsake from Kudo."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT,smdl,pm,TEX,write
from payroll_props import precise
def path(g,c,r,*points):
    for a,b in zip(points,points[1:]):
        g.tube('ink',a,b,r,k=8,col=c)
def jasper():
    g=Mesh()
    red=(160,24,40)
    gold=(214,158,74)
    path(g,gold,.0018,(-.066,.056,.038),(0.,.024,.0),(.066,.056,.038))
    for r,z,c in ((.033,.009,gold),(.030,.006,(252,204,123))):
        g.tube('ink',(0.,0.,z+.006),(0.,0.,z),r,k=24,col=c)
    path(g,red,.0105,(0.,.015,.0),(0.,-.01,.0))
    for s in (-1.,1.):
        for j in (.004,-.003,-.009):
            path(g,red,.0022,(.005*s,j,.0),(.014*s,j,.0),(.019*s,j-.005,.0))
        path(g,red,.0038,(.004*s,.008,.0),(.018*s,.016,.0),(.022*s,.025,.0))
        path(g,(214,54,38),.003,(.018*s,.017,.0),(.014*s,.024,.0))
    path(g,red,.0038,(.0,-.006,.0),(-.003,-.017,.0),(.004,-.024,.0),(.016,-.024,.0),(.020,-.018,.0))
    path(g,gold,.002,(.020,-.018,.0),(.015,-.015,.0))
    return g
def fox():
    g=Mesh()
    white=(241,220,172)
    ochre=(218,114,43)
    path(g,(174,43,32),.0021,(0.,.011,.036),(0.,0.,0.),(0.,-.062,0.))
    path(g,ochre,.017,(0.,-.059,.0),(0.,-.086,.0))
    for s in (-1.,1.):
        path(g,ochre,.008,(.009*s,-.061,.0),(.018*s,-.046,.0))
        path(g,white,.005,(.014*s,-.074,-.007),(.0,-.084,-.016))
        path(g,(47,29,33),.002,(.004*s,-.072,-.016),(.011*s,-.069,-.014))
    path(g,(42,28,36),.003,(0.,-.084,-.019),(0.,-.086,-.019))
    for j in range(9):
        a=2.*pi*j/9.
        path(g,(183,40,29),.0019,(0.,-.088,.0),(.009*cos(a),-.117,.009*sin(a)))
    return g
ART={'fox':fox,'jasper':jasper}
def build(root):
    for k,fn in ART.items():
        name='mitsue_road_'+k
        g=precise(fn())
        keys=list(g.parts)
        blob,a,b=smdl(g,keys)
        write(root/(name+'.mdl'),blob)
        write(root/(name+'.pm'),pm(name,a,b,[(m,.87,TEX[m])for m in keys]).encode())
if __name__=='__main__':build(PROJECT/'resource/native_environment')
