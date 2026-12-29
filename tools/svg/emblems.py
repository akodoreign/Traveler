"""Techniques, spells, callings, traits, and the signs of data/type.json (weapon kinds, rings, tribes, slots).

SKILL maps a skill id to (pictogram, lacquer colour, rim); many skills share a sign, so the drawings are made once per
combination and named T_<sign>_<colour>[_s]."""
import json
import os

from glyphs import *

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_tools", "rpgcobo-tool", "project", "data"))
WHITE_, GOLDEN = "#fff8e6", "#ffd36e"
ELEM = ((64, "fire_"), (128, "blue"), (256, "teal"), (512, "earth"), (1024, "violet"), (2048, "jade"))
R["fire_"] = ("#ffc27a", "#f0621e", "#8a1f14")
R["earth"] = ("#e6bf8c", "#a8703a", "#4d2f1a")

SIGNS = {
    "katana": "010 100 003 446 485 516 489 484 403 423 481 602", "heavyslash": "011 413 188 430 172 139 406 547 607", "cross_slash": "540 657 600", "claws": "020 690 589 639 631 670", "jadeblade": "562",
    "iai": "121 404 424 746 704", "sheath": "120", "tanto": "102 013 522", "jadetanto": "163 437 633", "tetsubo": "103 178 362", "jadetetsubo": "108", "throw": "106", "yari": "347 101 191 444 454 494 528 553 568 598 433 610 606", "naginata": "983 549 898",
    "jadeyari": "107 ", "jadeyumi": "563 184 618", "yumi": "104 193 443 587 603 613 014", "volley": "173 447 455 491 500 521 552 685", "thrust": "012 487 592 660", "bo": "105 415 459 464 466 475 479 482 503 560", "nodachi": "588 646 493",
    "coin": "126 541 655 912", "mountain": "740 773 169 768 370 830 833 812", "feather": "741 766 775 590 532 749 731", "shield": "742 001 045 376 367 866", "wall": "743 175 650 801 492", "rocks": "744 183 147 672 671 653 662",
    "berserk": "745 450 762 445 463 664 854 902", "bridge": "747 755", "falcon": "748 425 426 478 809", "focus": "750 124", "moon": "751 752 533", "sun": "753 795 336 344 820 876 877", "bolt": "754 303 342 572 617 409", "heart": "906 756 778",
    "hourglass": "757 984", "wave": "758 320 410 799 884 551 567", "waves": "759 760 772 780 318 813", "flame": "073 074 428 468 761 774 783 420 458 530 561", "howl": "457 763 135 585", "ice": "764 076 077 313 677 789 596", "lion": "765 608 855 903",
    "tail": "767 515", "quake": "769 371 380 676", "blind": "770 132 141 647", "fog": "771 352 534 680 502 821 627", "void": "776 777 395 388 385", "whirl": "779 319 692 470", "dragon": "781 782 711", "fist": "991 784 785 786 787 790 ", "kharma": "788 387 308",
    "paw": "791 402", "bird": "792 179 375 868", "centipede": "793", "phoenix": "794 190 043", "star": "796 797 517 805", "wing": "798 591 601 614", "fireblade": "321 523", "fireward": "538 329 325 499", "ember": "323 615 625 616 537", "firewall": "339 456",
    "dragonfire": "335 460 331", "firering": "322 326 334 346", "burst": "341 586", "spirit": "330 345 509 431", "bomb": "548 565 577 578", "sparkle": "138 391 519 527 874", "jade": "111 363 441 559 604", "tomb": "378 383", "voidbolt": "389 473 469 569 605",
    "voiddrain": "390 508 511", "bowater": "301 471 571", "tornado": "304 357 361 506 194", "gust": "355 360 510 408 734", "bee": "356 490", "shuriken": "358 142", "spikes": "379 ", "roots": "369 364 584", "curse": "130 438 422 640 641",
    "letter": "145 645", "word": "427 476 621 593 542 581 688 440 ", "paper": "417 986 989 988 990", "seal": "985 306 386", "book": "987 465 806", "kiai": "149 401 651 123 654 658 412", "web": "622 624 982", "mask": "513 518 681 505 125 635 952", "trance": "439 634",
    "taint": "150 630 632 674 ", "poison": "151 612 140 182 623 981", "dead": "152 429 512 628 693 691 644", "shadow": "153 597 629 558 665 636 720 817 ", "coil": "514 611 643 599", "charge": "143 181 162 683 694 659", "net": "177", "ram": "620 687",
    "hook": "486 180 407 661", "ghost": "134 133 436 418 189 421 ", "bite": "668 669 675 682", "tongue": "419 652 419", "blood": "414 535 536", "bloodbolt": "435 462", "drain": "027 ", "fear": "449 626", "note": "543 442 453", "hum": "555 556 557 564 161 ",
    "sit": "637", "bow_": "483", "leap": "498 619 663", "oar": "411", "links": "160 ", "crabclaw": "666 800", "tentacle": "673 496 686 524", "axe": "137", "smash": "148 186", "drop": "136 570 539 642", "meteor": "980",
    "earthhand": "174 679 381", "clay": "377", "statue": "372", "firemind": "333 337 343", "horns": "531 649", "banner": "648 ", "firefeet": "338 327", "speed": "328 ", "biting": "324", "kama": "507", "jaws_": "332", "bowl": "167",
    "heal": "035 154 157 158 310 312 316 ", "healall": "036 038 392 393 300 317 ", "poultice": "127 448 480 595 576 575 574 573 579 594 950 501 583 461 529 554 504", "tea": "176 488 951", "cure": "040 185 314 131 609 164", "raise": "168 394 684 311", "pray": "187 192 434 452 467 474 495 472 ",
    "bag": "544 ", "rage": "340", "twoshields": "046 526 416 546 525 566 365 374 165", "ward": "144 146 159", "helm": "155 156 382", "horn": "166 047", "lotus": "366 368 373 315 ", "shell": "667 678", "crane": "656 405", "jizo": "359", "handshake": "307 ",
    "wallw": "309", "veil": "349 350 351 725", "gods": "302 716", "sleep": "348", "mind": "353 822", "gusteye": "354", "earthkami": "384", "steal": "004 580", "lens": "122 400 ", "spyglass": "545", "handpeace": "638 727", "run": "002",
    "heartearth": "305", "evade": "736", "surprise": "728", "atkedge": "110", "waiting": "000",
}
ALIAS = {"jaws_": "bite", "wallw": "wall", "handpeace": "pray", "heartearth": "heal", "earthkami": "mountain", "atkedge": "slash", "waiting": "hourglass"}

