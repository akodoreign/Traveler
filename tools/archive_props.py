"""The guarded archive, an unfinished chronicle and a sealed Tremor scroll."""
from math import sin, cos, pi
from borders.mesh import Mesh
from court_frames import PROJECT, save, CREAM, BLACK, RED, GOLD, BRONZE
from stacks_props import line, box, CEDAR, WALNUT, IVORY, INDIGO, JADE


def shutter():
    m=Mesh()
    for x in (-.5,.5):
        box(m,x-.043,x+.043,-.47,.467,-.04,.021,WALNUT)
        for h in (-.42,.377):
            box(m,x-.044,x+.044,h,h+.055,-.047,-.04,BRONZE)
    for h in (-.448,.427):
        box(m,-.572,.572,h-.051,h+.051,-.077,.027,CEDAR)
        line(m,(-.55,h,-.08),(.55,h,-.08),.007,GOLD)
    for i in range(9):
        x=i*.097-.388
        box(m,x-.011,x+.011,-.41,.414,-.023,.009,WALNUT)
    for h in (-.26,.0,.244):
        box(m,-.49,.49,h-.011,h+.011,-.035,-.024,WALNUT)
    return m


def paper():
    m=Mesh()
    box(m,-.493,.493,-.421,.421,.011,.023,CREAM)
    return m


def bar():
    m=Mesh()
    box(m,-.56,.56,-.047,.047,-.054,.036,WALNUT)
    for x in (-.448,.448):
        box(m,x-.034,x+.034,-.083,.083,-.07,.049,BRONZE)
        for y in (-.05,.05):
            line(m,(x,y,-.068),(x,y,-.077),.014,GOLD)
    box(m,-.067,.067,-.072,.033,-.081,-.054,BLACK)
    line(m,(0.,-.061,-.083),(0.,-.17,-.095),.009,RED)
    box(m,-.041,.041,-.184,-.104,-.104,-.088,GOLD)
    return m


def page():
    m=Mesh()
    box(m,.0,.171,-.002,.002,-.104,.104,IVORY)
    for d in (-1,1):
        for j in range(6):
            x=.016+j*.024
            for k in range(6-j%3):
                z=-.089+.028*k
                stroke(m,x,z,.003*d,k+j)
        line(m,(.139,.004*d,.069),(.151,.004*d,.069),.011,RED)
    return m


def stroke(m,x,z,y,i):
    line(m,(x,y,z),(x+.014,y,z+.004),.0024,BLACK)
    line(m,(x+.005,y,z-.006),(x+.01,y,z+.012),.002,BLACK)
    if i%3:
        line(m,(x,y,z+.008),(x+.013,y,z+.009),.0016,BLACK)


