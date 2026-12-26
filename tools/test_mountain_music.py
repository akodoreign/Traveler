"""Walk across the cedar pass at night in an isolated, sound-enabled game.

Run python tools/test_mountain_music.py. G1099 opens the actual exit to the
ice ledges. Check the music and environmental loop before and after the exit.
"""
from pathlib import Path
import tempfile


def main():
    import playbot
    name='mountain_music'
    with tempfile.TemporaryDirectory() as tmp:
        def script(label,body):
            p=Path(tmp)/(label+'.sk')
            p.write_text(body,encoding='utf8')
            return 'evalf '+str(p)
        start=script('start',r'''
    local original=::playSound;
    ::wind <- [];
    ::playSound = function(id, params=null){
        local sp=original(id,params);
        if(id=="SE317") ::wind.append(sp);
        return sp;
    };
    ::snow <- function(tag){
        local active=0, gain=0.0;
        foreach(sp in ::wind) if(sp && sp.isPlaying()){ active++; gain=sp.gain; }
        printf("[PASS] %s %s %s %d %.3f %d\n",tag,::rpgstage.mapid,::getBGMID(),active,gain,::wind.len());
        if(tag=="night"){
            local road={mapid="M432"};
            printf("[CUES] %s %s %s %s %s\n",
                ::RPGMain._nextbgmid({dest=road}),
                ::RPGMain._nextbgmid({dest=road,bgmid="MU141"}),
                ::RPGMain._nextbgmid({dest=road,bgmid="MU110"}),
                ::RPGMain._nextbgmid({dest=road,bgmid=null}),
                ::RPGMain._nextbgmid({dest={mapid="M120"}}));
        }
    };
    ''')
        def read(tag,t=0):
            settime=('::Rokugan.clock.setTotal('+str(t)+'); ::Rokugan.clock.check(); sleep(3700);' if t else '')
            return script(tag,settime+' ::snow("'+tag+'");')
        steps=['wait 1300',start,'warp M431 153 25','untilmap M431 14000','wait 2200',read('day'),read('night',20.3),
            'goto 160 25 5000','untilmap M432 12000','wait 2900',read('ledge'),read('dawn',30.02),
            'warp M120 15 12','untilmap M120 11000','wait 1500',read('inn'),'wait 450']
        _,late=playbot.launch(name,'M120',15,12,steps,lead='P104',lv='80',vars_='G1099',quiet=True,hidden=True,fast=False,secs=100,extra=['clock 15.5'])
    log=(Path(__file__).resolve().parents[1]/'_art/preview/bot'/name/'log.txt').read_text(errors='replace')
    observed=[l.split()[1:] for l in log.splitlines() if l.startswith('[PASS]')]
    print(observed)
    assert not late and 'BOT finished' in log and 'Exception in thread' not in log
    # Explicit map cues and carry-over must win, even if a scene requests
    # the usual daytime track on a road after dark. Inns keep their music.
    assert '[CUES] MU137 MU141 MU110 MU137 MU101' in log
    assert [s[:3] for s in observed]==[['day','M431','MU141'],['night','M431','MU137'],['ledge','M432','MU137'],['dawn','M432','MU141'],['inn','M120','MU101']]
    assert all(s[3:5]==['1','0.430'] for s in observed[:-1])
    # Matching night themes must keep a single stream instead of restarting day music.
    between=log.split('[PASS] night ',1)[1].split('[PASS] ledge ',1)[0]
    assert '[RT] BGM ' not in between, 'Night music restarted during the crossing'
    assert observed[0][5]==observed[1][5] and observed[2][5]==observed[3][5]
    assert observed[-1][3]=='0'
    print("Snow music and wind across live route passed.")


if __name__ == '__main__':
    main()
