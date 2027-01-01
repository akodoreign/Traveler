"""Closed roads (user 2026-12-23: "rebuild the blocked path mechanic, give the guards all different lines, put the barricade
all the way across the edge of the map where its blocked instead of near the middle of the town. and give them different
logical designs"; Lion patrols camp across the border, near Lion lands only).

The old barricades were laid before the maps got their border (gen_maps.mark_exits runs before pad()), so they stood about
14 m inside the real edge. This takes them out of map.json and writes
- one guard each (memo "barricade", shown while the road is closed: RokuganField.barricadeCheck still reloads the map when
  the flag turns), soldiers of the camp as well, every one with lines of their own (ROADS below);
- resource/native_environment/road_blocks.json: the models along the edge, the cells they close, the fires. The plugin
  RokuganRoadBlocks.sk puts them up. Models: tools/build_road_block_models.py.
The ground comes from _road_ground.json (the walkable height of every cell, read in the game; --survey writes the script
that prints it). Run after a rebuild of map.json or of a map's exits:

python -X utf8 -E tools/road_blocks.py [--check]"""
from collections import defaultdict, deque
import json
from pathlib import Path
import random
import re
import sys

R = Path(__file__).resolve().parents[1]
PROJECT = R / "_tools/rpgcobo-tool/project"
MAP = PROJECT / "data/map.json"
OUT = PROJECT / "resource/native_environment/road_blocks.json"
GROUND = R / "tools/_road_ground.json"
AB = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
DEEP = 6                                                                     # cells (half metres) the barricade takes at the edge
SPIKES = {"spikeslion", "camp"}

CRAB, GUARD, CRANE, LION, LSPEAR, LSERG, SHIBA, SCORP, UNI, MOTO, DRAG, DYARI, DSEN, IMP, MANTIS, ARCHER, SERG, VET, PORTER, MONK, BEGGAR, BOAT, \
    GOAT, FARM, RONIN = ("EP392", "EP347", "EP551", "EP555", "EP574", "EP1148", "EP378", "EP623", "EP668", "EP1100", "EP673", "EP1112", "EP686",
                         "EP612", "EP597", "EP387", "EP346", "EP334", "EP495", "EP1107", "EP1123", "EP1136", "EP1149", "EP698", "EP473")
