"""Health and attack of the random-encounter foes, set from watched fights (user 2026-12-19: the old formulas are
outdated, "edit and feel it out").

_foe_tuning.json holds {foe id: {"MAXHP": n, "PATK": n}}, worked out from 2,038 fights in the engine
(balance_encounters.py) with the parties that really meet each foe, wearing their jobs and the gear of that level.
Aim: about three rounds, costing the party about a third of its health; less in the first levels.
Damage is (2.1 x PATK - PDEF) x the skill's power.
2026-12-24 (the user's yes): the first fights are set for the level a traveler really arrives with, alone and on auto: Gendo Lv 1
(M309/M310: E426-E429), Sayo Lv 1 (the alley ambush E521/E522, a story fight), Rensei Lv 3-4 (M203/M204: E308-E312).
E607, the Orochi, is the one boss here: level 99, for a full party at 95-99. A balanced party with a healer
needs about 8-12 rounds; four attackers can end it in 4 and lose someone doing it.

gen_data.py calls apply() last, before it saves enemy.json. To patch the built enemy.json alone:
python -E tools/foe_tuning.py [--check]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "_foe_tuning.json")
ENEMY = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "data", "enemy.json"))


def apply(e):
    """Writes the tuned numbers into the enemy table e. Returns how many foes changed."""
    n = 0
    for fid, vals in json.load(open(TABLE, encoding="utf-8")).items():
        x = e.get(fid)
        if isinstance(x, dict) and any(x.get(k) != v for k, v in vals.items()):
            x.update(vals)
            n += 1
    return n


def main():
    raw = open(ENEMY, encoding="utf-8", newline="").read()
    e = json.loads(raw)

    def dump(d):
        return json.dumps(d, ensure_ascii=False, separators=(",", ":"))

    assert dump(e) == raw, "enemy.json is not in the format this tool writes"
    n = apply(e)
    print("%d foes changed" % n if n else "enemy.json is up to date")
    if "--check" in sys.argv:
        sys.exit(1 if n else 0)
    with open(ENEMY, "w", encoding="utf-8", newline="") as f:
        f.write(dump(e))


if __name__ == "__main__":
    main()
