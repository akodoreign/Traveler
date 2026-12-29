// Recreate donor necks at the active kimono socket. Face, hair, skin texture and
// animation above the submandibular cut stay in the donor's original coordinates.
#include "character.h"
#include <filesystem>
#include <iostream>
#include <numeric>
namespace fs=std::filesystem;
std::array<float,4> measuredSocket(const std::string&);
namespace {
struct Recipe {
    std::string key;
    character::Frame frame;
    float cut(V3 p) const {
        if(key=="kage_ch3")return 100.71f-.8f*step3(-.9f,-3.0f,p.x)-.5f*step3(2.3f,3.5f,p.x);
        if(key=="yoritomo")return 102.08f-2.41f*step3(1.f,4.44f,p.x);
        if(key=="akuja")return 102.3f-1.42f*step3(1.5f,4.92f,p.x);
        if(key=="uona"||key=="dojipoet")return 101.5f;
        if(key=="shinobu")return 102.42f-.53f*step3(2.4f,3.55f,p.x);
        if(key=="charmseller")return 103.51f-2.84f*step3(-.4f,-3.03f,p.x)-.91f*step3(3.9f,5.f,p.x);
        throw std::runtime_error("missing recipe");
    }
};
struct Groups {
    vector<unsigned> root;
    Groups(unsigned count):root(count){std::iota(root.begin(),root.end(),0);}
    unsigned find(unsigned i){while(root[i]!=i){root[i]=root[root[i]];i=root[i];}return i;}
    void join(unsigned i,unsigned j){root[find(i)]=find(j);}
};
Vert between(Vert a,Vert b,float t) {
    Vert v=a;v.p=mix(a.p,b.p,t);v.n=unit(mix(a.n,b.n,t));
    for(int j=0;j<2;j++)v.uv[j]=mix(a.uv[j],b.uv[j],t);
    for(int j=0;j<3;j++)v.c[j]=mix(a.c[j],b.c[j],t);
    return v;
}
struct Rebuild {
    Mesh m,out;
    vector<Vert> skin;
    unsigned surface=0;
    // Match vertex lighting to samples of the wearable body at this angle.
    void shade(Vert& v, float t) const {
        float a=atan2f(v.p.z,v.p.x-plan.frame.centre);
        V3 q=plan.frame.neck(a,clampf(v.p.y,97.6f,99.18f));
        float w=0;V3 color{},n{};
        for(const auto& b:skin){
            float d=dot(q-b.p,q-b.p);
            if(d>6.25f)continue;
            float f=1.f/((.18f+d)*(.18f+d));
            w+=f;n=n+b.n*f;color=color+V3{b.c[0],b.c[1],b.c[2]}*f;
        }
        if(w<1e-5f)throw std::runtime_error("body sample unavailable");
        float lower=1-step3(.45f,1.f,t);
        v.n=unit(mix(v.n,unit(n),lower));
        for(int i=0;i<3;i++)v.c[i]=mix(v.c[i],color[i]/w,lower);
    }
    Recipe plan;
    int head=0,neck=0;
    vector<int> map;
    unsigned index(Vert v){out.v.push_back(v);return unsigned(out.v.size()-1);}
    unsigned keep(unsigned i){if(map[i]<0)map[i]=int(index(m.v[i]));return unsigned(map[i]);}
    void tri(unsigned a,unsigned b,unsigned c){
        auto p=out.v[a].p,q=out.v[b].p,r=out.v[c].p;
        if(len(cross(q-p,r-p))<1e-8f)return;
        out.s[surface].idx.insert(out.s[surface].idx.end(),{a,b,c});
    }
    Vert down(Vert rim,float t)const{
        float a=atan2f(rim.p.z-plan.frame.lateral,rim.p.x-plan.frame.centre);
        // Steer the new ring into the body before reaching the bottom, so a flat
        // end face can never show. Narrow rear seat buries under the original nape.
        float y=mix(97.78f,rim.p.y,t);
        float taper=1.05f*(1-step3(97.78f,98.91f,y));
        float blend=step3(plan.key=="charmseller"?.45f:.63f,1,t);
        Vert v;
        V3 p=plan.frame.neck(a,y,-taper+.24f*std::max(cosf(a),0.f));
        v.p=mix(p,rim.p,blend);v.p.y=y;
        V3 d=rim.p-p;
        float slope=.35f*std::min(2.f,std::max(0.f,dot(d,{cosf(a),0,sinf(a)})))*step3(.56f,.96f,t)
                    -.24f*step3(99.7f,98.62f,y);
        v.n=unit(mix(unit({cosf(a),-slope,sinf(a)}),rim.n,step3(.57f,1,t)));
        float w=step3(97.7f,rim.p.y,y);
        v.w[0]={head,w};v.w[1]={neck,1-w};
        if(w<.5f)std::swap(v.w[0],v.w[1]);
        v.uv[0]=.5f+.15f*sinf(a);
        v.uv[1]=t;
        for(int i=0;i<3;i++)v.c[i]=mix(.93f,rim.c[i],t);
        shade(v,t);
        return v;
    }
    void bridge(Vert a,Vert b){
        // Duplicate the texture edge only. End positions exactly equal the cut.
        if(len(a.p-b.p)<.0001f)return;
        unsigned left=0,right=0;
        for(int j=0;j<=10;j++){
            float t=j*.1f;
            unsigned x=index(down(a,t)),y=index(down(b,t));
            if(j){
                // Orient the strip outward even where donor UV islands have opposite winding.
                auto n=cross(out.v[x].p-out.v[left].p,out.v[right].p-out.v[left].p);
                if(dot(n,out.v[left].n)>0){tri(left,x,right);tri(right,x,y);}
                else{tri(left,right,x);tri(right,y,x);}
            }
            left=x;right=y;
        }
    }
    void run(const fs::path& source,const fs::path& target){
        plan.frame.validate();
        m=load(source.string());character::verify(m);
        vector<std::array<float,3>> tint(m.v.size());
        std::ifstream rgb(source.parent_path()/("side_"+plan.key+".rgb"),std::ios::binary);
        if(!rgb.read(reinterpret_cast<char*>(tint.data()),tint.size()*sizeof(tint[0])))
            throw std::runtime_error("missing portrait color samples");
        if(m.s.size()!=1||m.bones.empty()||m.bones[0]!="head")throw std::runtime_error("wrong donor");
        out=m;out.v.clear();out.s[0].idx.clear();out.s.resize(2);
        auto body=load((source.parent_path()/("side_"+plan.key+"_skin.mdl")).string());
        vector<bool> sampled(body.v.size());
        for(int s:{0,2,4})for(auto i:body.s.at(s).idx){
            auto& v=body.v[i];
            if(sampled[i]||v.p.y<95||v.p.y>100.4f||std::abs(v.p.z)>5.5f)continue;
            skin.push_back(v);sampled[i]=true;
        }
        map.assign(m.v.size(),-1);
        if(out.bones.size()==1)out.bones.push_back("neck");
        if(out.bones[1]!="neck")throw std::runtime_error("unexpected joint");
        neck=1;
        // Flood the lower component on welded positions. Dangling locks are
        // disconnected below the cut, including across texture seams.
        uint32_t count=0;auto weldID=weld(m.v,count);
        Groups sets(count);
        vector<float> level;
        for(auto& v:m.v)level.push_back(v.p.y-plan.cut(v.p));
        auto& ix=m.s[0].idx;
        for(size_t i=0;i<ix.size();i+=3)for(int k=0;k<3;k++){
            auto a=ix[i+k],b=ix[i+(k+1)%3];
            if(level[a]<0&&level[b]<0)sets.join(weldID[a],weldID[b]);
        }
        vector<int> qty(count);
        for(size_t i=0;i<m.v.size();i++)if(level[i]<0)qty[sets.find(weldID[i])]++;
        unsigned root=unsigned(std::max_element(qty.begin(),qty.end())-qty.begin());
        if(plan.key=="uona"||plan.key=="dojipoet"||plan.key=="shinobu"){
            // For long hair the largest island is usually a lock. Seed from the
            // forward throat at the centerline, then verify the whole component.
            float best=100;
            for(size_t i=0;i<m.v.size();i++)if(level[i]<0){
                float distance=len(m.v[i].p-V3{2.8f,99.4f,0});
                if(distance<best){best=distance;root=sets.find(weldID[i]);}
            }
            for(size_t i=0;i<m.v.size();i++)if(sets.find(weldID[i])==root){
                V3 p=m.v[i].p;
                if(std::abs(p.z)>3.7f||p.y<98.25f)throw std::runtime_error("hair in neck selection");
            }
        }
        if(qty[root]<60)throw std::runtime_error("neck island missing on "+plan.key);
        auto remove=[&](unsigned i){return level[i]<0&&sets.find(weldID[i])==root;};
        int cut=0,kept=0;
        for(size_t i=0;i<ix.size();i+=3){
            vector<unsigned> poly;vector<Vert> lip;
            for(int k=0;k<3;k++){
                auto a=ix[i+k],b=ix[i+(k+1)%3];
                if(!remove(a))poly.push_back(keep(a));
                if(remove(a)==remove(b))continue;
                if(a>b)std::swap(a,b);
                Vert v=between(m.v[a],m.v[b],level[a]/(level[a]-level[b]));
                v.w={{{head,1.f},{0,0.f},{0,0.f},{0,0.f}}};
                poly.push_back(index(v));
                // Match the textured face color on the skin side of the UV seam.
                for(int n=0;n<3;n++)
                    v.c[n]*=mix(tint[a][n],tint[b][n],level[a]/(level[a]-level[b]));
                lip.push_back(v);
            }
            for(size_t j=2;j<poly.size();j++)tri(poly[0],poly[j-1],poly[j]);
            if(lip.size()==2){surface=1;bridge(lip[0],lip[1]);surface=0;cut++;}
            else if(!poly.empty())kept++;
        }
        if(cut<28||cut>500)throw std::runtime_error("unexpected cut on "+plan.key+" "+std::to_string(cut));
        character::verify(out);
        auto tan=tangents(out);
        save(out,target.string(),&tan);character::verify(load(target.string()));
        std::cout<<plan.key<<" rim "<<cut<<" original triangles kept "<<kept<<" export "<<(out.s[0].idx.size()+out.s[1].idx.size())/3<<"\n";
    }
};
}
int main(int argc,char** argv){
    fs::path src=argc>1?argv[1]:"input",dst=argc>2?argv[2]:"necks";
    const std::string choice=argc>3?argv[3]:"all";
    fs::create_directories(dst);
    for(const std::string& key:{"kage_ch3","yoritomo","akuja","uona","dojipoet","shinobu","charmseller"}){
        if(choice!="all" && choice!=key)continue;
        Recipe r{key,{}};
        auto [front,rear,width,h]=measuredSocket((src/("side_"+r.key+"_skin.mdl")).string());
        r.frame.centre=.5f*(front+rear);
        r.frame.depth=.5f*(front-rear)-.11f;
        r.frame.width=width-.21f;
        r.frame.forward=.12f;
        std::string n="side_"+r.key+"_portrait_face.mdl";
        Rebuild build;build.plan=r;build.run(src/n,dst/n);
    }
}
