"""Tests for the Wall return.

Run --engine rescue, resume, alone, orders, grille, dawn in separate processes.
Resume loads the private save from rescue. Orders checks the former G255
handoff with Ryoichi in the party, using the v204 test save when present.
"""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import wall_return as gate

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G054,G216,G240,G249,G254,G2511,G1227=214"
FROM_CASE=["goto 36 36 5300","talkto 35 33","until G255 17000","wait 1500",CHECK]
READ=["goto 43 34 7000","talkto 46 36","until G1929 19000","wait 1100",CHECK]
ROAD=["goto 39 30 5800", "goto 30 26 6500","goto 16 26 9000", "talkto 13 26",
      "untilmap M504 20000", "wait 1200",CHECK]


def commands(obj):
    if isinstance(obj,list):
        for child in obj:
            yield from commands(child)
    elif isinstance(obj,dict):
        if "cmd" in obj:
            yield obj
        for child in obj.values():
            yield from commands(child)


class WallReturn(unittest.TestCase):
    def assertPackedModel(self,folder,model):
        import human_fit
        stem=f"resource/{folder}/{model}"
        _,entries=human_fit.packs()
        for ext in (".pm",".mdl"):
            self.assertIn(stem+ext,entries)
        self.assertIn(f'modeldata = "{model}.mdl"'.encode(),human_fit.read(stem+".pm"))
        self.assertEqual(human_fit.read(stem+".mdl")[:4],b"SMDL")

    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.road=cls.maps["M101"]["event"]

    def test_build_twice(self):
        import gen_maps
        from copy import deepcopy
        for fresh in (False,True):
            road=gen_maps.make("M101")[1].ev if fresh else deepcopy(self.road)
            maps={"M101":{"event":road}}
            flags={}
            gate.apply(maps,flags)
            first=deepcopy(maps)
            gate.apply(maps,flags)
            self.assertEqual(maps,first)
            self.assertTrue(all(flag["defval"] is False for flag in flags.values()))
            self.assertEqual(set(flags),set(gate.FLAGS))
            for i in range(194,202):
                self.assertEqual(self.road[f"#{i}#"],road[f"#{i}#"])
            self.assertEqual(sum("The Champion's orders" in str(e) for e in road.values()),2)
            self.assertEqual(sum("Lady Kuhime's palanquin" in str(e) for e in road.values()),2)
            self.assertNotIn("Lady Mutsuye's dearest friend.",str(road))
            if not fresh:
                self.assertEqual(self.road,road)

    def test_gate_scenes_match_clean_build(self):
        import shutil
        import tempfile
        from unittest.mock import patch
        import gen_maps as gm
        import wall_dawn,wall_letter

        # Run the upstream story passes in a scratch directory so the
        # generated HUD and objective registry never touch the checkout.
        rooms={mid:{"name":r.get("name","")} for mid,r in self.maps.items() if isinstance(r,dict)}
        events=gm.make("M101")[1].ev
        rooms["M101"]["event"]=events
        self.assertNotIn("#159#",events)
        with tempfile.TemporaryDirectory() as td,patch.object(gm,"PROJ",td),patch.object(gm,"HERE",td):
            Path(td,"plugin","rokugan").mkdir(parents=True)
            shutil.copy(ROOT/"tools/_objectives.json",td)
            gm.ladder_hint_pass(rooms)
            gm.chapter_end_pass(rooms)
            gm.objective_pass(rooms)
        wall={"M101":rooms["M101"]}
        gate.apply(wall,{})
        for _ in range(2):
            wall_dawn.stage(wall)
            wall_letter.stage(wall)
            for key,index in (("#10#",1),("#505#",1),("#10#",2),("#505#",2),("#502#",1),("#31#",0)):
                with self.subTest(key=key):
                    event=wall["M101"]["event"][key]
                    self.assertEqual(event["pos"],self.road[key]["pos"])
                    self.assertEqual(event["page"][index],self.road[key]["page"][index])

    def test_dawn_save_includes_gate_unlock(self):
        import gen_maps
        for road in (self.road, gen_maps.make("M101")[1].ev):
            dawn, = [e for e in road.values() if "G1665" in str(e)]
            block = dawn["page"][1]["cmdblock"][0]["cmdblocks"][0]
            self.assertEqual(block[0], gate.setv("G1665"))
            self.assertEqual(block[-2], gate.setv("G240"))
            self.assertEqual(block[-1].get("key"), "menu_save")
            self.assertEqual([c["num"] for c in block if c.get("itemid") == "I130"], [5])

    def test_gate_and_optional_rescue(self):
        trigger=self.road["#14#"]["page"][1]
        self.assertEqual(trigger["trigger"],6)
        self.assertIn(gate.flag("G1927",False),trigger["reqs"])
        self.assertIn(gate.flag("G254",False),self.road["#13#"]["page"][0]["reqs"])
        gate_open=self.road["#160#"]["reqs0"]
        self.assertEqual(gate_open,[gate.flag("G240"),gate.flag("G255",False)])
        guard=self.road["#197#"]
        self.assertIn(gate.flag("G248"),guard["page"][0]["reqs"])
        scene=list(commands(trigger))
        branch,=[c for c in scene if c.get("reqs")==[gate.flag("G248")]]
        self.assertIn(gate.setv("G1930"),branch["cmdblocks"][0])
        self.assertIn("...Uncle?",str(branch))
        self.assertNotIn(gate.setv("G255"),scene)
        self.assertEqual([self.road[f"#{n}#"]["mdlid"] for n in (194,195,196,197,198,199,200,201)],
                         ["EP386","EP387","EP302","EP334","EP346","EP347","EP387","EP387"])

    def test_messenger_cast(self):
        heads=json.loads((PROJECT/"resource/native_human/index.json").read_bytes())
        self.assertEqual(heads["side_h_archer"]["base"],"shared_male")
        self.assertEqual(heads["side_craneguard"]["base"],"shared_male")
        self.assertEqual(heads["side_craneguard"]["face"],"side_craneguard_modelled_portrait_face")
        self.assertPackedModel("native_human",heads["side_craneguard"]["face"])
        self.assertEqual(self.road["#85#"]["mdlid"],"EP393")
        self.assertEqual(self.road["#42#"]["mdlid"],"EP387")

    def test_case_handoff_and_completion(self):
        offer=self.road["#194#"]["page"][1]["cmdblock"]
        self.assertIn(gate.CASE,offer)
        keep=next(i for i,c in enumerate(offer) if c.get("text")=="Keep it.")
        self.assertLess(offer.index(gate.setv("G1931")),keep)
        self.assertLess(keep,offer.index(gate.setv("G1931",False)))
        self.assertEqual([c["text"] for c in offer if c.get("name")=="Hiruma Kage"],[
            "Keep it.","No. I'll keep it. Someone of rank should carry it.","You'll walk beside me when we use it."])
        release=list(commands(self.road["#195#"]))
        self.assertEqual([c["playerid"] for c in release if c["cmd"]=="cmd_memberop"],["P122","P125"])
        self.assertEqual(release.count(gate.setv("G255")),1)
        self.assertTrue(any(c.get("lvar")=="G1227" and c.get("rvar")==215 for c in release))
        self.assertEqual([c for c in commands(self.road) if c==gate.setv("G255")],[gate.setv("G255")])

    def test_ryoichi_and_stand_in(self):
        for n,travelling in ((15,False),(506,True)):
            host=self.road[f"#{n}#"]
            self.assertIn(gate.flag("G1341",travelling),host["reqs0"])
            self.assertEqual(host["pos"][::2],[46,36])
            notice=host["page"][1]
            self.assertIn(gate.flag("G1929",False),notice["reqs"])
            yes,no=notice["cmdblock"][0]["cmdblocks"]
            self.assertFalse(no)
            self.assertEqual([c.get("name") for c in yes if c.get("name")],[
                "Hiruma messenger","Hiruma Natsuko","Hiruma messenger"])
            self.assertIn(gate.setv("G1929"),yes)
            self.assertNotIn(gate.setv("G270"),yes)
            self.assertIn(gate.obj(293),yes)
        yes,no=self.road["#201#"]["page"][0]["cmdblock"][0]["cmdblocks"]
        self.assertFalse(no)
        self.assertEqual(yes[-2],gate.setv("G270"))
        self.assertEqual(yes[-1]["dest"],{"mapid":"M504","pos":[31.5,None,29.,0.]})

    def test_marker_lock_and_models(self):
        plugin=PROJECT/"plugin/rokugan"
        self.assertIn(gate.MARKER,(plugin/"RokuganMarker.sk").read_text(encoding="utf8"))
        registry=json.loads((ROOT/"tools/_objectives.json").read_bytes())
        self.assertEqual(registry[290:293],list(gate.OBJECTIVES))
        s=(plugin/"RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertIn('["M504", 6.5, 13.0, 0.5, 1.0, [["G255", "==", true], ["G270", "==", false], ["G1929", "==", true]]]',s)
        env=PROJECT/"resource/native_environment"
        door,=json.loads((env/"index.json").read_bytes())["M101"]["portcullises"]
        self.assertEqual((door["event"],door["width"],door["lift"]),(160,7,3.49))
        for model in (door["model"],"kaiu_map_tube","kaiu_fallen_yari","kaiu_scout_cloak"):
            self.assertPackedModel("native_environment",model)


def run(case,steps,choices,flags=FLAGS,x=39,z=43,party="",extra=None,start="M101"):
    import playbot
    name="gate_"+case
    _,late=playbot._launch(name,start,x,z,steps+["wait 720"],choice=choices,vars_=flags,party=party,
                           lead="P100",lv="34",extra=["clock 18.2"]+(extra or []),
                           quiet=True,hidden=True,secs=160)
    log=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[GATE\] (.*)", log)]
    print(case,*rows,sep="\n")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ",
                                      "BOT STUCK","missing scene actor"))
    assert not re.search(r"\[COURIER\] #\d+ 0",log)
    return log,rows


