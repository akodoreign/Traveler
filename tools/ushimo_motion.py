"""Sickbed, kneeling, jar inspection, demonstration and bow on the existing rig."""
from math import sin, pi

import numpy as np

from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
from quarry_motion import blend
from motfile import load

FRAMES = 252


def hands(b,named,shoulder,target,out):
    side=b["name"][-1]
    fore=named["fore"+side]
    wrist=named["hand"+side]
    a=np.linalg.norm(fore["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(wrist["bind"][3,:3]-fore["bind"][3,:3])
    axis=unit(target-shoulder)
    length=np.clip(np.linalg.norm(target-shoulder),abs(a-c)+.01,a+c-.01)
    along=(a*a+length*length-c*c)/(2.*length)
    pole=np.array([-.42,-.78,np.sign(shoulder[2])])
    pole=unit(pole-axis*(pole@axis))
    elbow=shoulder+axis*along+pole*np.sqrt(a*a-along*along)
    out[b["name"]]=aim(b,fore,shoulder,elbow)
    out[fore["name"]]=aim(fore,wrist,elbow,shoulder+axis*length)


def tracks(parts):
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for t in range(FRAMES):
        # Hard breaths and slower ones sample this same exhalation curve at
        # different rates and amplitudes. The pillow supports the neck.
        inhale=smooth(t,0,24)
        lie=t<=24
        kneel=25<=t<=91 or 149<=t<=220
        jar=92<=t<=148
        show=149<=t<=188
        sip=189<=t<=220
        bow=smooth(t,221,231)-smooth(t,239,251)
        rise=smooth(t,55,90)
        sniff=smooth(t,114,132)-smooth(t,135,148)
        handoff=smooth(t,153,176)
        lift=smooth(t,189,214)
        world,targets={},{}
        for j,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            rest=b["keys"][2360]
            key=blend(rest,base,rise if t<92 else 0.) if kneel else blend(base,base,0.)
            tilt=0.
            if lie:
                if name=="pelvis":
                    tilt=pi*.5
                    key["p"][1]=51.5
                if name=="spine": tilt=.042+.098*inhale
                if name=="neck": tilt=-.13-.042*inhale
                if name=="head": tilt=-.075-.065*inhale
                if name in ("foreN","foreF"): tilt=.21
            if name=="spine" and kneel:
                tilt=-(.21-.14*smooth(t,25,43))*(1.-rise) if t<=91 else -.19+.095*lift
            if name=="spine" and jar: tilt=-.082*sniff
            if name=="head" and jar: tilt=-.4*sniff
            if name=="spine" and bow: tilt=-.68*bow
            if name=="head" and bow: tilt=-.2*bow
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper") and (jar or show or sip):
                shoulder=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(shoulder[2])
                if jar:
                    u=smooth(t,92,111)
                    turn=sin((t-93)*pi/9.)*(1.-sniff)
                    goal=(13.+6.*u-4.*sniff+sign*4.*turn,60.+15.*u+14.*sniff,
                          sign*(13.-6.*u)+1.5*turn)
                elif show:
                    goal=(16.+18.*handoff,32.+7.*handoff,sign*7.)
                else:
                    goal=(18.+12.*lift,33.+17.*lift,sign*6.8)
                hands(b,named,shoulder,np.array(goal),targets)
            if name in targets:
                local=targets[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
        if not lie:
            y=min(world[named[k]["id"]][3,1] for k in ("footN","footF"))
            if y<5.4: rows[0][-1]["p"][1]+=5.4-y
    for b,row in zip(parts,rows):
        # The player collider is elevated relative to a static field actor.
        extra=[dict(k) for k in row]
        if b["name"]=="pelvis":
            for key in extra: key["p"]=key["p"]-np.array([0.,29.,0.])
        row.extend(extra)
    return rows


def write_props(project):
    from foe_fidgets import motion_bytes
    from hoshi_roofs import Mesh, write
    from borders.mesh import pm, smdl

    def save(root,name,g):
        textures={"timber":"capital_400_wood.png","paper":"capital_400_paper.png",
                  "quilt":"cm_white.png","white":"cm_white.png","wood":"cm_white.png","red":"cm_white.png"}
        mats=[(m,.84,textures[m]) for m in g.parts]
        mdl,lo,hi=smdl(g,list(g.parts))
        write(root/(name+".mdl"),mdl)
        write(root/(name+".pm"),pm(name,lo,hi,mats).encode())

    parts=load(project/"resource/native_chara/town.mot")["parts"]
    if parts[0]["name"]!="pelvis" or len(parts) not in (50,66):
        raise ValueError("Check the sickroom skeleton")
    root=project/"resource/native_environment"
    write(root/"ushimo_bedside.mot",motion_bytes(parts,tracks(parts)))
    g=Mesh()
    dark=(103,66,48)
    # The room already has a 1 m square raised block at the head of
    # the bed. Span it with a plank frame and layered mattress.
    g.box("wood",-1.14,1.14,.055,.43,-.595,.595,col=dark)
    g.box("wood",-1.16,1.16,.39,.466,-.61,.61,col=(196,139,82))
    g.box("white",-1.105,1.105,.465,.56,-.57,.57,col=(210,190,163))
    for x in (-1.053,1.053):
        for z in (-.53,.53): g.box("wood",x-.06,x+.06,0.,.055,z-.06,z+.06,col=dark)
    for x in (-.884,-.408,.068,.544,.985):
        g.tube("white",(x,.234,-.601),(x,.234,-.62),.023,col=(207,149,91))
    g.tube("white",(.62,.601,-.34),(.62,.601,.34),.177,16,squash=.51)
    save(root,"ushimo_futon",g)
    g=Mesh()
    # A continuous curved quilt, with a turned-down cuff. Its sides and
    # foot hang over the mattress. The loose robe stays beneath the cover.
    pos=[]; uv=[]; tris=[]; colors=[]
    xs=np.linspace(-1.118,.338,52)
    zs=np.linspace(-.585,.585,47)
    for i,x in enumerate(xs):
        for j,z in enumerate(zs):
            at=len(pos)
            edge=min(1.,abs(z)/.59)
            height=.557+.432*(1.-edge**5)**.75
            height+=.009*sin(x*29.+z*8.)+.013*sin(x*14.-z*3.)
            height+=.03*smooth(x,.098,.2)
            height=.535+(height-.535)*smooth(x,-1.12,-.96)
            if i==len(xs)-1: height=.55
            pos.append((x,height,z))
            uv.append((x,z))
            hue=(78,123,119)
            if x<-.89 or .039<x<.07 or .115<x<.158: hue=(186,143,79)
            if x>.166: hue=(222,217,195)
            if .076<x<.083 or -.81<x<-.78: hue=(247,227,184)
            if -0.73<x<0.0 and j%8==3 and (i+j//8*4)%9==2: hue=(170,184,152)
            colors.append(hue)
            if i and j:
                k=len(zs)
                tris.extend([(at-k-1,at-k,at),(at-k-1,at,at-1)])
    g.tris("quilt",pos,tris,uv,colors)
    save(root,"ushimo_cover",g)
    g=Mesh()
    g.box("wood",-.53,.53,.30,.392,-.34,.34,col=(139,77,42),faces="nsewtb")
    for x in (-.45,.45):
        for z in (-.245,.245): g.box("wood",x-.04,x+.04,0.,.3,z-.04,z+.04,col=dark)
    g.box("white",-.48,.39,.393,.399,-.22,.22,col=(221,207,184))
    g.tube("wood",(.265,.42,-.17),(.366,.42,.156),.016,7,col=dark)
    save(root,"ushimo_tray",g)
    g=Mesh()
    for lo,hi,r in [(-.143,-.11,.083),(-.11,.031,.112),(.031,.064,.093),(.064,.104,.072),(.104,.126,.081)]:
        g.tube("white",(0.,lo,0.),(0.,hi,0.),r,16,col=(180,207,189))
    for y in (-.098,.023,.082):
        g.tube("quilt",(0.,y,0.),(0.,y+.013,0.),.114 if y<.04 else .075,16,col=(36,83,99))
    g.tube("wood",(0.,.125,0.),(0.,.128,0.),.056,16,col=(61,34,27))
    g.box("white",-.041,.041,-.076,.011,-.114,-.11)
    save(root,"ushimo_jar",g)
    g=Mesh()
    for y,r in [(-.05,.052),(-.026,.087),(0.,.107),(.028,.123)]:
        g.tube("wood",(0.,y,0.),(0.,y+.029,0.),r,16,col=(179,118,77))
    g.tube("white",(0.,.055,0.),(0.,.061,0.),.114,16,col=(229,204,153))
    save(root,"ushimo_bowl",g)
    g=Mesh()
    g.box("white",-.059,.059,-.013,.014,-.045,.045,faces="nsewtb")
    g.box("red",-.012,.012,-.015,.016,-.046,.046,col=(174,69,48),faces="nsewtb")
    save(root,"ushimo_packet",g)

    # The shutters are closed in S03. Line the back of this specific
    # room with paper panels and rails in front of the old plank wall.
    g=Mesh()
    g.box("timber",-4.,4.,0.,2.41,-.04,.012)
    for lo,hi in ((.055,.192),(.61,.67),(2.06,2.14),(2.32,2.42)):
        g.box("wood",-4.,4.,lo,hi,-.126,-.045,col=(109,67,43))
    for i in range(-4,4):
        g.box("paper",i+.045,i+.955,.68,2.053,-.078,-.04,col=(225,238,253))
        for k in (.25,.5,.75):
            g.box("wood",i+k-.011,i+k+.011,.68,2.06,-.108,-.079,col=dark)
        for y in (.86,1.098,1.34,1.58,1.82,1.92):
            g.box("wood",i+.034,i+.966,y,y+.022,-.125,-.095,col=dark)
    for i in range(-4,5):
        g.box("wood",i-.047,i+.047,.14,2.34,-.137,-.04,col=(107,68,42))
    save(root,"ushimo_shutters",g)
