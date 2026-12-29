"""Offline Traveler native head, neck and clothing checks. Writes only a review CSV by default."""
from pathlib import Path
import argparse, csv, json, os, sys, tempfile, subprocess, shutil
import numpy as np

here=Path(__file__).resolve().parent
def neckline_flags(result):
    """Screen visible profiles in native model units. Missing samples are inconclusive."""
    flags=[]
    lead=result['visible_collar_lead']
    crest=result['crest_ahead_neck']
    donor=result['crest_ahead_donor']
    recess=result['visible_lining_recess']
    flare=result['exposed_neck_flare']
    if (result['neckline_empty_area'] or 0)>=.50:
        flags.append('neckline_open')
    if (crest is not None and crest>2.8 and
            ((donor is not None and donor>2.) or (lead is not None and lead>2.))):
        flags.append('collar_forward')
    if lead is not None and lead>2.25 and (result['exposed_neck_height'] or 0)<1.5:
        flags.append('throat_covered')
    if (recess is not None and recess>=1. and result['visible_recess_height']>=1.
            and (result['neckline_empty_area'] or 0)<.50):
        flags.append('lining_recess')
    if flare is not None and abs(flare)>=2.25:
        flags.append('neck_flare')
    return flags

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=here.parent)
    p.add_argument('--exe',type=Path,default=here/'cpp/bin'/('socket_check.exe' if os.name=='nt' else 'socket_check'))
    p.add_argument('--output',type=Path,default=here.parent/'_art/preview/sockets.csv')
    p.add_argument('--build',action='store_true')
    p.add_argument('--poses',action='store_true',help='also check +20 degree yaw and 12 degree downward nod')
    p.add_argument('--legacy',action='store_true',help='inspect old fallback models without sewnChoice and wearUnder')
    p.add_argument('--dye-key',help='simulate a dyeKey override in sewnChoice')
    p.add_argument('--player',action='store_true',help='use widened playable body route (non-A209)')
    p.add_argument('--body-item',help='equipped clothing ID, e.g. A111')
    p.add_argument('--head-item',help='equipped headwear ID, selects seated face where defined')
    p.add_argument('--face',type=Path,help='replace face with this native .mdl in memory for one actor')
    p.add_argument('--outfit',type=Path,help='replace outfit with this native .mdl for one actor, same body visibility settings')
    p.add_argument('keys',nargs='*',help='actor keys, defaults to all')
    args=p.parse_args()
    if (args.face or args.outfit) and len(args.keys)!=1:p.error('an override requires one actor')
    root=args.root.resolve(); exe=args.exe.resolve(); csvpath=args.output.resolve()
    if csvpath.suffix.lower() != '.csv':p.error('output must be a CSV file')
    csvpath.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=csvpath.parent) as staging:
        os.environ['TMPDIR']=os.environ['TMP']=os.environ['TEMP']=staging
        tempfile.tempdir=staging
        if args.build:
            exe.parent.mkdir(parents=True,exist_ok=True)
            cc=shutil.which('g++') or shutil.which('cl.exe') or 'C:/msys64/mingw64/bin/g++.exe'
            os.environ['PATH']=str(Path(cc).parent)+os.pathsep+os.environ['PATH']
            if Path(cc).name.lower()=='cl.exe':
                subprocess.run([cc,'/nologo','/EHsc','/std:c++17','/O2','/I'+str(root/'tools/cpp'),
                                str(here/'cpp/socket_check.cpp'),'/Fe:'+str(exe)],cwd=staging,check=True)
            else:
                subprocess.run([cc,'-std=c++17','-O2',*(['-static'] if os.name=='nt' else []),'-I',root/'tools/cpp',here/'cpp/socket_check.cpp','-o',exe],check=True)
        subprocess.run([exe,'--self-test'],check=True)
        sys.path.insert(0,str(root/'tools'))
        import human_fit as h
        humans=h.table('native_human/index.json')
        actors=h.people()
        if h.PROJECT.resolve()!=(root/'_tools/rpgcobo-tool/project').resolve():raise ValueError('Unexpected project')
        if json.loads(h.read('resource/native_human/index.json'))!=humans:raise ValueError('packed index and loose index disagree')
        if args.keys and any(k not in actors for k in args.keys):p.error('unknown actor')
        poses={'rest':None}
        if args.poses:
            for name,angle,axis in [('turn',20,'y'),('nod',12,'z')]:
                m={k:v.copy() for k,v in h.bind().items()}
                a=np.radians(angle);c,s=np.cos(a),np.sin(a)
                rot=np.array([[c,0,s],[0,1,0],[-s,0,c]] if axis=='y' else [[c,-s,0],[s,c,0],[0,0,1]])
                m['head'][:3,:3]=m['head'][:3,:3]@rot
                poses[name]=m
        data=[]
        for key in args.keys or actors:
            row=humans[key]
            if actors[key] and (args.body_item or args.head_item or args.player):
                if args.keys: p.error('gear/player override requires non-foe keys')
                continue
            wear={'body':args.body_item,'head':args.head_item} if args.body_item or args.head_item else None
            parts=h.person(key,wear,foe=actors[key]) if args.legacy else h.game_person(key,wear,foe=actors[key],dye_key=args.dye_key)
            paths={x['role']:x for x in parts}
            paths['body']['path']='native_human/'+row.get('skin',key)
            outfit=paths['outfit']
            if args.body_item and not (h.tailored('items',args.body_item) or h.tailored('wearerBodyFits',f'{key}:{args.body_item}')): raise ValueError('unresolved item '+args.body_item)
            if args.head_item and 'hat' not in paths:raise ValueError('unresolved headwear '+args.head_item)
            width=(1.17 if 'female' in row['base'] else 1.20) if args.player and args.body_item!='A209' else row.get('width',1)
            roles=['body','face','outfit']
            for pose,world in poses.items():
                files=[]
                under=[]
                for role in roles:
                    model,mats=h.mesh(paths[role]['path'])
                    if role=='body':
                        ix=[next((i for i,m in enumerate(mats) if m['name'].endswith(s)),-1) for s in ['_neck','_core','_throat','_wrap']]
                    override=getattr(args,role,None)
                    obj=h.Mesh(override.read_bytes() if override else model.data)
                    if world or width!=1:
                        if not obj.bones or h.WEIGHT not in obj.stream:raise ValueError('unrigged override cannot be posed')
                        pts=h.skin(obj.points,obj.weights(),obj.bones,world or h.bind(),width,role=='face')
                        obj.stream[h.POSITION][:]=pts
                    file=Path(staging)/(role+'.mdl')
                    file.write_bytes(obj.data);files.append(file)
                    if role=='body' and paths[role].get('under'):
                        masked=Path(staging)/'wearUnder.mdl'
                        masked.write_bytes(obj.under(h.read(paths[role]['under'])).data)
                        under.append(masked)
                cfg=[*ix,int(outfit.get('cover',False)),int(outfit.get('throat',False))]
                result=json.loads(subprocess.check_output([exe,*files,*map(str,cfg),*under],text=True))
                if 'crest_ahead_neck' not in result:
                    p.error('rebuild socket_check with --build to include neckline measurements')
                flags=[]
                if result['axial_gap'] is None or result['axial_gap']>.15 or (result['sampled_separation'] or 0)>.15:flags.append('gap')
                for prefix in ['low_','high_']:
                    dx,dz=result[prefix+'dx'],result[prefix+'dz']
                    if result[prefix+'coverage']<.50 or (dx is None and dz is None):flags.append(prefix+'insufficient')
                    elif abs(dz or 0)>.75 or abs(dx or 0)>1.25:flags.append(prefix+'offset')
                    if (result[prefix+'radial_mismatch'] or 0)>1.:flags.append(prefix+'radius')
                if result['cloth_chin_cells']>0:flags.append('chin_contact')
                if result['cloth_neck_cells']>35:flags.append('neck_contact')
                if result['cloth_shoulder_cells']>40:flags.append('shoulder_contact')
                if result['cloth_torso_arm_cells']>300:flags.append('torso_contact')
                if (result['head_over_shoulder'] or 0)>.75:flags.append('wide_silhouette')
                flags.extend(neckline_flags(result))
                info=dict(actor=key,pose=pose,face=str(args.face or paths['face']['path']),body=paths['body']['path'],outfit=str(args.outfit or outfit['path']),stretch=width,cover=cfg[-2],show_throat=cfg[-1],review=' '.join(flags))
                info['under']=paths['body'].get('under','')
                data.append({**info,**result})
            h.mesh.cache_clear()
            if len(data)%50==0:print(len(data),'measurements',flush=True)
        tmp=Path(staging)/'metrics.csv'
        with tmp.open('w',encoding='utf8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=data[0].keys());writer.writeheader();writer.writerows(data)
        tmp.replace(csvpath)
        print(len(data),'measurements,',len([r for r in data if r['review']]),'for manual review.',csvpath)
if __name__=='__main__':main()