def rescue():
    import playbot
    path=Path("tmp")/("return_"+uuid.uuid4().hex+".bin")
    steps=["wait 1140","shot gate_rescue_welcome","wait 1550","shot gate_rescue_guard",
           "until G1927 12000","wait 700",CHECK,"shot gate_rescue_yari",
           "goto 39 39 5800","talkto 37 39","until G1931 8500","wait 225",CHECK,"shot gate_rescue_tube",
           "until G1928 12000","wait 1220",CHECK,"shot gate_rescue_kept",
           "goto 40 35 7300","goto 60 29 9700","goto 60 32 5500","untilmap M111 10000","wait 1250",CHECK,
           "goto 27 7 9800","untilmap M101 12000","wait 1180",CHECK]
    log,rows=run("rescue",steps,"0,0",FLAGS+",G248",party="P100,P122,P125",extra=["gatestate "+path.as_posix()])
    assert "[WALL] saved map case" in log
    src=Path(playbot.TOOL)/path
    (ROOT/"_art/preview/bot/gate_rescue/state.bin").write_bytes(src.read_bytes())
    src.unlink()
    assert rows[0][:7]==["M101","101000","-P100-P122-P125","291","M101","18.5","19.5"]
    assert [r[0] for r in rows]==["M101","M101","M111","M101"]
    assert all(r[1:7]==["111000","-P100-P122-P125","292","M101","17.5","16.5"] for r in rows[1:])
    assert all(18.2<=float(r[7])<18.8 for r in rows)
    assert "#195=side_h_archer" in log and "side_veteran" in log and "side_kage_ch3" in log
    assert "[COURIER] #195 1" in log
    assert "fallen 1.00 cloak 1" in log and log.count("Sentry: ...Uncle?")==1
    assert log.index("Hiruma Kage: Keep it.")<log.index("Hiruma Kage: No. I'll keep it.")


