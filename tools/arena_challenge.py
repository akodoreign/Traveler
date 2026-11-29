"""The Thunder Plain's post-credits boss challenge."""

# One encounter per distinct boss, with the separate forms of Tomie and Nashiko.
# The documented named mid-bosses are included; alternate story-route versions
# of the same encounter are not repeated.
BOSSES = [
    (133, "Tetsuo's ambush"), (111, "Kommei's brood"), (134, "The crow-tengu"),
    (49, "Matsu Nagai"), (10, "Grasping Paw"),
    (78, "Ashimoshi"), (31, "Kakita Yasurugi"), (96, "The tide"),
    (113, "Kansen-Hana"), (124, "Naohida"), (136, "Tomie Cho"),
    (137, "Tomie Cho's tiger"), (175, "The well guardian"), (54, "O-Tamai"), (14, "The puppet troll"),
    (35, "The Iron Cranes"), (62, "Oni no Ianwa"), (81, "Hioninmaru"),
    (99, "Seppun Ushimo"),     (117, "Abbot Munashii"), (114, "Doji Siko"), (125, "The Iuchi hit squad"),
    (141, "The Snake enforcers"), (36, "Chihaya the Quick"),
    (37, "Yosuke the Bold"), (64, "The bandit chief"), (84, "Mieko's shadow"), (25, "Goro's troll"),
    (171, "Benjiro's father"), (21, "Oni no Kommei"),
    (38, "Katsuo"), (67, "The Miya killers"), (86, "Oni no Kuzushi"),
    (102, "The parley"), (118, "The Iuchi hit squad's return"),
    (129, "The mine guardian"), (145, "The ghost guard and basin"),
    (44, "The Umibozu shade"), (46, "The archive guardian"), (174, "Doji Nashiko at the theatre"),
    (24, "Oni no Tsukakoro"),
    (47, "Kakita Masanori"), (75, "Matsu Rokuro"), (89, "Mieko's dark half"),
    (109, "Kakita Kumpei"), (121, "The stolen face"),
    (131, "Kurosho's regret"), (153, "The Naga's Champion"),
    (170, "The Shadowlands brood-mother"), (158, "Ryozo at the shrine"), (163, "The many-legged horror"),
    (167, "Doji Nashiko"), (168, "Body of Damned Time"),
    (169, "The Empress of Nothing"), (172, "Oni no Okura"), (173, "The Orochi"),
]


def commands(api):
    """Build event commands using gen_maps' existing event constructors."""
    narrate, say, script, choice, branch, flag, battle = (
        api.narrate, api.say, api.script, api.choices, api.if_, api.flag, api.battle
    )
    gids = [gid for gid, _ in BOSSES]
    sequence = [script("::Rokugan.arenaBegin([%s]);" % ",".join(map(str, gids)))]
    for level, (gid, name) in enumerate(BOSSES, 1):
        victory = [
            script("::Rokugan.arenaWon();"),
            narrate("Level %d cleared: %s. Prize earned: %d zeni." % (level, name, 500 + 50 * level)),
        ]
        if level < len(BOSSES):
            victory.append(choice(("Continue.", []),
                                  ("Leave with prizes.", [script("::Rokugan.arenaStop();")])))
        fight = [
            narrate("Level %d of %d: %s." % (level, len(BOSSES), name)),
            dict(battle("M001", gid), losefunc=1),
            branch([{"lvar": "RESULT", "op": "==", "rvar": 1}], victory,
                   [narrate("The challenge ends here."), script("::Rokugan.arenaStop();")]),
        ]
        sequence.extend([script("W = !!::Rokugan.arenaActive();"),
                         branch([flag("W")], fight)])
    sequence.extend([script("::Rokugan.arenaFinish();"),
                     narrate("${::Rokugan.arenaReport()}")])
    return [
        say("Thunder monk", "Remember every enemy you faced? We kept the hard ones."),
        say("Thunder monk", "No rest between fights. Use your own skills and supplies. "
                           "Your supplies return when you leave, and every victory earns a prize."),
        choice(("Begin the challenge.", sequence), ("Not now.", [])),
    ]
