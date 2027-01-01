"""The Last Watch. Persist classifications on enemies, independent of UI language."""
from copy import deepcopy

# Explicit roster. Sparring partners, human rivals, free ogres, and spirits
# with a simple jade weakness do not automatically count as Shadowlands foes.
TAINTED = frozenset("""
Ash Ghoul | Ash-Skin Goblin | Bakemono Wolf-rider | Blood Leech | Blood-Hungry Acolyte
Bloodspeaker Adept | Bloodspeaker Remnant | Body of Damned Time | Captain of the Dead
Cellar Ogre | Crimson Onikage | Doji Nashiko | Fallen Akutsukai | Fallen Bloodspeaker
Fallen Goblin | Fallen Ogre | Fallen Oni Spawn | Fallen Onikage | Fear Shade | Ghul
Goblin | Goblin Berserker | Goblin Chucker | Goblin Experiment | Goblin Fanatic
Goblin Raider | Goblin Scavenger | Goblin Sergeant | Goblin Sneak | Goblin Warmonger
Goblin in a Hat | Grave-Fat Zombie | Hioninmaru | Hyakuhei | Kommei-brood Oni
Lesser Shadowspawn | Maho Matriarch | Maho Puppet | Maho-tsukai | Many-Legged Horror
Moto Akutsukai | Nest Goblin | Nest Oni Spawn | Nest Onikage | Nikumizu | Ogre
Ogre Captain | Ogre Hag | Oni Spawn | Oni no Akuma | Oni no Ianwa | Oni no Kommei
Oni no Kuzushi | Oni no Okura | Oni no Tsukakoro | Oni of the Black River | Onibaba
Onikage | Plague Zombie | Possessed Legionnaire | Possessed Matsu Nagai | Quarry Ogre
Red-shadow Oni | Regiment of the Lost | Risen Dead | Shadow of Nine Faces | Skull Tide
The Empress of Nothing | The Other Face | Tsuno Ravager | Tsuno Warcaller | Zombie
""".strip().replace("\n", " | ").split(" | "))


def equip(weapons):
    club = deepcopy(weapons["W117"])
    club.update(name="Kisada's Tetsubo", skillid="S114", PATK=168, price=0, rt_unsellable=True,
                desc="The Great Bear's awakened club. Jade studs pierce Shadowlands armor. "
                     "Deals one-third more damage to the Tainted. (Tetsubo + Jade)")
    weapons["W164"] = club


def attack(skills):
    strike = deepcopy(skills["S108"])
    strike.update(name="The Great Bear's Stroke", rt_kisada=True,
                  desc="Kisada's tetsubo wakes against the Tainted. (Tetsubo + Jade)")
    skills["S114"] = strike


def tag(enemies):
    for foe in enemies.values():
        if isinstance(foe, dict) and foe.get("name") in TAINTED:
            foe["rt_tainted_foe"] = True


def variables(gv):
    for n, state in enumerate(("watch accepted", "river sentry found", "shelter relieved",
                               "road cleared", "tetsubo entrusted"), 1870):
        key = f"G{n}"
        row = dict(defval=False, type=1, name="The Last Watch: " + state)
        assert key not in gv or gv[key] == row, key
        gv[key] = row


