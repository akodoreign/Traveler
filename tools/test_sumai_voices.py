"""Verify every selectable ringside call against the shipped English audio."""
from pathlib import Path
import json
import re
import unittest

from pack_voices import key


PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"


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
                if pack == 36:
                    header = clip[:64].index(b"\x01vorbis")
                    # The next contested pin cue starts at 1900 ms.
                    rate = int.from_bytes(clip[header+12:header+16], "little")
                    end = clip.rindex(b"OggS")
                    samples = int.from_bytes(clip[end+6:end+14], "little")
                    self.assertGreater(rate, 0)
                    self.assertGreater(samples, 0)
                    self.assertLessEqual(samples/rate, 1.90 if text == "Hook the leg. HOOK the leg." else 4.20)


if __name__ == "__main__":
    unittest.main()
