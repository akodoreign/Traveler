"""Make Kiyo's lacquer hairpin and its pearl and gold plum blossom."""
from math import sin, cos, pi
from pathlib import Path
import numpy as np
import cave_mouths as mesh


def build():
    points, normals, colors, faces = [], [], [], []

    def bead(center, radii, color, angle=0., count=16):
        start = len(points)
        cx, cy, cz = center
        sx, sy, sz = radii
        c, s = cos(angle), sin(angle)
        for i in range(count):
            u = 2*pi*i/count
            for j in range(11):
                v = pi*(j/10-.5)
                x, y, z = cos(v)*cos(u), sin(v), cos(v)*sin(u)
                points.append((cx+c*sx*x-s*sz*z, cy+sy*y, cz+s*sx*x+c*sz*z))
                n = np.array([c*x/sx-s*z/sz,y/sy,s*x/sx+c*z/sz])
                normals.append(n/np.linalg.norm(n))
                colors.append((*color,1.))
                if j:
                    a, b = start+i*11+j, start+((i+1)%count)*11+j
                    faces.extend((a-1,a,b-1,b-1,a,b))

    gold, red = (.98,.56,.09), (.65,.03,.04)
    for sign in (-1,1):
        bead((-.03,.015,.013*sign),(.16,.009,.009),(.11,.015,.015),-.035*sign)
        bead((.065,.016,.01*sign),(.043,.011,.011),gold)
    for i in range(5):
        u = 2*pi*i/5
        a = (.118+.031*cos(u),.023,.031*sin(u))
        bead(a,(.031,.013,.024),gold,u)
        bead((a[0],.032,a[2]),(.028,.012,.021),red,u)
    bead((.118,.045,0.),(.033,.012,.033),gold)
    bead((.118,.063,0.),(.026,.026,.026),(.98,.972,.91),count=24)
    name="kiyo_pearl_pin"
    bounds=mesh.write_mdl(name,np.array(points),np.array(normals),
                          np.zeros((len(points),2)),np.array(colors),[faces])
    mesh.write_pm(name,name,bounds,[(name,"cm_white.png",0xffffff,.32,0,False)])
    return {name+suffix:mesh.MADE[name+suffix] for suffix in (".pm",".mdl")}


if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]/"_tools/rpgcobo-tool/project/resource/native_environment"
    for f,data in build().items():
        (root/f).write_bytes(data)
