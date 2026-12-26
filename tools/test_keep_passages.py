"""Walk the keep gates with --engine, or verify previously captured logs with --check."""
import argparse
from pathlib import Path
import re
from typing import NamedTuple


ROOT = Path(__file__).resolve().parents[1]


class Passage(NamedTuple):
    start: str
    spawn: tuple
    steps: tuple
    flags: str
    lead: str
    destination: str
    back: str
    hour: int


# The cellar and donjon use the same physical stair. Setting G211 in both
# fixtures checks that the siege overrides an already-open donjon.
ROUTES = {
    "donjon": Passage("M541", (96, 7), ("goto 96 13 13000",), "G200,G211=1",
                      "P100", "M148", "61 1", 13),
    "siege": Passage("M541", (96, 7), ("goto 96 13 13000",),
                     "G200,G211=1,G270,G271,G272,G273,G1644", "P100", "M153", "", 22),
    # Follow the lane west of the hedge. Walking directly north hits the wall.
    "north": Passage("M585", (50, 53),
                     ("goto 44.5 54 7500", "goto 44.5 60.0 7500", "goto 51.8 61.5 8200"),
                     "G1767", "P105", "M588", "74 1", 22),
    "council": Passage("M574", (46, 50), ("goto 40 50 13000",), "G1731,G1732,G1733",
                       "P104", "M653", "56 1", 13),
    "keep": Passage("M541", (74, 30), ("goto 74 39 13000",), "G200",
                    "P100", "M501", "52 7", 13),
}


def walk(label, route):
    import playbot
    steps = ["wait 3200", "vars G1644 G211 G273 G1731 G1767", "pos", *route.steps,
             f"untilmap {route.destination} 18300", "wait 3400", "pos", f"shot {label}_inside"]
    if route.back:
        steps += [f"goto {route.back} 11800", f"untilmap {route.start} 19300",
                  "wait 3500", "pos", f"shot {label}_return"]
    _, late = playbot.launch(label, route.start, *route.spawn, steps, vars_=route.flags, lv="38",
                             lead=route.lead, choice="0", quiet=True, hidden=True, laptop=True,
                             fast=True, secs=104, extra=["tank", f"clock {route.hour}.0"])
    assert not late, label


def verify(case, route, log):
    assert "BOT finished" in log, case
    for error in ("NOT reached", "BOT STUCK", "BOT threw", "Exception in thread", "compile error"):
        assert error not in log, (case, error)
    maps = re.findall(r"BOT pos (M\d+)", log)
    expected = [route.start, route.destination] + ([route.start] if route.back else [])
    assert maps == expected, (case, maps)
    beds = re.findall(r"\[RT\] ambience (SE\d+)", log)
    if case == "siege":
        assert "BOT var G1644 = true" in log and "Down the cellar stair" in log
        assert not {"SE365", "SE366"}.intersection(beds), beds
    elif case == "north":
        assert "BOT jump" not in log and "BOT detour" not in log
        assert beds == ["SE366", "SE331", "SE366"], beds
    else:
        assert beds == ["SE365", "SE365"], (case, beds)
    print(case, maps, beds, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--engine", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("cases", nargs="*", help=", ".join(ROUTES))
    args = parser.parse_args()
    for case in args.cases or ROUTES:
        if case not in ROUTES:
            parser.error(f"Unknown passage {case}")
        name = "keep_passage_" + case
        if args.engine:
            walk(name, ROUTES[case])
        path = ROOT / "_art" / "preview" / "bot" / name / "log.txt"
        verify(case, ROUTES[case], path.read_text(errors="replace"))
