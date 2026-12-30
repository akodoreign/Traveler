"""Snow-capped rock outcrops visible behind the hermitage."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import save,PROJECT
from payroll_props import precise


def outcrop(side):
    g=Mesh()
    def ridge(x,z,r,h,seed):
        rings=[]
        for index,(v,y) in enumerate(((1.,-.03),(.95,.39),(.78,.5),(.8,.75),(.65,.95),(.661,.98),(.59,1.))):
            ring=[]
            for i in range(14):
                a=2*pi*i/14.
                radius=r*v*(1.+.13*cos(4*a+.29*seed)+.081*sin(3*a-.233*seed+index*.37))
                level=y+(0. if index in (0,6) else (.013 if index>3 else .061)*cos(6*a+.73*seed))
                ring.append((x+radius*cos(a),level*h,z+radius*sin(a)))
            rings.append(ring)
        for j,col in enumerate(((66,71,86),(98,92,97),(90,84,91),(121,110,106),(172,183,201),(212,224,246))):
            for k in range(14):
                c=tuple(int(x*(.92+.057*((k+j+seed)%3)))for x in col)
                g.quad('ink',[rings[j][k-1],rings[j+1][k-1],rings[j+1][k],rings[j][k]],col=c)
        for i in range(14):
            g.tris('ink',[(x,h,z),rings[-1][i],rings[-1][i-1]],[[0,1,2]],[(0.,0.),(1.,0.),(0.,1.)],(231,240,255))
    ridge(0.,0.,.842,1.,side)
    ridge(side*.671,.232,.383,.679,side+8)
    ridge(-side*.519,.477,.382,.391,side+7)
    return g


def files():return ['ambush_'+stem+'.'+ext for stem in ('east','west')for ext in ('mdl','pm')]


def build(root):
    for s,k in ((1,'east'),(-1,'west')):
        save(root,'ambush_'+k,precise(outcrop(s)))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
