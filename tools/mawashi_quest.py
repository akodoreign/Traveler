"""Shizue's mawashi: the belts, the six rivals of Shiro Akodo who challenge her for them, the Grand Champion's prize.
User 2026-12-23: "why don't we have mawashi for outfits, like give her a starter one, then have opponents through the castle
to challange to earn better ones with different wrestling moves. and you can earn one if you win the tourny on hard. similar
to what we do with kakita and hiruma" / "opponents similar to shosuro" / "since fists end up being the best weapon later if
trained lets have the given outfit for winning hard have a bunch of wrestling bare hand moves she can use in combat (the ones
she earned from the different outfits)" / "the enemies get in their sumo gear as well" / "crab and lion both have a school".

The one source of its words and numbers. python -X utf8 -E tools/mawashi_quest.py writes
  resource/sumai/mawashi.json (read by RokuganMawashi.sk and RokuganSumai.sk), data/armor.json A211-A218,
  data/skill.json S984-S990, data/gvar.json G2583, data/map.json (six rivals, the Sumai steward).
The models and cloth are tools/build_mawashi.py, the moves tools/blender/sumai_moves.py."""
import copy
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project")
OPEN = "G491"                                                               # the first contests at court are over
SPOT = "G2583"                                                              # a rival saw her: index + 1

# item: name, what it is, defence, look (texture), its finishing move, what it does in the ring
BELTS = [
    dict(id="A211", name="Practice Mawashi", pdef=16, look="practice", shape="plain", move=None, perk=None, skill=None,
         desc="The Ikoma school's lending belt. Washed, twice. In the ring: the moves she already knows."),
    dict(id="A212", name="Kitchen Mawashi", pdef=20, look="kitchen", shape="cords", move="hug", title="THE LONG PAUSE", perk="hearty", skill="S984",
         desc="Sea-blue, and it smells of ginger. In the ring: more health, and The Long Pause, a bear hug nobody talks through."),
    dict(id="A213", name="Charging Mawashi", pdef=22, look="charge", shape="cords", move="kick", title="THE STAMP OF APPROVAL", perk="charge", skill="S985",
         desc="Matsu red with claw marks. In the ring: a harder charge, and The Stamp of Approval, both feet at once."),
    dict(id="A214", name="Stable Mawashi", pdef=24, look="stable", shape="cords", move="swing", title="THE PAGE TURNER", perk="push", skill="S986",
         desc="Green as good pasture. In the ring: stronger pushing, and The Page Turner, round and round and off."),
    dict(id="A215", name="Shrine Mawashi", pdef=26, look="shrine", shape="cords", move="index", title="THE INDEX", perk="sight", skill="S987",
         desc="Violet with stars, blessed by accident. In the ring: more time to read a hold, and The Index: a hundred palms and one finger."),
    dict(id="A216", name="Barracks Mawashi", pdef=30, look="barracks", shape="cords", move="bomb", title="THE CLOSED BOOK", perk="tough", skill="S988",
         desc="Black and orange, regulation knot. In the ring: holds hurt less, and The Closed Book, from overhead, shut."),
    dict(id="A217", name="Terrace Mawashi", pdef=34, look="terrace", shape="cords", move="sweep", title="THE FOOTNOTE", perk="heels", skill="S989",
         desc="A sunset with flames on it. In the ring: heels that hold at the rope, and The Footnote, at the very bottom of the page."),
    dict(id="A218", name="Grand Champion's Mawashi", pdef=46, look="champion", shape="grand", move="splash", title="THE FALLING ARCHIVE", perk="crowd", skill="S990",
         desc="Green silk, the Lion's crest, and the white rope. With bare hands she fights as she wrestles: every move she has won, and fists that grow as she does. The Void does the rest."),
]

