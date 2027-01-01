"""Tamotsu's first verdict, winter tribunal, optional camp gifts and the narrows."""
from pathlib import Path
import re
import sys
from test_unicorn_road import THREE
from test_unicorn_crossings import PARTY, report
from test_unicorn_winter import TRACE

CHECK="evalf "+str(Path(__file__).with_suffix(".sk").resolve())

def caves(tag, name):
    import playbot
    def report():
        return ["warp M388 12.5 13","wait 2879","face 13 15","wait 594",CHECK,"tap z"]
    seq=["pin 1","wait 3563","warp M388 30 19","until G978 30000","untilmap M388 45000","wait 2016",CHECK,
         "warp M396 36 19","until G979 28021","untilmap M396 20000","wait 2462",CHECK,
         "warp M396 127 24","wait 1147","hold right 1249","untilmap M397 26000","wait 1478",
         "warp M397 56 21","until G980 18000","untilmap M397 72000","wait 2506",CHECK,
         "warp M397 84 40","wait 2058","hold up 1240","untilmap M398 24000","wait 1723",
         "warp M398 61 22","until G981 22500","until G982 114000","untilmap M388 35000","wait 2258",CHECK,
         *report(),"wait 2083","untilmap M388 24000","wait 1739",CHECK,
         "warp M903 27 22","wait 1945",*report(),"until G990 41000","untilmap M370 59000","wait 2404",CHECK,TRACE]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_="G967,G968,G060=2,"+THREE,
             lead="P106",party=PARTY[5:],lv="22",choice="1,0,1,0,1" if name else "1,1,1,0,1",
             hidden=True,quiet=True,laptop=True,fast=True,secs=226,extra=[tag,"clock 12"])
    assert not late



def bell(tag,style):
    import playbot
    flags=("G967,G968,G975=3,G978,G979,G980,G981,G982,G985,G990,G991,"
           "G920,G921,G922,G992,G996,G924=3,G926,G060=3,G1227=121")
    if style=="camp":
        flags+=",G970,G935,G919,G925,G936,G1239"
    if style=="market":
        flags+=",G983"
    options={"camp":"0,1","market":"0,0,0,1","poor":"0,1,1,1","leave":"1,1,1,1"}
    seq=["wait 3248","warp M374 70 19","until G927 19000","untilmap M374 30000","wait 2212",CHECK,
         "warp M374 134 24","wait 2311","hold right 1202","untilmap M375 22000","wait 1884",
         "warp M375 72 20","wait 1805","hold up 1137","until G929 30000","untilmap M376 33000","wait 2434",CHECK,
         "warp M376 12 11","wait 1328","hold left 1147","untilmap M375 22000","wait 2316",
         "warp M375 96 20","wait 1821","hold up 1216","untilmap M377 22000","wait 1831",
         "warp M377 108 17.5","wait 1663","face 108 19","wait 451",CHECK,"tap z","wait 2344",CHECK,
         "warp M377 7 24","wait 1789","hold left 1090","untilmap M375 30000","wait 2421",
         "warp M375 148 28","wait 2402","hold right 1248","untilmap M378 20000","wait 2756",
         "warp M378 66 18","until G932 20000","until G933 100000","until G994 39000",
         "untilmap M370 32000","wait 2629",CHECK,TRACE,
         "warp M369 120 16","wait 3417","face 120 18","wait 532",CHECK,"tap z","wait 2261",CHECK]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106",party="P140,P138,P105",
         lv="29",choice=options[style],hidden=True,quiet=True,laptop=True,fast=True,secs=220,
         extra=[tag,"clock 12","money "+("299" if style=="poor" else "700")])
    assert not late