# the ranks of the schools: a sign per lesson, the lacquer tells the rank
LESSON = (("Mastery 2", "gods"), ("Mastery 3", "gods"), ("Mastery 4", "gods"), ("Mastery 5", "gods"), ("Like the Wind", "gust"), ("Fire and Shadow", "flame"), ("Harness the Wind", "tornado"), ("Veil of Spirits", "veil"),
          ("Strength of Purity", "lotus"), ("My Ancestors", "spirit"), ("Triumph Before", "banner"), ("Final Lesson", "scroll"), ("Matsu's Fury", "berserk"), ("Lion's Charge", "lion"), ("Matsu's Courage", "heart"), ("Lion's Victory", "crown"),
          ("Heart Speaks", "word"), ("Sudden Strike", "iai"), ("from the Void", "voidbolt"), ("Two Cuts", "cross_slash"), ("No Thought", "star"), ("Wisdom the Wind", "wing"), ("Finding the Path", "track"), ("Rhythm of the Heart", "heart"), ("Kitsuki's Eyes", "eye"),
          ("No Mercy", "tanto"), ("No Form", "shadow"), ("No Substance", "evade"), ("No Soul", "ghost"), ("Heart Listens", "heart"), ("Veil Moves", "veil"), ("Piercing the Veils", "thrust"), ("Hand of Peace", "pray"), ("Fool's Harvest", "leaf"), ("Canopy of Knives", "volley"), ("Ghost of the", "ghost"), ("Wind Technique", "feather"),
          ("Wrath of the Crab", "crabclaw"), ("Be the Wall", "wall"), ("Hida's Technique", "tetsubo"), ("Drawing the Void", "void"), ("Single Moment", "hourglass"), ("Kakita's Technique", "iai"), ("Path of Wisdom", "book"), ("Seek the Path", "road"), ("Defining the Essence", "gods"),
          ("Eyes of the Army", "falcon"), ("Arms of the Army", "army"), ("Heart of the Army", "heart"), ("Stone Among", "firewall"), ("Wind Among", "waves"), ("Secrets Between", "gods"), ("Strike of the Righteous", "jadeblade"), ("Scent of the Prey", "track"), ("from the Darkness", "shadow"),
          ("Emperor's Grace", "sunmon"), ("Favored Among", "star"), ("Voice of the Sun", "sun"), ("Smoke and Mirrors", "fog"), ("Clouded Mind", "mind"), ("Wear Them Down", "hourglass"), ("Does Not Move", "mountain"), ("Two Pincers", "crabclaw"), ("Fury of Hida", "smash"), ("Does Not Fall", "mountain"),
          ("Shield of Honor", "shield"), ("No Illusions", "eye"), ("Sword of the Phoenix", "phoenix"), ("Purity of Fire", "flame"), ("Eyes of Doji", "eye"), ("Strike of the Just", "katana"), ("Swift Blade", "slash"), ("Eternal Justice", "scales"), ("Clouds Part", "sparkle"), ("Heaven's Speed", "speed"), ("Light Reveals", "sun"), ("Heaven Never", "torii"),
          ("Voice of the Storm", "storm"), ("Strike of the Mantis", "mantis"), ("Rolling Wave", "wave"), ("Osano-Wo", "bolt"), ("Dance of the Blade", "twoswords"), ("Four Winds", "tornado"), ("Our Lady", "wing"), ("Dancing with", "fan"), ("Single Life", "heart"))
