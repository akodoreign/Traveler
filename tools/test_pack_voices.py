"""Exercise the incremental packer on tiny throwaway fixtures, without game data."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pack_voices as pack


class TestVoicePacks(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name)
        self.out = self.src / "voice_en"
        self.vox = self.src / "out_vox"
        self.out.mkdir()
        self.vox.mkdir()
        self.label = "Gate watch"
        self.index = self.out / "index.json"
        self.doc = {"lines": {
            self.line("Old key"): [0, 0, 4],
            self.line("Morning"): [2, 0, 5],
            self.line("Evening"): [2, 5, 5],
            self.line("Return"): [77, 3, 4],
        }, "language": "en"}
        self.index.write_text(json.dumps(self.doc), encoding="utf8")
        (self.out / "voice00.pak").write_bytes(b"old!")
        (self.out / "voice02.pak").write_bytes(b"firstlater")
        (self.out / "voice77.pak").write_bytes(b"...home")
        self.before = self.files()

    def line(self, text):
        return pack.key(self.label, text)

    def files(self):
        return {f.name: f.read_bytes() for f in self.out.iterdir()}

    def build(self, rows, *options):
        with (self.src / "spoken.jsonl").open("w", encoding="utf8") as stream:
            for text, clip, audio in rows:
                record = dict(name=self.label, text=text, voice="gate", id=clip)
                stream.write(json.dumps(record) + "\n")
                if audio is not None:
                    (self.vox / (clip + ".ogg")).write_bytes(audio)
        console = io.StringIO()
        with patch.object(pack, "OUT", str(self.out)), \
                patch.object(sys, "argv", ["pack_voices.py", str(self.src), *options]), \
                redirect_stdout(console):
            pack.main()
        self.result = console.getvalue()
        return json.loads(self.index.read_bytes())

    def test_increment_keeps_omitted_and_unavailable_lines(self):
        rows = [("Return", "a", b"home"), ("Evening", "b", b"early"),
                ("Morning", "c", None), ("New name", "d", b"next")]
        expected = self.doc["lines"].copy()
        expected.update({self.line("Evening"): [78, 0, 5], self.line("New name"): [78, 5, 4]})
        self.assertEqual(self.build(rows), {"lines": expected, "language": "en"})
        self.assertIn("5 lines in 4 packs", self.result)
        self.assertEqual((self.out / "voice78.pak").read_bytes(), b"earlynext")
        for name, data in self.before.items():
            if name.endswith(".pak"):
                self.assertEqual((self.out / name).read_bytes(), data)
        snapshot = self.files()
        self.build(rows)
        self.assertEqual(self.files(), snapshot)

    def test_unchanged_sparse_entry_and_empty_batch_are_byte_exact(self):
        self.build([("Return", "last", b"home"), ("Evening", "same", b"later")])
        self.assertEqual(self.files(), self.before)
        self.build([])
        self.assertEqual(self.files(), self.before)

    def test_unreferenced_pack_still_occupies_its_number(self):
        (self.out / "voice99.pak").write_bytes(b"reserved")
        with patch.object(pack, "LIMIT", 5):
            result = self.build([("A", "a", b"apple"), ("B", "b", b"pear"), ("C", "b", b"pear")])
        self.assertEqual((self.out / "voice99.pak").read_bytes(), b"reserved")
        self.assertEqual(result["lines"][self.line("A")], [100, 0, 5])
        self.assertEqual(result["lines"][self.line("B")], [101, 0, 4])
        self.assertEqual(result["lines"][self.line("C")], [101, 0, 4])
        snapshot = self.files()
        self.build([("A", "a", b"apple"), ("C", "b", b"pear")])
        self.assertEqual(self.files(), snapshot)

    def test_bad_reference_stops_before_writing(self):
        for invalid in ([1, 0, 4], [2, 6, 5], [77, -1, 2]):
            with self.subTest(entry=invalid):
                self.doc["lines"][self.line("Return")] = invalid
                self.index.write_text(json.dumps(self.doc), encoding="utf8")
                snapshot = self.files()
                with self.assertRaisesRegex(ValueError, "Missing or invalid"):
                    self.build([("Changed", "new", b"hello")])
                self.assertEqual(self.files(), snapshot)

    def test_only_explicit_rebuild_replaces_everything(self):
        self.index.unlink()
        result = self.build([("New", "fresh", b"new")], "--all")
        self.assertEqual(result, {"lines": {self.line("New"): [0, 0, 3]}})
        self.assertEqual(set(self.files()), {"voice00.pak", "index.json"})
        self.assertEqual((self.out / "voice00.pak").read_bytes(), b"new")

    def test_missing_index_stops_a_partial_export(self):
        self.index.unlink()
        snapshot = self.files()
        with self.assertRaisesRegex(FileNotFoundError, "index.json"):
            self.build([("New", "fresh", b"new")])
        self.assertEqual(self.files(), snapshot)

    def test_first_increment_on_an_empty_directory(self):
        self.out = self.src / "new-packs"
        self.index = self.out / "index.json"
        result = self.build([("First", "fresh", b"audio")])
        self.assertEqual(result, {"lines": {self.line("First"): [0, 0, 5]}})
        self.assertEqual((self.out / "voice00.pak").read_bytes(), b"audio")

    def test_empty_or_oversized_clip_does_not_replace_an_old_take(self):
        with patch.object(pack, "LIMIT", 5):
            for audio in (b"", b"too large"):
                with self.subTest(audio=audio):
                    with self.assertRaisesRegex(ValueError, "Invalid size"):
                        self.build([("Return", "same-actor", audio)])
                    self.assertEqual(self.files(), self.before)

    def test_unexpected_output_collision_keeps_the_original_index(self):
        real_open = open

        def collision(path, mode="r", *args, **kwargs):
            if mode == "xb":
                Path(path).write_bytes(b"other recording")
            return real_open(path, mode, *args, **kwargs)

        with patch.object(pack, "open", collision, create=True):
            with self.assertRaises(FileExistsError):
                self.build([("New", "fresh", b"new")])
        self.assertEqual(self.index.read_bytes(), self.before["index.json"])
        self.assertEqual((self.out / "voice78.pak").read_bytes(), b"other recording")


if __name__ == "__main__":
    unittest.main()
