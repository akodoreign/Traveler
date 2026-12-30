"""Molten beads shed by the two Shinomen dryads."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT,save
from fallen_maps_props import line
from payroll_props import precise

def lava():
    mesh=Mesh()
    n=9
    def ring(i,j):
        height,width=[(-.026,.001),(-.018,.023),(-.002,.029),(.018,.021),(.063,.001)][i]
        a=j*2.*pi/n
        return (cos(a)*width,height,sin(a)*width)
    for i in range(4):
        for j in range(n):
            c=[(150,28,8),(253,91,18),(255,197,51),(255,227,114)][i]
            points=[ring(i,j),ring(i+1,j),ring(i+1,j+1),ring(i,j+1)]
            mesh.quad("ink",points,col=c)
            mesh.quad("ink",points[::-1],col=c)
    return mesh

def spark():
    mesh=Mesh()
    line(mesh,(0.,-.012,0.),(0.,.014,0.),.008,(255,138,26))
    line(mesh,(0.,.009,0.),(0.,.017,0.),.007,(255,238,152))
    return mesh

def build(root):
    for n,fn in [("bead",lava),("spark",spark)]:
        save(root,"dryad_"+n,precise(fn()))

if __name__=="__main__":build(PROJECT/"resource/native_environment")
