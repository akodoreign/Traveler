"""The seamstresses: Mitsue's disguise upgrades as quests given by people (user 2026-12-21: "the Seamstresses need to be
separated from the stone statue things, they should be a person. there are plenty of open shops you can put them in, with
their own dialogs for their outfit upgrade quests").

Each disguise Mitsue gains on her road has one seamstress, in a town on that road, and only she knows how to do it (user:
"they are special, each quest should stay with the special person who knows how to do the outfit"). Each quest has three
stops in three different places on Mitsue's own road ("these quests should force you to run around a lot in the various
areas shosuro can go"): foes to rob, people with something to give, and things to find.

apply(mp) edits the built maps: the tailor choice leaves the district shrines, the seamstresses stand in their shops. It
can be run again at any time. main() also writes the flags and the Journal data (RokuganSeamstressData.sk).
    python -E -X utf8 tools/seamstresses.py"""
import json
import os

from mitsue_costumes import COSTUMES, MATERIALS

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project")
# A stop: item, how many, map, marker (world units = blocks / 2), the Journal's words. Foes' loot has no flag; a person or a
# find gives its item once, while the quest is on (FOUND flag).
LOOT, GIFT = 0, 1
QUESTS = {
    "maid": ("The Willow Apron", [
        (LOOT, "I241", 2, "M348", 38.0, 14.0, "Viper Skin", "from the vipers of Traitor's Grove"),
        (GIFT, "I578", 1, "M639", 43.0, 14.0, "Onui's Silver Needle", "with her sister Oren, at Shutai's River Gate"),
        (GIFT, "I571", 1, "M640", 43.0, 14.0, "Cave Spider Silk", "from Temur, in Kudo's Caravan Market")]),
    "fox": ("What the Fox Wore", [
        (LOOT, "I245", 2, "M350", 40.0, 12.0, "Spirit Flame", "from the will-o'-wisps on the River of Gold road"),
        (GIFT, "I579", 1, "M357", 47.0, 13.0, "White Marsh Reed", "deep in the west marsh, past Kudo's river crossing"),
        (GIFT, "I572", 1, "M639", 32.0, 27.0, "Sea-glass Clasp", "in the river sweepings at Shutai's River Gate")]),
    "shinobi": ("A Lining for Nobody", [
        (LOOT, "I285", 2, "M359", 40.0, 12.0, "Ninja-to Shard", "stolen from the Shadows-in-Black on the plains roads"),
        (GIFT, "I580", 1, "M641", 43.0, 14.0, "Blank Mask Lining", "from Fude, in Hisatu Kensu's Maskmakers' Lane"),
        (GIFT, "I581", 1, "M586", 52.0, 20.5, "Nameless Stone Chip", "in the shrine court of Kyuden Bayushi")]),
    "soldier": ("The Wrong Uniform", [
        (LOOT, "I265", 3, "M368", 38.0, 12.5, "Ration Tin", "stolen from the border patrols on the Ojatara road"),
        (GIFT, "I582", 1, "M643", 43.0, 14.0, "Shioden Bell Bronze", "from Dosan, on Shioden's Bellmaker's Walk"),
        (GIFT, "I583", 1, "M640", 43.0, 14.0, "Caravan Horsehair", "from Temur, in Kudo's Caravan Market")]),
    "clerk": ("Ink on the Cuffs", [
        (LOOT, "I264", 2, "M374", 35.0, 12.0, "Patrol Writ", "from the border patrols on Yotomo bell hill"),
        (GIFT, "I584", 1, "M584", 49.0, 17.5, "Archive Sealing Wax", "from the scribe in Kyuden Bayushi's archive court"),
        (GIFT, "I585", 1, "M644", 43.0, 14.0, "Perfumer's Gum", "from Senko, on Perfume Petal Blossom's Perfumer's Row")]),
    "pilgrim": ("The Mountain Hem", [
        (LOOT, "I315", 2, "M380", 40.0, 13.0, "Winter Pelt", "from the winter wolves on the mountain road"),
        (GIFT, "I586", 1, "M385", 40.0, 14.0, "Warm Ash-stone", "at the ash-shrines in Tamori's Furnace"),
        (LOOT, "I271", 2, "M356", 35.0, 12.0, "Sea Salt", "stolen from the blood leeches of the west marsh")]),
}
ROLES = {row[2]: row for row in COSTUMES}
ORDER = [row[2] for row in COSTUMES]
FIRST_FLAG, FIRST_ID = 2463, 281
FLAGS = {r: ["G%d" % (FIRST_FLAG + i * 4 + n) for n in range(4)] for i, r in enumerate(ORDER)}   # owned, taken, found, done
SHORT = {"shinobi": "The shinobi costume.", "maid": "The teahouse maid's uniform.", "fox": "The fox household kimono.",
         "clerk": "The records clerk's robe.", "pilgrim": "The pilgrim's habit.", "soldier": "The Iuchi camp uniform."}

