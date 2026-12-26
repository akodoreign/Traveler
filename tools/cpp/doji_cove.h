// M474 has a timber quay and two channels that meet the open sea. The
// original collision field defines both the sand berms and the footpaths.
struct Cove {
    static constexpr int W=182,D=56;
    uint16_t field[D][W];
    explicit Cove(fs::path file) {
        std::ifstream f(file,std::ios::binary);
        if(!f.read((char*)field,sizeof field))throw std::runtime_error("bad M474 grid");
    }
    int kind(int i,int j)const{return field[std::clamp(j,0,D-1)][std::clamp(i,0,W-1)];}
    // Distance in metres to the nearest patch of dry ground. Blend the
    // arcs that meet at the corners, retaining the narrow landing at x=19.
    float inland(float x,float z,bool wet)const{
        float d=2.5f;
        int a=int(x*2),b=int(z*2);
        for(int j=b-4;j<=b+4;j++)for(int i=a-4;i<=a+4;i++){
            int id=kind(i,j);
            if((id==8||id==803)!=wet)continue;
            float ds=hypotf(x-(.5f*i+.25f),z-(.5f*j+.25f));
            float k=std::max(0.f,.28f-std::abs(d-ds));
            d=std::min(d,ds)-k*k/1.12f;
        }
        return d;
    }
    // Lay down a fresh turf and sand atlas. Each centre line is sampled
    // from the authored grid, with grit at the margins and a worn track.
    void paint(IWICImagingFactory* factory,fs::path result)const{
        Image im;im.w=W*16;im.h=D*16;im.d.resize(im.w*im.h*4);
        Rng random(474);
        for(int j=0;j<im.h;j++)for(int i=0;i<im.w;i++){
            float x=(i+.5f)/32.f,z=(j+.5f)/32.f;
            float rain=fbm(x*.53f,z*.72f,0,0,99,5);
            float heath=fbm(x*1.34f,z*1.6f,0,0,258,5);
            float shear=fbm(x*2.0f,z*3.3f,0,0,276,4);
            float grit=random.in(-1,1);
            float drag=fbm(x*6.3f+z*4.1f,z*13,0,0,48,3);
            float u=x*2-.5f+.47f*(rain-.5f)+.34f*(shear-.5f)+.078f*grit;
            float v=z*2-.5f+.39f*(heath-.5f)+.21f*(drag-.5f)+.077f*grit;
            int a=int(floorf(u)),b=int(floorf(v));
            float grass=0,sand=0,path=0,total=0;
            for(int k=b-1;k<=b+2;k++)for(int h=a-1;h<=a+2;h++){
                float dist=(u-h)*(u-h)+(v-k)*(v-k);
                float w=std::max(0.f,2.7f-dist);w*=w;
                int id=kind(h,k);
                if(id==194||id==2)path+=w;
                else if(id==226||id==803||id==8)sand+=w;
                else grass+=w;
                total+=w;
            }
            float seed=smooth(.31f,.80f,.68f*rain+.41f*heath+.14f*(drag-.5f));
            V3 turf=mix({26,59,27},{89,108,42},seed);
            turf=turf*(.81f+.33f*drag+.092f*grit+.12f*(shear-.50f));
            if(grit>.935f&&heath>.56f)turf=turf+V3{26,19,4};
            V3 soil=mix({84,51,25},{134,89,46},heath)*(.92f+.17f*shear+.094f*grit);
            V3 shingle=mix({116,85,42},{186,139,77},rain)*(.86f+.27f*drag+.069f*grit);
            if(grit>.982f&&shear>.42f)shingle=shingle+V3{39,35,22};
            V3 col=(turf*grass+soil*path+shingle*sand)*(1/(total*255.f));
            auto p=im.at(i,j);for(int k=0;k<3;k++)p[k]=b8(col[k]);p[3]=255;
        }
        write(factory,(result/"m474_coastal_floor_atlas_coastal_daylight.png").string(),im);
        // Repeating stone strata. Weathering alternates warm ferric streaks
        // with blue-grey slate, following the grain down into exposed faults.
        im.w=im.h=1024;im.d.resize(im.w*im.h*4);
        for(int j=0;j<im.h;j++)for(int i=0;i<im.w;i++){
            float u=(i+.5f)/im.w,v=(j+.5f)/im.h;
            float crack=fbm(7*u,4*v,7,4,34,6);
            float bed=fbm(2*u,13*v+2.1f*crack,2,13,451,5);
            float vein=fbm(21*u+1.7f*bed,8*v+crack,21,8,71,5);
            float joint=std::abs(vein-.46f);
            float iron=smooth(.34f,.76f,bed+.4f*(crack-.5f));
            V3 stone=mix({53,67,78},{86,82,77},iron)*(.67f+.61f*crack+.06f*random.in(-1,1));
            stone=stone*(.83f+.17f*smooth(.001f,.027f,joint));
            if(vein>.68f)stone=stone+V3{18,16,16}*smooth(.68f,.74f,vein);
            auto p=im.at(i,j);for(int k=0;k<3;k++)p[k]=b8(stone[k]/255.f);p[3]=255;
        }
        write(factory,(result/"doji_coastal_sandstone_coastal_daylight.png").string(),im);
    }
    void build(fs::path src,fs::path dst)const;
};

