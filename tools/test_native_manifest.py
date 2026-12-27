"""Guard the installed release against stale loose assets overriding pack metadata."""
from hashlib import sha256
import json
from pathlib import Path
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "_tools/rpgcobo-tool/project/"


class NativeManifestTests(unittest.TestCase):
    def test_active_index_matches_pack_generation(self):
        # The updater checks the manifest CRC, but the extractor also verifies
        # the complete entry table. Give loose overrides their own model names.
        index = json.loads((ROOT / PROJECT / "rtpacks/active.json").read_bytes())
        contents = {key: index[key] for key in ("entries", "packs")}
        raw = json.dumps(contents, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(index["generation"], "v" + sha256(raw).hexdigest()[:24])

    def test_shipped_manifest(self):
        files = json.loads((ROOT/"rt_manifest.json").read_bytes())["files"]
        key = PROJECT+"rtpacks/active.json"
        raw = (ROOT/key).read_bytes()
        crc = zlib.crc32(raw)
        self.assertEqual(files[key],[str(crc if crc<2**31 else crc-2**32),len(raw)])
        index = json.loads(raw)
        folder = PROJECT+"rtpacks/"+index["generation"]+"/"
        for pack,(size,_) in index["packs"].items():
            self.assertEqual(files[folder+pack][1],size,pack)
        for asset,(pack,offset,length,size,crc) in index["entries"].items():
            self.assertLessEqual(offset+length,index["packs"][pack][0],asset)
            path = PROJECT+asset
            if path in files:
                self.assertEqual(files[path],[crc,size],"Updater will reject "+path)


if __name__=="__main__":
    unittest.main()
