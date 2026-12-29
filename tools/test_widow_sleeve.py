"""The Last Lantern, arm contact and reset for the last visit to Widow Hana."""
import re
import sys
from pathlib import Path
import playbot
from test_garden_night import OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EARLY=("G060=12,G300,G301,G302,G303,G305,G310,G312,G313,G315,G316,G319=3,G320,G321,"
       "G322,G329,G332,G333,G338,G339,G341,G343,G344,G345,G2512,G2529,G2530")
LATE=(",G346,G347,G351,G352,G353=2,G354,G355,G357,G358,G361,G362,G371,G377,G378,"
      "G379,G380,G381,G383,G384,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,"
      "G396,G399,G400,G401,G402,G403,G414,G415,G417,G418,G419,G420,G425,G426,G427,"
      "G428,G430,G431,G434,G437,G439,G440,G1207,G1221,G1227=220,G1235")
def engine(k):
    tag="sleeve_"+k
    who={"visitor":"P104","rear":"P104","captain":"P101","lady":"P107"}[k]
    crew="P102,P103,P101" if k=="rear" else ""
    v=EARLY if k=="captain" else EARLY+LATE+(",G1160=2" if not crew else "")
    steps=["wait 7500","face 64 30","wait 745",TRACE,"shot "+tag+"_wait","hold z 71",
           "wait 4700",TRACE,"shot "+tag+"_rest","wait 1300"]
    _,late=playbot._launch(tag,"M202",64,28,steps,vars_=v,lead=who,party=crew,lv="52",
             hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 16.0"],secs=179)
    assert not late
    verify(k)
def verify(k):
    s=(OUT/("sleeve_"+k)/"log.txt").read_text(errors="ignore")
    print(*[row for row in s.splitlines() if row.startswith(("[SLEEVE","[RT] MSG","[RT] CHOICE"))],sep="\n")
    assert "BOT finished" in s and "AN ERROR" not in s and "BOT jump" not in s
    assert "[SLEEVE-STATE] M202 1 0 0" in s and " D156 " in s
    assert "[SLEEVE-STATE] M202 1 1 0" in s
    assert s.count("Thirty years and one night.")==1
    assert s.count("Got 300 zeni.")==s.count("Got Healing Herb x2.")==1
    assert s.count("[SLEEVE-END] 0 32.000 ")==1
    contacts=re.findall(r"^\[SLEEVE\] tap(\d+) (.+) 1 1$",s,re.M)
    assert len(contacts)==5
    fits=[tuple(map(float,line.split()[1:])) for line in s.splitlines() if line.startswith("[SLEEVE-FIT] ")]
    assert len(fits)==2 and abs(fits[0][0]-1.04)<.002
    assert abs(fits[0][1]-fits[1][1])<.13 and all(.03<foot<.10 for _,_,foot in fits)
    taps=dict(contacts)
    for ms in ('682','1130','865'):
        x,y,z,x1,y1,z1,x2,y2,z2=map(float,taps[ms].split())
        assert abs(x-(x1+x2)*.5)<.04 and abs(z-(z1+z2)*.5)<.04
        gap=y-(y1+y2)*.5
        assert gap>.13 if ms=='865' else .0<gap<.084
if __name__=="__main__":
    for k in sys.argv[2:]:(engine if sys.argv[1]=="--engine" else verify)(k)