def stage(mp, g):
    """Keep the Champion's existing seat, audience and siege visibility."""
    import last_watch
    f, setf, say = g.flag, g.setf, g.sayd
    hall = mp["M504"]["event"]
    seat = hall["#11#"]
    assert seat["mdlid"] == "EP300"
    active = [f("G286"), f("G1320")]
    ev = g.Events(None)
    ev.n = 10
    ev.pos = lambda x, z, d: list(seat["pos"])
    ev.talk(52, 55, "EP300", [
        (None, [g.narrate("...")]),
        (active, [
            say("Kisada", "Two men still have the watch on Hida road. I sent their relief at dawn. The relief came back alone.", "worried"),
            say("Natsuko", "Where did they lose the trail?", "neutral", "think"),
            say("Kisada", "At the wayside shrine, east of the castle. Can you find my men?", "neutral"),
            g.choices(("Take the watch.", [
                say("Natsuko", "I'll start at the shrine.", "determined", "rei"), setf("G1870")]),
                      ("I need to prepare.", [say("Kisada", "Then see to it.", "neutral")]))]),
        (active + [f("G1870")], [
            say("Kisada", "Bring me word of both men, Hiruma.", "worried")]),
        (active + [f("G1873")], [
            say("Natsuko", "Both accounted for, my lord. They held the road against two oni and an onikage.", "neutral", "rei"),
            say("Kisada", "The older one taught me to stand watch. Did he tell you that?", "neutral"),
            say("Natsuko", "He told me I was late.", "surprised"),
            say("Kisada", "He used to tell me that, too.", "happy"),
            say("Kisada", "Here. Take my tetsubo. When the jade stirs under your hand, look to the dark.", "determined"),
            say("Natsuko", "I'll keep the watch, my lord.", "determined", "rei"),
            *g.got("W164", "Kisada's Tetsubo"), setf("G1874")]),
        (active + [f("G1874")], [say("Kisada", "Go easy on the old man. He was never late in his life.", "happy")])
    ], reqs=seat["reqs0"])
    hall.update(ev.ev)

    road = mp["M140"]["event"]
    ev = g.Events(None)
    ev.n = 86
    ev.pos = lambda x, z, d: [x, 4, z, d]
    watch = active + [f("G1870"), f("G1874", False)]
    ev.talk(73, 22, "EP334", [
        (None, [
            say("Watch veteran", "You're late.", "neutral"),
            say("Natsuko", "And you're bleeding. Give me your arm.", "worried"),
            g.choices(("Bind his wound.", [
                say("Watch veteran", "Tighter. There. My boy's at the shelter to the east. He drew them off me.", "worried"),
                say("Natsuko", "Stay low. I'll find him.", "determined"), setf("G1871")]),
                      ("Check the road first.", []))]),
        ([f("G1871")], [say("Watch veteran", "The shelter's east of here. Hurry.", "worried")]),
        ([f("G1873")], [say("Watch veteran", "My boy's safe? Good. Give the Bear my regards.", "happy")])
    ], reqs=watch)
    ev.talk(118, 23, "EP330", [
        (None, [
            say("Shelter sentry", "Keep down! There's a horse by the milestone. I put two arrows through its heart.", "worried"),
            say("Natsuko", "Still standing?", "worried"),
            say("Shelter sentry", "Still grazing. Two oni with it. Did you see my father?", "worried"),
            say("Natsuko", "He's waiting for you. Cover me from here.", "determined"), setf("G1872")]),
        ([f("G1872")], [say("Shelter sentry", "By the stone, just east of us.", "neutral")]),
        ([f("G1873")], [say("Shelter sentry", "I'll take him home. Tell Lord Kisada the road's clear.", "happy")])
    ], reqs=watch + [f("G1871")])
    foes = watch + [f("G1872"), f("G1873", False)]
    fight = [g.choices(("Drive them off the road.", [
        dict(g.battle("M001", 176), losefunc=1),
        g.if_([g.WON], [
            say("Natsuko", "All clear! Get your father. I'll report to Lord Kisada.", "determined"), setf("G1873")],
            [say("Natsuko", "Back to the shelter. We'll try again.", "hurt")])]),
        ("Fall back.", []))]
    for x, z, model in [(131, 22, "EP208"), (146, 22, "EP116"), (150, 23, "EP208")]:
        ev.talk(x, z, model, [(None, fight)], reqs=foes, d=2)
    # A follow-up reply owns its visibility check. Keep the same story
    # and party requirements after bandaging the father and relieving his son.
    for key, row in ev.ev.items():
        original = deepcopy(row)
        if key in ("#87#", "#88#"):
            for page in row["page"][1:]:
                page["reqs"] = row["reqs0"] + page["reqs"]
        assert key not in road or last_watch.original_event(road[key], "M140", int(key[1:-1])) in (original, row), key
        road[key] = row
    last_watch.stage(mp)
