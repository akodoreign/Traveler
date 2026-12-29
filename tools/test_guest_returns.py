"""Run with unittest, or --engine 1 (Takeo), 2 (Mai), 3 (Fujio), 7 (Goro) separately."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / '_tools/rpgcobo-tool/project'


class Capture:
    def talk(self, x, z, mdl, pages, **kwargs):
        self.pages = [block for reqs,block in pages]
        self.requirements = [reqs for reqs,block in pages]


class GuestReturns(unittest.TestCase):
    def test_generated_and_packaged_pages(self):
        import gen_maps as gm
        maps = json.loads((PROJECT/'data/map.json').read_bytes())
        total = pages = 0
        seigen = set()
        for mid, area in maps.items():
            for eid, event in area.get('event', {}).items():
                if 'will answer the Guest call.' not in str(event):
                    continue
                with self.subTest(area=mid, event=eid):
                    original = event['page']
                    packaged = [deepcopy(pg['cmdblock']) for pg in original]
                    available = [block[1]['cmdblocks'][0] for block in packaged]
                    n = available[0][1]['cmdblocks'][0][0]['rvar']
                    name = gm.GUESTS[n][1]
                    for cmds in available:
                        self.assertEqual(cmds[0]['name'],name)
                        # Acting directions are assigned after map generation.
                        cmds[0].pop('emo',None)
                    self.assertEqual(len(original),2 if n <= 5 else 1)
                    first = available[0][0]['text']
                    c = Capture()
                    if n <= 4:
                        extra = None
                        if n in (1,3):
                            activity = available[1][1]
                            self.assertEqual(activity['text0'],{1:'Race the yard again.',3:'Play Faces of the Court again.'}[n])
                            extra = activity['text0'], activity['cmdblocks'][0]
                        gm.guest_npc(c,0,0,n,[],first,available[1][0]['text'],extra=extra)
                    else:
                        near_inn = (mid,eid)==("M205","#13#")
                        gm.inn_guest(c,0,0,n,first,consume_check=near_inn)
                        if n == 5:
                            for block in packaged:
                                self.assertEqual(block[2:], [gm.script("::rpgstage.searchpush = 0;")] if near_inn else [])
                        self.assertIn({'lvar':'G232','op':'!=','rvar':n},event['reqs0'])
                    if n == 5:
                        seigen.add((mid,eid))
                        self.assertEqual(first.count(", boy."),1)
                        self.assertEqual(original[1]["reqs"], [gm.flag("G1321",False)])
                        visitor = deepcopy(packaged[0])
                        visitor[1]["cmdblocks"][0][0]["text"] = first.replace(", boy.",".")
                        self.assertEqual(packaged[1], visitor)
                    if n in (7,9):
                        # The party visibility pass copies the event gates onto the first page too.
                        self.assertEqual(original[0]['reqs'],event['reqs0'])
                        self.assertIn(gm.flag('G1343' if n==7 else 'G1351',False),event['reqs0'])
                    elif n <= 4:
                        self.assertIsNone(original[0].get("reqs"))
                        self.assertEqual(original[1]["reqs"], c.requirements[1] + event["reqs0"])
                    else:
                        self.assertEqual(c.requirements,[pg.get('reqs') for pg in original])
                    self.assertEqual(c.pages,packaged)
                    for pg in packaged:
                        absent = pg[1]['cmdblocks'][1]
                        self.assertFalse(any('G232' in str(z) for z in absent))
                        self.assertEqual(len(absent),2 if n in (1,3) else 1)
                    total += 1
                    pages += len(original)
        self.assertEqual(seigen, {("M202","#17#"),("M205","#13#"),("M220","#19#"),
                                  ("M221","#5#"),("M228","#11#")})
        self.assertEqual((total,pages),(30,39))


def engine(n):
    from unittest.mock import patch
    import playbot
    import re
    label='return_'+str(n)
    a,x,z,v,lead={1:('M536',56,18,'G233','P100'),2:('M541',108,21,'G234','P100'),
                  3:('M539',97,17,'G235','P100'),7:('M228',101,21,'G368,G303','P101')}[n]
    steps=['wait 1700','evalf ../../tools/test_guest_returns.sk','wait 1700','shot '+label+'_spent']
    if n in (1,3):
        steps+=['wait 6700','shot '+label+('_memory' if n==3 else '_race')]
    else:
        steps+=[f'wait {5500 if n==2 else 2500}','shot '+label+'_evicted']
    steps+=['until G499 125000','wait 1000','shot '+label+'_back']
    with patch.object(playbot,'start_pos',return_value=f'[{x/2},2.5,{z/2},0.0]'):
        _,late=playbot.launch(label,a,x,z,steps+['pos'],vars_=v,choice='0',lead=lead,lv='30',quiet=True,hidden=True,fast=False,extra=['clock 11','mini win','hear'],secs=160)
    log=(ROOT/'_art/preview/bot'/label/'log.txt').read_text(errors='replace')
    rows=re.findall(r'(?:\[GUEST\]|\[RT\] (?:HEAR|CHOICE|mini-game race|race:|MSG)).*',log)
    print(*rows,sep='\n',flush=True)

    assert 'BOT finished' in log and 'Exception in thread' not in log and not late and 'HEAR CUT ' not in log
    assert '[GUEST] done' in log and 'has no calls left.' in log
    if n==3:
        assert 'Play Faces of the Court again.' in log and 'mini-game memory result 1' in log
        assert 'memory valid=0 active=0 left=0 choice=0' in log
        assert 'memory reward=1 result=1' in log and 'will answer the Guest call.' not in log
    elif n==1:
        assert 'Race the yard again.' in log and 'mini-game race open' in log and 'race: round 1 over' in log
        assert 'race valid=0 active=0 left=0 choice=0' in log
    else:
        assert 'has left your company for good.' in log
        assert 'spent valid=0 active=0 left=0 choice=0' in log
        assert 'evicted valid=0 active=0 left=6 choice=0' in log
        assert f'available valid=1 active=1 left=6 choice={n}' in log
        assert log.count('CHOICE 0: Ask ')==1
        if n==2:
            assert 'spent_current valid=0 active=0 left=0 choice=2' in log
            assert 'current valid=1 active=1 left=6 choice=2' in log
        if n==7:
            assert 'party valid=0 active=1 left=6 choice=0' in log
            assert 'is already in your party.' in log


if __name__=='__main__':
    if '--engine' in sys.argv:
        engine(int(sys.argv[sys.argv.index('--engine')+1]))
    else:
        unittest.main()
