"""Let the sensei show Rensei the rhythm of the first stance."""
from copy import deepcopy
from kudo_staging import code, setv, wait

CALL="::Rokugan.firstStance("


def beat(k,ms=0):
    rows=[code(f'{CALL}"{k}");')]
    if ms:
        rows.append(wait(ms))
    return rows


def compose(old):
    board,teacher,release,learn,school=old
    assert learn==setv("G1225")
    assert release["code"]=="::rpgstage.searchpush = 0;"
    assert "graduates' board" in board["text"] and "Stand. Draw. Slower." in teacher["text"]
    assert "Kakita's First Stance" in school["text"]
    return (beat("board",887)+[board]+beat("sweep",1786)+[teacher]+beat("stand",727)
            +beat("draw",965)+beat("again",2519)+[release,learn]+beat("hold",581)+[school]
            +beat("end"))


def authored(event):
    result=deepcopy(event)
    page=result["page"][0]
    rows=page["cmdblock"]
    if rows[0]!=beat("board")[0]:
        return result
    orig=[r for r in rows if r["cmd"]!="cmd_wait" and not r.get("code","").startswith(CALL)]
    if compose(orig)!=rows:
        raise ValueError("Unexpected changes to the graduates' board")
    page["cmdblock"]=orig
    return result


def stage(maps):
    if "M200" not in maps:
        return
    e=maps["M200"]["event"]["#11#"]
    old=authored(e)
    e["page"][0]["cmdblock"]=compose(old["page"][0]["cmdblock"])
