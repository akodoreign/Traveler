"""Keep one particular escort on assignment between the tents and the ridge."""
from archive_quest import CAPTAIN, code, either, flag, msg, setv, wait

PARTNER = code("W = ::Rokugan.craneCompanion();")
SPLIT = [flag("G353", 1)]
REJOIN = code("::Rokugan.craneRejoin();")
DROPPED = code("::Rokugan.craneDepart();")
CLEAR = code("::rpgstage.searchpush = 0;")
RET = {"cmd":"cmd_ret"}


def access(what=""):
    return [CAPTAIN, either([flag("W", False)], ([msg(what), CLEAR] if what else []) + [RET])]


def step(k, ms):
    return [code(f'::Rokugan.craneBeat("{k}");'), wait(ms), code('::Rokugan.craneBeat("end");')]


def nonvictory(x, z, extra=()):
    return either([flag("RESULT", 1)], [], [
        *extra, code(f"::Rokugan.roadMotion.walk(::rpgstage,0,{x},{z},1140.);"),
        wait(1230), RET])


def touch(room, n):
    return room[f"#{n}#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def check(room, n):
    return room[f"#{n}#"]["page"][0]["cmdblock"]


def night(tents):
    # Someone who came around the flank already saw the sentries. Do not
    # tell them the armies have just arrived or start a belated assignment.
    event = check(tents,4)[0]
    first = [flag("G380",False),flag("G352")]
    only = first + [flag("G354",False),flag("G355",False),flag("G356",0),
                    flag("G357",False),flag("G358",False)]
    if event.get("reqs") not in (first,only):
        raise ValueError("Check the entrance to the border conference")
    event["reqs"] = only
    opening = touch(tents,4)
    if opening[0]==CAPTAIN and DROPPED in opening[-2]["cmdblocks"][0]:
        return
    claim, intro, riders, send = opening
    test, said, remove = send["cmdblocks"][0]
    if (claim != setv("G380") or send["reqs"] != SPLIT or remove.get("playerid") != "P123"
            or "P100" not in test.get("code","") or remove.get("slot") is not None):
        raise ValueError("Check the two camps and the departing party member")
    send["cmdblocks"][0] = [PARTNER, said, *step("part",2420), DROPPED]
    # Opening from a transfer can briefly precede follower construction.
    opening[:] = [*access(), intro, riders, send, claim]
    for n, gid in ((8,33), (13,34)):
        combat = touch(tents,n)
        done, warning, battle, *reply = combat
        if done!=setv("G354" if n==8 else "G355") or battle.get("gid")!=gid:
            raise ValueError("Check the sentry battle")
        x,_,z,_=tents[f"#{n}#"]["pos"]
        combat[:] = [*access(), warning, battle, nonvictory(x/2-2.3,z/2), done, *reply]
    charm = check(tents,9)
    charm[:] = [*access("The sentry watches the lane. Bring Rensei to speak to him."),*charm,CLEAR]
    meeting = check(tents,15)
    talk = next(c for c in meeting if c.get("reqs")==[flag("G353",2)])
    away = talk["cmdblocks"][1]
    if "P100" not in away[0].get("code","") or "playing us like a drum" not in away[-1].get("text",""):
        raise ValueError("Keep the report separate from the visit")
    away[0] = PARTNER
    # A saved party that bypassed the camp entrance never split up.
    index = meeting.index(talk)
    meeting[index:index+1] = [code('W = ::rpgvar.G353==2 || !::rpgvar.G380;'), dict(talk,reqs=[flag('W')])]
    meeting[:] = [*access("The general is buckling on his armour. Bring Rensei to speak to him."), *meeting, CLEAR]


def ridge(room):
    start = touch(room,7)
    if start[0]==CAPTAIN and REJOIN in start[2]["cmdblocks"][0]:
        return
    claim, welcome, *rest = start
    test, said, crowded, yosai, add = welcome["cmdblocks"][0]
    i = next(i for i,c in enumerate(rest) if c.get("gid")==35)
    if (claim!=setv("G381") or welcome["reqs"]!=SPLIT or rest[i+1]!=setv("G358")
            or add.get("playerid")!="P123" or add["slot"]!=-1 or "P132" not in crowded.get("code","")):
        raise ValueError("Check the ridge reunion and the generals")
    # A real overflow is possible only if the party filled the departing
    # escort's place. Do not send Yosai away for a stand-in on the road.
    welcome["reqs"] = SPLIT + [flag('G380')]
    welcome["cmdblocks"][0] = [PARTNER, said, *step("back",2290),
        code("W = ::Rokugan.craneOverflow();"), yosai, REJOIN]
    x,_,z,_ = room["#7#"]["pos"]
    start[:] = [*access(), welcome, *rest[:i], code("::Rokugan.craneDawn();"), rest[i],
                nonvictory(x/2-2.3,z/2,[code("::Rokugan.craneRetry();")]),
                claim, code("::Rokugan.craneDone();"), *rest[i+1:]]


def departure_party(tents):
    # A Hiruma can leave without being the captain's last companion.
    # Check the actual slots before craneDepart, including a borrowed Goro.
    split = touch(tents, 4)[-2]["cmdblocks"][0]
    assert split[0] == PARTNER and split[-1] == DROPPED
    for arm, pid in zip(split[1]["cmdblocks"], ("P100", "P123")):
        check = code('W = !!::rpgstat.members.find(@(p) p && p["dataid"] != "P101" && p["dataid"] != "' + pid + '");')
        line, = arm if len(arm) == 1 else arm[1]["cmdblocks"][1]
        suffix = " Rensei goes on alone."
        assert line["text"].endswith("Crab lines." + suffix)
        short = dict(line, text=line["text"][:-len(suffix)])
        staged = [check, either([flag("W")], [short], [line])]
        assert arm in ([line], staged)
        arm[:] = staged


def stage(maps):
    if "M214" in maps:
        night(maps["M214"]["event"])
        departure_party(maps["M214"]["event"])
    if "M215" in maps:
        ridge(maps["M215"]["event"])
