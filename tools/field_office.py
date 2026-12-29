"""Gendo's office. Built by field_tatami.py using the castle room's original cells.

The source collision, archive markers, lamp event and coda trigger are unchanged.
Furniture uses the same surfaces and lighting as the other fitted castle rooms.
"""
from math import cos, pi, sin
import numpy as np

from field_furniture import (Mesh, PALE, BLACK, LACQUER, BRASS, BRONZE,
                             INDIGO, RED, bar, box)
from field_surface import basic_mesh, fine_furniture
from field_hearth import profile

JADE = (39, 91, 76)
MOSS = (123, 140, 82)
INK = (46, 32, 27)
TIMBER = (117, 67, 41)
DIM = (76, 45, 24)
SLIP = (236, 211, 163)
CASES = [(9.5, 14.25, 1., 6.52), (15., 14.25, 1., 6.52),
         (10.75, 13.75, .5, 5.52), (12., 13.75, 1., 5.52)]


def shelf(seed):
    m = Mesh()
    box(m, 0, .044, .210, .91, 1.39, .036, INK)
    for y,w,h,tone in ((0, .94, .072, BLACK), (.07, .96, .048, BRONZE),
                        (1.395, .9375, .041, BRONZE), (1.43, 1., .070, INK)):
        box(m, 0, y, 0, w, h, .50, tone)
    for side in (-1,1):
        x = side*.44
        box(m, x, .114, 0, .052, 1.28, .45, JADE)
        for y in (.136, 1.315):
            box(m, x, y, -.228, .051, .054, .021, BRONZE)
            bar(m, (x,y+.026,-.236), (x,y+.026,-.249), .012, BRASS, 6)
    for row in range(4):
        y = .117+row*.32
        box(m, 0, y, 0, .85, .039, .465, TIMBER)
        y += .039
        if not row:
            for j in (-1,1):
                x = j*.202
                box(m, x, y, -.033, .386, .256, .395, JADE)
                box(m, x, y+.04, -.227, .325, .173, .023, DIM)
                box(m, x, y+.126, -.241, .127, .041, .023, BRONZE)
                bar(m, (x,y+.144,-.251),(x,y+.144,-.267),.028,BRASS)
            continue
        if row==seed:
            for i in range(4):
                x = -.198+.009*i
                box(m,x,y+.063*i,0,.36,.061,.37,(INDIGO,RED,MOSS,JADE)[i])
                box(m,x,y+.063*i+.012,-.19,.333,.036,.023,SLIP)
                box(m,x-.083,y+.063*i,-.198,.02,.062,.021,BRONZE)
            for i in range(5):
                x = .076+(i%3)*.123+.06*(i//3)
                height = y+.064+(i//3)*.108
                bar(m,(x,height,.116),(x,height,-.187),.061,SLIP if i%2 else MOSS,12)
                bar(m,(x,height,-.182),(x,height,-.203),.024,INK,8)
            continue
        # Wrapped ledger spines with worn title slips and paired brass ties.
        for i in range(9):
            k = seed*17+row*11+i*7
            x = -.36+i*.089
            h = .186+(k%5)*.018
            z = -.211+.016*(k%3)
            color = (JADE,INDIGO,LACQUER,SLIP,DIM,MOSS)[k%6]
            box(m,x,y,z+.168,.079,h,.336,color)
            box(m,x,y+h-.108,z-.007,.044,.081,.014,PALE if k%6!=3 else RED)
            if i%4:
                for yy in (.025,.053):
                    box(m,x,y+yy,z-.008,.08,.012,.017,BRONZE)
    return m


def desk():
    m = Mesh()
    for x in (-.4,.4):
        box(m,x,0,0,.119,.065,.43,BLACK)
        for z in (-.15,.15):
            box(m,x,.062,z,.082,.369,.076,TIMBER)
            box(m,x,.080,z,.096,.039,.084,BRONZE)
    box(m,0,.299,0,.87,.125,.317,JADE)
    box(m,0,.338,-.16,.134,.046,.021,BRONZE)
    for y,w,d,h,tone in ((.409,.94,.41,.03,BRONZE),(.436,1.,.463,.048,INK),
                         (.48,.98,.449,.02,TIMBER)):
        box(m,0,y,0,w,h,d,tone)
    # Clear hand space near the front edge of the desk. Stitched notebook to the left.
    box(m,-.254,.5,-.012,.371,.031,.269,INDIGO)
    for x in (-.341,-.166):
        box(m,x,.531,-.012,.168,.016,.245,PALE)
        for i in range(4):
            for j in range(5-(i%3)):
                box(m,x-.055+.038*i,.547,.072-.033*j,.012,.009,.023,INK)
    box(m,-.103,.547,-.09,.053,.014,.043,RED)
    # Brush across the tray, a dark stone and ink well at its east end.
    box(m,.144,.5,.138,.336,.025,.091,INK)
    bar(m,(-.012,.544,.14),(.207,.544,.149),.012,BRASS)
    bar(m,(-.044,.544,.14),(.00,.544,.14),.013,BLACK)
    bar(m,(.256,.522,.134),(.256,.548,.134),.037,BLACK,10)
    # A persimmon with a softened shoulder, darker bruise and four folded sepals.
    x,z=.342,-.081
    bar(m,(x,.5,z),(x,.518,z),.114,JADE,16)
    profile(m,'ink',x,z,[
        (.513,0,0,.047,.046,(134,48,25)),(.539,0,0,.073,.067,(188,53,24)),
        (.579,.007,0,.079,.073,(239,92,25)),(.619,0,.004,.06,.057,(238,134,39)),
        (.626,0,0,.021,.018,(156,83,21))],14)
    for i in range(4):
        t=i*pi/2.+.17
        bar(m,(x,.635,z),(x+.059*cos(t),.617,z+.059*sin(t)),.014,MOSS,6)
    bar(m,(x,.622,z),(x+.01,.663,z),.012,DIM)
    return m


def evidence():
    m = Mesh()
    box(m,0,0,0,.424,.048,.414,BLACK)
    box(m,0,.047,0,.405,.3,.397,JADE)
    box(m,0,.094,-.202,.326,.176,.029,INK)
    box(m,0,.107,-.22,.293,.148,.017,LACQUER)
    bar(m,(0,.18,-.222),(0,.18,-.24),.035,BRONZE)
    box(m,0,.344,0,.465,.044,.463,BRONZE)
    box(m,0,.387,0,.49,.034,.487,BLACK)
    box(m,0,.421,0,.434,.141,.334,LACQUER)
    box(m,0,.563,0,.456,.051,.351,INK)
    for x in (-.142,.142):
        box(m,x,.422,0,.029,.199,.364,BRONZE)
    box(m,0,.458,-.181,.088,.121,.022,BRASS)
    bar(m,(0,.526,-.193),(0,.526,-.207),.026,BLACK)
    box(m,0,.614,0,.176,.014,.111,PALE)
    box(m,.052,.628,0,.047,.009,.043,RED)
    return m


def candle():
    m = Mesh()
    for y,h,r,tone in ((0,.042,.189,BLACK),(.04,.051,.142,BRONZE),(.091,.49,.047,INK),
                       (.177,.074,.069,BRONZE),(.487,.055,.09,BRONZE),(.539,.057,.161,BLACK),
                       (.592,.029,.149,BRASS),(.618,.218,.068,SLIP),(.835,.048,.018,BLACK)):
        bar(m,(0,y,0),(0,y+h,0),r,tone,16)
    profile(m,'washi',0,0,[(.86,0,0,.028,.028,(252,110,48)),
        (.912,0,0,.046,.038,(255,243,166)),(.992,.027,0,.009,.008,(252,147,52))],10)
    return m


def furniture(db, files):
    row = db['M528']
    designs = [('west_shelf',shelf(1)),('east_shelf',shelf(3)),('evidence',evidence()),
               ('desk',desk()),('candle',candle())]
    furniture = []
    for (name, obj),(x,z,_,_) in zip(designs, CASES+[(13.5,14.25,None,None)]):
        key = 'field_gendo_'+name
        files.update(fine_furniture(key,obj))
        furniture.append([key,x,5.019,z,1.,0.])
    old = [r for r in row['placements'] if r[0].startswith('field_gendo_')]
    if old and old!=furniture:
        raise ValueError('Review archive furniture in M528')
    if not old:
        row['placements'].extend(furniture)
    # The one remaining freeblock is the old lamp. Leave its collision untouched.
    row['hideStockScenery'] = True


def clear_room(attrs, groups):
    """Replace just the four old solids. Recreate floor where the legs expose it."""
    groups = list(groups)
    for i, counts in ((0,(18,18,0,0)),(1,(8,8,10,10))):
        p = attrs[0][groups[i]]
        keep = np.ones(len(p),dtype=bool)
        for (x,z,width,top), n in zip(CASES,counts):
            same = ((np.abs(p[:,:,0]-x)<=width*.5+.021)&(np.abs(p[:,:,2]-z)<.271)&
                    (p[:,:,1]>=4.999)&(p[:,:,1]<=top)).all(1)
            if n!=same.sum():
                raise ValueError('Unexpected office shell')
            keep &= ~same
        groups[i] = groups[i][keep]
    # Continue the original 2.6 m floor UV scale seamlessly over all seven cells.
    floor = 5.01904296875
    for x,z,width,_ in CASES:
        pos = np.array([(x+u*width/2, floor, z+v*.25)
                        for u,v in ((-1,-1),(-1,1),(1,1),(1,-1))])
        uv = np.column_stack((pos[:,0]/2.6, 1-pos[:,2]/2.6))
        groups[4] = np.concatenate((groups[4],len(attrs[0])+np.array([[0,1,2],[2,3,0]])))
        attrs = {i:np.concatenate((attrs[i],new)) for i,new in (
            (0,pos),(1,np.tile((0.,1.,0.),(4,1))),(2,np.ones((4,4))),(4,uv))}
    used = np.unique(np.concatenate(groups))
    return basic_mesh({k:a[used] for k,a in attrs.items()},[np.searchsorted(used,t) for t in groups])