void Cove::build(fs::path src,fs::path dst)const{
    Mesh original=load(src.string());
    SurfaceBuilder s(11);
    // Keep the outer map skirts, the whole portal and every plank of the quay.
    for(int slot=0;slot<3;slot++){
        auto& ids=original.s[slot].idx;
        vector<Id> outer;
        for(size_t i=0;i<ids.size();i+=3){
            V3 a=original.v[ids[i]].p,b=original.v[ids[i+1]].p,c=original.v[ids[i+2]].p;
            if(std::max({a.x,b.x,c.x})<.035f || std::min({a.x,b.x,c.x})>90.965f
                ||std::max({a.z,b.z,c.z})<.035f || std::min({a.z,b.z,c.z})>27.965f)
                outer.insert(outer.end(),ids.begin()+i,ids.begin()+i+3);
        }
        ids.swap(outer);
        s.retain(original,slot);
    }
    for(int k=5;k<=10;k++)s.retain(original,k);
    // The shell is blue slate. Weather the exposed top toward the local vein of stone.
    for(Id k:s.m.s[6].idx){
        auto& v=s.m.v[k];
        v.c[0]=.92f;v.c[1]=.61f;v.c[2]=.39f;
    }
    // Irregular voussoirs set into the hillside around the old blue cave.
    // Leave the full dark recess and the passage below the arch open.
    Rng mason(1474);
    auto block=[&](V3 a,V3 b,V3 n,V3 m,float rise){
        Id first=Id(s.m.v.size());
        float depth=mason.in(.25f,.37f);
        V3 stone=mix({.62f,.44f,.32f},{1.f,.75f,.53f},mason.in(.16f,.87f));
        for(int strip=0;strip<5;strip++){
            float width[]={-.01f,.072f,rise-.099f,rise,rise+.32f};
            float front[]={-.04f,-depth,-depth,-depth*.57f,1.45f};
            float value[]={.31f,.77f,1.f,.78f,.62f};
            for(int end=0;end<2;end++){
                V3 p=(end?b:a)+(end?m:n)*width[strip];
                p.z+=front[strip]+mason.in(-.023f,.023f);
                s.vertex(p,stone*value[strip],.48f*p.x,.52f*(p.y+p.z));
            }
            if(strip){
                Id i=first+2*strip;
                s.square(6,i-2,i,i+1,i-1,true);
            }
        }
        for(Id side=0;side<2;side++){
            Id a0=first+side;
            for(int k=1;k<=3;k++){
                if(side)s.face(6,a0,a0+2*k,a0+2*k+2);
                else s.face(6,a0,a0+2*k+2,a0+2*k);
            }
        }
    };
    auto dir=[](float t){return V3{-cosf(t),sinf(t),0};};
    constexpr int stones=15;
    for(int i=0;i<stones;i++){
        auto a=dir(i*PI_/stones),b=dir((i+1)*PI_/stones);
        V3 middle{45.25f,2.91f,12.55f};
        block(middle+a*1.641f,middle+b*1.641f,a,b,mason.in(.60f,.76f)+(i==7?.18f:0));
    }
    for(int side:{-1,1})for(int j=0;j<2;j++){
        V3 a{45.25f+side*1.641f,1.95f+.48f*j,12.55f},b=a+V3{0,.48f,0};
        if(side==1)std::swap(a,b);
        block(a,b,{float(side),0,0},{float(side),0,0},.72f);
    }
    // Tarred backing below the small gaps between the pier boards.
    Id deck=Id(s.m.v.size());
    for(float z:{.03125f,6.52f})for(float x:{43.502f,47.97f})
        s.vertex({x,1.9375f,z},{.21f,.19f,.17f},x*.67f,z*.77f);
    s.square(7,deck,deck+2,deck+3,deck+1,true);
    constexpr int nx=91*6, nearRows=48,rows=nearRows+40;
    for(int j=0;j<=rows;j++)for(int i=0;i<=nx;i++){
        float x=i/6.f,z=j<nearRows?j/6.f:8+(j-nearRows)*.5f;
        float d=z>8?0:inland(x,z,false), q=z>8?2.5f:inland(x,z,true);
        float swell=fbm(.68f*x,1.25f*z,0,0,125);
        float shift=smooth(.26f,1.1f,d)*(.26f*(swell-.45f)+.056f*sinf(2.88f*x+1.3f*z));
        float fall=smooth(.34f,1.11f,d+shift);
        float y=mixf(2.01855f,.904f,fall);
        float wet=smooth(.00f,.92f,fall+.18f*(swell-.5f));
        float fade=smooth(.15f,1.8f,q+.14f*(swell-.5f));
        V3 tint=mix({.39f,.42f,.46f},mix({1,.90f,.84f},{1,1,1},fade),1-wet);
        if(q<1.3f)y+=.029f*(swell-.4f);
        auto v=s.vertex({x,y,z},tint,x/91,z/28);
        if(i&&j){
            auto a=v-nx-2;
            if(y>1 || s.m.v[a].p.y>1 || s.m.v[v-1].p.y>1 || s.m.v[a+1].p.y>1)
                s.square(3,a,v-1,v,a+1,(i^j)&1);
        }
    }
    // Sink each exposed end of a bank into the sea at the southern
    // map boundary, where the flat traversable centre meets the border mesh.
    for(int i=0;i<nx;i++){
        float x=i/6.f;
        int id=kind(int(2*x+.1f),0);
        if(id!=8)continue;
        Id k=Id(s.m.v.size());
        for(int line=0;line<2;line++)for(int a=0;a<2;a++){
            float u=(i+a)/6.f, d=inland(u,0,false);
            float shift=smooth(.26f,1.1f,d)*(.26f*(fbm(.68f*u,0,0,0,125)-.45f)+.056f*sinf(2.88f*u));
            float h=mixf(2.01855f,.904f,smooth(.34f,1.11f,d+shift));
            h+=.029f*(fbm(.68f*u,0,0,0,125)-.4f);
            s.vertex({u,line?h:.85f,line?0.f:-.47f},line?V3{.85f,.81f,.8f}:V3{.44f,.47f,.49f},u/91,line?.001f:.012f);
        }
        s.square(3,k,k+2,k+3,k+1,true);
    }
    // Read the original cliff profile at the authored half-metre centres.
    // Keep the throat of the dark recess open and carry the rock below the
    // meadow, so each exposed foot has a continuous, unstepped contour.
    float relief[D][W]{};
    for(Id k:original.s[4].idx){
        auto p=original.v[k].p;
        int i=int(2*p.x),j=int(2*p.z);
        if(kind(i,j)!=291)continue;
        if(std::abs(p.x-.5f*i-.25f)<.08f && std::abs(p.z-.5f*j-.25f)<.08f)
            relief[j][i]=std::max(relief[j][i],p.y-2.005f);
    }
    float filtered[D][W]{};
    for(int j=1;j<D-1;j++)for(int i=1;i<W-1;i++){
        if(relief[j][i]<=0)continue;
        float sum=0,weight=0;
        for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){
            float k=(a==0?2.f:1.f)*(b==0?2.f:1.f);
            sum+=relief[j+b][i+a]*k;weight+=k;
        }
        filtered[j][i]=mixf(relief[j][i],sum/weight,.62f);
    }
    constexpr int rx=138*3,rz=29*3;
    for(int z0=0;z0<=rz;z0++)for(int x0=0;x0<=rx;x0++){
        float x=19.25f+x0/6.f,z=13.25f+z0/6.f;
        int i=int(2*x-.49f),j=int(2*z-.49f);
        float a=2*x-.5f-i,b=2*z-.5f-j;
        auto h=[&](int u,int v){return filtered[std::clamp(v,0,D-1)][u];};
        float height=mixf(mixf(h(i,j),h(i+1,j),a),mixf(h(i,j+1),h(i+1,j+1),a),b);
        float strand=fbm(.82f*x,.63f*z,0,0,349,4);
        float chips=fbm(2.3f*x,1.90f*z,0,0,366,3);
        float bench=smooth(.05f,.95f,sinf(6.24f*height+strand*2.1f));
        float rough=smooth(.05f,.53f,height);
        float y=std::min(7.418f,1.93f+height+rough*(.41f*(strand-.43f)+.23f*(chips-.55f)+.067f*bench));
        float moss=smooth(1.9f,.025f,height)*smooth(.14f,.64f,strand+.51f*(chips-.44f));
        V3 tint=mix({.89f,.93f,1},{.48f,.66f,.25f},moss)*(.81f+.19f*chips);
        auto v=s.vertex({x,y,z},tint,x*.29f+z*.093f,1-z*.154f-y*.301f);
        if(z0&&x0){
            auto f=v-rx-2;
            if(y>1.99f || s.m.v[f].p.y>1.99f || s.m.v[v-1].p.y>1.99f || s.m.v[f+1].p.y>1.99f)
                s.square(4,f,v-1,v,f+1,(x0^z0)&1);
        }
    }
    Rng rng(4474);
    for(int j=28;j<D-1;j++)for(int i=1;i<W-1;i++){
        if(kind(i,j)!=291||kind(i,j-1)==291||rng.f()<.45f)continue;
        if(i>79&&i<102)continue;
        float x=.25f+i*.5f,z=.25f+j*.5f;
        // Ground these at the non-walkable toe of a slope. Keep the
        // fragments clear of the entire cave entrance and both side trails.
        for(int k=0;k<5;k++){
            float r=rng.in(.064f,.185f);
            s.rock(4,{x+rng.in(-.17f,.17f),2.012f,z-rng.in(.17f,.245f)},
                r,r*rng.in(.60f,1.31f),{.69f,.71f,.67f},rng);
        }
    }
    s.finish(dst);
}

