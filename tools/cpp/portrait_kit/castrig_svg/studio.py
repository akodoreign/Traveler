"""Author and rasterize color decals on the active CastRig material charts."""
from pathlib import Path
import argparse, io, json, random, sys
import numpy as np
from PIL import Image, ImageChops

HOME = Path(__file__).resolve().parent
TOOLS = HOME.parents[2]
REVIEW = TOOLS.parent / ".git/traveler-local/next514/makeup"
sys.path[:0] = [str(TOOLS), str(REVIEW / "vendor")]
import resvg_py
import human_fit as h
from import_cast_rig import load_rig, sha, axis
from layers import hair_art, skin_art

# Key suffix, iris midtone and reflected fiber, pupil radius, shade opacity
LOOK = {
    100: ("natsuko", "68402a", "ca9254", 47, .64),
    101: ("rensei", "50616f", "a2b8c5", 46, .52),
    102: ("gendo", "565032", "ac9860", 49, .55),
    103: ("shizue", "744128", "d28b47", 47, .56),
    104: ("haruki", "533327", "b5875d", 49, .56),
    105: ("mitsue", "58362b", "c89870", 48, .51),
    106: ("tamotsu", "4f3024", "af7149", 46, .66),
    107: ("sayo", "653c26", "ce844b", 51, .52),
    120: ("sachiko", "9c5720", "f3b247", 45, .61),
    121: ("ryoichi", "694026", "b7875b", 47, .57),
    123: ("goro", "5c5844", "afa883", 49, .56),
    124: ("michio", "976322", "e8b554", 48, .54),
    125: ("gonta", "503124", "bc804e", 49, .59),
    126: ("kage", "41251c", "a56439", 48, .64),
    127: ("gusai", "754321", "d39953", 45, .62),
    128: ("lionrider", "696032", "ca973e", 45, .56),
    129: ("kafu", "926222", "e8b348", 48, .55),
    130: ("hiruto", "895119", "e9ae44", 44, .64),
    131: ("ashimita", "9a491c", "ee9d3b", 49, .59),
    132: ("yosai", "4a2f22", "c0804a", 48, .55),
    133: ("hayato", "603b2d", "ab8265", 46, .54),
    134: ("ushimo", "563321", "b28454", 48, .57),
    135: ("sanro", "442e26", "a27353", 49, .62),
    136: ("rui", "205756", "6cd7c8", 48, .54),
    137: ("kasiko", "963314", "fb813a", 47, .54),
    138: ("akodorin", "805521", "e8b45a", 50, .55),
    139: ("haku", "523526", "b37047", 46, .65),
    140: ("ryuko", "624631", "b99061", 46, .59),
    141: ("hanae", "92571c", "f7bf5e", 48, .53),
}


def svg(title, size, elements):
    w, h = size
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">\n'
            f'<title>{title}</title>\n' + '\n'.join(elements) + '\n</svg>\n')


def paint(base, sheet):
    ink = Image.open(io.BytesIO(resvg_py.svg_to_bytes(
        svg_string=sheet, width=base.width, height=base.height, skip_system_fonts=True)))
    assert ink.mode == 'RGBA' and ink.size == base.size
    box = ink.getbbox()
    if not box:
        raise ValueError("Empty decal")
    layer = ink.crop(box)
    result = base.copy()
    crop = base.crop(box)
    blended = Image.composite(layer.convert("RGB"), crop.convert("RGB"), layer.getchannel('A'))
    if 'A' in base.getbands():
        blended.putalpha(crop.getchannel('A'))
    result.paste(blended, box)
    assert ImageChops.difference(crop.convert("RGB"), blended.convert("RGB")).getbbox()
    return result, box


def material(d, raw, get, part):
    mat = d['materials'][part['material']]['pbrMetallicRoughness']['baseColorTexture']
    name = "TEXCOORD_" + str(mat.get('texCoord', 0))
    source = d['textures'][mat['index']]['source']
    image = Image.open(io.BytesIO(raw(d['images'][source]['bufferView'])))
    return image, name, get(part['attributes'][name])


