"""The White Squid shrine. Escaping from Katsuo leaves the fight unfinished."""
from kudo_staging import code, either, flag, page, setv, wait


def stage(maps):
    pages = maps["M227"]["event"]["#5#"]["page"]
    commands = pages[0]["cmdblock"][0]["cmdblocks"][0]
    # The final script edit adds two turns. Locate the truce in either
    # form, then insist on both victory flags immediately downstream.
    idx, = [i for i,cmd in enumerate(commands) if cmd.get("reqs")==[flag("G397")]]
    check = commands
    if commands[idx+2] == code('::Rokugan.whiteSash("taken");'):
        import white_sash
        check = white_sash.branch(white_sash.original(maps["M227"]))
    if (check[0] != setv("G414") or check[idx+1] != setv("G400")
            or check[idx+3] != setv("G401")):
        raise ValueError("Inspect the capture and handoff at M227 #5")
    choice = commands[idx]
    for block, group in zip(choice["cmdblocks"], (38, 39), strict=True):
        if block[0]["cmd"] != "cmd_battle1" or block[0]["gid"] != group:
            raise ValueError("Check the shrine defenders")
        # The fight restores the field east of the tunnel bend. Retreat
        # west of the trigger before rearming it, so there is time to leave.
        back = [code("::Rokugan.roadMotion.walk(::rpgstage,0,33.55,12.,1420.);"),
                wait(1550), setv("G414", False), dict(cmd="cmd_ret")]
        test = either([flag("RESULT", 1)], [], back)
        if len(block) == 1:
            block.append(test)
        elif block[1:] != [test]:
            raise ValueError("Check the result of the shrine battle")
    # Older interrupted visits could have the introduction latch without
    # a capture. A restored victory or later trip must never reset it.
    repair = page([setv("G414", False)], [flag("G414"), flag("G400", False),
                  flag("G401", False), flag("G415", False), flag("G402", False)], 6)
    if len(pages) == 1:
        pages.append(repair)
    elif pages[1:] != [repair]:
        raise ValueError("Check the old shrine arrival")
