"""tutorial_lines.py : Yosai's lesson as lines for the voice recorder (JSON rows on stdout)."""
import json, os, re

from build_tutorial import FARMER, FARMER_LINES, RONIN_LINES

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_tools", "rpgcobo-tool", "project", "plugin", "rokugan", "RokuganTutorialData.sk")
FEEL = {"Oh! A new": "happy", "Behold!": "happy", "He can't stand": "happy", "That's going": "happy", "Suki!": "happy", "Ha! I felt": "happy", "He's drawing": "surprised", "Look at him go": "happy", "Who's hungry": "happy", "Right in": "happy", "Ooh, his": "happy", "Again!": "happy"}


def rows():
    with open(P, encoding="utf-8") as source:
        for text in dict.fromkeys(re.findall(r'\bsay = "(.*?)"(?=,| \})', source.read())):
            emo = next((e for start, e in FEEL.items() if text.startswith(start)), None)
            yield {"name": "Togashi Yosai", "voice": "yosai", "emo": emo, "text": text, "say": text}
    for name, voice, lines in ((FARMER, "m_old_a", FARMER_LINES), ("Ronin Yojimbo", "m_soldier_b", RONIN_LINES)):
        for text in lines:
            yield {"name": name, "voice": voice, "emo": None, "text": text, "say": text}


if __name__ == "__main__":
    for row in rows():
        print(json.dumps(row, ensure_ascii=False))
