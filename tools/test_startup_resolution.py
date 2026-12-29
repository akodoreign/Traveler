"""Run the game's own configuration code with simulated Windows monitor sizes.
Run python tools/test_startup_resolution.py from an extracted Traveler tree.
"""
from pathlib import Path
import subprocess, tempfile, shutil
def test_startup():
    source=Path(__file__).resolve().parents[1]/'_tools/rpgcobo-tool'
    project=source/'project'
    client=(project/'ClientConfig.sk').read_text(encoding='utf-8-sig')
    play=(project/'testplay.sk').read_text(encoding='utf-8-sig')
    desktop='local dispsize = skGetDisplaySize( []);'
    assert desktop in client
    client=client.replace(desktop,'local dispsize = [0,0,true];')
    client=client.replace('skSupportsDisplaySize(', 'supports(')
    client=client.replace('class ClientConfig', '''local supports = @(w,h) w<=dispsize[0] && h<=dispsize[1] && (dispsize[2] || h!=1080);
class ClientConfig''')
    laptop=play[play.index('if( laptop){'):play.index('printf( "[RT boot] window')]
    # Supply an in-memory client.json without accessing a player's save directory.
    client=client.replace('local f = FileRef( ::savedir, "client.json");','local f = fixture;')
    program=(project/'system/consts.sk').read_text(encoding='utf-8-sig')+r'''
local fixture = {
    exists = @() true,
    load = @() "{\"screen\":{\"fullscreen\":0,\"reso_window\":\"1600x900\"}}"
};
''' + client + r'''
local count=[0];
local check = function(w,h,normal,full,small,hd=true){
 dispsize[0] = w; dispsize[1] = h; dispsize[2] = hd;
 ::clientconf = ClientConfig.new();
 local sc = ::clientconf.screen;
 local active = sc.fullscreen ? sc.reso_screen : sc.reso_window;
 printf( "CASE %dx%d -> %S full=%d\n", w,h,active,sc.fullscreen);
 if(active != normal || sc.fullscreen != full || !ClientConfig.getAvailableWindowSizes().contains(sc.reso_window)) skExit(7);
 local laptop = true;
''' + laptop + r'''
 if(sc.fullscreen || sc.reso_window != small || clientconf.render.quality!=0) skExit(8);
 count[0]++;
};
check(3840,2160,"1920x1080",0,"960x540");
check(2560,1440,"1920x1080",0,"960x540");
check(2560,1080,"1920x1080",1,"960x540");
check(1920,1080,"1920x1080",1,"960x540");
check(1920,1080,"1280x720",0,"960x540",false);
check(1600,900,"960x540",0,"960x540");
check(1366,768,"960x540",0,"960x540");
check(900,600,"800x450",0,"800x450");
check(800,480,"640x360",0,"640x360");
dispsize[0]=3840; dispsize[1]=2160;
local saved=ClientConfig.load();
if(saved.screen.fullscreen || saved.screen.reso_window!="1600x900") skExit(9);
printf("Passed %d monitor pairs\n", count[0]);
skExit(0);
'''
    with tempfile.TemporaryDirectory(prefix='traveler-display-') as folder:
        root=Path(folder)
        for file in ['rpgcobo.exe','sakanagl.dll']:
            shutil.copyfile(source/file,root/file)
        (root/'boot.sk').write_text(program,encoding='utf-8')
        run=subprocess.run([root/'rpgcobo.exe','-testplay'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=22,creationflags=subprocess.CREATE_NO_WINDOW)
        print(run.stdout.decode('utf-8','replace')[-1200:])
        assert run.returncode==0 and b'Passed 9 monitor pairs' in run.stdout
if __name__=='__main__':test_startup()
