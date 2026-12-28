// Native deformation and export contract. The actor owns surface design, scale and binding.
#pragma once
#include "studio.h"
#include <immintrin.h>
namespace traveler {
using namespace studio;
static void binary(fs::path path,const Out& data){
    std::ofstream file(path,std::ios::binary);
    if(!file.write(data.d.data(),data.d.size()))throw std::runtime_error("cannot write "+path.string());
}
static void shapes(const Model& head,fs::path prefix){
    Out out,gaze;
    out.u4(0);out.b(1);out.b(1);out.b(0);out.u4(0);out.b(7);out.b(0);
    // The native player has no decoder for a Blender shape-key tail. The
    // bind file stays unchanged and these authoring controls remain separate.
    for(int c=0;c<Count;c++){
        Out sparse;unsigned n=0;
        for(unsigned i=0;i<head.count();++i){
            auto d=head.motion[i].d[c];
            if(dot(d,d)<.00000000001f)continue;
            if(i>=65535||!std::isfinite(dot(d,d))||dot(d,d)>1.999f)
                 throw std::runtime_error("out of range morph "+std::to_string(i)+" control "+controls[c]);
            ++n;sparse.u2(i);
            auto f=_mm_cvtps_ph(_mm_set_ps(0,d.z,d.y,d.x),0);
            sparse.u2(_mm_extract_epi16(f,0));sparse.u2(_mm_extract_epi16(f,1));sparse.u2(_mm_extract_epi16(f,2));
        }
        if(!n||n>=65535)throw std::runtime_error("invalid morph count");
        if(c<LookL){
            string name=controls[c];
            out.u2(unsigned(name.size()));out.d+=name;
            out.u4(0);out.u2(n);out.b(3);out.u4(0);out.d+=sparse.d;out.u4(0);
        } else {gaze.u2(n);gaze.d+=sparse.d;}
    }
    out.u4(0);binary(prefix.string()+".bin",out);binary(prefix.string()+".gaze",gaze);
}
template<class Fit> inline void model(const Model& actor,const fs::path& folder,const string& name,const Fit* fit){
    auto m=actor.pose({});
    if(fit)fit->contactNormals(actor,m);
    for(auto& v:m.v)for(float& f:v.c)f=clampf(f,0,1);
    auto tan=tangents(m);
    save(m,(folder/(name+".mdl")).string(),&tan);
    actor.report(name.c_str());
}

inline void model(const Model& actor,const fs::path& folder,const string& name){
    auto m=actor.pose({});
    for(auto& v:m.v)for(float& f:v.c)f=clampf(f,0,1);
    auto tan=tangents(m);
    save(m,(folder/(name+".mdl")).string(),&tan);
    actor.report(name.c_str());
}
struct Session {
    fs::path stage,ref,human,tailor,shapesDir;
    string actor,stem,outfit,identity;
    vector<string> names;
    int size;
    explicit Session(int argc,char** argv) {
        if(argc!=4)throw std::runtime_error("native <stage> <actor> <map resolution or 0>");
        stage=fs::absolute(argv[1]);actor=argv[2];size=std::stoi(argv[3]);
        if(size && size!=4096)throw std::runtime_error("4K export required");
        ref=stage/"reference"/actor;
        human=stage/"out/resource/native_human";tailor=stage/"out/resource/native_tailoring";
        shapesDir=stage/"shapes";
        std::ifstream cuts(ref/"models.txt"),spec(ref/"routes.txt");
        string n;
        while(cuts>>n)names.push_back(n);
        if(!(spec>>identity>>stem>>outfit)||names.empty()||names[0]!=stem||
           !fs::exists(ref/"socket.bin"))throw std::runtime_error("run rig first");
        for(auto& label:names)if(!label.starts_with(stem))throw std::runtime_error("unrelated head cut");
        for(auto& path:{human/"tex",tailor/"cloth",shapesDir})fs::create_directories(path);
    }
    // Build geometry in canonical coordinates, keeping controlled face indices ahead of independent accessories.
    // The binder's contactNormals receives the posed result for each appearance.
    template<class Fit,class Surface,class BindHead>
    void heads(Fit& fit,Surface surface,BindHead bindHead) const {
        for(unsigned i=0;i<names.size();i++){
            Model head;
            auto suffix=names[i].substr(stem.size());
            surface(head,i,suffix);
            bindHead(head);
            model(head,human,names[i],&fit);
            shapes(head,shapesDir/names[i]);
        }
    }
    template<class Painter>
    void maps(const Wic& io,const fs::path& prefix,Painter paint) const {
        if(!size)return;
        Maps raw(size);paint(raw);raw.writeSet(io,prefix.string());
    }
    template<class Face,class Hair,class Fabric>
    void standardMaps(const Wic& io,const Face& face,const Hair& hair,const Fabric& cloth) const {
        maps(io,human/"tex"/(stem+"_skin"),[&](Maps& m){face.texture(m);});
        maps(io,human/"tex"/(stem+"_hair"),[&](Maps& m){hair.texture(m);});
        maps(io,tailor/"cloth"/(actor+"_capture"),[&](Maps& m){cloth.texture(m);});
    }
    void attachment(const Model& part,const string& label) const {model(part,tailor,label);}
    void garment(const Model& cloth,const string& suffix="") const {model(cloth,tailor,outfit+suffix);}
};
} // namespace traveler

