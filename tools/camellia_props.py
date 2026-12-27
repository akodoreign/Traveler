"""A blanket, book and dawn lantern. Three articulated coastal wolves."""
from math import cos, pi, sin

from borders.mesh import Mesh
from court_frames import save, PROJECT, GOLD, BRONZE, RED
from petition_props import INK, IVORY
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from quarry_motion import blend
from ushimo_motion import hands
import numpy as np

PLUM=(146,23,30)
BLACK=(15,16,24)
FUR=(((237,234,228),(170,186,194),(255,253,234)),
     ((44,49,60),(17,20,30),(113,118,134)),
     ((207,107,67),(144,51,46),(255,213,150)))


def skin(m,sections,col,vertical=False,k=16):
    """Continuous cross-sections on the body's long axis."""
    points=[]
    faces=[]
    tint=[]
    for j,(z,x,y,w,h) in enumerate(sections):
        for i in range(k):
            a=i*2*pi/k
            px=x+w*cos(a)
            py=y+h*sin(a)
            points.append((px,z,py) if vertical else (px,py,z))
            tint.append(col if not callable(col) else col(j,cos(a),sin(a)))
            if j:
                u=(j-1)*k+i
                v=(j-1)*k+(i+1)%k
                for tri in ((u,v,v+k),(u,v+k,u+k)):
                    faces.append(tri[::-1] if vertical else tri)
    m.tris("ink",points,faces,[(0,0)]*len(points),col=tint)


def tuft(m,p,delta,r,c):
    x,y,z=p
    dx,dy,dz=delta
    skin(m,[(y+dy*u,x+dx*u,z+dz*u,r*s,.73*r*s)
            for u,s in sorted(((0.,.82),(.29,1.),(1.,.005)),key=lambda q:q[0]*dy)],c,True,7)


def coat(i):
    main,shade,light=FUR[i]
    torso,head,fore,hind=Mesh(),Mesh(),Mesh(),Mesh()
    skin(torso,[(z,0.,y,w,h) for z,y,w,h in [
        (-1.22,.18,.003,.003),(-1.16,.21,.053,.064),(-1.03,.28,.093,.093),(-.86,.46,.116,.105),
        (-.69,.65,.106,.111),(-.52,.73,.092,.12),(-.45,.704,.18,.196),(-.31,.679,.224,.247),
        (-.16,.715,.187,.2),(.04,.679,.206,.245),(.256,.664,.225,.294),
        (.37,.691,.243,.307),(.49,.755,.21,.244),(.55,.79,.118,.163),(.58,.83,.003,.003)]],
        lambda j,x,y:shade if j<2 or y>.56 else light if y<-.53 else main)
    for s in (-1,1):
        for j in range(4):
            tuft(torso,(.15*s,.677,.41-.076*j),(.064*s,-.23+.014*j,-.19),.077,main if j else light)
        for j in range(3):
            tuft(torso,(.112*s,.69,-.291-.037*j),(.026*s,-.182,-.24),.084,main)
    # Pivot at the shoulders. A long muzzle and ears stay legible from above.
    skin(head,[(z,0.,y,w,h) for z,y,w,h in [
        (-.218,.09,.001,.001),(-.146,.094,.156,.179),(-.027,.121,.209,.235),
        (.14,.15,.191,.211),(.244,.185,.172,.181),(.35,.199,.155,.155),
        (.458,.177,.126,.139),(.50,.168,.101,.089),(.65,.16,.068,.06),(.691,.163,.015,.036)]],
        lambda j,x,y:shade if y>.53 and j<7 else light if y<-.19 else main)
    for s in (-1,1):
        skin(head,[(.202,.1*s,.318,.068,.07),(.317,.103*s,.297,.073,.074),
                   (.449,.128*s,.235,.006,.003)],shade,True,8)
        head.quad("ink",[(s*x,y,z) for x,y,z in [
            (.061,.313,.356),(.135,.312,.367),(.124,.4,.286),(.115,.397,.288)]][::s],
            col=(168,86,74) if i!=1 else (82,47,48))
        for j in range(3):
            tuft(head,((.11+j*.011)*s,.217,.35-.072*j),(.089*s,-.155,-.156),.075,light if not j else main)
        head.tube("ink",(.095*s,.208,.451),(.106*s,.217,.491),.036,9,col=BLACK)
        head.tube("ink",(.101*s,.216,.489),(.106*s,.219,.497),.016,9,col=(247,172,46))
        head.tube("ink",(.064*s,.131,.66),(.085*s,.121,.512),.013,7,col=BLACK)
    skin(head,[(.641,0.,.174,.06,.041),(.689,0.,.179,.056,.036),(.702,0.,.175,.002,.002)],BLACK)
    for limb,rear in ((fore,False),(hind,True)):
        skin(limb,[(y-.67,0.,z if rear else w,r,r*d) for y,z,w,r,d in [
            (.001,-.033,.035,.046,1.5),(.025,-.021,.032,.065,1.52),(.081,-.043,.011,.055,1.54),
            (.133,-.075,-.019,.039,1.09),(.268,-.115,-.024,.043,1.21),
            (.427,.013,-.06,.061,1.17),(.507,.049,-.044,.074,1.71),
            (.639,.019,-.013,.089,1.69),(.766,.011,.002,.059,1.57),(.831,0.,0.,.001,1.)]],
            lambda j,x,y:light if j<4 else main,True,11)
    return dict(body=torso,head=head,fore=fore,hind=hind)


