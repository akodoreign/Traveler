"""Rokugan spells that used to do nothing (no condition, no plugin hook): their conditions (K169-K197) and skill fields.

gen_data.py calls add_conds() / patch_skills() while it builds the tables, and this file run as a script writes the same
result into the built data/cond.json and data/skill.json, so the two agree without a rebuild:

    python -E tools/spell_effects.py            (patch the built files)
    python -E tools/spell_effects.py --check    (exit 1 if the built files differ from what this file says)

The effects themselves are in project/plugin/rokugan/RokuganSpells.sk: it reads the skill field rt_spell and the
conditions below. Durations: "for N turns" is rem_turn [N + 1, N + 1] (gen_data.py "Duration audit").
Silent Waters and the four Rise spells are simple versions: no menu to store a spell, no summoned fighter.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "data"))
BATTLE = 99                                   # the whole battle

# id: (name, turns, the condition whose icon it shares, desc, extra fields)
CONDS = {
    "K169": ("Reversal of Fortunes", 5, "K131", "Fortune turns: this ally's misses and low damage rolls are rolled "
             "again. 5 turns.", {}),
    "K170": ("Castle of Water", 3, "K136", "A ring of water: melee attacks may fail, and whoever tries is lashed. "
             "3 turns.", {}),
    "K171": ("Bonded", BATTLE, "K158", "Heart of Mortality: the caster's spells on this ally can't miss, be sealed or "
             "be weakened.", {}),
    "K172": ("Near to Ice", 3, "K155", "Cold and clear: no Fear, ATK Down, DEF Down or Slowed. 3 turns.",
             {"rt_fearless": True, "rt_refuse": ["K007", "K021", "K023", "K051"], "rt_cures": True}),
    "K173": ("Fires of Purity", 3, "K057", "Whoever this ally hits, or is hit by, takes Fire damage. 3 turns.", {}),
    "K174": ("Aura of Flame", 3, "K057", "Whoever hits the caster takes Fire damage. 3 turns.", {}),
    "K175": ("Tail of the Fire Dragon", 3, "K160", "The plain attack is a whip of Fire, from either column. 3 turns.",
             {}),
    "K176": ("Fire Walking", BATTLE, "K057", "Fire can't hurt this ally. The first magical fire is swallowed, and "
             "ends it.", {}),
    "K177": ("Follow the Flame", 3, "K168", "A free Fire hit on an enemy every turn, and it burns. 3 turns.", {}),
    "K178": ("Burn the Soul", BATTLE, "K168", "Fire damage each turn, doubling, until the caster's concentration "
             "breaks.", {"condtype": 1}),
    "K179": ("Call of Heaven", 3, "K168", "Fire strikes every enemy each turn, and arrows burn up on the way. "
             "3 turns.", {}),
    "K180": ("Way of Deception", 3, "K058", "Half of all attacks hit a mirage; 30% less after each offensive action. "
             "3 turns.", {}),
    "K181": ("Mists of Illusion", BATTLE, "K058", "The enemies' next single-target attack hits an illusion.", {}),
    "K182": ("Unseen", BATTLE, "K082", "The Eye Shall Not See: can't be singled out until the caster acts "
             "offensively.", {}),
    "K184": ("Wall of Air", 3, "K059", "Arrows, bullets and thrown weapons can't get through. 3 turns.", {}),
    "K185": ("The Mountain's Feet", 3, "K027", "Can't be knocked down, held or made to lose a turn. 3 turns.",
             {"rt_refuse": ["K006", "K025", "K028", "K029", "K050", "K052", "K061"], "rt_cures": True}),
    "K186": ("Sanctuary", BATTLE, "K058", "Shinsei's protection: this enemy's next attack needs a test of will.",
             {"condtype": 1}),
    "K187": ("Earth's Protection", None, "K152", "Fire and Air attacks -25%; heat and gales can't harm the party. "
             "Until an inn.", {}),
    "K188": ("Strength of the Crow", None, "K159", "The Taint can't take hold. Until an inn.",
             {"rt_refuse": ["K026"]}),
    "K189": ("Kami's Strength", 3, "K161", "Immune to physical attacks; damage from magic halved. 3 turns.", {}),
    "K190": ("Frayed Earth", BATTLE, "K163", "Fraying of Ningen-do: the caster's Earth spells do half damage for the "
             "rest of the battle.", {"condtype": 1}),
    "K191": ("Burning", 2, "K055", "On fire: loses a little HP each turn. 2 turns.",
             {"condtype": 1, "option": [{"LV": 1, "dmgtype": 1, "dmgval": 3.0, "efx": "FX098",
                                         "opttype": "opt_turndmg", "relative": True, "when": "postturn"}]}),
    "K192": ("Silent Waters", BATTLE, "K136", "A Path to Inner Peace waits: it heals the first ally an enemy leaves "
             "under a third of their HP.", {}),
    "K193": ("Water Kami", 3, "K136", "A Water kami heals the party every turn. 3 turns.", {}),
    "K194": ("Fire Kami", 3, "K168", "A Fire kami burns every enemy each turn. 3 turns.", {}),
    "K195": ("Air Kami", 3, "K059", "An Air kami strikes an enemy every turn. 3 turns.", {}),
    "K196": ("Earth Kami", 3, "K027", "An Earth kami strikes an enemy every turn. 3 turns.", {}),
    "K197": ("Earth Kami's Shelter", 3, "K126", "Damage taken -25%. 3 turns.", {"rt_dmgtaken": 0.75}),
    # Tamotsu's Rank 1 technique, The Heart Speaks (RokuganSpells.sk worriedWords)
    "K198": ("Worried Words", 1, "K126", "Someone is worried about them. Damage taken -20% until the end of the next "
             "turn.", {"rt_dmgtaken": 0.8}),
}

# skill: (condition it puts or None, extra fields). rt_spell: the plugin does the rest when it is cast.
SKILLS = {
    "S307": (None, {"rt_spell": "sympathy", "desc": "Sympathetic Energies (Water 1). Takes a debuff off an ally onto "
             "the caster. If the ally has none, passes one of the caster's own buffs to them."}),
    "S308": ("K169", {"desc": "Reversal of Fortunes (Water 1). The ally's misses and low damage rolls are rolled "
             "again, 5 turns."}),
    "S309": ("K170", {"desc": "Castle of Water (Water 1). 3 turns: melee attacks on the caster may fail (Earth "
             "contest), and attackers take light damage."}),
    "S311": (None, {"rt_spell": "bond", "desc": "Heart of Mortality (Water 2). Bonds one ally for the whole game: the "
             "caster's spells on them can't miss, be sealed or be weakened. Another ally only after a rest at an "
             "inn."}),
    "S313": ("K172", {"desc": "Near to Ice (Water 3). 3 turns: clears Fear, ATK Down, DEF Down and Slowed from an "
             "ally and keeps them off."}),
    "S315": ("K192", {"desc": "Silent Waters (Water 3). Holds a Path to Inner Peace ready: it heals the first ally an "
             "enemy leaves under a third of their HP. Once per casting."}),
    "S320": ("K193", {"rt_spell": "rise", "desc": "Rise, Water (Water 6). Calls a Water kami for 3 turns: it heals the "
             "whole party every turn. One kami at a time."}),
    "S345": ("K194", {"rt_spell": "rise", "desc": "Rise, Flame (Fire 6). Calls a Fire kami for 3 turns: it burns all "
             "enemies every turn. One kami at a time."}),
    "S360": ("K195", {"rt_spell": "rise", "desc": "Rise, Air (Air 6). Calls an Air kami for 3 turns: it strikes an enemy "
             "every turn, and no arrow can reach the party. One kami at a time."}),
    "S384": ("K196", {"rt_spell": "rise", "desc": "Rise, Earth (Earth 6). Calls an Earth kami for 3 turns: it strikes an "
             "enemy every turn, and the party takes 25% less damage. One kami at a time."}),
    "S325": ("K173", {"desc": "Fires of Purity (Fire 1). 3 turns: whoever the ally hits, or is hit by, takes Fire "
             "damage."}),
    "S327": (None, {"rt_spell": "speed", "desc": "Speed of Flame (Fire 2). The ally acts first next turn."}),
    "S328": (None, {"rt_spell": "hurry", "desc": "Hurried Steps (Fire 2). The caster acts again at once, but only to "
             "cast a spell. A Fire spell costs 25% less MP."}),
    "S329": ("K174", {"desc": "Aura of Flame (Fire 2). 3 turns: whoever hits the caster takes Fire damage."}),
    "S331": ("K175", {"desc": "Tail of the Fire Dragon (Fire 2). 3 turns: the caster's plain attack is a whip of "
             "Fire that can be used from the second column."}),
    "S338": ("K176", {"desc": "Fire Walking (Fire 4). Fire can't hurt the ally until the first magical fire, which "
             "is swallowed and ends it."}),
    "S340": ("K177", {"desc": "Follow the Flame (Fire 5). 3 turns: a free extra Fire hit each turn on an enemy, and "
             "it burns."}),
    "S343": ("K178", {"rt_spell": "soul", "desc": "Burn the Soul (Fire 5). Fire damage every turn, doubling each time, "
             "until the caster casts another spell or a heavy blow breaks their concentration. Costs the party 1 "
             "Honor: \"an unspeakable horror\"."}),
    "S344": ("K179", {"desc": "Hochiu's Call of Heaven (Fire 6). 3 turns: a free Fire hit on all enemies each turn, "
             "and the caster is immune to ranged attacks."}),
    "S349": ("K180", {"rt_spell": "deception", "desc": "Way of Deception (Air 1). 3 turns: 50% of attacks on the "
             "caster miss; 30% less after each offensive action they take."}),
    "S350": ("K181", {}),
    "S351": ("K182", {"desc": "The Eye Shall Not See (Air 3). Enemies can't single out the caster until the caster "
             "acts offensively. Attacks on the whole party still land."}),
    "S353": (None, {"rt_spell": "know", "desc": "Know the Mind (Air 4). Reveals the enemy's next 2 actions."}),
    "S355": ("K184", {}),
    "S370": ("K185", {"desc": "The Mountain's Feet (Earth 2). 3 turns: the ally can't be knocked down, held or made "
             "to lose a turn."}),
    "S373": ("K186", {"rt_spell": "sanctuary", "desc": "Benevolent Protection of Shinsei (Earth 3). Sanctuary: each "
             "enemy must pass a test of will to make its next attack. Stronger inside temples."}),
    "S374": ("K187", {"desc": "Earth's Protection (Earth 3). Until an inn: Fire and Air attacks on the party -25%, "
             "and heat and gales can't harm it."}),
    "S375": ("K188", {"desc": "Strength of the Crow (Earth 3). The Taint can't take hold of the party until it rests "
             "at an inn."}),
    "S381": (None, {"rt_spell": "prison", "desc": "Prison of Earth (Earth 5). Seals a spirit (oni, kami, ghost or "
             "other non-mortal) in a diamond: it is gone at once. No effect on mortals or bosses."}),
    "S382": ("K189", {"cmdtgt": 8, "rt_uses": 1}),
    "S383": (None, {"rt_spell": "fray", "skilltype": "attack", "cmdtgt": 7, "atkform": "src.MATK*2.0+140",
                    "atknum": [1, 1], "dmgform": 1, "dmgrate": [0.9, 1.1], "dmgtype": 1, "hitrate": 1.0, "flags": 255,
                    "desc": "Fraying of Ningen-do (Earth 6). Huge Earth damage to all enemies; the caster's Earth "
                            "spells do half damage for the rest of the battle."}),
}
# new skills: (the skill they are a copy of, changed fields)
NEW_SKILLS = {
    "S688": ("S300", {"name": "Worried Words", "desc": "\"Look at me. You're not allowed to fall here.\" (Heals a "
                      "little)", "atkform": "dst.MAXHP*0.12", "consume": [0, 0], "addlist": False, "rt_heal": None}),
    "S689": ("S724", {"name": "Insight Rank 1: The Heart Speaks", "desc": "School technique (Rank 1). When an enemy "
                      "leaves an ally under a third of their HP, he calls out to them: they heal a little and take 20% "
                      "less damage until the end of the next turn. Once per ally each battle. (Always active.)"}),
}
FRAY_LOOK = "S342"     # an all-enemy attack spell: Fraying takes its action fields, with Earthquake's hit effect
FRAY_HIT = "S380"


def add_conds(c):
    for cid, (name, turns, icon, desc, extra) in CONDS.items():
        x = copy.deepcopy(c["K022"])
        n = 0 if turns is None else turns if turns >= BATTLE else turns + 1
        x.update({"name": name, "desc": desc, "MAXLV": 1, "revcondid": None, "rem_turn": [n, n],
                  "rem_battle": turns is not None, "rem_die": True, "showpop": True, "showstat": True, "option": [],
                  "icon": c[icon]["icon"]})
        x.update(copy.deepcopy(extra))
        c[cid] = x


def patch_skills(s):
    for sid, (base, fields) in NEW_SKILLS.items():
        x = copy.deepcopy(s[base])
        x.update(copy.deepcopy(fields))
        s[sid] = {k: v for k, v in x.items() if v is not None or k not in fields}
    for sid, (cid, extra) in SKILLS.items():
        k = s[sid]
        if sid == "S383":
            for f in ("HACT", "acttest", "putconds"):
                k.pop(f, None)
            for f in ("atkact", "endact"):
                k[f] = copy.deepcopy(s[FRAY_LOOK][f])
            for f in ("useact", "hitact", "aimani"):
                k[f] = copy.deepcopy(s[FRAY_HIT][f])
        k.update(copy.deepcopy(extra))
        if cid:
            k["option"] = [{"condid": cid, "efx_start": None, "opttype": "opt_putcond", "rate": 1.0,
                            "showmiss": False, "when": 0, "whom": 0}]


def main(check=False):
    ok = True
    for name, fn, dump in (("cond", add_conds, {"indent": "\t"}), ("skill", patch_skills, {"separators": (",", ":")})):
        p = os.path.join(DATA, name + ".json")
        raw = open(p, encoding="utf-8", newline="").read()
        d = json.loads(raw)
        fn(d)
        if name == "skill":                                    # the built file is sorted; keep new fields in place
            for sid in (*SKILLS, *NEW_SKILLS):
                d[sid] = dict(sorted(d[sid].items()))
            d = dict(sorted(d.items()))
        out = json.dumps(d, ensure_ascii=False, **dump)
        if "\r\n" in raw:
            out = out.replace("\n", "\r\n")
        if out == raw:
            print(name, "already matches")
        elif check:
            print(name, "DIFFERS from tools/spell_effects.py")
            ok = False
        else:
            open(p, "w", encoding="utf-8", newline="").write(out)
            print(name, "patched")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main("--check" in sys.argv) else 1)
