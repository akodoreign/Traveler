"""Both optional journey visits through real #500 events, including the X175 battle."""
from pathlib import Path
import re
import playbot

TRACE="evalf ../../tools/test_well_and_petal.sk"
OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot/pilgrim"


def run():
    steps=["wait 3600",TRACE]
    for mid,x,z,flag in (("M615",70,30,"G1804"),("M421",89,18,"G1803")):
        steps += [f"warp {mid} {x} {z+1.8}", "wait 3100", f"face {x} {z}","wait 720","hold z 111",
                  f"until {flag} 179000",f"untilmap {mid} 35000","wait 1500",TRACE]
    steps+=["shot pilgrim_return","wait 500"]
    _, late=playbot._launch("pilgrim","M903",27.5,22.5,steps,vars_="G060=12,G1207,G1801,G1802,G1162=1",
        lead="P100",lv="75",choice="0",hidden=True,laptop=True,quiet=True,fast=True,secs=410,
        extra=["clock 11.5","encinc 0"])
    assert not late
    text=(OUT/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and "ARRIVE M886" in text
    assert not re.search("EventRunner ERROR|AN ERROR|BOT evalf .* threw|NOT reached|NOT set|Forest (?:field|cast) unavailable",text)
    for mid,keys in (("M615","cold ask wait petal half"),("M421","water warn tiger drink scars quiet answer")):
        assert f"[PILGRIM] {mid} clear1 objects0 hero1 party8" in text
        for key in keys.split():
            assert re.search(rf"\[PILGRIM\] {mid} {key} props[1-9] reader1",text),key
            assert (OUT/f"pilgrim_{key}.png").is_file()
    print("Verified both #500 scenes, all twelve cues and party cleanup.")


if __name__=="__main__":
    run()
