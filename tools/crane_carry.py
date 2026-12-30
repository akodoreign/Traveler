"""Small portable court, paper lanterns and a retiring scroll for the forest."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,plane,precise
from fallen_maps_props import line
from ram_art import ring

BLUE=(44,80,112)
TEAL=(48,120,142)
GILT=(239,189,89)
MIST=(192,220,224)
IVORY=(251,237,205)
EBONY=(29,24,33)
RED=(154,48,32)
RIM=(165,112,65)
ASH=(79,47,41)
WHITE=(255,230,144)
ORANGE=(252,157,69)

def litter():
    g=Mesh()
    # Two lacquered carrying poles, their ferrules, low stands and footboard.
    for side in (-1,1):
        z=.343*side
        box(g,0.,.236,z,2.266,.079,.068,EBONY)
        for sign in (-1,1):
            x=.517*sign
            box(g,x,.103,z,.092,.206,.088,EBONY)
            box(g,x,.057,z,.115,.026,.121,RIM)
            box(g,x,.201,z,.101,.018,.099,GILT)
            for edge in (.844,1.094,1.121):
                box(g,sign*edge,.236,z,.022,.087,.077,GILT if edge!=1.094 else RED)
        box(g,.516*side,.158,0.,.103,.085,.812,EBONY)
    box(g,0.,.306,.0,1.386,.092,1.018,EBONY)
    box(g,0.,.297,.0,1.397,.023,1.024,RIM)
    box(g,0.,.357,.0,1.354,.047,1.018,BLUE)
    box(g,0.,.388,.0,1.206,.049,.903,MIST)
    for sign in (-1,1):
        for side in (-1,1):
            x,z=.632*sign,.439*side
            box(g,x,1.019,z,.047,1.281,.047,EBONY)
            for y in (.434,.598,.702,1.532,1.617):
                box(g,x,y,z,.062,.031,.064,GILT)
            if side<0:
                for dx in (-.023,.0,.021):
                    line(g,(x+dx,1.572,z-.033),(x+dx,1.377,z-.046),.008,RED)
        # Silk blinds. Narrow flutes catch the light along each fold.
        for j in range(10):
            t=j/10
            x=.638*sign
            z=.45-.091*j
            line(g,(x,1.589,z),(x,1.599-.723*(1.-t)**2,z),.051,BLUE if j%2 else TEAL)
            line(g,(x,1.602-.723*(1.-t)**2,z),(x,1.572-.723*(1.-t)**2,z),.052,GILT)
        box(g,.632*sign,.636,.0,.071,.076,.972,EBONY)
        box(g,.632*sign,.671,.0,.081,.021,.977,RIM)
        for z in (-.309,-.152,0.,.152,.309):
            box(g,.632*sign,.499,z,.037,.252,.037,RED)
        box(g,.449*sign,1.639,0.,.072,.073,1.249,EBONY)
    box(g,0.,1.021,.464,1.182,1.192,.034,BLUE)
    for x in range(-8,9):
        box(g,.067*x,1.038,.441,.015,1.182,.016,TEAL)
    # Curved brocade canopy with ivory lower piping, gold ridge and hangings.
    for i in range(22):
        x=(i-10.5)/22
        y=1.671+.112*cos(x*pi)
        box(g,x*1.546,y,.0,.072,.051,1.21,BLUE if i%2 else TEAL)
        for side in (-1,1):
            box(g,x*1.546,y-.047,.602*side,.071,.073,.028,MIST)
            box(g,x*1.546,y-.084,.602*side,.071,.012,.031,GILT)
    box(g,.0,1.817,.0,.047,.033,1.246,GILT)
    return g

def bowl():
    g=Mesh()
    for i in range(3):
        a=i*2*pi/3
        x,z=cos(a),sin(a)
        line(g,(.172*x,0.,.172*z),(.106*x,.382,.106*z),.023,ASH)
        line(g,(.106*x,.377,.106*z),(.183*x,.562,.183*z),.014,RIM)
    for y,r in ((.082,.155),(.345,.119),(.529,.184),(.565,.193)):
        ring(g,(0,y,0),1,r,.013,RIM,18)
    for i in range(18):
        def at(j,t):
            a=j*2*pi/18
            return ((.116+.068*t)*cos(a),.361+.194*t,(.116+.068*t)*sin(a))
        plane(g,[at(i,0.),at(i+1,0.),at(i+1,1.),at(i,1.)],ASH if i%2 else EBONY)
    for j in range(-3,4):
        line(g,(-.11,.516,j*.033),(.11,.519,j*.033),.019,RED if j%2 else ORANGE)
    return g

def paper():
    g=Mesh()
    # Move the paper into the coals from its bottom edge.
    for i in range(9):
        def point(x,j):
            return (x,.038*j,.032*sin(j*.571))
        plane(g,[point(-.086,i),point(.086,i),point(.086,i+1),point(-.086,i+1)],
              ASH if not i else RIM if i==1 else IVORY)
    line(g,(-.105,.342,-.03),(.105,.342,-.03),.019,IVORY)
    for s in (-1,1):line(g,(.104*s,.342,-.03),(.119*s,.342,-.03),.012,ASH)
    return g

def lantern():
    g=Mesh()
    for sign in (-1,1):
        line(g,(sign*.074,-.164,0.),(.0,.0,.0),.006,RIM)
    for i in range(15):
        def at(j,t):
            a=j*2*pi/15
            r=.074+.041*sin(t*pi)
            return (r*cos(a),-.161-.247*t,r*sin(a))
        for step in range(4):
            plane(g,[at(i,step/4),at(i+1,step/4),at(i+1,(step+1)/4),at(i,(step+1)/4)],
                  WHITE if step in (1,2)else ORANGE)
    for j in range(11):
        t=j*.1
        ring(g,(.0,-.161-.247*t,.0),1,.074+.041*sin(t*pi),.003 if j not in(0,10)else.012,
             RIM if 0<j<10 else RED,15)
    line(g,(0.,-.431,0.),(.0,-.509,.0),.009,RED)
    return g

FORMS={"norimono":litter,"hibachi":bowl,"sheet":paper,"march":lantern}
def build(root):
    for name,fn in FORMS.items():save(root,"court_jade_"+name,precise(fn()))

if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
