"""The reopened shrine bell, cleansing water and four meditations."""
from copy import deepcopy
from kudo_staging import code

SHRINES = {"M241": (18,), "M252": (12, 24), "M254": (3,)}
RITES = "::Rokugan.shrineGate("
GUARD = "::Rokugan.hirutoGate("


def body(room, n):
    return room["event"][f"#{n}#"]["page"][0]["cmdblock"]


def plain(seq, director):
    seq[:] = [c for c in seq if not c.get("code", "").startswith(director)]
    for cmd in seq:
        for branch in cmd.get("cmdblocks", ()):
            plain(branch, director)


def original(room, mid):
    room = deepcopy(room)
    if mid == "M241":
        plain(body(room, 3), GUARD)
    for n in SHRINES.get(mid, ()):
        plain(body(room, n), RITES)
    return room


def cue(key, director=RITES):
    return code(f'{director}"{key}");')


def project(seq, n, guard=False):
    bare = deepcopy(seq)
    plain(bare, GUARD if guard else RITES)
    out = deepcopy(bare)
    if guard:
        assert len(out) == 2 and out[0]["cmd"] == "cmd_showmsg"
        assert out[1]["cmd"] == "cmd_move" and out[1]["pos"] == [-2, 0]
        out = [cue("halt", GUARD), *out, cue("end", GUARD)]
    else:
        desc, menu = out
        pray, rest, leave = menu["cmdblocks"]
        assert "cleanseTaint" in pray[0]["code"]
        assert pray[1]["reqs"] == [dict(lvar="W", op=">=", rvar=1)]
        assert not leave and rest[0]["cmd"] == "cmd_hpmp" and rest[0]["pid"] == "MP"
        assert rest[1]["text"].startswith("Haruki kneels" if n == 24 else "Shizue kneels")
        for arm, key in zip(pray[1]["cmdblocks"], ("cloud", "clear"), strict=True):
            assert len(arm) == 1 and arm[0]["cmd"] == "cmd_showmsg"
            arm[:] = [cue(key), arm[0], cue("end")]
        rest[:] = [rest[0], cue("kneel"), rest[1], cue("end")]
        if n == 18:
            assert "a bell rings" in desc["text"]
            out = [cue("bell"), desc, cue("end"), menu]
    assert seq in (bare, out)
    seq[:] = out


def stage(maps):
    for mid, indices in SHRINES.items():
        if mid in maps:
            for n in indices:
                project(body(maps[mid], n), n)
            if mid == "M241":
                project(body(maps[mid], 3), 3, guard=True)