GIFTS = [(r, n) for r in ORDER for n, st in enumerate(QUESTS[r][1]) if st[0] == GIFT]
FOUND = {k: "G%d" % (2487 + i) for i, k in enumerate(GIFTS)}

# Lines are (speaker, text); speaker "" = narration. S = the seamstress, M = Mitsue.
S, M = "S", "Mitsue"
PEOPLE = [
    {"key": "onui", "name": "Onui", "bust": "npc_village_herbalist", "mdl": "EP576", "map": "M952", "pos": [24, 2, 13, 2],
     "place": "Kyuden Bayushi castle town, the shop", "roles": ["maid"],
     "hello": [("", "Pins between her lips, a measuring cord round her neck. She looks at Mitsue's sleeves before her face."),
               (S, "Eleven years I kept the castle wardrobes. Half the people you bowed to today were wearing my work, "
                   "and some of them weren't who you thought.")],
     "alone": [(S, "I sew for one lady in particular. When Mitsue-san is with you, we'll talk.")],
     "none": [(S, "I'd need the garment itself. Bring it when it's yours, and don't tell me how it came to be.")],
     "offer": {"maid": [(S, "Is that a Willow Teahouse apron? Turn round. ...Who hemmed this, an enemy?"),
                        (M, "I was in a hurry."),
                        (S, "A maid carries trays past men with knives, dear. She ought to have something between her and "
                            "them. Viper skin for the stays. It bends when you bow. There's no shortage in Traitor's "
                            "Grove."),
                        (S, "And cave spider silk over it, so nothing rustles. Temur brings it up from the Crab caves "
                            "and sells it in Kudo, in the Caravan Market."),
                        (S, "And I'll want my silver needle. (sighing) My sister Oren has it, at the River Gate in "
                            "Shutai. She'll say I gave it to her. I didn't.")]},
     "wait": {"maid": [(S, "Not all of it yet? Take your time, dear. I've got eleven years of gossip to get through.")]},
     "ready": {"maid": [(S, "My needle! ...Did she ask after me? No, don't tell me. Yes. Tell me later.")]},
     "made": {"maid": [("", "She works without looking down, telling a scandal about somebody's cousin. By the end of it the "
                            "lining is in."),
                       (S, "There. Pour the tea, smile at the floor, and let them try.")]},
     "done": {"maid": [(S, "Is the bodice holding? Good. Don't boil it.")]},
     "bye": [(S, "Mind the pins on your way out.")]},

    {"key": "kinu", "name": "Granny Kinu", "bust": "npc_village_grandmother", "mdl": "EP1130", "map": "M956",
     "pos": [24, 2, 13, 2], "place": "Hisatu Kensu, the shop", "roles": ["fox"],
     "hello": [("", "An old woman is humming to a length of cloth, the way you'd settle a child."),
               (S, "Shh. It frays when it's nervous. ...There. Now, who are you being today?")],
     "alone": [(S, "There's a girl who walks with you sometimes, and never twice the same girl. Bring her.")],
     "none": [(S, "You haven't brought it. Cloth knows when it's only being talked about.")],
     "offer": {"fox": [(S, "Oh! That's Kitsune weaving. My mother's mother married a fox, you know. He was very polite."),
                       (M, "Did anyone notice?"),
                       (S, "Only the dogs. ...This wants spirit flame in the hem. The little lights on the River of Gold "
                           "road, past Shutai. Two. They go out if you're rude to them."),
                       (S, "Then a white reed from deep in the west marsh, to stiffen the collar. Foxes cut them for "
                           "flutes and leave the best ones lying about."),
                       (S, "And a clasp of sea-glass. The river carries it up to Shutai, don't ask me how, and they sweep "
                           "it into a bucket at the River Gate. As if it were rubbish!")]},
     "wait": {"fox": [(S, "I've told the kimono you're coming back. Don't make a liar of me.")]},
     "ready": {"fox": [(S, "There you are, little wave. Came all this way inland to hold somebody's collar shut.")]},
     "made": {"fox": [("", "She sews the clasp on with red thread and bites it off. For a moment the lamp throws a second "
                           "shadow behind her, with ears."),
                      (S, "It'll keep out more than the wind now. Bow to any fox you meet. One of them's family.")]},
     "done": {"fox": [(S, "Has it closed on its own yet? It will.")]},
     "bye": [(S, "Go softly. The silk's only just asleep.")]},

    {"key": "masked", "name": "Masked seamstress", "bust": "npc_masked_citizen", "mdl": "EP640", "map": "M364",
     "pos": [81, 4, 19, 2], "place": "Kamen no Toshi, the Merchant District", "roles": ["shinobi"],
     "hello": [("", "A masked woman, sewing without a lamp. Alone in this city, she looks up when a bare face goes by."),
               (S, "The others see faces, or they see nothing. I never learned to look that high. I see seams.")],
     "alone": [(S, "None of you is the one who changes. Bring me the woman with too many selves.")],
     "none": [(S, "You're describing it to me. Everyone here describes things. Bring me the cloth.")],
     "offer": {"shinobi": [(S, "Black, and black again. A garment for a person nobody saw. I made these once. Three hundred "
                               "years ago, or this morning."),
                           (M, "Did they work?"),
                           (S, "I can't tell you. I never saw them again. (beat) It's thin over the heart. They always "
                               "leave it thin there, and nobody says why."),
                           (S, "Steel for it, from someone else in black. They walk the plains roads at your back. Don't "
                               "ask them. Take."),
                           (S, "A lining cut for a mask that never got a face. Fude has one, in Hisatu Kensu. She's "
                               "keeping it for somebody."),
                           (S, "And a chip of the stone with no name on it. The shrine court, at Kyuden Bayushi. He wore "
                               "one of mine. I'd like him to be in this one.")]},
     "wait": {"shinobi": [(S, "Something is still missing. I would go myself, but the gate has forgotten which way I "
                              "face.")]},
     "ready": {"shinobi": [(S, "You came back. People say they will.")]},
     "made": {"shinobi": [("", "The needle goes in and out with no sound at all. When she's finished, Mitsue can't find the "
                              "stitches."),
                          (S, "Now it's thick over the heart. If someone asks who made it, say nobody. It's nearly a "
                              "name.")]},
     "done": {"shinobi": [(S, "It still fits. Then you're still the same person, underneath. How restful.")]},
     "bye": [(S, "Goodbye. I'll remember your hem.")]},

    {"key": "ohari", "name": "Ohari", "bust": "npc_net_mender", "mdl": "EP492", "map": "M960", "pos": [24, 2, 13, 2],
     "place": "The Town of Buried Leaves, the shop", "roles": ["soldier", "clerk"],
     "hello": [("", "Two heaps of torn uniforms, one Scorpion, one Unicorn. She's using the same thread on both."),
               (S, "If you've come to tell me which pile to do first, the door's behind you.")],
     "alone": [(S, "It's Mitsue's kit I'd be cutting. She can come and stand still for it herself.")],
     "none": [(S, "Haven't got it with you? Then I haven't got the time.")],
     "offer": {"soldier": [(S, "That's an Iuchi camp uniform. You're not Iuchi."),
                           (M, "Not today."),
                           (S, "I take these off boys who don't need them anymore. The arrow always comes in under the arm. "
                               "Always. Nobody in charge has ever asked me about it."),
                           (S, "So I'll plate it. Three ration tins, off the border patrols on the Ojatara road. They "
                               "beat out flat. Steal them full, I'm not proud."),
                           (S, "Rivets. Bell bronze, from Dosan in Shioden. It doesn't rust when it's bled on. And "
                               "horsehair to sew with, proper Unicorn horsehair. There's a trader in Kudo, Temur."),
                           (S, "Then at least one of these comes back to me with somebody still in it.")],
               "clerk": [(S, "A castle records robe, ink and all. You know what clerks die of? Standing behind someone "
                             "important."),
                         (M, "I'd planned to stand to one side."),
                         (S, "Paper, then. Don't make that face. Forty sheets, glued and sealed, turns a knife. Army "
                             "paper's best: two patrol writs, off the soldiers on Yotomo bell hill."),
                         (S, "The glue's perfumer's gum. Senko sells it in Perfume Petal Blossom. And the wax has to be "
                             "the real archive wax, from Kyuden Bayushi. If the seal's wrong, a clerk will notice. "
                             "Nobody else would, but a clerk will.")]},
     "wait": {"soldier": [(S, "That's not all of it. I'll still be here. So will the piles.")],
              "clerk": [(S, "You're short. Come back when you're not.")]},
     "ready": {"soldier": [(S, "All of it. Huh. Most people bring me half and a story.")],
               "clerk": [(S, "Writs, gum, wax. Good. Arms out.")]},
     "made": {"soldier": [("", "She sews hard and fast, and tugs each seam as if she means to hurt it."),
                          (S, "Under both arms. Now walk out of that war in it, whoever's it is.")],
              "clerk": [("", "She leaves the ink stains exactly where they were."),
                        (S, "There. Dull as rice water, and it'll turn a knife.")]},
     "done": {"soldier": [(S, "You're still in it. That's one.")],
              "clerk": [(S, "Slouch more. Clerks slouch.")]},
     "bye": [(S, "Shut the door. The thread's damp enough.")]},

    {"key": "ito", "name": "Old Ito", "bust": "npc_old_woman", "mdl": "EP462", "map": "M963", "pos": [24, 2, 13, 2],
     "place": "The Dragon mountain town, the shop", "roles": ["pilgrim"],
     "hello": [("", "Her eyes are white with age. She threads the needle on the first try."),
               (S, "Come in out of the cold. Let me feel your sleeve. Ah... you've come a long way, and not in one "
                   "set of clothes.")],
     "alone": [(S, "Where's that girl who walks like half a dozen people? I'd know her step anywhere.")],
     "none": [(S, "It isn't here, child. I'd smell the road on it.")],
     "offer": {"pilgrim": [(S, "A pilgrim's habit. Good, plain wool. Whoever wore it wasn't doing much praying."),
                           (M, "...I'm told it's the walking that counts."),
                           (S, "(laughing) So the monks say, and they've got boots. For the lining, I'll need two "
                               "winter pelts from the wolves on the mountain road."),
                           (S, "Bring me a warm ash-stone from the shrines in Tamori's Furnace. I'll sew it over "
                               "your heart."),
                           (S, "Two measures of sea salt for the pelts. The leeches in the west marsh are full of "
                               "it. I once asked to be carried to the sea. I'd like to smell it.")]},
     "wait": {"pilgrim": [(S, "No hurry. The mountain isn't going anywhere. Neither am I.")]},
     "ready": {"pilgrim": [("", "She opens the salt first, and holds it under her nose for a long while."),
                           (S, "So that's what it is. ...Thank you.")]},
     "made": {"pilgrim": [("", "She works by touch, and doesn't miss once. She keeps one pinch of the salt for herself."),
                          (S, "The wind will go round you now. Say a prayer while you're up there. A real one. It won't "
                              "show.")]},
     "done": {"pilgrim": [(S, "I can hear the hem. It swings right. You're walking like one person today.")]},
     "bye": [(S, "Mind the step. I always do.")]},
]
# The people and the things at the stops. gives: (role, stop number) -> what happens when that quest is on.
STOPS = [
    {"name": "Oren", "bust": "npc_fishwife", "mdl": "EP332", "map": "M639", "pos": [86, 4, 28, 2],
     "idle": [(S, "Carp, eel, more carp. If you want anything prettier, the river hasn't brought it.")],
     "gives": {("maid", 1): [
         (S, "Onui sent you? Eleven years she doesn't write, and she sends you for the needle."),
         (M, "She says you'll say she gave it to you."),
         (S, "She did give it to me! She threw it. It stuck in the door."),
         ("", "She takes it from inside her own collar, where it's been pinned a long time."),
         (S, "Tell her I kept it bright. And tell her the carp's good this year. She'll know that means come.")]}},
    {"name": "Temur", "bust": "npc_gaijin_trader", "mdl": "EP607", "map": "M640", "pos": [86, 4, 28, 2],
     "idle": [(S, "From the steppe, from the sea, from a man who swore it was his. All good prices!")],
     "gives": {("maid", 2): [
         (S, "Spider silk? Ha! You know what I pay the ratlings for this? Buttons. They think they are robbing me."),
         (M, "And what do you charge a maid?"),
         (S, "A maid, nothing. You didn't haggle, you didn't blink, and you counted my guards. So you're no maid, and I "
             "want you to remember I was friendly.")],
         ("soldier", 2): [
         (S, "Horsehair. For sewing? Then it's for a coat, and the coat's for a war."),
         (M, "It's for a woman who's tired of mending them."),
         ("", "He stops smiling, and cuts a long hank from the tail of his own grey mare. She lets him."),
         (S, "No charge. My brother wore that uniform.")]}},
    {"name": "Fude", "bust": "npc_mask_maker", "mdl": "EP624", "map": "M641", "pos": [86, 4, 28, 2],
     "idle": [(S, "Don't look at them all at once. They get ideas.")],
     "gives": {("shinobi", 1): [
         (S, "A lining with no mask. Who told you I had one?"),
         (M, "Someone in the city who sews in the dark."),
         ("", "Her brush stops."),
         (S, "My great-grandmother cut it for a customer who paid, and never came back to be measured. We've dusted it "
             "every new year since. Well. Take it to her. Tell her we're sorry about the wait.")]}},
    {"name": "Dosan", "bust": "npc_swordsmith", "mdl": "EP577", "map": "M643", "pos": [86, 4, 28, 2],
     "idle": [(S, "WHAT? Speak up! Forty years of bells!")],
     "gives": {("soldier", 1): [
         (S, "BRONZE? What for?"),
         (M, "Rivets. For under a soldier's arm."),
         (S, "FOR A SOLDIER'S FARM?"),
         (M, "(louder) His ARM."),
         ("", "He looks at the uniform, and answers quite softly."),
         (S, "Take this. It's from a bell that cracked. It only ever wanted to warn people.")]}},
    {"name": "Archive scribe", "bust": "npc_yogo_scribe", "mdl": "EP1167", "map": "M584", "pos": [98, 4, 35, 2],
     "idle": [(S, "If you're looking for a document, it doesn't exist. If it does exist, you're not looking for it.")],
     "gives": {("clerk", 1): [
         (S, "Sealing wax is issued on form nine."),
         (M, "I have a form eight."),
         (S, "Form eight is for ink. (beat) Whose robe is that? That's an east-stacks robe. Nobody from the east stacks "
             "has come back from an errand in six years."),
         ("", "The scribe looks left, then right, and writes something down as eaten by mice."),
         (S, "One stick. Come back from your errand.")]}},
    {"name": "Senko", "bust": "npc_charm_seller", "mdl": "EP493", "map": "M644", "pos": [86, 4, 28, 2],
     "idle": [(S, "Breathe in. That's plum. Breathe in again. That's still plum, dear, you can go.")],
     "gives": {("clerk", 2): [
         (S, "Gum! Everyone comes for the perfume. Nobody asks what holds it to the skin."),
         (M, "I'm trying to hold some paper to a shoulder."),
         (S, "Oh, it'll do that. It'll do that till you die. And you'll smell very faintly of sandalwood, so if anyone "
             "asks, you've been to a funeral.")]}},
    {"name": "", "mdl": "EP214", "map": "M639", "pos": [64, 4, 54, 2], "gives": {("fox", 2): [
         ("", "A bucket of river sweepings: string, a sandal, fish bones. Under the sandal, something green winks."),
         (M, "(crouching) You've come a long way to end up in a bucket.")]}},
    {"name": "", "mdl": "EP214", "map": "M357", "pos": [94, 4, 26, 2], "gives": {("fox", 1): [
         ("", "A reed-cutter's bucket, with nobody's footprints near it. One reed in it is as white as bone. Finger-holes "
              "have been started along the stem, much too small for a hand."),
         (M, "...I'll borrow it, then. Politely.")]}},
    {"name": "", "mdl": "EP219", "map": "M586", "pos": [104, 4, 41, 2], "gives": {("shinobi", 2): [
         ("", "A lacquer box, set down in front of a stone with nothing carved on it. The box is full of chips. People have "
              "been taking them, and people have been putting them back."),
         (M, "One of us, then. (bowing) I'll bring you home when I'm done.")]}},
    {"name": "", "mdl": "EP217", "map": "M385", "pos": [80, 3, 28, 2], "gives": {("pilgrim", 1): [
         ("", "An offering tray, half buried. Everything on it burned long ago except one smooth stone. It's as warm as a "
              "hand."),
         (M, "She'll like this. It feels like someone's still there.")]}},
]


