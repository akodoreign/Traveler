"""The lake inn's charge book, Tomi's cedar tub and the sheets she washed."""
from math import cos, sin, pi

from borders.mesh import Mesh
from court_frames import PROJECT, save, BRONZE, GOLD, CHESTNUT, RED
from stacks_props import INK, IVORY, CEDAR, INDIGO, JADE, line, box, BLACK, WALNUT

CLOTH = (251, 247, 223)
WATER = (80, 163, 172)

# Lettering and paper share a flat, non-overlapping mesh. Transparent layers
# or strokes laid over the paper flicker in the close inspection camera.
LETTERS = {
    "A": [14,17,17,31,17,17,17], "D": [30,17,17,17,17,17,30],
    "E": [31,16,16,30,16,16,31], "G": [14,17,16,23,17,17,14],
    "H": [17,17,17,31,17,17,17], "I": [31,4,4,4,4,4,31],
    "K": [17,18,20,24,20,18,17], "L": [16,16,16,16,16,16,31],
    "M": [17,27,21,21,17,17,17], "O": [14,17,17,17,17,17,14],
    "P": [30,17,17,30,16,16,16], "R": [30,17,17,30,20,18,17],
    "S": [15,16,16,14,1,1,30], "T": [31,4,4,4,4,4,4],
    "X": [17,17,10,4,10,17,17],
}


