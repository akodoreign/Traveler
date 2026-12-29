"""The words and places of tools/people_quests.py. Positions are built block coordinates [x, y, z, facing]."""
ROADS = [
    dict(pid="P100", start="G054", end="G200", where="around Hoshi-no-Ichi",
         last="Three doors on the coast will always be open for Hiruma Natsuko. Up on the Wall, the gatekeeper has heard about it. "
              "Back to the Wall: the Hida road is open.",
         gate=dict(map="M101", to="M140", flag="G054", guard="Kaiu gatekeeper",
                   says="Hida road? Two days of bandits, and you'd be the second course. No offence. There's folk down by "
                        "Hoshi-no-Ichi who could use a Hiruma. Help three of them, get some meat on that spear arm, and I'll shift "
                        "these timbers."),
         quests=[
             dict(who="Gonbei", giver=("M103", "#5#"), after="Forty hens, all home. They've started walking in twos. I don't ask.",
                  title="Forty Hens",
                  pre="Gonbei sits on an empty hen coop with a feather in his hair. He has stopped shouting. That is somehow worse.",
                  offer="Goblins. They marched all forty of my hens up to the old quarry. In a line, Hiruma-sama. Like prisoners of war. Would you bring them home? They answer to \"dinner\". Please don't call them that.",
                  remind="The old quarry, up the north trail. Listen for the clucking.",
                  ask="Gonbei, by his empty hen coops in Hoshi-no-Ichi.",
                  go="The old quarry, up the north trail: Gonbei's forty hens.",
                  back="Back to Gonbei in Hoshi-no-Ichi, with the hens.",
                  hunt=("M104", (66, 4, 14, 2)), fight=("M102", 6),
                  find="The goblins are trying to put a saddle on a hen. Thirty-nine more look on, unimpressed.",
                  found="The hens fall in behind Natsuko, two by two. Nobody on the Wall is ever going to believe this.",
                  thanks="Thirty-eight, thirty-nine... forty! And that one's laid an egg. That's breakfast, Hiruma-sama. By tomorrow we'll have enough for the whole street."),
             dict(who="Fishwife", giver=("M103", "#6#"), after="Salt herring! Two zeni. Oh, it's you! How was the fish?",
                  title="Salt for the Winter", bonus=("I102", "Salt Herring", 2),
                  pre="The fishwife's barrels stand in a row, scrubbed and empty. She keeps looking up the east road.",
                  offer="My sister's bringing salt down the Yasuki road. I can't put up the winter catch without it. She should've been here three days ago. Will you look for her?",
                  remind="East, on the Yasuki road. Look for a cart piled high with salt. You'll hear my sister before you see her.",
                  ask="The fishwife in Hoshi-no-Ichi has empty barrels.",
                  go="The Yasuki coast road, east of town: the salt cart.",
                  back="Back to the fishwife in Hoshi-no-Ichi.",
                  hunt=("M470", (48, 4, 26, 2)), fight=("M201", 7),
                  find="A salt cart lies on its side across the road, and two bandits are arguing about who has to carry it. The "
                       "fishwife's sister sits on the last barrel and hits whoever comes near.",
                  found="The sister rights the cart by herself. \"Tell her I'm not late,\" she says. \"I'm thorough.\"",
                  thanks="Thorough! (she laughs until she has to sit down) That's her. That's really her. The whole street eats this "
                         "winter. Here. And take a herring. No - two. You smiled."),
             dict(who="Tk'ria", giver=("M130", (67, 3, 37, 2)), mdl="EP354", bust="npc_nezumi_warrior",
                  idle="Sniff-sniff. Crab-with-knives is friend-smell. Come in, come in.", after="Small one asks every day: when does Crab-with-knives fight the next beetle?",
                  title="The Smallest Nezumi",
                  pre="A nezumi mother counts her pups by the light of one stolen lantern. She gets to six, stops, and counts again.",
                  offer="Crab-with-knives! Small one is gone-gone. Went down-deep to see if the big beetles are ticklish. Big beetles "
                        "are not ticklish. Please-please?",
                  remind="Down-deep, where old Crab armour sleeps. Small one squeaks when happy. He is always happy.",
                  ask="The nezumi in the Egg Caves have lost somebody small.",
                  go="Deep in the Egg Caves, past the painted eggs: the smallest nezumi.",
                  back="Back up to Tk'ria in the Egg Caves' nests.",
                  hunt=("M132", (59, 3, 37, 2)), fight=("M132", 5),
                  find="An armoured beetle the size of a handcart, with a viper for company. And on the beetle's back, a very small "
                       "nezumi is having the best day of his life.",
                  found="He runs up Natsuko's arm and into her hood. \"Again!\" he says. \"Again-again!\"",
                  thanks="(she counts his ears, twice) Whole! He is whole. Nezumi remember, Crab-with-knives. Tonight we put you in "
                         "the story, the one about tomorrow."),
         ]),
]


