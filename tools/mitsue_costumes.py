"""Mitsue's story costumes. Costume identity survives tailoring."""
from copy import deepcopy

# Item, tailored item, identity, name, defence, lining. The quests for the lining: tools/seamstresses.py.
COSTUMES = (
    ("A180", "A184", "shinobi", "Shosuro Shinobi Costume", 10, 21),
    ("A181", "A185", "maid", "Willow Teahouse Maid Uniform", 14, 26),
    ("A182", "A186", "fox", "Fox Household Kimono", 16, 31),
    ("A189", "A191", "clerk", "Castle Records Clerk Robe", 18, 30),
    ("A190", "A192", "pilgrim", "Mountain Pilgrim Habit", 26, 41),
    ("A183", "A187", "soldier", "Iuchi Camp Uniform", 23, 38),
)
# What a seamstress asks for that no foe carries (each is given once, for her quest).
MATERIALS = {
    "I571": ("Cave Spider Silk", "A skein from the Crab caves. Doesn't rustle. For Onui, in Kyuden Bayushi's castle town."),
    "I572": ("Sea-glass Clasp", "Green, with the light still in it. For Granny Kinu, in Hisatu Kensu."),
    "I578": ("Onui's Silver Needle", "Kept bright for eleven years. For Onui, in Kyuden Bayushi's castle town."),
    "I579": ("White Marsh Reed", "Half a flute, for very small hands. For Granny Kinu, in Hisatu Kensu."),
    "I580": ("Blank Mask Lining", "Cut for a face nobody measured. For the masked seamstress, in Kamen no Toshi."),
    "I581": ("Nameless Stone Chip", "From a stone with nothing on it. For the masked seamstress, in Kamen no Toshi."),
    "I582": ("Shioden Bell Bronze", "From a bell that cracked. For Ohari, in the Town of Buried Leaves."),
    "I583": ("Caravan Horsehair", "Grey, long and very strong. For Ohari, in the Town of Buried Leaves."),
    "I584": ("Archive Sealing Wax", "The real thing, eaten by mice on paper. For Ohari, in the Town of Buried Leaves."),
    "I585": ("Perfumer's Gum", "Holds till you die. Smells faintly of sandalwood. For Ohari, in the Town of Buried Leaves."),
    "I586": ("Warm Ash-stone", "As warm as a hand. For Old Ito, in the Dragon mountain town."),
}
ARTS = {"shinobi": "Steal and Copy", "maid": "herbal tea and a healing poultice",
        "clerk": "Deduce", "pilgrim": "Elemental Ward", "fox": "Trickster", "soldier": "Cover and Heavy Slash"}


def armor(table):
    for base, upgraded, role, name, defense, improved, *_ in COSTUMES:
        for item, value in ((base, defense), (upgraded, improved)):
            table[item] = dict(deepcopy(table["A100"]), name=("Reinforced " if item == upgraded else "") + name,
                               desc=f"Mitsue alone can wear this disguise. Grants {ARTS[role]}.",
                               PDEF=value, price=0, rt_costume=role)


    table["A188"] = dict(deepcopy(table["A102"]), name="Shinobi Mask", PDEF=1, price=0,
                         rt_costume_head="shinobi", desc="Mitsue's folded cloth mask. Worn with her shinobi costume.")


def materials(table):
    for item, (name, desc) in MATERIALS.items():
        table[item] = dict(deepcopy(table["I244"]), name=name, price=0, desc=desc)


def skills(table):
    for sid, source, name in (("S950", "S127", "Willow Poultice"), ("S951", "S176", "Restorative Herb Tea"),
                              ("S952", "S505", "Trickster")):
        skill = deepcopy(table[source])
        for k in list(skill):
            if k.startswith("rt_"):
                del skill[k]
        skill.update(name=name, addlist=True, consume=[1,8], rt_school=True)
        table[sid] = skill
    table["S950"]["desc"] = "Maid outfit art. Spend TP to heal one ally and cure poison."
    table["S951"]["desc"] = "Maid outfit art. Spend TP to heal all allies and cure poison."
    table["S952"]["desc"] = "Spend 8 TP to borrow a random battle art from another character for this action. Other requirements are waived."
