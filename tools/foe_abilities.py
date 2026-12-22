"""Abilities for the random-encounter foes that only ever made a plain attack (user 2026-12-19: "invent critter
abilities", human foes get their own school's skills).

SKILLS holds the new ones, each a copy of a skill the foes already use (animation, sound) with its own name, power and
effect. FOES gives them out by the foe's name, so the higher-level ladder clones get them too. A foe that already has
a skill keeps what it has. The two tutorial goblins (KEEP_PLAIN) stay plain.

gen_data.py calls add_skills() and apply() before it saves. To patch the built skill.json and enemy.json alone:
python -E tools/foe_abilities.py [--check]"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "data"))

ATK_UP, DEF_UP = 1 << 20, 1 << 22                          # condition bits K020, K022
POISON, BLIND, SILENCE, CONFUSE, FEAR = "K001", "K002", "K003", "K004", "K007"
ATK_DOWN, DEF_DOWN, SLOWED, DAZED, BLEEDING, TAINT = "K021", "K023", "K051", "K054", "K055", "K026"

# id: (name, base skill, power or None, condition, its chance, more fields, description)
SKILLS = {
    # people
    "S647": ("Sand in the Eyes", "S534", .65, BLIND, .35, {}, "A fistful of road, thrown at your face. (Blind chance)"),
    "S648": ("Nothing to Lose", "S402", 1.35, None, 0, {}, "He hasn't eaten in three days, and he swings like it."),
    "S649": ("Gutter Kick", "S534", .75, SLOWED, .35, {}, "Low, fast, and nobody taught it in a dojo. (Slowed chance)"),
    "S650": ("Hold the Line", "S492", None, None, 0, {}, "Shoulder to shoulder, spears down. (DEF up, all allies)"),
    "S651": ("Witness Me!", "S402", 1.5, None, 0, {"hitrate": .85}, "A charge made mostly for whoever is watching."),
    "S652": ("Drunken Swing", "S402", 1.75, None, 0, {"hitrate": .65}, "He has no idea where it's going. Neither do you."),
    "S653": ("Rocks from Above", "S447", .45, None, 0, {}, "The hill was theirs before you got here. (all)"),
    "S654": ("Earn Your Share!", "S525", None, None, 0, {}, "The captain shouts, and the band remembers why it came. "
                                                               "(ATK up, all allies)"),
    "S655": ("Paid in Advance", "S402", 1.15, BLEEDING, .25, {}, "A quick, tidy, professional cut. (Bleeding chance)"),
    "S656": ("Iron Crane Stance", "S492", None, None, 0, {}, "The Daidoji yojimbo's guard, from a man with nobody left "
                                                             "to guard. (DEF up, all allies)"),
    "S657": ("Silk and Steel", "S534", 1.0, SILENCE, .3, {}, "A cord first, then the knife. (Silence chance)"),
    "S658": ("The Lion's Order", "S525", None, None, 0, {}, "An Akodo sergeant's one-word order. The line leans "
                                                            "forward. (ATK up, all allies)"),
    "S659": ("Dead Rider's Charge", "S402", 1.35, FEAR, .25, {}, "Hooves, and no breath behind them. (Fear chance)"),
    "S660": ("Pitchfork Rush", "S402", 1.25, None, 0, {}, "Eyes shut, pitchfork first."),
    "S661": ("Gaff Hook", "S534", .85, SLOWED, .45, {}, "It's meant for tuna. (Slowed chance)"),
    # goblins and the like
    "S662": ("Bag of Rocks", "S447", .45, None, 0, {"hitrate": .75}, "All of them at once. Some of them even hit. (all)"),
    "S663": ("Goblin Dogpile", "S402", 1.25, None, 0, {"hitrate": .9}, "It jumps on your back and starts chewing."),
    "S664": ("Frothing Frenzy", "S589", .55, None, 0, {}, "Again and again, and it doesn't seem to be aiming."),
    "S665": ("Drop from the Dark", "S402", 1.35, None, 0, {}, "The ceiling had wings, and an armful of ice."),
    # beasts
    "S666": ("Pincer Lock", "S514", .9, SLOWED, .4, {}, "The claw shuts, and the crab sits down. (Slowed chance)"),
    "S667": ("Shell Up", "S492", None, None, 0, {"cmdtgt": 13}, "Legs in, head in. Good luck. (DEF up)"),
    "S668": ("Up from Below", "S402", 1.4, None, 0, {}, "The road heaves, and there is a badger in it."),
    "S669": ("Death Roll", "S514", 1.35, SLOWED, .3, {}, "It bites, and then it turns over. (Slowed chance)"),
    "S670": ("Pounce", "S402", 1.35, BLEEDING, .3, {}, "Dry grass, dry grass, tiger. (Bleeding chance)"),
    "S671": ("Hurled Boulder", "S592", 1.35, None, 0, {"elembits": 0}, "It asked nothing, and threw a rock."),
    # things that aren't beasts
    "S672": ("Mudslide", "S410", .5, SLOWED, .4, {"elembits": 512}, "The floor of the cave comes at you. (all; Slowed "
                                                                    "chance)"),
    "S673": ("Strangling Hair", "S534", .85, SILENCE, .35, {}, "It wraps twice round the throat and pulls. (Silence "
                                                               "chance)"),
    "S674": ("Endless Hunger", "S534", .95, ATK_DOWN, .35, {}, "It bites, and you feel starved. (ATK down chance)"),
    "S675": ("Burrow to the Heart", "S534", .9, BLEEDING, .45, {}, "Pale grubs, going in. (Bleeding chance)"),
    "S676": ("Ground Shaker", "S530", .6, None, 0, {"elembits": 512}, "The club hits the ground. The ground hits you. "
                                                                      "(Earth, all)"),
    "S677": ("Curse of the Cold", "S410", .55, SLOWED, .4, {}, "She stirs the ice and says your names. (Water, all; "
                                                               "Slowed chance)"),
    "S678": ("Skin of Stone", "S492", None, None, 0, {"cmdtgt": 13}, "The zokujin goes grey and still as the wall. "
                                                                     "(DEF up)"),
    "S679": ("Speak to the Rock", "S530", .55, None, 0, {"elembits": 512}, "It asks the ceiling for a favour. (Earth, "
                                                                           "all)"),
    "S680": ("Plague Breath", "S410", .45, POISON, .35, {"elembits": 0}, "It breathes out for the first time in years. "
                                                                         "(all; Poison chance)"),
    "S681": ("Whose Face Is This?", "S534", .9, CONFUSE, .25, {}, "It wears yours for a moment. (Confuse chance)"),
    "S682": ("The Price", "S534", 1.1, ATK_DOWN, .4, {}, "\"Everyone pays, dear.\" (ATK down chance)"),
    "S683": ("Horn Charge", "S402", 1.45, FEAR, .25, {}, "A horned soldier at full run, still obeying an order a "
                                                         "thousand years old. (Fear chance)"),
    "S684": ("Regrow", "S472", None, None, 0, {"atkform": "dst.MAXHP*0.12"}, "What you cut off comes back, a little "
                                                                             "uglier. (heals itself)"),
    "S685": ("A Hundred Spears", "S447", .7, None, 0, {}, "One body, and a hundred men remember how to stab. (all)"),
    "S686": ("Black River Lash", "S642", .75, None, 0, {}, "The tail, and the black water behind it. (Water, all)"),
    "S687": ("Shell Bash", "S514", 1.15, DEF_DOWN, .4, {}, "All that carapace, moving. (DEF down chance)"),
    # the waste after Shiro Hiruma (tools/deep_foes.py)
    "S691": ("Roll Call of the Dead", "S447", .55, FEAR, .2, {}, "He reads out names. One of them is yours. (all; Fear "
                                                                  "chance)"),
    "S692": ("River Under the Stone", "S410", .65, SLOWED, .3, {}, "The ground was only ever a lid. (Water, all; Slowed "
                                                                    "chance)"),
    "S693": ("Nine Faces at Once", "S447", .5, CONFUSE, .2, {}, "It wears all of you, and one that isn't here. (all; "
                                                                 "Confuse chance)"),
    "S694": ("Red Hooves", "S402", 1.3, BLEEDING, .35, {}, "It doesn't go round you. (Bleeding chance)"),
}

KEEP_PLAIN = ("E100", "E101")                              # the first goblins of the game: a tutorial fight

# foe name: ((skill, chance in % on its turn), ...)
FOES = {
    "Road Bandit": (("S647", 30),), "Hungry Ronin": (("S648", 30),), "Dock Ruffian": (("S649", 35),),
    "Ashigaru Spearman": (("S650", 25),), "Border Patrol": (("S650", 20), ("S598", 20)),
    "Peasant Guerrilla": (("S660", 35),), "Desperate Fisherman": (("S661", 40),),
    "Banished Duelist": (("S404", 40),), "Drunken Samurai": (("S652", 45),), "Shadow-in-Black": (("S612", 40),),
    "Glory-Hungry Bushi": (("S651", 35),), "Mountain Bandit": (("S653", 25), ("S647", 15)),
    "Sword-for-Hire": (("S655", 40),), "Conspiratorial Madman": (("S462", 45),),
    "Bandit Lord": (("S654", 25), ("S655", 30)), "Disgraced Yojimbo": (("S656", 25), ("S655", 25)),
    "Blood-Hungry Acolyte": (("S435", 40),), "Bandit Captain": (("S654", 30), ("S655", 20)),
    "Kolat Master Killer": (("S657", 50),), "Kolat Agent": (("S657", 40),), "Heavy Infantry": (("S650", 30),),
    "Sergeant of Spears": (("S658", 25), ("S598", 30)), "Hatamoto's Champion": (("S450", 35),),
    "Moto Akutsukai": (("S659", 40),), "Fallen Akutsukai": (("S659", 45),), "Shosuro Renegade": (("S612", 45),),
    "Fallen Bloodspeaker": (("S535", 30), ("S536", 25)),
    "Goblin": (("S663", 25),), "Goblin Scavenger": (("S647", 35),), "Goblin Raider": (("S663", 35),),
    "Goblin Sergeant": (("S166", 25), ("S663", 25)), "Goblin Chucker": (("S662", 50),),
    "Goblin Berserker": (("S664", 45),), "Hanemuri": (("S665", 45),),
    "Tide Crab": (("S666", 30),), "Cave Beetle": (("S667", 25),), "Old Cave Beetle": (("S667", 20), ("S687", 25)),
    "Giant Cave Beetle": (("S667", 20), ("S687", 30)), "Armoured Beetle": (("S667", 25), ("S687", 30)),
    "Cedar Bark Beetle": (("S667", 20), ("S687", 30)), "Anaguma Badger": (("S668", 40),),
    "Pit Viper": (("S182", 40),), "Mamushi Brood": (("S182", 40),), "Mamushi Matriarch": (("S182", 50),),
    "River Wani": (("S669", 40),), "Bakeneko": (("S589", 40),), "Cave Bat Swarm": (("S135", 35),),
    "Great Bat Swarm": (("S135", 40),), "Tora Tiger": (("S670", 45),), "Ozaru": (("S671", 45),),
    "Sanshu Denki": (("S672", 40),), "Tsumunagi": (("S508", 45),), "Nukekubi": (("S673", 45),),
    "Aka-name": (("S419", 45),), "Gaki": (("S674", 40),), "Nikumizu": (("S675", 45),),
    "Ogre": (("S137", 35), ("S676", 15)), "Free Ogre": (("S137", 40), ("S676", 15)),
    "Ogre Hag": (("S677", 45),), "Fallen Ogre": (("S137", 30), ("S676", 25)), "Tsuchigumo": (("S622", 35),),
    "Ghul": (("S152", 45),), "Zokujin Miner": (("S678", 20), ("S679", 25)),
    "Zokujin Stonehunter": (("S678", 20), ("S679", 30)), "Plague Zombie": (("S680", 40),),
    "Lesser Shadowspawn": (("S681", 40),), "Onibaba": (("S682", 45),), "Tsuno Ravager": (("S683", 45),),
    "Troll Elder": (("S684", 20), ("S137", 35)), "Hyakuhei": (("S685", 45),), "Orochi-spawn": (("S686", 40),),
}


def add_skills(s):
    """Writes the new skills into the skill table s. Returns how many."""
    for sid, (name, base, power, cond, rate, more, desc) in SKILLS.items():
        old = s.get(sid)
        assert old is None or old.get("name") == name, "%s is taken by %s" % (sid, old.get("name"))
        x = copy.deepcopy(s[base])
        x.update({"name": name, "desc": desc})
        if power is not None:
            x["dmgrate"] = [round(power, 2), round(power + .05, 2)]
        if x["skilltype"] == "attack":
            x["option"] = [{"condid": cond, "efx_start": None, "opttype": "opt_putcond", "rate": rate,
                            "showmiss": True, "when": 0, "whom": 0}] if cond else []
        x.update(copy.deepcopy(more))
        if x["cmdtgt"] in (7, 10):
            x["rt_aoe"] = True
        s[sid] = x
    return len(SKILLS)


def random_foes(m):
    """The ids met in random encounters on the game's maps (M100-M799)."""
    return {q["id"] for k, x in m.items() if isinstance(x, dict) and "M100" <= k < "M800"
            for g in x.get("encount") or [] for q in g["enemies"]}