def _r(pid, start, end, where, last, *quests):
    ROADS.append(dict(pid=pid, start=start, end=end, where=where, last=last, quests=list(quests)))


def _q(who, giver, title, pre, offer, remind, ask, go, back, hunt, fight, find, found, thanks, **more):
    return dict(more, who=who, giver=giver, title=title, pre=pre, offer=offer, remind=remind, ask=ask, go=go, back=back, hunt=hunt,
                fight=fight, find=find, found=found, thanks=thanks)


# ---- Kakita Rensei, on the way home from Goroso's castle
_r("P101", "G321", "G346", "in the valley hamlet",
   "The hamlet bows as one, badly, and means it. South of the academy, the coast road leads on to Garden Under Shadow City.",
   _q("Widow Hana", ("M202", (64, 4, 30, 2)), "The Last Lantern",
      "An old woman stands by the road with an unlit lantern, looking at the trees as if they owe her money.",
      "My husband lit the forest lantern every night for thirty years. I have the oil. I have the flint. What I don't have is a way "
      "past the wolves. Would you walk ahead of me, Kakita-sama?",
      "The forest, just up the trail. I'll be right behind you. Well. A little way behind you.",
      "An old woman in the valley hamlet has a lantern to light.", "Mountains' Cloak Forest: the old lantern post.",
      "Back to Widow Hana in the hamlet.", ("M203", (90, 4, 24, 2)), ("M203", 6),
      "Yellow eyes around the lantern post. The wolves have decided that the dark belongs to them.",
      "Rensei steps aside. The old woman fills the lantern, strikes the flint, and the forest has an edge again.",
      "Thirty years and one night. (she pats Rensei's sleeve) He'd have liked how you stood. He'd have said nothing about it, of course.",
      eaves=dict(slot="#156#", pat=True, idle="Mind the ruts. They were here first.",
                 offer="My husband lit the forest lantern every night for thirty years. I have the oil. I have the flint. "
                       "What I don't have is a way past the wolves. Would you walk ahead of me?",
                 found="You step aside. The old woman fills the lantern, strikes the flint, and the forest has an edge again."),
      mdl="EP332", bust="npc_old_woman", idle="Mind the ruts, Kakita-sama. They were here first.",
      after="It's still burning. I go up every night now. The wolves say good evening."),
   _q("Porter Goro", ("M202", (72, 4, 28, 2)), "One Hundred Umbrellas",
      "A porter sits on an empty carrying frame, soaked through. It hasn't rained for a week.",
      "One hundred paper umbrellas for Lady Doji's garden party! Bandits took the lot on the west road and pushed me in the ditch. "
      "What do bandits want with a hundred umbrellas?",
      "The west road, toward the academy. Look for bandits who are very dry.",
      "A porter in the valley hamlet has lost his load.", "The road west, toward the academy: a hundred umbrellas.",
      "Back to Porter Goro in the hamlet.", ("M201", (86, 4, 24, 2)), ("M203", 7),
      "The bandits have opened them. All of them. They were having, it seems, a lovely time.",
      "Ninety-nine umbrellas, folded. The last bandit asks, very quietly, whether he may keep the blue one. Rensei lets him.",
      "Ninety-nine! Lady Doji can stand under the same one as somebody else for once. It might even do her good.",
      eaves=dict(slot="#157#", idle="Light load today. Lightest I ever had.",
                 found="Ninety-nine umbrellas, folded. The last bandit asks, very quietly, whether he may keep the blue one. "
                       "You let him."),
      mdl="EP495", idle="Light load today, Kakita-sama. Lightest I ever had.",
      after="They want two hundred next year. I'm going by boat."),
   _q("Farmer Isao", ("M202", (84, 4, 28, 2)), "The Boar with a Grudge",
      "A farmer is mending the same fence for the third time today. He doesn't even look angry any more.",
      "There's a boar in the clearing. It broke my fence, ate my radishes, and then it came back and broke the fence again. On "
      "purpose. It looked at me, Kakita-sama.",
      "The clearing, deep in the forest. You'll know it. It has a grudge.",
      "A farmer in the valley hamlet is losing a war.", "The clearing in Mountains' Cloak Forest: the boar.",
      "Back to Farmer Isao in the hamlet.", ("M204", (84, 4, 30, 2)), ("M204", 8),
      "The boar stands in the middle of the clearing, a fence post still around its neck like a collar of office.",
      "It goes down slowly, and with dignity. Rensei bows. It seems only right.",
      "So that's done. (he puts down his hammer) You know, I think I'll miss him. Here - radishes. He left four.",
      eaves=dict(slot="#158#",
                 offer="There's a boar in the clearing. It broke my fence, ate my radishes, and then it came back and "
                       "broke the fence again. On purpose. It looked me right in the eye.",
                 found="It goes down slowly, and with dignity. You bow. It seems only right."),
      mdl="EP698", idle="Fence is holding. Fence is holding...",
      after="The fence is standing. It's very quiet, a fence that's standing.")),

