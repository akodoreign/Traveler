"""Build Crab Chapter 1, Hoshi-no-Ichi (S03 to S05): the town, the quarry camp, the inn and the night coast road.

Run inside the editor after build_crab_ch1.py (it uses that script's cast):
    UnrealEditor-Cmd.exe RokuganTraveler.uproject -run=pythonscript -script="D:/TravelerUnreal/tools/build_crab_ch1_town.py"

The dialogue is the new script in docs/dialogue/crab-ch1.md (S03 to S05). Levels are greybox blockouts. The wrestling
match with Gonta is a chance roll until the Sumai mini-game exists (two losses and he lets her win).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "D:/TravelerUnreal/tools")
from ue_common import *  # noqa: E402,F401,F403

import unreal  # noqa: E402

ROOT = "/Game/Story/Crab/Ch1"
DLG = ROOT + "/Dialogue"
MAPS = ROOT + "/Maps"
TOWN = MAPS + "/L_HoshiNoIchi_Town"
INN = MAPS + "/L_HoshiNoIchi_Inn"
QUARRY = MAPS + "/L_OldQuarry_Camp"
COAST = MAPS + "/L_CoastRoad_Night"
OFFICE = MAPS + "/L_Garrison_TomoeOffice"

natsuko = unreal.load_asset("/Game/Characters/Natsuko/CHR_Natsuko")
if natsuko is None:
    raise RuntimeError("run build_crab_ch1.py first (Natsuko is missing)")
kiyo = character("Kiyo", "Kiyo")
taneo = character("Taneo", "Hida Taneo")
satomi = character("Satomi", "Seppun Satomi")
gonta = character("Gonta", "Gonta")
squeak = character("Squeak", "Squeak")
W = E  # emotions

ASKED = "Crab.Ch1.Asked"            # how many townsfolk Natsuko asked about the eggs
TRAIL_OPEN = "Crab.Ch1.QuarryKnown"  # the quarry objective has been given
S04_DONE = "Crab.Ch1.S04"
RESTING = "Crab.Ch1.Resting"
THEFT_DONE = "Crab.Ch1.S05"

# -------------------------------------------------------------------------------------------- S03

s03 = dialogue("DLG_S03_NoEggs", DLG, "Crab Ch1 S03 (main M103). docs/dialogue/crab-ch1.md.", [
    node("market", [
        line("Rice, onions, lamp oil. Form a line!", name="Cart driver", cues=[cue(Cue.CAMERA, target="CamMarket")]),
        line("Eggs. Tell me you brought eggs.", name="Market woman"),
        line("Pickled radish. Three barrels of it.", name="Cart driver"),
        line("Radish.", name="Market woman", emotion=W.SAD),
        line("Rest, she said. Eat something hot, she said.", natsuko),
    ], next_node="stall"),
    node("stall", [
        line("Girl. What is this?", taneo, cues=[cue(Cue.CAMERA, target="CamStall", duration=0.8, wait=True)]),
        line("Egg-drop soup, my lord!", kiyo, W.WORRIED),
        line("Then where is the egg?", taneo, W.ANGRY),
        line("There isn't one, my lord, there isn't an egg anywhere in town, I swear on my mother!", kiyo, W.WORRIED),
        line("So I'm drinking hot water with ambitions.", taneo, W.ANGRY),
        line("It's drop soup.", natsuko, cues=[cue(Cue.LOOK_AT, "Taneo", "Player")]),
        line("It's what?", taneo, W.SURPRISED),
        line("Drop soup. They dropped the egg. You're getting the honest version. Very Crab, if you ask me.", natsuko),
        line("Drink it and let her get on with her day.", natsuko),
        line("(A long pause. He drinks. Then he laughs, a big helpless laugh that rattles the bowls.)"),
        line("Drop soup! You're off the Wall, aren't you.", taneo, W.HAPPY),
        line("Is it the manners?", natsuko, W.HAPPY),
        line("Nobody else in this town would dare.", taneo, W.HAPPY),
        line("Thank you! He's been shouting at that bowl for three days.", kiyo, W.HAPPY,
             cues=[cue(Cue.LOOK_AT, "Player", "Kiyo")]),
        line("Why is there no egg in a town full of hens?", natsuko),
        line("Nobody knows. The hens lay, and by morning the eggs are just... gone.", kiyo),
        line("And it's not only eggs. Fans, little mirrors, hairpins. Anything pretty.", kiyo),
        line("Everyone says it's the Hidden Ones. Ronin, up at the old quarry. Thieves, the magistrate says.", kiyo),
        line("A gang that steals eggs and hairpins. The Wall could learn from them.", natsuko, W.HAPPY,
             effects=[objective("Ask around Hoshi-no-Ichi about the missing eggs.")]),
    ]),
])


def townsfolk(name, speaker, flag, first, again):
    """A townsperson: the first talk counts toward the quarry objective (after three, it's given)."""
    return dialogue(name, DLG, "Crab Ch1 S03 town talk.", [
        node("talk", [line(first, **speaker)], branches=[branch([flag_is(flag)], "again")], next_node="count"),
        node("again", [line(again, **speaker)]),
        node("count", [line("(Natsuko makes a note of it.)", effects=[set_flag(flag), add_flag(ASKED)])],
             branches=[branch([flag_is(ASKED, unreal.TravelerCompare.GREATER_OR_EQUAL, 3), flag_unset(TRAIL_OPEN)], "trail")]),
        node("trail", [line("Everyone points the same way: the Hidden Ones, up the north trail at the old quarry.", natsuko,
                            effects=[set_flag(TRAIL_OPEN), objective("Visit the Hidden Ones' camp at the old quarry, up the north trail.")])]),
    ])


gonbei_talk = townsfolk("DLG_Town_Gonbei", {"name": "Gonbei, egg merchant"}, "Crab.Ch1.AskedGonbei",
                        "Forty hens, scout. Forty! And not one egg to sell by breakfast.",
                        "If you find my eggs, I'll name a hen after you.")
kanbe_talk = townsfolk("DLG_Town_Kanbe", {"name": "Yasuki Kanbe, magistrate"}, "Crab.Ch1.AskedKanbe",
                       "The Hidden Ones did it. The matter is closed. I'm going to lunch.",
                       "Still closed. Still lunch.")
kite_talk = townsfolk("DLG_Town_KiteChild", {"name": "Child with a kite"}, "Crab.Ch1.AskedChild",
                      "Someone took my mirror! I flash it at my friend across the bay. Now she thinks I'm gone.",
                      "If you find it, it's round, with a crack on one side.")
veteran_talk = townsfolk("DLG_Town_Veteran", {"name": "Old Wall veteran"}, "Crab.Ch1.AskedVeteran",
                         "Forty years on the Wall, girl. Now I hold up this bench. Less shouting, same view.",
                         "Don't let them make you rest. It never takes.")
kiyo_talk = dialogue("DLG_Town_Kiyo", DLG, "Crab Ch1 town talk.", [
    node("talk", [line("Drop soup's on the menu now. Two zeni. People are ordering it!", kiyo, W.HAPPY)])])
taneo_talk = dialogue("DLG_Town_Taneo", DLG, "Crab Ch1 town talk.", [
    node("talk", [line("Drop soup. Ha!", taneo, W.HAPPY)])])

satomi_talk = dialogue("DLG_S03b_Satomi", DLG, "Crab Ch1 S03b (optional). docs/dialogue/crab-ch1.md.", [
    node("talk", branches=[branch([flag_is("Crab.Ch1.SatomiOnce")], "ask")], next_node="first"),
    node("first", [line("A Crab, this far up the coast. Have you seen... no. Forgive me. It's nothing.", satomi, W.WORRIED,
                        effects=[set_flag("Crab.Ch1.SatomiOnce")])]),
    node("ask", [
        line("You're the scout. People say you notice things.", satomi, cues=[cue(Cue.LOOK_AT, "Satomi", "Player")]),
        line("Noticing things and hitting things. It's a short list.", natsuko),
        line("My nephew came down to this coast a month ago. Seppun Ryozo. He serves in the Imperial guard.", satomi),
        line("He was... unhappy, in the capital. He had notions. His letters stopped.", satomi, W.WORRIED),
        line("Notions about what?", natsuko, W.WORRIED),
        line("If you hear his name, come to me. To me, and no one else.", satomi, W.WORRIED,
             effects=[set_flag("Crab.Ch1.TalkedSatomi")]),
    ]),
])

# -------------------------------------------------------------------------------------------- S04

camp_notes = [
    line("A pot of bark simmering over the fire. Someone is calling it soup."),
    line("Rice sacks, folded flat. Empty for a long time."),
    line("A small carving knife and a pile of shavings. Whatever was being carved is gone.",
         effects=[set_flag("Crab.Ch1.LookedAround")]),
]
s04 = dialogue("DLG_S04_HiddenOnes", DLG, "Crab Ch1 S04 (main M104). Wrestling is a chance roll until the Sumai mini-game.", [
    node("ridge", [
        line("Move aside, scout. We clear this rat's nest at noon.", name="Guard sergeant",
             cues=[cue(Cue.CAMERA, target="CamCamp", duration=0.8, wait=True)]),
        line("Then I've got until noon.", natsuko),
        line("It's your neck.", name="Guard sergeant"),
        line("A Crab. Come to watch the Yasuki burn us out?", gonta, W.ANGRY, cues=[cue(Cue.LOOK_AT, "Player", "Gonta")]),
        line("Came to see if there's anything here worth burning.", natsuko),
        line("I've got nothing to say to a Crab.", gonta, W.ANGRY),
        line("Fine. Don't say anything. Wrestle me.", natsuko, W.DETERMINED),
        line("Now that I understand.", gonta, W.HAPPY),
    ], next_node="choose"),
    node("choose", choices=[
        choice("Wrestle Gonta.", "match"),
        choice("Look around the camp first.", "look", conditions=[flag_unset("Crab.Ch1.LookedAround")]),
        choice("Leave.", "leave"),
    ]),
    node("look", camp_notes, next_node="choose"),
    node("match", [line("(They lock arms. The whole camp leans in.)")],
         branches=[branch([chance(55)], "won"), branch([flag_is("Crab.Ch1.Throws", unreal.TravelerCompare.GREATER_OR_EQUAL, 2)], "given")],
         next_node="lost"),
    node("lost", [line("(Gonta plants her in the dirt. She gets up.)", effects=[add_flag("Crab.Ch1.Throws")]),
                  line("Again.", natsuko, W.DETERMINED)], next_node="choose"),
    node("given", [line("(This time Gonta's grip slips, a little too easily. He goes down anyway.)"),
                   line("Don't look at me like that. You'd have got me eventually.", gonta)], next_node="talk"),
    node("won", [line("(Gonta hits the ground flat on his back. The camp goes silent. Then he roars with laughter.)"),
                 line("Ha! Like being hit by a rockslide!", gonta, W.HAPPY)], next_node="talk"),
    node("talk", [
        line("Now you can say things.", natsuko, W.HAPPY),
        line("Look around. Do we look like people with eggs to spare?", gonta),
        line("We're boiling bark. Something's robbing this whole coast, us included. My boy carved a wooden fish. Gone.", gonta, W.SAD),
        line("...Who steals a wooden fish?", natsuko, W.WORRIED),
        line("Something small. Comes at night. Leaves a smell like a bad egg.", gonta),
        line("Sergeant. They've got nothing. Not even soup.", natsuko),
        line("...The magistrate won't like that.", name="Guard sergeant"),
        line("The magistrate doesn't like anything. Go home.", natsuko),
        line("Crab! When you need a rockslide, ask for Gonta!", gonta, W.HAPPY,
             effects=[set_flag("Crab.Ch1.HiddenOnesCleared"), set_flag(S04_DONE),
                      objective("It's been a long day. Rest at the inn in Hoshi-no-Ichi.")]),
    ]),
    node("leave", [line("(Natsuko walks away. Behind her, the guards start down the ridge.)",
                        effects=[set_flag("Crab.Ch1.QuarryLeft"), set_flag(S04_DONE),
                                 objective("It's been a long day. Rest at the inn in Hoshi-no-Ichi.")])]),
])

# -------------------------------------------------------------------------------------------- S05

innkeeper = dialogue("DLG_Inn_Keeper", DLG, "Crab Ch1 inn.", [
    node("talk", [line("A room? Wall folk sleep free here. My brother's on the Wall.", name="Innkeeper")],
         branches=[branch([flag_is(S04_DONE), flag_unset(THEFT_DONE)], "rest")]),
    node("rest", choices=[choice("Rest for the night.", "night", effects=[set_flag(RESTING)]), choice("Not yet.", "None")]),
    node("night", [line("Up the stairs, end of the hall. The shutters stick.", name="Innkeeper")]),
])

s05 = dialogue("DLG_S05_Lamplight", DLG, "Crab Ch1 Lamplight (approved new scene) and the theft (main M120).", [
    node("lamp", [
        line("(Natsuko sits by the oil lamp and unrolls the map. Ink upon ink, each hand carrying the road a little "
             "further south. Her father's is the last, and goes the deepest.)",
             cues=[cue(Cue.CAMERA, target="CamLamp", duration=1.0, wait=True)]),
        line("A little further, Father.", natsuko),
        line("(She rolls the map, sets the case by her pack, and blows out the lamp.)",
             effects=[set_flag("Crab.Ch1.LampOut")]),
        line("(Dark. Snoring through the wall. A tiny scratching.)", cues=[cue(Cue.WAIT, duration=1.0)]),
        line("...Wrong pack, little friend.", natsuko, W.DETERMINED),
        line("(A small furred shape with enormous ears freezes, snatches the map case, and dives out of the window.)"),
        line("Not! The! Map!", natsuko, W.ANGRY,
             effects=[set_flag(THEFT_DONE), objective("Follow the nezumi.")]),
    ]),
])

clue_one = dialogue("DLG_Coast_Prints", DLG, "Crab Ch1 follow-walk clue.", [
    node("look", [line("Little clawed prints, fresh. They lead toward the cliffs.", effects=[set_flag("Crab.Ch1.Clue1")])])])
clue_two = dialogue("DLG_Coast_Hairpin", DLG, "Crab Ch1 follow-walk clue.", [
    node("look", [line("A lacquered hairpin, set down neatly in the middle of the path. Dropped on purpose?",
                       effects=[set_flag("Crab.Ch1.Clue2")])])])
clue_three = dialogue("DLG_Coast_Smell", DLG, "Crab Ch1 follow-walk clue.", [
    node("look", [line("The smell of rotten eggs. A great many rotten eggs.", effects=[set_flag("Crab.Ch1.Clue3")])])])

squeak_scene = dialogue("DLG_S05_Squeak", DLG, "Crab Ch1 S05, the cave mouth (main M105).", [
    node("cave", [
        line("Scout-who-fights-in-dark! Here! Come, come!", squeak, W.HAPPY,
             cues=[cue(Cue.CAMERA, target="CamCave", duration=0.8, wait=True), cue(Cue.LOOK_AT, "Player", "Squeak")]),
        line("You talk.", natsuko, W.SURPRISED),
        line("Talk very good. Squeak-of-Many-Eggs, that one is me.", squeak, W.HAPPY),
        line("You stole my map.", natsuko, W.ANGRY),
        line("Yes! Clever-clever. Scout chase map, map come here, scout come here.", squeak, W.HAPPY),
        line("...You stole my father's map so I'd follow you.", natsuko, W.ANGRY),
        line("Yes! Shiny-man sad. Shiny-man wrong. Eggs, eggs, eggs, all wrong!", squeak, W.WORRIED),
        line("Shiny-man say eggs make magic. Eggs make nothing! Only stink!", squeak, W.ANGRY),
        line("Tribe say Squeak is crazy. Squeak say: fetch the scout. Scout fights bad things in the dark.", squeak),
        line("Who's the shiny man?", natsuko),
        line("Shiny-man-in-armour. He feeds us. He loves us. He is very wrong.", squeak, W.SAD),
        line("...All right. Show me.", natsuko, W.DETERMINED,
             effects=[set_flag("Crab.Ch1.MetSqueak"), objective("Follow Squeak into the egg caves.")]),
    ]),
])

# -------------------------------------------------------------------------------------------- the town

fresh_level(TOWN)
sky_and_sun(-48, -35, 3.5, 1.0, 0.015)
box("Ground", (0, 0, -20), (8000, 6000, 40))
box("Street", (0, 0, 1), (7000, 700, 2))
for i, x in enumerate(range(-2800, 3000, 700)):           # stalls on both sides of the street
    for side, y in (("N", 650), ("S", -650)):
        box(f"Stall{side}{i}", (x, y, 90), (400, 260, 180))
        box(f"Awning{side}{i}", (x, y * 0.85, 200), (440, 240, 12))
box("NoodleStall", (400, 380, 55), (300, 80, 110))
box("NoodleRoof", (400, 450, 240), (380, 260, 12))
box("TeaHouse", (-1800, -1150, 200), (800, 600, 400))
box("Inn", (1800, -1150, 250), (900, 700, 500))
box("SaltCart", (-400, -150, 70), (260, 140, 140))
level_settings((0, 0, 300), new_game=unreal.load_asset(ROOT + "/NG_CrabCh1"))
player_start((-2900, 0, 100), 0, "Cart")
player_start((1800, -700, 100), 90, "InnDoor")
player_start((0, 2600, 100), -90, "NorthTrail")
player_start((3200, 0, 100), 180, "EastRoad")
npc("Taneo", taneo, (520, 250, 100), -90, taneo_talk)
npc("Kiyo", kiyo, (400, 470, 100), -90, kiyo_talk)
npc("Gonbei", None, (-1200, 420, 100), -90, gonbei_talk)
npc("Kanbe", None, (1000, -420, 100), 90, kanbe_talk)
npc("KiteChild", None, (-500, -420, 100), 90, kite_talk)
npc("Veteran", None, (2400, 420, 100), -90, veteran_talk)
npc("Satomi", satomi, (-1800, -780, 100), 90, satomi_talk)
camera("CamMarket", (-3600, -900, 600), -16, 20, 50)
camera("CamStall", (150, -250, 230), -10, 55, 40)
scene_trigger("Scene_S03", (-2900, 0, 100), s03, auto=True, required="Crab.Ch1.S02", done="Crab.Ch1.S03")
door("ToInn", (1800, -770, 120), INN, "Door", interact=True)
door("ToQuarry", (0, 2900, 120), QUARRY, "Trail", size=(400, 60, 150))
levels.save_current_level()

# -------------------------------------------------------------------------------------------- the quarry camp

fresh_level(QUARRY)
sky_and_sun(-38, 20, 3.0, 1.0, 0.02)
box("QuarryFloor", (0, 0, -20), (4000, 4000, 40))
box("QuarryWallN", (0, 2000, 500), (4000, 100, 1000))
box("QuarryWallE", (2000, 0, 500), (100, 4000, 1000))
box("Ridge", (-1500, 0, 150), (800, 4000, 300))
for i, (x, y) in enumerate([(300, 300), (700, -200), (200, -600), (900, 500)]):
    box(f"Tent{i}", (x, y, 90), (300, 240, 180))
box("Fire", (500, 0, 15), (80, 80, 30))
point_light("Firelight", (500, 0, 80), 700.0, 600.0, (255, 140, 60))
level_settings((0, 0, 300))
player_start((-1400, 0, 400), 0, "Trail")
npc("Gonta", gonta, (650, 120, 100), 180)
npc("Sergeant", None, (-1500, 300, 400), 0)
camera("CamCamp", (-700, -900, 450), -15, 35, 50)
scene_trigger("Scene_S04", (-700, 0, 300), s04, required=TRAIL_OPEN, done="Crab.Ch1.S04Seen", size=(200, 1500, 300))
door("BackToTown", (-1900, 0, 400), TOWN, "NorthTrail", size=(60, 600, 200))
levels.save_current_level()

# -------------------------------------------------------------------------------------------- the inn

fresh_level(INN)
box("Floor", (0, 0, -10), (1400, 800, 20))
for label, center, size in (("WallN", (700, 0, 160), (20, 800, 340)), ("WallS", (-700, 0, 160), (20, 800, 340)),
                            ("WallE", (0, 400, 160), (1400, 20, 340)), ("WallW", (0, -400, 160), (1400, 20, 340))):
    box(label, center, size)
box("Counter", (-300, -250, 50), (300, 80, 100))
box("RoomWall", (250, 0, 160), (20, 800, 340))           # the guest room beyond the partition
box("Futon", (500, 150, 8), (200, 100, 16))
box("Window", (690, 150, 180), (20, 120, 90))
lamp = point_light("OilLamp", (450, 60, 60), 900.0, 600.0, (255, 170, 90))
point_light("HallLamp", (-300, 0, 260), 1500.0, 900.0, (255, 210, 160))
movable(spawn(unreal.SkyLight, (0, 0, 500), label="SkyLight"))
level_settings((0, 0, 300), view_height=800.0)
player_start((-600, 0, 100), 0, "Door")
npc("Innkeeper", None, (-300, -330, 100), 90, innkeeper)
camera("CamLamp", (300, -100, 130), -18, 35, 35)
night_scene = scene_trigger("Scene_S05", (500, 150, 100), s05, required=RESTING, done=THEFT_DONE,
                            next_map=COAST, next_spawn="Inn", size=(250, 250, 150))
night_scene.set_editor_property("start_when_ready", True)
door("ToTown", (-690, 0, 120), TOWN, "InnDoor", size=(60, 200, 150))
levels.save_current_level()

# -------------------------------------------------------------------------------------------- the coast road at night

fresh_level(COAST)
moon = movable(spawn(unreal.DirectionalLight, (0, 0, 1500), (-30, 160), "Moon"))
props(moon.light_component, intensity=0.5, light_color=unreal.Color(r=150, g=170, b=255, a=255), atmosphere_sun_light=True)
sky = movable(spawn(unreal.SkyLight, (0, 0, 1200), label="SkyLight"))
props(sky.light_component, real_time_capture=True, intensity=0.4)
spawn(unreal.SkyAtmosphere, (0, 0, 0), label="SkyAtmosphere")
box("Road", (0, 0, -20), (9000, 900, 40))
box("Cliffs", (0, 1400, 600), (9000, 1800, 1200))
box("Sea", (0, -2500, -200), (9000, 4000, 40))
box("CaveMouth", (3900, 600, 200), (300, 200, 400))
level_settings((0, 0, 300))
player_start((-4000, 0, 100), 0, "Inn")
npc("Squeak", squeak, (3700, 300, 100), 180)
examine("Clue_Prints", (-1800, 150, 40), clue_one, hide_when="Crab.Ch1.Clue1")
examine("Clue_Hairpin", (600, -150, 40), clue_two, hide_when="Crab.Ch1.Clue2")
examine("Clue_Smell", (2800, 250, 60), clue_three, hide_when="Crab.Ch1.Clue3")
camera("CamCave", (3100, -500, 350), -12, 40, 45)
scene_trigger("Scene_Squeak", (3500, 300, 100), squeak_scene, required="Crab.Ch1.Clue3", done="Crab.Ch1.MetSqueak",
              size=(300, 500, 200))
levels.save_current_level()

unreal.log("Crab Ch1 town built: " + ", ".join((TOWN, QUARRY, INN, COAST)))