def bare(o):
    """Without the "_g" cue marks that gen_maps.gesture_pass uses (and removes) for the travelers' own gestures."""
    if isinstance(o, dict):
        return {k: bare(v) for k, v in o.items() if k != "_g"}
    return [bare(v) for v in o] if isinstance(o, list) else o


def lines(g, who, rows):
    return [g.narrate(t) if s == "" else g.say(who["name"] if s == S else s, t) for s, t in rows]


def state(g, role):
    """W = 0 Mitsue away, 1 no garment, 2 not asked yet, 3 waiting for the material, 4 ready to sew, 5 done."""
    return g.script('W = ::Rokugan.seamState( "%s");' % role)


def sew(g, who, role, made):
    name = ROLES[role][3]
    return g.choices(("Hand it all over.", [
        g.script('W = ::Rokugan.seamSew( "%s");' % role),
        g.if_([g.flag("W")], made + [g.narrate("The %s is now the Reinforced %s." % (name, name))],
              [g.narrate("(Mitsue needs the garment and everything for it with her.)")])]), ("Not yet.", []))


def talk(g, who, role):
    """The whole conversation about one disguise. Only its own seamstress can do it."""
    offer, wait = lines(g, who, who["offer"][role]), lines(g, who, who["wait"][role])
    ready, made, done = (lines(g, who, who[k][role]) for k in ("ready", "made", "done"))
    need = [g.script('::Rokugan.seamNeed( this, "%s");' % role)]
    finish = ready + [sew(g, who, role, made)]
    accept = [g.setf(FLAGS[role][1]), g.narrate("Quest: %s" % QUESTS[role][0]), state(g, role),
              g.if_([g.flag("W", 4)], finish, need)]
    take = offer + [g.choices(("I'll bring it.", accept), ("Another time.", []))]
    out = g.if_([g.flag("W", 5)], done, None)
    for n, body in ((4, finish), (3, wait + need), (2, take), (1, lines(g, who, who["none"])),
                    (0, lines(g, who, who["alone"]))):
        out = g.if_([g.flag("W", n)], body, [out])
    return [state(g, role), out]


