"""Wayside variant with freestanding back, closed eaves and a single broad footing."""
from field_fortunes import stone_shrine, MOSS, DARK, SLATE
from field_furniture import Mesh, ENV, box, bar, encode


def carving():
    # Centre the finished carving about the supplied collision origin.
    shrine=stone_shrine()
    box(shrine,0,-.082,.182,1.346,.153,.916,DARK,"stone")
    box(shrine,0,.077,.186,1.30,.079,.898,MOSS,"stone")
    box(shrine,0,.564,.488,1.013,.85,.211,SLATE,"stone")
    box(shrine,0,.605,.566,.808,.708,.103,DARK,"stone")
    for x in (-.354,0,.354):
        bar(shrine,(x,.636,.621),(x,1.31,.621),.031,MOSS)
    for s in (-1,1):
        def point(t,h=.0):
            return (s*(.64-.566*t),1.481+.29*t**1.46+h,.572)
        for i in range(6):
            a,b=i/6,(i+1)/6
            p,q=point(a),point(b)
            back=[(p[0],1.411,.572),p,q,(q[0],1.411,.572)]
            shrine.quad("stone",back[::s],col=SLATE)
            bar(shrine,p,q,.034,DARK)
    box(shrine,0,1.39,.545,1.234,.066,.096,DARK,"stone")
    box(shrine,0,1.435,.55,.154,.29,.088,MOSS,"stone")
    m=Mesh()
    m.add(shrine,at=(0.,0.,-.184))
    return m


def assets():
    return encode("field_wayside_fortunes",carving())


if __name__=="__main__":
    for key,b in assets().items():
        (ENV/key).write_bytes(b)
