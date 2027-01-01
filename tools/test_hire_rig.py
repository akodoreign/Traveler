"""Native log verification unless --run is requested. From quest-stage."""
from pathlib import Path
import sys,json,hashlib,re,argparse
here=Path(__file__).resolve().parent
root=here.parent
assert (root/'tools/playbot.py').exists()
sys.path.insert(0,str(root/'tools'))
import human_fit as h
name='hire514'
log=root/'_art/preview/bot'/name/'log.txt'
def review(routes):
    lines=log.read_text(errors='replace')
    found={}
    for detail in re.findall(r'\[HIRES\] PASS ([^\r\n]+)',lines):
        label,key,skin,face,count,fb,ob=detail.split()
        assert label not in found
        found[label]=(key,skin,face.split('/')[-1],int(count),int(fb),int(ob))
    failures=[]
    for r in routes:
        k=r['label']
        if k not in found:failures.append((k,'no pass'));continue
        key,skin,face,count,fb,ob=found[k]
        if (key,skin)!=(r['key'],r['skin']) or r['variants'].get(face)!=count or min(fb,ob)<1:
            failures.append((r,found[k]))
    print(len(found),'passes,',len(failures),'failures',log)
    for failure in failures:print(failure)
    assert not failures and f"[HIRES] DONE {len(routes)}" in lines and '[HIRES] FAIL' not in lines
    (log.parent/(name+'-report.json')).write_text(json.dumps(found,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run',action='store_true')
    args=p.parse_args()
    routes=json.loads((here/'cast514.json').read_bytes())['hires']
    if args.run:
        import playbot
        cmd=['wait 1200','evalf ../../tools/test_hire_rig.sk','wait 210000']
        _,timeout=playbot.launch(name,'M501',52,16,cmd,vars_='G209',lv='22',hidden=True,quiet=True,secs=240)
        assert not timeout
    review(routes)
