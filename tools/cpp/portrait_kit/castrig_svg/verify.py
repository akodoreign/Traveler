"""Cross-check output maps and UV0 against the actual native meshes."""
from pathlib import Path
import argparse, json, re
import numpy as np
from PIL import Image, ImageDraw
import studio as s


def inspect(record, native, path, root):
    pid=path.stem
    info=json.loads((native/path.name).read_bytes())
    assert record["key"]==info["key"] and record["glb"]==info["sha256"]
    folder=native/'resource/native_human'
    d,raw,get,_,_,meta=s.load_rig(root,pid)
    charts=[]
    for mesh in d['meshes']:
        for part in mesh['primitives']:
            if mesh['name']=='Socket':
                continue
            charts.append(get(part['attributes']['TEXCOORD_0']))
    expected=np.concatenate(charts)
    bindings=set()
    for stem in info['variants']:
        native_uv=s.h.Mesh((folder/(stem+'.mdl')).read_bytes()).stream[4]
        assert np.array_equal(native_uv[:len(expected)],expected), (pid,stem,"UV mismatch")
        pm=(folder/(stem+'.pm')).read_text()
        bindings.update(re.findall(r'texture0\s*=\s*"tex/([^"]+)"',pm))
    assert set(record['textures'])=={'skin','hair','eyes'}
    for label,stamp in record['textures'].items():
        filename=stamp['filename']
        assert label=='hair' or filename in bindings
        assert stamp['channel']=='TEXCOORD_0'
        assert s.sha((s.HOME/'sheets'/f'{pid}_{label}.svg').read_bytes())==stamp['svg']
        result=path.parent/'resource/native_human/tex'/filename
        assert s.sha(result.read_bytes())==stamp['result']
        if label=='eyes':
            chart=Image.open(result)
            original=Image.open(folder/'tex'/filename)
            if s.sha(original.tobytes())!=stamp['source_pixels']:
                assert s.sha((folder/'tex'/filename).read_bytes())==stamp['result']
                source=d['images'][d['textures'][d['materials'][2]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
                original=Image.open(s.io.BytesIO(raw(source['bufferView'])))
            stats=[]
            for x,y,rx,ry in stamp['rings']:
                v,u=np.ogrid[:chart.height,:chart.width]
                def measure(im,dy):
                    roi=(round(x-1.55*rx),round(y+dy-ry),round(x+1.55*rx),round(y+dy+ry))
                    pixels=np.asarray(im.crop(roi),float)
                    r=np.hypot((u[:,:pixels.shape[1]]+roi[0]-x)/rx,(v[:pixels.shape[0]]+roi[1]-y-dy)/ry)
                    return np.array([pixels[r<.28].mean(),pixels[(r>.55)&(r<.84)].mean(),
                        pixels[(r>1.16)&(r<1.52)].mean()])
                before=measure(original,0)
                after=measure(chart,round(stamp['down']*ry))
                assert after[0]<35 and after[2]<before[2] and after[1]>before[1], (pid,before,after)
                stats.append(dict(before=before.round(1).tolist(),after=after.round(1).tolist()))
    return dict(variants=len(info["variants"]),vertices=len(expected),eyes=stats,
                hair_used=record["textures"]["hair"]["filename"] in bindings)


def contact(paths,destination):
    for page,start in enumerate(range(0,len(paths),12),1):
        batch=paths[start:start+12]
        canvas=Image.new('RGB',(1312,58+((len(batch)+1)//2)*183),'#19191d')
        draw=ImageDraw.Draw(canvas)
        draw.text((20,18),'COLOR PROOFS     /     ORIGINAL   +   FITTED UV0     /     IRIS      /      SKIN      /      HAIR',fill='#e8d2bd',font_size=16)
        for i,path in enumerate(batch):
            x=16+i%2*650
            y=57+i//2*183
            draw.text((x,y),path.stem+"    "+json.loads(path.read_bytes())['key'],fill="#f2dfc9",font_size=15)
            for label,w,h in [('eyes',252,157),('skin',180,163),('hair',180,163)]:
                preview=Image.open(path.with_name(path.stem+'-'+label+'.png'))
                half=preview.width//2
                for j in range(2):
                    tile=preview.crop((half*j,0,half*(j+1),preview.height))
                    tile=tile.resize((w//2,h//2),Image.Resampling.LANCZOS)
                    canvas.paste(tile,(x+(w//2+1)*j,y+36))
                x+=w+8
        # Remove unused row space while preserving pair sizes.
        strips=Image.new("RGB",(canvas.width,57+((len(batch)+1)//2)*136),'#19191d')
        strips.paste(canvas.crop((0,0,canvas.width,56)))
        for i in range((len(batch)+1)//2):
            y=57+i*183
            strips.paste(canvas.crop((0,y,canvas.width,y+136)),(0,57+i*136))
        strips.save(destination/f'colors-{page:02}.png')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rig',type=Path,default=Path('E:/TravelerStage/results/PhotoHuman-Gendo-0101/CastRig'))
    ap.add_argument('--out',type=Path,default=s.REVIEW)
    ap.add_argument('--native',type=Path,default=s.REVIEW.parent/'heads')
    ap.add_argument('--record',action='store_true',help='Add verified maps to manifest.json')
    args=ap.parse_args()
    paths=sorted(args.out.glob('[PHN][0-9]*.json'))
    report={}
    manifest=s.HOME/'manifest.json'
    stamps=json.loads(manifest.read_bytes()) if manifest.exists() else {}
    for path in paths:
        record=json.loads(path.read_bytes())
        report[path.stem]=inspect(record,args.native,path,args.rig)
        for label,stamp in record["textures"].items():
            row=dict(pid=path.stem,key=record['key'],glb=record['glb'],**stamp)
            if not args.record:
                assert stamps[stamp['filename']]==row
            stamps[stamp['filename']]=row
    if args.record:
        manifest.write_text(json.dumps(stamps,sort_keys=True,indent=2)+'\n')
    (args.out/'checks.json').write_text(json.dumps(report,indent=2))
    contact(paths,args.out)
    print(len(report),'heads',sum(i['variants'] for i in report.values()),'UV-checked variants')
