"""Wake-time choices shared by X014 and the masked inn at the Crimson Blossom."""
from copy import deepcopy


MORNING = "Morning (6 am tomorrow)"
EVENING = "${::Rokugan.innEveningLabel()}"
CANCEL = "Not now."


def evening_wake():
    return {"cmd": "cmd_script", "desc": "RT evening rest", "code": "::Rokugan.innEvening();"}


def hotel(menu):
    # Leave the first branch intact for story bookings and their voiced goodbyes.
    # Rebuild the shorter stay from the same fade, free healing and reserve recovery.
    night = menu["cmdblocks"][0]
    commands = [c["cmd"] for c in night]
    start = commands.index("cmd_showui")
    reveal = commands.index("cmd_screenfxoff", start)
    reserve = next(c for c in night if c.get("desc") == "RT reserve rest")
    if commands[reveal + 1] != "cmd_wait" or night[-1].get("desc") != "RT rest quest":
        raise ValueError("Check X014 rest timing before generating the evening stay")
    evening = night[start:reveal] + [reserve, evening_wake()] + night[reveal:reveal + 2]
    # Back always selects the last branch.
    menu.update(text0=MORNING, text1=EVENING, text2=CANCEL, cmdblocks=[night, deepcopy(evening), []])


def blossom(choices, rest, rested):
    night = {"cmd": "cmd_script", "desc": "RT rest quest", "code": "::Rokugan.innRestQuest();"}
    return choices((MORNING, rest + [rested, night]),
                   (EVENING, deepcopy(rest) + [evening_wake(), deepcopy(rested)]),
                   (CANCEL, []))
