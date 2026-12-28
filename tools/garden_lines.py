"""M902 tea service, independent of the counter's ordinary lodging.

Codes 1 and 2 can be switched while no tea has been served. When 60 zeni
are unavailable let the visitor choose work instead or put the tray down.
Use the same apology on both paths. No fee before the actual pour.
The two patrons are guests. Neither is the employee contracted in M210.
"""
KEEPER = "Garden innkeeper"
PORTER = "Quay porter"
FERRY = "Ferrywoman"
RENSEI = "Kakita Rensei"

LINES = {
    "offer": [
        (KEEPER, "Kakita-san. I hear you've been making speeches."),
        (KEEPER, "Try pouring the tea. Sixty zeni for the round, or bring the cups back and we'll call it even."),
    ],
    "poor": [(KEEPER, "Short of coin? I can still use a hand with the cups.")],
    "pay": [(KEEPER, "I'll take the sixty when you pour. Mind the spout.")],
    "work": [(KEEPER, "Leave the coin. Serve those two, then bring the empty cups back here.")],
    "away": [("", "The innkeeper has set a tray aside for Kakita Rensei.")],
    "table_first": [("", "Ask the innkeeper about the tray at the counter.")],
    "short": [("", "You need 60 zeni for the round. Go back to the counter to offer your help instead.")],
    "serve": [
        (RENSEI, "I've been talking when I ought to have been listening. I'm sorry."),
        (FERRY, "Then I'll have mine strong, please."),
        (PORTER, "And mine weak. She likes to stand her oar up in it."),
    ],
    "paid": [(FERRY, "Just right. You were listening.")],
    "empties": [(FERRY, "Just right. Here, take mine too.")],
    "returned": [(KEEPER, "Two empty cups and a quiet room. You're welcome here, Kakita-san.")],
    "served": [("", "Two rings of tea mark the table.")],
    "return_hint": [("", "Take the empty cups back to the tray by the counter.")],
}
CHOICES = {
    "offer": ["Pay 60 zeni when serving.", "Serve tea and return the cups.", "Leave."],
}
MOODS = {
    "offer": ("neutral", "happy"), "poor": ("neutral",),
    "pay": ("neutral",), "work": ("determined",),
    "serve": ("worried", "neutral", "happy"),
    "paid": ("happy",), "empties": ("happy",), "returned": ("happy",),
    "away": (None,), "served": (None,), "return_hint": (None,),
    "table_first": (None,), "short": (None,),
}