def gaze(base, notes):
    # Translate the source iris as well, with displacement fading into the
    # surrounding sclera. Avoid a second limb and a second pupil edge.
    im = base.copy()
    for x,y,rx,ry in notes["rings"]:
        dy = round(ry * notes["down"])
        box = tuple(round(v) for v in (x-1.66*rx,y-1.66*ry,x+1.66*rx,y+1.66*ry))
        crop = base.crop(box)
        src = crop.transform(crop.size, Image.Transform.AFFINE, (1,0,0,0,1,-dy))
        v,u = np.ogrid[:crop.height,:crop.width]
        r = np.hypot((u+box[0]-x)/rx,(v+box[1]-y-dy*.5)/ry)
        a = np.clip((1.49-r)/.28, 0, 1)
        mask = Image.fromarray(np.rint(255*a*a*(3-2*a)).astype('uint8'))
        im.paste(src,box,mask)
    return im


def eyes(d, raw, get, idx):
    # The front pole of each eye is a vertex on the round corneal chart.
    # Measure the active albedo mapping on its limbus, including UV1 anisotropy.
    _, mid, gold, pupil, dim = LOOK[idx]
    rng = random.Random(idx)
    specs = []
    down = {100:.255,101:.215,102:.22,103:.225,104:.24,105:.215,106:.23,107:.24}.get(idx, .225)
    elements = ['''<defs>
<radialGradient id="shade">
 <stop offset="0.49" stop-color="#443a37"/>
 <stop offset="0.7" stop-color="#4c3f39"/>
 <stop offset="1" stop-color="#594344" stop-opacity="0"/>
</radialGradient>
<linearGradient id="lid" x2="0" y2="1">
 <stop offset="0" stop-color="#241d24" stop-opacity=".63"/>
 <stop offset=".43" stop-color="#2e2625" stop-opacity=".28"/>
 <stop offset=".64" stop-color="#503324" stop-opacity=".01"/>
 <stop offset="1" stop-color="#422a25" stop-opacity=".28"/>
</linearGradient>
<radialGradient id="ring">
 <stop offset=".46" stop-color="#1b1315"/>
 <stop offset=".565" stop-color="#GOLD" stop-opacity=".79"/>
 <stop offset=".72" stop-color="#GOLD" stop-opacity=".35"/>
 <stop offset=".87" stop-color="#MID" stop-opacity=".73"/>
 <stop offset=".96" stop-color="#241b1b" stop-opacity=".86"/>
 <stop offset="1" stop-color="#251c1e" stop-opacity="0"/>
</radialGradient>
</defs>'''.replace("GOLD", gold).replace("MID", mid)]
    for j, part in enumerate(next(m for m in d['meshes'] if m['name']=='Eyes')['primitives']):
        # Material 2 is the high-resolution cornea map also used by the tear line.
        # Nine rigs override it on the eyeballs only. Their alternate UV1 crop
        # clips at the limbus. Restore each iris color on the native UV0 instead.
        slot = next(i for i,m in enumerate(d['materials']) if m['name']=='Eyes'
                    and m['pbrMetallicRoughness']['baseColorTexture'].get('texCoord',0)==0)
        source = d['materials'][part['material']]['pbrMetallicRoughness']['baseColorTexture']
        original = source.get("texCoord",0)
        base, channel, uv = material(d, raw, get, dict(part,material=slot))
        assert channel == 'TEXCOORD_0'
        normal = get(part['attributes']['TEXCOORD_0'])
        xy = normal - (normal.min(0)+normal.max(0))/2
        r = np.linalg.norm(xy, axis=1)
        pole = r.argmin()
        assert r[pole] < .001 and .24 < r.max() < .25
        center = uv[pole] * base.size
        ring = abs(r - r.max()*.341) < .004
        matrix = np.linalg.lstsq(xy[ring], (uv[ring]-uv[pole])*base.size, rcond=None)[0]
        assert abs(matrix[0,1])+abs(matrix[1,0]) < 5
        rx, ry = np.diag(matrix) * r.max()*.341
        assert min(rx,ry) > 25 and np.mean(base.getpixel(tuple(center.astype(int)))[:3]) < 40
        specs.append([round(float(x),3) for x in [*center,rx,ry]])
        center[1] += round(ry*down)
        elements.append(f'<g id="eye{j}" transform="translate({center[0]:.3f} {center[1]:.3f}) scale({rx/100:.6f} {ry/100:.6f})">')
        # Keep the capillaries visible through the warm, shaded sclera.
        elements.append(f'<ellipse rx="270" ry="191" fill="url(#shade)" opacity="{dim+.08:.2f}"/>')
        elements.append('<circle r="106" fill="url(#ring)"/>')
        elements.append('<g id="fibers%d" fill="none" stroke-linecap="round">' % j)
        for i in range(260):
            a = rng.uniform(0,360)
            color = rng.choice([gold, gold, mid, "1c1212", "ffc684" if int(gold[:2],16)>int(gold[-2:],16) else "c3dfee"])
            start = rng.uniform(pupil+1, 78)
            stop = rng.uniform(max(start+4,80),95)
            width = rng.uniform(.42,2.42)
            elements.append(f'<path transform="rotate({a:.2f})" d="M0 {start:.1f}q{rng.uniform(-5,5):.1f} 6 {rng.uniform(-3,3):.1f} {stop-start:.1f}" stroke="#{color}" stroke-width="{width:.1f}" opacity="{rng.uniform(.08,.58):.2f}"/>')
        elements.extend(['</g>', f'<circle r="{pupil}" fill="#100d10" opacity=".94"/>',
                         '<ellipse rx="107" ry="101" fill="url(#lid)"/>',
                         '<ellipse cx="-28" cy="-30" rx="10" ry="7.5" fill="#ffedd5" opacity=".81"/>',
                         '<circle cx="-11" cy="-21" r="3.2" fill="#fff8ee" opacity=".65"/>', '</g>'])
    assert len(specs) == 2
    return base, svg(f"P{idx} • eyes • {channel}", base.size, elements), dict(channel=channel, original=original, rings=specs, down=down)


