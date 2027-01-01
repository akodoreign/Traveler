"""The kite child's exchange and the four states of Kanbe's lacquer box."""
from copy import deepcopy

from kudo_staging import code, flag, setv


PREFIX = "::Rokugan.hoshiGifts("
OLD_CHILD = [122, 10, 67, 2]
PATH_CHILD = [126, 10, 68, 2]
CUES = {
    (7, 1): ((1,"mirror"), (2,"answer"), (5,"feather"), (6,"luck"), (8,"end")),
    (12, 0): ((0,"sealed"), (1,"end")),
    (12, 1): ((0,"cut"), (1,"inside"), (3,"coins"), (5,"egg"), (7,"key"), (9,"end")),
    (12, 2): ((0,"empty"), (1,"end")),
    (12, 3): ((0,"under"), (2,"key"), (3,"end")),
}


def cue(name):
    return code(f'{PREFIX}"{name}");')


def bare(rows):
    return [row for row in rows if not row.get("code", "").startswith(PREFIX)]


def original(room, mid):
    result = deepcopy(room)
    if mid == "M103":
        child = result["event"]["#7#"]
        if child["pos"] == PATH_CHILD:
            child["pos"] = OLD_CHILD.copy()
        for event, index in CUES:
            rows = result["event"][f"#{event}#"]["page"][index]["cmdblock"]
            rows[:] = bare(rows)
    return result


def validate(event, index, page, rows):
    if event == 7:
        assert page["trigger"] == 2 and page["reqs"] == [
            flag("G054"), dict(lvar="NUM_I110", op=">=", rvar=1), flag("G063", False)]
        assert rows[0] == dict(cmd="cmd_itemop", itemid="I110", LV=1, num=1, op=1)
        assert rows[4] == dict(cmd="cmd_itemop", itemid="I117", LV=1, num=1, op=0)
        assert rows[7] == setv("G063")
        assert rows[3]["name"] == "Hiruma Natsuko" and rows[3]["text"] == "Nicer than me."
        assert rows[6]["text"] == "For luck. It's my best one."
        return
    done = flag("G297")
    requirements = (None, [flag("G054"), flag("G297", False)], [done],
                    [done, dict(lvar="NUM_I573", op="<", rvar=1)])
    assert page["trigger"] == 1 and page["reqs"] == requirements[index]
    start = ("A lacquer box on", "The magistrate's seal has been cut",
             "An empty lacquer box.", "A small key lies under")
    assert rows[0]["text"].startswith(start[index])
    key = dict(cmd="cmd_itemop", itemid="I573", LV=1, num=1, op=0)
    if index == 1:
        assert rows[2] == dict(cmd="cmd_moneyop", amount=200, op=0)
        assert rows[4] == dict(key, itemid="I114") and rows[6] == key
        assert rows[8] == setv("G297")
    elif index == 3:
        assert rows[1] == key


def stage(maps):
    if "M103" not in maps:
        return
    events = maps["M103"]["event"]
    assert events["#7#"]["mdlid"] == "EP333" and events["#12#"]["mdlid"] == "CE000"
    assert events["#7#"]["pos"] in (OLD_CHILD, PATH_CHILD)
    edits = []
    for (event,index), marks in CUES.items():
        page = events[f"#{event}#"]["page"][index]
        current = page["cmdblock"]
        rows = bare(current)
        assert len(rows) == marks[-1][0]
        validate(event, index, page, rows)
        revised = rows.copy()
        for i,name in reversed(marks):
            revised.insert(i, cue(name))
        if current != rows and current != revised:
            raise ValueError(f"Partial Hoshi gift staging, M103 #{event} page {index}")
        edits.append((current, revised))
    # The decorative cedar shrine covers the old event. Keep both the child
    # and the Check on the level strip of flagstones east of its stone base.
    events["#7#"]["pos"] = PATH_CHILD.copy()
    # Keep the original command objects, including speaker metadata and key order.
    for current,revised in edits:
        current[:] = revised
