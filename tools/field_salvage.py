"""The Isle of Silk refuse. Build with python -B tools/field_salvage.py.

The tarp and shroud already move in RokuganSceneProps. Only their base is
included here, with a woven surface 4 mm above the original collision block.
"""
from math import sin, cos, pi
from field_furniture import (ENV, Mesh, encode, box, bar, BLACK, BRASS,
                             BRONZE, CHESTNUT, LACQUER, PALE)
from field_joinery import BOARD
from field_reception import TEAL


def bier():
    m=Mesh()
    box(m,0,.002,0,1.512,.488,1.016,(146,126,97),BOARD)
    for sign in (-1,1):
        z=sign*.511
        for n in range(4):
            box(m,0,.018+.107*n,z,1.535,.102,.04,(153+n*5,121+n*4,99),BOARD)
        for x in (-.677,.677):
            box(m,x,.002,z,.115,.443,.087,(119,88,63),BOARD)
            for y in (.083,.358):
                bar(m,(x,y,z+.04*sign),(x,y,z+.054*sign),.019,BLACK,7)
        for x in (-.545,.545):
            for k in range(3):
                xx=x+.024*(k-1)
                bar(m,(xx,.018,z+.023*sign),(xx,.481,z+.04*sign),.014,(186,153,91),6)
    for y,h,d,w,c in [(.426,.036,1.097,1.588,BLACK),(.46,.025,1.061,1.565,TEAL),
                       (.484,.019,1.037,1.528,(183,151,92))]:
        box(m,0,y,0,w,h,d,c)
    for i in range(40):
        box(m,0,.502,(i-19.5)*.025,1.501,.002,.009,(214,180,122))
    for side in (-1,1):
        box(m,side*.728,.5,0,.042,.005,1.027,TEAL)
    return m


def crate(sealed):
    """Battered boards, twisted iron straps and a broken diagonal brace."""
    m=Mesh()
    box(m,0,.002,0,.51,.505,.51,(60,41,31))
    for side in (-1,1):
        for i in range(4):
            y=.011+i*.123
            c=(148-9*i,109-5*i,76-3*i)
            box(m,0,y,.262*side,.55,.116,.019,c,BOARD)
            box(m,side*.261,y,0,.019,.116,.521,c,BOARD)
            box(m,.123*(i-1.5),.503,0,.117,.022,.524,c,BOARD)
        for x in (-.214,.214):
            box(m,x,0,side*.275,.051,.52,.018,(55,49,43))
            for y in (.032,.444):
                bar(m,(x,y,side*.281),(x,y,side*.29),.013,BRONZE,6)
        if sealed:
            for y in (.067,.405):
                box(m,side*.275,y,0,.016,.057,.548,BLACK)
            box(m,side*.214,.523,0,.051,.018,.553,(53,49,46))
        else:
            bar(m,(-.217,.062,side*.291),(.096,.31,side*.286),.034,(128,87,52),5)
            bar(m,(.151,.375,side*.29),(.217,.446,side*.286),.037,(128,87,52),5)
    if not sealed:
        bar(m,(-.192,.537,-.224),(.159,.583,.19),.038,(145,103,65),5)
    return m


def inkstone():
    """A cracked porcelain pot, half buried at the repeatable ink clue."""
    m=Mesh()
    colors=[(77,62,53),(189,174,142),(84,112,153),(222,214,182),(63,96,161),(102,128,153)]
    stations=[(-.036,.127),(.068,.149),(.12,.15),(.143,.139),(.162,.108),(.168,.078)]
    def pt(ring,i):
        y,r=stations[ring];a=i*pi/9
        bite=(.047 if i in (11,12) else .026 if i in (10,13) else .003*(i%3))
        return (r*cos(a),y-bite*max(0,ring-2)/3,r*sin(a))
    for n in range(5):
        for i in range(18):
            ps=[pt(n,i),pt(n,(i+1)%18),pt(n+1,(i+1)%18),pt(n+1,i)]
            m.tris('ink',ps,[(0,3,1),(1,3,2)],[(.5,.5)]*4,[colors[n]]*4)
    bar(m,(0,.078,0),(0,.103,0),.099,(21,32,93),18)
    for a,b in [((.0,.115,-.148),(.031,.077,-.152)),((.031,.077,-.152),(.01,.012,-.14))]:
        bar(m,a,b,.005,BLACK,5)
    for x,z,r in [(0,-.109,.097),(-.117,-.16,.053),(-.182,-.129,.016),(.059,-.199,.031)]:
        bar(m,(x,-.009,z),(x,.016,z),r,(29,52,127),12)
    return m


def assets():
    yield 'field_muika_mat', bier()
    yield 'field_loose_crate', crate(False)
    yield 'field_bound_crate', crate(True)
    yield 'field_cracked_ink', inkstone()


if __name__=='__main__':
    for name,mesh in assets():
        for path,b in encode(name,mesh).items():
            (ENV/path).write_bytes(b)