def page(g, who):
    menu = g.choices(*[(SHORT[r], talk(g, who, r)) for r in who["roles"]],
                     ("Just looking.", lines(g, who, who["bye"])))
    return lines(g, who, who["hello"]) + [menu]


def gift(g, st, key):
    role, n = key
    _, item, num, _, _, _, name, _ = QUESTS[role][1][n]
    return lines(g, st, st["gives"][key]) + [g.setf(FOUND[key])] + g.got(item, name, num) + [
        g.script('::Rokugan.seamNeed( this, "%s");' % role)]


def stop_page(g, st):
    """A person has a word for everyone; Mitsue's errand comes first, while she is here and it's still to do."""
    out = lines(g, st, st.get("idle", []))
    for key in reversed(list(st["gives"])):
        out = [g.script('W = ::Rokugan.seamWants( "%s", "%s");' % (key[0], FOUND[key])),
               g.if_([g.flag("W")], gift(g, st, key), out or None)]
    return out


def event(g, key, mdl, pos, memo, block, reqs0=None):
    return {"col": 0, "flags": 1, "mdlid": mdl, "name": "*custom-%s" % key.strip("#"), "page": [
        {"ani": {"id": "stand"}, "cmdblock": block, "memo": memo, "moveaction": "stop", "movespd": 4,
         "pararun": False, "reqs": None, "standani": None, "trigger": 2}],
        "pos": pos, "reqs0": reqs0, "role": "custom", "spawndist": 1}


