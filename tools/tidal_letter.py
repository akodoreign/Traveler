"""Let the visible escort receive the letter at the first crossing."""
from archive_quest import CAPTAIN, code, either, flag, setv, wait


MARKER = """    // A party with a different traveler in front can still deliver the letter.
    // The tracked quest and ordinary destination have first refusal.
    if(!best && !tid && (cur=="M212" || cur=="M213" || cur=="M219")
            && ::rpgvar["G1227"]==25 && ::rpgvar["G377"] && !::rpgvar["G378"]
            && !::rpgvar["G351"] && !::rpgvar["G352"] && !::rpgvar["G379"]
            && !::rpgvar["G358"] && !::rpgvar["G361"] && !::rpgvar["G362"]
            && !::rpgvar["G385"] && !::rpgvar["G434"] && !::rpgvar["G1207"]
            && ("M219" in road.dist) && this.journalPartyHas("P101"))
        return ["M219",11.5,5.5];"""


def action(k, ms=0):
    return [code(f'::Rokugan.tidalBeat("{k}");')] + ([wait(ms)] if ms else [])


def crossing(e):
    event = e["#3#"]
    guard = event["page"][0]["cmdblock"][0]
    if guard["reqs"] != [flag("G377",False), flag("G347")]:
        raise ValueError("Review the Crane crossing trigger")
    b = guard["cmdblocks"][0]
    if b[0] == CAPTAIN:
        return
    claim, arrival, invite, met, find, branch, note, *tail = b
    if not (claim == setv("G377") and "Crab in borrowed court clothes" in arrival.get("text","")
            and 'crossJoin( "P100")' in invite.get("code","") and met == setv("G1660")
            and "P100" in find.get("code","") and branch["reqs"] == [flag("W")]
            and "Natsuko joins as a guest" in note.get("text","")):
        raise ValueError("Review the escort, history flag and admission")
    hers, his = branch["cmdblocks"]
    if len(hers) != 4 or not his or "G368" not in str(his) or "P123" not in str(his):
        raise ValueError("Keep the Goro route")
    # The normal four plus a fifth traveler fit. Imported parties may have
    # all eight places filled. crossJoin leaves a full formation unchanged.
    joining = code('W = "P100" in ::Rokugan.crossGuests();')
    give = action("pass",1840)
    female = [*action("colleague",1360), joining,
              either([flag("W")], [arrival]), *give, hers[0],
              *action("reply",795), *hers[1:], *action("cross",1710),
              *action("end"), met, joining, either([flag("W")], [note])]
    # G368 records a past recruitment. The live Support roster also accounts
    # for spent calls, displacement and Goro fighting in formation himself.
    goro = code('W = !!::rpgstat.members.find(@(p) p && p["dataid"]=="P123") || ::Rokugan.canAskGuest(7);')
    if his[0].get("reqs") != [flag("G368")]:
        raise ValueError("Check the two introductions for Hiruma Goro")
    introduce = dict(his[0],reqs=[flag("W")])
    male = [*action("guard",885), goro, introduce, *give, *action("reply",380),
            his[1], *action("cross",1710), *action("end"), *his[2:]]
    # Rensei's introduction can never belong to a visiting party.
    guard["cmdblocks"][0] = [
        CAPTAIN, either([flag("W",False)],[dict(cmd="cmd_ret")]),
        invite, wait(445), find, either([flag("W")],female,male),
        claim, *tail]


def stage(maps):
    if "M212" in maps:
        crossing(maps["M212"]["event"])
