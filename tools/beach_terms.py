"""A real white flag on Heavenly Sheen, the open cove and a reversible cliff approach."""
from kudo_staging import code, either, flag, msg, choice, setv, wait

FINISHED = [flag(k, False) for k in ("G400", "G401", "G415", "G402")]
FLAG = [flag("G396", False), flag("G397", False)] + FINISHED
SENTRY = [flag("G397", False)] + FINISHED
ROSTER = code('W = !!::rpgstat.members.find(@(p) p && p["dataid"] == "P101");')


def beat(name, ms):
    return [code('::Rokugan.whiteFlagBeat("' + name + '");'), wait(ms)]


def island(e):
    man = e["#3#"]
    meeting = e["#4#"]
    gate = meeting["page"][0]["cmdblock"][0]
    terms = gate["cmdblocks"][0]
    # Do not pass the pickup press straight to the new Empty page.
    pickup = e["#5#"]["page"][0]["cmdblock"]
    if (pickup[1].get("itemid") != "I145" or pickup[-1] != setv("G398")):
        raise ValueError("Check the wrecked crate")
    clear = code("::rpgstage.searchpush = 0;")
    if pickup[-2] != clear:
        pickup.insert(-1, clear)
    if gate["reqs"] == FLAG:
        return
    if (gate["reqs"] != FLAG[:1] or man["mdlid"] != "EP540"
            or terms[0] != setv("G396") or terms[6] != terms[0]
            or terms[5]["text0"] != "Grant safe passage."):
        raise ValueError("Inspect the meeting on the beach")
    # Keep Ryohei present for his lines and his walk. A truce in an
    # older save stands even if the player has no G396 record.
    man["reqs0"] = gate["reqs"] = FLAG
    man["spawndist"] = 5
    meeting["mdl"]["r"][3] = 3.94
    terms[0] = either([flag("G396", False)], [ROSTER, either([flag("W", False)], [
        msg("The man under the white flag is waiting for Captain Kakita."),
        dict(cmd="cmd_ret")]), *beat("meet", 1580)])
    grant, refuse = terms[5]["cmdblocks"]
    if grant[-1] != setv("G397"):
        raise ValueError("Check safe passage")
    grant[-1:-1] = beat("shore", 3480)
    refuse.extend(beat("loose", 1490) + beat("cliff", 3480))
    use = e["#6#"]["page"][1]["cmdblock"][-1]["cmdblocks"][0]
    if use[0]["dest"]["mapid"] != "M227":
        raise ValueError("Check the hidden cove")
    use[:0] = beat("inside", 2240)


def shrine(e):
    man = e["#4#"]
    gate = e["#5#"]["page"][0]["cmdblock"][0]
    seq = gate["cmdblocks"][0]
    if seq[1].get("reqs") == FINISHED:
        return
    if (man["mdlid"] != "EP540" or gate["reqs"] != [flag("G414", False)]
            or seq[0] != setv("G414") or "Katsuo" not in seq[1]["text"]):
        raise ValueError("Check the two brothers at the shrine")
    # A meeting by itself says nothing about who is still defending Katsuo.
    man["reqs0"] = SENTRY
    man["spawndist"] = 5

    def back():
        return [code("::Rokugan.roadMotion.walk(::rpgstage,0,33.55,12.,1420.);"),
                wait(1550), setv("G414", False), dict(cmd="cmd_ret")]

    # Keep all the named turns in their original command slots. Nobody
    # commits to a truce or a refusal by approaching from the cliff.
    seq[1] = either(FINISHED, [
        ROSTER,
        either([flag("W", False)], [
            msg("Bring Captain Kakita to face the White Brother."), *back()]),
        either(FLAG[:2], [
            msg("A white flag still flies on the beach. If you go in now, both brothers will fight."),
            choice("Go back to the white flag.", [
                msg("Head west through both shrine doors. Look for the flag on the beach."),
                *back()], "Face both brothers.")]),
        seq[1]], [dict(cmd="cmd_ret")])


def stage(maps):
    island(maps["M225"]["event"])
    shrine(maps["M227"]["event"])
