"""The Crane reply, partly tucked into Shizue's raised sleeve."""
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise,plane
from truce_sign import WHITE,SHADE,BLACK,GOLD

CRANE=(36,131,155)
INK=(172,58,35)


def slip():
    g=Mesh()
    # Facing west, her near (N) cuff is on the north side of the riverbed.
    def p(x,y,z=0.):return (.239+.029*x+.003*y+z,.815+.053*x+.112*y,-.070-.106*x+.036*y)
    def strip(a,b,c,d,v,t):
        plane(g,[p(a,c,t),p(a,d,t),p(b,d,t),p(b,c,t)],v)
    strip(0.,1.,0.,1.,SHADE,-.003)
    strip(0.,1.,0.,1.,WHITE,.0)
    strip(.031,.982,.927,.963,CRANE,.0006)
    strip(.031,.982,.883,.901,GOLD,.0006)
    for i in (0.,1.):
        plane(g,[p(i,0.),p(i,1.),p(i,1.,-.003),p(i,0.,-.003)],SHADE)
        plane(g,[p(0.,i),p(1.,i),p(1.,i,-.003),p(0.,i,-.003)],SHADE)
    strip(.698,.843,.611,.762,INK,.0007)
    strip(.736,.809,.632,.729,WHITE,.0011)
    strip(.756,.797,.652,.744,INK,.0016)
    for i,h in enumerate((.58,.67,.613,.71)):
        strip(.26+.084*i,.282+.084*i,.396,h,BLACK,.0006)
    return g


def files():return ["ford_reply.mdl","ford_reply.pm"]


def build(root):
    save(root,"ford_reply",precise(slip()))


if __name__=="__main__":build(PROJECT/"resource/native_environment")
