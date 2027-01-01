"""Apply the timing-bout hints after the academy, dawn, letter and duel scenes.

The ordinary School techniques and the original recording keys stay in their
source modules. Four new challenges join the four original story bouts.
"""
from pack_voices import key


SCHOOL = ("Outside duels, use Rensei's School menu. Each turn spent on Focus adds one stack. "
          "At three stacks, Strike always scores a critical hit.")
RULES = "Tap Action to build Focus. Attack starts the bar. Press again to strike. Red wins cleanly, yellow wins sloppily, green misses."
PRACTICE = "Wooden swords. One touch wins. You can try again for free. " + RULES
YASURUGI = "A lethal challenge. A loss ends the game. " + RULES
MASANORI = "Watch his guard. One cut for first blood. " + RULES
CHALLENGE = "Rensei will face his father alone. A short blade slows the timing bar."

def hints(maps):
    """Find each original instruction in its own event, including both yard routes."""
    for mid, number, page, group, edits in (
        ("M200", 6, 1, 27, (("1079670275", SCHOOL, 1), ("1888629886", PRACTICE, 1))),
        ("M208", 5, 1, 32, (("-1052659302", YASURUGI, 1),)),
        ("M209", 15, 1, 31, (("-1052659302", YASURUGI, 2),)),
        ("M235", 8, 1, 47, (("89106318", MASANORI, 1),)),
        ("M507", 97, 0, None, (("1520337134", CHALLENGE, 1),)),
    ):
        if mid not in maps:
            continue
        commands = list(_walk(maps[mid]["event"][f"#{number}#"]["page"][page]["cmdblock"]))
        if group is not None:
            battle, = [i for i, c in enumerate(commands) if c.get("gid") == group]
            commands = commands[:battle]
        for old, text, count in edits:
            targets = [c for c in commands if c["cmd"] == "cmd_showmsg" and c["name"] == ""
                       and (c["text"] == text or key("", c["text"]) == old)]
            if len(targets) != count:
                raise ValueError(f"Check the duel instructions in {mid} #{number} p{page}")
            for c in targets:
                yield c, text


def _walk(block):
    for c in block:
        yield c
        for branch in c.get("cmdblocks", []):
            yield from _walk(branch)


def stage(maps):
    for command, text in list(hints(maps)):
        command["text"] = text
    extra_bouts(maps)


