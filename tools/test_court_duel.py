"""Run the Winter Court hearing in a disposable laptop-mode game."""
from pathlib import Path
import sys
import playbot

def duel(case):
    name = 'court_' + case
    shrine = case in ('full', 'room', 'present', 'eight')
    sachiko = case in ('sachiko', 'full')
    recruiting = case in ('room', 'full')
    flags = 'G100,G101,G054,G200,G201,G210,G608,G607,G293=7,G294=3' + (',G208' if sachiko else '')
    party = 'P132,P123,' + ('P120' if sachiko else 'P124')
    if case == 'eight':
        flags += ',G1363,G208'
        party = 'P106,P101,P107,P102,P103,P104,P105'
    if shrine:
        flags = flags.replace('G210', 'G209')
    start = ('M147', 65, 10) if shrine else ('M504', 52, 48)
    steps = ['untilmap M148 245000', 'wait 1500', 'vars G229 G210 G211 G608 G230 G293 G294 G224 G1227',
             'evalf ' + str(Path(__file__).resolve().with_suffix('.sk')), 'pos', 'shot ' + name + '_after']
    _, late = playbot._launch(name, *start, steps, vars_=flags, lead='P100', lv='39',
                              choice='0', party='P132,P123' if case == 'room' else party, extra=['tank'], quiet=True, hidden=True,
                              laptop=True, secs=286)
    log = (Path(__file__).resolve().parents[1]/'_art/preview/bot'/name/'log.txt').read_text(errors='replace')
    assert not late and 'BOT finished' in log and 'BOT reached M148' in log
    assert all(x not in log for x in ['compile error','BOT threw ','Exception in thread','party full (','AN ERROR'])
    if shrine:
        assert 'BOT var G229 = true' in log and 'BOT var G210 = true' in log
        assert log.count('[RT] MSG : Isawa Michio joins the party.') == int(recruiting)
        assert log.count('[RT] join Isawa Michio LV39 ') == int(recruiting)
    if case == 'full':
        party = party.replace('P132', 'P124')
        assert log.index("Company! Then I'll wait at the next inn") < log.index("Isawa Michio joins the party.")
    roster = ['P100', *party.split(',')]
    assert log.count("Following the grey mud: down past the sake barrels") == 1
    assert log.count("The Champion has his culprit. The mud doesn't care.") == 1
    assert log.index('solo fight over:') < log.index('Following the grey mud:') < log.index('[COURT]')
    assert log.count('solo fight P100: companions sit out') == 1
    assert log.count(f'solo fight over: {len(roster)} members back') == 1
    turns = [line for line in log.splitlines() if '[RT] order now:' in line]
    assert turns and all('Hiruma Natsuko' in line and 'Shiba Noboru' in line and line.count('>') == 2
                         for line in turns), turns
    expected = ','.join(roster + ['-'] * (8 - len(roster)))
    assert f'[COURT] {expected} snapshot=0' in log
    for k,v in [('G211',1),('G608','false' if case == 'full' else 'true'),('G230','true'),('G293',7),('G294',3),('G224','true'),('G1227',231)]:
        assert f'BOT var {k} = {v}\n' in log
    print(case, 'solo duel, party, hireling and cellar return passed')

if __name__ == '__main__':
    cases = ('sachiko', 'michio', 'full', 'room', 'present', 'eight')
    for variant in sys.argv[1:] or cases:
        assert variant in cases
        duel(variant)