# ---- Akodo Shizue, after Lord Hiruto's hall
_r("P103", "G486", "G489", "around Hiruto's castle town",
   "Three households in Hiruto's town light a stick of incense for a Lion that night. West lies the winter road, and Shiro Akodo.",
   _q("Paper seller", ("M241", (58, 4, 32, 2)), "The Stolen Histories",
      "A paper seller is ironing wet pages with a warm stone, one at a time. There is a very large pile still to go.",
      "Three carts of old village records, honoured scholar! Births, floods, who owes whom a duck. Deserters are burning them on the "
      "shrine road to keep warm. Three hundred years of ducks!",
      "East, on the shrine road. Follow the smell of burning history.",
      "The paper seller in Hiruto's castle town is short three carts.", "The shrine road, east of town: the stolen records.",
      "Back to the paper seller in the castle town.", ("M250", (54, 4, 20, 2)), ("M250", 8),
      "Two deserters warm their hands over a small fire. One is reading aloud from a tax roll, and doing the voices.",
      "Shizue saves all but one page. That one she reads twice, and copies from memory before the ash is cold.",
      "The duck page! You saved the duck page! There's a family that has been waiting for that since the Emperor's grandfather. "
      "Oh, there will be trouble. Thank you!",
      mdl="EP1121", bust="npc_yogo_scribe", idle="Paper, ink, and discretion. The discretion costs extra.",
      after="The duck case goes to court in the spring. Both families have hired poets."),
   _q("Little Kenta", ("M241", (76, 4, 28, 2)), "The Sword in the Tree",
      "A small boy in a paper helmet is standing guard beside nothing at all.",
      "I'm guarding the place where my father's sword was. Wolves chased me on the shrine road and I climbed a tree and I left it "
      "there. It's only wood. But it was HIS wood.",
      "It's in the big tree! I didn't cry. The tree was wet already.",
      "A boy in Hiruto's castle town is guarding nothing.", "The shrine road again: a wooden sword in a tree.",
      "Back to little Kenta in the castle town.", ("M250", (120, 4, 20, 2)), ("M250", 9),
      "The wolves have been sitting under that tree since morning. They are patient animals. So is Shizue.",
      "A wooden sword, small, much mended. On the grip somebody has carved: FOR KENTA, WHEN HE IS TALLER.",
      "(he holds it in both hands and forgets every word he knew) ...When I'm taller, I'm going to be in your army. And I'll read "
      "books too. Both.", mdl="EP333", idle="Halt! Oh. Pass, friend.",
      after="Look! I can lift it with one hand now! ...Nearly."),
   _q("Shrine keeper", ("M241", (94, 4, 28, 2)), "The Lights on the Road",
      "A shrine keeper is packing for a journey, unpacking again, and apologising to his broom.",
      "Dead soldiers walk on the shrine road at dusk, Akodo-sama. Little lights. They keep asking the pilgrims for orders, and no "
      "pilgrim knows any. A Lion would know what to say to them.",
      "Where the shrine road bends toward Phoenix country. They only want an order.",
      "The shrine keeper in Hiruto's castle town has asked for a Lion.", "The far end of the shrine road: the soldiers' lights.",
      "Back to the shrine keeper in the castle town.", ("M251", (68, 4, 26, 2)), ("M250", 11),
      "The lights form a line when they see her mon. Then something behind them, older and hungrier, blows half of them out.",
      "Shizue faces the last small lights and says it as her uncle would have: \"Company. Dismissed. Well done.\" They go out one by "
      "one, from left to right.",
      "In order? From the left? (he sits down on his luggage) Then I suppose I'm staying. Somebody ought to sweep up after them.",
      mdl="EP1107", idle="The road is long, and the broom is short.",
      after="Quiet as a swept floor, Akodo-sama. I'd almost forgotten what that sounds like.")),

