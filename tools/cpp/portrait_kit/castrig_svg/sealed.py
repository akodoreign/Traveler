"""Prepare additional looks from completed CastNext archives."""
from pathlib import Path
from zipfile import ZipFile
import argparse, json, random, re

import numpy as np
import studio as s
from palette import PALETTE


def rgb(values):
    return bytes(np.rint(np.clip(values,0,255)).astype("u1")).hex()


def palette(d,raw,get,profile,idx,args):
    # Measure pigmented fibers on the UVs bound by the original material.
    # The output will follow the importer's full-size cornea map on UV0.
    colors=[]
    for part in next(m for m in d['meshes'] if m['name']=='Eyes')['primitives']:
        base,channel,uv = s.material(d,raw,get,part)
        chart=get(part["attributes"]["TEXCOORD_0"])
        dist=np.linalg.norm(chart-(chart.min(0)+chart.max(0))*.5,axis=1)
        ring=uv[(dist>dist.max()*.21)&(dist<dist.max()*.30)]
        x,y=(ring*base.size).astype(int).T
        pixels=np.asarray(base.convert('RGB'))[y,x].astype(float)
        colors.extend(pixels[(pixels.min(1)<140)&(pixels.max(1)>25)])
    color=np.median(colors,axis=0)
    if not np.isfinite(color).all():
        raise ValueError("Cannot measure iris pigment")
    v=random.Random(idx)
    # Steel grey, copper and the jewel tones retain distinct channel ratios.
    pigment=color/max(color)
    mid=rgb((.90*pigment+.10)*v.uniform(88,125))
    bright=rgb((.76*pigment+.24)*v.uniform(181,229))
    key=profile['key']
    role=profile['name'].lower()
    formal=bool(re.search("poet|actor|actress|priest|court|herald|shugenja|acolyte|caller",role))
    sun=bool(re.search("archer|guard|scout|sapper|hunter|fisherman|guide|porter|veteran|herb",role))
    fine=profile['body']=='shared_female'
    deep=profile['material'][2:4]
    shade=np.clip(.66-int(deep,16)*.00067,.50,.65)
    s.LOOK[idx]=(key,mid,bright,v.randint(45,51),round(float(shade),3))
    ink=rgb(np.array([46,26,26])+.09*color+v.uniform(-5,6))
    cheek=[158,48,51] if formal else [152,65,44]
    hue=rgb(np.array(cheek)+[v.randint(-11,13) for _ in cheek])
    strength=v.uniform(.28,.48) if fine and formal else v.uniform(.10,.31) if fine else v.uniform(.07,.18)
    tint=s.original_hair(args,profile['face']+'_hair_srgb.png')
    strands=np.asarray(tint.convert('RGB').resize((32,32))).mean((0,1))
    reflected=rgb(strands*.74+np.array([74,67,66])+pigment*16)
    spots=v.randint(10,29) if sun else v.randint(0,6) if not formal else 0
    PALETTE[idx]=(ink,round(strength,3),hue,round(v.uniform(.08,.16),3),
                  round(strength*.74,3),spots,reflected,round(v.uniform(.15,.26),3))


def jobs(root):
    for archive in sorted((root/'batches').glob('*.zip')):
        with ZipFile(archive) as z:
            for entry in z.namelist():
                if not entry.startswith('Heads/') or not entry.endswith('.glb'):
                    continue
                pid=Path(entry).stem.split('-')[0]
                if not re.fullmatch('[HN][0-9]+',pid):
                    continue
                data=json.loads((root/'QA'/(pid+'.json')).read_bytes())
                assert data['id']==pid and data['file']==Path(entry).name and data['validation_errors']==0
                assert data['sha']==s.sha(z.read(entry))
                yield pid,data


def run(args):
    root=args.rig.parent
    for pid,q in jobs(root):
        if args.ids and pid not in args.ids:
            continue
        if args.resume and (args.out/(pid+'.json')).exists():
            continue
        d,raw,get,_,_,meta=s.load_rig(args.rig,pid)
        assert meta['hash']==q['sha']
        idx=(10000 if pid.startswith("H") else 20000)+int(pid[1:])
        if args.author:
            palette(d,raw,get,q,idx,args)
        else:
            # Existing SVGs carry the colors. Only the source chart registration
            # and gaze transform are recomputed when rasterizing custom artwork.
            s.LOOK[idx]=s.LOOK[100]
            PALETTE[idx]=PALETTE[100]
        s.build(args,idx,(pid,q['key'],q['face']))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rig',type=Path,default=Path('E:/TravelerStage/results/PhotoHuman-Gendo-0101/CastNext/CastRig'))
    ap.add_argument('--native',type=Path,default=s.REVIEW.parent/'hires')
    ap.add_argument('--out',type=Path,default=s.REVIEW/'next')
    ap.add_argument('--author',action='store_true')
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--original-hair',type=Path)
    ap.add_argument('--layers',type=lambda x:x.split(','),default='eyes,skin,hair')
    ap.add_argument('ids',nargs='*')
    run(ap.parse_args())

