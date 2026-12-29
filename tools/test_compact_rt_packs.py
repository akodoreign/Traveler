import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zlib

import compact_rt_packs as compact
import rt_packs


class CompactionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.a = b"original mesh" * 17
        self.b = b"unchanged texture" * 21
        self.c = b"animation" * 20
        first = zlib.compress(self.a)
        third = zlib.compress(self.c)
        second = zlib.compress(self.b)
        # Shared offset (logical aliases), leading and internal dead bytes,
        # and an entirely dead shard. Unselected pack must remain identical.
        self.data = {
            "pack00000.pak": b"x" * 900 + first + b"y" * 1000 + third + b"z" * 400,
            "pack00001.pak": second,
            "pack00002.pak": b"obsolete" * 32,
        }
        entries = {
            "resource/native_test/a.mdl": ["pack00000.pak", 900, len(first), len(self.a), rt_packs.signed_crc(self.a)],
            "resource/native_test/a_alias.mdl": ["pack00000.pak", 900, len(first), len(self.a), rt_packs.signed_crc(self.a)],
            "resource/native_test/b.png": ["pack00001.pak", 0, len(second), len(self.b), rt_packs.signed_crc(self.b)],
            "resource/native_test/c.mot": ["pack00000.pak", 1900 + len(first), len(third), len(self.c), rt_packs.signed_crc(self.c)],
        }
        packs = {name: [len(data), rt_packs.digest(data)] for name, data in self.data.items()}
        identity = json.dumps({"entries": entries, "packs": packs},
                              sort_keys=True, separators=(",", ":")).encode()
        ident = "v" + rt_packs.digest(identity)[:24]
        self.index = {"format": 1, "generation": ident, "entries": entries, "packs": packs}
        self.source = self.root / ident
        self.source.mkdir()
        self.original_index = json.dumps(self.index, sort_keys=True).encode()
        (self.source / "active.json").write_bytes(self.original_index)
        for name, data in self.data.items():
            (self.source / name).write_bytes(data)
        rt_packs.verify(self.source, self.index)

    def read(self, folder, entry):
        pack, offset, length, _, _ = entry
        with (folder / pack).open("rb") as f:
            f.seek(offset)
            return f.read(length)

    def test_plan_counts_alias_once_and_drops_empty_shard(self):
        plan = compact.compact_plan(self.index)
        self.assertEqual(plan["reclaimed_bytes"], 2300 + 256)
        self.assertEqual(len(plan["selected_shards"]), 2)
        self.assertEqual(plan["replacement_pack_bytes"], len(zlib.compress(self.a)) + len(zlib.compress(self.c)))

    def test_build_preserves_every_logical_asset_and_untouched_shard(self):
        final = compact.build(self.source, self.root / "out")
        index, _ = rt_packs.generation_index(final)
        rt_packs.verify(final, index)
        self.assertEqual(set(index["entries"]), set(self.index["entries"]))
        for name, old in self.index["entries"].items():
            new = index["entries"][name]
            self.assertEqual(self.read(self.source, old), self.read(final, new))
            self.assertEqual(zlib.decompress(self.read(self.source, old)),
                             zlib.decompress(self.read(final, new)))
        self.assertEqual(index["entries"]["resource/native_test/a.mdl"],
                         index["entries"]["resource/native_test/a_alias.mdl"])
        self.assertEqual((final / "pack00001.pak").read_bytes(), self.data["pack00001.pak"])
        self.assertNotIn("pack00002.pak", index["packs"])
        self.assertEqual((self.source / "active.json").read_bytes(), self.original_index)
        for name, data in self.data.items():
            self.assertEqual((self.source / name).read_bytes(), data)

    def test_deterministic_build(self):
        one = compact.build(self.source, self.root / "out1")
        two = compact.build(self.source, self.root / "out2")
        self.assertEqual(one.name, two.name)
        self.assertEqual((one / "active.json").read_bytes(), (two / "active.json").read_bytes())

    def test_corrupt_input_never_publishes_output(self):
        (self.source / "pack00001.pak").write_bytes(b"corrupt")
        dest = self.root / "bad"
        with self.assertRaises(ValueError):
            compact.build(self.source, dest)
        self.assertFalse(dest.exists())

    def test_refuses_existing_output_and_invalid_threshold(self):
        with self.assertRaises(ValueError):
            compact.build(self.source, self.source)
        with self.assertRaises(ValueError):
            compact.compact_plan(self.index, 1.5)

    def test_reject_partial_overlap(self):
        index = json.loads(self.original_index)
        index["entries"]["resource/native_test/a_alias.mdl"][1] += 1
        with self.assertRaises(ValueError):
            compact.compact_plan(index)

    def test_verify_reads_each_shard_once(self):
        opened = []
        original = Path.open

        def count(path, *args, **kwargs):
            if path.suffix == ".pak":
                opened.append(path.name)
            return original(path, *args, **kwargs)

        with mock.patch.object(Path, "open", count):
            rt_packs.verify(self.source, self.index)
        self.assertCountEqual(opened, self.index["packs"].keys())

    def test_verify_checks_expected_asset_hashes_even_for_aliases(self):
        expected = {name: rt_packs.digest(zlib.decompress(self.read(self.source, entry)))
                    for name, entry in self.index["entries"].items()}
        rt_packs.verify(self.source, self.index, expected)
        expected["resource/native_test/a_alias.mdl"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "Staged asset differs"):
            rt_packs.verify(self.source, self.index, expected)

    def test_cli_plan_does_not_write(self):
        before = set(self.root.iterdir())
        result = subprocess.run([sys.executable, str(Path(compact.__file__)), str(self.source)],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)["reclaimed_bytes"], 2556)
        self.assertEqual(set(self.root.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
