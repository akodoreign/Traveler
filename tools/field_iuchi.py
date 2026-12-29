"""Hiroichi's travelling case. Use the crescent already hung over his door."""
from math import cos,pi,sin
from field_furniture import Mesh,ENV,bar,box,encode,TEXTURE,BRASS,BRONZE,PALE

NIGHT=(44,23,53)
PURPLE=(90,43,119)
GOLD=(197,145,67)
CEDAR=(129,71,44)
IRON=(43,38,38)


def case():
    m=Mesh()
    for x in (-.311,.311):
        for z in (-.172,.172):
            box(m,x,0,z,.113,.077,.105,IRON)
            box(m,x,.034,z,.119,.02,.112,GOLD)
    box(m,0,.063,0,.864,.338,.498,NIGHT)
    for i,c in enumerate((PURPLE,NIGHT,PURPLE)):
        box(m,0,.082+.098*i,0,.87,.096,.503,c)
    for y,w,h,d,c in ((.061,.884,.034,.515,GOLD),(.348,.882,.036,.515,GOLD),
                      (.386,.895,.024,.514,IRON),(.41,.9,.098,.52,PURPLE),
                      (.496,.913,.027,.532,GOLD),(.522,.892,.019,.511,NIGHT)):
        box(m,0,y,0,w,h,d,c)
    for side in (-1.,1.):
        for x in (.276,.417):
            box(m,x*side,.071,0,.053,.467,.533,IRON)
            box(m,x*side,.088,0,.016,.46,.541,BRONZE)
            for y in (.132,.304,.463):
                for s in (-1,1):
                    bar(m,(side*x,y,s*.264),(side*x,y,s*.279),.014,BRASS,10)
        # Folded brass bale handles at the ends.
        x=.458*side
        for s in (-1.,1.):
            bar(m,(.43*side,.292,s*.08),(x,.292,s*.08),.029,GOLD)
            bar(m,(x,.295,s*.08),(x+.022*side,.19,s*.105),.011,BRONZE)
        bar(m,(x+.022*side,.19,-.107),(x+.022*side,.19,.107),.014,GOLD)
    box(m,0,.184,-.281,.115,.279,.038,GOLD)
    box(m,0,.257,-.303,.082,.10,.017,IRON)
    box(m,0,.248,-.311,.017,.033,.023,BRASS)
    bar(m,(0,.305,-.318),(0,.305,-.332),.017,BRASS)
    for j in range(17):
        t=pi*j/16.
        v=(.072*cos(t),.307-.095*sin(t),-.319)
        if j:bar(m,prev,v,.008,BRASS)
        prev=v
    # The room's purple banner, cropped between its gold edge stripes.
    box(m,0,.54,0,.376,.009,.375,GOLD)
    m.quad('sigil',[(-.18,.55,.18),(.18,.55,.18),(.18,.55,-.18),(-.18,.55,-.18)],
           [(.14,.285),(.86,.285),(.86,.645),(.14,.645)],col=(253,250,248))
    return m


def assets():
    TEXTURE['sigil']='rs1_porchtail_unicorn.png'
    return encode('field_iuchi_case',case())


if __name__=='__main__':
    for key,data in assets().items():
        (ENV/key).write_bytes(data)
