"""Visit the Isle of Silk at sundown and take the ferry through the real choice menu."""
from pathlib import Path
from unittest.mock import patch
import re
import tempfile

import playbot

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "_tools/rpgcobo-tool/project/plugin/rokugan"


def main():
    name = "port_crossing"
    with tempfile.TemporaryDirectory() as temp:
        def command(stem, script):
            p = Path(temp) / (stem + ".sk")
            p.write_text(script, encoding="utf8")
            return "evalf " + str(p)

        inspect = command("inspect", r'''local st = ::rpgstage;
printf("[PORT] %S %S %S\n", st.mapid, ::getBGMID(), ::Rokugan.ambientCue(st, ::Rokugan.clock.isNight()) || "none");''')
        ticket = command("ticket", '::rpgstat.addItemID("I179", 1);')
        night = command("night", '::rpgstat.gvarmap["RTCLOCK"] <- 21.0;')
        steps = ["wait 3100", inspect, ticket, "talkto 45 15", "wait 2200", inspect,
                 night, "wait 3700", inspect, "talkto 45 15", "untilmap M492 24000",
                 "wait 2100", inspect, "pos"]
        with patch.object(playbot, "start_pos", return_value="[22.5,3.0,9.0,0.0]"):
            _, late = playbot.launch(name, "M304", 45, 18, steps, vars_="G727",
                                    choice="1,0", lead="P105", hidden=True, quiet=True,
                                    extra=["clock 16.0"], secs=115)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    checks = re.findall(r"\[PORT\] (\w+) (\w+) (\w+)", log)
    print(checks, flush=True)
    assert not late and "BOT finished" in log
    for error in ("Exception in thread", "compile error", "EventRunner ERROR", "NOT reached", "BOT STUCK"):
        assert error not in log, error
    clock = (PLUGIN / "RokuganDayNight.sk").read_text(encoding="utf8")
    night_tracks = dict(re.findall(r'(MU\d+)\s*=\s*"(MU\d+)"', clock))
    assert len(checks) == 4 and checks[:2] == [("M304", "MU139", "SE311")] * 2
    assert checks[2] == ("M304", night_tracks["MU139"], "SE312")
    assert checks[3] == ("M492", night_tracks["MU108"], "SE313")
    assert re.findall(r"\[RT\] ambience (SE\d+)", log) == ["SE311", "SE312", "SE313"]
    assert log.count("The ferryman pushes off.") == 1


if __name__ == "__main__":
    main()