def book():
    g=Mesh()
    g.box("ink",-.22,.22,-.024,-.011,-.155,.155,col=(52,61,95),faces="nsewtb")
    # Keep the page, ink and petal on separate 1/128 m grid planes. Smaller
    # offsets collapse during export and leave the opened book looking blank.
    for s in (-1,1):
        x=s*.106
        g.box("ink",x-.102,x+.102,-.01,.016,-.142,.142,col=IVORY)
        for i in range(5):
            u=x-.074+.035*i
            for j in range(6-(i%3)):
                v=-.113+j*.038
                color=INK if i!=4 else PLUM
                g.box("ink",u,u+.009,.016,.023,v,v+.021,col=color,faces="t")
                if (i+j)%3:
                    g.box("ink",u+.009,u+.018,.016,.023,v+.006,v+.014,col=color,faces="t")
    # The two lobes of one folded camellia petal meet at the central vein.
    for s in (-1,1):
        vein=[(.126,.032,-.133),(.102,.032,-.084),(.080,.032,-.036),
              (.062,.032,.003),(.048,.032,.031)]
        edge=[(.126+.012*s,.039,-.130+.006*s),
              (.102+.037*s,.039,-.084+.018*s),
              (.080+.056*s,.047,-.036+.028*s),
              (.062+.053*s,.047,.003+.026*s),
              (.039+.026*s,.039,.049+.013*s)]
        tint=(166,26,47) if s==1 else (221,54,67)
        for j in range(4):
            a=[vein[j],vein[j+1],edge[j+1],edge[j]]
            for order in (a,a[::-1]): g.quad("ink",order,col=tint)
    return g


def blanket():
    g=Mesh()
    ink=(50,65,92)
    for i,(y,z,w,d) in enumerate(((-.115,-.053,.325,.179),(-.087,-.051,.319,.178),
                                 (-.05,-.052,.307,.177),(.24,-.012,.297,.193),
                                 (.43,.026,.282,.167),(.498,.035,.19,.125),(.511,.052,.103,.093))):
        strip=[]
        for j in range(43):
            a=.51+(2*pi-1.02)*j/42
            fold=.009*cos(a*12.)
            strip.append(((w+fold)*sin(a),y+.033*cos(a),(d+fold)*cos(a)+z))
        if i:
            for j in range(42):
                ring=[last[j],last[j+1],strip[j+1],strip[j]]
                col=ink if i in (1,6) or j in (0,41) else GOLD if i==2 else (220,210,172)
                for order in (ring,ring[::-1]): g.quad("ink",order,col=col)
        last=strip
    return g


def lantern():
    g=Mesh()
    def post(y,a,b,h,c):
        g.box("ink",-a,a,y,y+h,-b,b,col=c,faces="nsewtb")
    for y,w,h,c in [(0,.16,.091,INK),(.091,.053,.48,BRONZE),(.57,.169,.064,INK),
                    (.634,.139,.255,(254,202,93)),(.889,.211,.054,INK),(.944,.147,.062,RED),(1.006,.08,.067,BRONZE)]:
        post(y,w,w,h,c)
    for s in (-.134,.134):
        for t in (-.134,.134):g.box("ink",s-.01,s+.01,.63,.886,t-.01,t+.01,col=INK)
    return g


def poses(parts):
    """Standing on the same plane, one offers and the other opens the cover."""
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for t in range(120):
        act=t//40
        u=smooth(t%40,1,32)
        world,aim={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            bend=0.
            if name=="spine": bend=(-.092,-.095,-.09)[act]*u
            if name=="head": bend=(-.2,-.24,-.25)[act]*u
            if bend:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),bend)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                # Shoulder to wrist. The first two hands share the book
                # half way across the gap. Hayato studies the register.
                start=np.array([(18.,67.,10.*side),(6.,49.,17.*side),(11.,63.,9.*side)][act])
                dest=[(25.,73.,9.*side),(23.,73.,10.*side),(16.,74.,10.*side)][act]
                fraction=u
                hands(b,named,shoulder,start+(np.array(dest)-start)*fraction,aim)
            if name in aim:
                local=aim[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return rows


if __name__=="__main__":
    root=PROJECT/"resource/native_environment"
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"camellia_offer.mot",motion_bytes(parts,poses(parts)))
    for i in range(3):
        for part,g in coat(i).items(): save(root,f"camellia_{i}{part}",g)
    for key,g in (("book",book()),("lantern",lantern()),("blanket",blanket())):
        save(root,"camellia_"+key,g)
