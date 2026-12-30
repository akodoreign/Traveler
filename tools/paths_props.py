"""Hiruma torches and the Broken Earth's scree, each about its actual pivot."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import plane,precise
from fallen_maps_props import line
from ram_art import ring

def flambeau():
    g=Mesh()
    line(g,(0.,-.268,0.),(0.,.351,0.),.019,(104,56,31))
    for i in range(11):
        a=i*2*pi/11
        x,z=sin(a),cos(a)
        line(g,(.019*x,.193,.019*z),(.043*x,.357+.019*cos(i*2),.043*z),
             .009,(145,93,41)if i%3 else(107,54,28))
    for y,r in ((.199,.025),(.217,.028),(.299,.043),(.313,.044)):
        ring(g,(.0,y,.0),1,r,.008,(71,49,38),13)
    return g

def rock(n):
    g=Mesh()
    # Each stratum has different bedding. The polar caps are small flat faces.
    faces=9+n
    levels=[]
    for j,(y,r)in enumerate([(-.951,.245),(-.692,.677),(-.225,.987),(.325,.888),(.803,.536),(.976,.203)]):
        band=[]
        for i in range(faces):
            a=2*pi*(i+.21*sin(4*j+n))/faces
            reach=r*(.966+.077*cos(i*1.783+n*2.8)+.069*sin(3*a+j))
            h=y+.065*cos(i*2.111+n+j*4)if 0<j<5 else y
            band.append((reach*cos(a),h,reach*sin(a)))
        levels.append(band)
    for j in range(5):
        for i in range(faces):
            k=(i+1)%faces
            value=57+int(6*cos(i*2.1+j)+9*j+7*sin(i*n+j))
            rgb=(value+5*n,value+14,value+14+2*n)
            plane(g,[levels[j][i],levels[j][k],levels[j+1][k],levels[j+1][i]],rgb)
    plane(g,levels[0],(78,86,93))
    plane(g,levels[-1],(117,123,121))
    return g

def build(root):
    save(root,"court_jade_torch",precise(flambeau()))
    for i in range(3):save(root,"court_jade_rock"+str(i),precise(rock(i)))

if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
