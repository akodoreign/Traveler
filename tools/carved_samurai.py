"""The armor is carved out of the same white scar that already carries the face."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT,save
from fallen_maps_props import line
from payroll_props import box,precise

HEART=(164,92,50)
OAK=(191,123,65)
ASH=(222,174,105)
GRAIN=(141,75,46)
BARK=(104,56,35)
GLINT=(242,193,110)
CUT=(63,32,27)
DARK=(85,39,26)
WET=(154,46,24)
DRY=(109,57,35)

GLYPHS={
"A":"0E11111F111111","B":"1E11111E11111E","D":"1E11111111111E","E":"1F10101E10101F",
"H":"1111111F111111","I":"0E04040404040E","L":"1010101010101F","N":"11191915131311",
"O":"0E11111111110E","R":"1E11111E141211","S":"0F10100E01011E","T":"1F040404040404",
"U":"1111111111110E","Y":"11110A04040404",".":"00000000000606"," ":"00000000000000"}

def carve(g,x,y,z,text,pitch=.009):
    for i,ch in enumerate(text):
        for iy,bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for j in range(5):
                if bits & (16>>j):
                    xx=x-(i*6+j-3*len(text)+.5)*pitch
                    yy=y+pitch*(3-iy)
                    box(g,xx,yy,z,pitch*1.02,pitch*1.02,.003,CUT)

def ring(g,x,y,z,rows,n=12):
    for i,(rx,h,rz,col)in enumerate(rows[:-1]):
        for a in range(n):
            pts=[]
            for j,r in [(a,i),(a,i+1),(a+1,i+1),(a+1,i)]:
                u,v,w,_=rows[r]
                t=2.*pi*j/n
                pts.append((x+u*cos(t),y+v,z+w*sin(t)))
            g.quad("ink",pts,col=col if a%4 else tuple(int(v*.902)for v in col))

def effigy(sap):
    g=Mesh()
    # The tree rises at z5.24. Behind the apron, a broad solid root meets the cut.
    ring(g,0.,0.,.0,[(.02,.01,.02,BARK),(.44,.08,.32,GRAIN),(.48,.29,.38,OAK),
         (.36,.47,.33,HEART),(.26,.64,.29,ASH),(.314,.81,.324,OAK),
         (.384,1.19,.294,ASH),(.21,1.34,.165,GRAIN),(.186,1.57,.122,BARK),(.02,1.61,.02,BARK)],16)
    for sign in (-1,1):
        def p(x,y,z):return sign*x,y,z
        ring(g,sign*.245,.0,.26,[(.03,.144,.033,BARK),(.171,.17,.21,GRAIN),(.203,.287,.258,OAK),
             (.194,.41,.229,HEART),(.155,.51,.207,ASH),(.09,.552,.062,GRAIN),(.01,.572,.001,GRAIN)],10)
        line(g,p(.082,.502,.421),p(.389,.447,.356),.019,HEART)
        line(g,p(.065,.439,.466),p(.421,.376,.378),.017,GRAIN)
        line(g,p(.113,.357,.485),p(.399,.307,.443),.012,ASH)
        line(g,p(.321,1.169,.097),p(.466,.857,.253),.113,GRAIN)
        line(g,p(.465,.841,.242),p(.173,.685,.429),.082,OAK)
        for i in range(4):
            a=.35+.032*i;y=1.185-.068*i
            line(g,p(a-.096,y,.268),p(a+.112,y-.034,.208),.041,(ASH,OAK,HEART,OAK)[i])
            line(g,p(a-.099,y+.018,.297),p(a+.092,y-.009,.243),.009,GLINT)
        for j in range(3):
            line(g,p(.184+j*.068,.682+.033*j,.361-.035*j),
                 p(.186+j*.068,.783+.035*j,.495-.041*j),.019,HEART)
        for i in range(4):
            line(g,p(.128,.701-.021*i,.475),p(.219,.695-.022*i,.437),.013,ASH)
        line(g,p(.22,1.261,.212),p(.014,1.037,.329),.047,GLINT)
        line(g,p(.217,1.285,.192),p(.019,1.111,.327),.018,DARK)
        for i in range(5):
            y=.818+.052*i
            line(g,p(.001,y,.339),p(.260,y+.025,.224),.027,(GRAIN,OAK)[i%2])
            line(g,p(.017,y+.017,.364),p(.216,y+.036,.26),.006,GLINT)
        for i in range(4):
            x=.054+i*.044
            line(g,p(x,.804,.359-.4*x),p(x+.019,1.048,.361-.43*x),.008,HEART)
    box(g,0.,.744,.291,.556,.106,.141,HEART)
    box(g,0.,.763,.346,.405,.031,.081,ASH)
    # A carved wooden hilt emerges from the narrow split in the trunk.
    line(g,(-.17,.606,.378),(.144,.68,.439),.019,CUT)
    line(g,(.07,.668,.381),(-.135,.639,.617),.024,HEART)
    line(g,(-.024,.58,.482),(-.023,.73,.482),.016,GRAIN)
    for j in range(5):
        x=-.051-.019*j
        line(g,(x,.626,.517+.021*j),(x-.004,.667,.51+.021*j),.007,GLINT)
    for j in range(3):
        x=-.049+.056*j
        line(g,(x,.634,.412),(x+.003,.49-.022*j,.436),.011,sap)
    box(g,0.,.246,.573,1.112,.257,.072,BARK)
    box(g,0.,.244,.613,1.051,.216,.016,ASH)
    carve(g,0.,.293,.623,"HERE IS YOUR")
    carve(g,0.,.199,.623,"BUSHIDO. HONESTLY.")
    return g

def build(root):
    for label,sap in (("cut",WET),("dried",DRY)):
        save(root,"shinomen_"+label,precise(effigy(sap)))

if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
