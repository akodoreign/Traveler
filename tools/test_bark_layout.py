"""Check battle prose coverage. --native emits the full native probe to stdout."""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parent
PLUGIN = ROOT.parent / "_tools/rpgcobo-tool/project/plugin/rokugan"
BARK = re.compile(r'\.bark\(\s*"[^"]+",[^,]+,\s*("(?:\\.|[^"\\])+")\s*\)')
POP = re.compile(r'\.pop\(\s*[^,]+,\s*("(?:\\.|[^"\\])+")\s*[,)]')


def candidates():
    """One entry per literal long line at its call site, including repeated lines."""
    for path in sorted(PLUGIN.glob("*.sk")):
        for number, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
            code = line.split("//")[0]
            for pattern in (BARK, POP):
                for match in pattern.finditer(code):
                    text = json.loads(match[1])
                    if len(text) >= 40:
                        yield path.name, number, text


def full_probe():
    source = (ROOT / "test_bark_layout.sk").read_text(encoding="utf8")
    hook = "foreach( i, text in words ){"
    assert source.count(hook) == 1
    extra = [text for _, _, text in candidates()]
    return source.replace(hook, "foreach( line in " + json.dumps(extra, indent=1) +
                          " ) words.append( line );\n" + hook)


class BarkLayout(unittest.TestCase):
    def test_spoken_lines(self):
        cases = list(candidates())
        self.assertGreaterEqual(len(cases), 67)
        probe = full_probe()
        for name, number, text in cases:
            with self.subTest(name=name, line=number):
                self.assertIn(json.dumps(text), probe)
                self.assertIn(" ", text)
                self.assertIn(text[-1], ".!?)-")
                self.assertRegex(text, "[a-z.]")
                self.assertFalse(text.startswith("NEXT: "))

    def test_only_unplaced_native_popups(self):
        chara = (PLUGIN / "RokuganNativeChara.sk").read_text(encoding="utf8")
        popup = chara.split("function popupDamage(", 1)[1].split("v.addUpdateFunc(", 1)[0]
        sites = [popup.index("super.popupDamage"), popup.index("createPopDamageView")]
        for route in ("trace", "resource", "song", "oath", "bark"):
            sites.append(popup.index("::Rokugan." + route + "Layout("))
        self.assertEqual(sites, sorted(sites))
        self.assertIn('if( !place && ::Rokugan["barkLayout"] )', popup)


if __name__ == "__main__":
    if sys.argv[1:] == ["--native"]:
        print(full_probe())
    else:
        unittest.main()