# The rivals: where they stand (map, block x, y, z), who they are, and all their words
RIVALS = [
    dict(id="daigoro", name="Ikoma Daigoro", tag="the Second Helping", mdl="EP495", bust="npc_zumiki_porter", belt="A212", map="M565", at=(96, 4, 20),
         push=0.044, gap=2500.0, ms=1200.0,
         calls=["\"Order up!\"", "\"Coming through!\"", "\"Hot! Hot! HOT!\""],
         intro=["The cook's apprentice. He lifts the rice barrels because nobody told him not to.", "His hugs have been banned from three weddings."],
         enter="From the castle kitchens! He has carried soup to every one of you. Tonight he carries HER!",
         hello="You! You're the archive lady who wrestled! I've been practising! On barrels! The barrels never even complained! Please, one bout. Please. I've already told my mother.",
         lose="Oof. You smell like old books. In a good way. Here, take the belt, I've another one with fish on it. When you hug somebody, squeeze, and then just... don't talk. That's the whole secret.",
         win="I won? I WON? I have to tell the barrels. Come back any time, there's soup.",
         again="Again? Let me put the ladle down."),
    dict(id="tetsuko", name="Matsu Tetsuko", tag="Both Feet", mdl="EP1158", bust="npc_herald", belt="A213", map="M559", at=(100, 4, 20),
         push=0.060, gap=1950.0, ms=1050.0,
         calls=["\"HAH!\"", "\"Too slow!\"", "\"Stand STILL!\""],
         intro=["She trains by jumping at a wall. The wall has been replaced twice.", "She leaves the ground a great deal. Be somewhere else when she lands."],
         enter="From the Matsu yard, daughter of the matriarch, with no indoor voice and no reverse: BOTH! FEET!",
         hello="Akodo! They say you beat a Matsu in front of the Champion. That was my cousin. My cousin is an idiot. My mother commands this yard, as her mother did. Lady Tsuko herself bled on this clay, and made it apologise. I don't plan to be the first. Belt. Now.",
         lose="Good. GOOD! You kicked me out of my own shadow! Take the belt. Two steps, both feet, and never, ever look down. The ground is for later. Now I have to go and tell my mother. ...Wrestle me again? Slowly?",
         win="Hah! Go and read about it!",
         again="Back for more? I respect that. I also intend to hurt it."),
    dict(id="genzo", name="Akodo Genzo", tag="the Stable Influence", mdl="EP337", bust="npc_quartermaster", belt="A214", map="M558", at=(96, 4, 20),
         push=0.070, gap=2400.0, ms=1100.0,
         calls=["\"Whoa, there.\"", "\"Steady...\"", "\"Mind the back legs.\""],
         intro=["The stable master. He has been leaned on by horses for thirty years.", "Pushing him is slow work. Bring a lunch."],
         enter="From the stables! Thirty years, two hundred horses, and not ONE of them has ever moved him!",
         hello="Easy now. Easy. Heard you like a tussle. My mare's off her feed and I've a free hour. You wrestle me, I'll show you how you turn a stallion round when he doesn't care to be turned.",
         lose="Well, I'll be shod. Take the belt. Get him by the ankles and walk in a circle. Don't let go till you know where the door is.",
         win="There, there. You'll feel better after a carrot.",
         again="Back again? Wipe your feet."),
    dict(id="omasa", name="Kitsu Omasa", tag="She Who Is Told Things", mdl="EP616", bust="npc_shrine_keeper", belt="A215", map="M564", at=(100, 4, 20),
         push=0.050, gap=1800.0, ms=1000.0,
         calls=["\"You'll go left.\"", "\"Your grandmother says duck.\"", "\"...now.\""],
         intro=["A shrine medium. The ancestors tell her which hold you'll try.", "They are ancestors, not experts. Listen to her calls, then look at the arrow."],
         enter="From the shrine court! She already knows who wins! She has asked us not to ask!",
         hello="Your great-grandmother is standing behind you. She says you slouch. She also says you can take me, two falls in three, and she has put money on it. I don't make the rules. Shall we?",
         lose="She's laughing. She's insufferable when she wins. Take the belt, child. A hundred little slaps, so they start counting. Then one finger. They always forget the finger.",
         win="She says it's your posture. She's not angry. She's just dead.",
         again="She said you'd come. She said it an hour ago, and she's been smug ever since."),
    dict(id="gohei", name="Ikoma Gohei", tag="Regulation Size", mdl="EP1148", bust="npc_lion_sergeant", belt="A216", map="M557", at=(96, 4, 28),
         push=0.066, gap=1850.0, ms=950.0,
         calls=["\"By the numbers!\"", "\"HUP!\"", "\"Article nine!\""],
         intro=["The guard sergeant. He wrestles from a manual, and he wrote the manual.", "Chapter one is standing. There are eleven chapters on standing."],
         enter="From the guard barracks! He has inspected your sandals, and he is NOT happy!",
         hello="Halt. Akodo Shizue. You are walking in my yard with an unregistered reputation. There is a form for that. The form is me. Three paces, bow, and begin.",
         lose="Hm. That was not in the manual. I'll have to write a chapter. Take the belt; sign here. Lift, pause for the salute, and then sit down. Hard. With them.",
         win="Dismissed. Work on your chapter two.",
         again="Second inspection. Belt straight. Chin up."),
    dict(id="rikiko", name="Akodo Rikiko", tag="Forty Years a Champion", mdl="EP1130", bust="npc_village_grandmother", belt="A217", map="M567", at=(92, 4, 20),
         push=0.072, gap=1650.0, ms=900.0,
         calls=["\"Mind my hip, dear.\"", "\"Is that all?\"", "\"Ups-a-daisy.\""],
         intro=["Ringside, they stand up when she walks by. All of them.", "Forty years a champion. She says she's retired. She said that last time, too."],
         enter="Get UP! Everybody UP! From the watch terrace, forty years a champion: GRANDMOTHER! RIKIKO!",
         hello="So you're the one. Come into the light, let me see the shoulders. Hm. Books. Well, I started out in embroidery. Help me up, dear. No, not like that. By the belt.",
         lose="Oh, well done. Well DONE. I haven't been on my back since the old Champion's day, and he sent flowers. Take the belt. Nobody watches the feet, dear. Put it at the bottom of the page and let them trip on it.",
         win="There you are, all tucked in. Come back when you've eaten something.",
         again="Again? Good girl. I've warmed the clay."),
]