CHESTS = {"M130": ("I571", "I104"), "M216": ("I572", "I257")}   # the old materials' chests, off Mitsue's road: other loot now


def apply(mp, g=None):
    """g: the gen_maps module (its command builders)."""
    if g is None:
        import gen_maps as g
    gone = 0
    for mid in ("M362", "M364"):
        for e in mp[mid]["event"].values():
            for p in e.get("page") or []:
                for c in p.get("cmdblock") or []:
                    if c.get("cmd") == "cmd_choices" and c.get("text0") == "Speak to the Scorpion tailor.":
                        n = len(c["cmdblocks"])
                        c["cmdblocks"] = c["cmdblocks"][1:]
                        for i in range(n - 1):
                            c["text%d" % i] = c["text%d" % (i + 1)]
                        del c["text%d" % (n - 1)]
                        gone += 1
    placed = [(w, "seamstress", page(g, w), None) for w in PEOPLE]
    for n, st in enumerate(STOPS):
        (role, k), = list(st["gives"])[:1] if not st["name"] else [(None, None)]
        shown = None if st["name"] else [{"lvar": FLAGS[role][1], "op": "==", "rvar": True},
                                         {"lvar": FOUND[role, k], "op": "==", "rvar": False}]
        placed.append((st, "seamstress stop %d" % n, stop_page(g, st), shown))
    for who, memo, block, shown in placed:
        ev = mp[who["map"]]["event"]
        key = next((k for k, e in ev.items() if any(p.get("memo") == memo for p in e.get("page") or [])), None)
        if not key:
            # Keep the marsh stop on its original save key when the crystal
            # chest (#117) is already in the generated event list.
            if who["map"] == "M357" and ev.get("#117#", {}).get("itemid") == "W162":
                key = "#115#"
                if key in ev:
                    raise ValueError("M357 seamstress stop already occupied")
            else:
                key = "#%d#" % (max(int(k.strip("#")) for k in ev if k.strip("#").isdigit()) + 1)
        ev[key] = bare(event(g, key, who["mdl"], who["pos"], memo, block, shown))
        if shown:
            ev[key]["rt_glint"] = True                                  # (RokuganSeamstress.sk: it sparkles)
    for mid, (old, new) in CHESTS.items():
        for e in mp[mid]["event"].values():
            if e.get("role") == "itemchest" and e.get("itemid") == old:
                e["itemid"] = new
    print("seamstresses: %d placed, %d stops, %d shrine tailors removed" % (len(PEOPLE), len(STOPS), gone))


