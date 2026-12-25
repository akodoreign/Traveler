#include "socket_check.h"
#include <iostream>
#include <iomanip>
using namespace socketfit;
static void box(Mesh& m,V3 c,V3 half) {
    auto n=uint32_t(m.v.size());
    for(int i=0;i<8;i++){
        Vert v;v.p=c+V3{half.x*((i&1)?1.f:-1.f),half.y*((i&2)?1.f:-1.f),half.z*((i&4)?1.f:-1.f)};
        m.v.push_back(v);
    }
    Surface s;
    for(int i:{0,1,3,0,3,2,4,5,7,4,7,6,0,1,5,0,5,4,2,3,7,2,7,6,0,2,6,0,6,4,1,3,7,1,7,5})s.idx.push_back(n+i);
    m.s.push_back(s);
}
static void selftest() {
    Mesh b,f,o;
    box(b,{0,98,0},{2,2,2});box(b,{0,80,0},{5,16,13});
    box(f,{.25,105,.5},{2,7,2});box(o,{0,80,0},{6,16.5,14});
    auto r=measure(b,f,o,{0,1,-1,-1,false,false});
    auto eq=[](float a,float b){if(!(std::abs(a-b)<.001f))throw std::runtime_error("synthetic measurement mismatch");};
    eq(r.at("low_dx"),.25f);eq(r.at("low_dz"),.5f);eq(r.at("low_coverage"),1);
    eq(r.at("high_dz"),.5f);eq(r.at("shoulder"),26);
    eq(r.at("axial_gap"),-2);eq(r.at("gap_min"),-2);eq(r.at("cloth_head_cells"),0);
    eq(r.at("neck_axis_x"),0);eq(r.at("neck_front_x"),2);
    eq(r.at("neckline_empty_area"),0);
    Mesh flare;
    box(flare,{0,105,0},{2.25f,7,3.5f});
    eq(measure(b,flare,o,{0,1,-1,-1,false,false}).at("exposed_neck_flare"),3);
    Mesh ridge=o;
    box(ridge,{5,98.3f,0},{.7f,2,2});
    box(ridge,{7,98.3f,3.5f},{.3f,2,1.25f});
    box(ridge,{7,98.3f,-3.5f},{.3f,2,1.25f});
    r=measure(b,f,ridge,{0,1,-1,-1,false,false});
    if(!(r.at("crest_ahead_neck")>4.8f&&r.at("crest_ahead_donor")>4.5f&&
         r.at("visible_collar_lead")>3&&r.at("visible_lining_recess")>1.5f))
        throw std::runtime_error("missed projecting collar or recessed lining");
    Mesh cover=f;
    box(cover,{9,98.3f,0},{.5f,2.4f,1.2f});
    r=measure(b,cover,ridge,{0,1,-1,-1,false,false});
    if(!(r.at("buried_lining_recess")>1.5f)||r.at("visible_lining_recess")>1.f)
        throw std::runtime_error("occluded lining counted as exposed");
    for(auto& v:f.v)v.p.y+=4;
    r=measure(b,f,o,{0,1,-1,-1,false,false});
    eq(r.at("axial_gap"),2);eq(r.at("gap_min"),2);eq(r.at("socket_cells"),0);
    eq(r.at("low_coverage"),0);eq(r.at("sampled_separation"),2);
    Mesh open=o;
    box(open,{0,100,3},{1,3,.5f});box(open,{0,100,-3},{1,3,.5f});
    if(!(measure(b,f,open,{0,1,-1,-1,false,false}).at("neckline_empty_area")>0))
        throw std::runtime_error("missed enclosed opening");
    box(o,{2.1f,100.3f,.2f},{.7f,3.6f,.7f});
    box(o,{5.f,90.f,.2f},{.5f,.7f,1.3f});
    r=measure(b,f,o,{0,1,-1,-1,false,false});
    if(!r.at("cloth_neck_cells")||!r.at("cloth_front_cells")||!r.at("cloth_shoulder_cells"))
        throw std::runtime_error("missed cloth intersection");
    r=measure(b,f,o,{0,1,-1,-1,true,false});
    eq(r.at("cloth_shoulder_cells"),0);
    Mesh worn=b;
    worn.s[1].idx.clear();
    r=measure(b,f,o,{0,1,-1,-1,false,false},&worn);
    eq(r.at("cloth_shoulder_cells"),0);
    if(!r.at("cloth_neck_cells"))throw std::runtime_error("lost exposed skin under a garment");
    std::cout<<"Self-test passed: socket rings, separation, shoulders, collar projection, exposed and hidden lining, facial intrusion, hidden core.\n";
}
int main(int argc,char** argv){
    try{
        if(argc==2 && std::string(argv[1])=="--self-test"){selftest();return 0;}
        if(argc!=10&&argc!=11){std::cerr<<"socket_check body.mdl face.mdl outfit.mdl neck_index core_index throat_index wrap_index coverCore showThroat [visible_body.mdl]\n";return 2;}
        Mesh b=load(argv[1]),f=load(argv[2]),o=load(argv[3]);
        Mesh worn;
        if(argc==11)worn=load(argv[10]);
        auto r=measure(b,f,o,{std::stoi(argv[4]),std::stoi(argv[5]),std::stoi(argv[6]),std::stoi(argv[7]),std::stoi(argv[8])!=0,std::stoi(argv[9])!=0},argc==11?&worn:nullptr);
        std::cout<<std::setprecision(8)<<"{";
        bool first=true;
        for(auto& kv:r){
            if(!first)std::cout<<",";
            first=false;
            std::cout<<'"'<<kv.first<<"\":";
            if(std::isfinite(kv.second))std::cout<<kv.second;else std::cout<<"null";
        }
        std::cout<<"}\n";
        return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
