"""Consume a Check at its actual Cakon alley target, including the opened jar."""
from copy import deepcopy

from kudo_staging import code, flag

CLEAR=code("::rpgstage.searchpush = 0;")


def project(room,undo):
    events=room["event"]
    monk=events["#7#"]
    jar=events["#114#"]
    assert monk["mdlid"]=="EP1123" and monk["pos"]==[104,4,16,2]
    assert jar["mdlid"]=="CE000" and jar["pos"]==[103,4,13,2]
    pages=monk["page"]
    assert pages[1]["reqs"]==[flag("G1061")]
    assert jar["page"][1]["reqs"]==[flag("G2462")]

    def finish(rows,match):
        bare=rows[:-1] if rows[-1]==CLEAR else rows
        assert match(bare[-1])
        if undo:
            rows[:]=bare
        elif bare is rows:
            rows.append(CLEAR.copy())

    finish(jar["page"][1]["cmdblock"],lambda last:last.get("text")=="Nothing else in an old jar.")
    finish(pages[0]["cmdblock"],lambda last:last.get("lvar")=="G1061" and last.get("rvar") is True)
    # people_quests can rebuild its reminder after an earlier compile of the
    # dog encounter. The copied fallback within the reminder doesn't change
    # the active page, so the new clear belongs only on the standalone visit.
    if len(pages)>3:
        assert pages[2]["reqs"]==[flag("G1055"),flag("G2574",False)]
        finish(pages[2]["cmdblock"],lambda last:last["cmd"]=="cmd_choices" and last["text1"]=='"Not yet."')
        branch=pages[3]["cmdblock"][-1]
        assert branch["reqs"]==[flag("G1061")]
        old=branch["cmdblocks"][1]
        if old[-1]==CLEAR and old[-2].get("lvar")=="G1061":
            old.pop()


def stage(maps):
    if "M417" in maps:
        project(maps["M417"],False)


def original(room,mid):
    copy=deepcopy(room)
    if mid=="M417":
        project(copy,True)
    return copy
