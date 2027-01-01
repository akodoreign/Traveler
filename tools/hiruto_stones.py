"""Hiruto's go stones and the two departures after O-Tamai is bound."""
from copy import deepcopy

from kudo_staging import code

GARDEN = "::Rokugan.hirutoStones("
EMBASSY = "::Rokugan.courtEmbassy("


def wins(room, i):
    return room["event"][f"#{i}#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def plain(seq):
    return [c for c in seq if not c.get("code", "").startswith((GARDEN, EMBASSY))]


def original(room, mid):
    room = deepcopy(room)
    if mid == "M248":
        for i in (4, 5):
            seq = wins(room, i)
            seq[:] = plain(seq)
    return room


def stage(maps):
    if "M248" not in maps:
        return
    for i in (4, 5):
        seq = wins(maps["M248"], i)
        before = plain(seq)
        mark = next(j for j, c in enumerate(before) if c.get("lvar") == "G484")
        # All indices are relative to the kami's hum, independent of
        # the length of the chase, first encounter and battle.
        start = mark + (1 if i == 4 else 2)
        assert "a kami in the garden" in before[start]["text"]
        out = before.copy()

        def visit(at, director, *beats):
            out[start+at:start+at] = [code(f'{director}"{k}");') for k in beats]

        def chain(at, director, *beats):
            for offset, key in reversed(list(enumerate(beats, at))):
                visit(offset, director, key)

        if i == 4:
            assert before[start+1]["cmd"] == "cmd_screenfxon"
            assert before[start+22]["lvar"] == "G485"
            assert before[start+23]["itemid"] == "A129"
            # The objective and road notice can be added later in generation.
            departure, = (j for j, c in enumerate(before) if
                          "crossLeave" in c.get("code", "") and "P104" in c["code"])
            assert before[departure+1]["text"].startswith("(Isawa Haruki rides east")
            chain(departure+1-start, EMBASSY, "east", "end")
            chain(11, GARDEN, "later", "shame", "truth", "reward", "stones", "black",
                  "noticed", "habit", "messenger", "junior", "whole", "end")
            chain(5, EMBASSY, "skull", "thanks", "patience", "aside", "word", "smile", "end")
        else:
            assert before[mark+1]["lvar"] == "G588"
            assert "crossLeave" in before[start+2]["code"] and "P103" in before[start+2]["code"]
            chain(3, EMBASSY, "remain", "end")
            chain(1, EMBASSY, "papers", "end")
        chain(0, GARDEN, "spring", "end")
        assert seq in (before, out)
        seq[:] = out
