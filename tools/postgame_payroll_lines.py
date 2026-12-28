"""The Twelfth Name, after both the clear and the Orochi's surrender.

Keep the captain and his ship unidentified. One shore copy is the clerk's
example. The question about the chest and the boat inspections are silent.
The pay chest is not an inventory condition.
"""

CLERK = "Harbour clerk"
SISTER = "O-Tsuyu"

LINES = {
    "ask": [("", "You ask about the Crane captain's pay chest.")],
    "offer": [
        (CLERK, "A Crane captain's? That chest could have come from a dozen wrecks."),
        (CLERK, "Here. Look at the crew list from this one. I keep a copy ashore."),
        (CLERK, "Twelve shares. Eleven names. And a fish in a straw hat."),
        (CLERK, "When I read the names of the drowned at the shrine, I have to stop at eleven."),
    ],
    "offer_repeat": [(CLERK, "Have you time to help me put a name to that fish?")],
    "decline": [(CLERK, "I understand. I'll keep asking.")],
    "accept": [
        (CLERK, "Take this tracing to Suitengu's shrine. The families put crew marks on the paper boats."),
    ],
    "search": [(CLERK, "Look for a fish in a straw hat on the paper boats at Suitengu's shrine.")],
    "inspect": [("", "A fish on the paper hull. No hat. A stroke of ink disappears under a fold.")],
    "inspect_repeat": [("", "The line above the fish runs under a flap of paper.")],
    "pause_boat": [("", "You set the boat down.")],
    "lift": [("", "Under the flap, a straw hat. The fish matches the clerk's tracing.")],
    "match": [("", "A fish in a straw hat. The mark on the crew list.")],
    "name_hint": [(CLERK, "Someone left that boat for him. Ask around the shrine.")],
    "name_waiting": [(CLERK, "His sister's here? Ask her how she'd like his name entered.")],
    "before": [(SISTER, "Mind the crease. It's the only thing holding the bow up.")],
    "name": [
        (SISTER, "You found his hat. Let me see that slip."),
        (SISTER, "Tomekichi. My little brother."),
        (SISTER, "He could write his name. He liked the fish better."),
        (SISTER, "Shall I write it down for the clerk?"),
    ],
    "name_repeat": [(SISTER, "Oh, you're back. Shall I put his name on the slip?")],
    "pause_name": [(SISTER, "Take your time. I'll be here.")],
    "sister": [
        (SISTER, "I'll write it small, so it'll fit beside the fish."),
        (SISTER, "There. Give that to the clerk for his book."),
    ],
    "scribe": [(SISTER, "Tomekichi. Tell the clerk to leave the fish, will you?")],
    "sister_repeat": [(SISTER, "Give the slip to the clerk on the quay. He can paste it in.")],
    "scribe_repeat": [(SISTER, "Tomekichi. The clerk on the quay will know how to write it.")],
    "home_sister": [
        (CLERK, "His sister wrote this? Then we'll keep it in her hand."),
        (CLERK, "A little paste, just there."),
    ],
    "home_scribe": [
        (CLERK, "Leave the fish? Of course. It's his signature."),
        (CLERK, "I'd better use the fine brush."),
    ],
    "home": [
        (CLERK, "Tomekichi."),
        (CLERK, "Thank you. I can read all twelve now."),
    ],
    "done": [(CLERK, "I always liked that fish. Now I know whose it is.")],
    "thanks": [
        (SISTER, "I build fishing boats for a living."),
        (SISTER, "It took him three days to teach me that fold."),
    ],
}

CHOICES = {
    "offer": ["Find the missing name.", "Not now."],
    "inspect": ["Lift the flap.", "Set the boat down."],
    "name": ["Ask her to write it.", "Let the clerk write it.", "Give me a moment."],
}

MOODS = {
    "ask": (None,),
    "offer": ("neutral", "neutral", "worried", "sad"),
    "offer_repeat": ("worried",),
    "decline": ("neutral",),
    "accept": ("determined",),
    "search": ("neutral",),
    "inspect": (None,),
    "inspect_repeat": (None,),
    "pause_boat": (None,),
    "lift": (None,),
    "match": (None,),
    "name_hint": ("neutral",),
    "name_waiting": ("happy",),
    "before": ("neutral",),
    "name": ("happy", "sad", "happy", "neutral"),
    "name_repeat": ("happy",),
    "pause_name": ("neutral",),
    "sister": ("determined", "happy"),
    "scribe": ("neutral",),
    "sister_repeat": ("neutral",),
    "scribe_repeat": ("neutral",),
    "home_sister": ("happy", "neutral"),
    "home_scribe": ("determined", "neutral"),
    "home": ("sad", "happy"),
    "done": ("happy",),
    "thanks": ("neutral", "happy"),
}
