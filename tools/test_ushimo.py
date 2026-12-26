"""Ushimo's house. Use one --engine case per process, in this order.

arrive decline refused help jar dose leavejar fringe later vigil join done studio full defer recruit stale recovered member membered guard party fresh
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import ushimo_house as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G100,G101,G710,G711,G712,G722,G723,G726,G727,G747,G748=64,G749,G752,G759,G769,G770=2,G771,G772,G1227=98"
AID = FLAGS.replace("=98","=352")+",G773,G1860,G1861,G1862,G1863,G1864"
FULL = "P132,P124,P123"
INTRO = ["wait 4690", CHECK]
DOOR = ["goto 54 21 7200","hold up 1010","untilmap M327 14400","wait 1420",CHECK]
MAN = ["goto 16.45 15 6100","face 19 15","wait 390",CHECK,"hold z 175"]
HELP = [*MAN,"until G1861 16700","wait 1210",CHECK]
JAR = ["goto 12 16.1 6500","face 12 18","wait 380",CHECK,"hold z 180","until G1862 13900","wait 1330",CHECK]
DOSE = [*MAN,"until G1863 18000","wait 1140",CHECK]
BED = ["goto 15.85 15.4 7300","face 16 17","wait 370",CHECK,"hold z 176"]
VIGIL = [*BED,"until G1864 13100","wait 1190",CHECK]
FINAL = [*MAN,"until G775 20000","wait 2310",CHECK]
OUTSIDE = ["goto 10 15.7 7600","hold down 1260","untilmap M323 15700","wait 2130",CHECK]

def run(case, steps, x=11, z=15, start="M327", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="", hour=13, lead="P102"):
    import playbot
    name = "ushimo_" + case
    target = Path("tmp") / ("ush_" + uuid.uuid4().hex + ".bin")
    args = ["ushimotrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"ushimosave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv="31", choice=choice, extra=args, quiet=True, hidden=True, secs=151)
    log = (OUT/name/"log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[USHIMO\] (.*)", log)]
    print(case, *rows, *re.findall(r"\[BEAT\] (.*)", log), sep="\n")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("NOT set", "NOT reached", "BOT threw ", "AN ERROR",
                                      "Exception in thread", "missing scene actor", "BOT STUCK", "runtime error"))
    if save:
        src = Path(playbot.TOOL)/target
        assert "[USHIMO-SAVE]" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert rows
    verify(case,rows,log)
    return rows, log


def reload_game(seed, case, steps, save=None, mid="M327", choice="0,0"):

    import playbot
    payload = (OUT / ("ushimo_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 5610", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank"], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


def engine(case):
    if case=="arrive":
        return run(case,[*INTRO,*DOOR,"shot ushimo_arrive_room"],54,19,"M323",save="G1860")
    if case=="fresh":
        return run(case,[*INTRO,*HELP,*JAR,*DOSE,*VIGIL,*FINAL])
    if case=="help":
        return reload_game("arrive",case,HELP,save="G1861")
    if case=="jar":
        return reload_game("help",case,JAR,save="G1862")
    if case=="leavejar":
        return reload_game("jar",case,[*OUTSIDE,*DOOR,*DOSE])
    if case=="fringe":
        return reload_game("jar",case,["goto 17.15 14.5 6100",*DOSE[1:]])
    if case=="dose":
        return reload_game("jar",case,DOSE,save="G1863")
    if case=="later":
        return reload_game("dose",case,[*BED,"wait 2900",CHECK,*OUTSIDE,*DOOR,*VIGIL],choice="1,0")
    if case=="vigil":
        return reload_game("dose",case,VIGIL,save="G1864")
    if case=="join":
        return reload_game("vigil",case,FINAL,save="G775")
    if case=="done":
        return reload_game("join",case,[*OUTSIDE,*DOOR])
    if case=="studio":
        return reload_game("decline",case,[*OUTSIDE,"goto 64 21 8400","hold up 1060",
                            "untilmap M328 17200","wait 1820",CHECK,"goto 15.8 14.2 7200","face 16 16",
                            "wait 500","hold z 163","until G776 17400","wait 2360",CHECK],choice="1")
    if case=="decline":
        return reload_game("arrive",case,[*MAN,"until G775 18300","untilmap M323 19000","wait 1970",CHECK,
                                          *DOOR],choice="1",save="G775")
    if case=="refused":
        return reload_game("decline",case,[*OUTSIDE,*DOOR])
    if case=="full":
        return run(case,[*INTRO,*FINAL],17,14,flags=AID,party=FULL,save="G775")
    if case=="defer":
        return reload_game("full",case,[*MAN,"wait 2470",CHECK,*OUTSIDE,*DOOR],choice="1")
    if case=="recruit":
        return reload_game("full",case,[*MAN,"wait 3270",CHECK,*OUTSIDE,*DOOR,*MAN,
                           "until G1354 9900","wait 1350",CHECK],choice="0,0")
    if case=="stale":
        # Old game saved G793 after the failed join. There are no new
        # sickroom flags in this save and the History award has been paid.
        flags=FLAGS.replace("=98","=99").replace("=64","=74")+",G773,G775,G793"
        return run(case,[*INTRO,*MAN,"until G1354 11900","wait 1760",CHECK],17,14,flags=flags,save="G775")
    if case=="recovered":
        return reload_game("stale",case,[*OUTSIDE,*DOOR])
    if case=="member":
        return run(case,[*INTRO,*FINAL],17,14,flags=AID,party="P134",save="G775")
    if case=="membered":
        return reload_game("member",case,[*OUTSIDE,*DOOR])
    if case=="party":
        return run(case,[*INTRO,*HELP,*JAR,*DOSE,*VIGIL,*FINAL],lead="P132",party="P102",flags=FLAGS+",G293=12,G294=3")
    if case=="guard":
        return run(case,[*INTRO,*FINAL],17,14,flags=AID.replace("=64","=-12"))
    raise ValueError(case)


def verify(case,rows,log):
    first,last=rows[0],rows[-1]
    targets=[("98","M327","5.5","7.5"),
             ("348","M327","9.5","7.5"), ("349","M327","6.0","9.0"),
             ("350","M327","9.5","7.5"), ("351","M327","8.0","8.5"),
             ("352","M327","9.5","7.5"), ("99","M328","8.0","8.0")]
    for row in rows:
        flag=row[1]
        n=6 if flag[6]=="1" else flag[:5].count("1")
        if case=="studio" and row is last:
            assert row[0]=="M328" and row[3:6]==["M333","45.0","13.0"],row
        else:
            assert tuple(row[2:6])==targets[n],row
        assert row[6]=="100" and row[8].count("P134")==int(flag[8]),row
        assert row[10:12]==(["12","3"] if case=="party" else ["0","0"]),row
        assert row[9]=="-31"*row[8].count("-"),row
        if row[0]=="M327":
            assert row[15][1]=="1" and int(row[15][2])==1-int(flag[8]),row
            if n!=6:
                assert row[15][3:]==("10" if n==2 else "00" if n==4 else "01"),row
    gave=case in ("join","full","member","guard","fresh","party")
    added=case in ("join","recruit","stale","guard","fresh","party")
    assert log.count("MSG : History +10%.")==int(gave)
    assert log.count("Seppun Ushimo joins the party.")==int(added)
    assert log.count("The party is full.")==int(case in ("full","recruit"))
    assert not re.search(r"ERROR[^\n]*13126",log)
    assert int(last[7])==(30 if case=="guard" else int(first[7])+10*gave)
    if case=="defer":
        assert "Not yet." in log and last[1]=="1111111000" and last[15]=="/1101"
    if case in ("refused","done","recovered","membered","defer"):
        assert "MSG " not in log and first[1:12]==last[1:12]
    if case in ("refused","done","recovered","membered","defer","decline","recruit","later","leavejar","studio"):
        assert "M323" in [r[0] for r in rows]
        assert last[0]==("M328" if case=="studio" else "M327")
    if case in ("arrive","fresh","party"):
        assert "Seppun Ushimo kneels beside her" in log
    if case=="arrive": assert last[1]=="1000000000"
    if case in ("decline","refused","studio"):
        assert last[1]=="1000001000" and last[8]=="-P102"
        if case=="decline":
            assert "[BEAT] bow" in log and "[BEAT] leave" in log
            assert rows[-2][13:15]==["27.0","10.0"]
    if case=="help": assert last[1]=="1100010000" and "[BEAT] listen" in log
    if case=="jar":
        assert last[1]=="1110010000"
        assert all("[BEAT] "+k in log for k in ("take","sniff","count"))
    if case in ("dose","leavejar","fringe"):
        assert last[1]=="1111010000"
        assert all("[BEAT] "+k in log for k in ("measure","show","sip"))
    if case in ("later","vigil"):
        assert last[1]=="1111110000"
        assert "[BEAT] vigil" in log and "[BEAT] sleep" in log
        assert .333<=float(last[12])-float(rows[-2][12])<.37
        if case=="later":
            assert "Come back later." in log
            assert all(r[1]=="1111010000" for r in rows[:-1])
            assert float(rows[-2][12])-float(first[12])<.14
    if case=="guard":
        assert last[1]=="1111111111" and "The World That Should Not Be" in log
    if case=="full":
        assert last[1]=="1111111000" and last[8]=="-P102-P132-P124-P123"
        assert last[15]=="/1101"
    if case=="recruit":
        assert all(r[1]=="1111111000" for r in rows[:-1])
        assert last[1]=="1111111110" and last[8]=="-P102-P132-P124-P134"
    if case=="party": assert last[8]=="-P132-P102-P134"
    if case=="member": assert first[8]=="-P102-P134" and first[15]=="/1001"
    if case in ("join","done","member","membered","fresh","party"):
        assert last[1]=="1111111110" and last[15]=="/1000"
    if case in ("stale","recovered"):
        assert last[1]=="0000011110" and last[15]=="/1000"
        if case=="stale": assert first[1]=="0000011100"


def commands(obj):
    if isinstance(obj, list):
        for v in obj:
            yield from commands(v)
    if isinstance(obj, dict):
        if "cmd" in obj:
            yield obj
        for v in obj.values():
            yield from commands(v)


class SickroomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world=json.loads((PROJECT/"data/map.json").read_bytes())["M327"]
        cls.e=cls.world["event"]
        cls.var=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_rebuild(self):
        import gen_maps
        import stage_quests
        _,ev=gen_maps.make("M327")
        stage_quests.retain_coast("M327",ev.ev,self.world)
        m={"M327":{"event":ev.ev}}
        v=deepcopy(self.var)
        story.apply(m,v)
        story.apply(m,v)
        self.assertEqual(v,self.var)
        for n in (3,4,5,80,81):
            key=f"#{n}#"
            self.assertEqual(ev.ev[key],self.e[key])
        self.assertEqual(stage_quests.STEPS[98:103],story.OBJECTIVES)
        with self.assertRaises(ValueError):
            story.apply(m,{"G1863":{"name":"other"}})
        with self.assertRaises(ValueError):
            story.retain({"#80#":{}},self.world)

    def test_choice_and_stages(self):
        man=self.e["#81#"]["page"]
        start=self.e["#5#"]["page"][1]
        self.assertEqual(start["trigger"],6)
        self.assertNotIn(story.setv("G775"),list(commands(start)))
        options=man[0]["cmdblock"][-1]["cmdblocks"]
        yes,no=options
        self.assertIn(story.setv("G773"),yes)
        self.assertNotIn(story.setv("G775"),yes)
        self.assertNotIn(story.setv("G773"),no)
        self.assertEqual(no[-1]["dest"]["mapid"],"M323")
        self.assertEqual(no[-1]["dest"]["pos"][::2],[27,10])
        for end in (no,man[2]["cmdblock"]):
            self.assertIn(story.setv("G775"),end)
            self.assertEqual([q["rvar"] for q in end if q.get("lvar")=="G1227"],[99])
        jar=self.e["#80#"]["page"][0]
        stay=self.e["#3#"]["page"][1]
        for i,page in enumerate((start,man[0],jar,man[1],stay)):
            self.assertIn(story.flag("G775",False),page["reqs"])
            self.assertIn(story.flag(f"G{1860+i}",False),page["reqs"])
            if i:
                self.assertIn(story.flag(f"G{1859+i}"),page["reqs"])
            self.assertIn(story.setv(f"G{1860+i}"),list(commands(page)))
        self.assertEqual(stay["cmdblock"][0]["cmdblocks"][1],[])
        self.assertEqual(str(stay).count("c.setTotal"),1)

    def test_payout_and_recovery(self):
        finish,recovery=self.e["#81#"]["page"][2:]
        self.assertIn(story.flag("G1864"),finish["reqs"])
        self.assertIn(story.flag("G775",False),finish["reqs"])
        self.assertEqual(recovery["reqs"],story.WAITING)
        self.assertNotIn("G793",str(recovery["reqs"]))
        self.assertIn(story.flag("G1354",False),self.e["#4#"]["reqs0"])
        self.assertNotIn("G748",str(recovery))
        for page in (finish,recovery):
            self.assertIn("partyCap()",str(page))
            self.assertIn('p.dataid=="P134"',str(page))
            members=[c for c in commands(page) if c["cmd"]=="cmd_memberop"]
            self.assertEqual([(c["op"],c["playerid"]) for c in members],[(0,"P134")])
        ops=[c for c in commands(self.e) if c.get("lvar")=="G748"]
        self.assertEqual([(o["op"],o["rvar"]) for o in ops],[("+=",10),("=",30)])
        self.assertIn(story.setv("G787"),list(commands(finish)))
        self.assertEqual(list(commands(self.e)).count(story.setv("G775")),2)


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
