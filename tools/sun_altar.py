"""M223. Insert only the physical actions at the sun mirror and its sealed box."""
from copy import deepcopy

from kudo_staging import code
from shrine_gate import body, plain

PREFIX = "::Rokugan.sunAltar("


def cue(key):
    return code(f'{PREFIX}"{key}");')


def stage(maps):
    if "M223" not in maps:
        return
    room = maps["M223"]
    for n in (5, 6):
        event = room["event"][f"#{n}#"]
        assert len(event["page"]) == 1 and event["page"][0]["trigger"] == 1
        seq = body(room, n)
        bare = deepcopy(seq)
        plain(bare, PREFIX)
        intro, *tail = deepcopy(bare)
        assert intro["cmd"] == "cmd_showmsg"
        if n == 6:
            assert "offering box sealed with a sun-ward" in intro["text"] and not tail
            staged = [cue("seal"), intro, cue("end")]
        else:
            assert "mirror on the altar" in intro["text"]
            menu, = tail
            pray, rest, leave = menu["cmdblocks"]
            assert not leave and "cleanseTaint" in pray[0]["code"]
            assert pray[1]["reqs"] == [dict(lvar="W", op=">=", rvar=1)]
            hpmp, present, response = rest
            assert hpmp["cmd"] == "cmd_hpmp" and hpmp["pid"] == "MP"
            assert "P101" in present["code"] and response["reqs"] == [dict(lvar="W", op="==", rvar=True)]
            for test, keys in ((pray[1], ("cloud", "clear")), (response, ("rensei", "guest"))):
                for arm, key in zip(test["cmdblocks"], keys, strict=True):
                    line, = arm
                    assert line["cmd"] == "cmd_showmsg"
                    arm[:] = [cue(key), line, cue("end")]
            staged = [cue("mirror"), intro, cue("end"), menu]
        assert seq in (bare, staged)
        seq[:] = staged


def original(room, mid):
    raw = deepcopy(room)
    if mid == "M223":
        for n in (5, 6):
            plain(body(raw, n), PREFIX)
    return raw
