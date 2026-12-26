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
PACK = 37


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


class SumaiVoices(unittest.TestCase):
    def test_booth(self):
        source = (PROJECT / "plugin/rokugan/RokuganSumai.sk").read_text("utf8")
        booth = source.split("local TALK = {", 1)[1].split("};", 1)[0]
        names = dict(re.findall(r'\b([KM]) = "([^"]+)"', source))
        self.assertEqual(names, {"K": "Ikoma Kenmaro", "M": "Matsu Oboro"})
        calls = re.findall(r'\[([KM]), "([^"]+)"\]', booth)
        self.assertEqual(len(calls), len(re.findall(r'\[\s*[KM]\s*,', booth)))
        self.assertGreaterEqual(len(calls), 130)
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        owners = {}
        for who, text in calls:
            with self.subTest(speaker=who, text=text):
                pack, offset, size = index[str(key(names[who], text))]
                self.assertGreaterEqual(offset, 0)
                self.assertGreater(size, 100)
                with (VO / f"voice{pack:02d}.pak").open("rb") as f:
                    f.seek(offset)
                    clip = f.read(size)
                self.assertEqual(len(clip), size)
                self.assertTrue(clip.startswith(b"OggS"))
                self.assertEqual(owners.setdefault((pack, offset), who), who)
                if pack in (36, PACK):
                    header = clip[:64].index(b"\x01vorbis")
                    # The next contested pin cue starts at 1900 ms.
                    rate = int.from_bytes(clip[header+12:header+16], "little")
                    end = clip.rindex(b"OggS")
                    samples = int.from_bytes(clip[end+6:end+14], "little")
                    self.assertGreater(rate, 0)
                    self.assertGreater(samples, 0)
                    self.assertLessEqual(samples/rate, 1.90 if text == "Hook the leg. HOOK the leg." else 4.20)

    def test_new_calls(self):
        rows = list(routes())
        changed = [(label, entry) for label, _, _, entry in rows if entry[0] == PACK]
        self.assertEqual(len(changed), 18)
        end = 0
        with (VO / f"voice{PACK:02d}.pak").open("rb") as f:
            for label, (_, offset, size) in sorted(changed, key=lambda r: r[1][1]):
                self.assertEqual(offset, end)
                clip = f.read(size)
                header = clip[:64].index(b"\x01vorbis")
                rate = int.from_bytes(clip[header+12:header+16], "little")
                tail = clip.rindex(b"OggS")
                samples = int.from_bytes(clip[tail+6:tail+14], "little")
                self.assertLessEqual(samples/rate, 1.90 if label == "pin" else 4.20)
                end += size
            self.assertFalse(f.read(1))


def engine():
    """Use the arena call table, real portraits, speaker lookup and normal-speed playback."""
    import playbot
    wanted = [(label, i, k) for label, i, k, entry in routes() if entry[0] == PACK]
    assert len(wanted) == 18
    code = r'''
newthread().start(function(){
    local game = null;
    try{
        game = ::RTSumai(::rootview.findChild("stageui"), "sumai_bard");
        game.done = true; game.aiq = null;
        game.showPanel(false); game.readInput(); game.reset(); game.place(); game.calm(true);
        foreach(cue in ROWS){
            game.talkT = 0;
            game.talk(cue[0], cue[1]);
            local sp = game.talkSp, t0 = skGetTime();
            if(!sp) throw Exception("missing call " .. cue[2]);
            local began = false;
            do{
                sleep(25); game.soundStep(25);
                if(sp.isPlaying()) began = true;
                else if(began) break;
            }while(skGetTime(t0) < 5000);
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
    label = "sumai_booth"
    with TemporaryDirectory() as folder:
        probe = Path(folder) / "booth.sk"
        probe.write_text(code, encoding="utf8")
        _, late = playbot.launch(label, "M511", 46, 33,
            ["wait 2300", "evalf " + str(probe), "until G499 104000", "wait 500"],
            vars_="G491", lv="30", lead="P103", secs=135, quiet=True, hidden=True,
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
        engine()
    else:
        unittest.main()