# (map, flag): kind, then (model, speaker, line) - the one who minds the road first, a camp's soldiers after
ROADS = {
    ("M101", "G054"): ("kaiu", (GUARD, "Kaiu gatekeeper", "Hida road's shut until the Wall says otherwise. Finish what the Wall needs from you, then I'll shift these timbers. They're heavy. I checked.")),
    ("M151", "G286"): ("kaiu", (CRAB, "Hida gatekeeper", "Nobody leaves the castle town till that wedding's over and done. My orders say \"nobody\". They underlined it. Twice.")),
    ("M200", "G301"): ("curtain_crane", (CRANE, "Academy gate guard", "No student takes the west road before graduation. The last one who tried is still sweeping the dojo. He's forty.")),
    ("M200", "G321"): ("crates", (PORTER, "Doji porter", "All of this is Lady Sanae's luggage for the coast. It leaves when her business in the forest is finished. Please don't lean on the tea sets.")),
    ("M202", "G303"): ("carts", (FARM, "Village watchman", "Mountains' Cloak Forest? With the lanterns out? See what the shouting in the street is about first. The ghosts will keep.")),
    ("M204", "G312"): ("logs", (RONIN, "Forest lookout", "We dropped these trees ourselves. Nobody goes east while two Crane are tied up in our clearing. Do something about them. They won't stop shouting.")),
    ("M205", "G313"): ("logs", (FARM, "Village lookout", "Lord Goroso's castle is down that road, and he doesn't know we live here. Sit with Imuro before you go anywhere. There's tea.")),
    ("M210", "G347"): ("curtain_crane", (CRANE, "Daidoji road guard", "The land-bridge stays closed until the lantern dinner is over. Guests who wander off get talked about. Guests who don't get talked about too.")),
    ("M214", "G357"): ("spikescrane", (CRANE, "Crane picket", "Past these stakes is the ridge, and past the ridge is the Crab. Lord Uji wants every captain heard before anyone climbs it.")),
    ("M228", "G1647"): ("curtain_crane", (CRANE, "Dueling ground steward", "The gates open at dawn on duel day. Not a breath before. Get a good night's sleep. The painters never miss a yawn.")),
    ("M241", "G486"): ("camp", (LSERG, "Winter road sergeant", "Lord Hiruto keeps the winter road closed while there's a raid to answer for. We've pitched tents. The Lion don't pitch tents for short waits."),
                       (LION, "Shivering ashigaru", "Third winter on this road. The first year they gave us a drum. The second year, a bigger drum. Nobody has asked for a stove."),
                       (LSPEAR, "Matsu picket", "If a Matsu tells you he isn't cold, he's cold. Don't mention it to him. I'm not cold."),
                       (LION, "Camp cook", "Millet. Yesterday was millet too. Tomorrow I'm trying something new with the millet.")),
    ("M252", "G604"): ("fence", (SHIBA, "Shiba road warden", "Zumiki is that way, and the Council wants nobody on the road until the matter at Hiruto's castle is settled. I'd bring a scarf when it is.")),
    ("M255", "G519"): ("camp", (LSERG, "West road sergeant", "The west road is for messengers with a seal and armies with a reason. You have neither. Ask in the castle. They're always short of messengers."),
                       (LION, "Tent-mender", "A tent is like a battle line. One loose peg and everyone gets wet."),
                       (LSPEAR, "Drum corporal", "One beat means wake. Two means march. Three means someone sat on the drum. It's usually three."),
                       (LION, "Homesick spearman", "My mother thinks I'm guarding the Emperor. I haven't written to say it's a road.")),
    ("M255", "G537"): ("camp", (LSERG, "Sorrow's Path sergeant", "Sorrow's Path. The name was a compliment once. No one marches until the west road's business is answered for. The men don't mind. Ask them."),
                       (LION, "Whetstone ashigaru", "I've sharpened this spear every morning for a month. It's mostly handle now."),
                       (LSPEAR, "Proud Matsu", "I volunteered for the front rank. They told me this is the front rank. There's a tree in front of it."),
                       (LION, "Banner bearer", "Eleven generations of us have carried this banner. It's never once been the dry end of the line.")),
    ("M267", "G522"): ("burnt", (LION, "Bridge ashigaru", "First the bridge burned, then someone burned the road to match. The inspector by the stream looks at every traveler. Go and be looked at.")),
    ("M268", "G525"): ("snow", (LION, "Pass keeper", "The pass is ice from top to bottom. Nobody climbs in sleet. Sit, thaw your hands, and take a proper look at whatever it is you're carrying.")),
    ("M275", "G561"): ("spikeslion", (LSPEAR, "River picket", "No one goes near the ford in the dark. There are archers on both banks, and only one lot is ours. Go back to camp and wait for dawn.")),
    ("M276", "G573"): ("camp", (LSERG, "Ford sergeant", "Everything the army owns is parked on this road, in the order it was dropped. Until the ford is settled, the only way is forward."),
                       (LION, "Baggage guard", "Four hundred saddles, nine cook-pots, one general's bath. If anyone asks, there is no bath."),
                       (LION, "Letter writer", "Half the camp can't write, so I do it for a copper. They all say the same thing. I change the weather."),
                       (LSPEAR, "Bandaged Matsu", "It's a scratch. It goes most of the way round, but it's a scratch.")),
    ("M276", "G573", "e"): ("camp", (LSPEAR, "Forward picket", "The courtier's tent is past our line. They'll send for you when there's something to sign. They always send. They never walk over."),
                            (LION, "Arrow counter", "I count the arrows that come over. Then I sharpen them and we send them back. It's practically a market."),
                            (LION, "Sleepy lookout", "I wasn't asleep. I was watching the inside of my eyelids for Unicorn."),
                            (LSERG, "Pot sergeant", "A Unicorn horse ate our turnips. That's not war. That's personal.")),
    ("M282", "G613"): ("snow", (SHIBA, "Snow warden", "The pass is buried to the eaves. We dig, it snows, we dig. Asako Keiki wants a word with you before the caravan leaves. Take your time. We'll be digging.")),
    ("M285", "G622"): ("snowrocks", (GUARD, "Treaty City watchman", "The Traitor's Ascent. The stair came down in the frost. Ask around who still climbs it at midnight, and come and tell me I'm not seeing things.")),
    ("M285", "G630"): ("snow", (SHIBA, "South road guard", "Kyuden Isawa, by the south road, once there's peace over Hoju's memorial. Not before. The Council would like one argument at a time.")),
    ("M288", "G651"): ("rope", (SHIBA, "Fever road warden", "Beyond this rope, nobody comes back without a healer's word. The Isawa decide who goes. Look up, traveler. Does noon seem dark to you?")),
    ("M288", "G673"): ("barrels", (SHIBA, "Salt quartermaster", "Purifying salt for the coast temples, every barrel. It leaves when the fever's broken, and so do you. The salt complains less.")),
    ("M291", "G664"): ("boats", (BOAT, "Fever ferryman", "I've beached the boats. I'm not landing anyone near the Isawa Mori till a shugenja has drawn that sickness on a map and told me where it stops.")),
    ("M297", "G683"): ("boats", (MONK, "Temple fisherman", "There's a storm coming in, so the boats are up and the cliff path's shut. Go in to the monks. They've a book that took a hundred years. You've time.")),
    ("M304", "G713"): ("crates", (MANTIS, "Silk factor", "Raw silk, two hundred bolts, blocking my own hill path. The temple school borrowed all my porters for a recital. Go and listen. Someone has to.")),
    ("M304", "G723"): ("barrels", (BOAT, "Beach boatman", "Lane to the beach is stacked till someone finds out who's hiding in the boathouse. Pays his rent in paintings, that one. Of me. I look sad.")),
    ("M310", "G716"): ("rocks", (GOAT, "Ruin goat-herd", "The stair's fallen in, and my goats won't look at it. There's a rhyme the children sing about the steps. My goats don't like the fourth one either.")),
    ("M315", "G741"): ("rocks", (MANTIS, "Quake warden", "The quake dropped half the hill on the cove road. See if anyone needs digging out of the house first. We'll dig out the road after.")),
    ("M322", "G766"): ("curtain_imperial", (IMP, "Orchard guard", "The Son of Heaven is walking in his orchard. Nobody passes to the palace while he's admiring things. Try to be admirable.")),
    ("M323", "G775"): ("carts", (IMP, "South gate captain", "I closed the road to Izumida. If it's news you're after, try the palace.")),
    ("M347", "G861"): ("barrels", (SCORP, "West gate Bayushi", "The road north is closed while Kudo is unsettled. The barrels are empty. Or they aren't. You're a Scorpion guest, so you'll never be sure.")),
    ("M355", "G854"): ("logs", (RONIN, "Crossing lookout", "Don't go west. Something's waiting at the crossing with the governor's face on, and it's not wearing it very well.")),
    ("M357", "G856"): ("logs", (PORTER, "Lost eel-catcher", "I felled these to keep it in there. The trees were bleeding when I cut them. If the beasts are running from it, you might ask what \"it\" is.")),
    ("M361", "G881"): ("spikes", (SCORP, "Plain road picket", "The city's in sight and closed to you. A Lion scout came through the grass bleeding this morning and nobody's found where he fell. Find him.")),
    ("M369", "G926"): ("carts", (UNI, "Welcome Road guard", "Yotomo road's closed while there's a man following travelers about. If you've anyone with you who's gone quiet, I'd ask why.")),
    ("M374", "G927"): ("rope", (UNI, "Bell hill warden", "That's a miner sitting under the bell frame. He's got a little bell and he won't say who paid him. I'm not walking past it. Are you?")),
    ("M375", "G929"): ("barrels", (UNI, "Teahouse watchman", "These are for the most beautiful house in the village. The lady there wants to see you before you take the mountain road. Nobody says no to her tea.")),
    ("M379", "G945"): ("curtain_dragon", (DRAG, "Mountain town guard", "Pilgrim troupes need a guide past here. There's a man with glass over his eyes at the shrine, arguing with the donation board. Try him.")),
    ("M380", "G946"): ("rocks", (DSEN, "Mountain road sentry", "Rockfall, and it's getting dark. Stop at the inn. There's a courier in there with a fever, talking to people who aren't in the room.")),
    ("M382", "G948"): ("rocks", (DYARI, "Togashi road sergeant", "We clear stones by day and camp by night. Sit at the fire a while. A person should know what they mean to do before they reach the Furnace.")),
    ("M396", "G979"): ("crates", (UNI, "Dovecote guard", "Pigeon-cotes, crated for safety. There are men in the cave up there. Old Sabu knows how many. He's paid in rice not to, so bring rice.")),
    ("M399", "G1000"): ("logs", (UNI, "Woods-edge Iuchi", "Lord Daiyu went into those woods, and I'm to stop anyone following. Unless it's his daughter who's asking. She's in the tower. She isn't opening the door.")),
    ("M399", "G1002"): ("carts", (MOTO, "Valley road rider", "The Dragon are camped at the valley mouth, deciding not to help. They won't hear you without Lord Daiyu. He's in the woods. With the animals.")),
    ("M404", "G1004"): ("spikes", (DYARI, "Mirumoto picket", "The jade mine is Iuchi trouble, and three thousand of us are packing to go home. Change the generals' minds and I'll move the stakes myself.")),
    ("M405", "G1007"): ("rocks", (UNI, "Mine-mouth Iuchi", "The gallery's blocked from this side. We did it. The dead are standing in rows in front of the gate, and they've started looking at us.")),
    ("M406", "G1008"): ("rocks", (UNI, "Lamp Iuchi", "The deep gallery is past the jade carts, and so are the ones who used to push them. Deal with them, and I'll clear the way. From over here.")),
    ("M417", "G1043"): ("crates", (GUARD, "River gate doorman", "River gate's closed. Some fellow with a scarred lip paid me to close it, then went to wait in the alley. For you, I think. Sorry.")),
    ("M418", "G1045"): ("carts", (FARM, "Night-soil carter", "Canal road's full of my carts. You don't want to climb over those. Go and say hello to Auntie Fumi. She's been asking who's hungry.")),
    ("M419", "G1047"): ("barrels", (PORTER, "Canal porter", "Nobody's hauled a barrel past here since the crow-men took the log bridge. They fence on it all day. Quite well, honestly.")),
    ("M420", "G1048"): ("carts", (FARM, "Paddy farmer", "Little monsters in the pines yonder, so I've piled my harvest across the path. They like shiny things. I haven't any. That's farming.")),
    ("M422", "G1066"): ("snow", (GUARD, "Toll-road guard", "River road's drifted shut, and the toll-men are hunting some monk. If you see a rice barge with no lantern on it, I didn't. Good night.")),
    ("M426", "G1072"): ("rocks", (BEGGAR, "Hungry pilgrim", "The roof came down behind the sand. I read the wall and I walked across like a man. Snakes, it says. Think about how snakes go.")),
    ("M430", "G1098"): ("snow", (GOAT, "Trailhead goat-herd", "That's the White Snow. We only open the trail for a party with a guide and five kinds of rope. There's five noble children waiting at the trailhead. Close enough.")),
    ("M431", "G1099"): ("snow", (GOAT, "Slope guide", "Fresh drift, right across the ledges. Rest by the cedars. There's a grave under there with an arrow in it, and I'd like someone braver to look.")),
    ("M432", "G1100"): ("snowrocks", (GOAT, "Ledge guide", "The cloud bridge is beyond this fall. Have a look at that burnt gate while I dig. Fire doesn't burn in the shape of a star.")),
    ("M435", "G1109"): ("rope", (BEGGAR, "Snowbound monk", "Someone tied this rope a hundred years ago so the dead wouldn't be bothered. Settle what you believe about this place before you touch it.")),
    ("M437", "G1132"): ("rope", (MONK, "Mountain gate monk", "Every pilgrim stops here and says why they've come. It needn't be a good reason. Last week a man came for the dumplings.")),
    ("M438", "G1134"): ("fence", (SHIBA, "Pilgrim warden", "The lower quarter is closed while the shrine is choosing. There's a girl in grey in a doorway asking every ronin's name. Is it yours she wants?")),
    ("M441", "G1147"): ("barrels", (RONIN, "Rooftop smuggler", "My barrels, my roof. There's a dozen shadows in the alley below, and I'm not opening the stair till they've stopped being there.")),
    ("M585", "G1767"): ("curtain_scorpion", (SCORP, "Household guard", "The household way. Guests come in through the Labyrinth. Most of them come out again.")),
    # the connecting roads: open while their traveler leads, or once that traveler's story is done
    ("M470", "G1300"): ("kaiu", (CRAB, "Crab border guard", "Hiruma Natsuko's country begins here. Come with her at your head, or wait until her road is walked to its end. The Wall doesn't take walk-ins.")),
    ("M470", "G1301"): ("barrels", (GUARD, "Yasuki toll clerk", "Yasuki Yashiki is on Kakita Rensei's road. Let him lead, or come back when his story's done. I'd take a bribe, but it's all in the barrels.")),
    ("M471", "G1302"): ("crates", (SCORP, "Kudo customs guard", "Kudo is on Shosuro Mitsue's road. Put her in front, or wait until her road is finished. Everything in these crates is legal. Please don't ask again.")),
    ("M471", "G1303"): ("carts", (FARM, "Floating Flowers carter", "The Village of Floating Flowers is Sayo's road. If she leads, we'll roll the carts aside. If she's done with her road, we'll roll them off for good.")),
    ("M472", "G1304"): ("camp", (LSERG, "Shiro Akodo sergeant", "Shiro Akodo's border. Akodo Shizue leads you in, or you wait until her road is walked. The camp's comfortable. That's how you know we'll stay."),
                        (LION, "Patrol ashigaru", "We patrol to that rock and back. Then the other lot patrol to that rock and back. It's a very safe rock."),
                        (LSPEAR, "Card-playing Matsu", "I'm not gambling. It's a study of courage. I'm eleven courages down."),
                        (LION, "New recruit", "They told me to look fierce at travelers. Was that fierce? Be honest.")),
    ("M472", "G1303"): ("camp", (LSERG, "Hill patrol sergeant", "The Wounded Lion is past our tents, and that's Sayo's road. She walks in front, or you come back when she's walked it all. A ronin. I know. I read the order twice."),
                        (LSPEAR, "Hill picket", "You can see four provinces from here. I've been told to be suspicious of three of them."),
                        (LION, "Boot-drying ashigaru", "Don't stand downwind. That's not a threat. It's my boots."),
                        (LION, "Fire-watcher", "The sergeant snores in march time. We've started waking up in formation.")),
    ("M473", "G1303"): ("camp", (LSERG, "Snow patrol sergeant", "This is the road to the Wounded Lion, Sayo's road. She leads, or it stays shut until her road is done. Come and stand by the fire either way."),
                        (LION, "Frostbitten ashigaru", "I can't feel my feet. The healer says that's the good stage."),
                        (LSPEAR, "Snow-shoveling Matsu", "The Matsu do not retreat. The Matsu are, however, prepared to shovel."),
                        (LION, "Kettle guard", "I guard the kettle. It sounds like a joke until you've been up here in a wind.")),
    ("M473", "G1305"): ("snow", (SHIBA, "Zumiki gate warden", "Zumiki is on Isawa Haruki's road. If he leads, he may talk the snow out of the way. If not, wait until his road is walked.")),
    ("M474", "G1303"): ("boats", (BOAT, "Cakon dock hand", "The Cakon docks are Sayo's road. She's the one who can lead you in. Otherwise wait till she's finished it. Mind the boats, the paint's wet.")),
    ("M474", "G1301"): ("curtain_crane", (CRANE, "Doji border guard", "Kyuden Doji receives Kakita Rensei, and whoever walks behind him. Without him, it receives you when his road is done. We're sorry. Beautifully sorry.")),
    ("M475", "G1306"): ("fence", (SHIBA, "Kamatori border guard", "Shiro no Kamatori lies on Isawa Haruki's road. Let him lead you, or return when it's walked. He'll be counting on his fingers. Give him a moment.")),
    ("M475", "G1302"): ("rocks", (DSEN, "Dragon scree guard", "Beyond the stones is the Dragon mountain town, and that's Shosuro Mitsue's road. She leads, or you wait until she's done. We asked the mountain. It agrees.")),
    ("M476", "G1307"): ("rope", (UNI, "Buried Leaves warden", "The Town of Buried Leaves is on Ide Tamotsu's road. Come behind him, or come when he's finished it. He owes me for a horse. Tell him it's fine.")),
    ("M476", "G1302"): ("curtain_dragon", (DRAG, "Dragon border guard", "The mountain town is this way, on Shosuro Mitsue's road. If she's leading you, I haven't recognised her. If she isn't, wait until her road is walked.")),
    ("M477", "G1301"): ("carts", (FARM, "Pleasant Eaves carter", "Pleasant Eaves is Kakita Rensei's road. He'd ask very politely and go red, and I'd move the carts. Or come back when he's walked it all.")),
    ("M477", "G1302"): ("barrels", (SCORP, "Beiden road Bayushi", "Kyuden Bayushi, by Shosuro Mitsue's road. With her in front, you were never here. Without her, wait until her road is done. You were still never here.")),
}