# ---- Isawa Haruki, before the Silent Court
_r("P104", "G604", "G610", "around Shiro no Kamatori",
   "Three people in Kamatori sleep better tonight. The road east leads on to Zumiki.",
   _q("Tea grower", ("M252", (52, 4, 8, 2)), "Wolves in the Tea",
      "A tea grower holds a single leaf up to the light, sighs, and puts it down with the others.",
      "Wolves are sleeping in my tea rows, Isawa-sama. In them! It will taste of wolf for years. Can the spirits do something? "
      "Something quiet? The plants are nervous.",
      "West, along the shrine road. Please don't frighten the tea.",
      "A tea grower in Shiro no Kamatori has nervous plants.", "The shrine road, west of Kamatori: the tea rows.",
      "Back to the tea grower in Kamatori.", ("M251", (118, 4, 26, 2)), ("M251", 8),
      "Two grey wolves lie curled in the tea rows. They open one eye each. Neither of them is pleased.",
      "Haruki asks the earth to forget the smell. The earth, after some thought, agrees.",
      "(he sniffs a leaf, then another) Tea! Only tea! And a little... pine? No, leave it. I'll call it Isawa's Quiet, and "
      "charge double.", mdl="EP698", idle="Slow leaves make good tea. So do slow people.",
      after="Isawa's Quiet sold out by noon! People say it makes them listen better."),
   _q("Granny Ume", ("M252", (66, 4, 8, 2)), "Medicine for a Whole Street",
      "Granny Ume is dividing one spoonful of powder into eleven very small, very equal heaps.",
      "Eleven fevers on this street, and my medicine is with some lout on the shrine road who thinks it's sugar. He's in for a "
      "surprise. So are we, if I don't get it back.",
      "West, on the shrine road. If he's green, he has already tried it.",
      "Granny Ume in Shiro no Kamatori is counting very small heaps.", "The shrine road, west of Kamatori: the stolen medicine.",
      "Back to Granny Ume in Kamatori.", ("M251", (84, 4, 26, 2)), ("M251", 13),
      "The bandit is being sick behind a rock. He thinks this is a trick, and so does his wolf. They come at Haruki sideways.",
      "The medicine jar is nearly full. Haruki leaves a pinch of it by the sick man. He'll need it in an hour.",
      "You left him some? (she looks at Haruki for a long moment) Hm. You'll make a poor soldier. Sit. Eat. You're the twelfth "
      "patient.", mdl="EP390", bust="npc_village_grandmother", idle="Cough for me. No? Then move along, dear.",
      after="Eleven fevers gone, and one bandit who sends flowers. Sit. Eat."),
   _q("Lamp maker", ("M252", (46, 4, 8, 2)), "The Light That Wouldn't Go Home",
      "Every lamp in the lamp maker's stall is burning. It's noon, and none of them has any oil.",
      "They light themselves, Isawa-sama. All day, all night. They're frightened of something on the shrine road, and they come to "
      "me because I'm bright. That's what they said. I'm bright!",
      "West, on the shrine road. Something is chasing the little lights.",
      "The lamp maker in Shiro no Kamatori has too much light.", "The shrine road, half way west: what frightens the lights.",
      "Back to the lamp maker in Kamatori.", ("M251", (50, 4, 26, 2)), ("M279", 2),
      "Two great cold flames drift over the road, eating the small ones. They turn to Haruki. He is the brightest thing for miles.",
      "The cold fires go out like a held breath. All along the road, small lights come out of the grass and find their way home.",
      "They're gone! The lamps are dark! (he looks at them a little sadly) ...I did like the company. One of them left you this.",
      mdl="EP1119", idle="Mind the lamps. They mind you.",
      after="One little light still comes by in the evening. I leave a lamp empty for it.")),