def gate(tag,ide):
    """One full-length field Check at the sealed gate, then one deliberate revisit."""
    import playbot
    flags="G926,G927,G929,G1227=128,"+("G967,G990,G991" if ide else "G831,G919,G925")
    first=["wait 2768","face 108 19","wait 507",CHECK,"tap z",
           "wait 2515","untilmap M377 43000","wait 1781",CHECK]
    seq=["wait 3152","warp M377 108 17.5",*first,*first]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106" if ide else "P105",
        party="P140,P138,P105" if ide else "P138,P106",lv="30",fast=False,hidden=True,
        quiet=True,laptop=True,secs=110,extra=[tag,"hear","clock 12"])
    assert not late


def camp_goods(tag, fed):
    import playbot
    flags=("G967,G968,G975=3,G978,G979,G980,G981,G982,G990,G991,G926,G927,G929,G932,G933,G934,"
           "G994,G998,G1000,G1001,G1002,G1004,G1006,G1007,G1008,G1009,G1010,G1020,G1021,G1022,G1673,G1227=145")
    if fed: flags+=",G970,G985"
    seq=["wait 3265","warp M408 103.5 19.5","wait 3930"]
    def check(x,z):
        seq.extend([f"face {x} {z}","wait 529",CHECK,"tap z","wait 1694","untilmap M408 17044","wait 1189",CHECK])
    for n in range(3):check(104,22)
    seq+=["warp M408 65.5 19.5","wait 2319"]
    for n in range(2):check(66,22)
    seq+=["warp M408 123.5 22.5","wait 2503"]
    for n in range(2):check(124,25)
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106",party=PARTY[5:],
        lv="42",choice="1,0,0",fast=True,hidden=True,quiet=True,laptop=True,
        secs=116,extra=[tag,"clock 12","money "+("300" if fed else "299")])
    assert not late


def narrows(tag, kept):
    import playbot
    from test_unicorn_return import LATE
    flags=LATE.replace("G1025,G1026,","G1000,G1025,")
    seq=["pin 1","wait 3265","warp M409 149 15","wait 4216",CHECK,
         "hold right 1319","untilmap M410 20365","wait 2392",CHECK,
         "warp M410 82 15","until G1026 104613","untilmap M410 52479","wait 1901",CHECK,
         "warp M410 126 14","wait 1776","hold up 1114","until G1027 28000",
         "untilmap M411 42521","wait 2540",CHECK,
         "warp M411 31.5 12.5","wait 921","hold up 1014","untilmap M412 19500","wait 1211",CHECK]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106",party=PARTY[5:],
        lv="53",choice="1,1" if kept else "0,1",fast=True,hidden=True,quiet=True,laptop=True,
        secs=178,extra=[tag,"clock 12","encinc 0"])
    assert not late


def sign(tag,case):
    from test_unicorn_road import unused_slot, OUT, TRACE as write_profile
    from test_unicorn_return import EIGHT, CREW, LATE
    from uuid import uuid4
    import playbot
    flags=LATE.replace("G1227=146","G1227=226")+",G1000,G1027,G1029,G1031,G1230"
    def read():
        return ["wait 2868","face 40 18","wait 877",CHECK,"tap z"]
    world=["warp M413 39.5 15.5",*read()]
    if case=="next":
        data=(OUT/tag.replace("_next","_mark")/"state.bin").read_bytes()
        assert len(data)>1024
        with unused_slot(Path(playbot.TOOL)/"savedata",data) as slot:
            seq=["untilmap M413 24275",*read(),"until G832 41000","untilmap M586 46000","wait 2543",CHECK]
            _,late=playbot._launch(tag,"M903",27,22,seq,vars_="G000",choice="1,8,6,5",
                hidden=True,quiet=True,laptop=True,fast=True,secs=110,extra=[tag,f"loadsave {slot}","encinc 0"])
            assert not late
        return
    full=case=="ready"
    options=[tag,"clock 12","encinc 0"]
    seq=["pin 2","wait 3212",*world]
    if full:
        flags+=",G1234,G1235,G1236,G1237,G1238,G1239,G1241"
        seq+=["until G1801 32004","untilmap M120 46033","wait 4376",CHECK,"shot "+tag+"_joined"]
    else:
        tmp=Path("tmp")/("ruling_"+uuid4().hex+".bin")
        options.append("ideprofile "+tmp.as_posix()+" M413 G1240")
        seq+=["until G1240 24155","untilmap M413 28193","wait 2374",CHECK,write_profile,"wait 634"]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,lead="P106",party=(EIGHT if full else CREW)[5:],
        lv="52",choice="1,8" if full else "2",fast=True,hidden=True,quiet=True,laptop=True,secs=116,extra=options)
    assert not late
    if not full:
        packet=Path(playbot.TOOL)/tmp
        data=packet.read_bytes()
        assert len(data)>1024
        (OUT/tag/"state.bin").write_bytes(data)
        packet.unlink()


