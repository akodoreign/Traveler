"""Spoken lines and player choices for Bring Back Maps.

The original Shinomen gate villager line stays in its own event. These are
the additional G1207 conversations. Keep names and punctuation stable.
The empty speaker is a brief inspection of the cord.
"""

GUARD = "Shinomen gate guard"
SCOUT = "Hiruma pathfinder"

LINES = {
    "offer": [
        (GUARD, "I sent a scout down the Fallen road. Told her, 'Don't come back without a map.'"),
        (GUARD, "She's overdue. I thought she knew I was joking."),
        (GUARD, "Will you go and find her?"),
    ],
    "offer_repeat": [(GUARD, "She's still out there. Can you go and look for her?")],
    "decline": [(GUARD, "All right. I'll keep watch.")],
    "accept": [
        (GUARD, "She marks her turns with blue cord. Look where the Fallen road forks."),
    ],
    "reminder": [(GUARD, "Look for blue cord at the fork on the Fallen road.")],
    "reminder_found": [(GUARD, "She's waiting by the seep? Get her off that road, please.")],
    "cord": [("", "A strip of blue cord. Beyond it, the ground glistens black.")],
    "found": [
        (SCOUT, "Stay there. See that black patch?"),
        (SCOUT, "I walked across it on the way out. Now look at it."),
        (SCOUT, "I'd like one more look from the high bend. There might be a way round."),
    ],
    "found_repeat": [(SCOUT, "What do you think? Back to the gate, or shall we try the high bend?")],
    "pause": [(SCOUT, "I'll wait here. Mind your footing.")],
    "direct": [(SCOUT, "West, then. I can at least show them where the road gave way.")],
    "survey": [(SCOUT, "Come on, then. Keep to the high ground.")],
    "survey_reminder": [(SCOUT, "Let's try the high bend. I want to see the far side of the seep.")],
    "crossing": [
        (SCOUT, "There. See that strip of dry ground? It goes all the way across."),
        (SCOUT, "Hold the map flat for me. Just there. Now let's head west to the gate."),
    ],
    "turn_back": [(SCOUT, "We can report the washout now, or go back out for a look from the bend.")],
    "scout_direct": [(SCOUT, "Come with me. He needs to know what's happened to the road.")],
    "scout_survey": [(SCOUT, "Come with me. You'll want to see his face when I give him this.")],
    "home_direct": [
        (GUARD, "You're back. Are you hurt?"),
        (SCOUT, "No. Give me your map."),
        (SCOUT, "Cross that stretch out. It went under while I was standing there."),
        (GUARD, "I'll warn the next patrol. Thank you for bringing her home."),
    ],
    "home_survey": [
        (GUARD, "You're back. Are you hurt?"),
        (SCOUT, "No. And here's your map."),
        (SCOUT, "We found a crossing up by the bend. It was dry then. Check it before anyone goes across."),
        (GUARD, "I will. Next time I'll send two scouts. Thank you. Both of you."),
    ],
    "done": [(GUARD, "From now on, they go out in pairs.")],
    "post_reward": [(SCOUT, "I knew he was joking. Next time he can come along and carry the ink.")],
}

CHOICES = {
    "offer": ["Find the missing scout.", "Not now."],
    "found": ["Walk back to the gate together.", "Survey the high bend together.", "Give me a moment."],
    "turn_back": ["Report the washout.", "Go back out together."],
}

# Aligned with LINES. Fallback art can remain neutral while the acting changes.
MOODS = {
    "offer": ("worried", "sad", "worried"),
    "offer_repeat": ("worried",),
    "decline": ("neutral",),
    "accept": ("determined",),
    "reminder": ("worried",),
    "reminder_found": ("worried",),
    "cord": (None,),
    "found": ("determined", "worried", "determined"),
    "found_repeat": ("neutral",),
    "pause": ("neutral",),
    "direct": ("neutral",),
    "survey": ("determined",),
    "survey_reminder": ("neutral",),
    "crossing": ("happy", "determined"),
    "turn_back": ("neutral",),
    "scout_direct": ("determined",),
    "scout_survey": ("happy",),
    "home_direct": ("worried", "neutral", "determined", "happy"),
    "home_survey": ("worried", "happy", "determined", "happy"),
    "done": ("determined",),
    "post_reward": ("happy",),
}