# ---- Kitsuki Gendo, before the Tortoise ferry
_r("P102", "G727", "G740", "on the Isle of Silk",
   "On the Isle of Silk three people now say \"our magistrate\". The Tortoise ferry waits at the pier.",
   _q("Net-mender", ("M304", "#10#"), "Who Cut the Nets?",
      "Every net on the pier has the same clean cut. The net-mender has laid them out in a row, as if for a trial.",
      "One cut, one blade, every net, every night. The harbour says it's ghosts. Ghosts don't sharpen their knives, magistrate. "
      "Dock toughs do, up on the silk hill path.",
      "The silk hill path, east of town. Look at their knives. You'll know.",
      "The net-mender on the Isle of Silk has a case.", "The silk hill path, east of town: whoever cuts the nets.",
      "Back to the net-mender by the pier.", ("M309", (60, 4, 24, 2)), ("M309", 5),
      "Two dock toughs, two knives. One has a thread of green net still caught at the hilt. \"What thread?\" he asks.",
      "They sell net repairs, it turns out. Business had been slow. Gendo writes that down, underlines it, and sighs.",
      "They cut them to MEND them? (he laughs, and keeps on laughing) That's the stupidest crime on this island, and I've been here "
      "for all of them.",
      first="G728", after="Whole nets, every morning. I've had to find something else to complain about."),
   _q("Fishwife", ("M304", "#12#"), "The Eel Money",
      "The fishwife is adding up a column of figures on her stall. She has reached a number she doesn't care for.",
      "Two monks bought my eels, and one never came back for his change. It's four zeni. I don't steal, magistrate. He went up to "
      "the ruins. Would you take it to him?",
      "Up the hill, at the broken stair. Four zeni. Count them in front of him.",
      "The fishwife on the Isle of Silk owes somebody four zeni.", "Kyuden Gusai's broken stair: the monk and his change.",
      "Back to the fishwife on the waterfront.", ("M310", (70, 3, 22, 2)), ("M310", 5),
      "There is no monk on the stair. There's a ronin in a monk's robe, and he would like to keep it that way.",
      "The robe has a list sewn into it: names, ferries, prices. Gendo counts four zeni into the man's hand anyway. It was his change.",
      "He got it? All four? Good. (she closes the ledger) Now I can sleep. What do you mean, a smuggler? He still paid for his eels.",
      after="My ledger's straight again, magistrate. You've no idea how few can say that on this island."),
   _q("Ferryman", ("M304", "#17#"), "A Fare to Tortoise Island",
      "The ferryman has a rope in his hands and is doing nothing with it.",
      "I'll take you to Tortoise Island, magistrate. I will. But my boy went up to the terrace of stones to see the sea from above, "
      "and there are swords up there. I won't leave the pier without him.",
      "The terrace of stones, above the broken stair. He's nine. He has my hat on.",
      "The ferryman on the Isle of Silk won't leave the pier.", "Kyuden Gusai, the terrace of stones: a boy in a big hat.",
      "Back to the ferryman at the pier.", ("M311", (66, 3, 24, 2)), ("M311", 5),
      "Two ronin are using the terrace as a lookout. Behind them, on the highest stone, sits a very large hat.",
      "\"I saw everything,\" says the hat. He did. He gives a perfect description of both men, their boat, and what they had for lunch.",
      "(he straightens the hat, and leaves his hand there) He says he wants to be a magistrate now. I had a boat for him and "
      "everything. ...Thank you.",
      gone=True)),

