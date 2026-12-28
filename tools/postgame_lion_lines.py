"""Before They Go Cold. M430 once both G1207 and G1116 hold.

Opening and heating locations are separate from the shop and the campfire.
Sequence at the tray = offer or offer_repeat, then decline or one knot and accept.
For an active P107 the knot depends on G1112. Otherwise use knot_away.
At the fire = warm or warm_repeat, then pause, fire, or mounds.
At the chosen place play arrive_* before splitting and share_* across the bite.
Only Mosuke's afterword reads G1114. His wife and the child know no secrets.
The ordinary cakes are extra parcels, never the mound offerings or a cooked prize.
"""
HANAE = "Matsu Hanae"
CHILD = "Child with a kite"
MOSUKE = "Old Mosuke"

LINES = {
    "offer": [
        (HANAE, "By the time Old Mosuke sits down to eat, the rice cakes are cold."),
        (HANAE, "His wife set the first one aside for him. Will you help me get it to him hot?"),
    ],
    "offer_repeat": [(HANAE, "Have you time to help me with Mosuke's supper?")],
    "decline": [(HANAE, "Of course. I'll leave the tray here.")],
    "knot_told": [
        (HANAE, "Sayo. I've kept my word."),
        (HANAE, "And I check every knot twice."),
    ],
    "knot_quiet": [
        (HANAE, "Sayo. You tied every rope on that mountain."),
        (HANAE, "Let me do this one."),
    ],
    "knot_away": [
        (HANAE, "I learned this knot from the woman who brought us down the mountain."),
        (HANAE, "She checked it twice."),
    ],
    "accept": [(HANAE, "Take the tray to the village fire. I'll meet you there.")],
    "warm": [
        (CHILD, "I brought another tray! Can I see?"),
        (CHILD, "Oh, it's going brown. Grandfather Mosuke always gives me the brown bit."),
        (HANAE, "Doesn't he like it?"),
        (CHILD, "He says he doesn't. I've seen him scrape the pan."),
        (HANAE, "Shall we bring him here, or take his supper out to him?"),
    ],
    "pause": [(HANAE, "I'll take it off the heat. Come back when you're ready.")],
    "warm_repeat": [(HANAE, "It's hot again. Where shall we eat?")],
    "fire": [
        (HANAE, "Set a place by the fire. I'll fetch him."),
        (CHILD, "I'll bring the other tray."),
    ],
    "mounds": [
        (HANAE, "He's by the snow mounds at the gate. Keep the cloth over the tray."),
        (CHILD, "Wait for me! I've got the other one."),
    ],
    "arrive_fire": [
        (MOSUKE, "A place by the fire? For me?"),
        (CHILD, "Mind your fingers. It's hot."),
    ],
    "share_fire": [
        (MOSUKE, "Here. You'd better hold this half."),
        (CHILD, "That's the whole brown bit!"),
        (MOSUKE, "Is it? What a piece of luck."),
    ],
    "arrive_mounds": [
        (MOSUKE, "I could have come to the fire, you know."),
        (CHILD, "Let me break it this time."),
    ],
    "share_mounds": [
        (CHILD, "This half's yours."),
        (MOSUKE, "But the brown bit's your favourite."),
        (CHILD, "It's yours, too."),
    ],
    "living": [(MOSUKE, "We count heads for supper now. I keep forgetting to count mine.")],
    "offering": [
        (MOSUKE, "I put my family's share out first. Always have."),
        (MOSUKE, "Never heard one of them complain it was cold."),
    ],
    "reward": [(MOSUKE, "My wife wrapped two for the road. I asked her to brown them on both sides.")],
    "fire_done": [("", "A tray by the fire. The warmest spot is still Mosuke's.")],
    "mounds_done": [("", "A tray beside the mounds. Someone has brushed the snow off it.")],
}

CHOICES = {
    "offer": ["Help with supper.", "Not now."],
    "place": ["Set a place by the fire.", "Take supper to the mounds.", "Give me a moment."],
}

MOODS = {
    "offer": ("worried", "determined"),
    "offer_repeat": ("neutral",),
    "decline": ("neutral",),
    "knot_told": ("determined", "happy"),
    "knot_quiet": ("worried", "happy"),
    "knot_away": ("neutral", "happy"),
    "accept": ("determined",),
    "warm": ("happy", "happy", "surprised", "happy", "neutral"),
    "pause": ("neutral",),
    "warm_repeat": ("happy",),
    "fire": ("determined", "happy"),
    "mounds": ("determined", "happy"),
    "arrive_fire": ("surprised", "worried"),
    "share_fire": ("happy", "surprised", "happy"),
    "arrive_mounds": ("surprised", "determined"),
    "share_mounds": ("determined", "surprised", "happy"),
    "living": ("happy",),
    "offering": ("neutral", "happy"),
    "reward": ("happy",),
    "fire_done": (None,),
    "mounds_done": (None,),
}
