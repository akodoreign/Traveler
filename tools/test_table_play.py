"""Run from the repository with python tools/test_table_play.py. Requires an idle game and no connected controller."""
from pathlib import Path
import os

import playbot


def main():
    repo = Path(__file__).resolve().parents[1]
    os.chdir(repo)
    name = 'tableplay'
    probe = repo / 'tools/test_table_play.sk'
    steps = ['evalf ' + str(probe), 'until G499 65000']
    playbot.launch(name, 'M511', *playbot.block('M511', 32, 32), steps,
                   lead='P103', lv='20', vars_='G000', secs=93, fast=True,
                   quiet=True, extra=['fakepad 1'], hidden=True)
    out = repo / '_art/preview/bot' / name
    lines = (out / 'log.txt').read_text(errors='replace').splitlines()
    errors = ('Exception in thread', 'narrated outcome', 'no 3D stage', '[TABLETEST] FAIL')
    for line in lines:
        if '[TABLETEST]' in line or any(err in line for err in errors):
            print(line[:200])
    passes = {line.split()[-1] for line in lines if '[TABLETEST] PASS' in line}
    assert passes == {'memory', 'ink', 'go', 'kitsuki', 'rings'} and any('BOT finished' in line for line in lines)
    assert not any(err in line for line in lines for err in errors)


if __name__ == '__main__':
    main()
