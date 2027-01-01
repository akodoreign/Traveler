"""Walk the contested crossings on Tamotsu's road with genuine victories."""
from pathlib import Path
import json
import re
import sys
import unittest
from test_unicorn_road import OUT, PROJECT
from test_unicorn_winter import TRACE

CHECK="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
PARTY="P106,P140,P138"


class Wax(unittest.TestCase):
    def test_safe_road_on_return(self):
        import gen_maps as gm
        live=json.loads((PROJECT/"data/map.json").read_text(encoding="utf8"))
        for mid,eid in (("M399",11),("M403",9),("M404",18),("M408",19)):
            with self.subTest(mid=mid):
                key=f"#{eid}#"
                event=live[mid]["event"][key]
                self.assertEqual(event,gm.make(mid)[1].ev[key])
                self.assertEqual(event["spawndist"],5)
                page,=event["page"]
                self.assertEqual(page["trigger"],6)
                self.assertEqual(page["reqs"],[gm.flag("G999")])
                self.assertEqual(page["cmdblock"],gm.EARS_OFF)
        for mid,eid,nextmap in (("M399",4,"M400"),("M408",2,"M409")):
            for events in (live[mid]["event"],gm.make(mid)[1].ev):
                choice=events[f"#{eid}#"]["page"][1]["cmdblock"][1]
                enter,decline=choice["cmdblocks"]
                self.assertEqual(enter[:len(gm.EARS_ON)],gm.EARS_ON)
                self.assertEqual(enter[-1]["dest"]["mapid"],nextmap)
                self.assertNotIn("G999",str(decline))


def tower(tag,rank):
    import playbot
    flags="G967,G968,G975=3,G978,G979,G980,G981,G982,G985,G990,G991,G926,G927,G929,G932,G933,G934,G994,G1227=139"
    flags+=",G060="+("3" if rank else "1")
    choice="1,1,0,1,1,1" if rank else "1,1,0,0,0,1"
    def stairs(n):
        return [f"warp M{n} 27 17","wait 1592","hold right 1065",f"untilmap M{n+1} 23000","wait 2453",CHECK]
    seq=["pin 1","wait 3165","warp M399 30 19","until G998 22000","untilmap M399 33000","wait 2114",CHECK,
         "warp M399 81 33","wait 3337","untilmap M399 22000","wait 1852",CHECK,
         "warp M399 81 28","wait 1858","hold up 876","until G1021 25500","untilmap M400 21000","wait 1479",CHECK,
         *stairs(400),"warp M401 24 15","until G1001 14000","untilmap M401 88000","wait 2383",CHECK,
         *stairs(401)[:3],"until G1000 26000","untilmap M399 36000","wait 2926",CHECK,
         "warp M399 154 26","wait 1885","hold right 1157","untilmap M403 23000","wait 2364",CHECK,
         "warp M403 77 17","until G1002 21000","untilmap M403 32000","wait 2664",CHECK,
         "warp M403 7 25","wait 1733","hold left 1100","untilmap M399 24000","wait 2145",
         "warp M399 81 8","wait 1504","hold down 1155","untilmap M404 25500","wait 2538",CHECK,
         "answer 1" if rank else "answer 0","warp M404 76 20","until G1004 18043","untilmap M404 40555","wait 2485",CHECK,
         "warp M404 76 20","wait 2434",CHECK,TRACE]
    crew="P106,P104,P103,P101,P105,P107,P100,P102" if rank else PARTY
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106",party=crew[5:],
        lv="35",choice=choice,hidden=True,quiet=True,laptop=True,fast=True,secs=215,extra=[tag,"clock 12"])
    assert not late