def alone():
    steps=["until G1927 11000","wait 800",CHECK,"shot gate_alone_gate",
           "goto 39 39 6300","talkto 37 39","until G1928 12500","wait 800",CHECK,
           *FROM_CASE,"shot gate_alone_courier","goto 43 34 7200","talkto 46 36","wait 1550",CHECK,
           *READ,*ROAD]
    log,rows=run("alone",steps,"1,0,0,0",party="P100,P122")
    assert [r[1] for r in rows]==["100000","110000","110100","110100","110110","110111"]
    assert not any(x in log for x in ("...Uncle?", "side_veteran", "cloak 1"))
    assert "CHOICE 1: Not yet." in log and log.count("The Champion's orders")==1
    assert rows[0][2]=="-P100-P122" and rows[-1][:4]==["M504","110111","-P100","181"]


def reload_game(seed,case,steps,choices):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("gate_"+seed)/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        log,rows=run(case,["untilmap M101 28000","wait 2500",CHECK]+steps,
                     choices,"G000",17,11,extra=[f"loadsave {slot}"],start="M903")
        assert "LOADSAVE done on M101" in log
        return log,rows
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()


def resume():
    log,rows=reload_game("rescue","resume",[
        "shot gate_resume_kage",*FROM_CASE,"shot gate_resume_news",*READ,*ROAD],"0,0")
    assert rows[0][:7]==["M101","111000","-P100-P122-P125","292","M101","17.5","16.5"]
    assert "Keep it." not in log and "...Uncle?" not in log
    assert rows[1][:7]==["M101","111100","-P100","215","M101","23.0","18.0"]
    assert rows[-1][:4]==["M504","111111","-P100","181"]


