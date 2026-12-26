"""Run the Winter Court hearing in a disposable laptop-mode game."""
from pathlib import Path
import sys
import playbot

def duel(case):
    name = 'court_' + case
    sachiko = case == 'sachiko'
    flags = 'G100,G101,G054,G200,G201,G210,G608,G607,G293=7,G294=3' + (',G208' if sachiko else '')
    party = 'P132,P123,' + ('P120' if sachiko else 'P124')
    steps = ['untilmap M148 81000', 'wait 1500', 'vars G211 G608 G230 G293 G294',
             'evalf ../../tools/test_court_duel.sk', 'pos', 'shot ' + name + '_after']
    _, late = playbot._launch(name, 'M504', 52, 48, steps, vars_=flags, lead='P100', lv='39',
                              choice='0', party=party, extra=['tank'], quiet=True, hidden=True,
                              laptop=True, secs=125)
    log = (Path(__file__).resolve().parents[1]/'_art/preview/bot'/name/'log.txt').read_text(errors='replace')
    assert not late and 'BOT finished' in log and 'BOT reached M148' in log
    assert all(x not in log for x in ['compile error',' threw ','Exception in thread','party full'])
    assert 'solo fight P100: companions sit out' in log and 'solo fight over: 4 members back' in log
    turns = [line for line in log.splitlines() if '[RT] order now:' in line]
    assert turns and all('Hiruma Natsuko' in line and 'Shiba Noboru' in line and line.count('>') == 2
                         for line in turns), turns
    assert '[COURT] P100,' + party + ',-,-,-,- snapshot=0' in log
    for k,v in [('G211',1),('G608','true'),('G230','true'),('G293',7),('G294',3)]:
        assert f'BOT var {k} = {v}\n' in log
    print(case, 'solo duel, party, hireling and cellar return passed')

if __name__ == '__main__':
    for variant in sys.argv[1:] or ['sachiko','michio']:
        assert variant in ('sachiko','michio')
        duel(variant)
