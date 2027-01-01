"""Validate eye proofs at frontal projection. Produce a named comparison sheet."""
import argparse, json
import numpy as np
from PIL import Image, ImageDraw
import studio as s


def verify(folder,stamps):
    cards=[]
    for path in sorted(folder.glob('[PHN][0-9]*.json')):
        meta=json.loads(path.read_bytes())
        pid=meta['pid']
        png=folder/'resource/native_human/tex'/meta['filename']
        assert s.sha(png.read_bytes())==meta['result']
        assert stamps[png.name]['source_pixels']==meta['source']
        a,b=meta['eyes']
        assert abs(a['iris_diameter_mm']-b['iris_diameter_mm'])<.04
        for j,eye in enumerate(meta['eyes']):
            assert eye['svg']==s.sha((folder/'sheets'/f'{pid}_{j}.svg').read_bytes())
        if 'skin' in meta:
            skin=meta['skin']
            assert s.sha((png.parent/skin['filename']).read_bytes())==skin['result']
            assert stamps[skin['filename']]['source_pixels']==skin['source']
            assert s.sha((folder/'sheets'/f'{pid}_skin.svg').read_bytes())==skin['svg']
        proof=Image.open(folder/f'{pid}-proof.png')
        for x in [240,720]:
            image=np.asarray(proof)
            y=144
            v,u=np.ogrid[:image.shape[0],:image.shape[1]]
            r=np.hypot(u-x,v-y)/110
            pupil=image[(r<meta['pupil']*.008) & (v>=y)].mean()
            iris=image[(r>.55)&(r<.80)&(v>=y)].mean()
            white=image[(r>1.32)&(r<1.68)].mean()
            assert 0<pupil<iris<white,(pid,pupil,iris,white)
        name=stamps[png.name]['key'].removeprefix('trav_').removeprefix('side_')
        cards.append((pid,name,meta['pupil'],proof.crop((32,0,448,288))))
    return cards


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folders',nargs='*',default=['daylight','daylight24','garnet'])
    args=ap.parse_args()
    stamps=json.loads((s.HOME/'manifest.json').read_bytes())
    for name in args.folders:
        folder=s.REVIEW/name
        cards=verify(folder,stamps)
        print(name,len(cards))
        cards.sort(key=lambda row:(row[0][0]!='P',row[0]))
        for page,offset in enumerate(range(0,len(cards),16),1):
            batch=cards[offset:offset+16]
            cols=min(4,len(batch))
            sheet=Image.new('RGB',(cols*326+12,((len(batch)+cols-1)//cols)*255+12),'#17191c')
            draw=ImageDraw.Draw(sheet)
            for j,(pid,title,ratio,proof) in enumerate(batch):
                x,y=12+(j%cols)*326,12+(j//cols)*255
                sheet.paste(proof.resize((314,217),Image.Resampling.LANCZOS),(x,y))
                draw.text((x,y+220),f'{pid}   {title}',fill='#f0e1cd',font_size=16)
                draw.text((x+270,y+220),f'{ratio}%',fill='#b8c2d3',font_size=15)
            sheet.save(folder/f'iro-{page:02}.png')

