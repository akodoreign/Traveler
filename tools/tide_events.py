"""The land-bridge's bridgeheads in data/map.json, as gen_maps.py writes them since the tide goes by the clock
(RokuganDayNight.sk). Changes nothing else in the file; safe to run again."""
import json
import os
import sys
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "_tools/rpgcobo-tool/project/data/map.json"


def msg(t):
    return {"cmd": "cmd_showmsg", "key": "message_talk", "name": "", "text": t, "uiclose": 2}


def script(desc, code):
    return {"cmd": "cmd_script", "desc": desc, "code": code}


OLD_WAIT = msg("Rensei waits on the bridgehead until the sand shows.")


def waiting():
    return {"cmd": "cmd_if", "reqs": [{"lvar": "G1321", "op": "==", "rvar": True}],
            "cmdblocks": [[OLD_WAIT.copy()], [msg("You wait on the bridgehead until the sand shows.")]]}


def update_wait(commands):
    # Older releases already used the clock. Only replace their plain wait message.
    case = find(commands, "cmd_choices")["cmdblocks"][0][0]
    if case.get("reqs") != [{"lvar": "G363", "op": "==", "rvar": True}]:
        raise ValueError("Check the optional Tide Chart on M236")
    if case["cmdblocks"] == [[], [OLD_WAIT]]:
        case["cmdblocks"][1] = [waiting()]


def drowned(shore, choice, go):
    choice = dict(choice, cmdblocks=[
        [{"cmd": "cmd_if", "cmdblocks": [[], [waiting()]], "reqs": [{"lvar": "G363", "op": "==", "rvar": True}]},
         script("RT wait for the tide", "::Rokugan.tideWait( this);")],
        [choice["cmdblocks"][1][0], {"cmd": "cmd_ret"}]])
    return [script("RT the tide of the hour", "W = ::Rokugan.tideLow();"),
            {"cmd": "cmd_if", "cmdblocks": [[msg("The causeway to the %s side is under water." % shore), choice]], "reqs": [{"lvar": "W", "op": "==", "rvar": False}]},
            {"cmd": "cmd_compute", "lvar": "G376", "op": "=", "rvar": True}, go]


def find(o, cmd):
    if isinstance(o, dict):
        if o.get("cmd") == cmd:
            return o
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            r = find(v, cmd)
            if r:
                return r


def main():
    s = P.read_bytes().decode("utf-8")
    m = json.loads(s)
    assert json.dumps(m, ensure_ascii=False, indent=2) == s.rstrip("\n"), "the file's style is not the one expected"
    for ev, shore in (("#3#", "Crab"), ("#4#", "Crane")):
        pg = m["M236"]["event"][ev]["page"][0]
        assert shore in json.dumps(pg)
        if "tideLow" not in json.dumps(pg):
            pg["cmdblock"] = drowned(shore, find(pg, "cmd_choices"), find(pg, "cmd_mapmove"))
        else:
            update_wait(pg["cmdblock"])
    for ev in ("#4#", "#5#"):
        e = m["M212"]["event"][ev]
        assert e["page"][1]["reqs"][0]["lvar"] == "G376"
        e["page"][0]["cmdblock"] = []
    hm = m["M210"]["event"]["#16#"]["page"][1]["cmdblock"]
    assert "never wrong" in hm[0]["text"]
    if len(hm) == 1:
        hm.append(msg("On the chart: low water at the hour of the Hare, about dawn, and at the hour of the Rooster, about dusk."))
    out = json.dumps(m, ensure_ascii=False, indent=2) + s[len(s.rstrip("\n")):]
    if out == s:
        return print("nothing to do")
    assert P.read_bytes().decode("utf-8") == s, "somebody else wrote the file meanwhile: run again"
    tmp = P.with_suffix(".tide_tmp")
    tmp.write_bytes(out.encode("utf-8"))
    os.replace(tmp, P)
    print("written")


if __name__ == "__main__":
    main()
