import json,re
m=json.load(open('E:/TravelerStage/Traveler/_tools/rpgcobo-tool/project/data/map.json',encoding='utf8'))
out=[];lines=[]
def reqs(o): return ' & '.join('%s%s%s'%(r.get('lvar'),r.get('op'),r.get('rvar')) for r in (o or []) if isinstance(r,dict) and 'lvar' in r)[:90]
def walk(o,mid,ev,buf,d):
    if isinstance(o,list):
        for v in o: walk(v,mid,ev,buf,d)
        return
    if not isinstance(o,dict): return
    c=o.get('cmd')
    if c=='cmd_showmsg' and o.get('text'):
        lines.append(dict(map=mid,ev=ev,name=o.get('name') or '',emo=o.get('emo'),text=o['text']))
        buf.append('%s%s%s: %s'%('  '*d,o.get('name') or 'NARR',' [%s]'%o['emo'] if o.get('emo') else '',o['text'].replace('\n',' / ')))
    elif c=='cmd_choices': buf.append('%sCHOICE: %s'%('  '*d,' | '.join(str(o[k]) for k in sorted(o) if re.fullmatch(r'text\d',k) and o[k])))
    elif c=='cmd_battle1': buf.append('  '*d+'(battle)')
    elif c=='cmd_if': buf.append('%s(if %s)'%('  '*d,reqs(o.get('reqs'))))
    b=o.get('cmdblocks') or o.get('cmdblock')
    if b:
        for i,x in enumerate(b):
            if c=='cmd_choices' and len(b)>1: buf.append('%s-> %s'%('  '*d,o.get('text%d'%i,'')))
            elif c=='cmd_if' and i==1: buf.append('  '*d+'(else)')
            walk(x,mid,ev,buf,d+1)
for mid in sorted(k for k in m if re.fullmatch(r'M\d+',k)):
    evs=[]
    for eid,e in m[mid].get('event',{}).items():
        for pi,p in enumerate(e.get('page') or []):
            buf=[]; walk(p.get('cmdblock') or [],mid,eid,buf,0)
            if any(': ' in b for b in buf): evs.append('## %s %s page %d %s\n'%(mid,eid,pi,('when '+reqs(p.get('reqs'))) if p.get('reqs') else '')+'\n'.join(buf))
    if evs: out.append((mid,'# %s %s\n'%(mid,m[mid].get('name'))+'\n'.join(evs)+'\n'))
tot=sum(len(t) for _,t in out); print(len(out),'maps',tot,'chars',len(lines),'lines')
json.dump(lines,open('lines2.json','w',encoding='utf8'),ensure_ascii=False)
# dedupe identical boxes across maps to keep the read short
seen={};N=4;acc=0;parts=[[] for _ in range(N)]
for mid,t in out:
    keep=[]
    for l in t.split('\n'):
        k=l.strip()
        if len(k)>40 and ': ' in k:
            if k in seen: keep.append(l[:len(l)-len(k)]+k[:28]+'... (same as %s)'%seen[k]); continue
            seen[k]=mid
        keep.append(l)
    t='\n'.join(keep); parts[min(N-1,acc*N//tot)].append(t); acc+=len(t)
for i,p in enumerate(parts): s='\n'.join(p); open('script/part%d.txt'%(i+1),'w',encoding='utf8',newline='\n').write(s); print(i+1,len(s),p[0].split('\n')[0],'..',p[-1].split('\n')[0])