RANK = {"1": "green", "2": "green", "3": "blue", "4": "purple", "5": "crimson", "I": "blue", "II": "purple", "III": "crimson"}


def skills():
    """skill id -> (sign, colour, rim, pips)"""
    sk = json.load(open(os.path.join(DATA, "skill.json"), encoding="utf-8"))
    of = {}
    for sign, ids in SIGNS.items():
        for i in ids.split():
            if i.isdigit():
                of.setdefault("S" + i, ALIAS.get(sign, sign))
    out = {}
    for k, v in sk.items():
        if k[0] != "S" or not isinstance(v, dict):
            continue
        name, kind, el = v.get("name") or "", v.get("skilltype"), v.get("elembits") or 0
        rank, sign, pips = None, None, 0
        if "Insight Rank " in name:
            rank = name.split("Insight Rank ")[1][0]
            pips = int(rank)
        elif name.split(":")[0].split(" ")[-1] in ("I", "II", "III") and kind == "noop":
            rank = name.split(":")[0].split(" ")[-1]
            pips = len(rank)
        if rank or kind == "noop":
            sign = next((b for a, b in LESSON if a in name), None)
        sign = sign or of.get(k)
        if not sign:
            sign = next((s for q, s in ((2048, "jade"), (64, "flame"), (128, "wave"), (256, "gust"), (512, "rocks"), (1024, "void"), (16, "yumi"), (2, "yari"), (4, "tanto"), (8, "tetsubo"), (32, "bo"), (1, "katana"), (4096, "fist")) if el & q), None)
            sign = {"heal": "heal", "buff": sign or "shield", "debuff": sign or "curse"}.get(kind, sign or "blast")
        col = next((cn for q, cn in ELEM if el & q), None)
        if rank:
            col = RANK[rank]
        elif not col:
            col = {"heal": "green", "buff": "navy", "debuff": "purple", "noop": "navy", "macro": "teal"}.get(kind, "crimson")
            if kind == "attack" and v.get("dmgtype", 0) in (1, 3) and not el:
                col = "shadow"
        if 740 <= int(k[1:]) <= 798:
            n = name
            col = next((c_ for w, c_ in (("Tattoo", "teal"), ("Fire", "fire_"), ("Water", "blue"), ("Wave", "blue"), ("River", "blue"), ("Winter", "blue"), ("Freez", "blue"), ("Earth", "earth"), ("Stone", "earth"), ("Wall", "earth"), ("Mountain", "earth"), ("Wind", "teal"), ("Air", "teal"), ("Heaven", "teal"),
                                             ("Falcon", "teal"), ("Void", "violet"), ("Self", "violet"), ("Infinite", "violet"), ("Reflection", "violet"), ("Dragon", "green"), ("Fury", "crimson"), ("Vengeance", "crimson"), ("Roar", "crimson")) if w in n), "black")
        out[k] = (sign, col, "silver" if kind == "debuff" else "gold", pips)
    return out


