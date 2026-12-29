"""Castle screens with integrated mounting rails for the existing clan banners.

Run python -B tools/field_halls.py to build. Sizes in metres, origin on the
finished floor. Keep the opening between the two screens completely clear.
"""
from field_furniture import (ENV, Mesh, encode, box, bar, BLACK, BRASS,
                             BRONZE, CHESTNUT, LACQUER, PALE)
from field_inns import DYES
from field_joinery import BOARD


def long_screen(dye):
    """Ten silk panels. Shallow transverse trim over a 10 x 0.5 m partition."""
    m=Mesh()
    box(m,0,.012,0,10.047,1.516,.548,(239,222,181),'paper')
    for y,h,w,d,c in [(.018,.079,10.071,.582,BLACK),(.097,.064,10.053,.568,dye),
                      (.162,.017,10.056,.572,BRASS),(.179,.246,10.048,.56,CHESTNUT),
                      (.421,.044,10.057,.577,BLACK),(.464,.016,10.054,.574,BRONZE),
                      (1.401,.041,10.063,.585,dye),(1.448,.018,10.076,.586,BRASS),
                      (1.466,.049,10.078,.598,BLACK),(1.519,.045,10.087,.608,LACQUER)]:
        box(m,0,y,0,w,h,d,c,BOARD if c==CHESTNUT else 'ink')
    for x in range(-5,6):
        box(m,x,.012,0,.076,1.512,.588,BLACK if x%5==0 else LACQUER)
        box(m,x,.051,0,.084,.165,.601,BLACK)
        box(m,x,.151,0,.085,.024,.603,BRASS)
    for s in (-1,1):
        for n in range(10):
            x=n-4.5
            box(m,x,.207,s*.283,.816,.175,.012,dye)
            box(m,x,.219,s*.291,.767,.147,.013,(177,122,78),BOARD)
            bar(m,(x,.298,s*.298),(x,.298,s*.317),.036,BRONZE,8)
            for side in (-1,1):
                box(m,x+side*.218,1.203,s*.28,.019,.202,.017,CHESTNUT)
        box(m,0,1.189,.28*s,10.,.021,.017,CHESTNUT)
    return m


def hanging_wall(span):
    """The cloth plane is 60 mm off the original face, with its rod at 20 mm."""
    m=Mesh()
    box(m,0,.006,0,.54,2.006,span+.045,(233,212,169),'paper')
    for y,h,w,d,c in [(.02,.22,.563,.057,CHESTNUT),(.241,.034,.565,.058,BRONZE),
                      (.276,.04,.56,.057,LACQUER),(1.891,.048,.557,.055,BRONZE),
                      (1.944,.098,.578,.092,BLACK),(2.042,.035,.592,.108,LACQUER)]:
        box(m,0,y,0,w,h,span+d,c,BOARD if c==CHESTNUT else 'ink')
    for i in range(5):
        z=span*(i*.25-.5)
        box(m,0,.006,z,.57,1.952,.074,LACQUER)
        for y in [.113,1.831]:
            box(m,0,y,z,.575,.109,.079,BLACK)
            bar(m,(-.294,y+.053,z),(.294,y+.053,z),.021,BRASS,8)
    for s in (-1,1):
        z=s*(span*.5+.039)
        box(m,0,.17,z,.446,1.702,.019,CHESTNUT,BOARD)
        box(m,0,.254,z+.011*s,.35,1.536,.012,(212,177,112))
        for x in (-.124,0,.124):
            box(m,x,.254,z+.017*s,.022,1.543,.013,BLACK)
    return m


def assets():
    for key in ('crab','crane','lion','phoenix','scorpion','dragon','unicorn'):
        yield 'field_hall_'+key, long_screen(DYES[key])
    for suffix,span in [('south',7.5),('north',6.5)]:
        yield 'field_banner_'+suffix, hanging_wall(span)


if __name__=='__main__':
    for name,mesh in assets():
        for path,b in encode(name,mesh).items():
            (ENV/path).write_bytes(b)
