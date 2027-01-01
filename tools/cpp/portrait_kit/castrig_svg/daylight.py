"""Separate corneal projection proofs. Never modifies the original color bakes."""
import argparse, io, json, random, re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import studio as s


def swatch(pid):
    text=(s.HOME/'sheets'/(pid+'_eyes.svg')).read_text(encoding='utf8')
    ring=text.split('<radialGradient id="ring">')[1].split('</radialGradient>')[0]
    return tuple(re.search('offset="'+re.escape(value)+'" stop-color="#([a-f0-9]{6})"',ring)[1]
                 for value in ('.87','.565'))


def iris(pid,eye,pupil,tint,gleam):
    rng=random.Random(pid+"."+str(eye))
    common=random.Random(pid)
    cool=int(gleam[-2:],16)>int(gleam[:2],16)
    sky='ceeaff' if cool else 'fff1da'
    rim='141921' if cool else '241819'
    mirror=common.choice((-1,1))
    arc=common.uniform(-9,9)
    wy=common.uniform(-5,8)
    flare=common.uniform(.23,.49)
    length=common.randint(61,88)
    stops=[(0,"09080a",1),(pupil*.91,"0c090c",1),(pupil,"151215",1),
           (pupil+3,tint,.96),(pupil+9,gleam,.70),(59,tint,.71),
           (78,tint,.54),(89,rim,.79),(96,rim,.96),(102,rim,.37),(108,rim,0)]
    gradient=''.join(f'<stop offset="{r/108:.5f}" stop-color="#{c}" stop-opacity="{a}"/>' for r,c,a in stops)
    out=[f'''<defs>
<radialGradient id="limbus">{gradient}</radialGradient>
<linearGradient id="lashshade" x2="0" y2="1">
<stop stop-color="#100d12" stop-opacity=".69"/>
<stop offset=".38" stop-color="#161320" stop-opacity=".35"/>
<stop offset=".65" stop-color="#201826" stop-opacity="0"/>
<stop offset="1" stop-color="#332022" stop-opacity=".13"/>
</linearGradient>
<linearGradient id="window" x2="1" y2=".27">
<stop stop-color="#{sky}" stop-opacity="0"/>
<stop offset=".32" stop-color="#{sky}"/>
<stop offset=".87" stop-color="#{sky}" stop-opacity=".61"/>
<stop offset="1" stop-color="#{sky}" stop-opacity="0"/>
</linearGradient>
<radialGradient id="haze"><stop stop-color="#{sky}"/><stop offset=".62" stop-color="#{sky}" stop-opacity=".72"/><stop offset="1" stop-color="#{sky}" stop-opacity="0"/></radialGradient>
<radialGradient id="wet">
<stop stop-color="#fffdf7"/><stop offset=".48" stop-color="#{sky}" stop-opacity=".85"/>
<stop offset="1" stop-color="#{sky}" stop-opacity="0"/>
</radialGradient>
<clipPath id="reflection"><path d="M-82 -15 Q-49 -75 {length-19} -48 L{length-17} -39 Q-36 -61 -78 -6 Z"/></clipPath>
</defs>
<g transform="translate(128,128)">
<circle r="108" fill="url(#limbus)"/>
<g id="stroma">''']
    for _ in range(580):
        rot=rng.uniform(0,360)
        start=rng.uniform(pupil+1,83)
        end=min(92,start+rng.uniform(4,34))
        bend=rng.uniform(-2.9,2.9)
        width=rng.uniform(.45,2.55)
        color=rng.choice([tint,gleam,gleam,sky,'130f16',rim,rim])
        alpha=rng.uniform(.065,.29) if color!=sky else rng.uniform(.03,.13)
        out.append(f'<path transform="rotate({rot:.2f})" d="M0 {start:.2f}Q{bend-width:.1f} {(start+end)/2:.1f} 0 {end:.1f}Q{bend+width:.1f} {(start+end)/2:.1f} 0 {start:.1f}" fill="#{color}" opacity="{alpha:.3f}"/>')
    out.extend(['</g>',f'<circle r="{pupil-1}" fill="#0c090c" opacity=".92"/>',
                '<circle r="101" fill="url(#lashshade)" opacity=".82"/>',
                f'<g id="reflections" transform="scale({mirror},1) rotate({arc:.2f}) translate(0,{wy:.2f})">',
                '<g clip-path="url(#reflection)">',
                f'<ellipse cx="-24" cy="-39" rx="76" ry="36" fill="url(#haze)" opacity="{flare:.2f}"/>'])
    for i in range(15):
        x=rng.uniform(-48,48)
        tip=rng.uniform(-49,-26)
        out.append(f'<path d="M{x:.1f} -70 Q{x+4:.1f} -45 {x+10:.1f} {tip:.1f} Q{x+7:.1f} -45 {x+3:.1f} -70" fill="#16131b" opacity="{rng.uniform(.35,.81):.2f}"/>')
    out.extend(['</g>','<ellipse cx="-43" cy="-40" rx="9" ry="6" fill="url(#wet)"/>',
                '<ellipse cx="-55" cy="-29" rx="4" ry="3" fill="url(#wet)"/><ellipse cx="-24" cy="-48" rx="4" ry="2.5" fill="url(#wet)"/>',
                f'<path d="M38 65Q54 58 66 39Q56 63 38 65" fill="#{sky}" opacity=".26"/>',
                '</g></g>'])
    return s.svg(pid+' corneal plane '+str(eye),(256,256),out)