def first_bite(label,case,launch):
    import playbot
    import test_shahai_sleeve as meal
    tag="meal_"+label+"_"+case
    if launch:
        flags="G1026,G1027,G1029,G1162=1,G1000"+(",G1028" if case=="keep" else "")
        seq=["wait 3693",CHECK,meal.TRACE,"warp M413 36 18","until G1227 39100","wait 7326",meal.TRACE,
             "warp M903 27.5 22.5","wait 2351","warp M413 36 18","wait 3453",meal.TRACE,
             "shot "+tag+"_field","wait 539"]
        _,late=playbot._launch(tag,"M903",27.5,22.5,seq,vars_=flags,lead="P106",lv="44",
            hidden=True,laptop=True,quiet=True,fast=True,secs=140,extra=[tag,"clock 11.","encinc 0","plens"])
        assert not late
    meal.verify(tag,case)
    log=(meal.OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in log.splitlines() if s.startswith("[RICE] ")]
    expected="tug palm promise flourish".split()
    if case!="stop": expected.append("share")
    expected+=["bite"] if case=="keep" else ["show","take"]
    assert list(dict.fromkeys(s[2] for s in rows))==expected,(case,rows[-1:])
    for key in expected:
        still=[s for s in rows if s[2]==key and float(s[3])>230]
        assert len(still)>=4
        peak=max(abs(float(s[i])) for s in still for i in (5,6,7))
        fixed={tuple(s[4:5]+s[8:]) for s in still}
        assert peak<=.00005 and len(fixed)==1,(key,peak,fixed)
        print(key,len(still),peak,len(fixed))


