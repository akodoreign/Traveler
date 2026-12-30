"""Two removable leaves join the original serving stands during dinner."""
from math import pi,cos,sin
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT,smdl,pm,TEX,write
from human_fit import read
from payroll_props import precise
from lion_wood import lathe
from valley_dishes import broth

CEDAR=(183,127,78)
GOLD=(235,174,79)
LACQUER=(88,34,24)
TRIM=(193,119,83)

def connector(half):
    g=Mesh()
    # Sides against the stand ends stay open. Keep all four heights on
    # the same 1/128 m grid as field_low_stand.mdl, including its apron.
    for mat,x,z,y,h,c in (('ink',half-.0234375,.5234375,.4921875,.515625,GOLD),
                            ('wood',half-.03125,.53125,.515625,.5546875,TRIM),
                            ('ink',half-.0234375,.5234375,.5546875,.5703125,LACQUER),
                            ('wood',half,.5,.5703125,.578125,CEDAR)):
        g.box(mat,-x,x,y,h,-z,z,col=c,faces='nstb',s=.7)
    return g
def straw():
    g=Mesh()
    g.box('wood',-.298,.298,0.,.119,-.336,.336,col=(114,60,40),faces='nsewtb')
    g.box('ink',-.30,.30,.119,.127,-.34,.34,col=LACQUER,faces='nsewtb')
    g.box('mat',-.30,.30,.127,.159,-.34,.34,col=(224,210,166),faces='nsewtb')
    for side in (-1,1):
        x=.295*side
        g.box('ink',x-.009,x+.009,.128,.16,-.34,.34,col=(46,42,58),faces='nsewtb')
    return g
def pot():
    g=Mesh()
    dark=(54,45,49)
    metal=(89,77,64)
    wax=(186,101,35)
    lathe(g,[(0.,0.),(.139,.0),(.164,.027),(.188,.083),(.192,.134),(.184,.162),(.197,.164),(.197,.176),
             (.176,.176),(.176,.14),(.173,.132),(.129,.13),(0.,.13)],
          [dark,metal,dark,dark,metal,dark,metal,(131,117,89),dark,wax,(132,85,52),(117,74,43)],32)
    for side in (-1,1):
        g.box('ink',-.05,.05,.109,.137,.223*side-.009,.223*side+.009,col=metal,faces='nsewtb')
        for x in (-.041,.041):
            g.box('ink',x-.009,x+.009,.109,.137,.203*side-.024,.203*side+.024,col=dark,faces='nsewtb')
    rng=Random(72)
    for i in range(24):
        a=i*2.4
        y=.139+rng.random()*.008
        r=.156*((i+1)/24)**.5
        color=[(226,201,141),(190,105,28),(185,149,82),(92,135,54)][i%4]
        lathe(g,[(0,.128),(.014,.128),(.015,y-.003),(.012,y),(0.,y+.001)],[color],7,r*cos(a),r*sin(a))
    return g
def note():
    g=Mesh()
    paper=(252,235,199)
    for i,c in enumerate((paper,(236,211,178),paper)):
        z=-.113+i*.075
        g.box('silk',-.158,.158,0.,.0025,z,z+.075,col=c,faces='nsewtb')
    ink=(43,30,25)
    seal=(163,38,33)
    rng=Random(2104)
    for j,n in enumerate([9,11,8,7,4,5]):
        x=.117-j*.029
        for i in range(n):
            z=.089-i*.016
            for k in range(4):
                u=x+rng.uniform(-.006,.004)
                w=z+rng.uniform(-.005,.003)
                g.box('ink',u,u+(.0014 if k%2 else .0072),.0025,.0033,w,w+(.008 if k%2 else .0015),col=ink,faces='t')
    g.box('ink',-.114,-.074,.0025,.00375,-.078,-.038,col=seal,faces='t')
    for i in range(3):
        z=-.071+i*.011
        g.box('ink',-.106,-.085,.00375,.004,z,z+.002,col=paper,faces='t')
    return g
ART={'long':lambda:connector(.75),'small':lambda:connector(.5),'seat':straw,'bowl':broth,'pot':pot,'note':note}
def build(root):
    for k,fn in ART.items():
        name='inn_supper_'+k
        g=precise(fn())
        keys=list(g.parts)
        for key in keys:assert read('resource/native_environment/tex/'+TEX[key])
        blob,a,b=smdl(g,keys)
        write(root/(name+'.mdl'),blob)
        write(root/(name+'.pm'),pm(name,a,b,[(m,.78 if k in ('long','small')else .91,TEX[m])for m in keys]).encode())
if __name__=='__main__':build(PROJECT/'resource/native_environment')