CUT = []


def flag_of(e):
    r = e.get("reqs0") or []
    return r[0].get("lvar") if r else None


def moves(e):
    return e.get("role") == "portal" or (e.get("role") == "custom" and "cmd_mapmove" in json.dumps(e.get("page") or ""))


#   Kyuden Bayushi's keep approach (2026-12-23): the household way north opened into a strip behind the keep, sealed by hedges
#   and hidden by the building: from the North garden one arrived there and could not leave, from the court nobody could
#   reach it. Its door stands at the end of the lane west of the keep now, in a garden gate: (side, base, first, last cell)
MOVED = {("M585", "G1767"): ("b", 17, 47, 52)}
# tunnels at the map's edge: the barricade fills the mouth (side, cells in from the edge, first and last cell across)
MOUTH = {("M310", "G716"): ("e", 5, 18, 22), ("M315", "G741"): ("e", 6, 27, 32),
         ("M396", "G979"): ("e", 9, 21, 27), ("M404", "G1004"): ("e", 9, 25, 31),
         ("M382", "G948"): ("e", 11, 25, 30), ("M426", "G1072"): ("e", 5, 18, 23),
         ("M405", "G1007"): ("b", 9, 84, 88), ("M406", "G1008"): ("b", 9, 84, 88)}
# where the first guard stands along the edge, when the usual spot is out of sight
STAND = {}