def skin(d,raw,get,idx):
    part = next(m for m in d["meshes"] if m["name"]=="Face")["primitives"][0]
    base,channel,uv = material(d,raw,get,part)
    pos = axis(get(part['attributes']['POSITION']))/.0128
    model = next(m for m in d['meshes'] if m['name']=='Eyes')
    eye = axis(get(model['primitives'][0]['attributes']['POSITION']))/.0128
    pole = eye[eye[:,0].argmax()]
    marks = [(419,268),(480,422),(444,315)] if idx==132 else [(410,336),(480,510),(390,426)]
    landmarks = []
    for point in marks:
        vertex = int(np.linalg.norm(uv*960-point,axis=1).argmin())
        assert np.linalg.norm(uv[vertex]*960-point)<6
        landmarks.append(vertex)
    lid,lip,cheek = pos[landmarks]
    assert .12 < lid[1]-pole[1] < .65 and abs(abs(lid[2])-abs(pole[2]))<.65
    assert abs(lip[2]) < .2 and 3.3 < pole[1]-lip[1] < 5.4
    assert lip[1] < cheek[1] < lid[1]
    return base, svg(f'P{idx} skin • {channel}',(960,960),skin_art(idx)),dict(channel=channel,landmarks=landmarks)


def original_hair(args,name):
    # Read unmodified packed hair once. Future builds reuse that snapshot,
    # independent of which color maps are now active in game.
    cache = (args.original_hair or args.out/'sources')/name
    if args.original_hair or cache.exists():
        data = cache.read_bytes()
    else:
        data = h.read('resource/native_human/tex/'+name)
    base = Image.open(io.BytesIO(data))
    if (HOME/'manifest.json').exists():
        stamp = json.loads((HOME/'manifest.json').read_bytes()).get(name)
        if stamp and stamp['source_pixels']!=sha(base.tobytes()):
            raise ValueError(f'Unrecognized hair base for {name}. Restore the original source cache.')
    if not cache.exists():
        cache.parent.mkdir(parents=True,exist_ok=True)
        cache.write_bytes(data)
    return base


def hair(face,idx,args):
    name = face+'_hair_srgb.png'
    mesh,materials = h.mesh('native_human/'+face)
    j = next(i for i,m in enumerate(materials) if m["name"]=="hair")
    uv = mesh.stream[4][np.unique(mesh.faces[j])]
    assert uv.min()>=0 and uv.max()<=1
    bounds = np.rint(np.r_[uv.min(0),uv.max(0)]*960).astype(int).tolist()
    h.mesh.cache_clear()
    base = original_hair(args,name)
    return base,svg(f'P{idx} hair',(960,960),hair_art(idx,bounds)),dict(channel="TEXCOORD_0",uv_bounds=bounds)