def room():
    m=Mesh()
    box(m,-1.66,1.66,-.09,0.,-1.44,.84,WALNUT)
    box(m,-1.66,1.66,0.,1.95,.86,.92,CEDAR)
    for i in (-1,1):
        x=1.18*i
        box(m,x-.038,x+.038,0.,1.86,-1.44,.719,WALNUT)
        for j in range(5):
            z=-1.32+.39*j
            box(m,x-.057,x+.057,.0,1.954,z,z+.031,CEDAR)
    m.box("mat",-.91,.91,.0,.014,-.88,.56,col=CREAM)
    for x in (-.88,.88):
        box(m,x-.023,x+.023,.014,.018,-.88,.56,JADE)
    # Six narrow bays, bundles of rolled scrolls, stitched books and cord.
    box(m,-1.24,1.24,0.,1.91,.83,.86,BLACK)
    for i in range(7):
        x=-1.2+.4*i
        box(m,x-.017,x+.017,0.,1.91,.523,.842,CEDAR)
    for j in range(7):
        y=.3*j+.044
        box(m,-1.21,1.21,y-.03,y,.51,.85,WALNUT)
        for i in range(6):
            x=-1.+i*.4
            if (i+j)%2:
                for a in range(4):
                    for b in range(3-a%2):
                        d=.076*a-.115+x
                        h=y+.036+b*.071
                        line(m,(d,h,.534),(d,h,.796),.036,CREAM if (i+a+b)%4 else INDIGO)
                        line(m,(d,h,.522),(d,h,.538),.015,BRONZE)
            else:
                for b in range(4):
                    d=x+.011*sin(i+j+b)
                    h=y+.049*b
                    box(m,d-.145,d+.145,h,h+.048,.537,.797,[JADE,INDIGO,RED,BLACK][(i+b)%4])
                    box(m,d-.135,d+.135,h+.012,h+.038,.533,.536,CREAM)
                    for t in (-.078,.078):
                        line(m,(d+t,h,.529),(d+t,h+.048,.529),.005,BRONZE)
    for x in (-.391,.391):
        box(m,x-.034,x+.034,.014,.291,-.524,-.215,WALNUT)
    box(m,-.497,.497,.266,.311,-.562,-.183,CEDAR)
    box(m,-.498,.498,.281,.295,-.565,-.183,WALNUT)
    box(m,-.498,.498,.311,.323,-.562,-.183,WALNUT)
    # Open volume, fore edge facing the scholar.
    box(m,-.191,.191,.323,.333,-.477,-.236,INDIGO)
    box(m,-.178,.178,.333,.352,-.47,-.244,CREAM)
    for s in (1,-1):
        for j in range(6):
            for k in range(5+j%2):
                stroke(m,s*(.014+.025*j),-.445+k*.031,.354,k+j)
    box(m,-.007,.007,.352,.355,-.47,-.244,BRONZE)
    for j in range(3):
        x=-.29+.01*j
        h=.323+j*.033
        box(m,x-.082,x+.082,h,h+.033,-.455,-.249,[JADE,INDIGO,RED][j])
        box(m,x-.077,x+.077,h+.007,h+.028,-.457,-.456,CREAM)
    # A short votive stand and shallow brass oil dish.
    for lo,hi,r,c in ((.323,.342,.073,BRONZE),(.342,.496,.013,GOLD),(.496,.51,.05,BRONZE),
                      (.51,.521,.076,GOLD),(.521,.526,.068,WALNUT),(.526,.546,.006,BLACK)):
        m.tube("ink",(.388,lo,-.214),(.388,hi,-.214),r,16,col=c)
    return m


def wick():
    m=Mesh()
    for i,c in enumerate(((255,143,18),(255,199,49),(253,244,121))):
        m.tube("ink",(0.,i*.018,0.),(.004,(i+1)*.019,0.),.017-i*.004,9,col=c)
    return m


def scroll():
    m=Mesh()
    for r,l,c in ((.019,.181,GOLD),(.027,.151,INDIGO),(.035,.127,CREAM),(.036,.109,IVORY),(.04,.015,RED)):
        line(m,(-l,0.,0.),(l,0.,0.),r,c)
    for x in (-.104,.104):
        line(m,(x-.004,0.,0.),(x+.004,0.,0.),.038,BRONZE)
    return m


def motion():
    import numpy as np
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from quarry_motion import blend
    from ushimo_motion import hands
    from motfile import load
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(123):
        glance=smooth(t,0,31)
        catch=smooth(t,42,73)
        turn=smooth(t,89,119)
        cover=min(1.,catch+.044*sin(t*.13)*turn)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2360 if t>=40 else 2186]
            key=blend(base,base,0.)
            if n in ("spine","head"):
                if t<40:
                    tilt=-glance*(.066 if n=="spine" else .14)
                else:
                    tilt=-.133 if n=="spine" else .247-.09*turn
                rot=(local_matrix(key)@parent)[:3,:3]@matrix(np.array([0.,0.,1.]),tilt)
                if t>=40 and n=="head":rot=rot@matrix(np.array([0.,1.,0.]),.18*catch-.26*turn)
                basis=rot@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(basis/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                sh=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(sh[2])
                if t<40:
                    if sign<0:
                        target=(7.+glance*23.,63.+glance*29.,-15.+glance*5.)
                    else:target=(7.,63.,15.)
                elif sign>0:target=(19.+cover*17.,32.+cover*20.,12.+cover*12.)
                else:target=(29.+turn*2.,31.+10.*sin(pi*turn),-13.+turn*21.)
                hands(b,named,sh,np.array(target),goals)
            if n in goals:
                key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


def art():
    from hoshi_roofs import write
    dest=PROJECT/"resource/native_environment"
    write(dest/"archive_study.mot",motion())
    for fn in (shutter,bar,paper,room,page,wick,scroll):
        save(dest,"archive_"+fn.__name__,fn())


if __name__=="__main__":art()
