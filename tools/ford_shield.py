"""Standing tate boards and their rear braces."""
from math import pi,sin,cos
from borders.mesh import Mesh
from payroll_props import box,precise
from court_frames import save,PROJECT
from sleet_tube import GOLD,TIMBER,BLACK,RED


def tate():
    g=Mesh()
    for j in (-1,0,1):
        for i in (-1,0,1):
            box(g,0.,.49,.773*j+.238*i,.041,.98,.236,(131,69+8*i,43))
        for y in (.058,.264,.744,.925):
            box(g,0.,y,.773*j,.064,.043,.737,BLACK)
            for z in (-.293,.293):
                g.tube("ink",(-.036,y,.773*j+z),(.035,y,.773*j+z),.012,8,GOLD)
        g.tube("ink",(.031,.687,.773*j),(.325,.0111,.773*j),.028,6,TIMBER)
        g.tube("ink",(-.021,.494,.773*j),(-.027,.494,.773*j),.185,30,GOLD)
        g.tube("ink",(-.027,.494,.773*j),(-.031,.494,.773*j),.165,30,BLACK)
        for i in range(10):
            a=pi*i/5.
            g.tube("ink",(-.031,.494+.052*cos(a),.773*j+.052*sin(a)),
                   (-.031,.494+.139*cos(a),.773*j+.139*sin(a)),.017,6,GOLD)
        g.tube("ink",(-.031,.494,.773*j),(-.037,.494,.773*j),.056,12,RED)
    return g


def files():return ["ford_shield.mdl","ford_shield.pm"]


def build(root):
    save(root,"ford_shield",precise(tate()))


if __name__=="__main__":build(PROJECT/'resource/native_environment')
