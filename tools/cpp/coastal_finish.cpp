// Travel from an open, maritime bluff to the Frostsplit Shrine.
// See tools/coastal_finish.py for the two unmodified source meshes and map grid.
#include "nature_paint.h"
#include <filesystem>
namespace fs=std::filesystem;
using Id=uint32_t;

struct SurfaceBuilder {
    Mesh m;
    explicit SurfaceBuilder(int count){m.uvdim=2;m.s.resize(count);}
    Id vertex(V3 p,V3 col,float u,float v){
        Vert a{};a.p=p;a.uv[0]=u;a.uv[1]=v;
        a.c[0]=col.x;a.c[1]=col.y;a.c[2]=col.z;
        m.v.push_back(a);return Id(m.v.size()-1);
    }
    void face(int slot,Id a,Id b,Id c){
        auto& verts=m.v;
        V3 n=cross(verts[b].p-verts[a].p,verts[c].p-verts[a].p);
        if(len(n)<1e-7f)return;
        m.s[slot].idx.insert(m.s[slot].idx.end(),{a,b,c});
        for(auto k:{a,b,c})verts[k].n=verts[k].n+n;
    }
    void square(int slot,Id a,Id b,Id c,Id d,bool slope){
        if(slope){face(slot,a,b,c);face(slot,a,c,d);}
        else{face(slot,a,b,d);face(slot,d,b,c);}
    }
    void retain(const Mesh& src,int slot){
        std::map<Id,Id> ids;
        for(auto old:src.s[slot].idx){
            if(!ids.count(old)){
                ids[old]=Id(m.v.size());
                m.v.push_back(src.v[old]);
            }
            m.s[slot].idx.push_back(ids[old]);
        }
    }
    // Angular fragments with a weathered base and a broken upper facet.
    void rock(int slot,V3 c,float radius,float h,V3 col,Rng& rng){
        constexpr int sides=7;
        float angle=rng.in(0.f,6.28f);
        Id start=Id(m.v.size());
        float radial[sides];for(auto& a:radial)a=rng.in(.76f,1.22f);
        for(int row=0;row<3;row++)for(int i=0;i<sides;i++){
            float a=angle+i*(6.2831853f/sides);
            float r=radius*radial[i]*(row==0?.79f:row==1?1.f:.59f);
            float y=row==0?-.37f:row==1?.28f:1.f;
            V3 p=c+V3{cosf(a)*r+row*.12f*radius,y*h*rng.in(.83f,1.1f),sinf(a)*r*.81f};
            vertex(p,col*((.53f+.24f*row)*rng.in(.83f,1.08f)),.41f*p.x,.39f*(p.z-p.y));
        }
        for(int row=0;row<2;row++)for(int i=0;i<sides;i++){
            Id a=start+row*sides+i,b=start+row*sides+(i+1)%sides;
            square(slot,a,a+sides,b+sides,b,true);
        }
        Id peak=vertex(c+V3{.17f*radius,1.11f*h,0},col,.41f*c.x,.39f*(c.z-c.y-h));
        for(int i=0;i<sides;i++)
            face(slot,peak,start+2*sides+(i+1)%sides,start+2*sides+i);
    }
    void finish(fs::path filename){
        for(auto& v:m.v)v.n=unit(v.n);
        for(auto& s:m.s)if(s.idx.empty())throw std::runtime_error("unfilled surface");
        auto t=tangents(m);save(m,filename.string(),&t);
        printf("%s %zu vertices\n",filename.filename().string().c_str(),m.v.size());
    }
};