def tname(t):
    return "T_%s_%s%s%s" % (t[0], t[1].strip("_"), "_s" if t[2] == "silver" else "", "_%d" % t[3] if t[3] else "")


def technique(t):
    sign, col, rim, pips = t
    s = mon(col, gl(sign, WHITE_, GOLDEN if rim == "gold" else "#c9d8ee", k=.98 if not pips else .84, y=64 if not pips else 58), rim=rim)
    if pips:
        x0 = 64 - (pips - 1) * 6.4
        s += emb("".join(c(x0 + i * 12.8, 101, 4.6, GOLDEN, None) for i in range(pips)))
    return s


SKILL = skills()
ICONS = {}
for _t in sorted(set(SKILL.values())):
    ICONS[tname(_t)] = lambda t=_t: technique(t)

# ---- callings (solid) and traits
JOB = {
    "J000": ("traveler", "teal"), "J001": ("crown", "crimson"), "J010": ("yumi", "green"), "J011": ("iai", "sky_"), "J012": ("magistrate", "navy"), "J013": ("tactic", "crimson"), "J014": ("void", "violet"), "J015": ("shinobi", "black"), "J016": ("coin", "yellow_"),
    "J017": ("herb", "leaf_"), "J018": ("monk", "orange"), "J020": ("yojimbo", "orange"), "J021": ("fan", "pink_"), "J022": ("sergeant", "yellow_"), "J023": ("sohei", "purple"),
    "J100": ("honest", "crimson"), "J101": ("mind", "navy"), "J102": ("katana", "crimson"), "J103": ("steal", "green"), "J104": ("speed", "teal"), "J105": ("first", "orange"), "J110": ("surprise", "orange"), "J111": ("shadow", "black"), "J112": ("track", "green"), "J113": ("iai", "blue"), "J114": ("lens", "blue"),
    "J115": ("sheath", "navy"), "J116": ("eye", "purple"), "J117": ("eye", "blue"), "J118": ("bag", "yellow_"), "J119": ("banner", "crimson"), "J120": ("horn", "orange"), "J121": ("banner", "blue"), "J122": ("book", "purple"), "J124": ("ward", "violet"), "J126": ("tanto", "black"), "J127": ("deal", "yellow_"), "J128": ("purse", "yellow_"),
    "J129": ("links", "pink_"), "J130": ("leaf", "leaf_"), "J131": ("brew", "teal"), "J132": ("wave", "blue"), "J133": ("void", "violet"), "J134": ("road", "teal"), "J136": ("ironbody", "bronze"), "J137": ("flow", "blue"), "J138": ("inkarm", "teal"), "J140": ("stout", "bronze"), "J141": ("kiai", "crimson"), "J142": ("temple", "orange"), "J144": ("steady", "navy"),
}
R.update({"sky_": ("#dcf5ff", "#4a9ad0", "#1d4c80"), "yellow_": ("#fff2a0", "#d99a1c", "#7a430c"), "leaf_": ("#c9f07a", "#4f9a2c", "#1c4a22"), "pink_": ("#ffd0e0", "#d85a8c", "#70204c")})
for _k, (_s, _c) in JOB.items():
    ICONS[_k] = lambda s=_s, c_=_c, k_=_k: kikko(c_, gl(s, WHITE_, GOLDEN, k=.9), solid=k_ < "J100")

if __name__ == "__main__":
    import collections
    q = collections.Counter(SKILL.values())
    print(len(SKILL), "skills,", len(q), "signs")
    sk = json.load(open(os.path.join(DATA, "skill.json"), encoding="utf-8"))
    have = set()
    for ids in SIGNS.values():
        have |= set(ids.split())
    print([k + " " + sk[k]["name"] + " -> " + tname(SKILL[k]) for k in SKILL if k[1:] not in have and not SKILL[k][3]])
    print("no such sign:", sorted({t[0] for t in q if t[0] not in P_}))