def verify(tag,case):
    log,rows=report(tag)
    if case in ("name","quiet"):
        assert [s.split()[1] for s in rows]==["M388","M396","M397","M388","M388","M388","M388","M370"]
        assert [s.split(" F")[1][:8] for s in rows[:3]]==["10000000","11000000","11100000"]
        ending=" F11111"+str(int(case=="name"))+"1"
        assert all(ending+"0 " in s for s in rows[3:-1]) and ending+"1 " in rows[-1]
        assert all(" D13 " in rows[i] for i in (4,6))
        assert all(" O135 " in s and " I1 " in s for s in rows[3:-1])
        assert all(" H"+("3" if case=="name" else "1")+" " in s for s in rows[3:])
        assert log.count("VICTORY!!")==2 and log.count("Got A Grey Pebble.")==1
        assert log.count("Tamotsu learns Gaijin Spyglass")==1
        assert "CHOICE 1: Not yet." in log
        assert ("CHOICE 0: Name him." if case=="name" else "CHOICE 1: He escaped unidentified.") in log
        assert "CHOICE 0: Wait for winter." in log
        assert " MM372 " in log or " MM368 " in log


    elif case in ("market","camp","leave","poor"):
        cash=[int(s.split(" Z")[1].split()[0]) for s in log.splitlines() if s.startswith("[TOLL]")]
        assert cash[0]==(400 if case=="market" else 299 if case=="poor" else 700)
        assert " O126 " in rows[0] and " O128 " in rows[1]
        assert " D2 " in rows[2] and rows[3].split(" W")[1][4]=="1"
        assert rows[4].startswith("[PAGES] M370") and " O123 " in rows[4]
        assert " D19 " in rows[5]
        assert log.count("VICTORY!!")==1 and log.count("Got The Clapperless Bell.")==1
        assert log.count("Got Wax Earplugs.")==1
        assert ("Please, lord. I've nothing to sell you but the bell." in log)==(case=="poor")
        assert ("My daughter ate your rice." in log)==(case=="camp")
        assert ("the Soshi dead are shielded" in log)==(case=="camp")
        assert all(" H"+("4" if case=="market" else "3" if case=="camp" else "2")+" " in row for row in rows[4:])
    elif case in ("mark","next","ready"):
        assert " D83 " in rows[0] and " O226 " in rows[0]
        assert "Got Karasu's Tuning Fork." not in log
        if case=="mark":
            assert "CHOICE 2: Not yet." in log
            assert "[IDE-SAVE] M413 O226" in log
            assert all(s.startswith("[PAGES] M413") and " O226 " in s for s in rows)
        elif case=="next":
            assert "The finale opens when all eight roads are walked" in log
            assert "They wait for the others" in log
            assert " M586 " in rows[-1] and " O104 " in rows[-1] and " TP105" in rows[-1]
        else:
            assert " M120 " in rows[-1] and "You came. All eight of you." in log
            assert sorted(rows[-1].split(" T")[-1].split(","))==[f"P10{i}" for i in range(8)]
    elif case in ("gate","mask"):
        assert len(rows)==4 and all(" D2 " in s and " V1 " in s for s in rows)
        assert [s.split(" W")[1][4] for s in rows]==list("0111")
        heard=[s for s in log.splitlines() if "HEAR SAY " in s]
        assert len(heard)==log.count("HEAR END ")==4,heard
        assert "The jade-mine gate, sealed" in heard[0]
        assert "The sealed gate. The ravens." in heard[-1]
        assert log.index("[PAGES]",log.index(heard[2]))<log.index(heard[-1])
        assert "HEAR CUT" not in log
        assert ("MSG Ide Tamotsu: Not today." if case=="gate" else "MSG Shosuro Mitsue: Not today.") in log
    elif case in ("gifts","short"):
        fed=case=="gifts"
        assert [s.split(" D")[1].split()[0] for s in rows[::2]]==["12"]*3+["13"]*2+["17"]*2
        amounts=[int(s.split(" Z")[1].split()[0]) for s in log.splitlines() if s.startswith("[TOLL]")]
        assert amounts[1]==(300 if fed else 299)
        assert amounts[3]==(0 if fed else 299)
        assert amounts[-1]==(4000 if fed else 299)
        for item in ["Got The Pigeon's Letter.","Got Persimmon's Saddle.","Got 4000 zeni."]:
            assert log.count(item)==int(fed)
        assert log.count("Tamotsu learns Gaijin Spyglass")==int(not fed)
        assert "empty chest" in log
    elif case in ("keep","send"):
        assert [s.split()[1] for s in rows]==["M409","M410","M410","M411","M412"]
        assert [s.split(" R")[1][:5] for s in rows]==["11000","11000","11100"]+["11111" if case=="keep" else "11110"]*2
        assert log.count("VICTORY!!")==1
        assert log.count("Got Karasu's Tuning Fork.")==int(case=="keep")
        assert " O146 " in rows[-1]
    else:
        raise AssertionError(case)

if __name__=="__main__":
    for case in sys.argv[3:]:
        if case.endswith("_meal"):
            first_bite(sys.argv[2],case[:-5],sys.argv[1]=="--engine")
            continue
        tag="ruling_"+sys.argv[2]+"_"+case
        if sys.argv[1]=="--engine":
            if case in ("market","camp","leave","poor"):bell(tag,case)
            elif case in ("gate","mask"):gate(tag,case=="gate")
            elif case in ("mark","next","ready"):sign(tag,case)
            elif case in ("name","quiet"):caves(tag,case=="name")
            elif case in ("gifts","short"):camp_goods(tag,case=="gifts")
            elif case in ("keep","send"):narrows(tag,case=="keep")
            else: raise ValueError(case)
        verify(tag,case)