// A continuous rock face behind the existing stone torii. Keep the original
// fighting floor and the ridge's six metre culling limit.
void shrine(fs::path src,fs::path dst){
    SurfaceBuilder s(3);
    s.retain(load(src.string()),0);
    // Tuck a drift under the ridge wherever the old columns cut the snow short.
    Id drift=Id(s.m.v.size());
    for(float z:{41.6f,46.4f})for(float x:{0.f,64.f})
        s.vertex({x,.507f,z},{.90f,.95f,1.f},x/2.6f,1-z/2.6f);
    s.square(0,drift,drift+2,drift+3,drift+1,true);
    constexpr int N=384,M=60;
    for(int i=0;i<=N;i++){
        float x=64.f*i/N;
        float r=fbm(x*.185f,4,0,0,794,5), crags=fbm(x*.57f,1,0,0,83,4);
        float crown=std::min(5.93f,2.02f+3.86f*r+.94f*crags+.32f*sinf(x*.59f));
        float base=42.97f+.47f*cosf(x*.65f)+.39f*crags;
        for(int j=0;j<=M;j++){
            float frost=fbm(.49f*x,4,0,0,504);
            float brim=.77f+.23f*frost;
            float toe=.045f+.31f*fbm(.39f*x,0,0,0,192);
            float t=j<=6?toe*j/6.f:j<=34?mixf(toe,brim,(j-6)/28.f):mixf(brim,1.f,std::min(1.f,(j-34)/6.f));
            float rib=fbm(x*.85f+.69f*t,2.4f*t,0,0,65,4);
            float vein=fbm(x*.70f+.86f*t+.44f*rib,2.19f*t,0,0,51);
            float wind=fbm(x*.31f,6*t+.8f*crags,0,0,7);
            float cap=brim;
            float melt=toe;
            float z=base+2.07f*t+.96f*(rib-.5f)+.43f*(wind-.5f)-.46f*smooth(.13f,.43f,t);
            float y=mixf(.286f,crown,t)+.18f*(wind-.5f);
            if(j>40){
                float u=(j-40)/20.f;
                z=mixf(z,64.f,u);
                y=mixf(y,3.5f+1.7f*fbm(.13f*x,u*3,0,0,13),smooth(0,.55f,u));
            }
            bool snow=j>=34||j<=6;
            float rim=smooth(.10f,.34f,std::min(std::abs(t-cap),std::abs(t-melt)));
            float wet=smooth(.26f,.71f,vein);
            V3 color=mix({.32f,.38f,.50f},{.97f,.97f,.99f},wet);
            color=color*(.77f+.22f*wind+.11f*rim);
            // The seam runs diagonally through the schist instead of
            // switching abruptly between whole patches of material.
            float mineral=1-smooth(.26f,.56f,vein);
            color=mix(color,{.55f,.30f,.68f},mineral*.78f);
            if(snow)color=mix({.51f,.64f,.76f},{1,1,1},.60f*wind+.40f*smooth(.02f,.19f,std::abs(t-cap)));
            auto p=s.vertex({x,y,z},color,.36f*x+.042f*z,1-.33f*(y+z*.72f));
            if(i&&j){
                int slot=(j<=6||j>34)?0:2;
                auto a=p-M-2;
                s.square(slot,a,a+1,p,p-1,(i^j)&1);
            }
        }
    }
    Rng rng(794);
    for(int k=0;k<35;k++){
        float x=rng.in(1.f,63.f);
        if(std::abs(x-31.5f)<3.4f)continue;
        float z=42.80f+.30f*cosf(x*.65f);
        for(int i=0;i<6;i++){
            float r=rng.in(.093f,.39f);
            s.rock(i==0?1:2,{x+rng.in(-.6f,.6f),.49f,z+rng.in(-.12f,.3f)},
                r,r*rng.in(.49f,1.43f),{.61f,.65f,.78f},rng);
        }
    }
    s.finish(dst);
}

// The plaster and timber occupy different parts of a shared atlas. Shade
// only the high celadon tiles on the two Dragon houses, in vertex colour.
void roof(fs::path src,fs::path dst,float height){
    Mesh m=load(src.string());
    for(auto& v:m.v){
        float pitch=smooth(height-.12f,height+.19f,v.p.y);
        float moss=fbm(1.4f*v.p.x,1.55f*v.p.z,0,0,43);
        V3 tint=mix({1,1,1},{.74f,.37f+.15f*moss,.68f+.19f*moss},pitch);
        for(int k=0;k<3;k++)v.c[k]*=tint[k];
    }
    save(m,dst.string(),nullptr);
}

#include "doji_cove.h"

int main(int argc,char** argv){
    if(argc!=3)return 2;
    CoInitializeEx(0,COINIT_MULTITHREADED);
    Com<IWICImagingFactory> f;
    ok(CoCreateInstance(CLSID_WICImagingFactory,0,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&f)),"imaging");
    fs::path in=argv[1],out=argv[2];
    fs::create_directories(out/"tex");
    std::string stone="m794_isawa_ridge_voxels.mdl";
    shrine(in/stone,out/stone);
    for(std::string key:{"snow_cedar_house","white_plaster_storehouse"}){
        std::string name="scorp2_b_dragon_overland_"+key+".mdl";
        roof(in/name,out/name,key[0]=='s'?1.96f:3.12f);
    }
    Cove c(in/"M474.field");
    coveBorder(in/"bdr_M474.mdl",out/"bdr_M474.mdl");
    c.paint(f.p,out/"tex");
    c.build(in/"m474_doji_tide.mdl",out/"m474_doji_tide.mdl");
}
