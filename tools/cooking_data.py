"""Sayo's kitchen in the game's data (user 2026-12-23: "she gets appropriate healing / restore / etc as difficulty goes up and
combos means she gets more of them"): the twelve dishes (I587-I598, item.json) and a cook at each of the four inns along her
road (map.json), who only hands over the kitchen when Sayo is travelling with you. The game: RokuganCooking.sk.
python -X utf8 -E tools/cooking_data.py            (safe to run again: it replaces what it made)"""
import copy
import json
import os
import re

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_tools", "rpgcobo-tool", "project", "data")
P = lambda n: os.path.join(D, n)
ONE, ALL, HP, MP, TP = 8, 11, 2, 4, 6
PLAIN, EVERY = 14, 590                                                     # poison, blindness, silence; + paralysis, sealing
DISH = {   # id: (name, target, what, formula, cures, text)
    "I587": ("Grilled River Fish", ONE, HP, "dst.MAXHP*40/100", 0, "Sayo's, from the harbour inn at Cakon. One ally: restores 40% of their HP. It has stopped slapping people."),
    "I588": ("Sailor's Tea", ONE, MP, "dst.MAXMP*0.3+6", 0, "Sayo's, from the harbour inn at Cakon. One ally: restores about 30% of their MP. Tastes of rope, in a good way."),
    "I589": ("Seven-Spice Eel", ONE, HP, "dst.MAXHP*60/100", 0, "Sayo's, cooked on Hard at Cakon. One ally: restores 60% of their HP. The seventh spice is a secret. So is the sixth."),
    "I590": ("Red-Nose Soup", ONE, HP, "dst.MAXHP*40/100", PLAIN, "Sayo's, from the Village of Floating Flowers. One ally: restores 40% of their HP and cures poison, blindness and silence."),
    "I591": ("Leek Dumplings", ONE, TP, "dst.MAXTP*0.4+8", 0, "Sayo's, from the Village of Floating Flowers. One ally: restores about 40% of their TP. Folded by a rabbit."),
    "I592": ("Storm-Night Broth", ONE, HP, "dst.MAXHP*75/100", EVERY, "Sayo's, cooked on Hard at Floating Flowers. One ally: restores 75% of their HP and cures every common ailment."),
    "I593": ("Honey Mochi", ALL, HP, "dst.MAXHP*30/100", 0, "Sayo's, from the Village of the Wounded Lion. The whole party: restores 30% of their HP. Chew. Keep chewing."),
    "I594": ("Goat-Herd's Stew", ONE, HP, "dst.MAXHP*90/100", 0, "Sayo's, from the Village of the Wounded Lion. One ally: restores 90% of their HP. No goats were consulted."),
    "I595": ("Hero's Rice Cakes", ALL, HP, "dst.MAXHP*50/100", 0, "Sayo's, cooked on Hard at the Wounded Lion. The whole party: restores half of their HP."),
    "I596": ("Pilgrim's Hot Pot", ALL, HP, "dst.MAXHP*45/100", PLAIN, "Sayo's, from the Oracle's shrine town. The whole party: restores 45% of their HP and cures poison, blindness and silence."),
    "I597": ("Ember Dumplings", ALL, MP, "dst.MAXMP*0.35+6", 0, "Sayo's, from the Oracle's shrine town. The whole party: restores about 35% of their MP. Glowing is normal."),
    "I598": ("Volcano Dawn Feast", ALL, HP, "dst.MAXHP*100/100", EVERY, "Sayo's masterpiece, cooked on Hard under the volcano. The whole party: restores all HP and cures every common ailment."),
}
# map: (which kitchen, the cook's name, model, place [x, h, z, facing], with Sayo, without her)
COOKS = {
    "M967": ("docks", "Old Kaji", "EP613", [24, 2, 15, 2], "Our cook went to sea. Fish everywhere and nobody to argue with it. You've got a healer's hands, miss. Same as a cook's, only cleaner.",
             "Our cook went to sea. If you meet somebody who's handy with a knife and herbs, a wave-woman, say, send her here."),
    "M424": ("flowers", "Madam Hana", "EP572", [81, 4, 25, 2], "You're the herb girl! I dreamed of you. In the dream there was soup, and a radish with a face. Kitchen's through there.",
             "I dreamed of a girl with herbs in her sleeves, and soup. You're not her. The omen's early."),
    "M975": ("lion", "Grandmother Tome", "EP462", [24, 2, 16, 2], "Sayo-san. Forty guests, one mallet, and a rabbit who says it's from the moon. I've counted twice. Will you cook?",
             "Forty guests and one mallet. Bring me somebody who can cook. I'm counting on it. I count on everything."),
    "M979": ("oracle", "Cook Jubei", "EP697", [24, 2, 16, 2], "Another cook? I've had nine. The volcano got the best one, and the critics got the rest. Show me something I can't be rude about.",
             "I'm the ninth cook. If the wave-woman the pilgrims talk about ever comes through, tell her the kitchen's hers. I'll be under the table."),
}
# The herbalist's robe, A219: the prize for the last kitchen on Hard. Worn by Sayo it opens "Concoct" (RokuganConcoct.sk): any two
# things from the bag become one brew for the whole party, or over every enemy, or both (user: "like cassie off of ocotpath travler 2").
ROBE = dict(name="Herbalist's Robe", PDEF=44, MDEF=30, price=0, rt_only_player="P107", rt_unsellable=True, option=[],
            desc="Sayo's own, sewn by the pilgrims for the feast at dawn. In battle her food and medicine heal a quarter more, and she can Concoct: any two things from the bag, one brew for everybody.")
