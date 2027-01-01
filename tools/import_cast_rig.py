"""Transfer verified CastRig heads to Traveler's skinned model and sparse expression formats."""
from pathlib import Path
import hashlib, io, json, re, struct, sys
import numpy as np
from PIL import Image
import human_fit as h

H = 'resource/native_human/'
def be(i): return struct.pack('>I',i)
def sha(b): return hashlib.sha256(b).hexdigest()
def axis(x): return x[:,[2,1,0]].astype(float)*[1,1,-1]
def unit(x): return x/np.maximum(1e-9,np.linalg.norm(x,axis=1,keepdims=True))

def tangent(x,n,uv,tri):
    a,b,c=tri.T
    s,t=x[b]-x[a],x[c]-x[a]
    du,dv=uv[b]-uv[a],uv[c]-uv[a]
    sign=np.sign(du[:,0]*dv[:,1]-du[:,1]*dv[:,0])[:,None]
    u=(s*dv[:,1:]-t*du[:,1:])*sign
    v=(t*du[:,:1]-s*dv[:,:1])*sign
    d=np.zeros_like(x); e=d.copy()
    for i in (a,b,c):
        np.add.at(d,i,u);np.add.at(e,i,v)
    d-=n*(n*d).sum(1,keepdims=True)
    bad=np.linalg.norm(d,axis=1)<1e-10
    d[bad]=np.cross(n[bad],np.eye(3)[np.argmin(abs(n[bad]),axis=1)])
    d=unit(d)
    return np.rint(np.c_[d,np.where((np.cross(n,d)*e).sum(1)<0,-1,1)]*32767)

def mdl(template,streams,faces,bones):
    count=len(streams[0]);data=template.data
    out=bytearray(data[:10])+be(count*data[18]);o=14
    for _ in range(data[9]):
        attr,kind,_,size=data[o:o+4]
        raw=streams[attr].astype(h.TYPES[kind])
        assert raw.shape==(count,size)
        out+=data[o:o+10]+be(count)+raw.tobytes()
        o+=14+template.stream[attr].nbytes
    out+=data[o:o+4]+bytes([len(faces)])
    for tri in faces:
        assert 0<=tri.min()<=tri.max()<count
        out+=bytes([4,0,0,7])+be(tri.size*4)+be(tri.size)+tri.astype('>u4').tobytes()+be(0)
    out+=be(0)+bytes([len(bones)])
    for name in bones:out+=struct.pack('>H',len(name))+name.encode()
    out+=data[template.bones_end:]
    m=h.Mesh(out)
    assert m.bones==bones and np.all(m.stream[h.WEIGHT].sum(1)==255)
    return out

def encode_weights(weights):
    whole=np.floor(weights*255).astype(int)
    whole[np.arange(len(weights)),weights.argmax(1)]+=255-whole.sum(1)
    assert whole.min()>=0 and whole.max()<=255
    return whole

def expressions(poses,counts):
    out=bytearray(b'FCE2')+be(len(counts))+b''.join(map(be,counts))+be(19)
    for slot in range(1,20):
        runs=[]
        for start,xyz,delta in poses[slot]:
            ids=np.flatnonzero(np.max(abs(delta),axis=1)>1e-6)
            if not len(ids): continue
            for r in np.split(ids,np.where(np.diff(ids)>4)[0]+1):
                sl=slice(r[0],r[-1]+1)
                data=(xyz[sl]+delta[sl]).astype('>f4')
                assert np.isfinite(data).all() and start+r[-1]<min(counts)
                runs.append(be(start+r[0])+be(len(data))+data.tobytes())
        assert 0<len(runs)<=8192,slot
        out+=be(len(runs))+b''.join(runs)
    return out

