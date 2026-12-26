"""python -X utf8 tools/test_stage_party.py --engine [dance|kabuki]

Run the real Stop menu during a performance with a four-person party and
hired Gonta. The rehearsal swaps Rensei for a separate Miko actor. Kabuki
uses Rensei himself, and its story continues through a battle after Stop.
"""
import argparse
from pathlib import Path
import re
from unittest.mock import patch

import playbot


FIELD = r"""
local hire = ::rpgstage.getEvent(HIRE).rp3d, members = [];
foreach (o in ::Rokugan.pfol.objs) members.append(o.nativeKey..":"..(o.visible?1:0));
local hero = ::rpgstage.player3d;
printf("[CAST] %S %S visible=%d party=%S hire=%d uses=%d present=%d\n",
    hero.nativeKey, hero.nativeTailoring, hero.visible?1:0, members.join(","),
    int(::rpgvar["G293"]), int(::rpgvar["G294"]), hire.visible?1:0);
"""

WATCH = r"""
local original = [], miko = MODE == "dance", leader = ::rpgstage.player3d;
foreach (o in ::Rokugan.pfol.objs) original.append(o);
newthread().start(@(){
    local ticks = 0, errors = 0, prompted = 0, shot = false;
    while (true){
        suspend();
        local g = ::Rokugan["miniNow"];
        if (!g || g.game != MODE || g.state != "play" || g.songMs < 0.0) continue;
        ticks++;
        local actor = miko ? ::Rokugan.danceActor() : ::rpgstage.player3d;
        if (!actor || !actor.visible || actor.nativeKey != (miko?"trav_natsuko":"trav_rensei")) errors++;
        if (miko && leader.visible) errors++;
        if (length(::Rokugan.pfol.objs) != 3) errors++;
        foreach (i,o in ::Rokugan.pfol.objs)
            if (!o || o.visible || i >= length(original) || o != original[i]) errors++;
        local escort = ::rpgstage.getEvent(HIRE).rp3d;
        if (!escort || escort.visible) errors++;
        if (escort && ::rpgstage.searchdst == escort) prompted++;
        if (!shot && g.songMs >= 7238){
            ::Rokugan.rtshot("tmp/rt_shot/bot_TAG_early.raw");
            shot = true;
        }
        if (g.songMs < 15100) continue;
        g.askQuit();
        g.psel = 1;
        g.drawOpts();
        sleep(460);
        g.hit.fire = true;
        g.panelStep(0.0);
        g.hit.fire = false;
        printf("[SHOW] ticks=%d errors=%d prompts=%d stopped=%d\n", ticks, errors, prompted, g.stopped?1:0);
        return;
    }
});
"""


def perform(mode):
    dance = mode == "dance"
    tag = "cast_hire_" + mode
    folder = Path(playbot.TOOL) / "tmp/bot" / tag
    folder.mkdir(parents=True, exist_ok=True)
    field = FIELD.replace("HIRE", "45" if dance else "21")
    watch = WATCH.replace("MODE", f'"{mode}"').replace("HIRE", "45" if dance else "21").replace("TAG", tag)
    steps = ["wait 2000", f"evalf tmp/bot/{tag}/entry.sk"]
    flags = "G293=7,G294=2"
    if dance:
        mid, pos = "M501", "[26.0,5.0,10.0,0.0]"
        watch += '\n::Rokugan.runDance("dance_easy",26.0,12.5,26.0,10.0,3.14159);\n'
    else:
        mid, pos = "M555", "[37.0,2.5,23.0,0.0]"
        flags += ",G403,G417,G418,G419,G420,G425"
        steps += ["talkto 74 51", "untilmap M555 305000"]
    (folder / "entry.sk").write_text(field + watch, encoding="utf8")
    (folder / "after.sk").write_text(field, encoding="utf8")
    steps += ["wait 3200", f"evalf tmp/bot/{tag}/after.sk", f"shot {tag}_return", "pos"]
    with patch.object(playbot, "start_pos", return_value=pos):
        _, late = playbot._launch(tag, mid, 52, 20, steps, vars_=flags, lead="P101",
            party="P100,P103,P107", choice="0,0,1", lv="44", extra=["mini win"],
            quiet=True, hidden=True, fast=not dance, secs=200)
    path = Path(playbot.HERE).parent / "_art/preview/bot" / tag / "log.txt"
    log = path.read_text(errors="replace")
    assert not late and "BOT finished" in log and "AN ERROR" not in log and "Exception in thread" not in log, path
    cast = re.findall(r"^\[CAST\].*", log, re.M)
    assert len(cast) == 2 and cast[0] == cast[1], (cast, path)
    assert "trav_rensei " in cast[0] and cast[0].endswith(
        "visible=1 party=trav_natsuko:1,trav_shizue:1,trav_sayo:1 hire=7 uses=2 present=1"), cast
    result = re.search(r"\[SHOW\] ticks=(\d+) errors=0 prompts=0 stopped=1", log)
    assert result and int(result[1]) > 300, path
    print(mode, result[0], cast[-1], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=["dance", "kabuki", "both"], nargs="?", const="both")
    args = parser.parse_args()
    if args.engine:
        for game in (["dance", "kabuki"] if args.engine == "both" else [args.engine]):
            perform(game)
    else:
        parser.print_help()
