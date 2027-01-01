"""Verify the indoor reaction during the same visits as test_second_report.py --indoor.

For an archived visit run this file with --verify scouts_LABEL_wound etc.
The legacy Miya control intentionally starts with an old count of one despite
the three prerequisite clue flags. No normal visit is expected to do that.
"""
import json
import math
import re
import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
ROUTES={"altar":("M243",6),"wound":("M245",5),"duel":("M245",7),
        "dinner":("M245",7),"legacy":("M246",3),"cut":("M245",7),
        "hallcut":("M245",5),"hallmute":("M245",5)}
TIMES="wake421 wake1063 steps315 steps990 steps1713".split()


def visits(seq):
    for n,c in enumerate(seq):
        if c.get("cmd")=="cmd_if" and c.get("reqs")==[
                {"lvar":"G453","op":"==","rvar":2},{"lvar":"G454","op":"==","rvar":False}]:
            yield seq[:n],c["cmdblocks"][0]
        for arm in c.get("cmdblocks",()):
            yield from visits(arm)


class ThresholdTests(unittest.TestCase):
    def test_indoor_only_between_clue_and_report(self):
        from pack_voices import key
        import second_report as scout
        rooms=json.loads(MAP.read_bytes())
        original={mid:scout.original(rooms[mid],mid) for mid in scout.SITES}
        trial=deepcopy(original)
        scout.stage(trial)
        once=deepcopy(trial)
        scout.stage(trial)
        self.assertEqual(trial,once)
        totals=[]
        for mid,ids in scout.SITES.items():
            self.assertEqual(scout.original(trial[mid],mid),original[mid])
            for i in ids:
                cs=trial[mid]["event"][f"#{i}#"]["page"][0 if mid=="M245" else 1]["cmdblock"]
                found=list(visits(cs))
                self.assertEqual(len(found),2 if (mid,i)==("M245",7) else 1)
                for pre,branch in found:
                    adds=[(c["op"],c["rvar"]) for c in pre if c.get("lvar")=="G453"]
                    self.assertEqual(adds,[("+=",1)])
                    self.assertEqual((branch[0]["lvar"],branch[0]["op"],branch[0]["rvar"]),("G454","=",True))
                    indoor=[j for j,c in enumerate(branch) if c.get("code","").startswith(scout.INSIDE)]
                    totals.append(len(indoor))
                    if mid=="M242":
                        self.assertFalse(indoor)
                    else:
                        wake,steps,end=indoor
                        self.assertEqual([wake,steps,end],[wake,wake+1,wake+2])
                        self.assertEqual([branch[x]["code"] for x in indoor],
                            [scout.INSIDE+'"'+k+'");' for k in ("wake","steps","end")])
                        self.assertEqual(branch[end+1]["code"],scout.OUTSIDE+'"ride");')
                    self.assertEqual([key(c.get("name",""),c["text"]) for c in branch if "text" in c],
                                     ["-887368593","-2005364159"])
        self.assertEqual(sorted(totals),[0,0,3,3,3,3,3])

    def test_haruki_unarmed_on_stand_and_walk(self):
        import human_fit as fit
        src=(ROOT/"_tools/rpgcobo-tool/project/plugin/rokugan/RokuganHearScouts.sk").read_text()
        self.assertIn('if(role!="haruki")return;',src)
        self.assertIn('"/resource/native_chara/motion_fist.mot"',src)
        for frame in range(16):
            bare=fit.frame("native_chara/motion_fist",frame)
            staff=fit.frame("native_chara/motion_pole",frame)
            self.assertLess(abs(bare["handN"][3,1]-bare["handF"][3,1]),2.)
            self.assertGreater(staff["handN"][3,1]-bare["handN"][3,1],14.)

    def test_door_floor_and_spacing(self):
        import human_fit as fit
        import numpy as np
        for mid in (243,245,246):
            for name in (f"m{mid}_rs1_room",f"mini_room_m{mid}"):
                room=fit.mesh("native_environment/"+name)[0]
                a,b,c=room.points[np.concatenate(room.faces)].transpose(1,0,2)
                d,e=b-a,c-a
                det=d[:,0]*e[:,2]-e[:,0]*d[:,2]
                valid=np.abs(det)>1.e-8
                denom=np.where(valid,det,1.)
                for ms in range(0,1840,23):
                    group=[]
                    for rank in range(3):
                        u=min(1.,max(0.,(ms-124*rank)/1519.))
                        x,z=3.75+(.195+.104*(1.-u))*rank,6.938+.632*rank-1.368*u
                        dx,dz=x-a[:,0],z-a[:,2]
                        s=(dx*e[:,2]-dz*e[:,0])/denom
                        t=(dz*d[:,0]-dx*d[:,2])/denom
                        hit=valid&(s>=0)&(t>=0)&(s+t<=1)
                        heights=(a[:,1]+d[:,1]*s+e[:,1]*t)[hit]
                        if name.startswith("mini"):
                            self.assertLessEqual(max(heights,default=0.),1.)
                        else:
                            self.assertAlmostEqual(max(heights),1.,places=5)
                        for other in group:
                            self.assertGreater(math.dist((x,z),other),.64)
                        group.append((x,z))


def verify(tag):
    path=ROOT/"_art/preview/bot"/tag
    data=(path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in data and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT reached|Forest (?:field|cast) unavailable",data)
    mode=tag.rsplit("_",1)[1]
    room,event=ROUTES[mode]
    entry=re.findall(r"^\[THRESHOLD-START\] T(\S+) L(\S+) M(\d)$",data,re.M)
    assert len(entry)==1,entry
    team,level,mute=entry[0]
    assert (mute=="1")==(mode=="hallmute")
    expected=TIMES[:1] if mode=="hallcut" else TIMES
    rows=re.findall(r"^\[THRESHOLD\] (.+)$",data,re.M)
    assert [row.split()[0] for row in rows]==expected,rows
    states=set()
    beats=[]
    for row in rows:
        key,place,owner,g,x,z,group,ijako,haruki,body,skin,ax,ay,az,sound,muted=row.split()
        assert (place,owner,group,body,skin)==(room,"D"+str(event),"T"+team,"B1","Rtrav_shizue"),row
        assert g[:3]=="G21" and ijako=="J"+g[-1],row
        assert haruki==("F1" if "P104" in team.split(",") else "F0")
        assert (path/(tag+"_hall_"+key+".png")).stat().st_size>4096
        states.add((g,x,z))
        if key=="steps1713":
            assert abs(float(ax)-3.75)<.002 and abs(float(az)-5.57)<.002 and abs(float(ay)-1.)<.005
        beats.append(float(sound[1:]))
        if mute=="1":assert muted=="M1" and beats[-1]==0.
        elif muted=="M0":assert beats[-1]>0.,row
    assert len(states)==1
    if len(beats)>1:assert len(set(beats[1:]))==1,beats
    assert ("[THRESHOLD-CUT] H0 O0 V1" in data)==(mode=="hallcut")
    assert "[THRESHOLD-EXIT] V0 H0 P0 T"+team+" L"+level+"\n" in data
    g,x,z=states.pop()
    assert f"[THRESHOLD-END] {room} {g} {x} {z} T{team} B1 L{level}\n" in data
    assert data.count("MSG : Scouts ride in through the gate.")==1
    assert data.count("MSG Akodo Ukita: Crane banners. Three ri. Watching, not moving.")==1
    print(tag,room,event,team,g,x,z,"contacts",beats)


if __name__=="__main__":
    if sys.argv[1:2]==["--verify"]:
        for name in sys.argv[2:]:verify(name)
    else:unittest.main()
