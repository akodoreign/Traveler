"""The Garden inn. Resolve an exhausted G370 through actual service."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, page, setv, wait
from garden_lines import CHOICES, LINES, MOODS

TAG, STEP, STANDING = "garden_round", "G1680", "G370"
PAY, WORK, RETURN, DONE = 1, 2, 3, 4
PRICE = 60
COUNTER = (10.55, 7.48)
TABLE = (12.4, 8.75)
DEBT = flag(STANDING, 0, "<=")
FUNDS = flag("MONEY", PRICE, ">=")


def say(key):
    turns = []
    assert len(LINES[key]) == len(MOODS[key])
    for (who, text), mood in zip(LINES[key], MOODS[key]):
        row = msg(text, who)
        if mood:
            row["emo"] = mood
        turns.append(row)
    return turns


def beat(name, duration):
    return [code(f'::Rokugan.gardenTeaBeat("{name}");'), wait(duration)]


def present(yes):
    # The party flags can lag a formation change. Use the actual roster.
    return [code('W = !!::rpgstat.members.find( @( v) v && v["dataid"] == "P101");'),
            either([flag("W")], yes, say("away"))]


def hint(text):
    return code(f'::Rokugan.hudNotice("{text}",6600);')


def finish():
    return [setv(STEP, DONE), setv(STANDING, 3), hint("Garden standing restored.")]


def counter():
    def order(method):
        return [*say("pay" if method == PAY else "work"), *beat("carry", 1650),
                setv(STEP, method), hint("Serve the two guests at the table on the blue mat.")]

    a, b, c = CHOICES["offer"]
    menu = choice(a, [either([FUNDS], order(PAY), say("poor"))], b, order(WORK))
    menu["text2"] = c
    menu["cmdblocks"].append([])
    pickup = [*beat("counter", 780), *say("offer"), menu]
    empty = [*beat("return", 1690), *say("returned"),
             *present([either([DEBT, flag(STEP, RETURN)], finish())])]
    return present([either([flag(STEP, RETURN)], empty, pickup)])


def table():
    # Payment is the final commit, never a deposit. A pause during the
    # performance can replay the gestures without spending anything.
    paid = [*say("paid"), *present([either([DEBT, flag(STEP, PAY), FUNDS],
            [dict(cmd="cmd_moneyop", op=1, amount=PRICE), *finish()], say("short"))])]
    work = [*say("empties"), *beat("clear", 1520),
            *present([either([DEBT, flag(STEP, WORK)], [
                setv(STEP, RETURN), hint("Return both cups to the tray next to the innkeeper.")])])]
    apology, strong, light = say("serve")
    serve = [*beat("place", 1460), apology, strong, light,
             *beat("light", 2020), *beat("strong", 2350), *beat("sip", 3020),
             either([flag(STEP, PAY)], paid, work)]
    return present([either([flag(STEP, RETURN)], say("return_hint"), [
        either([flag(STEP, PAY, ">="), flag(STEP, WORK, "<=")], [
            either([flag(STEP, PAY), flag("MONEY", PRICE, "<")], say("short"), serve)],
            say("table_first"))])])


def apply(maps, gvars):
    row = dict(name="Tea at the Garden inn", type=2, defval=0)
    if gvars.setdefault(STEP, row) != row:
        raise ValueError("Inspect " + STEP)
    # The narrow south edge left only 24 cm of legal overlap once the
    # movement radius was subtracted. Preserve the existing return, span,
    # and landing on the other side of the path, including on old saves.
    exit_guard = maps["M211"]["event"]["#84#"]
    box = exit_guard["mdl"]["r"]
    if (exit_guard["role"] != "portal" or exit_guard["dest"] != dict(mapid="M210", evid=5)
            or exit_guard["pos"] != [61, 4, 2, 2] or box[:5] != [0, 1., 0, 30.5, 6.]
            or box[5] not in (.5, 1.05)):
        raise ValueError("Inspect the lantern garden exit")
    box[5] = 1.05
    # Returning to the dinner can succeed immediately. Selecting a new
    # page used to consume the same Check again and play the idle greeting.
    for mid, eid, clue in (("M211", 8, "G350"), ("M211", 9, "G349"), ("M210", 10, "G350")):
        root = maps[mid]["event"][f"#{eid}#"]["page"][0]["cmdblock"]
        menu = root[1]["cmdblocks"][0][0]
        available = menu["cmdblocks"][1][0]["cmdblocks"][1]
        success = available[2]["cmdblocks"][0]
        if success[-1] != setv(clue):
            raise ValueError(f"Check {mid} #{eid} Charm")
        clear = code("::rpgstage.searchpush = 0;")
        if success[-2] != clear:
            success.insert(-1, clear)
    records = maps["M902"]["event"]
    if records["#2#"]["mdlid"] != "EP339":
        raise ValueError("Check the innkeeper at M902 #2")

    def put(n, pos, model, facing, pages):
        key = f"#{n}#"
        if key in records and records[key].get("memo") != TAG:
            raise ValueError("Occupied M902 " + key)
        phases = []
        for tests, label, actions in pages:
            p = page([either(tests, actions)] if actions else [], tests, 1 if actions else 0)
            if label:
                p["searchtext"] = label
            phases.append(p)
        node = event(n, [pos[0]*2, 2, pos[1]*2, facing], phases, model)
        if model == "CE000":
            node["mdl"]["r"] = [0, .67, 0, .46, .74, .39]
        node.update(memo=TAG, spawndist=5, reqs0=pages[0][0] if len(pages) == 1 else None)
        records[key] = deepcopy(node)

    put(4, COUNTER, "CE000", 2, [([DEBT], "Make amends", counter())])
    put(5, (11.78, 9.05), "EP1116", 1, [([DEBT], "", [])])
    put(6, (13.02, 9.05), "EP1105", 3, [([DEBT], "", [])])
    put(7, TABLE, "CE000", 2, [
        ([DEBT], "Tea for two", table()),
        ([flag(STANDING, 0, ">"), flag(STEP, DONE)], "Tea rings", say("served"))])