def the(who):
    return "the masked seamstress" if who["key"] == "masked" else who["name"]


def write_plugin_data():
    q = json.dumps
    by = {r: w for w in PEOPLE for r in w["roles"]}
    out = ["// Generated by tools/seamstresses.py (do not edit): Mitsue's disguise upgrades as Journal quests.",
           "::Rokugan.SEAM <- {"]
    for r in ORDER:
        stops = [[st[1], st[2], st[6], st[7], st[3], st[4], st[5], FOUND.get((r, n))] for n, st in enumerate(QUESTS[r][1])]
        out.append("\t%s = { id = %d, base = %s, better = %s, flags = %s, stops = %s }," % (
            r, FIRST_ID + ORDER.index(r), q(ROLES[r][0]), q(ROLES[r][1]), q(FLAGS[r]), q(stops)))
    out[-1] = out[-1].rstrip(",")
    out.append("};")
    for i, r in enumerate(ORDER):
        w, (title, stops), f = by[r], QUESTS[r], FLAGS[r]
        out.append("::Rokugan.JOURNAL_QUESTS.append( { id = %d, who = \"P105\", title = %s, open = %s, taken = %s, hunted = %s,"
                   " done = %s, job = null, offer = %s, hunt = %s, back = %s });" % (
                       FIRST_ID + i, q("Seamstress: " + title), q([f[0]]), q(f[1]), q(f[2]), q(f[3]),
                       q("%s: %s can reinforce the %s." % (w["place"], the(w), ROLES[r][3])),
                       q("Three things for %s." % the(w)),
                       q("Back to %s. %s." % (the(w), w["place"]))))
        out.append("::Rokugan.MK_QUEST[%d] <- %s;" % (FIRST_ID + i, q([w["map"], w["pos"][0] / 2.0, w["pos"][2] / 2.0] +
                                                                    list(stops[0][3:6]))))
    for w in PEOPLE:
        row = [w["pos"][0] / 2.0, w["pos"][2] / 2.0, [[[FLAGS[r][0]], FLAGS[r][1], FLAGS[r][3]] for r in w["roles"]]]
        out.append("if( !(%s in ::Rokugan.QM_NPC)) ::Rokugan.QM_NPC[%s] <- [];" % (q(w["map"]), q(w["map"])))
        out.append("::Rokugan.QM_NPC[%s].append( %s);" % (q(w["map"]), q(row)))
    for w in PEOPLE + [st for st in STOPS if st["name"]]:
        out.append("::Rokugan.bustnames[%s] <- %s;" % (q(w["name"]), q(w["bust"])))
    path = os.path.join(PROJ, "plugin", "rokugan", "RokuganSeamstressData.sk")
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