def extra_bouts(maps):
    """Keep scripted challenges out of the ordinary encounter tables."""
    if "M001" not in maps:
        return
    from copy import deepcopy
    groups = maps["M001"]["encount"]
    for gid, enemy, mid, name in (
            (177, "E209", "M883", "cakon_first_blood"),
            (178, "E314", "M825", "rope_line"),
            (179, "E662", "M822", "umbrella_challenge"),
            (180, "E206", "M888", "sparrow_practice")):
        row = deepcopy(next(x for x in groups if x["gid"] == 27))
        row.update(gid=gid, name=f"Scripted (b_{name})", escape=False, mapid=mid)
        row["enemies"][0]["id"] = enemy
        existing = [x for x in groups if x["gid"] == gid]
        if not existing:
            groups.append(row)
        elif existing != [row]:
            raise ValueError(f"Duel group {gid} already taken")

    def line(name, text):
        return dict(cmd="cmd_showmsg", name=name, text=text, key="message_talk", uiclose=2)

    def duel(gid):
        return dict(cmd="cmd_battle1", gid=gid, mapid="M001", bgmid=None, keeprset=False, losefunc=1)

    def check(key, value, yes, no=None):
        return dict(cmd="cmd_if", reqs=[dict(lvar=key, op="==", rvar=value)], cmdblocks=[yes, no or []])

    def who(pid):
        return dict(cmd="cmd_script", desc="SCRIPT",
                    code=f'W = !!::rpgstat.members.find(@(p) p && p["dataid"] == "{pid}");')

    def choice(text, yes, other, no):
        return dict(cmd="cmd_choices", backenable=False, pos=dict(left=430, right=430, y=380),
                    text0=text, text1=other, cmdblocks=[yes, no])

    def block(mid, n):
        return maps[mid]["event"][f"#{n}#"]["page"][0]["cmdblock"]

    def present(rows, n):
        return any(i.get("gid")==n for i in _walk(rows))

    school = next(i for i in _walk(maps["M415"]["event"]["#2#"]["page"][1]["cmdblock"]) if i["cmd"]=="cmd_choices" and "Wind Technique" in i["text1"])
    wind = school["cmdblocks"][1]
    if not present(wind, 177):
        assert any(i.get("lvar")=="G1039" and i["rvar"]==2 for i in wind)
        wind.extend([line("Quayside bushi", "What makes you think you're worthy of that sword, ronin?"),
                     line("Sayo", "It was my mother's. What makes you think I owe you an answer?"),
                     line("Quayside bushi", "First blood, then. One draw."),
                     line("Sayo", "First blood. And if it's yours, you carry my basket."),
                     line("", RULES), duel(177),
                     check("RESULT", 1, [line("Sayo", "By the handle. Mind the eggs.")],
                           [line("Sayo", "Your point. Hold still while I tie this off.")]),
                     line("Quayside bushi", "Wait. That woman by the piling!")] )

    lane = block("M214", 9)
    if not present(lane, 178):
        menu = next(i for i in lane if i["cmd"]=="cmd_choices")
        menu["text2"] = "Challenge him with practice swords."
        menu["cmdblocks"].append([
            line("Kakita Rensei", "That spear won't settle whose orders stand. One touch with the practice swords?"),
            line("Seduced Sentry", "One touch. If you win, I'll lift the rope."), duel(178),
            check("RESULT", 1, [line("Seduced Sentry", "Through you go. I'll answer for it."),
                                dict(cmd="cmd_compute", lvar="G355", op="=", rvar=True)],
                  [line("Seduced Sentry", "The rope stays. Best try another way.")])])

    rain = block("M201", 85)
    if not present(rain, 179):
        j = next(j for j,c in enumerate(rain) if c["cmd"]=="cmd_battle1" and c["mapid"]=="M203")
        fight = rain[j]
        option = choice("Fight the bandits.", [fight], "Offer a bout for the umbrellas.", [
            line("Kakita Rensei", "You there, under the blue one. One touch with wooden swords. If I win, you fold the lot."),
            line("Road Bandit", "And if I win, we walk away with them."), duel(179),
            check("RESULT", 1, [line("Road Bandit", "All right, lads. Start folding.")],
                  [line("Road Bandit", "A deal's a deal. Bring a better guard next time."), dict(cmd="cmd_ret")])])
        rain[j:j+1] = [who("P101"), check("W", True, [option], [deepcopy(fight)])]

    # Keep the original paid hire choice intact. A returning duelist can practise
    # for the Hard reward without paying or changing hireling ownership.
    sparrow = maps["M424"]["event"]["#25#"]
    pages = sparrow["page"]
    if not any(present(p["cmdblock"],180) for p in pages):
        special = deepcopy(pages[0])
        rows = special["cmdblock"]
        spar = choice("Ask about hiring.", [], "Practise for one touch.", [
            line("Sparrow Ronin", "You know the river step. Show me how you stop."),
            line("Sayo", "With a wooden blade, if you don't mind. I need both sleeves today."),
            duel(180),
            check("RESULT", 1, [line("Sparrow Ronin", "There. Right on the seam.")],
                  [line("Sparrow Ronin", "You watched my sword. Watch my feet next time.")]),
            dict(cmd="cmd_ret")])
        rows[1:1] = [who("P107"), check("W",True,[spar])]
        pages.append(special)
    # RPGEvent selects a single page. The practice page must also require
    # the ordinary Sparrow to be at the village and available for hire.
    practice, = [p for p in pages if present(p["cmdblock"], 180)]
    available = pages[0].get("reqs") or sparrow["reqs0"]
    practice["reqs"] = deepcopy(available) + [dict(lvar="G1039",op="==",rvar=2)]
