// loom.h and craft.h both declare PI and mix. Use a separate translation unit.
#include "loom.h"
#include <iostream>
std::array<float,4> measuredSocket(const std::string& skin) {
    Bodies measured({skin});
    Mesh throat=measured.m.at(0);
    if(throat.s.size()<3)throw std::runtime_error("missing neck surface");
    for(size_t i=0;i<throat.s.size();i++)if(i!=2 && i!=0)throat.s[i].idx.clear();
    Bvh rays(throat);
    float h=measured.over(.6f,0); for(auto i:throat.s.at(2).idx)h=std::max(h,throat.v[i].p.y);
    float y=clampf(h-2.f,98.97f,99.14f);
    auto section=[&](float a){
        V3 v{cosf(a),0,sinf(a)};
        return 9-rays.hit(V3{.4f,y,0}+v*9,v*-1,9);
    };
    float front=.4f+section(0),rear=.4f-section(PI);
    float width=.5f*(section(PI/2)+section(-PI/2));
    if(front<2||rear>-.5f||width<2||h<97)throw std::runtime_error("invalid body envelope");
    std::cout<<"loom top "<<h<<" ring "<<y<<" front "<<front<<" rear "<<rear<<" lateral "<<width<<" ";
    return {front,rear,width,h};
}
