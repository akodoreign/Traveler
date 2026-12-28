"""Check the human roster, shared faces, wardrobe, expression data and decal bakes in a release."""
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

H = 'resource/native_human/'

def check(project, art, generation=None, loose=None):
    read = loose or (lambda path: (project / path).read_bytes())
    index = json.loads(((generation or project / 'rtpacks') / 'active.json').read_bytes())
    entries = index['entries']
    assets = generation or project / 'rtpacks' / index['generation']
    assert assets.name == index['generation']
    if loose is None:
        assert not any(f.suffix in {'.pm', '.mdl', '.png', '.mot'}
                       for f in (project / H).rglob('*') if f.is_file())

    def fetch(path):
        shard, offset, size, raw, crc = entries[path]
        with (assets / shard).open('rb') as stream:
            stream.seek(offset)
            data = zlib.decompress(stream.read(size))
        assert len(data) == raw and zlib.crc32(data) == (int(crc) & 0xffffffff), path
        return data

    roster = json.loads(read(H + 'index.json'))
    atlas = json.loads((art / 'atlas.json').read_bytes())
    roles = json.loads((art / 'roles.json').read_bytes())
    script = read('plugin/rokugan/RokuganNativeChara.sk').decode()
    contracts = dict(re.findall(r'(hire\d+) = \{ [^}]*?face="(\w+)"', script))
    assert len(contracts) == 30
    assert set(roles) == set(roster) | set(contracts)
    assert set(roles.values()) == set(atlas)
    assert len(set(v['svg'] for v in atlas.values())) == len(atlas)
    controls = dict(re.findall(r'(\w+)="(\w+)"', script.split('local faceOwners = {')[1].split('};')[0]))
    assert controls == {k:v for k,v in roles.items() if k != v}
    assert '"_body.pm"' not in script
    for k, owner in roles.items():
        face = roster[k]['face'] if k in roster else contracts[k]
        assert face in (owner+'_modelled_portrait_face', owner+'_portrait_face'), (k,face)
        assert H+face+'.mdl' in entries and H+face+'.pm' in entries
        assert H+roster.get(k,{}).get('skin', k)+'.pm' in entries, k
        for attr in ('hatFace','hat','portraitMask','mask'):
            item = roster.get(k,{}).get(attr)
            if item:
                assert all(H+item+ext in entries for ext in ('.pm','.mdl')), (k,item)
        for ext in ('.pm','.mdl'):
            assert 'resource/native_chara/'+k+'_body'+ext not in entries

    variants = 0
    faces = {**{k:r['face'] for k,r in roster.items()}, **contracts}
    models = {v:k for k,v in faces.items() if roles[k] == k}
    sizes = {}
    for owner, entry in atlas.items():
        sheet = art / 'sheets' / (owner + '.svg')
        assert hashlib.sha256(sheet.read_bytes()).hexdigest() == entry['svg'], owner
        tex = H+'tex/'+entry['texture']
        assert hashlib.sha256(fetch(tex)).hexdigest() == entry['result'], owner
        fce = read(H+'expressions/'+owner+'.fce')
        magic,n = struct.unpack_from('>4sI', fce)
        assert magic == b'FCE2' and 1 <= n <= 48, owner
        sizes[owner] = struct.unpack_from('>'+'I'*n, fce, 8)
        assert struct.unpack_from('>I', fce, 8+4*n)[0] == 19, owner

    for path in entries:
        if not path.startswith(H) or not path.endswith('.mdl'):
            continue
        stem = Path(path).stem
        match = re.fullmatch(r'(.+_face)(?:_.*)?', stem)
        if not match:
            continue
        owner = models[match[1]]
        material = fetch(H+stem+'.pm').decode()
        assert '"'+stem+'.mdl"' in material and 'tex/'+atlas[owner]['texture'] in material, stem
        count = struct.unpack_from('>I',fetch(path),24)[0]
        assert count in sizes[owner], (stem,count,sizes[owner])
        variants += 1
    tailoring = json.loads(read('resource/native_tailoring/index.json'))
    for name in ('headFits','hatFits'):
        for key, seat in tailoring[name].items():
            for face in list(seat.get('faces',{}).values())+[seat.get('face')]:
                if face:
                    assert H+face+'.mdl' in entries, (key,face)
    print('Verified',len(roles),'roles,',len(atlas),'unique sheets and',variants,'fitted head meshes')

if __name__ == '__main__':
    tools = Path(__file__).resolve().parent
    check(tools.parent / '_tools/rpgcobo-tool/project', tools / 'cpp/portrait_kit/decals')