def household(m):
    ev = m["M585"]["event"]
    assert ev["#95#"]["dest"] == {"mapid": "M588", "evid": 1} and ev["#4#"]["mdlid"] == "CE000"
    ev["#95#"]["pos"] = [50, 4, 61, 0]
    ev["#95#"]["mdl"]["r"][3] = 1.4
    ev["#4#"]["pos"] = [50, 4, 52, 2]
    # two old "not yet" lines that turned the player round on the road itself: the barricade and its guard do that now
    for mid, k, start in (("M200", "#15#", "The coast road south to Garden"), ("M399", "#6#", "The road south, toward the valley mouth")):
        old = m[mid]["event"].get(k)
        if old and start in json.dumps(old):
            del m[mid]["event"][k]


def edge_of(e, w, d):
    x, z = e["pos"][0], e["pos"][2]
    s = min((x, "w"), (w - 1 - x, "e"), (z, "f"), (d - 1 - z, "b"))
    return s[1] if s[0] <= 9 else None


class Ground:
    def __init__(self, rows, seeds):
        self.g, self.d, self.w = rows, len(rows), len(rows[0])
        self.reach = set()
        q = deque()
        for x, z in seeds:
            if self.lvl(x, z) is not None:
                self.reach.add((x, z))
                q.append((x, z))
        while q:                                                             # everywhere the player can walk or hop
            x, z = q.popleft()
            h = self.lvl(x, z)
            for a, b in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                n = self.lvl(a, b)
                if n is not None and (a, b) not in self.reach and n - h <= 2:
                    self.reach.add((a, b))
                    q.append((a, b))

    def lvl(self, x, z):
        if not (0 <= x < self.w and 0 <= z < self.d) or self.g[z][x] in "-~":
            return None
        return AB.index(self.g[z][x])


