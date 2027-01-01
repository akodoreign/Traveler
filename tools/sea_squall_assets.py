"""The approaching storm front and the White Wing's rolling seaway."""
from math import cos, sin, pi
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from river_charge_assets import art

NAMES=("squall_banks","squall_wall","squall_sky","squall_spindrift")


def grid(g,x,y,z,color):
    pts=np.stack((x,y,z),-1).reshape(-1,3)
    n=x.shape[1]
    i=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    faces=np.stack((i,i+n,i+1,i+1,i+n,i+n+1),1).reshape(-1,3)
    g.tris("ink",pts,faces,np.zeros((len(pts),2)),col=color.reshape(-1,3))


def blend(a,b,f):
    return np.array(a)+(np.asarray(b)-a)*np.clip(f,0.,1.)[...,None]


def heave(x,z):
    # Same three travelling swells under the keel samples in the director.
    return .193*np.sin(1.234*z+.394*x)+.148*np.sin(1.576*z-.38*x+1.4)+.05*np.sin(.43*x+2.87*z)


def banks():
    g=Mesh()
    x,z=np.meshgrid(np.linspace(-21.,21.,243),np.linspace(-16.,29.,285))
    h=heave(x,z)
    chop=.026*np.sin(5.1*z+.969*x)*np.cos(1.45*x-4.*z)+.011*np.sin(10.*z+.373*x)
    rgb=blend((9,32,54),(36,114,138),.37+h+3.1*chop)
    light=.5+.22*np.sin(8.6*z+.52*x)+.27*np.cos(9.2*z-.61*x)
    rgb=blend(rgb,(213,224,221),3.2*(h+.26*light+2.9*chop-.433))
    grid(g,x,h+chop,z,rgb)
    return g


def wall():
    g=Mesh()
    # A concave undercut, rolling forward beneath a crest torn into spray.
    profile=np.array([[.28,-1.8],[.53,-.06],[.91,.17],[1.,.36],[.91,.59],[.68,.77],
                      [.28,.896],[-.19,.956],[-.65,.959],[-.977,.925],[-1.231,.883],
                      [-1.32,.919],[-1.315,.987],[-1.152,1.051],[-.75,1.097],
                      [-.249,1.101],[.245,1.077],[1.01,1.02],[1.86,.84],[3.14,.27],[3.59,-1.]])
    x,v=np.meshgrid(np.linspace(-18.,18.,331),np.linspace(0.,len(profile)-1,88))
    u=np.arange(len(profile))
    z=np.interp(v,u,profile[:,0])
    y=np.interp(v,u,profile[:,1])
    ripple=np.sin(2.532*x+.39*v)+.59*np.cos(4.25*x+.67*v)
    # Use the same displacement around both sides of the overhanging rim.
    # Independent chop on the near/far arcs punches slits through the froth.
    rim=np.clip((v-3.)*.258,0.,1.)
    ripple+=rim*(np.sin(2.532*x+2.73)+.59*np.cos(4.25*x+4.69)-ripple)
    white=np.clip((y-.733)*6.6+.088*ripple,0.,1.)
    crest=np.minimum(v,7.)
    y*=.92+.118*np.sin(.82*x)+.035*ripple+.025*white*np.sin(11.11*x+.91*crest)
    z+=.208*np.sin(.7*x)+.098*ripple+.122*white*np.cos(8.9*x+crest)
    stripes=.5+.23*np.sin(x*9.44+v*.41)+.166*np.cos(x*4.51-v*.887)
    rgb=blend((6,29,56),(50,152,166),y*.797+.106*ripple+.214*stripes)
    rgb=blend(rgb,(198,235,240),white*(.771+.507*stripes))
    grid(g,x,y,z,rgb)
    return g


def sky():
    g=Mesh()
    x,y=np.meshgrid(np.linspace(-46.,46.,264),np.linspace(-10.,27.,158))
    z=17.+np.zeros_like(x)
    # The black underside advances across the low, rust-coloured horizon.
    cloud=np.zeros_like(x)
    for i in range(6):
        u=x*.25*1.97**i
        v=y*.69*1.73**i
        cloud+=np.sin(u+.631*np.sin(v)+2*i)*np.cos(v+.87*np.cos(u)+i)*.52**i
    sky=blend((234,142,80),(68,75,108),y*.184+.14*cloud)
    near=blend((8,14,28),(49,61,79),.27+.29*cloud+.097*np.sin(.43*x))
    color=blend(sky,near,.83*(y-2.31+.79*cloud-.048*x))
    grid(g,x,y,z,color)
    return g


def spray():
    rng=np.random.default_rng(224)
    g=Mesh()
    for i in range(217):
        t=rng.random()
        p=np.array([rng.uniform(-.54,.54),.145*sin(t*pi)+rng.uniform(-.072,.075),-.43*t])
        d=np.array([rng.uniform(-.048,.048),.047*cos(pi*t),-.056])
        g.tube("ink",p,p+d,rng.uniform(.003,.015),4,col=(191,225,228))
    return g


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    for name,make in zip(NAMES,(banks,wall,sky,spray),strict=True):
        art(out,name,make())


if __name__=="__main__":
    build(Path(sys.argv[1]))