# ---- Shosuro Mitsue, home from Kudo
_r("P105", "G861", "G879", "around Kyuden Bayushi's castle town",
   "Three people in the castle town owe a favour to a maid whose name they never quite caught. The west gate leads to the plains road.",
   _q("Beggar", ("M347", "#11#"), "Everybody's Blind Eye",
      "The beggar's bowl is empty, and so, for once, is his corner. He is looking at the grove.",
      "I see everything in this town, maid. That's my trade. Last night I saw bandits take a girl's dowry into Traitor's Grove, and "
      "nobody asked me. Nobody ever asks the blind man.",
      "East, in the grove. Seven silver combs. I counted them by the sound.",
      "The beggar in Kyuden Bayushi's castle town has seen something.", "Traitor's Grove: seven silver combs.",
      "Back to the beggar in the castle town.", ("M348", (84, 4, 24, 2)), ("M348", 8),
      "A bandit is trying the combs on, and his crow is giving him its opinion. The trees of Traitor's Grove are known to laugh at people, and just now they have a reason.",
      "Seven combs, wrapped in a sleeve. Mitsue leaves an eighth of her own among them. It never suited her.",
      "Eight? (he smiles at a place just beside her) I must be losing my hearing. It'll be on her pillow by morning. You were never "
      "here, and neither was I.",
      first="G870", after="I haven't seen you, and it's always good not to see you."),
   _q("Mask-maker", ("M347", "#9#"), "The Face Without a Buyer",
      "The mask-maker works with his back to one particular shelf. There is a cloth over it.",
      "I made a mask for a dead woman's husband. It was her face. He wept, he paid, and vipers killed his bearer on the River of Gold "
      "road. It's lying out there, looking at the sky. I can feel it.",
      "The River of Gold road, beyond the grove. Bring her home face down, please.",
      "The mask-maker in the castle town won't look at his shelf.", "The River of Gold road, beyond the grove: the mask.",
      "Back to the mask-maker in the castle town.", ("M350", (84, 2, 24, 2)), ("M350", 8),
      "The mask lies in the grass with a viper coiled on each side of it, like combs in dark hair.",
      "It's the kindest face Mitsue has ever carried. She carries it face down, and doesn't try it on. It takes some doing.",
      "You didn't look? You did. Everybody does. (he takes it in both hands) Then you know why I couldn't. He'll come for it tonight.",
      keep=True),
   _q("Reed cutter", ("M347", (84, 4, 19, 2)), "Lights in the West Marsh",
      "A reed cutter sits sharpening a sickle that is already very sharp.",
      "Goblins in the west marsh. They've put my reed boats on their heads and they're playing daimyo. My brothers are hiding in the "
      "water with straws in their mouths. Since yesterday, miss!",
      "The west marsh, past Kudo. Look for straws.",
      "A reed cutter in the castle town is out of brothers.", "The west marsh, past Kudo: two brothers under water.",
      "Back to the reed cutter in the castle town.", ("M356", (72, 4, 24, 2)), ("M356", 5),
      "The goblin daimyo receives Mitsue in state, in a boat, on dry land. Its court bows. She bows deeper, and closer, and then she "
      "is quite close enough.",
      "Two straws rise from the water, and two wrinkled men under them. \"Is it over?\" asks one. \"Is it still Tuesday?\" asks the other.",
      "They came home as wrinkled as plums! (she hugs Mitsue before Mitsue can become anybody else) Reeds for your roof, miss. "
      "Wherever your roof is.", mdl="EP1126", idle="Reeds, reeds. Everybody needs a roof.",
      after="They still sleep with the straws in. Just in case, they say.")),