STEWARD = dict(name="Sumai steward", mdl="EP569", map="M511", at=(46, 10, 36),
               hello="The clay's still damp, my lady, and the drummers are paid till spring. The Ikoma school puts its Grand Champion's mawashi up for anyone who beats all three on Hard. The bard, the Matsu, and the Crab. Nobody has. We've had to have it cleaned for moths.",
               done="The green belt suits you, Champion. The moths send their regrets. Another bout, for the crowd?",
               school="The Crab have a wrestling school too, you know. They call it 'Tuesday'. That's why Kaiu-san is here. It isn't a tournament until somebody brings a wall.")

MOVES = {                                                                   # the battle arts of the champion's belt
    "S984": dict(move="hug", rate=[1.35, 1.5], tp=4, cond=("K021", .8), text="Both arms round, off the ground, and nobody says anything. (ATK down)"),
    "S985": dict(move="kick", rate=[1.6, 1.8], tp=5, cond=("K023", .7), text="Two steps and both feet. (DEF down)"),
    "S986": dict(move="swing", rate=[1.1, 1.25], tp=7, cond=("K054", .5), all=True, text="Round by the ankles, through all the others. (all enemies, may daze)"),
    "S987": dict(move="index", rate=[.34, .4], hits=6, tp=6, cond=("K051", .35), text="Five slaps and a finger. (six hits, may slow)"),
    "S988": dict(move="bomb", rate=[2.1, 2.35], tp=8, cond=None, text="From overhead, shut. (one heavy blow)"),
    "S989": dict(move="sweep", rate=[1.0, 1.15], tp=5, cond=("K051", .9), all=True, text="A leg that comes all the way round. (all enemies, Slowed)"),
    "S991": dict(move="elbow", name="The Elbow of the People", rate=[2.3, 2.55], tp=10, cond=("K054", .5), text="Wind up. Wait for it. (one enemy, may daze)"),
    "S990": dict(move="splash", rate=[2.7, 3.0], tp=12, cond=("K023", .8), text="Everything arrives at once, face down. (one enemy, DEF down)"),
}


