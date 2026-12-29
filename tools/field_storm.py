"""Fit the hanging silk and broken shoji in Iuchi's storm room.

Run python -B tools/field_storm.py --apply after building the hall.
Without --apply the same rebuild only checks the output files.
"""
import argparse
import json
from math import cos, sin, pi

from field_furniture import ENV, TEXTURE, Mesh, bar, box, BLACK, BRONZE, BRASS, PALE
from field_joinery import BOARD, OAK
from field_surface import fine_furniture

SILK = 'storm_silk'
TEXTURE[SILK] = 'scorp2_v_iuchi_storm_cloth_story_palette.png'
VIOLET = (70, 49, 106)
EGG = (251, 239, 206)
ASH = (99, 58, 37)
HEIGHT, FORWARD = 3.01, 10.035
SASH = 'field_storm_sash'
HOOK = 'field_storm_bracket'
SCREENS = ('field_storm_shoji_east','field_storm_shoji_west')
OLD_SHADE = 'scorp2_v_smooth_iuchi_storm_shoji'
OLD_BANNER = 'scorp2_v_iuchi_storm_hanging_story_palette'
PILLARS = (6.46, 9.46, 12.46, 15.37)
FRAMES = (4.67, 7.85, 13.84, 16.65)


def bracket():
    """Stationary saddle behind a single pivot at the head of the banner."""
    m = Mesh()
    for y,depth,w,h,c in [(0,.049,.179,.278,BLACK),(.005,.032,.151,.226,BRONZE)]:
        box(m,0,y-h/2,.461 if c==BLACK else .428,w,h,depth,c)
    for x in (-.045,.045):
        for y in (-.071,.071):
            bar(m,(x,y,.42),(x,y,.402),.011,BRASS)
    bar(m,(0,-.077,.418),(0,.035,.166),.018,ASH)
    bar(m,(0,.019,.422),(0,.019,.028),.028,BLACK,12)
    bar(m,(0,.019,.096),(0,.019,.08),.034,BRASS,12)
    bar(m,(0,0,.052),(0,0,.006),.035,BRONZE,12)
    return m


def drape():
    """Rotate at the rod, with a rippled surface and three embroidered gusts."""
    m = Mesh()
    bar(m,(-.371,0,0),(.371,0,0),.025,BLACK,14)
    for side in (-1,1):
        bar(m,(side*.344,0,0),(side*.364,0,0),.028,BRASS,12)
        bar(m,(side*.364,0,0),(side*.387,0,0),.019,BRONZE,12)
    def point(u,v,layer=0.):
        x = (u-.5)*.615
        z = (.003+v*.014)*sin(u*pi*6+.49*v) - .019*v*v
        y = -v*(1.145+.121*abs(2.*u-1.))
        return (x,y,z+layer)
    # Folded silk, two actual sides and a bound lower edge.
    cols = [0.,.026,.039]+[j/24 for j in range(1,24)]+[.961,.974,1.]
    rows = [0.,.043,.058,.175,.296,.437,.618,.767,.888,.951,.96,.977,1.]
    for i,(a,b) in enumerate(zip(cols,cols[1:])):
        for j,(c,d) in enumerate(zip(rows,rows[1:])):
            hem = i in (1,len(cols)-3) or (1<i<len(cols)-3 and j in (1,9))
            tex = 'ink' if hem else SILK
            tint = BRASS if hem else (250,244,255)
            corners = [(a,c),(b,c),(b,d),(a,d)]
            for sign in (-1,1):
                uv = corners if sign<0 else list(reversed(corners))
                m.quad(tex,[point(u,v,sign*.0017) for u,v in uv],uv,tint)
        m.quad('ink',[point(a,1.,-.0017),point(b,1.,-.0017),
                      point(b,1.,.0017),point(a,1.,.0017)],col=VIOLET)
    for u in (0.,1.):
        for c,d in zip(rows,rows[1:]):
            pts=[point(u,c,-.0017),point(u,d,-.0017),point(u,d,.0017),point(u,c,.0017)]
            m.quad('ink',pts if u==0 else list(reversed(pts)),col=VIOLET)
    for j,(x,w,y) in enumerate(((.275,.45,.284),(.16,.63,.332),(.325,.47,.38))):
        def gust(t):
            u=x+w*t
            v=y+.021*sin(t*pi*1.55)
            d=.0016+.008*sin(pi*t)
            return point(u,v-d,-.0055),point(u,v+d,-.0055)
        for n in range(24):
            a,d=gust(n/24)
            b,c=gust((n+1)/24)
            m.quad('ink',[a,b,c,d],col=EGG if j!=1 else BRASS)
    return m