def apply(e, foes):
    """Gives the skill-less foes among `foes` their skills. Returns how many."""
    n = 0
    for f in sorted(foes):
        x = e.get(f)
        if not isinstance(x, dict) or f in KEEP_PLAIN or x.get("name") not in FOES:
            continue
        cmds = [q for a in x["ai"] for q in a["cmds"]]
        want = FOES[x["name"]]
        have = {q["skillid"] for q in cmds if q["skillid"]}
        if have and not have <= {w[0] for w in want}:      # an authored foe keeps its own
            continue
        plain = next(q for q in cmds if not q["skillid"])
        row = [dict(plain, rate=100 - sum(r for _, r in want))]
        row += [dict(plain, skillid=sid, rate=r) for sid, r in want]
        x["ai"][0]["cmds"] = row
        n += 1
    return n


def main():
    def load(name):
        raw = open(os.path.join(DATA, name + ".json"), encoding="utf-8", newline="").read()
        return raw, json.loads(raw)

    def dump(d):
        return json.dumps(d, ensure_ascii=False, separators=(",", ":"))

    (raw_e, e), (raw_s, s) = load("enemy"), load("skill")
    m = load("map")[1]
    assert dump(e) == raw_e and dump(s) == raw_s, "the built files are not in the format this tool writes"
    ns, nf = add_skills(s), apply(e, random_foes(m))
    plain = [f for f in random_foes(m) if not any(q["skillid"] for a in e[f]["ai"] for q in a["cmds"])]
    changed = dump(e) != raw_e or dump(s) != raw_s
    print("%d new skills, given to %d foes; still plain: %s; %s" % (
        ns, nf, " ".join(sorted(plain)), "files change" if changed else "files up to date"))
    if "--check" in sys.argv:
        sys.exit(1 if changed else 0)
    s = {k: dict(sorted(v.items())) if k in SKILLS else v for k, v in sorted(s.items())}
    for name, d in (("enemy", e), ("skill", s)):
        with open(os.path.join(DATA, name + ".json"), "w", encoding="utf-8", newline="") as f:
            f.write(dump(d))


if __name__ == "__main__":
    main()
