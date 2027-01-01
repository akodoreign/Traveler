"""Check the fitted head, clothing and speech against the active game resources."""
import json
from pathlib import Path
import struct
import unittest
import zlib

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
HUMAN = "resource/native_human/"
CLOTH = "resource/native_tailoring/"
VOICE = PROJECT / "resource/voice_en"


def read(name):
    return json.loads((PROJECT / name).read_bytes())


class PortraitTest(unittest.TestCase):
    actor = "trav_natsuko"
    min_tracks = 272

    @classmethod
    def setUpClass(cls):
        cls.index = read("rtpacks/active.json")
        cls.tailor = read(CLOTH + "index.json")
        cls.face = read(HUMAN + "index.json")[cls.actor]["face"]

    def packed(self, name):
        pack, offset, length, size, crc = self.index["entries"][name]
        with (PROJECT / "rtpacks" / self.index["generation"] / pack).open("rb") as stream:
            stream.seek(offset)
            data = zlib.decompress(stream.read(length))
        self.assertEqual(len(data), size, name)
        self.assertEqual(zlib.crc32(data), int(crc) & 0xffffffff, name)
        return data

    def test_face_variants_match_expression_stream(self):
        stream = (PROJECT / HUMAN / "expressions" / (self.actor + ".fce")).read_bytes()
        self.assertEqual(stream[:4], b"FCE2")
        n, = struct.unpack_from(">I", stream, 4)
        faces = read(CLOTH + "index.json")["hatFits"][self.face]["faces"]
        self.assertTrue({"A110", "A160", "A102", "A103", "A113", "A170", "A171"} <= faces.keys())
        sizes = []
        for name in {self.face, self.face + "_ring", *faces.values()}:
            self.assertTrue(name.startswith(self.face))
            data = self.packed(HUMAN + name + ".mdl")
            self.assertEqual(data[:4], b"SMDL")
            sizes.append(struct.unpack_from(">I", data, 24)[0])
        self.assertCountEqual(sizes, struct.unpack_from(f">{n}I", stream, 8))
        offset = 8 + 4*n
        count, = struct.unpack_from(">I", stream, offset)
        self.assertEqual(count, 19)
        offset += 4
        for _ in range(count):
            runs, = struct.unpack_from(">I", stream, offset)
            self.assertTrue(1 <= runs <= 8192)
            offset += 4
            for _ in range(runs):
                start, amount = struct.unpack_from(">II", stream, offset)
                self.assertTrue(amount and start + amount <= min(sizes))
                offset += 8 + 12*amount
        self.assertEqual(offset, len(stream))

    def test_wearer_specific_wraps_and_armor(self):
        fit = self.tailor["hatFits"][self.face]
        for item in ("A143", "A172"):
            name = fit[item]
            self.assertTrue(name.startswith(self.actor + "_"), item)
            self.assertEqual(self.packed(CLOTH + name + ".mdl")[:4], b"SMDL")
        outfit = self.tailor["defaults"][self.actor]
        self.assertEqual(outfit["starterItem"], "A173")
        for part in ("mesh", "knees"):
            self.assertEqual(self.packed(CLOTH + outfit[part] + ".mdl")[:4], b"SMDL")
        mask = PROJECT / HUMAN / "under" / (outfit["mesh"] + "~shared_female.tri")
        self.assertGreater(mask.stat().st_size, 0)

    def test_mouth_tracks_match_recorded_duration(self):
        # Every 40 ms of voice, including a partial last frame, gets one aperture.
        lines = read(VOICE / "index.json")["lines"]
        tracks = read(HUMAN + "expressions/" + self.actor + "_speech.json")
        self.assertGreaterEqual(len(tracks), self.min_tracks)
        for key, track in tracks.items():
            with self.subTest(key=key):
                self.assertTrue(track and set(track) <= set("0123"))
                number, start, length = lines[key]
                with (VOICE / f"voice{number:02}.pak").open("rb") as stream:
                    stream.seek(start)
                    ogg = stream.read(length)
                self.assertEqual(len(ogg), length)
                self.assertTrue(ogg.startswith(b"OggS"))
                rate, = struct.unpack_from("<I", ogg, ogg.index(b"\x01vorbis") + 12)
                samples, = struct.unpack_from("<Q", ogg, ogg.rindex(b"OggS") + 6)
                self.assertEqual(len(track), (samples*25 + rate - 1)//rate,
                                 "Regenerate the mouth track for the changed recording")


class RenseiPortraitTest(PortraitTest):
    actor = "trav_rensei"
    min_tracks = 172

    def test_wearer_specific_wraps_and_armor(self):
        fit = self.tailor["hatFits"][self.face]
        for item in ("A143", "A172"):
            name = fit[item]
            self.assertTrue(name.startswith(self.actor + "_"), item)
            self.assertEqual(self.packed(CLOTH + name + ".mdl")[:4], b"SMDL")
        for item in ("A145", "A146", "A151"):
            part = CLOTH + self.actor + "_" + item + "_decal"
            self.assertEqual(self.packed(part + ".mdl")[:4], b"SMDL")
            self.assertTrue(self.packed(part + ".pm"))
        outfit = self.tailor["defaults"][self.actor]
        self.assertEqual(outfit["starterItem"], "A100")
        for key, name in ((outfit["mesh"], "L_rensei"), ("trav_rensei_kabuki", "L_rensei_kabuki")):
            self.assertEqual(self.tailor["sewn"][key]["ronin"]["m"][0][0], name)
            self.assertEqual(self.packed(CLOTH + name + ".mdl")[:4], b"SMDL")
        self.assertEqual(self.packed(HUMAN + "trav_rensei_male_kit_body.mdl")[:4], b"SMDL")
        mask = PROJECT / HUMAN / "under/L_rensei~trav_rensei_male_kit_body.tri"
        self.assertGreater(mask.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