def wind(tag,saved):
    import playbot
    flags=("G967,G968,G975=3,G978,G979,G980,G981,G982,G985,G990,G991,G926,G927,G929,G932,G933,G934,"
           "G994,G998,G1000,G1001,G1002,G1004,G1006,G1007,G1008,G1009,G1010,G1020,G1021,G1022,G1673,G1227=145")
    seq=["pin 1","wait 3598"]
    if saved in ("woods","camp"):
        flags+=",G999"
        destination="M403 77 17" if saved=="woods" else "M404 76 20"
        seq+=["warp "+destination,"wait 4166",CHECK,"warp M903 27 22","wait 2472",
              "warp "+destination,"wait 3312",CHECK]
    elif saved is True:
        flags+=",G999,G1025"
        seq+=["warp M408 127 20","wait 4961",CHECK,
              "warp M408 30 24","wait 3892",CHECK]
    else:
        if saved=="again":
            flags=flags.replace("G1227=145","G1227=226")+",G1025,G1026,G1027,G1029,G1031,G1230"
        seq+=["warp M408 135 20","wait 4616","untilmap M408 18000","wait 1773",CHECK,
              "warp M408 128 20","wait 1694",
              "hold right 1167","until G1025 21450","untilmap M409 25513","wait 2217",CHECK,
              "warp M409 11 15","wait 1879","hold left 1268","untilmap M408 23415","wait 3758",CHECK,
              "warp M408 30 24","wait 3177",CHECK]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106",party=PARTY[5:],
             lv="42",choice="1,0",hidden=True,quiet=True,laptop=True,fast=True,secs=99,extra=[tag,"clock 12"])
    assert not late


def fortress(tag, _):
    """Travel back down from a completed tower. Its own arrival action clears the wax."""
    import playbot
    import test_unicorn_return as home
    flags=home.LATE.replace("G1227=146","G1227=226")+",G1000,G1027,G1029,G1031,G1230"
    # The doorframe spans tiles 5 through 9. Enter between the posts.
    seq=["wait 5464",CHECK,"shot "+tag+"_opening","hold down 1266","untilmap M399 17600","wait 3361",CHECK,
         "warp M399 34 24","wait 3219",CHECK]
    _,late=playbot._launch(tag,"M400",7.5,17,seq,vars_=flags,lead="P106",party=home.EIGHT[5:],
        lv="53",choice="1",fast=True,hidden=True,quiet=True,laptop=True,
        secs=68,extra=[tag,"clock 12","encinc 0"])
    assert not late


def valley(tag, inherited):
    """Do not carry Covered Ears on the road home, even after loading there."""
    import playbot
    import test_unicorn_return as home
    flags=home.LATE+",G1027"
    seq=["pin 1","wait 3025"]
    start=("M903",27,22)
    if inherited:
        flags=flags.replace("G1227=146","G1227=226")+",G1029,G1031,G1230"
        if inherited=="away":
            seq+=[CHECK,"warp M413 36 18"]
        else:
            start=("M413",36,18)
    else:
        flags+=",G1000"
        seq+=["warp M412 12 13","wait 3484",CHECK,"hold right 1430",
              "until G1029 24000","until G1031 147000"]
    seq+=[*home.WAIT,CHECK,"warp M903 27 22","wait 2632",CHECK,"warp M413 36 18",*home.WAIT,CHECK]
    _,late=playbot._launch(tag,*start,seq,vars_=flags,lead="P106",party=home.EIGHT[5:],
        lv="53",choice="1,2",fast=True,hidden=True,quiet=True,laptop=True,
        secs=218,extra=[tag,"clock 12","encinc 0"])
    assert not late


def report(tag):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[PAGES]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    assert rows and all(" V1 " in s for s in rows)
    return log,rows


