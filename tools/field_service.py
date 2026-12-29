"""Rear service hatches fitted in the unwalkable half-metre behind three town houses."""
from math import sin,cos,pi
from field_furniture import Mesh,ENV,bar,box,encode,PALE,BRASS,BRONZE,RED,INDIGO,BLACK

WOOD=(136,79,52)
GOLD=(187,132,63)
MIST=(176,207,210)


def hatch():
    m=Mesh()
    # Fixed to the wall at z=0. Room behind, bottles and serving ledge in front.
    box(m,0,.585,.018,1.31,.973,.068,BLACK)
    for side in (-1,1):
        x=.61*side
        box(m,x,.581,.16,.078,.976,.296,WOOD)
        box(m,x,.554,.313,.089,1.024,.057,BRONZE)
        box(m,x,.59,.338,.08,.116,.036,GOLD)
        box(m,x,1.365,.338,.08,.115,.033,GOLD)
        for y in (.78,1.33):
            bar(m,(x,y,.337),(x,y,.361),.023,BRASS)
        bar(m,(x,.643,.381),(x,.294,.032),.047,WOOD)
        box(m,x,.282,.034,.117,.335,.081,BRONZE)
    for x in (-.48,-.32,-.16,0,.16,.32,.48):
        box(m,x,.616,.052,.153,.84,.042,(69,44,32))
    for y,w,h,d,c in ((.563,1.368,.076,.426,WOOD),(.625,1.38,.054,.459,BRONZE),
                       (.666,1.351,.038,.436,(193,134,77)),(1.446,1.304,.077,.41,WOOD),
                       (1.515,1.396,.06,.427,BLACK),(1.57,1.44,.048,.462,GOLD)):
        box(m,0,y,d*.5,w,h,d,c)
    for i in range(5):
        x=(i-2)*.218
        box(m,x,1.324,.27,.203,.127,.039,INDIGO)
        box(m,x,1.344,.292,.199,.019,.014,MIST)
    return m


def sake(m,x):
    levels=[(.69,.114),(.742,.126),(.935,.138),(1.,.098),(1.018,.046),
            (1.084,.046),(1.1,.067),(1.126,.067)]
    for (y,a),(h,b) in zip(levels,levels[1:]):
        def p(i,v,r):
            return (x+r*sin(i*pi/8),v,.242+r*cos(i*pi/8))
        for k in range(16):
            m.quad('ink',[p(k,y,a),p(k+1,y,a),p(k+1,h,b),p(k,h,b)],col=MIST)
    bar(m,(x,1.122,.242),(x,1.146,.242),.065,BRONZE,12)
    bar(m,(x,1.029,.242),(x,1.058,.242),.062,INDIGO,12)
    box(m,x,.767,.373,.125,.162,.017,PALE)
    box(m,x,.827,.383,.063,.048,.018,RED)


def cups():
    m=Mesh()
    for x in (-.412,-.215):
        bar(m,(x,.697,.299),(x,.744,.299),.052,MIST)
        bar(m,(x,.736,.299),(x,.835,.299),.077,INDIGO,12)
        bar(m,(x,.825,.299),(x,.852,.299),.08,PALE,12)
        bar(m,(x,.837,.299),(x,.856,.299),.059,BLACK,12)
    return m


def tea():
    m=Mesh()
    sake(m,.36)
    box(m,.069,.701,.237,.27,.047,.218,PALE)
    box(m,.069,.74,.248,.031,.017,.204,INDIGO)
    bar(m,(.069,.75,.243),(.069,.764,.243),.045,RED)
    return m


def cellar():
    m=Mesh()
    for x in (-.405,-.093):
        sake(m,x)
    box(m,.298,.7,.246,.386,.21,.294,(89,99,72))
    box(m,.298,.91,.246,.403,.054,.316,GOLD)
    box(m,.298,.961,.246,.048,.017,.337,PALE)
    box(m,.298,.701,.403,.048,.267,.023,PALE)
    return m


def treaty(emptied):
    m=Mesh()
    for x in (-.433,.113):
        box(m,x,.699,.236,.039,.218,.295,RED)
    for z in (.101,.387):
        box(m,-.16,.701,z,.575,.203,.03,RED)
        for x in (-.39,.07):
            box(m,x,.707,z,.05,.21,.044,GOLD)
    box(m,-.16,.698,.24,.534,.03,.273,BLACK)
    if emptied:
        box(m,-.16,.879,.085,.602,.327,.043,RED)
        box(m,-.16,.921,.111,.525,.242,.027,(92,22,27))
    else:
        sake(m,.357)
        box(m,-.16,.891,.247,.615,.08,.344,RED)
        box(m,-.16,.959,.247,.629,.026,.347,GOLD)
        box(m,-.16,.806,.418,.11,.14,.025,GOLD)
        bar(m,(-.16,.86,.412),(-.16,.86,.454),.029,BLACK)
    return m


def assets():
    models={"field_serving_hatch":hatch(),"field_tea_cups":cups(),"field_tea_note":tea(),
            "field_cellar_sake":cellar(),"field_treaty_closed":treaty(False),
            "field_treaty_open":treaty(True)}
    return {k:b for name,o in models.items() for k,b in encode(name,o).items()}


if __name__=="__main__":
    for k,b in assets().items():
        (ENV/k).write_bytes(b)