YAW = {"b": 0., "e": 1.5708, "f": 3.14159, "w": -1.5708}
FACE = {"w": 1, "e": 3, "f": 0, "b": 2}                                      # (into the map; 0 +z, 1 +x, 2 -z, 3 -x)


def guard_pages(key, name, line):
    def page(text, reqs=None):
        return {"ani": {"id": "stand"},
                "cmdblock": [{"cmd": "cmd_showmsg", "key": "message_talk", "name": name, "text": text, "uiclose": 2}],
                "memo": "", "moveaction": "stop", "movespd": 4, "pararun": False, "reqs": reqs,
                "standani": None, "trigger": 2}

    pages = [page(line)]
    # Only give the address when Gendo knows it and the shuttered house is open.
    if key == ("M323", "G775") and name == "South gate captain":
        pages.append(page("I've closed the road to Izumida. Seppun Ushimo's at home, in the house with the shutters closed. Go gently.",
                          [{"lvar": "G772", "op": "==", "rvar": True}]))
    return pages


def build(mid, m, rows, index, world):
    """road rows, guards {key: event} for one map"""
    ev = m["event"]
    w, _, d = m["size"]
    exits = [(k, e, edge_of(e, w, d)) for k, e in ev.items() if e.get("memo") != "barricade" and "pos" in e and moves(e)]
    moved = {f: v for (q, f), v in {**MOVED, **MOUTH}.items() if q == mid}
    exits = [(k, e, next((v[0] for f, v in moved.items() if f == flag_of(e)), s)) for k, e, s in exits]
    exits = [x for x in exits if x[2] and ((x[1].get("mdl") or {}).get("r"))]
    people = [(e["pos"][0], e["pos"][2]) for e in ev.values() if e.get("memo") != "barricade" and "pos" in e
              and str(e.get("mdlid") or "").startswith("EP")]
    row = index.get(mid) or {}
    things = [(p[1], p[3]) for p in row.get("placements") or [] if not re.search("grass|flower|bracken|leaf|moss|petal|seedling", p[0])]
    out, guards = [], []
    for key, spec in ROADS.items():
        if key[0] != mid:
            continue
        mine = [x for x in exits if ('"%s"' % key[1]) in json.dumps([x[1].get("reqs0"), [p.get("reqs") for p in x[1].get("page") or []]])
                and x[2] and (len(key) < 3 and not (mid == "M276" and x[2] == "e") or len(key) == 3 and x[2] == key[2])]
        assert mine, (key, "no exit at the edge", [(k, e["pos"], s) for k, e, s in exits])
        mine.sort(key=lambda x: -max(x[1]["mdl"]["r"][3], x[1]["mdl"]["r"][5]))
        _, e, side = mine[0]
        ax = 2 if side in "we" else 0                                        # the coordinate that runs along the edge
        n = d if ax == 2 else w

        def cell(s, k):
            """along the edge, k cells in from it"""
            return {"w": (k, s), "e": (w - 1 - k, s), "f": (s, k), "b": (s, d - 1 - k)}[side]

        def span(x):
            r = x["mdl"]["r"][5 if ax == 2 else 3] * 2
            return x["pos"][ax] - r, x["pos"][ax] + r
        others = [span(o) for _, o, s in exits if s == side and o is not e and abs(o["pos"][ax] - e["pos"][ax]) > 3]
        away = lambda s, q: max(q[0] - s, s - q[1], 0) + .001 * abs(s - (q[0] + q[1]) / 2)
        here = span(e)
        # where the player can be: from the ground before this exit (a wall's top that nobody can climb is left alone)
        front = [cell(s, k) for s in range(int(max(0, here[0])), int(min(n, here[1] + 1))) for k in range(2, 14)]
        if key[1] in moved:
            front = [cell(s, moved[key[1]][1] + 8) for s in range(moved[key[1]][2], moved[key[1]][3])]
        g = Ground(rows, [])
        tops = defaultdict(list)
        for c in front:
            if g.lvl(*c) is not None:
                tops[g.lvl(*c)].append(c)
        body = [c for c in map(tuple, ([int(x), int(z)] for x, z in people)) if g.lvl(*c) is not None]
        # (from a hedge's top one can drop anywhere: take the lowest ground that still reaches nearly everyone)
        ways = [Ground(rows, [min(tops[h], key=lambda q: abs(q[ax // 2] - e["pos"][ax]))]) for h in sorted(tops)]
        met = [sum(b in q.reach for b in body) + len(q.reach) / 1e6 for q in ways]
        g, road = next((q, h) for q, h, v in zip(ways, sorted(tops), met) if v >= .8 * max(met))
        # caves end short of the map's border: the barricade goes where the ground ends
        base = 0
        while base < 12 and not any(cell(s, base + 2) in g.reach for s in range(int(max(0, here[0])), int(min(n, here[1] + 1)))):
            base += 1
        open_ = [s for s in range(n) if any(cell(s, base + k) in g.reach and abs(g.lvl(*cell(s, base + k)) - road) <= 4 for k in range(1, DEEP + 1))
                 and all(away(s, here) <= away(s, o) for o in others)]
        if key[1] in moved:
            _, base, a, b = moved[key[1]]
            open_ = list(range(a, b + 1))
        runs = []
        for s in open_:
            if runs and s - runs[-1][1] <= 2:
                runs[-1][1] = s
            else:
                runs.append([s, s])
        runs = [r for r in runs if r[1] - r[0] >= 1]
        assert runs, (key, "nothing to close")
        wet = []                                                             # water between two stretches: a fence stands in it
        for (_, b), (a, _) in zip(runs, runs[1:]):
            gap = range(b + 1, a)
            if sum(rows[cell(s, base + 2)[1]][cell(s, base + 2)[0]] == "~" for s in gap) >= .7 * len(gap):
                wet.append((b + 1, a - 1))
        # where the road meets the border: the spot one arrives at from the other side (exits span the whole edge)
        there = [ev.get("#%s#" % q["dest"].get("evid")) for q in world.get((e.get("dest") or {}).get("mapid"), {}).get("event", {}).values()
                 if isinstance(q.get("dest"), dict) and q["dest"].get("mapid") == mid]
        there = [q["pos"][ax] for q in there if q and {"w": q["pos"][0], "e": w - 1 - q["pos"][0], "f": q["pos"][2], "b": d - 1 - q["pos"][2]}[side] < 45]
        mid_s = there[0] if there else min(e["pos"][ax], 20) if side in "we" else e["pos"][ax]
        if key[1] in moved:
            mid_s = (a + b) // 2
        mid_s = STAND.get(key[:2], mid_s)
        mid_s = min(max(mid_s, runs[0][0]), runs[-1][1])
        kind = spec[0]
        rnd = random.Random("%s%s" % key[:2] + side)
        models, cells, fires = [], [], []
        for a, b in runs:
            length = (b - a + 1) / 2
            k = max(1, round(length / 3.))
            size = length / k / 3.
            last = None
            for i in range(k):
                c = (a + (b - a + 1) * (i + .5) / k)
                lv = sorted(h for s in range(int(c) - 2, int(c) + 3) for q in range(1, 5) for h in [g.lvl(*cell(min(max(s, a), b), base + q))] if h is not None)
                y = (lv[len(lv) // 2] + 1) / 2 if lv else (g.lvl(*cell(int(c), base + DEEP)) or 3) / 2 + .5
                fam = "spikeslion" if kind == "camp" else kind
                near = abs(c - mid_s) <= (b - a + 1) / k / 2 + .01
                pool = [v for v in ("ab" if fam.startswith("curtain") else "abc") if v != last]
                last = "b" if near and last != "b" else rnd.choice(pool)
                across = base / 2 + 1.5 + rnd.uniform(-.1, .1)
                px, pz = place(side, c / 2, across, w, d)
                models.append(["rb_%s_%s" % (fam, last), px, round(y, 2), pz, round(min(max(size, .62), 1.18), 3), round(YAW[side] + rnd.uniform(-.04, .04), 3)])
            x0, z0 = cell(a, 0)
            x1, z1 = cell(b, base + DEEP - 1)
            cells.append([min(x0, x1), min(z0, z1), abs(x1 - x0) + 1, abs(z1 - z0) + 1])
        for a, b in wet:
            k = max(1, round((b - a + 1) / 6))
            bank = min(g.lvl(*cell(s, base + q)) for s in (a - 1, a - 2, b + 1, b + 2) for q in range(1, 5) if g.lvl(*cell(s, base + q)) is not None)
            for i in range(k):
                px, pz = place(side, (a + (b - a + 1) * (i + .5) / k) / 2, base / 2 + 1.5, w, d)
                models.append(["rb_boats_c" if kind == "boats" else "rb_fence_a", px, round((bank + 1) / 2 - .35, 2), pz,
                               round(min(max((b - a + 1) / 2 / k / 3., .62), 1.18), 3), round(YAW[side], 3)])
        taken = [(x, z) for x, z in people] + [(p["pos"][0], p["pos"][2]) for p in ev.values() if p.get("memo") != "barricade" and "pos" in p and not p.get("mdl")]
        solid = []

        def free(s, k, r):
            """is a circle of r metres clear, level and walkable around this cell?"""
            x, z = cell(s, k)
            h = g.lvl(x, z)
            if h is None or (x, z) not in g.reach:
                return None
            q = int(r * 2 + .99)
            for i in range(-q, q + 1):
                for j in range(-q, q + 1):
                    if i * i + j * j <= (r * 2) ** 2 and g.lvl(x + i, z + j) != h:
                        return None
            if any((x / 2 - tx) ** 2 + (z / 2 - tz) ** 2 < (r + .5) ** 2 for tx, tz in things):
                return None
            if any(abs(x - tx) < r * 2 + 1.5 and abs(z - tz) < r * 2 + 1.5 for tx, tz in taken):
                return None
            if any(((x - sx) ** 2 + (z - sz) ** 2) ** .5 < (r + sr) * 2 for sx, sz, sr in solid):
                return None
            return h

        def put(name, s, k, r, turn=0., size=1., block=None):
            h = free(s, k, r)
            if h is None:
                return False
            x, z = cell(s, k)
            models.append(["rb_" + name, x / 2 + .25, (h + 1) / 2, z / 2 + .25, size, round(YAW[side] + turn, 3)])
            solid.append((x, z, r))
            q = r if block is None else block
            i = max(1, int(q * 2))
            cells.append([x - i + (i > 1), z - i + (i > 1), 2 * i - 1, 2 * i - 1])
            if name == "camp_fire":
                fires.append([x / 2 + .25, (h + 1) / 2 + .16, z / 2 + .25, .5])
            return True

        spots = []
        if kind == "camp":                                                   # tents in a loose row behind the stakes, the life of the camp in front
            lo, hi = runs[0][0] + 5, runs[-1][1] - 5
            s, i = lo, 0
            while s <= hi:
                if abs(s - mid_s) > 5:
                    big = i % 3 == 1
                    if put("camp_tent_b" if big else "camp_tent_a", s, base + 12 + rnd.randint(0, 2), 2.1 if big else 1.75, rnd.uniform(-.22, .22), block=1.5 if big else 1.2):
                        i += 1
                        s += 9
                s += 1
            order = ["camp_banner", "camp_fire", "camp_drum", "camp_rack", "camp_stores", "camp_fire", "camp_dummy", "camp_banner", "camp_rack", "camp_log",
                     "camp_stores", "camp_fire", "camp_banner"]
            rad = {"camp_banner": .5, "camp_fire": .8, "camp_drum": .8, "camp_rack": .95, "camp_stores": 1.2, "camp_dummy": .6, "camp_log": .9}
            slots = [(s, k) for k in (base + 9, base + 17, base + 20, base + 14) for s in range(lo - 3, hi + 4, 3)]
            slots.sort(key=lambda q: (abs(q[0] - mid_s) // 9, rnd.random()))
            for s, k in slots:
                if not order:
                    break
                if abs(s - mid_s) < 4 and k < base + 14:
                    continue
                if put(order[0], s, k, rad[order[0]], rnd.uniform(-.4, .4), block=max(.5, rad[order[0]] - .3)):
                    if order[0] == "camp_fire":
                        spots.append((s, k))
                    order.pop(0)
        # the people: the one who minds the road before the notice, the others about the camp
        used = []
        closed = {(x + i, z + j) for x, z, a, b in cells for i in range(a) for j in range(b)}
        if key[:2] in MOVED:                                                 # (always there: the way through the hedge)
            gx, gz = place(side, (moved[key[1]][2] + moved[key[1]][3] + 1) / 4, (base - .3) / 2, w, d)
            out.append({"flag": "", "side": side, "deep": 0, "models": [["rb_garden_gate", gx, (road + 1) / 2, gz, 1.0, YAW[side]]], "cells": [], "fires": []})
        for i, (ep, name, line) in enumerate(spec[1:]):
            want = [(int(mid_s), base + DEEP + 2)] if i == 0 else \
                [(spots[(i - 1) % len(spots)][0] + (3 if i % 2 else -3), spots[(i - 1) % len(spots)][1] + 1)] if spots else [(int(mid_s) + 8 * (i if i % 2 else -i), base + 16)]
            pick = None
            for q in range(0, 26):
                for s in range(want[0][0] - q, want[0][0] + q + 1):
                    for k in range(max(base + DEEP + 1, want[0][1] - q), want[0][1] + q + 1):
                        if max(abs(s - want[0][0]), abs(k - want[0][1])) != q:
                            continue
                        x, z = cell(s, k)
                        near = [(x + a, z + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
                        if all(c in g.reach and c not in closed and g.lvl(*c) == g.lvl(x, z) for c in near) \
                                and all(abs(x - tx) + abs(z - tz) > 4 for tx, tz in taken + used) \
                                and all((x / 2 - tx) ** 2 + (z / 2 - tz) ** 2 > 1.1 for tx, tz in things):
                            pick = (s, k, x, z)
                            break
                    if pick:
                        break
                if pick:
                    break
            assert pick, (key, name, "nowhere to stand")
            x, z = pick[2:]
            if key == ("M405", "G1007"):
                # The jade seam takes nearby Checks before the guard. Place
                # him at the west jamb, half a metre ahead of the rocks.
                # His 0.4 m radius lies inside the four cells around the joint.
                x, z = 85, 40
                footprint = {(x + dx, z + dz) for dx in (-1, 0) for dz in (-1, 0)}
                if not footprint <= g.reach - closed or any(g.lvl(*c) != g.lvl(x, z) for c in footprint):
                    raise ValueError("Mine-mouth Iuchi needs a clear gallery floor")
            used.append((x, z))
            face = FACE[side] if i == 0 else rnd.choice([FACE[side], (FACE[side] + 1) % 4, (FACE[side] + 3) % 4])
            guards.append({"col": 0, "flags": 1, "mdlid": ep, "memo": "barricade", "name": None, "page": guard_pages(key, name, line),
                "pos": [x, g.lvl(x, z) + 1, z, face], "reqs0": [{"lvar": key[1], "op": "==", "rvar": False}], "role": "custom", "spawndist": 1})
        # Keep the seeded camp intact but pitch the ridge clear of the
        # swordsmith's doorway. Move the solid footprint with the tent.
        if key == ("M255", "G537"):
            tent = next(t for t in models if t[:4] == ["rb_camp_tent_b", 40.25, 2., 7.25])
            footprint = cells[cells.index([78, 12, 5, 5])]
            solid.remove((80, 14, 2.1))
            if free(78, 13, 2.1) is None:
                raise ValueError("Shiro Akodo swordsmith tent site obstructed")
            tent[1], tent[3] = 39.25, 6.75
            footprint[:2] = [76, 11]
            closed = {(x + i, z + j) for x, z, w0, h0 in cells for i in range(w0) for j in range(h0)}
            assert not closed.intersection(used)
        # nobody and nothing else on the map may be shut away by it
        keep = [(o["pos"][0], o["pos"][2], k) for k, o in ev.items() if o.get("memo") != "barricade" and "pos" in o and o is not e
                and not (o.get("role") == "villager" and o["pos"][0] == 28 and o["pos"][2] == 6)   # (28, 6: hidden stand-ins)
                and not any(q.get("lvar") == key[1] and q.get("rvar") is True for q in o.get("reqs0") or [])]         # (there only once it is open)
        start = cell(int(mid_s), base + DEEP + 3)
        if start in closed or start not in g.reach:
            start = used[0]
        now = Ground([("".join("-" if (x, z) in closed else c for x, c in enumerate(row_))) for z, row_ in enumerate(rows)], [start])
        for x, z, k in keep:
            near = {(int(x) + i, int(z) + j) for i in range(-3, 4) for j in range(-3, 4)}
            if near & g.reach and not near & now.reach:
                CUT.append((mid, key[1], k, ev[k].get("mdlid"), ev[k].get("role"), (x, z)))
        out.append({"flag": key[1], "side": side, "deep": base + DEEP, "models": models, "cells": cells, "fires": fires})
    return out, guards


def place(side, s, k, w, d):
    x, z = {"w": (k, s), "e": (w / 2 - k, s), "f": (s, k), "b": (s, d / 2 - k)}[side]
    return round(x, 3), round(z, 3)


def main():
    raw = MAP.read_bytes()
    m = json.loads(raw)
    ground = json.loads(GROUND.read_text())
    index = json.loads((OUT.parent / "index.json").read_text(encoding="utf-8"))
    closed = {(k, flag_of(e)) for k, v in m.items() if isinstance(v, dict) for e in (v.get("event") or {}).values() if e.get("memo") == "barricade"}
    lost = closed - {q[:2] for q in ROADS}
    assert not lost, ("closed roads without a row in ROADS", lost)
    lines = [l for v in ROADS.values() for _, _, l in v[1:]]
    names = [n for v in ROADS.values() for _, n, _ in v[1:]]
    assert len(set(lines)) == len(lines) and len(set(names)) == len(names), "two guards share a line or a name"
    household(m)
    rows = {}
    for mid in sorted({q[0] for q in ROADS}):
        v = m[mid]
        got, guards = build(mid, v, ground[mid], index, {k: q for k, q in m.items() if isinstance(q, dict)})
        rows[mid] = got
        ev = v["event"]
        for k in [k for k, e in ev.items() if e.get("memo") == "barricade"]:
            del ev[k]
        ids = {int(re.sub(r"\D", "", k)) for k in ev}
        n = max(i for i in ids if i < 1000000) + 1
        # Preserve the old road event between the seamstress (#115) and
        # the optional crystal chest (#117) in saves from before the chest.
        if mid == "M357" and ev.get("#117#", {}).get("itemid") == "W162":
            n = 116
        for g in guards:
            if n in ids:
                raise ValueError(f"Road event already in use on {mid} #{n}#")
            g["name"] = "*custom-%d" % n
            ev["#%d#" % n] = g
            n += 1
    for c in CUT:
        print("CUT OFF", *c)
    b = json.dumps(m, indent=2, ensure_ascii=False).encode("utf-8")
    t = json.dumps(rows, separators=(",", ":"), sort_keys=True).encode()
    same = b == raw and OUT.exists() and OUT.read_bytes() == t
    print("%d closed roads on %d maps, %d people, %d models%s" % (sum(bool(r["flag"]) for v in rows.values() for r in v), len(rows), len(lines),
          sum(len(r["models"]) for v in rows.values() for r in v), "; up to date" if same else ""))
    if "--check" in sys.argv:
        sys.exit(0 if same else 1)
    MAP.write_bytes(b)
    OUT.write_bytes(t)


if __name__ == "__main__":
    main()