# what a raw ingredient does in a brew (item.json's rt_mix; usable items are read from their own effect)
RAW = {"I418": {"hp": .30}, "I419": {"hp": .10, "cure": EVERY}, "I420": {"dmg": 110, "elem": 64}, "I421": {"tp": .25, "strong": 1.4},
       "I422": {"hp": .10, "put": "K020"}, "I423": {"hp": .10, "put": "K022"}, "I429": {"mp": .30}, "I436": {"hp": .15, "tp": .15}}


def brew(k, v):
    """an item's share in a brew: parts of the full HP / MP / TP, cures, a lasting effect, or harm"""
    if k in RAW:
        return RAW[k]
    if v.get("skilltype") not in ("heal", "attack") or not v.get("occasion") or k == "I415":
        return None
    f, out = v.get("atkform") or "0", {}
    if v["skilltype"] == "attack":
        # A brew inherits the item's listed power. The target's defense
        # is accounted for separately by the battle formula.
        out = {"dmg": int(float(f.removesuffix("+dst.MDEF")))}
        if v.get("elembits"):
            out["elem"] = v["elembits"]
        put = [o["condid"] for o in v.get("option") or [] if o.get("opttype") == "opt_putcond"]
        return dict(out, put=put[0]) if put else out
    m = re.fullmatch(r"dst\.MAX\w\w\*([\d.]+)(/100)?(?:\+(\d+))?|(\d+)", f)
    assert m, (k, f)
    part = float(m[1]) / (100 if m[2] else 1) if m[1] else 0
    flat = int(m[3] or m[4] or 0)
    key = {2: "hp", 4: "mp", 6: "tp"}.get(v["dmgtype"])
    if v["cmdtgt"] != ALL:                                                 # (meant for one, shared by all)
        part *= .7
    if key and (part or flat):
        out = {key: round(part, 3)}
        if flat:
            out["flat"] = flat
    if v.get("remconds"):
        out["cure"] = v["remconds"]
    return out or None


msg = lambda who, text: {"cmd": "cmd_showmsg", "key": "message_talk", "name": who, "text": text, "uiclose": 2}
iff = lambda v, yes, no: {"cmd": "cmd_if", "cmdblocks": [yes, no], "reqs": [{"lvar": "G1231", "op": "==", "rvar": v}]}
run = lambda code: {"cmd": "cmd_script", "code": code, "desc": "SCRIPT"}


def load(name):
    raw = open(P(name), encoding="utf8", newline="").read()
    return raw, json.loads(raw)


