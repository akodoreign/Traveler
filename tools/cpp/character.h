#pragma once
// Common bind-space measurements for Traveler's character builders.
// +X faces forward, +Y up. All measurements are in native model units.
#include "craft.h"
namespace character {
struct Frame {
    float centre=.62f, lateral=0.f, depth=2.76f, width=2.96f;
    float base=94.3f, jaw=101.35f, rim=98.65f, dip=.85f;
    float forward=.56f, eye=107.5f, mouth=103.5f;
    V3 neck(float a,float y,float clearance=0) const {
        float t=clampf((y-base)/(jaw-base),0,1);
        float x=cosf(a),z=sinf(a);
        float tendon=.11f*expf(-powf((fabsf(z)-.71f)*7,2.f));
        float bulge=.19f*powf(2*t-1,2)+tendon;
        return {centre+forward*(t-.45f)+(depth+bulge+clearance)*x,y,
                lateral+(width+bulge+clearance)*z};
    }
    V3 opening(float a,float clearance=.5f) const {
        return neck(a,rim-dip*cosf(a),clearance);
    }
    void validate()const{
        if(!(depth>1 && width>1 && base<rim-fabsf(dip) && rim+fabsf(dip)<jaw && jaw<mouth && mouth<eye))
            throw std::runtime_error("invalid neck, jaw or eye landmarks");
        for(int k=0;k<32;k++){
            float a=k*TAU/32;
            V3 lip=opening(a);
            if(!(len(lip-neck(a,lip.y))>.45f))throw std::runtime_error("collar clearance");
        }
    }
};
inline void rebuildNeck(Mesh& m,const Frame& f){
    f.validate();
    auto bone=[&](const char* name){
        auto i=std::find(m.bones.begin(),m.bones.end(),name);
        if(i==m.bones.end())throw std::runtime_error(name);
        return int(i-m.bones.begin());
    };
    const int n=bone("neck"),h=bone("head");
    auto& ix=m.s.at(2).idx; ix.clear();
    constexpr int N=32;
    auto first=uint32_t(m.v.size());
    for(int j=0;j<=10;j++){
        float t=j/10.f,w=step3(.12f,.89f,t);
        for(int i=0;i<N;i++){
            float a=TAU*i/N,x=cosf(a);
            float y=mix(f.base,f.jaw+1.2f,t)+.33f*x*w;
            Vert v;v.p=f.neck(a,y);
            auto up=f.neck(a,y+.04f)-f.neck(a,y-.04f);
            auto side=f.neck(a+.02f,y)-f.neck(a-.02f,y);
            v.n=unit(cross(up,side));
            v.w[0]={n,1-w};v.w[1]={h,w};
            for(auto& k:v.c)k=.96f-.4f*w;
            m.v.push_back(v);
            if(!j)continue;
            auto l=first+(j-1)*N+i,b=first+(j-1)*N+(i+1)%N;
            ix.insert(ix.end(),{l,l+N,b,b,l+N,b+N});
        }
    }
    // Drop unreferenced vertices, including the superseded surface.
    vector<int> used(m.v.size(),-1);
    vector<Vert> visible;
    for(auto& surface:m.s) for(auto& i:surface.idx) {
        if(used.at(i)<0){used[i]=int(visible.size());visible.push_back(m.v[i]);}
        i=used[i];
    }
    m.v.swap(visible);
}
inline void verify(const Mesh& m) {
    if(m.s.empty() || m.v.empty() || !m.weights)throw std::runtime_error("missing skinned mesh");
    for(const auto& s:m.s) {
        if(s.idx.size()%3)throw std::runtime_error("incomplete triangle");
        for(auto index:s.idx) if(index>=m.v.size())throw std::runtime_error("bad mesh index");
    }
    for(const auto& v:m.v) {
        float sum=0;
        for(auto [bone,weight]:v.w){
            if(weight>0 && (bone<0||bone>=int(m.bones.size())))throw std::runtime_error("missing joint");
            sum+=weight;
        }
        if(!std::isfinite(len(v.p)) || !std::isfinite(len(v.n)) || !(fabsf(sum-1)<.01f))
            throw std::runtime_error("invalid position, normal or weight");
    }
}
}
