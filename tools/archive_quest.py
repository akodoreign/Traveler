"""Shelf nine. A retreat leaves the guardians on watch and the seal intact."""
from kudo_staging import code, either, event, flag, msg, page, setv, wait

CAPTAIN = code('W = !!::rpgstat.members.find(@(p) p && p["dataid"] == "P101");')
WAITING = [flag(k, False) for k in ("G425", "G426", "G429", "G434", "G1207")]
PENDING = [flag("G420"), *WAITING]
HAVE_PLAY = code('W = (::rpgstat.countItems("I147",false)>0 || '
                 '!!::rpgstat.storage.find(@(i) i && i.dataid=="I147"));')
END = code('::Rokugan.dojiShelf("end");')
GOAL = '''    if( pid=="P101" && (cur=="M233" || cur=="M232" || cur=="M508") && ("M555" in road.dist)
            && ::rpgvar["G1227"]==235 && ::rpgvar["G425"] && !::rpgvar["G426"]
            && !::rpgvar["G434"] && !::rpgvar["G1207"]) return ["M555",37.0,25.5];
    if( pid=="P101" && ("M233" in road.dist) && ::rpgvar["G420"]
            && !::rpgvar["G425"] && !::rpgvar["G426"] && !::rpgvar["G429"]
            && !::rpgvar["G434"] && !::rpgvar["G1207"]) return ["M233",14.91,8.03];'''


def shot(k, ms):
    return [code(f'::Rokugan.dojiShelf("{k}");'), wait(ms)]


def require(text, check=False):
    # A Check at the box should not carry through to the neighbouring lectern.
    leave = [code("::rpgstage.searchpush = 0;")] if check else []
    return [CAPTAIN, either([flag("W", False)], [msg(text), *leave, dict(cmd="cmd_ret")])]


def retreat(x, z):
    # Return to a clear tile outside the encounter before touch can retrigger.
    return either([flag("RESULT", 1)], [], [
        code(f"::Rokugan.roadMotion.walk(::rpgstage,0,{x},{z},1280.);"),
        wait(1380), dict(cmd="cmd_ret")])


def stage(maps):
    if "M232" in maps:
        spirits(maps["M232"]["event"])
    room = maps["M233"]["event"]
    opening = room["#5#"]["page"][0]["cmdblock"][0]
    if "#86#" in room:
        check = room["#86#"]
        if (check["reqs0"] != PENDING or check["name"] != "*custom-86"
                or check["pos"] != [29.82, 2, 16.06, 2]
                or opening["reqs"] != [flag("G420", False), *WAITING]):
            raise ValueError("The shelf nine interaction must have its own number")
        return
    s = opening["cmdblocks"][0]
    if (opening["reqs"] != [flag("G420", False)] or len(s)!=9
            or s[0] != setv("G420") or s[2].get("gid") != 46 or s[3] != s[0]
            or s[6].get("itemid") != "I147" or s[8] != setv("G425")):
        raise ValueError("Review the guardian, the play and the handover")
    # Rebuilt rooms before the expression and interaction passes carry raw defaults.
    room["#5#"]["spawndist"] = 5
    s[5].setdefault("emo", "neutral")
    opening["reqs"] += WAITING
    opening["cmdblocks"][0] = [
        *require("Bring Kakita Rensei to confront the guardian of shelf nine."),
        *shot("appear", 1940), s[1], *shot("bar", 920), END,
        s[2], retreat(16.0, 5.24), s[3],
        *shot("seal", 1420), END,
        msg("Open the box with the red seal on the west side of this aisle.")]
    collect = [
        *require("Bring Kakita Rensei back to open the box.", check=True),
        *shot("open", 1850), s[4], *shot("read", 2340), s[5], END,
        HAVE_PLAY, either([flag("W", False)], s[6:8]),
        code("::rpgstage.searchpush = 0;"), s[8],
        either([flag("G424", False)], [
            msg("The third lectern is across the aisle. Rehearse the play tonight in the castle's north garden.")],
            [msg("Objective: find out if the play works. The old kabuki stage in the castle's north garden, tonight.")]),
        dict(setv("G1227", 235), desc="Shelf nine")]
    e = event(86, [29.82, 2, 16.06, 2], [page(collect, None, 1)])
    e.update(reqs0=PENDING, spawndist=5)
    e["mdl"]["r"] = [0, 1.0, 0, .72, 2.0, .94]
    room["#86#"] = e


# One fix pass inserts Rensei's surprised line in a raw map, another updates
# its wording. Keep its insertion marker visible to both old and new builds.
PAPER_LINE = dict(msg("The library's guarding itself. Of course it is."),
                  name="Kakita Rensei", emo="surprised", act="surprise", rtfx="860e1840eabe")


def spirits(events):
    root = events["#6#"]["page"][0]["cmdblock"][0]
    old = root["cmdblocks"][0]
    if root["reqs"] != [flag("G419", False)]:
        raise ValueError("Check the sealed stacks encounter")
    if old[0] == code('::Rokugan.paperFold("stir");'):
        return
    win = setv("G419")
    if (len(old) not in (4, 5) or old[0] != win or old[-1] != win
            or old[-2].get("gid") != 45 or "Paper stirs" not in old[1].get("text", "")):
        raise ValueError("Check the paper spirits, encounter and narrator")
    reply = old[2] if len(old) == 5 else PAPER_LINE
    if reply.get("rtfx") != PAPER_LINE["rtfx"] or reply.get("name") != "Kakita Rensei":
        raise ValueError("Check the speaker in the sealed stacks")
    # The monk's warning is optional. Neither route is a condition on this cue.
    line = dict(either([flag("W")], [reply]), rtfx=reply["rtfx"])
    lose = either([flag("RESULT", 1)], [], [
        code('::Rokugan.paperFold("retreat");'), wait(1430), dict(cmd="cmd_ret")])
    root["cmdblocks"][0] = [
        code('::Rokugan.paperFold("stir");'), wait(1880), old[1],
        code('::Rokugan.paperFold("rise");'), wait(1590), CAPTAIN, line,
        code('::Rokugan.paperFold("end");'), old[-2], lose, win]
