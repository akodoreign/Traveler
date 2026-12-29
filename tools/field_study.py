"""Kamatori study furnishings, and a blade rack in Hiruto's west tower.

The static props use world metres. The silk set and ironwood staff depend
on their original event flags and appear only while still uncollected.
Run python -B tools/field_study.py to regenerate.
"""
from math import cos, sin, pi
from field_furniture import (ENV, Mesh, box, bar, encode, BLACK, LACQUER, PALE,
                             BRASS, BRONZE, CHESTNUT, INDIGO)
from field_court import OAK
from field_joinery import BOARD
from field_hearth import profile
from field_tableware import turn, TEAL, CELADON

RUST = (184, 75, 22)
SILK = (204, 102, 48)
CORD = (250, 193, 89)


def rest():
    # A sleeping mat on the low block against the front wall. This room's
    # examine text specifically says the bedding has been rolled.
    m=Mesh()
    box(m,0,0,0,1.04,.078,1.523,BLACK)
    box(m,0,.074,0,1.018,.408,1.522,OAK,BOARD)
    box(m,0,.47,0,1.048,.041,1.551,LACQUER)
    box(m,0,.509,0,.989,.013,1.486,PALE)
    for side in (-1,1):
        box(m,side*.448,.517,0,.065,.014,1.49,INDIGO)
        box(m,0,.129,side*.758,.84,.242,.033,LACQUER)
        box(m,0,.152,side*.765,.786,.193,.032,CHESTNUT)
        bar(m,(0,.247,side*.773),(0,.247,side*.811),.045,BRASS)
    bar(m,(-.433,.726,-.42),(.433,.726,-.42),.207,RUST,24)
    for s in (-1,1):
        x=s*.426
        bar(m,(x,.726,-.42),(x+s*.019,.726,-.42),.183,PALE,24)
        bar(m,(x+s*.021,.726,-.42),(x+s*.027,.726,-.42),.146,INDIGO,24)
        bar(m,(x+s*.027,.726,-.42),(x+s*.034,.726,-.42),.126,PALE,20)
        bar(m,(x+s*.036,.726,-.42),(x+s*.043,.726,-.42),.061,RUST,20)
        bar(m,(s*.224,.726,-.42),(s*.278,.726,-.42),.215,CORD,24)
    return m


def shelf():
    # Back wall z=0. The landing is beside the right-hand end.
    m=Mesh()
    for s in (-1,1):
        x=s*.417
        box(m,x,.42,-.035,.069,1.15,.102,LACQUER)
        bar(m,(x,.59,-.088),(x,.898,-.436),.036,BRONZE,6)
        for y in (.586,1.39):
            bar(m,(x,y,-.074),(x,y,-.099),.02,BRASS,6)
    box(m,0,.879,-.265,1.14,.082,.532,OAK,BOARD)
    box(m,0,.877,-.532,1.147,.063,.022,BLACK)
    box(m,0,.936,-.536,1.147,.021,.025,BRASS)
    return m


def parcel():
    m=Mesh()
    box(m,0,0,0,.503,.063,.337,BLACK)
    box(m,0,.058,0,.496,.026,.333,BRASS)
    profile(m,'ink',0,0,[(.062,0,0,.231,.151,SILK),(.166,0,0,.266,.169,RUST),
                            (.264,0,0,.199,.154,SILK),(.295,0,0,.064,.049,CORD)],16)
    for s in (-1,1):
        bar(m,(0,.277,0),(s*.124,.393,0),.042,SILK,7)
        bar(m,(0,.307,0),(s*.053,.333,0),.047,CORD,8)
        bar(m,(0,.278,0),(s*.182,.227,-.082),.02,BRASS,6)
    return m


def chest():
    m=Mesh()
    box(m,0,0,0,.514,.244,.355,CHESTNUT)
    box(m,0,.221,0,.526,.032,.363,LACQUER)
    box(m,0,.251,0,.518,.064,.358,OAK,BOARD)
    for sign in (-1,1):
        box(m,sign*.154,.008,0,.027,.307,.374,BLACK)
    box(m,0,.149,-.189,.077,.101,.023,BRASS)
    return m


def blade_rack():
    m=Mesh()
    for side in (-1,1):
        x=side*.525
        box(m,x,.432,-.04,.09,1.176,.142,OAK,BOARD)
        for y in (.47,.612,.939,1.252,1.538):
            box(m,x,y,-.082,.107,.046,.123,LACQUER)
            bar(m,(x,y+.023,-.138),(x,y+.023,-.163),.019,BRASS)
        for y in (.625,.95,1.268):
            box(m,x,y,-.198,.074,.051,.277,BLACK)
            box(m,x,y,-.318,.069,.119,.058,BRONZE)
    for y in (.446,1.496):
        box(m,0,y,-.073,1.477,.069,.097,LACQUER)
        box(m,0,y-.011,-.112,1.48,.018,.024,BRASS)
    return m


def staff():
    # Horizontal, seated against the brass stops in the middle row.
    m=Mesh()
    bar(m,(-.928,.035,0),(.928,.035,0),.036,CHESTNUT,12)
    for s in (-1,1):
        for x,w,r,t in [(.884,.066,.044,BRASS),(.852,.031,.041,BLACK),
                        (.221,.054,.041,BRONZE),(.168,.056,.04,INDIGO)]:
            bar(m,(s*x,.035,0),(s*(x+w),.035,0),r,t,12)
    for i in range(12):
        x=(i-6)*.027
        bar(m,(x,.035,0),(x+.024,.035,0),.041,LACQUER if i%2 else BLACK,10)
    return m


def west_panels():
    """Replace the overlapping plaster/rock faces at the back of the tower.

    Native stone projects 73 mm past the original plaster. Recess the paper
    against the wood but keep it forward of that outer stone envelope.
    """
    m=Mesh()
    box(m,0,.403,-.083,6.798,1.664,.034,LACQUER)
    for j in range(4):
        x=(j-1.5)*1.662
        box(m,x,.485,-.107,1.611,1.493,.022,(227,195,146),'paper')
        for side in (-1,1):
            box(m,x+side*.727,.521,-.124,.025,1.403,.023,BRONZE)
            for y in (.549,1.877):
                box(m,x,y,-.131,1.466,.024,.016,BRONZE)
    for i in range(5):
        x=(i-2)*1.662
        box(m,x,.396,-.111,.107,1.682,.11,OAK,BOARD)
        for y in (.457,1.943):
            box(m,x,y,-.159,.122,.086,.048,LACQUER)
            bar(m,(x,y+.041,-.182),(x,y+.041,-.2),.018,BRASS,8)
    for y in (.37,2.016):
        box(m,0,y,-.129,6.803,.096,.093,OAK,BOARD)
        box(m,0,y-.019,-.138,6.811,.021,.092,BLACK)
    return m


def assets():
    yield 'field_west_panels', west_panels()
    yield 'field_hoju_futon', rest()
    yield 'field_hoju_shelf', shelf()
    yield 'field_hoju_silk', parcel()
    yield 'field_hoju_chest', chest()
    yield 'field_west_rack', blade_rack()
    yield 'field_west_staff', staff()


if __name__ == "__main__":
    for name,mesh in assets():
        for path,b in encode(name,mesh).items():
            (ENV/path).write_bytes(b)