def load(f):
    return json.load(open(os.path.join(PROJ, "data", f), encoding="utf8"))


def save(f, d, indent, ours=()):
    """The big files are rewritten whole; armor.json and skill.json keep the engine's own layout, only our entries change."""
    path = os.path.join(PROJ, "data", f)
    old = open(path, encoding="utf8", newline="").read()
    if not ours:
        s = json.dumps(d, ensure_ascii=False, indent=indent) + ("\n" if old.endswith("\n") else "")
    elif "\r\n\t" in old[:40]:                                              # one key a line, tabs
        for k in ours:
            old = re.sub(r',\r\n\t"%s": \{.*?\r\n\t\}' % k, "", old, flags=re.S)
        body = "".join(',\r\n\t"%s": %s' % (k, json.dumps(d[k], ensure_ascii=False, indent="\t").replace("\n", "\r\n\t")) for k in ours)
        i = old.rstrip().rindex("}")
        s = old[:i].rstrip() + body + "\r\n" + old[i:]
    else:                                                                   # all on one line
        dec, i = json.JSONDecoder(), 1
        for k in ours:
            at = old.find(',"%s":' % k)
            if at >= 0:
                _, end = dec.raw_decode(old, at + len(k) + 4)
                old = old[:at] + old[end:]
        i = old.rstrip().rindex("}")
        s = old[:i] + "".join(',"%s":%s' % (k, json.dumps(d[k], ensure_ascii=False, sort_keys=True, separators=(",", ":"))) for k in ours) + old[i:]
    assert json.loads(s) == d or f == "skill.json", f
    json.loads(s)
    open(path, "w", encoding="utf8", newline="").write(s)


def items():
    a = load("armor.json")
    for b in BELTS:
        a[b["id"]] = {"MDEF": b["pdef"] // 3, "PDEF": b["pdef"], "desc": b["desc"], "eqflag": -1, "eqtype": 13, "icon": "\uf5d2", "mdlid": None, "name": b["name"],
                      "option": [], "opttype": "opt_equip", "price": 0, "rt_only_player": "P103", "rt_unsellable": True}
    return a


def skills():
    s = load("skill.json")
    for sid, m in MOVES.items():
        k = copy.deepcopy(s["S106"])
        name = m.get("name") or next(b["title"] for b in BELTS if b["skill"] == sid).title().replace(" Of ", " of ")
        k.update(name=name, desc=m["text"] + " Needs: the Grand Champion's Mawashi, bare hands.", addlist=True, rt_school=True, rt_kreq=["Unarmed"], rt_sumai=m["move"],
                 dmgrate=m["rate"], consume=[1, m["tp"]], atknum=[m.get("hits", 1)] * 2, enemyuse=False, option=[])
        if m.get("all"):
            k["cmdtgt"] = ALL
        if m["cond"]:
            k["option"] = [{"condid": m["cond"][0], "efx_start": None, "opttype": "opt_putcond", "rate": m["cond"][1], "showmiss": False, "when": 0, "whom": 0}]
        s[sid] = k
    return s


ALL = 7                                                                     # (every enemy, as Landslide)
SAY = lambda name, text: {"cmd": "cmd_showmsg", "key": "message_talk", "name": name, "text": text, "uiclose": 2}
SK = lambda code: {"cmd": "cmd_script", "code": code, "desc": "SCRIPT"}
ON = lambda f, v=True: {"lvar": f, "op": "==", "rvar": v}


def ask(*opts):
    c = {"backenable": False, "cmd": "cmd_choices", "cmdblocks": [o[1] for o in opts], "pos": {"left": 430, "right": 430, "y": 380}}
    c.update({"text%d" % i: o[0] for i, o in enumerate(opts)})
    return c