def save(name, raw, old, new):
    """in the style the file already has"""
    nl = "\r\n" if "\r\n" in raw else "\n"
    end = raw[len(raw.rstrip()):]
    for kw in ({"indent": 2}, {"indent": "\t"}, {"indent": 1}, {}, {"separators": (",", ":")}, {"sort_keys": True}, {"sort_keys": True, "indent": 2}, {"sort_keys": True, "separators": (",", ":")}):
        if json.dumps(old, ensure_ascii=False, **kw).replace("\n", nl) + end == raw:
            open(P(name), "w", encoding="utf8", newline="").write(json.dumps(new, ensure_ascii=False, **kw).replace("\n", nl) + end)
            return print(name, "written", kw)
    raise SystemExit(name + ": unknown style, nothing written")


def cook(which, who, mdl, pos, yes, no):
    after = [iff(1, [msg(who, {"docks": "Seaworthy. That's the highest thing I say.", "flowers": "It's all in the omens. And the salt.", "lion": "I counted the portions. They're right. I counted again, because I liked it.",
                               "oracle": "Hm. Hmm. (He's holding out his bowl again.)"}[which])],
                 [iff(2, [msg(who, {"docks": "We'll tell the guests it was pirates.", "flowers": "I'll sweep up. It left footprints.", "lion": "That's one dish gone out the door. I counted.", "oracle": "Ten cooks, then."}[which])], [])])]
    page = {"ani": {"id": "stand"}, "cmdblock": [
        run('::rpgvar["G1231"] = ::Rokugan.cookReady( "%s");' % which),
        iff(0, [msg(who, no)], [msg(who, yes), iff(3, [msg(who, "Ingredients cost zeni, mind. Come back with a few more.")], [
            {"backenable": False, "cmd": "cmd_choices", "cmdblocks": [[run('::rpgvar["G1231"] = ::Rokugan.cookAt( "%s");' % which)] + after, []],
             "pos": {"left": 430, "right": 430, "y": 380}, "text0": "Sayo ties her sleeves back.", "text1": "Not today."}])])],
        "memo": "", "moveaction": "stop", "movespd": 4, "pararun": False, "reqs": None, "standani": None, "trigger": 2}
    return {"col": 0, "flags": 1, "mdlid": mdl, "name": "*custom-cook", "page": [page], "pos": pos, "reqs0": None, "role": "custom", "spawndist": 1}


if __name__ == "__main__":
    raw, old = load("item.json")
    new = copy.deepcopy(old)
    for k, (name, tgt, what, form, cures, text) in DISH.items():
        v = copy.deepcopy(old["I439"])
        v.update(name=name, cmdtgt=tgt, dmgtype=what, atkform=form, remconds=cures, desc=text, price=5)
        new[k] = v
    for k, v in new.items():
        if k != "_meta" and isinstance(v, dict):
            v.pop("rt_mix", None)
            b = brew(k, v)
            if b:
                v["rt_mix"] = b
    print("in a brew:", sum("rt_mix" in v for v in new.values() if isinstance(v, dict)), "items")
    save("item.json", raw, old, new)
    raw, old = load("armor.json")
    new = copy.deepcopy(old)
    new["A219"] = dict(copy.deepcopy(old["A218"]), **ROBE)
    new["A220"] = dict(new["A219"], name="River Wind Kimono", PDEF=46, MDEF=26,
                       desc="Sayo's dueling kimono. A patterned haori over bound sleeves. Earned for a clean Hard draw.")
    save("armor.json", raw, old, new)
    raw, old = load("map.json")
    new = copy.deepcopy(old)
    for m, c in COOKS.items():
        ev = new[m]["event"]
        mine = [k for k, e in ev.items() if e.get("name") == "*custom-cook"]
        k = mine[0] if mine else "#%d#" % (max(int(x.strip("#")) for x in ev if x.strip("#").isdigit()) + 1)
        assert not any(e["pos"] == c[3] for x, e in ev.items() if x != k and isinstance(e.get("pos"), list)), m
        ev[k] = cook(*c)
        print(m, new[m].get("name"), k, c[1], c[3])
    save("map.json", raw, old, new)