def paper(g,left):
    width,height=51,64
    rows=[[IVORY]*width for _ in range(height)]
    def title(word,j,color=INK):
        start=(width-6*len(word)+1)//2
        for k,c in enumerate(word):
            if c==" ":continue
            for y,bits in enumerate(LETTERS[c]):
                for x in range(5):
                    if bits & (16>>x):rows[j+y][start+k*6+x]=color

    for i in range(2,width-2):
        for j in (3,15,60):rows[j][i]=BRONZE
    if left:
        title("HISAE",6,INDIGO)
        title("SAKE",21)
        title("DOG  OX",38)
        for j in range(50,57):
            for i in [14,21,28,35]:rows[j][i]=INK
        for i in range(11,39):rows[55-(i-11)//6][i]=INK
    else:
        title("PILGRIM",6,INDIGO)
        title("PAID",21,RED)
        for i in range(11,40):
            for j in (18,30):rows[j][i]=RED
        for j in range(19,30):
            for i in (11,39):rows[j][i]=RED
        title("TEA",38)
        title("MAID",49)
    def corner(i,j):
        x=(width-i if left else i)*.294/width
        return (x,-.009 if left else .002,.186-j*.372/height)
    for j,row in enumerate(rows):
        i=0
        while i<width:
            a=i
            while i<width and row[i]==row[a]:i+=1
            g.quad("ink",[corner(a,j),corner(i,j),corner(i,j+1),corner(a,j+1)],col=row[a])


def ledger(left):
    g=Mesh()
    paper(g,left)
    if left:
        g.box("ink",0.,.294,-.009,.017,-.186,.186,col=INDIGO,faces="nsewt")
        for z in (-.17,.17):
            box(g,.02,.281,.017,.022,z-.003,z+.003,GOLD)
        box(g,.052,.251,.017,.025,-.047,.047,IVORY)
        for i in range(7):
            x=.075+i*.024
            box(g,x,x+.009,.025,.031,-.023,.021*(1+i%2),INK)
        for z in (-.126,-.08,-.021,.02,.08,.126):
            line(g,(.024,.022,z),(-.003,.022,z),.0027,GOLD)
    else:
        g.box("ink",0.,.294,-.031,-.024,-.186,.186,col=INDIGO,faces="nsewb")
        g.box("ink",0.,.294,-.024,.002,-.186,.186,col=IVORY,faces="nsew")
        for y in (-.015,-.008):
            box(g,.019,.285,y,y+.001,-.187,-.186,BRONZE)
        box(g,.219,.249,-.012,-.01,-.222,-.185,RED)
    return g


def table():
    g = Mesh()
    box(g,-.671,.671,.364,.457,-.405,.405,BLACK)
    box(g,-.65,.65,.457,.462,-.386,.386,CEDAR)
    for z in (-.41,.407):
        box(g,-.67,.67,.413,.424,z,z+.005,GOLD)
    for x in (-.526,.526):
        box(g,x-.062,x+.062,.066,.376,-.267,.267,WALNUT)
        box(g,x-.105,x+.105,0.,.066,-.323,.323,BLACK)
    box(g,.39,.583,.46,.493,-.077,.239,BLACK)
    box(g,.413,.56,.493,.495,-.062,.182,INK)
    line(g,(.426,.502,-.218),(.552,.502,.213),.011,GOLD)
    line(g,(.426,.502,-.218),(.411,.501,-.269),.008,INK)
    return g


def ring(g, x, y, z, rad, hue, width):
    for j in range(24):
        def at(i):
            return (x+rad*cos(pi*i/12.), y, z+rad*sin(pi*i/12.))
        line(g, at(j), at(j+1), width, hue)


def basin():
    g = Mesh()
    g.tube("ink",(0.,.108,0.),(0.,.627,0.),.39,24,col=CHESTNUT)
    g.tube("ink",(0.,.624,0.),(0.,.638,0.),.383,24,col=WATER)
    for j in range(24):
        def at(i,r,y):
            return (r*cos(pi*i/12.),y,r*sin(pi*i/12.))
        a,b=j+.02,j+.98
        w=(CEDAR,CHESTNUT,(163,93,49))[j%3]
        g.quad("ink",[at(a,.384,.015),at(a,.441,.73),at(b,.441,.73),at(b,.384,.015)],col=w)
        g.quad("ink",[at(b,.441,.73),at(a,.441,.73),at(a,.398,.73),at(b,.398,.73)],col=BRONZE)
        g.quad("ink",[at(b,.378,.621),at(b,.398,.73),at(a,.398,.73),at(a,.378,.621)],col=WALNUT)
    for y,r in ((.102,.397),(.548,.431),(.627,.439)):
        ring(g,0.,y,0.,r,BLACK,.017)
    ring(g,.05,.652,-.06,.16,(167,222,210),.004)
    ring(g,.05,.652,-.06,.20,(130,202,192),.003)
    # A clean folded stack, away from the water.
    for j in range(4):
        x = -1.05+j%2*.016
        y=.02+.1*j
        box(g,x-.31,x+.31,y,y+.09,-.18,.22,CLOTH)
        line(g,(x-.25,y+.071,-.182),(x+.23,y+.07,-.182),.006,(189,182,159))
    for x in (-1.46, .74):
        line(g,(x,0.,.81),(x,1.68,.81),.038,CEDAR)
        line(g,(x-.18,.045,.81),(x+.18,.045,.81),.061,WALNUT)
    line(g,(-1.65,1.53,.81),(.89,1.53,.81),.033,BRONZE)
    for i in range(22):
        def sheet(j,h):
            return (-1.32+.047*j,h,.75+.021*sin(j*1.18))
        for ends in ((i,i+1),(i+1,i)):
            a,b=ends
            g.quad("silk",[sheet(a,.59),sheet(a,1.577),sheet(b,1.577),sheet(b,.59)],col=CLOTH)
    return g


def wet():
    g=Mesh()
    for j in range(18):
        def at(i, sign):
            return (.021*cos(i*.48)+sign*.211, -.026*i, .014*sin(i*.84)+.015*sign)
        for ends in ((-1,1),(1,-1)):
            a,b=ends
            g.quad("silk",[at(j,a),at(j+1,a),at(j+1,b),at(j,b)],col=CLOTH)
    return g


def art():
    root=PROJECT/"resource/native_environment"
    for name, model in (("desk",table()),("tab",ledger(False)),("cover",ledger(True)),
                        ("tub",basin()),("linen",wet())):
        if name in ("tab","cover"):
            # SMDL snaps the mesh to 1/128 m. Preserve the small brush
            # strokes in this close-up, then scale back on the field.
            for part in model.parts.values():
                for pos in part[0]:
                    pos *= 8
        save(root,"witness_"+name,model)


if __name__ == "__main__":
    art()