def shoji(sign):
    """Split washi paper panels set in a narrow lattice on rail feet."""
    m = Mesh()
    box(m,0,0,0,1.388,.091,.096,OAK,BOARD)
    box(m,0,.088,0,1.381,.013,.102,BRONZE)
    box(m,0,1.305,0,1.38,.063,.094,OAK,BOARD)
    for side in (-1,1):
        x=.664*side
        box(m,x,.082,0,.055,1.27,.081,OAK,BOARD)
        box(m,x,.007,0,.082,.074,.243,ASH)
        for y in (.118,1.273):
            box(m,x,y,0,.058,.026,.085,BRONZE)
            bar(m,(x,y+.013,-.039),(x,y+.013,-.046),.008,BRASS)
    for j in range(1,5):
        box(m,(j-2.5)*.256,.1,0,.018,1.207,.054,ASH)
    for j in range(1,6):
        box(m,0,.1+j*.201-.008,0,1.295,.016,.048,ASH)
    torn = {(3,3),(3,4),(2,3),(1,0)} if sign>0 else {(1,2),(1,1),(2,2),(3,5)}
    for i in range(5):
        for j in range(6):
            x,y=(i-2)*.256,.1+.201*(j+.5)
            tint = (248,235,213) if (i+j)%3 else EGG
            if (i,j) not in torn:
                box(m,x,y-.0995,0,.254,.199,.003,tint,'paper')
                continue
            # Span the paper to a jagged tear. Fold its free edge toward the room.
            boundary=[(-1.,-1.),(-1.,0.),(-1.,1.),(0.,1.),(1.,1.),(1.,0.),(1.,-1.),(0.,-1.)]
            edge=[]
            for k,(u,v) in enumerate(boundary):
                r=.28+.29*(.5+.5*sin(i*5+j*3+k*9))
                edge.append(((u*.126+x,v*.099+y,-.002),
                             (u*r*.126+x+.018*sign,v*r*.099+y-.009,-.006-(k%3)*.007)))
            for a,b in zip(edge,edge[1:]+edge[:1]):
                verts=[a[0],b[0],b[1],a[1]]
                uv=[(u*2,v*2) for u,v,_ in verts]
                m.quad('paper',verts,uv,tint)
                m.quad('paper',list(reversed(verts)),list(reversed(uv)),PALE)
    return m


def files(raw):
    source = json.loads(raw)
    room = source['M412']
    if room['terrain']!='m412_rs1_room':
        raise ValueError('Unexpected M412 wall and sill')
    poses = room['placements']
    models = (SASH,HOOK,*SCREENS,OLD_BANNER,OLD_SHADE)
    before = [p for p in poses if p[0] in models]
    stock = [[OLD_SHADE,x,1.03,10.25,1.02,h]
             for x,h in zip((4.25,7.75,13.75,16.25),(.16,0.,0.,.16))]
    stock += [[OLD_BANNER,x,1.56,10.25,.94,.055,.28] for x in (6.25,9.25,12.25,15.25)]
    fitted = [[SCREENS[j%2],x,1.,10.21,1.,h]
              for j,(x,h) in enumerate(zip(FRAMES,(.145,-.06,.038,-.122)))]
    fitted += [[SASH,x,HEIGHT,FORWARD,1.,0.,.28] for x in PILLARS]
    fitted += [[HOOK,x,HEIGHT,FORWARD,1.,0.] for x in PILLARS]
    if before == stock:
        row = poses.index(stock[0])
        if poses[row:row+8] != before:
            raise ValueError('Interleaved M412 props')
        poses[row:row+8] = fitted
    elif before != fitted:
        raise ValueError('Review M412 props')
    changes = {'index.json':json.dumps(source,ensure_ascii=False,indent=2).encode()}
    for name,item in [(SASH,drape()),(HOOK,bracket()),(SCREENS[0],shoji(1)),(SCREENS[1],shoji(-1))]:
        changes.update(fine_furniture(name,item))
    return changes


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    for name,data in files((ENV/'index.json').read_bytes()).items():
        path = ENV/name
        if path.exists() and path.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit(f'Please rebuild {name}')
        tmp = path.with_suffix('.storm.tmp')
        with tmp.open('xb') as out:
            out.write(data)
        tmp.replace(path)