def verify(tag,case):
    log,rows=report(tag)
    if case in ("comfort","honor"):
        assert log.count("CHOICE 0: Put the wax in, and go in.")==1
        high=case=="honor"
        roster="P106,P104,P103,P101,P105,P107,P100,P102" if high else PARTY
        assert all(s.endswith(" T"+roster) for s in rows)
        assert ("MSG Kitsuki Gendo: General." in log)==high
        assert [s.split()[1] for s in rows]==["M399","M399","M400","M401","M401","M399","M403","M403","M404","M404","M404"]
        state=[s.split(" R")[1][:10] for s in rows]
        final="1011111"+str(int(high))+"1"+str(int(high))
        assert state[:2]==["1010000000"]*2
        assert state[2:4]==["1111000000"]*2 and state[4]=="1111100000"
        assert state[5:7]==["1011110000"]*2 and state[7:9]==[final[:8]+"00"]*2
        assert state[-2:]==[final]*2
        assert all(" O143 " in s for s in rows[-2:])
        assert log.count("VICTORY!!")==1
        assert log.count("CHOICE 1: Not yet.")>=2
        assert ("CHOICE 1: Appeal to honor alone." if high else "CHOICE 0: Promise them the mine's jade.") in log
        assert ("CHOICE 1: Tell him the whole truth about Kurosho." if high else "CHOICE 0: Comfort him.") in log
        assert " MM405 " in log
        assert log.count("MSG : (The wax comes out.")==1
    elif case in ("woods","camp"):
        assert [s.split()[1] for s in rows]==["M403" if case=="woods" else "M404"]*2
        assert all(s.split(" R")[1][1]=="0" for s in rows)
        assert log.count("MSG : (The wax comes out.")==1
    elif case in ("wind","saved","again"):
        old=case=="saved"
        assert log.count("[SOUNDS] SE431 SE432")==2+int(not old)
        assert [s.split()[1] for s in rows]==(["M408"]*2 if old else ["M408","M409","M408","M408"])
        assert [s.split(" R")[1][1] for s in rows]==list("00" if old else "0100")
        assert log.count("MSG : (The wax comes out.")==1
        assert log.count("CHOICE 0: Put the wax in, and go in.")==int(not old)
        assert log.count("CHOICE 1: Not yet.")==int(not old)
    elif case=="fort":
        assert [s.split()[1] for s in rows]==["M400","M399","M399"]
        assert [s.split(" R")[1][1] for s in rows]==list("100")
        assert log.count("MSG : (The wax comes out.")==1
        assert all(" O226 " in s for s in rows)
    elif case in ("home","old","away"):
        import test_unicorn_return as home
        assert all(s.endswith(" T"+home.EIGHT) for s in rows)
        old=case!="home"
        prefix={"home":["M412"],"old":[],"away":["M903"]}[case]
        assert [s.split()[1] for s in rows]==prefix+["M413","M903","M413"]
        assert [s.split(" R")[1][1] for s in rows]==list({"home":"1000","old":"000","away":"0000"}[case])
        assert all(" O226 " in s for s in rows[-3:])
        assert log.count("VICTORY!!")==log.count("Got Karasu's Tuning Fork.")==int(not old)
        assert log.count("the road-marker on the valley road home")==int(not old)
        assert "road-marker near here" not in log
        assert "MSG : (The wax comes out." not in log
        if not old:
            assert "CHOICE 1: A plain treaty." in log
            assert "Iuchi Kurosho dies alone" in log
            assert log.count("You promised a rice cake.")==1
    else:
        raise ValueError(case)


if __name__=="__main__":
    if sys.argv[1:2] not in (["--engine"],["--verify"]):
        unittest.main()
    for case in sys.argv[3:]:
        tag="chapter_"+sys.argv[2]+"_"+case
        go,variant={"honor":(tower,True),"comfort":(tower,False),
                    "fort":(fortress,None),
                    "wind":(wind,False),"saved":(wind,True),
                    "again":(wind,"again"),"away":(valley,"away"),
                    "woods":(wind,"woods"),"camp":(wind,"camp"),
                    "home":(valley,False),"old":(valley,True)}[case]
        if sys.argv[1]=="--engine":go(tag,variant)
        verify(tag,case)