def page(block, reqs=None, trigger=2):
    return {"ani": {"id": "stand"}, "cmdblock": block, "memo": "mawashi", "moveaction": "stop", "movespd": 4, "pararun": False, "reqs": reqs, "standani": None, "trigger": trigger}


def events():
    m = load("map.json")
    for M in m.values():
        ev = M.get("event") or {}
        for k in [k for k, e in ev.items() if e.get("memo") == "mawashi"]:
            del ev[k]

    def put(who, pages, extra):
        ev = m[who["map"]]["event"]
        key = "#%d#" % (max(int(k.strip("#")) for k in ev if k.strip("#").isdigit()) + 1)
        ev[key] = {"col": 0, "flags": 1, "mdlid": who["mdl"], "memo": "mawashi", "name": "*custom-%s" % key.strip("#"), "page": pages, "pos": list(who["at"]) + [2],
                   "reqs0": [ON(OPEN)], "role": "custom", "spawndist": 1, **extra}
    for i, r in enumerate(RIVALS):
        put(r, [page([SK("W = ::Rokugan.mawashiPlaying();"),
                      {"cmd": "cmd_if", "cmdblocks": [[ask(("Wrestle.", [SK("::Rokugan.mawashiRival( this, %d, false);" % i)]), ("Not now.", []))], [SAY(r["name"], "(a nod, and a look at everybody's shoulders)")]], "reqs": [ON("W")]}]),
                page([SK("::Rokugan.mawashiRival( this, %d, true);" % i)], [ON(SPOT, i + 1)], 6)], {"mawashi": i})
    s = STEWARD
    bouts = [SK("::Rokugan.mawashiTourney( this, true);")], [SK("::Rokugan.mawashiTourney( this, false);")]
    put(s, [page([SK("W = ::Rokugan.mawashiPlaying();"),
                  {"cmd": "cmd_if", "cmdblocks": [[SK("::Rokugan.mawashiSteward( this);"), ask(("All three, on Hard.", bouts[0]), ("A friendly bout.", bouts[1]), ("Not now.", []))],
                                                  [SAY(s["name"], "Mind the clay, please. It's older than all of us.")]], "reqs": [ON("W")]}])], {})
    return m


def clothes():
    """native_gear/gear.json: an item that isn't listed as "body" is worn but never drawn"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../_tools/rpgcobo-tool/project/resource/native_gear/gear.json")
    raw = open(p, encoding="utf8", newline="").read()
    for b in BELTS:
        if '"%s"' % b["id"] not in raw:
            raw = raw.replace('  "A174":', '  "%s": "body",\r\n  "A174":' % b["id"], 1)
    d = json.loads(raw)
    assert all(d["items"][b["id"]] == "body" for b in BELTS)
    open(p, "w", encoding="utf8", newline="").write(raw)


def main():
    clothes()
    assert all(r["at"] for r in RIVALS) and STEWARD["at"], "somebody has no place to stand"
    out = os.path.join(PROJ, "resource", "sumai")
    os.makedirs(out, exist_ok=True)
    keep = lambda d, no: {k: v for k, v in d.items() if k not in no}
    json.dump({"belts": [keep(b, ("desc", "pdef")) for b in BELTS], "rivals": [keep(r, ("map", "at")) for r in RIVALS], "steward": keep(STEWARD, ("map", "at", "mdl"))},
              open(os.path.join(out, "mawashi.json"), "w", encoding="utf8", newline="\n"), ensure_ascii=False, indent=1)
    save("armor.json", items(), None, [b["id"] for b in BELTS])
    save("skill.json", skills(), None, list(MOVES))
    g = load("gvar.json")
    g[SPOT] = {"defval": 0, "name": "Castle wrestling: a rival saw her (rival index + 1)", "type": 2}
    save("gvar.json", g, 2)
    save("map.json", events(), 2)
    print("mawashi: %d belts, %d rivals, %d battle arts" % (len(BELTS), len(RIVALS), len(MOVES)))


if __name__ == "__main__":
    main()
