"""Verify every selectable ringside call against the shipped English audio."""
from pathlib import Path
import json
import re
import sys
from tempfile import TemporaryDirectory
import unittest

from pack_voices import key


PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"
COUNTS = {37: 18, 38: 38, 39: 6}


def entrances(source):
    tournament = re.findall(r'\b(?:enter|PLAYER_ENTER) = "([^"]+)"', source)
    rivals = json.loads((PROJECT / "resource/sumai/mawashi.json").read_bytes())["rivals"]
    return tournament + [r["enter"] for r in rivals]


def routes():
    source = (PROJECT / "plugin/rokugan/RokuganSumai.sk").read_text("utf8")
    booth = source.split("local TALK = {", 1)[1].split("};", 1)[0]
    names = dict(re.findall(r'\b([KM]) = "([^"]+)"', source))
    index = json.loads((VO / "index.json").read_bytes())["lines"]
    fields = re.split(r"^\s*(\w+)\s*=\s*\[", booth, flags=re.M)[1:]
    for label, variants in zip(fields[::2], fields[1::2]):
        for i, (who, text) in enumerate(re.findall(r'\[([KM]), "([^"]+)"\]', variants)):
            k = key(names[who], text)
            yield label, i, k, index[k]
    for text in entrances(source):
        k = key(names["K"], text)
        yield "entrance", text, k, index[k]


class SumaiVoices(unittest.TestCase):
    def test_booth(self):
        source = (PROJECT / "plugin/rokugan/RokuganSumai.sk").read_text("utf8")
        booth = source.split("local TALK = {", 1)[1].split("};", 1)[0]
        names = dict(re.findall(r'\b([KM]) = "([^"]+)"', source))
        self.assertEqual(names, {"K": "Ikoma Kenmaro", "M": "Matsu Oboro"})
        calls = re.findall(r'\[([KM]), "([^"]+)"\]', booth)
        self.assertEqual(len(calls), len(re.findall(r'\[\s*[KM]\s*,', booth)))
        self.assertGreaterEqual(len(calls), 130)
        introductions = entrances(source)
        self.assertEqual(len(introductions), 10)
        calls.extend(("K", text) for text in introductions)
        table = list(routes())
        self.assertEqual(len(table), len(calls))
        owners = {}
        for (who, text), (label, _, k, address) in zip(calls, table):
            with self.subTest(speaker=who, text=text):
                self.assertEqual(k, key(names[who], text))
                pack, offset, size = address
                self.assertGreaterEqual(offset, 0)
                self.assertGreater(size, 100)
                with (VO / f"voice{pack:02d}.pak").open("rb") as f:
                    f.seek(offset)
                    clip = f.read(size)
                self.assertEqual(len(clip), size)
                self.assertTrue(clip.startswith(b"OggS"))
                self.assertEqual(owners.setdefault((pack, offset), who), who)
                if pack == 8 or pack >= 36:
                    header = clip[:64].index(b"\x01vorbis")
                    # The next contested pin cue starts at 1900 ms.
                    rate = int.from_bytes(clip[header+12:header+16], "little")
                    end = clip.rindex(b"OggS")
                    samples = int.from_bytes(clip[end+6:end+14], "little")
                    self.assertGreater(rate, 0)
                    self.assertGreater(samples, 0)
                    self.assertLessEqual(samples/rate, {"pin": 1.90, "won": 3.60}.get(label, 4.20))

    def test_pin_timing(self):
        pins = {i:(k,entry) for label,i,k,entry in routes() if label == "pin"}
        self.assertEqual(pins[2][0], key("Ikoma Kenmaro", "The whole hall is counting! Even the horse is counting!"))
        self.assertEqual(pins[0][0], key("Ikoma Kenmaro", "Shoulders DOWN! Count, man, COUNT!"))
        for i in (0, 1, 3):
            self.assertNotIn(pins[i][1][0], (0, 2))

    def test_new_calls(self):
        rows = list(routes())
        for pack, count in COUNTS.items():
            changed = [entry for _, _, _, entry in rows if entry[0] == pack]
            self.assertEqual(len(changed), count)
            end = 0
            for _, offset, size in sorted(changed):
                self.assertEqual(offset, end)
                end += size
            self.assertEqual(end, (VO / f"voice{pack:02d}.pak").stat().st_size)


def engine(pins=False, pack=37):
    """Use the arena call table, real portraits, speaker lookup and normal-speed playback."""
    import playbot
    wanted = [(label, i, k) for label, i, k, entry in routes() if entry[0] == pack]
    assert len(wanted) == COUNTS[pack]
    if pins:
        pin = {i:k for label,i,k,_ in routes() if label == "pin"}
        # Direct long draw, repeated long draw, ordinary Oboro, then a repeat
        # of Oboro that would advance to the long call without the guard.
        wanted = [("pin", i, pin[j]) for i,j in [(2,0), (2,3), (1,1), (1,0)]]
    code = r'''
newthread().start(function(){
    local game = null;
    try{
        game = ::RTSumai(::rootview.findChild("stageui"), "sumai_bard");
        game.done = true; game.aiq = null;
        game.showPanel(false); game.readInput(); game.reset(); game.place(); game.calm(true);
        foreach(cue in ROWS){
            game.talkT = 0;
            if(cue[0] == "entrance") game.say("Ikoma Kenmaro", cue[1]);
            else game.talk(cue[0], cue[1]);
            local sp = game.talkSp, t0 = skGetTime();
            if(!sp) throw Exception("missing call " .. cue[2]);
            local began = false;
            do{
                sleep(12); game.soundStep(12);
                if(sp.isPlaying()) began = true;
                else if(began) break;
            }while(skGetTime(t0) < (cue[0] == "pin" ? 1900 : 5000));
            if(!began || sp.isPlaying()) throw Exception("incomplete call " .. cue[2]);
            ::Rokugan.voiceStop();
            printf("[BOOTH] complete %S %d\n", cue[2], skGetTime(t0));
            sleep(120);
        }
    }catch(ex){ printexception(ex); }
    if(game) game.close();
    ::rpgvar["G499"] = true;
});
'''.replace("ROWS", json.dumps(wanted))
    label = "sumai_booth_pin" if pins else ("sumai_booth" if pack == 37 else f"sumai_booth{pack}")
    budget = len(wanted) * 5 + 14
    with TemporaryDirectory() as folder:
        probe = Path(folder) / "booth.sk"
        probe.write_text(code, encoding="utf8")
        _, late = playbot.launch(label, "M511", 46, 33,
            ["wait 2300", "evalf " + str(probe), f"until G499 {budget * 1000}", "wait 500"],
            vars_="G491", lv="30", lead="P103", secs=budget+32, quiet=True, hidden=True,
            fast=False, extra=["hear"])
    log = (PROJECT.parents[2]/"_art/preview/bot"/label/"log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "Exception in thread" not in log
    keys = [k for _, _, k in wanted]
    assert re.findall(r"\[BOOTH\] complete (-?\d+)", log) == keys
    for what in ("SAY", "END"):
        assert re.findall("HEAR " + what + r" (-?\d+)", log) == keys
    assert "HEAR CUT" not in log and "HEAR SILENT" not in log
    print("All", len(wanted), "calls completed in the arena.")


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine("--pins" in sys.argv, int(sys.argv[sys.argv.index("--pack")+1]) if "--pack" in sys.argv else 37)
    else:
        unittest.main()
