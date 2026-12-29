"""M362 mask shrine, M385 votive lanterns and M387 maple shrine.

Run python -B tools/field_votives.py --apply after field_eight_roads.py.
Each piece stays on the existing solid block. The furnace landing drops
away into the fissure, so the three stone plinths follow its edge.
"""
import argparse
import json
from math import cos, pi, sin

from field_deep_shrine import slab, GOLD, BRONZE, DARK, MOSS, SLATE, GRAY
from field_furniture import ENV, Mesh, bar, box, PALE, BLACK, RED, LACQUER
from field_hearth import profile
from field_surface import fine_furniture

LEGACY="scorp2_v_iuchi_deep_stone_shrine"
MASK="field_district_mask"
MAPLE="field_maple_hokora"
ASH="field_tamori_lantern"
SITES={
    "M362":[((63.25,2.02,15.75),MASK,(63.,2.,15.5))],
    "M385":[((22.75,1.49,13.75),ASH,(22.5,1.5,13.5)),
            ((24.63,1.49,14.41),ASH+"_heart",(24.752,1.5,14.30)),
            ((27.35,1.49,13.06),ASH,(27.5,1.5,13.025))],
    "M387":[((59.25,2.02,12.75),MAPLE,(59.,2.,12.5))],
}
COPPER=(185,102,58)
JADE=(48,117,105)
TILE=(38,68,70)
CINNABAR=(210,47,28)


def lathe(m,x,z,y,rings,n=14):
    profile(m,"ink",x,z,[(y+h,0.,0.,r,r,tone) for h,r,tone in rings],n)


def offering(m,x,y,z,jade):
    # A footed porcelain cup of rice or an incense pot and three burning joss sticks.
    c=JADE if jade else COPPER
    lathe(m,x,z,y,[(-.002,.061,BRONZE),(.023,.066,GOLD),(.043,.059,c),
                   (.080,.105,c),(.123,.119,c),(.132,.12,GOLD),(.141,.103,GOLD),
                   (.127,.096,BLACK),(.116,.09,GRAY)])
    if jade:
        lathe(m,x,z,y,[(.115,.093,PALE),(.142,.087,PALE),(.188,.028,(250,230,200))],10)
    else:
        for i in (-1,0,1):
            p=(x+i*.046,y+.328+.039*i,z-.011*i)
            bar(m,(x+i*.024,y+.109,z),p,.006,RED,5)
            bar(m,p,(p[0]+i*.001,p[1]+.018,p[2]),.008,(250,164,54),6)


def pedestal(m,base,col):
    slab(m,0,-.032,0,base,.16,1.034,.022,SLATE)
    slab(m,0,.12,0,base-.074,.075,.953,.016,MOSS)
    slab(m,0,.191,0,base-.20,.181,.859,.024,col)
    slab(m,0,.359,0,base-.126,.078,.947,.015,GRAY)


def votive(heart):
    m=Mesh()
    pedestal(m,1.442,DARK)
    z=.115
    h=.203 if heart else 0.
    # The octagonal foot supports a ringed pedestal and a pierced light chamber.
    # A second, taller lantern marks the center of the group.
    lathe(m,0,z,.435,[(0,.388,DARK),(.048,.376,SLATE),(.134,.24,SLATE),
                      (.171,.24,BRONZE),(.191,.176,GOLD),(.346+h,.168,SLATE),
                      (.372+h,.224,BRONZE),(.429+h,.344,DARK),(.485+h,.378,SLATE),
                      (.546+h,.378,GRAY),(.561+h,.331,DARK)],8)
    y=.995+h
    warm=(255,186,88) if heart else (240,151,71)
    lathe(m,0,z,y,[(0,.249,BRONZE),(.072,.245,(181,71,33)),(.244,.245,warm),
                   (.386,.245,(214,99,40)),(.442,.246,BRONZE)],8)
    for i in range(8):
        a=2*pi*i/8
        x,d=.283*cos(a),z+.283*sin(a)
        bar(m,(x,y-.008,d),(x,y+.45,d),.031,BLACK)
        bar(m,(x,y+.084,d),(x,y+.114,d),.034,BRONZE)
        if i%2:
            continue
        def pos(u,v):
            return x-u*sin(a),y+v,d+u*cos(a)
        for j in (-1,1):
            for k in (-1,1):
                bar(m,pos(j*.159,.227),pos(0,.227+.16*k),.018,BRONZE,5)
    for d in (.071,.366):
        lathe(m,0,z,y,[(d,.302,DARK),(d+.023,.302,BRONZE)],8)
    # Tiled stone cap with rounded finial and eight down-curving ribs.
    y+=.425
    cap=[(0,.328,DARK),(.063,.351,SLATE),(.079,.476,DARK),(.107,.482,SLATE),
         (.147,.472,GRAY),(.179,.361,SLATE),(.254,.234,SLATE),(.342,.132,GRAY)]
    lathe(m,0,z,y,cap,8)
    for i in range(8):
        a=2*pi*i/8
        points=[(r*cos(a),y+u,z+r*sin(a)) for u,r,_ in cap[4:]]
        for p,q in zip(points,points[1:]):
            bar(m,p,q,.017,MOSS,6)
    lathe(m,0,z,y,[(.329,.125,DARK),(.37,.129,BRONZE),(.39,.081,GOLD),
                   (.462,.113,COPPER),(.499,.1,BRONZE),(.586,.023,GOLD)],12)
    for s in (-1,1):
        offering(m,.403*s,.437,-.262,s>0)
    return m