def projection(get,part):
    at=part['attributes']
    uv=get(at['TEXCOORD_0'])
    pos=get(at['POSITION'])
    pole=(uv.min(0)+uv.max(0))*.5
    radius=np.hypot(*(uv-pole).T)
    plane=np.linalg.norm(pos[:,:2]-pos[radius.argmin(),:2],axis=1)
    # Rings are axisymmetric on the actual corneal mesh. Fit each one using
    # medians to ignore seam duplicates and float noise around the center.
    rings=np.unique(np.round(radius,4))
    rr=np.array([np.median(plane[np.round(radius,4)==r]) for r in rings])
    front=rings<.160
    assert np.corrcoef(uv[:,1],pos[:,1])[0,1]<-.98
    return pole,rings[front],np.maximum.accumulate(rr[front])


def render(args,pid,folder):
    info=json.loads((folder/(pid+'.json')).read_bytes())
    prior=info['textures']['eyes']
    d,raw,get,_,_,meta=s.load_rig(args.rig if pid.startswith("P") else args.rig.parent/'CastNext/CastRig',pid)
    assert info['glb']==meta['hash']
    parts=next(m['primitives'] for m in d['meshes'] if m['name']=='Eyes')
    base,_,_=s.material(d,raw,get,dict(parts[0],material=2))
    assert s.sha(base.tobytes())==prior['source_pixels']
    image=np.asarray(base).copy()
    tint,gleam=swatch(pid)
    pupil=args.pupil or {'P100':34,'P101':39,'P102':37,'P103':36,'P104':42,'P105':44,
                          'P106':32,'P107':41}.get(pid,random.Random(pid).randint(32,44))
    layers=args.out/'sheets'
    layers.mkdir(exist_ok=True,parents=True)
    record=dict(pid=pid,pupil=pupil,source=prior['source_pixels'],eyes=[])
    previews=[]
    for j,part in enumerate(parts):
        pole,uv_r,plane_r=projection(get,part)
        x,y=pole*base.size
        # A single physical circle for both pupil and limbus. A translated UV
        # disk alone shifts their centers differently on this curved chart.
        radius=np.interp(.08355,uv_r,plane_r)
        size=base.width
        ox,oy=round(x),round(y)
        edge=round(.149*size)
        gy,gx=np.mgrid[-edge:edge,-edge:edge].astype(np.float32)/size
        uvlen=np.hypot(gx,gy)
        factor=np.interp(uvlen,uv_r,plane_r)/np.maximum(uvlen,1e-8)/radius
        u=gx*factor
        v=gy*factor-prior['down']*1.05
        r=np.hypot(u,v)
        # Move the original iris texture with the decal, fading displacement
        # smoothly at the sclera to preserve veins and tear ducts.
        scale=np.interp(r*radius,plane_r,uv_r)/np.maximum(r,1e-8)
        fade=np.clip((1.69-r)/.53,0,1)
        fade=fade*fade*(3-2*fade)
        coords=[(size*(src+(dim*scale-src)*fade)+c).astype(np.float32)
                for dim,src,c in [(u,gx,ox),(v,gy,oy)]]
        donor=cv2.remap(np.asarray(base),*coords,cv2.INTER_LINEAR).astype(float)
        # Upper-lid occlusion, with a natural cooler lower sclera.
        shade=np.clip((1.98-r)/.77,0,1)*(.19+.19*np.clip(.33-v,0,1))
        donor+=(np.array([71,62,60])-donor)*shade[:,:,None]
        path=layers/f'{pid}_{j}.svg'
        if not path.exists() or args.author:
            path.write_bytes(iris(pid,j,pupil,tint,gleam).encode())
        data=s.resvg_py.svg_to_bytes(svg_string=path.read_text(encoding='utf8'),width=768,height=768,skip_system_fonts=True)
        art=np.asarray(Image.open(io.BytesIO(data)))
        ink=cv2.remap(art,(u*300+384).astype('f4'),(v*300+384).astype('f4'),cv2.INTER_LINEAR)
        patch=np.rint(donor+(ink[:,:,:3]-donor)*(ink[:,:,3:4]/255)).clip(0,255).astype('u1')
        image[oy-edge:oy+edge,ox-edge:ox+edge]=patch
        # Independent forward projection for the review proof.
        py,px=np.mgrid[-144:144,-240:240]/110
        rr=np.hypot(px,py)
        m=np.interp(rr*radius,plane_r,uv_r)*size/np.maximum(rr,1e-8)
        previews.append(cv2.remap(patch,(edge+px*m).astype('f4'),(edge+py*m).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
        record['eyes'].append(dict(svg=s.sha(path.read_bytes()),iris_diameter_mm=round(float(radius*2000),4)))
    target=args.out/'resource/native_human/tex'/prior['filename']
    target.parent.mkdir(exist_ok=True,parents=True)
    Image.fromarray(image).save(target,compress_level=3)
    Image.fromarray(np.hstack(previews)).save(args.out/(pid+'-proof.png'))
    record.update(filename=target.name,result=s.sha(target.read_bytes()))
    (args.out/(pid+'.json')).write_text(json.dumps(record,indent=2))
    print(pid,pupil,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rig',type=Path,default=Path('E:/TravelerStage/results/PhotoHuman-Gendo-0101/CastRig'))
    ap.add_argument('--out',type=Path,default=s.REVIEW/'daylight')
    ap.add_argument('--pupil',type=int,choices=range(22,46))
    ap.add_argument('--author',action='store_true')
    ap.add_argument('ids',nargs='*')
    args=ap.parse_args()
    for folder in [s.REVIEW,s.REVIEW/'next',s.REVIEW/'incremental']:
        if args.out.resolve()==folder.resolve():
            raise ValueError('Use an isolated proof directory')
        for entry in sorted(folder.glob('[PHN][0-9]*.json')):
            if not args.ids or entry.stem in args.ids:
                render(args,entry.stem,folder)
