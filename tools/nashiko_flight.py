"""Keep the glade's battle flags, original speech and road offsets intact."""
from copy import deepcopy

from kudo_staging import code
from smoke_court import route

PREFIX = '::Rokugan.nashikoFlight('
FIRST = 58
LINES = (
    ("scatter", "At the last she breaks, and flees into the forest."),
    ("fork", "She runs into the Shinomen, down every path at once."),
    ("halt", "Every path is blocked."),
)


def cue(key):
    return code(f'{PREFIX}"{key}");')


def message(row):
    if row["cmd"] == "cmd_showmsg":
        return row
    block = row["cmdblocks"][0]
    assert block[0].get("code", "").startswith(PREFIX)
    return block[1]


def wrapped(key, line):
    block = [cue(key), line]
    if key == "halt":
        block.append(cue("end"))
    return dict(cmd="cmd_if", reqs=[dict(lvar="G1194", op="==", rvar=True)], cmdblocks=[block])


def project(room, stage):
    rows = route(room)
    assert rows[FIRST-2]["gid"] == 169
    assert rows[FIRST-1] == dict(cmd="cmd_compute", lvar="G1194", op="=", rvar=True)
    assert rows[FIRST+3]["reqs"][0]["lvar"] == "G286"
    result = []
    for (key, text), row in zip(LINES, rows[FIRST:FIRST+3], strict=True):
        line = message(row)
        assert line["cmd"] == "cmd_showmsg" and line["name"] == "" and line["text"] == text
        new = wrapped(key, line)
        assert row in (line, new)
        result.append(new if stage else line)
    rows[FIRST:FIRST+3] = result


def stage(maps):
    if "M453" in maps:
        project(maps["M453"], True)


def original(room, mid="M453"):
    raw = deepcopy(room)
    if mid == "M453":
        project(raw, False)
    return raw