def crest(m,maple):
    def disk(z,r,c):
        bar(m,(0,1.115,z),(0,1.115,z-.033),r,c,28)
    disk(.121,.364,BLACK)
    disk(.093,.35,GOLD)
    disk(.064,.313,TILE if maple else (53,26,38))
    if maple:
        # Five folded maple lobes worked in hammered copper.
        origin=(0,.994,-.022)
        for i in range(-2,3):
            a=i*.777
            def leaf(k,v,d):
                return k*sin(a)+v*cos(a),.994+k*cos(a)-v*sin(a),d
            span=.38-abs(i)*.065
            for s,c in ((-1,COPPER),(1,GOLD)):
                points=[origin,leaf(span*.43,s*.067,.021),
                        leaf(span*.80,s*.041,.027),leaf(span,0.,.029)]
                m.quad("ink",points[::-s],col=c)
            bar(m,origin,leaf(span,0.,.029),.008,PALE,5)
        bar(m,origin,(.042,.873,.041),.013,GOLD,7)
    else:
        # Lacquered votive mask. The cheekbones, arched brows and nose
        # stand proud of the black disk, with gilt lines framing the eyes.
        profile(m,"ink",0.,0.,[
            (.903,0.,-.016,.078,.059,LACQUER),(.952,0.,-.004,.157,.084,RED),
            (1.068,0.,0.,.216,.118,CINNABAR),(1.21,0.,.012,.219,.115,RED),
            (1.286,0.,.014,.169,.092,CINNABAR),(1.317,0.,.029,.093,.064,RED)],20)
        profile(m,"ink",0.,-.1,[(1.027,0.,0.,.049,.045,LACQUER),
            (1.062,0.,-.027,.038,.064,CINNABAR),(1.162,0.,.006,.021,.02,GOLD)],10)
        for s in (-1,1):
            bar(m,(s*.058,1.118,-.102),(s*.161,1.154,-.065),.037,BLACK)
            bar(m,(s*.055,1.108,-.13),(s*.17,1.15,-.091),.011,PALE)
            bar(m,(s*.051,1.154,-.11),(s*.191,1.217,-.052),.019,GOLD)
            bar(m,(s*.143,1.040,-.086),(s*.10,1.00,-.089),.012,GOLD)
            bar(m,(0,.98,-.099),(s*.088,.992,-.087),.013,BLACK,7)
            bar(m,(s*.164,1.221,-.001),(s*.236,1.354,.009),.044,BRONZE)
            bar(m,(s*.229,1.34,.008),(s*.216,1.406,.03),.028,GOLD)