// The distant scenery bundle on this map contains a second low-resolution
// copy of the inland cliffs. Retain the actual surrounds and the cave seal.
void coveBorder(fs::path src,fs::path dst){
    Mesh m=load(src.string());
    auto& ids=m.s.at(0).idx;
    vector<Id> keep;
    for(size_t i=0;i<ids.size();i+=3){
        float z=0;
        for(int a=0;a<3;a++)z=std::max(z,m.v[ids[i+a]].p.z);
        if(z>=27.5f)keep.insert(keep.end(),ids.begin()+i,ids.begin()+i+3);
    }
    if(keep.empty()||keep.size()>=ids.size())throw std::runtime_error("unexpected cove border");
    ids.swap(keep);
    vector<bool> seen(m.v.size());
    for(auto i:ids)if(!seen[i]){
        auto& p=m.v[i].p;
        p.y=mixf(.28f,p.y,smooth(27.05f,28.1f,p.z));
        seen[i]=true;
    }
    // The former recess cap overlaps the new keystone. Keep its back
    // wall inside the cave so daylight never shows through from behind.
    for(auto i:m.s.at(1).idx)if(!seen[i]){
        auto& a=m.v[i];
        a.p.y-=1.06f;
        a.p.z+=1.42f;
        a.c[0]=.25f;a.c[1]=.24f;a.c[2]=.18f;
        seen[i]=true;
    }
    save(m,dst.string(),nullptr);
}