def load_rig(root,pid):
    meta=json.loads((root/'Motion'/(pid+'.json')).read_bytes())
    report=json.loads((root/'Reports'/(pid+'.json')).read_bytes())
    assert report['errors']==0 and len(report['clipChecks'])==19
    blob=(root/'Heads'/meta['name']).read_bytes()
    assert sha(blob)==meta['hash'] and meta['min_bridge_dot']>0
    n=int.from_bytes(blob[12:16],'little');d=json.loads(blob[20:20+n])
    def raw(i):
        v=d['bufferViews'][i];o=28+n+v.get('byteOffset',0)
        assert 'byteStride' not in v
        return memoryview(blob)[o:o+v['byteLength']]
    def get(i):
        a=d['accessors'][i]
        if 'bufferView' not in a:
            assert a['type']=='VEC3' and a['componentType']==5126
            x=np.zeros((a['count'],3))
            if 'sparse' in a:
                s=a['sparse'];at=s['indices'];v=s['values']
                idx=np.frombuffer(raw(at['bufferView']),{5121:'u1',5123:'<u2',5125:'<u4'}[at['componentType']],count=s['count'],offset=at.get('byteOffset',0))
                x[idx]=np.frombuffer(raw(v['bufferView']),'<f4',count=s['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3)
            return x
        x=np.frombuffer(raw(a['bufferView']),{5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']],offset=a.get('byteOffset',0)).reshape(a['count'],-1)
        return x/255. if a.get('normalized') else x
    joints=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
    assert len(joints)==50 and len(d['animations'])==19
    clips={}
    for slot,a in enumerate(d['animations'],1):
        assert int(a['name'][:2])==slot
        for ch in a['channels']:
            i=d['nodes'][ch['target']['node']]['mesh']
            key=a['samplers'][ch['sampler']]
            values=get(key['output']).reshape(len(get(key['input'])),-1)
            assert np.array_equal(values[1],values[2])
            clips[i,slot]=values[1]
    return d,raw,get,joints,clips,meta

def build(root,pid,key,output,coif):
    d,raw,get,joints,clips,meta=load_rig(root,pid)
    face=h.table('native_human/index.json')[key]['face']
    folder=output/H; (folder/'tex').mkdir(exist_ok=True,parents=True)
    (folder/'expressions').mkdir(exist_ok=True)
    poses={i:[] for i in range(1,20)}
    bones=['head'];parts=[];offset=0
    roles={'Skin head':'skin','Eyes':'eyes','Mouth':'mouth','Lower carrier | body tint':'carrier','Hair':'lashes','Whiskers':'whiskers'}
    labels=[roles[m['name']] for m in d['materials']]
    attrs=[0,1,2,4,6,7,8]
    streams={a:[] for a in attrs}
    slots=[[] for m in d['materials']]
    for i,mesh in enumerate(d['meshes']):
        assert mesh['name'] in ['Face','Eyes','Socket']
        for pr in mesh['primitives']:
            at={k:get(v) for k,v in pr['attributes'].items()}
            P=axis(at['POSITION'])/.0128;N=unit(axis(at['NORMAL']))
            mat=pr['material']; label=labels[mat]
            if label=='eyes':mat=labels.index('eyes')  # Restore iris on UV0 with corneal normal map.
            tri=get(pr['indices']).reshape(-1,3).astype(int)
            slots[mat].append(tri+offset)
            tex=d['materials'][mat]['pbrMetallicRoughness'].get('baseColorTexture',{})
            uv=at.get('TEXCOORD_'+str(tex.get('texCoord',0)),np.zeros((len(P),2))).astype(float)
            J=at['JOINTS_0'];W=at['WEIGHTS_0']
            assert np.allclose(W.sum(1),1,atol=1e-5)
            indices=np.zeros_like(J)
            for j in np.unique(J[W>0]):
                name=joints[j]
                if name not in bones:bones.append(name)
                indices[J==j]=bones.index(name)
            color=np.full((len(P),4),255.)
            if 'COLOR_0' in at:color[:,:3]=np.rint(at['COLOR_0'][:,:3].clip(0,1)*255)
            for a,v in zip(attrs,[P,np.rint(N*32767),color,uv,indices,encode_weights(W),tangent(P,N,uv,tri)]):streams[a].append(v)
            for slot in poses:
                if (i,slot) not in clips:continue
                values=clips[i,slot];delta=np.zeros_like(P)
                for j in np.flatnonzero(values):
                    delta+=values[j]*axis(get(pr['targets'][j]['POSITION']))/.0128
                poses[slot].append((offset,P,delta))
            offset+=len(P)
    native={a:np.concatenate(v) for a,v in streams.items()}
    faces=[np.vstack(tris) for tris in slots if tris]
    material=[]
    for i,mat in enumerate(d['materials']):
        if not slots[i]:continue
        label=labels[i];pm=mat['pbrMetallicRoughness']
        assert mat['name'] in ('Skin head','Mouth','Eyes','Hair','Lower carrier | body tint','Whiskers')
        tint=bytes(np.rint(255*np.array(pm.get('baseColorFactor',[1]*4))).astype('u1')).hex()
        refs=['null']*3
        for j,field in enumerate((pm.get('baseColorTexture'),mat.get('normalTexture'))):
            if not field:continue
            img=d['images'][d['textures'][field['index']]['source']]
            name=face+'_'+label+('_n.png' if j else '_srgb.png')
            refs[j]='"tex/'+name+'"'
            im=Image.open(io.BytesIO(raw(img['bufferView'])))
            im.save(folder/'tex'/name,compress_level=3)
        mask='\n        alphatest = 1\n        cullface = SK_OFF' if mat.get('alphaMode')=='MASK' else ('\n        cullface = SK_OFF' if mat.get('doubleSided') else '')
        material.append(f'''    {{
        name = "{label}"
        tec = "pbr.basic"
        mtype = {2 if label=='skin' else 0}
        basecol = 0x{tint}
        rough = {0.32 if label=='eyes' else 0.74 if label=='carrier' else 0.68}
        metal = 0.0
        mparam = {"0xf26f4fff" if label=="skin" else "0xff120000" if label=="eyes" else "0xff000000"}
        texmap = { '0x00030000' if refs[1]!='null' else '0' }
        texture0 = {refs[0]}
        texture1 = {refs[1]}
        texture2 = null{mask}
    }}''')
    counts=[];outfiles=[]
    for path in sorted(h.packs()[1]):
        if not path.startswith(H+face) or not path.endswith('.mdl'):continue
        stem=Path(path).stem
        m,mt=h.mesh('native_human/'+stem)
        text=h.read(H+stem+'.pm').decode().replace('\r','')
        blocks=re.findall(r'\{[^{}]*\}',text[text.index('material'):])
        data={a:[native[a]] for a in attrs}
        ff=list(faces);mats=list(material);nv=offset
        positions,select=coif(m,stem,face,key,pid)
        boneList=list(bones)
        for idx,materialinfo in enumerate(mt):
            label=materialinfo['name']
            if label not in ('hair','worn'):continue
            tri=m.faces[idx].astype(int)
            if label=='hair':tri=tri[select[tri].all(1)]
            if len(tri)==0:continue
            ids,local=np.unique(tri.ravel(),return_inverse=True)
            ff.append(local.reshape(-1,3)+nv);nv+=len(ids)
            mats.append('    '+blocks[idx])
            for a in attrs:
                x=m.stream[a][ids]
                if a==0:x=positions[ids]
                if a==6:
                    remap=np.zeros(len(m.bones),int)
                    for j in np.unique(x):
                        name=m.bones[j]
                        if name not in boneList:boneList.append(name)
                        remap[j]=boneList.index(name)
                    x=remap[x]
                data[a].append(x)
        # These cuts use scalp albedo. The old hair slot contains only facial
        # features supplied by the new rig. Never drop selected locks or gear.
        if len(mats)==len(material):
            assert not np.any(select),stem
            if key!='side_yosai':
                assert key in {'side_akuja','side_hiro','side_ferryman','side_pilgrimagent'},stem
                # 1,560 brow strips (8 vertices) and 96 lashes (10 vertices).
                hair,=[t for mat,t in zip(mt,m.faces) if mat['name']=='hair']
                assert len(hair)==10128 and np.unique(hair).size==1560*8+96*10,stem
            assert not any(mat['name']=='worn' and len(tri) for mat,tri in zip(mt,m.faces)),stem
        out=mdl(m,{a:np.concatenate(x) for a,x in data.items()},ff,boneList)
        (folder/(stem+'.mdl')).write_bytes(out)
        header='/// CastRig '+pid+' '+meta['hash']+'\nreturn {\nmodeldata = "'+stem+'.mdl"\nbnd = [0.0,52.5,0.0,125.0,112.5,125.0]\nmaterial = [\n'
        (folder/(stem+'.pm')).write_bytes((header+',\n'.join(mats)+'\n]\n}\n').encode())
        counts.append(nv);outfiles.append(stem)
    assert counts
    fce=expressions(poses,counts)
    owner='side_kage_ch3' if key=='side_kage' else key
    (folder/'expressions'/(owner+'.fce')).write_bytes(fce)
    body=h.read(H+key+'.pm')
    tone=meta['skin']['nativeBaseColor'].encode()
    def tint(m):
        return re.sub(rb'basecol = 0x[0-9a-fA-F]{8}',b'basecol = '+tone,m[0])
    out=re.sub(rb'\{[^{}]*?name = "[^"]*_(?:core|hands|neck|throat)"[^{}]*?\}',tint,body)
    assert out.count(tone)>=2
    (folder/(key+'.pm')).write_bytes(out)
    for other in {owner,h.table('native_human/index.json')[key].get('skin',key)}-{key}:
        body=h.read(H+other+'.pm')
        out=re.sub(rb'\{[^{}]*?name = "[^"]*_(?:core|hands|neck|throat)"[^{}]*?\}',tint,body)
        assert out.count(tone)>=2
        (folder/(other+'.pm')).write_bytes(out)
    info=dict(pid=pid,key=key,sha256=meta['hash'],variants=outfiles,counts=counts,skin=tone.decode(),vertices=offset)
    (output/(pid+'.json')).write_text(json.dumps(info,indent=2))
    print(pid,key,counts,len(fce),bones,flush=True)
    h.mesh.cache_clear()
