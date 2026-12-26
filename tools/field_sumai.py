"""Route Natsuko's bouts after quarry choreography is authored, keeping each verdict once."""
import re

from kudo_staging import code, either, flag, setv

LAST = "G1231"  # Same return contract as the other minigames.
OPPONENT = re.compile(r'::Rokugan\.sumaiMatch\( "P100", ("[^"]+", "EP\d+", \d+)\);')
STORY = '::Rokugan.sumaiBegin( "P100"); ::Rokugan.soloBegin( "P100");'


def is_result(value):
    return [{"lvar": LAST, "op": "==", "rvar": value}]


def one_finish(block):
    """Keep the outside replay for fallback combat and the deliberate second loss."""
    if not block or block[0].get("code") != '::Rokugan.quarryBeat("pair");':
        return
    if block[2].get("code") == '::Rokugan.quarryBeat("yield");':
        return
    assert block[2].get("code") in ('::Rokugan.quarryBeat("throw");', '::Rokugan.quarryBeat("tumble");')
    for j in range(len(block) - 2, -1, -1):
        if block[j].get("code", "").startswith("::Rokugan.quarryBeat("):
            assert block[j+1]["cmd"] == "cmd_wait"
            block[j:j+2] = [either(is_result(0), block[j:j+2])]


def upgrade(block):
    for i, cmd in enumerate(block):
        source = cmd.get("code", "")
        if "::Rokugan.fieldSumai(" in source:
            return 0
        foe = OPPONENT.fullmatch(source)
        if not foe and source != STORY:
            continue
        setup, battle, restore, verdict = block[i:i+4]
        assert battle["cmd"] == "cmd_battle1" and battle["gid"] == (900 if foe else 6)
        assert "sumaiEnd" in restore["code"] and verdict["cmd"] == "cmd_if"
        assert verdict["reqs"] == [{"lvar": "RESULT", "op": "==", "rvar": 1}]
        fight = foe[1] if foe else '"Gonta", "EP342", 35'
        fallback = [setup, battle, restore,
                    either(verdict["reqs"], [code("W = true;")], [code("W = false;")])]
        verdict["reqs"] = [flag("W")]
        if '"EP342"' in fight:
            win, lose = verdict["cmdblocks"]
            one_finish(win)
            one_finish(lose if foe else lose[1]["cmdblocks"][1])
        block[i:i+3] = [
            setv(LAST, 0),
            code(f'::rpgvar["{LAST}"] = ::Rokugan.fieldSumai({fight});'),
            either(is_result(0), fallback, [code('W = ::rpgvar["G1231"] == 1;')]),
        ]
        return 1
    return sum(upgrade(child) for cmd in block for child in cmd.get("cmdblocks", []))


def apply(maps):
    count = 0
    for mid in ("M101", "M103", "M104", "M141", "M151", "M172", "M500", "M535"):
        for event in maps[mid]["event"].values():
            for page in event.get("page", []):
                count += upgrade(page.get("cmdblock") or [])
    return count
