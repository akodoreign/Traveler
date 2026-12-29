"""Run python tools/test_port_transition.py in an audio-enabled test checkout.

Use normal speed to exercise the actual voice player and music fade. The
test relies on audible Voice and Effects settings and a ducking value below
100%. No option, event or player save is edited.
"""
from pathlib import Path
import tempfile


def verify(log, late=False):
    print(*[s for s in log.splitlines() if s.startswith(('[SEA]','[BED]','[RT] ambience','[RT] voice ','[RT] BGM ')) or 'Exception in' in s],sep='\n')
    assert not late and 'BOT finished' in log and 'Exception in thread' not in log
    rows={s[1]:s[2:] for s in (ln.split() for ln in log.splitlines() if ln.startswith('[SEA] ')) if s[1]!='start'}
    for label in ('day','speech','recovery'):
        assert rows[label][:2]==['M304','MU139'] and rows[label][3:]==['1','0','0',str(int(label=='speech'))],label
    assert float(rows['speech'][2]) < float(rows['day'][2]) and rows['day'][2]==rows['recovery'][2]
    # A finished one-shot voice can still be assigned to voiceNow.
    # Verify the loop itself fades back up without an explicit voiceStop.
    bed = {p[1]: float(p[2]) for p in (line.split() for line in log.splitlines() if line.startswith('[BED] '))}
    assert 0 < bed['speech'] < bed['day'] * .2, bed
    assert abs(bed['day'] - bed['recovery']) < .001, bed
    assert rows['night'][:2]==['M304','MU140'] and rows['night'][3:]==['0','1','0','0']
    assert rows['leave'][3:]==['0','1','1','0']
    for label in ('inside','still'):
        assert rows[label][:2]==['M120','MU101'] and rows[label][3:5]==['0','0']
    assert rows['still'][5:]==['0','0']
    for sid in ('SE310','SE311','SE312'):assert log.count('[SEA] start '+sid)==1
    print('Live port, nighttime, speech and indoor cleanup checks passed.')


def main():
    import playbot
    name = "coast_transition"
    # The loudest two-second window in MU139 starts around 6.26 seconds.
    # Probe the quiet warning there, then cross the 19:00 boundary.
    with tempfile.TemporaryDirectory() as temp:
        def script(k,code):
            p=Path(temp)/(k+'.sk')
            p.write_text(code,encoding='utf8')
            return 'evalf '+str(p)
        observe=script('start',r'''
    local original = ::playSound;
    ::portSources <- {};
    ::playSound = function(id, params=null){
        local sp = original(id,params);
        if(id=="SE310" || id=="SE311" || id=="SE312"){
            ::portSources[id] <- sp;
            printf("[SEA] start %S\n",id);
        }
        return sp;
    };
    ::portCheck <- function(label){
        local active = @(id) ((id in ::portSources) && ::portSources[id] && ::portSources[id].isPlaying()) ? 1 : 0;
        if(active("SE311")) printf("[BED] %s %.5f\n",label,::portSources["SE311"].gain);
        printf("[SEA] %s %s %s %.4f %d %d %d %d\n",label,::rpgstage.mapid,::getBGMID(),::soundmanager.bgmvol,
            active("SE311"),active("SE312"),active("SE310"),
            (::Rokugan.voiceNow && ::Rokugan.voiceNow.isPlaying()) ? 1 : 0);
    };
    ''')
        sunset=script('sunset',r'''
    ::portCheck("day");
    ::Rokugan.voiceSay("Ronin Yojimbo","Something's in there.");
    sleep(450);
    ::portCheck("speech");
    sleep(5100);
    ::portCheck("recovery");
    ::Rokugan.clock.setTotal(19.01);
    ::Rokugan.clock.check();
    sleep(3200);
    ::portCheck("night");
    ::playSound("SE310");
    sleep(320);
    ::portCheck("leave");
    ''')
        inside=script('inside',r'''::portCheck("inside"); sleep(4200); ::portCheck("still");''')
        steps=['wait 1000',observe,'warp M304 45 12','untilmap M304 12000','wait 5620',sunset,'warp M120 15 12','untilmap M120 12000','wait 1700',inside,'wait 500']
        _,late=playbot.launch(name,'M120',15,12,steps,lead='P100',lv='9',quiet=True,hidden=True,fast=False,secs=80,extra=['clock 18.85'])
    folder = Path(__file__).resolve().parents[1] / "_art/preview/bot" / name
    verify((folder / "log.txt").read_text(errors="replace"), late)


if __name__ == "__main__":
    main()
