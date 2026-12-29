"""What the people of a lively town are called and say (tools/town_life.py). Text only: no voices, no story, no places a
traveler has not heard of. One or two short sentences each, as commoners speak to a samurai or to nobody in particular."""

NAMES = {
    "m": "Taro Jiro Kenta Goro Saburo Matsuo Kichi Heita Isamu Juzo Rokuro Shinpei Tokichi Yasuke Sakichi Denji Gensuke Hanzo Kanta Mosuke Naoji Senta Tetsuo Umekichi Bunta Eiji Fukumatsu Ginji".split(),
    "f": "Oharu Osen Kiku Tama Ume Yone Sato Fuku Hana Ine Kane Matsu Nami Oriku Suzu Toki Umeko Yuki Ayame Chie Fumi Haru Ito Kuma Mitsuko Nao Rin Shige".split(),
    "k": "Kota Mame Chibi Sora Tetsu Nana Koma Suke Pon Yui Riku Momo".split(),
}

# trade -> (by day, after dark or at rest)
LINES = {
    "sweeper": ([
        "Every morning the leaves come back. Every morning, so do I.",
        "Mind the step, honored one. I've only just swept it.",
        "My mother said a clean doorway lets good fortune find its way in.",
        "Dust has no clan and bows to nobody.",
        "If you see the wind, tell it I'm nearly finished.",
    ], ["The broom's asleep. I ought to be.", "Sweep before dark, or you sweep the luck out with it."]),
    "water": ([
        "Two pails, forty trips. I count them so I won't think about my shoulders.",
        "The first water of the day is the sweetest. The well keeps it for early risers.",
        "Don't make me laugh, please. I spill when I laugh.",
        "Half the town washes in what I carry. The other half drinks it. I never mix them up.",
    ], ["The well is quiet at night. I don't like to look into it then."]),
    "porter": ([
        "Heavy? This is the light one.",
        "A load is only as heavy as the road is long.",
        "I carried a chest for a lord once. He bowed to the chest.",
        "Please, go ahead. If I stop now I'll never start again.",
        "Bamboo hats, lamp oil, somebody's grandmother's loom. Everything in this street came in on a back.",
    ], ["My back says goodnight.", "One cup, and I can't feel my shoulders. Two, and I can't find them."]),
    "seller": ([
        "Look, please, look! Picked before the dew was off.",
        "For you, honored one, the good ones from the bottom of the basket.",
        "No, no, that price was for yesterday. Today it is the same, but fresher.",
        "The bruised ones are sweeter. I always say so, and I'm nearly always right.",
        "A copper for the small ones, two for the big ones, and a bow for nothing.",
        "My neighbor sells cheaper. My neighbor's also go bad by noon.",
    ], ["All sold but the crooked ones. I'll eat those myself."]),
    "fishseller": ([
        "Still blinking, these! Well, that one was.",
        "Look at the eye, never at the scales. That's how you buy a fish, and how you buy a horse.",
        "If it smells of fish, it's old. If it smells of water, it's mine.",
        "The cats know who sells the best. Ask them.",
    ], ["I wash and wash, and the cats still follow me home."]),
    "clothseller": ([
        "Feel it, please. That's three winters of my sister's evenings.",
        "Indigo keeps the snakes away. So the farmers say, and they buy it.",
        "A modest pattern outside, a bold one in the lining. That's how a merchant's wife dresses.",
        "This red? Not for me to wear, but nobody forbids me to sell it.",
    ], ["Colors lie by lamplight. Come back in the morning."]),
    "bunseller": ([
        "Steamed buns! Hot buns! Two hands, please, they bite.",
        "Bean paste inside. If you find a bean whole, you get a second one free.",
        "People buy with their noses. I just lift the lid.",
    ], ["Hot buns! The last steam of the day!", "Night watchmen, gamblers and poets. Those are my customers now."]),
    "cook": ([
        "Millet, radish and patience. The patience goes in first.",
        "Whoever says the pot is watching you has never been hungry.",
        "Don't lean over it, please. The steam isn't washed out of silk so easily.",
        "Rice for guests, millet for us, and the burnt bit at the bottom for the cook. That's the best bit.",
    ], ["The coals keep until morning if you cover them well."]),
    "laundress": ([
        "River for the mud, sun for the smell, songs for the time.",
        "I know everybody in this street by their stains. I say nothing.",
        "The sky can make up its mind. I have eleven robes on the line.",
        "White is the hardest. Those who can afford it never wash it themselves.",
    ], ["Never leave washing out at night. Something may try it on."]),
    "smith": ([
        "Nails, hoes, hinges. Swords are for greater smiths than me. But try hanging a door with a sword.",
        "Listen to the iron. When it sounds glad, you stop.",
        "Hot! Please, a step back, honored one.",
        "Three hits for the work, one on the anvil for the rhythm.",
    ], ["My ears are still hammering. Say that again?"]),
    "pounder": ([
        "Pound, turn, pound, turn. My wife turns. We've been married a long time, and she has all her fingers.",
        "There's a rabbit in the moon who does this all night. I only do it by day.",
        "Good mochi should stretch as long as a tax collector's face.",
    ], ["Rice cakes for tomorrow. Smell that!"]),
    "farmer": ([
        "It bends the back, but it fills the bowl.",
        "The rice hears footsteps, they say. So I walk past it every day.",
        "Rain by the end of the week. My knee has said so.",
        "A frog in the furrow is good luck. For me. I can't speak for the frog.",
        "Samurai count in koku. We count in weeds.",
    ], ["Up before the sun, down before the moon. I'm late.", "The field sleeps, so I may."]),
    "fisher": ([
        "Shh. They're listening.",
        "The big one lives under that shadow. We've known each other for nine years.",
        "A net is quicker. But a net doesn't let you think.",
        "Today the water's thinking of something else.",
    ], ["Three for the pot and one for the shrine. A good day."]),
    "granny": ([
        "Sit, sit. Oh, you're armed. Stand, then.",
        "When I was a girl, this street was mud and my knees were good. Now it's the other way round.",
        "You've a kind face. Eat more.",
        "I've buried two husbands and one cat. I miss the cat.",
        "The children are too thin, the samurai too serious, and the tea too weak.",
    ], ["At my age one doesn't sleep. One listens."]),
    "child": ([
        "You can't catch me! ...You're not supposed to try.",
        "Is that sword real? Is it heavy? Does it have a name?",
        "I'm a general. He's the bandits. All of them.",
        "My top beat Tetsu's top. It went round a hundred times. Maybe ten.",
        "Grandmother says if you whistle at night a snake comes. I tried. It was just the cat.",
    ], ["I'm not tired. I'm NOT."]),
    "monk": ([
        "The Little Teacher walked. So I walk. It's good for the thoughts, and for the feet less so.",
        "A bowl is empty twice: before the meal, and after. Both times it's useful.",
        "May the Seven Fortunes look your way, traveler, and may you notice.",
        "You were in a hurry. Now you've stopped. That's already half a prayer.",
    ], ["The evening prayer is for those who won't sleep. Shall I say one for you?"]),
    "guard": ([
        "All quiet, samurai-sama. It's meant to look boring.",
        "Keep your weapon in its place and we'll keep ours.",
        "Up the street, down the street. I know every stone. That one's loose.",
        "My relief comes at the hour of the Rooster. My feet have known it since noon.",
    ], ["Walk carefully, samurai-sama. The lanterns don't reach everywhere.",
        "All quiet. I say it louder at night, so it stays that way.",
        "Only cats and poets at this hour. The cats give less trouble."]),
    "lamp": ([
        "I sleep while you work, and light you home when you've finished.",
        "Oil is dear. I trim the wicks short and the evenings long.",
    ], ["Mind your fires! Mind your fires!",
        "Forty lanterns, and each of them sulks in the wind.",
        "Paper houses, honored one. One spark, and tomorrow there's no street."]),
    "pilgrim": ([
        "Thirty-one shrines. My sandals count too: nine pairs.",
        "I set out to ask the Fortunes for something. Somewhere on the road I forgot what it was.",
        "A stick, a hat, a bowl. The rest I'd only have to carry.",
    ], ["I sleep where the lamp still burns. People are kinder than their doors look."]),
    "weaver": ([
        "Over, under, over. Two sleeves by the end of the week.",
        "I bought thread. Only thread. And perhaps a very small bun.",
        "He asked six, I said three, and we both went home pleased at four.",
    ], ["One lamp, two eyes and a hem. Goodnight, honored one."]),
}