def orders():
    # A pre-conversion save stopped at the party-member variant of Ryoichi.
    # Retain a fixture-free replay of the same flags on other worktrees.
    steps=["shot gate_orders_contact",*READ,
           "goto 39 30 5800","goto 30 26 7000","goto 16 26 8000","shot gate_orders_west",
           "talkto 13 26","wait 1450",CHECK,"goto 23 26 6500","goto 24 32 5500",
           "untilmap M110 14000","wait 1220",CHECK,"goto 21 7 9300","untilmap M101 13500",
           "wait 1240",CHECK,"goto 22 26 6200","goto 16 26 7100","talkto 13 26",
           "untilmap M504 16000","wait 1250",CHECK]
    if (ROOT/"_art/preview/bot/gate_old/state.bin").is_file():
        log,rows=reload_game("old","orders",steps,"0,1,0,0")
    else:
        log,rows=run("orders",["wait 1400",CHECK]+steps,"0,1,0,0",
                     FLAGS.replace("214","215")+",G255,G1341",43,36,party="P100,P121")
    assert rows[0][:7]==["M101","000100","-P100-P121","215","M101","23.0","18.0"]
    assert "#200=side_h_archer 23.0/18.0" in log
    assert "#201=side_h_archer" in log
    assert "[COURIER] #200 1" in log and "[COURIER] #201 1" in log
    assert log.count("The Champion's orders")==1 and "CHOICE 1: Not yet." in log
    assert [r[0] for r in rows]==["M101","M101","M101","M110","M101","M504"]
    assert all(r[1:7]==["000110","-P100-P121","293","M101","6.5","13.0"] for r in rows[1:-1])
    assert rows[-1][:4]==["M504","000111","-P100-P121","181"]


def dawn():
    # Legacy checkpoint at the prompt. The shrine and the handoff already
    # played, but v208 had not yet committed the gate flag.
    log,rows=run("dawn",["wait 1450","vars G1665 G240","hold up 1490",
                         "untilmap M170 18000","wait 1200",CHECK],
                 "0,0","G054,G200,G216,G1663,G1664,G1665",39,40)
    assert log.count("Restored the tunnel gate after the dawn handoff")==1
    assert "BOT var G240 = true" in log and "Got Jade Pouch" not in log
    assert rows[-1][0]=="M170"


def grille():
    steps=["wait 1300","hold up 970","wait 400","shot gate_grille_closed",CHECK,
           "hold down 570",CHECK,"wait 1150",CHECK,"shot gate_grille_lift","hold up 1390",
           "untilmap M170 18000","wait 1450",CHECK]
    log,rows=run("grille",steps,"0,0","G054,G216,G2511",39,40,extra=["walllock"])
    gates=[r.split() for r in re.findall(r"\[GRILLE\] (.*)",log)]
    print(gates)
    assert gates[0][:3]==["0.00","0","7"] and float(gates[0][3])<23.2
    assert 0.<float(gates[2][0])<2.32 and gates[2][1:3]==["0","7"]
    assert gates[3][:3]==["3.49","1","0"]
    assert rows[-1][0]=="M170"


if __name__=="__main__":
    if "--engine" in sys.argv:
        {c.__name__:c for c in (rescue,alone,resume,orders,grille,dawn)}[sys.argv[-1]]()
    else:
        unittest.main()
