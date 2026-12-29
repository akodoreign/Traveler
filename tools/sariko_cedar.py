"""Fit the cedar, black inro and letter to Sariko's existing conversation."""
from copy import deepcopy

COMMAND = "::Rokugan.sarikoBeat"


def beat(cue, ms=0):
    command = {"cmd":"cmd_script", "desc":"SCRIPT", "code":f'{COMMAND}("{cue}");'}
    result = [command]
    if ms:
        result.append({"cmd":"cmd_wait", "time":ms})
    return result


def decorate(body):
    # All conditions, messages and the two closing operations keep their order.
    c = deepcopy(body)
    if len(c) != 9 or c[0]["reqs"] != [{"lvar":"G319","op":"<=","rvar":2}]:
        raise ValueError("Check the letter and its three introductions")
    left, right = c[0]["cmdblocks"]
    if len(right) != 1 or right[0]["reqs"] != [{"lvar":"G319","op":"==","rvar":3}]:
        raise ValueError("Check the escape route")
    forest, farm = right[0]["cmdblocks"]
    if (not all(len(row) == 5 for row in (left,forest,farm))
        or "Out in the paddies" not in farm[2]["text"]
        or "inro" not in c[1]["text"]
        or c[6].get("act") != "rei_full" or c[6].get("name") != "Kakita Rensei"
        or c[7].get("code") != "::rpgstage.searchpush = 0;"
        or c[8].get("lvar") != "G1670"):
        raise ValueError("Check Morishu's message, the bow and the closing Check")
    for row in (left,forest,farm):
        row[1:1] = beat("sariko",550)
    farm[3:3] = beat("paddy",1430)
    farm[6:6] = beat("shelter",740)
    return [*beat("cedar",1110),c[0],*beat("lacquer",1350),c[1],
            *beat("unfold",1230),c[2],*beat("writing",650),*c[3:5],
            *beat("shelter",680),c[5],*beat("bow",1870),c[6],*beat("end"),*c[7:]]


def authored(staged):
    """Recover authored calls only when all inserted cues and delays are exact."""
    plain = _strip(deepcopy(staged))
    if decorate(plain) != staged:
        raise ValueError("The cedar conversation has changed")
    return plain


def _strip(block):
    rows = []
    for c in block:
        if c.get("code","").startswith(COMMAND) or c["cmd"] == "cmd_wait":
            continue
        if "cmdblocks" in c:
            c["cmdblocks"] = [_strip(row) for row in c["cmdblocks"]]
        rows.append(c)
    return rows
