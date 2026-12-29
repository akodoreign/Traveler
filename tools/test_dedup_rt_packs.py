"""Verify exact compressed-stream deduplication before any real pack release."""
import json
from pathlib import Path
import tempfile
import unittest
import zlib

import compact_rt_packs as compact
import rt_packs


class DedupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def make(self, files, entries):
        packs = {n: [len(data), rt_packs.digest(data)] for n, data in files.items()}
        identity = json.dumps({"entries": entries, "packs": packs},
                              sort_keys=True, separators=(",", ":")).encode()
        gen = "v" + rt_packs.digest(identity)[:24]
        index = {"format": 1, "generation": gen, "packs": packs, "entries": entries}
        source = self.root / gen
        source.mkdir()
        for name, data in files.items():
            (source / name).write_bytes(data)
        (source / "active.json").write_text(json.dumps(index), encoding="utf-8")
        return source, index

    def fixture(self):
        common = b"identical texture" * 150
        other = b"unique model" * 90
        a, b = zlib.compress(common), zlib.compress(other)
        files = {"pack00000.pak": a+b, "pack00001.pak": b"x"*200+a+a+b}
        def entry(pack, offset, data, raw):
            return [pack, offset, len(data), len(raw), rt_packs.signed_crc(raw)]
        names = {
            "resource/native_test/keep.png": entry("pack00000.pak", 0, a, common),
            "resource/native_test/keep.mdl": entry("pack00000.pak", len(a), b, other),
            "resource/native_test/duplicate.png": entry("pack00001.pak", 200, a, common),
            "resource/native_test/alias.png": entry("pack00001.pak", 200, a, common),
            "resource/native_test/another.png": entry("pack00001.pak", 200+len(a), a, common),
            "resource/native_test/duplicate.mdl": entry("pack00001.pak", 200+2*len(a), b, other),
        }
        return (*self.make(files, names), len(a), len(b))

    def payload(self, folder, entry):
        pack, offset, length, _, _ = entry
        with (folder/pack).open("rb") as stream:
            stream.seek(offset)
            return stream.read(length)

    def test_dedup_counts_physical_ranges_not_alias_names(self):
        src, idx, a, b = self.fixture()
        aliased, stats = compact.deduplicate_index(src, idx)
        self.assertEqual(stats, {"duplicate_groups": 2, "relocated_paths": 4,
                                 "duplicate_bytes": 2*a+b})
        plan = compact.compact_plan(aliased, 0)
        self.assertEqual(plan["reclaimed_bytes"], 200+2*a+b)
        self.assertEqual(plan["replacement_pack_bytes"], 0)
        self.assertEqual(idx["entries"]["resource/native_test/duplicate.png"][0], "pack00001.pak")

    def test_build_uses_same_asset_bytes_keeps_paths_and_untouched_pack(self):
        src, idx, a, b = self.fixture()
        dest = compact.build(src, self.root/"out", 0, deduplicate=True)
        result, _ = rt_packs.generation_index(dest)
        rt_packs.verify(dest, result)
        self.assertEqual(set(result["entries"]), set(idx["entries"]))
        for name, entry in idx["entries"].items():
            self.assertEqual(self.payload(src, entry),
                             self.payload(dest, result["entries"][name]))
        self.assertEqual(result["packs"]["pack00000.pak"], idx["packs"]["pack00000.pak"])
        self.assertNotIn("pack00001.pak", result["packs"])
        self.assertTrue((src/"pack00001.pak").exists())
        self.assertEqual(json.loads((src/"active.json").read_text()), idx)

    def test_equal_size_crc_candidates_still_require_identical_bytes(self):
        # Intentionally colliding metadata, NOT a valid source for a build.
        raw1, raw2 = b"a"*64, b"b"*64
        a,b = zlib.compress(raw1), zlib.compress(raw2)
        self.assertEqual(len(a),len(b))
        crc = rt_packs.signed_crc(raw1)
        idx_entries = {"resource/native_test/a.png": ["pack00000.pak",0,len(a),64,crc],
                       "resource/native_test/b.png": ["pack00000.pak",len(a),len(b),64,crc]}
        src,idx = self.make({"pack00000.pak":a+b},idx_entries)
        result,stats=compact.deduplicate_index(src,idx)
        self.assertEqual(result,idx)
        self.assertEqual(stats["duplicate_bytes"],0)
        with self.assertRaises(ValueError):
            compact.build(src,self.root/"bad",0,deduplicate=True)
        self.assertFalse((self.root/"bad").exists())

    def test_corrupt_candidate_shard_rejected_even_in_plan(self):
        src,idx,_,_=self.fixture()
        file=src/"pack00001.pak"
        data=file.read_bytes()
        file.write_bytes(b"!" + data[1:])
        with self.assertRaisesRegex(ValueError,"checksum"):
            compact.deduplicate_index(src,idx)


if __name__ == "__main__":
    unittest.main()