# said now and then in place of the trade's own words, in towns of that region
REGION = {
    "crab": ["Kaiu stone, that wall. My grandfather carried some of it. He never stopped mentioning it.", "Salt over the threshold every evening. Everyone here does it. You should too."],
    "crane": ["Even our puddles are well arranged, they say. We work at it.", "The tea merchant writes poems on his wrappers. The tea's better."],
    "dragon": ["The mountain decides the weather, the road and the price of radishes.", "Ask a monk the way and you'll get an answer. Not the way, though."],
    "lion": ["We sweep the street before a parade. There's always a parade.", "My grandfather carried rice for the army. Three campaigns, and never spilled a bag."],
    "mantis": ["The sea gives, the sea takes, and the sea never pays its debts.", "You sway when you stand. You came by ship, then."],
    "phoenix": ["We ask the kami before we cut a tree. So far they've said yes most of the time.", "Quiet, please, near the shrine. The stones are listening."],
    "scorpion": ["We're a truthful town, honored one. Ask anyone. Not him, though.", "Nice day. ...I'm only saying what everybody can see."],
    "unicorn": ["That horse has a better name than I do. A better dinner, too.", "Things from beyond the wall? My cousin has some. Ask me when it's raining."],
}

# at home, in the houses that were shut before (tools/town_houses.py): the first words by day, by evening, asleep
HOME = [
    ["Oh! Forgive the mess, honored one. Please, step in, the floor's been swept.", "We were just about to eat. There's enough. There's always enough for one more.", "Mm... the rice... already washed..."],
    ["A guest! And me with my sleeves tied up. Please, sit where it's warm.", "The lamp's cheap, but the tea is good.", "Zzz... no, no, six coppers..."],
    ["Welcome, welcome. Leave your sandals, not your troubles, my father used to say. I think he had it backwards.", "The house creaks in the evening. It's only settling. So are we.", "Mmh... who's got the broom..."],
    ["Come in, before the flies do.", "One more seam and I'll put out the light.", "Zzz..."],
    ["If you've come about the roof, it's been mended. If you've come for tea, it's hot.", "Mind the lantern. It's older than I am.", "Mmm... not the cat..."],
    ["Honored one! In my house! Wait until I tell the neighbors. They'll have seen, of course.", "Everything's quiet. That's how I like it.", "Hnn... five more bales..."],
    ["Please, admire the scroll. Everyone does. It covers the crack.", "In the evening we tell stories. Mostly the same one.", "Zzz... and then the carp said..."],
    ["You've an honest step. I can hear it from the kitchen.", "The children are asleep at last. Whisper, please.", "Shh... mm..."],
    ["You'll have to excuse the cat. The cat excuses nobody.", "He's asleep on the ledger again. I suppose that closes the accounts.", "Zzz... shoo... zzz..."],
    ["A samurai in the house! Sit up straight, everyone. ...There's only me, but still.", "I talk to the kettle in the evening. It's the best listener on the street.", "Mm... yes, dear... the kettle..."],
    ["My son built this wall. The wind comes in where he stopped to think.", "Warm your hands, honored one. Fire's free once it's lit.", "Zzz... left a bit... no, my left..."],
    ["Oh! I thought you were my sister. She walks loudly too. Forgive me.", "The night watch sings off key. We'd miss it, though.", "Hmm... tell her I'm out..."],
    ["We don't have much, but what we have is dusted.", "I count the day's blessings by lamplight. It saves oil that I'm quick at it.", "...seven... eight... zzz..."],
    ["That pillar was here before the house. We asked it, and it stayed.", "The old beams talk at night. Mostly about rain.", "Zzz... rain... zzz..."],
    ["You bow very low for somebody with a sword. Your mother raised you well.", "Stay by the lamp a moment. The street will still be there.", "Mmm... such nice manners... zzz..."],
    ["Tea? It's mostly barley. The barley is mostly good.", "A quiet house, a full pot. I ask the Fortunes for nothing else. Well, a new roof.", "Zzz... roof... zzz..."],
    ["Careful, that mat's older than my marriage and nearly as worn.", "My husband snores like a saw. I sleep like a log. It works out.", "Zzz... timber..."],
    ["If the magistrate sent you, that radish was a gift.", "Honest work by day, honest sleep by night. That radish was still a gift.", "Mm... a gift, I said..."],
    ["Let me find the good cup. It's the one without the frog.", "The frog cup is mine now. You get used to him.", "Zzz... croak... zzz..."],
    ["Three generations under one roof. The roof is the only one that never complains.", "They've all gone to bed. Listen! Nothing. Isn't it lovely?", "Shh... don't start them off... zzz..."],
    ["You're welcome to look around, honored one. It won't take long.", "In winter we all sleep round the hearth like dumplings in a pot.", "Zzz... move over..."],
    ["I was told a stranger at the door brings news. Do you have any? Good news, I mean.", "No news today, then. That's the best kind.", "Mm... leave it by the door..."],
    ["I don't lock the door. A thief would only feel sorry for me.", "I heard the temple bell. That's one more day nobody can take back.", "Zzz... door's open... zzz..."],
    ["Oh, let me clear the thread away. There. Now you may sit on the needles.", "The hem will be done tomorrow. It was going to be done yesterday.", "Zzz... ow... zzz..."],
]
SEEN = {                                                    # small things to look at in those houses
    "scroll": ["A brushed crane, a little too fat. It is signed proudly, in a child's hand.", "The scroll reads: 'Good rice, good neighbors, no visitors after dark.'", "A landscape in ink. Somebody has added a very small cat to the mountain.",
               "Mountains, mist and one fisherman. The branch in the vase was cut this morning.", "A single character: Patience. The painter started the last stroke too early.", "A moon over reeds. The paper has been mended from behind, with great care."],
    "chest": ["Winter clothes, folded with cedar chips.", "Blankets, a spare lamp and somebody's first pair of sandals, no longer than a finger.", "One drawer sticks. A note on it says so. The note is stuck, too.",
              "A wedding robe, wrapped in paper. It smells of cedar and of one long-ago spring.", "The iron fittings are worn bright where hands have touched them for years."],
    "hearth": ["The coals are banked under ash. The kettle is still warm.", "A pot of millet. Someone has hidden a piece of fish beneath it.", "The kettle mutters to itself. It has nearly reached the point.",
               "Somebody has drawn a fish in the ash with a fire-iron.", "The rim of the hearth is polished by three generations of elbows."],
    "table": ["Two cups, one of them mended with lacquer. The mended one is clearly the favorite.", "An abacus, a half-written letter to a cousin, and a great many crumbs.", "Rice, pickles and a teapot with a chipped lid. A place has been kept free for a guest.",
              "The persimmons are arranged by size. One has a small bite in it, turned to the wall."],
    "altar": ["Names of the ancestors on narrow tablets. Fresh water, fresh flowers.", "A bowl of rice for the ancestors. The steam has only just gone.", "Two candles, a little gold leaf, and a paper boat a child has left for a grandfather.",
              "Incense, burned down evenly. Somebody was not in a hurry this morning."],
    "shelf": ["Bowls stacked by size. The smallest has a painted frog at the bottom.", "Dried persimmons, counted. There is a note saying so.", "Seven bowls and six lids. The seventh lid is a family legend.",
              "One jar is labelled 'Salt'. Underneath, in another hand: 'Sugar'."],
    "loom": ["A length of striped cloth, half done. The pattern goes wrong once, and has been made to go wrong again on purpose.", "The threads are tied so evenly that the loom hums when you walk past.", "A bobbin has rolled under the frame. The cat's work, by the look of it."],
    "screen": ["A folding screen: hills, and a red sun coming up. Or going down. The house hasn't agreed.", "Waves and white birds. On the last panel somebody ran out of birds.", "Behind the screen: bedding, rolled up tight, and a smell of clean straw."],
    "desk": ["A letter. It begins 'Honored brother' four times, on four sheets.", "Household accounts. Under 'Unforeseen': a duck.", "Writing practice. The same character forty times, and the last one is beautiful."],
    "toys": ["A ball, a drum and a small tower of blocks. The tower has a guard: a pebble.", "The drum has been wrapped in a cloth. Somebody had enough of it."],
    "bed": ["The bedding is still rolled out. Somebody is up earlier than the bed.", "A quilt sewn from many old sleeves. You can tell who wore what."],
}
# a small gift from the house, once: [what, the words]
GIFTS = [
    ["I100", "Take this along. It's only rice, but it's ours. ...No, no. Please.\n(You refuse twice, as one should. The third time, you bow and take it.)"],
    ["I127", "This tea settles the heart. You look like someone who could use a settled heart.\n(You refuse twice, as one should. The third time, you bow and take it.)"],
    ["I436", "Honey from my brother's hives. The bees don't know I have it.\n(You refuse twice, as one should. The third time, you bow and take it.)"],
    ["I423", "Willow bark, for sore feet. Everybody who walks in here has sore feet.\n(You refuse twice, as one should. The third time, you bow and take it.)"],
    ["I445", "Burn this for us, honored one, wherever the road takes you. We don't get that far.\n(You refuse twice, as one should. The third time, you bow and take it.)"],
    ["I447", "Bitter tea. Very bitter. It's how we get up in the morning.\n(You refuse twice, as one should. The third time, you bow and take it.)"],
]
