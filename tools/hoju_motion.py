"""Pose bank for Hoju and Haruki, plus the props used in the study."""
from math import sin, pi
import numpy as np
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from quarry_motion import blend
from motfile import load
from ushimo_motion import hands

FRAMES=628


def tracks(parts):
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    fingers=["thumb","index","middle","ring","little"]
    for t in range(FRAMES):
        ink=t<80
        down=smooth(t,34,75)
        mat=80<=t<=110
        roll=smooth(t,80,109)
        lie=111<=t<=142
        heal=143<=t<=193
        pray=194<=t<=233
        count=234<=t<=293
        cringe=328<=t<346
        exchange=346<=t<376
        copy=396<=t<492
        leaf=492<=t<522
        sleeve=522<=t<546
        tally=546<=t<573
        listen=573<=t<598
        lift=598<=t<628
        npc=ink or cringe or 346<=t<361 or listen
        tap=(t-428)%32
        spread=smooth(t,492,521)
        press=smooth(t,522,542)
        tip=smooth(t,573,597)
        reach=smooth(t,598,627)
        give=smooth((t-346)%15,0,14)
        wave=sin(.71*t)
        offer=smooth(t,143,166) if heal else smooth(t,194,220)
        digit=(t-234)%30
        rise=0. if copy or leaf or lift else smooth(t,294,327)
        world,targets={},{}
        for j,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            rest=b["keys"][2360]
            key=blend(rest,base,1. if lie or heal or pray else rise)
            tilt=0.
            if lie:
                if name=="pelvis":
                    tilt=pi*.5
                    key["p"][1]=33.
                if name=="spine": tilt=.049+.031*sin((t-111)*pi/16.)
                if name=="neck": tilt=-.13
                if name=="head": tilt=-.071
            if ink:
                if name=="spine": tilt=-.14-.889*down+.08*sin(pi*down)
                if name=="neck": tilt=-.12-.11*down
                if name=="head": tilt=-.11-.09*down
            if mat and name=="spine": tilt=-.32-.64*roll
            if (pray or heal) and name=="spine": tilt=-.17-.20*offer
            if name=="head" and (pray or heal): tilt=.16*offer
            if cringe:
                wince=smooth(t,328,338)
                if name=="spine": tilt=.065*wince
                if name=="neck": tilt=-.22*wince
                if name=="head": tilt=-.39*wince
            if 376<=t<396:
                laugh=sin((t-376)*pi/19.)
                if name=="spine": tilt=-.24*laugh
                if name=="head": tilt=.31*laugh
            if exchange:
                if name=="spine": tilt=-.058-.09*give
                if name=="head": tilt=-.17*give
            if count:
                if name=="spine": tilt=-.16
                if name=="head": tilt=-.28-.035*wave
                for i,f in enumerate(fingers):
                    if name in (f+"F1",f+"F2"):
                        tilt=-(1.-smooth(digit,i*5,i*5+3))*1.05
            if copy or leaf or lift:
                if name=="spine": tilt=-.29+.21*spread if leaf else -.64+.5*reach if lift else -.27
                if name=="head": tilt=-.24+.1*spread
            if sleeve and name=="head": tilt=-.29*press
            if listen and name=="head": tilt=-.04-.28*tip
            if tally and name=="head": tilt=-.22
            if copy or tally:
                side="N" if t<460 else "F"
                age=tap if copy else t-546
                for i,f in enumerate(fingers):
                    if name in (f+side+"1",f+side+"2"):
                        if copy and t>=428:
                            tilt=-.7*max(0.,1.-abs(age-i*6.-3.)/3.)
                        if tally: tilt=-(1.-smooth(age,i*5,i*5+3))*1.11
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper") and (ink or mat or heal or pray or count or exchange or t>=396):
                shoulder=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(shoulder[2])
                if ink:
                    u=(1.-down)*sin(t*pi/8.)
                    goal=(33.+2.*u+14.*down,26.+.75*u-1.5*down,sign*(10.+5.*down+2.*u))
                    if sign<0: goal=(32.+7.*down,23.,-18.)
                if mat: goal=(21.+27.*roll,18.+14.*roll,sign*14.)
                if heal or pray:
                    tremble=1.1*wave if heal else 0.
                    goal=(14.+22.*offer,68.+(7. if pray else -8.)*offer+tremble,
                          sign*(12.-5.*offer)+tremble)
                if count:
                    goal=(22.,41.,6.) if sign>0 else (19.+2.*wave,40.,.5+digit*.21)
                if exchange: goal=(12.+10.*give,67.+7.*give,sign*(11.-6.*give))
                if copy:
                    if t<396+32:
                        goal=(33.+3.*sin(t*.49),34.+wave,11.+2.*sin(t*.2)) if sign>0 else (31.,30.,-13.)
                    else:
                        active=(sign<0)==(t<460)
                        goal=(33.,31.+2.*wave if active else 31.,13.*sign)
                if leaf: goal=(28.-6.*spread,31.+9.*spread,sign*(4.+7.*spread))
                if sleeve: goal=(14.+5.*press,66.+10.*press,sign*(14.-11.*press))
                if tally: goal=(22.,79.,6.) if sign>0 else (20.+2.*wave,78.,1.+(t-546)*.19)
                if listen: goal=(15.,71.,sign*3.5)
                if lift: goal=(38.-15.*reach,17.+28.*reach,sign*(9.+7.*reach))
                wrist=np.array(goal)
                if not npc: wrist[1]-=29.
                hands(b,named,shoulder,wrist,targets)
            if name in targets:
                local=targets[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if name=="pelvis" and not npc and not lie:
                key["p"][1]-=29.
            if rows[j] and rows[j][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
    return rows


def write_props(project):
    from foe_fidgets import motion_bytes
    from hoshi_roofs import Mesh,write
    from borders.mesh import pm,smdl
    root=project/"resource/native_environment"
    parts=load(project/"resource/native_chara/town.mot")["parts"]
    if len(parts)!=66 or parts[0]["name"]!="pelvis":
        raise ValueError("Check Hoju pose bank against current native skeleton")
    write(root/"hoju_night.mot",motion_bytes(parts,tracks(parts)))

    def save(name,g):
        name="hoju_"+name
        mdl,lo,hi=smdl(g,list(g.parts))
        mats=[(m,.88,"cm_white.png") for m in g.parts]
        write(root/(name+".mdl"),mdl)
        write(root/(name+".pm"),pm(name,lo,hi,mats).encode())

    paper=(240,221,190)
    madder=(158,59,41)
    gold=(236,166,83)
    ink=(41,33,34)
    g=Mesh()
    g.tube("cloth",(-.46,.16,0),(.46,.16,0),.168,20,col=madder)
    for x in (-.468,.468):
        g.tube("cloth",(x-.009,.16,0),(x+.009,.16,0),.15,16,col=paper)
    for x in (-.32,.32):
        g.tube("cloth",(x-.022,.16,0),(x+.022,.16,0),.174,20,col=gold)
    save("roll",g)
    g=Mesh()
    g.box("cotton",-.48,.48,.002,.083,-.793,.813,col=paper)
    g.tube("cotton",(-.31,.139,.58),(.31,.139,.58),.146,18,squash=.65,col=paper)
    for x in (-.445,.445):
        g.box("cloth",x-.034,x+.034,.082,.09,-.793,.813,col=madder)
    save("mat",g)
    g=Mesh()
    g.box("cloth",-.324,.324,0.,.092,-.299,.31,col=(120,61,55))
    g.box("cloth",-.327,.327,.03,.05,-.302,.313,col=gold)
    save("seat",g)
    g=Mesh()
    g.box("paper",-.37,.36,0,.009,-.175,.198,col=paper)
    for x in (-.36,.35):
        g.tube("paper",(x,.022,-.19),(x,.022,.209),.026,10,col=paper)
    for i in range(5):
        for k in range(7-i%3):
            x=.261-i*.034
            z=.144-k*.046
            g.box("ink",x-.012,x+.009,.01,.012,z-.011,z+.015,col=ink)
    g.box("ink",-.27,-.224,.012,.013,-.11,-.066,col=madder)
    save("letter",g)
    g=Mesh()
    g.tube("shaft",(0,-.046,0),(0,.175,0),.012,8,col=(119,66,24))
    g.tube("shaft",(0,-.07,0),(0,-.04,0),.014,8,col=gold)
    g.tube("ink",(0,-.095,0),(0,-.069,0),.009,8,col=ink)
    save("brush",g)
    g=Mesh()
    for x,z,r in ((.03,.032,.019),(-.048,.019,.024),(-.027,-.011,.009)):
        g.tube("ink",(x,0,z),(x,.004,z),r,10,col=(124,37,29))
    save("drops",g)
    g=Mesh()
    for i in range(16):
        a=i*pi/8.
        x,z=.154*sin(a),.154*sin(a+pi/2)
        y=.026*sin(a*5.)
        g.tube("light",(x,y,z),(x,y+.042,z),.011,6,col=(144,254,249))
    save("prayer",g)


    # Small lacquered chest, separate hinged lid and the jade links beneath.
    g=Mesh()
    dark=(84,38,25)
    g.box("wood",-.32,.32,0.,.034,-.188,.188,col=dark)
    for z in (-.176,.176):
        g.box("wood",-.32,.32,.033,.24,z-.012,z+.012,col=dark)
    for x in (-.31,.31):
        g.box("wood",x-.012,x+.012,.033,.24,-.16,.16,col=dark)
    for x in (-.225,.225):
        g.box("brass",x-.018,x+.018,.005,.24,-.191,-.188,col=gold)
    g.box("brass",-.042,.042,.117,.24,-.196,-.19,col=gold)
    save("chest",g)
    g=Mesh()
    g.box("wood",-.33,.33,0.,.052,-.388,.008,col=(115,54,29))
    for x in (-.225,.225):
        g.box("brass",x-.018,x+.018,.052,.058,-.384,.006,col=gold)
    save("lid",g)
    g=Mesh()
    for i in range(9):
        x=.174-.043*i
        y=.084*((i-4)/4.)**2
        for j in range(10):
            def link(phi):
                a,b=.036*sin(phi),.022*sin(phi+pi/2.)
                return (x+a,y+b*(.45 if i%2 else 1.),b*(1. if i%2 else .21))
            g.tube("jade",link(j*pi/5),link((j+1)*pi/5),.0068,6,col=(62,169,126))
    g.box("brass",-.043,.043,-.069,.019,-.026,.021,col=(166,124,67))
    g.box("ink",-.012,.012,-.055,-.014,-.031,-.027,col=ink)
    save("jade",g)
    g=Mesh()
    g.box("paper",-.061,.061,-.005,.005,-.043,.043,col=paper)
    g.box("paper",-.062,.062,.005,.008,-.015,.044,col=(221,198,157))
    g.box("ink",.035,.05,.008,.01,.014,.03,col=madder)
    save("slip",g)
    g=Mesh()
    for i in (-1,1):
        x=.075*i
        g.box("paper",x-.074,x+.074,-.002,.001,-.098,.098,col=paper)
        for col in range(3):
            for row in range(4+(col%2)):
                u=x-.043+col*.04
                z=.068-row*.028
                g.tube("ink",(u+.007*sin(row*3.+i),.004,z),(u+.009,.004,z-.017),.0034,6,col=ink)
                g.tube("ink",(u-.007,.004,z-.005),(u+.013,.004,z-.008),.0027,6,col=ink)
    save("open_note",g)
    g=Mesh()
    g.box("red",-.102,.102,-.021,.021,-.144,.144,col=madder)
    g.box("paper",-.103,.096,-.015,.015,-.145,.145,col=paper)
    g.box("gold",.026,.071,.021,.024,-.042,.124,col=gold)
    for z in (-.115,-.05,.05,.115):
        g.box("cord",-.107,-.082,-.024,.024,z-.003,z+.003,col=ink)
    save("book",g)
