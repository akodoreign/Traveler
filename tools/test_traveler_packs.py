"""Verify the release roster and its fitted, packed Traveler assets offline."""
import hashlib
import json
import re
import zlib
from pathlib import Path

def check(project, sheets, generation=None):
    index=json.loads(((generation or project/'rtpacks')/'active.json').read_bytes())
    packed=index['entries']
    assets=generation or project/'rtpacks'/index['generation']
    human='resource/native_human/'
    names=json.loads((project/human/'index.json').read_bytes())
    decals=json.loads((sheets/'atlas.json').read_bytes())

    def load(key):
        shard,start,n,size,crc=packed[key]
        assert not (project/key).exists(), key
        with (assets/shard).open('rb') as src:
            src.seek(start)
            data=zlib.decompress(src.read(n))
        assert len(data)==size and (zlib.crc32(data)&0xffffffff)==(int(crc)&0xffffffff), key
        return data

    allowed=set()
    for who in ('natsuko','rensei','gendo','shizue','haruki','mitsue','tamotsu','sayo'):
        k='trav_'+who
        entry=names[k]
        face=entry['face']
        assert face==k+'_modelled_portrait_face'
        assert not any('resource/native_chara/'+k+'_body'+ext in packed for ext in ('.mdl','.pm'))
        body=k+('_female' if who in ('natsuko','shizue','sayo','mitsue') else '_male')+'_kit_body.mdl'
        assert body.encode() in load(human+entry.get('skin',k)+'.pm')
        load(human+body)
        cuts=['','_ring','_hat']
        if who in ('natsuko','shizue'):
            cuts.append('_tied')
        if who=='gendo':
            cuts.extend(['_mask','_hat_mask'])
        for cut in cuts:
            model=face+cut
            allowed.add(model)
            pm=load(human+model+'.pm').decode()
            assert f'"{model}.mdl"' in pm
            load(human+model+'.mdl')
            if who=='gendo':
                assert ('_worn' in pm)==('mask' not in cut)
            textures=re.findall(r'texture\d+\s*=\s*"([^"]+)"',pm)
            assert 'tex/'+decals[k]['texture'] in textures
            for tex in textures:
                assert human+tex in packed, tex
        assert hashlib.sha256(load(human+'tex/'+decals[k]['texture'])).hexdigest()==decals[k]['result']
        assert hashlib.sha256((sheets/'sheets'/(k+'.svg')).read_bytes()).hexdigest()==decals[k]['svg']
    for key in packed:
        if re.fullmatch(human+r'trav_[a-z]+_(?:(?:modelled_)?portrait_face(?:_[\w]+)?|face|fitted_body|body_hd)\.(?:pm|mdl)',key):
            assert Path(key).stem in allowed, key
    print('Packed roster verified for eight Travelers and',len(allowed),'head variants')

if __name__=='__main__':
    tools=Path(__file__).resolve().parent
    check(tools.parent/'_tools/rpgcobo-tool/project',tools/'cpp/portrait_kit/decals')