def build(args, idx, named=None):
    if named:
        pid,key,face = named
    else:
        pid = f"P{idx}"
        key = ("trav_" if idx < 120 else "side_") + LOOK[idx][0]
        face = h.table('native_human/index.json')[key]['face']
    d,raw,get,_,_,meta = load_rig(args.rig, pid)
    if args.out.resolve()==args.native.resolve():
        raise ValueError('Output must be separate from the native staging folder')
    folder = args.out / 'resource/native_human/tex'
    folder.mkdir(parents=True, exist_ok=True)
    sheets = HOME / 'sheets'
    sheets.mkdir(exist_ok=True)
    record = dict(key=key, glb=meta['hash'], textures={})
    previous = args.out / (pid+'.json')
    if previous.is_file() and set(args.layers)!=set(('eyes','skin','hair')):
        old = json.loads(previous.read_bytes())
        assert old['key']==key and old['glb']==meta['hash']
        record['textures'].update(old['textures'])
    for label, artist in [('eyes', eyes),('skin', skin),('hair', hair)]:
        if label not in args.layers:
            continue
        base, design, notes = hair(face,idx,args) if label=="hair" else artist(d,raw,get,idx)
        if named:
            design = design.replace(f"P{idx} ",pid+" ")
        name = f'{face}_{label}_srgb.png'
        source = args.native / 'resource/native_human/tex' / name
        if source.exists() and label!="hair":
            test = Image.open(source)
            if test.size != base.size or test.mode != base.mode or test.tobytes()!=base.tobytes():
                raise ValueError(f"Unexpected source bytes for {name}")
        path = sheets / f'{pid}_{label}.svg'
        if args.author:
            path.write_bytes(design.encode())
        stamp = json.loads((HOME/'manifest.json').read_bytes()).get(name) if (HOME/'manifest.json').exists() else None
        if stamp and stamp['source_pixels'] != sha(base.tobytes()):
            raise ValueError(f"Unexpected source for {name}")
        result,box = paint(gaze(base,notes) if label=="eyes" else base, path.read_text(encoding='utf8'))
        if idx==100 and label=='skin':
            # Untouched strip along Natsuko's bridge scar, excluding the cheeks.
            for i in range(399,562):
                y = 393 + min(abs(i-480)*.30,18)
                protected = tuple(round(q*base.width/960) for q in (i,y-4,i+1,y+5))
                if base.crop(protected).tobytes()!=result.crop(protected).tobytes():
                    raise ValueError("Bridge scar touched")
        output = folder / name
        blob=io.BytesIO()
        result.save(blob, format="PNG", compress_level=3)
        record['textures'][label] = dict(filename=name, source_pixels=sha(base.tobytes()),
            svg=sha(path.read_bytes()), result=sha(blob.getvalue()), bounds=box, **notes)
        if stamp and stamp['svg']==record['textures'][label]['svg'] and stamp['result']!=record['textures'][label]['result']:
            raise ValueError(f"Raster drift for {name}")
        output.write_bytes(blob.getvalue())
        if label in ('skin','hair'):
            roi = (320,270,640,560) if label=='skin' else (130,135,770,715)
            if idx==132 and label=='skin':
                roi=(320,200,640,490)
            crop=tuple(round(q*base.width/960) for q in roi)
            preview=Image.new("RGB",(960,435))
            for i,im in enumerate([base,result]):
                preview.paste(im.crop(crop).resize((480,435),Image.Resampling.LANCZOS),(480*i,0))
            preview.save(args.out / (pid+'-'+label+'.png'))
        if label=='eyes':
            x,y,rx,ry = notes['rings'][0]
            crop = tuple(round(v) for v in (x-rx*2,y-ry*1.25,x+rx*2,y+ry*1.25))
            preview = Image.new('RGB',(960,300))
            for i,im in enumerate([base,result]):
                preview.paste(im.crop(crop).resize((480,300),Image.Resampling.LANCZOS),(480*i,0))
            preview.save(args.out / (pid+'-eyes.png'))
    (args.out / (pid+'.json')).write_text(json.dumps(record, indent=2))
    print(pid, key, flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rig', type=Path, default=Path('E:/TravelerStage/results/PhotoHuman-Gendo-0101/CastRig'))
    ap.add_argument('--native', type=Path, default=REVIEW.parent/'heads')
    ap.add_argument('--out', type=Path, default=REVIEW)
    ap.add_argument('--original-hair',type=Path)
    ap.add_argument('--author', action='store_true', help='Replace the source SVGs with the default designs')
    ap.add_argument('--layers', type=lambda x:x.split(','), default='eyes,skin,hair')
    ap.add_argument('ids', nargs='*', type=int)
    args=ap.parse_args()
    for idx in args.ids or LOOK:
        build(args,idx)
