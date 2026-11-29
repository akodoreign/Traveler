"""Enemy definition for Hiro's well guardian."""

import copy


def add_guardian(enemies):
    if "E960" in enemies and enemies["E960"].get("name") != "Well Guardian":
        raise ValueError("Well guardian enemy ID already in use")
    tiger = copy.deepcopy(enemies["E030"])
    veteran = enemies["E590"]
    for key in ("ATK", "DEF", "PATK", "PDEF", "MATK", "MDEF", "MDF", "MTK", "AGI"):
        tiger[key] = max(1, round(veteran[key] * 0.8))
    tiger.update({
        "name": "Well Guardian", "desc": "A tiger spirit guarding the old well's clean water.",
        "LV": 45, "MAXHP": 15000, "RES": 11, "exp": 7000, "money": 600,
        "ai": copy.deepcopy(enemies["E527"]["ai"]),
    })
    for key in ("item0", "item1", "item2", "item3"):
        tiger[key]["itemid"] = None
    enemies["E960"] = tiger