# ---- Sayo, following the trail out of Cakon
_r("P107", "G1055", "G1064", "around Cakon",
   "The trail is a day older now, but Cakon knows Sayo's name, and not one of them will tell it to a stranger. Out across the paddies, "
   "the smoke is still rising.",
   _q("Beggar-monk", ("M417", "#7#"), "The Bowl That Came Back",
      "The beggar-monk is sitting on his own bowl, so as not to look into it.",
      "The crows by the canal took the alms bread. All of it. That was for the village outside the walls. Nobody else brings them any, "
      "you see. Nobody else says they're there.",
      "The canal bridge, beyond the village. The fat crows are the guilty ones.",
      "The beggar-monk in Cakon's alley is sitting on his bowl.", "The canal bridge, beyond the eta village: the bread thieves.",
      "Back to the beggar-monk in Cakon's alley.", ("M419", (60, 4, 24, 2)), ("M419", 4),
      "Two crows the size of dogs sit on the bridge rail, too full to fly, and too proud to admit it.",
      "Half the bread is still good. Sayo eats nothing on the way back. She thinks about it. But she doesn't.",
      "Half a loaf, and you carried it past your own mouth. (he breaks it, and gives her the bigger piece) That one's yours. It was "
      "yours when you didn't eat it.",
      keep=True),
   _q("Akari", ("M418", "#8#"), "What the Canal Took",
      "Akari is up, dressed, and wearing one shoe.",
      "A dock ruffian pushed my brother's cart into the canal. For fun! It has our tools in it. We can't work without them, and "
      "nobody will sell us new ones. I'd go myself, but, well. (she looks at her foot)",
      "The canal bridge. He's still there. He's still laughing.",
      "Akari, in the village outside the walls, is short one cart.", "The canal bridge: the cart in the water.",
      "Back to Akari in the village outside the walls.", ("M419", (96, 4, 24, 2)), ("M419", 6),
      "The ruffian is throwing pebbles at the sunken cart. \"One of THEIRS,\" he explains, as if that explained it.",
      "He pulls the cart out himself, afterwards. Every last tool. Sayo sits on the rail and points when he misses one.",
      "He carried it back? HIM? (she laughs until she has to hold on to the door) Oh, Mother is never going to believe that. Come in. "
      "Nobody ever comes in. Come in!",
      first="G1046", after="Come in, come in! Mother has told the whole street, and now the street wants to see you laugh."),
   _q("Herb seller", ("M416", "#14#"), "The Paddy Goblin",
      "The herb seller has drawn a map in spilled ginseng. A dried mushroom marks the danger.",
      "I sell fever root to the farmers, and the farmers feed this whole city. Now a goblin sits in the paddies and throws mud at "
      "them. No farmers, no rice. It's a very small mushroom, ronin, but it's in the wrong place.",
      "The paddy edge, past the bridge. Mind the mud. It has a good arm.",
      "The herb seller in Cakon's market is worried about a mushroom.", "The paddy edge, past the canal bridge: the goblin.",
      "Back to the herb seller in Cakon's market.", ("M420", (70, 4, 26, 2)), ("M420", 7),
      "It has a heap of mud balls, neatly stacked, and a paper hat. The first ball takes Sayo's own hat clean off.",
      "Farmers rise out of the green, one after another, forty of them, all brown to the eyebrows. They go straight back to work.",
      "(he picks up the mushroom, blows on it, and eats it) There. Safe roads. Now, about that cough you say you don't have. This one's "
      "on the house.",
      first="G1058", after="Forty farmers, and every one of them buys soap now. You're good for business, ronin.")),