def roof(m,tint):
    # A gabled canopy with a concave pitch, rolled copper eaves and scalloped tiles.
    def arc(u,v):
        return (.835*u,1.986-.379*abs(v)+.123*v*v+.076*u**4*v*v,.585*v)
    for side in (-1,1):
        for j in range(5):
            p=j*side/5
            q=(j+1)*side/5
            for i in range(-7,7):
                a,b=i/7,(i+1)/7
                pts=[arc(a,p),arc(a,q),arc(b,q),arc(b,p)][::side]
                m.quad("ink",pts,col=tint)
                m.quad("ink",[(x,y-.042,z) for x,y,z in pts[::-1]],col=LACQUER)
                if i%2==0:
                    bar(m,arc(a,p),arc(a,q),.021,TILE,6)
                if j==4:
                    bar(m,arc(a,q),arc(b,q),.038,BRONZE,8)
                    c=arc(a,q)
                    bar(m,c,(c[0],c[1],c[2]+side*.043),.026,GOLD,8)
            for s in (-1,1):
                bar(m,arc(s,p),arc(s,q),.036,BLACK,8)
    bar(m,(-.897,1.99,0.),(.897,1.99,0.),.066,TILE,14)
    for s in (-1,1):
        bar(m,(s*.782,1.99,0.),(s*.9,1.99,0.),.074,BRONZE,14)
        bar(m,(s*.895,1.99,0.),(s*.906,1.99,0.),.051,GOLD,14)


def shrine(maple):
    m=Mesh()
    pedestal(m,1.708,SLATE)
    tint=COPPER if maple else RED
    for s in (-1,1):
        x=.551*s
        slab(m,x,.417,.072,.26,.18,.404,.024,DARK)
        bar(m,(x,.585,.072),(x,1.812,.072),.088,tint,12)
        for y in (.583,1.378,1.561):
            bar(m,(x,y,.072),(x,y+.07,.072),.109,BLACK,12)
            bar(m,(x,y+.028,.072),(x,y+.053,.072),.112,GOLD,12)
        bar(m,(x,1.491,.072),(x,1.751,-.328),.046,LACQUER)
        bar(m,(x,1.491,.072),(x,1.751,.328),.046,LACQUER)
        box(m,x,1.72,0,.127,.086,.686,LACQUER)
        box(m,x,1.797,0,.136,.074,.337,BLACK)
        bar(m,(x,1.638,.018),(x,1.638,-.145),.034,BRONZE)
        # Paired cast bells descend from short cords.
        bar(m,(x,1.758,-.326),(x,1.443,-.326),.012,GOLD,6)
        lathe(m,x,-.326,1.297,[(0,.091,DARK),(.028,.093,GOLD),(.045,.072,BRONZE),
            (.133,.055,GOLD),(.158,.021,BRONZE)])
        bar(m,(x,1.307,-.326),(x,1.255,-.326),.019,BLACK)
    for i in range(-5,6):
        box(m,.082*i,.562,.161,.041,1.036,.092,LACQUER)
    for y in (.543,1.55):
        box(m,0,y,.148,1.454,.106,.214,BLACK)
        box(m,0,y+.021,.148,1.459,.027,.218,BRONZE)
    crest(m,maple)
    roof(m,(80,84,89) if maple else (42,89,87))
    for s in (-1,1):
        for i in range(16):
            def pt(t):
                return .55*s*t,1.49+.149*t*t,-.122
            bar(m,pt(i/16),pt((i+1)/16),.022,BRONZE if i%2 else GOLD,7)
        for j in range(3):
            box(m,s*(.361+.014*(j%2)),1.482-j*.056,-.129-.01*j,.056,.075,.016,PALE)
    for i in range(-1,2):
        offering(m,i*.313,.438,-.24,i!=0)
    return m


def files(raw):
    db=json.loads(raw)
    models={MASK:shrine(False),MAPLE:shrine(True),ASH:votive(False),ASH+"_heart":votive(True)}
    for mid,changes in SITES.items():
        rows=db[mid]["placements"]
        for before,name,after in changes:
            old=[LEGACY,*before,.7,0.]
            fresh=[name,*after,1.,0.]
            if old in rows:
                rows[rows.index(old)]=fresh
            if rows.count(fresh)!=1:
                raise ValueError(f"Check votive at {mid} {before}")
        if any(p[0]==LEGACY for p in rows):
            raise ValueError(f"Unexpected stone shrine at {mid}")
    out={"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode()}
    for name,m in models.items():
        out.update(fine_furniture(name,m))
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    for name,data in files((ENV/"index.json").read_bytes()).items():
        dst=ENV/name
        if dst.exists() and dst.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit("Rebuild "+name)
        temp=dst.with_suffix(".votive.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