def patch(path, change, **fmt):
    """Rewrite one data file in its own format; refuse if that format isn't what we think it is."""
    raw = open(path, encoding="utf-8", newline="").read()
    data = json.loads(raw)
    tail = "\n" if raw.endswith("\n") else ""
    if json.dumps(data, ensure_ascii=False, **fmt) + tail != raw:
        raise SystemExit("unexpected format: " + path)
    change(data)
    open(path + ".new", "w", encoding="utf-8", newline="").write(json.dumps(data, ensure_ascii=False, **fmt) + tail)
    os.replace(path + ".new", path)


def flags(data):
    for r in ORDER:
        for f, what in zip(FLAGS[r], ("owned", "taken", "materials in hand", "done")):
            data[f] = {"defval": False, "name": "Seamstress, %s: %s" % (r, what), "type": 1}
    for (r, n), f in FOUND.items():
        data[f] = {"defval": False, "name": "Seamstress, %s: %s given" % (r, QUESTS[r][1][n][6]), "type": 1}


def item_texts():
    """The quest materials (item.json keeps its own layout, so new entries are copies of I572's own text)."""
    path = os.path.join(PROJ, "data", "item.json")
    raw = open(path, encoding="utf-8", newline="").read()
    old = json.loads(raw)
    nl = "\r\n" if "\r\n" in raw else "\n"
    i = raw.index('\t"I572": {')
    block = raw[i:raw.index("}", i) + 1]
    for item, (name, desc) in MATERIALS.items():
        made = block.replace("I572", item).replace(json.dumps(old["I572"]["name"]), json.dumps(name)).replace(
            json.dumps(old["I572"]["desc"]), json.dumps(desc))
        if item in old:
            a = raw.index('\t"%s": {' % item)
            raw = raw[:a] + made + raw[raw.index("}", a) + 1:]
        else:
            end = raw.rindex("}", 0, raw.rindex("}")) + 1
            raw = raw[:end] + "," + nl + made + raw[end:]
    new = json.loads(raw)
    assert all(new[k] == old[k] for k in old if k not in MATERIALS)
    open(path, "w", encoding="utf-8", newline="").write(raw)


def main():
    data = os.path.join(PROJ, "data")
    patch(os.path.join(data, "map.json"), apply, indent=2)
    patch(os.path.join(data, "gvar.json"), flags, indent=2)
    item_texts()
    write_plugin_data()


if __name__ == "__main__":
    main()
