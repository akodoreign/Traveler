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
    float u,v; // chin skin swatch on this donor's original atlas
    character::Frame frame;
    float cut(V3 p) const {
        // Stay below the nape hairline at the rear and underneath the chin at the front.
        if(key=="eriko")return 99.72f+clampf((p.x+2.6f)*.91f,0,2.21f)+1.21f*step3(.18f,3.5f,p.x);
        if(key=="yakamo")return 103.98f-2.34f*step3(2.5f,5.97f,p.x)
            -1.55f*step3(.85f,-1.86f,p.x);
        if(key=="kurako")return 101.42f-.49f*step3(2.1f,2.74f,p.x);
        if(key=="yasurugi")return 100.92f-1.51f*step3(2.15f,4.04f,p.x);
        if(key=="sanae")return 101.12f-1.12f*step3(.95f,2.72f,p.x);
        if(key=="takakana")return 100.62f-1.91f*step3(1.05f,3.92f,p.x);
        if(key=="tatanko")return std::min({102.68f-2.69f*step3(1.8f,5.23f,p.x),
                                         102.4f+3.5f*std::min(0.f,p.x+4.25f),
                                         102.4f-3.7f*std::max(0.f,std::abs(p.z)-5.17f)});
        if(key=="yuko"){
            float y=102.75f-clampf((p.x-1.92f)*1.15f,0,2.25f);
            return std::min({y,99.4f+clampf(p.x+3.6f,-5,3),98.f+clampf((6-std::abs(p.z))*1.8f,-10,6)});
        }
        return 101.99f-clampf((p.x-1)*.7f,0,1.97f);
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
    Recipe plan;
    int head=0,neck=0;
    vector<int> map;
    unsigned index(Vert v){out.v.push_back(v);return unsigned(out.v.size()-1);}
    unsigned keep(unsigned i){if(map[i]<0)map[i]=int(index(m.v[i]));return unsigned(map[i]);}
    void tri(unsigned a,unsigned b,unsigned c){
        auto p=out.v[a].p,q=out.v[b].p,r=out.v[c].p;
        if(len(cross(q-p,r-p))<1e-8f)return;
        out.s[0].idx.insert(out.s[0].idx.end(),{a,b,c});
    }
    Vert down(Vert rim,float t)const{
        float a=atan2f(rim.p.z-plan.frame.lateral,rim.p.x-plan.frame.centre);
        // Steer the new ring into the body before reaching the bottom, so a flat
        // end face can never show. Narrow rear seat buries under the original nape.
        float y=mix(97.78f,rim.p.y,t);
        float taper=1.05f*(1-step3(97.78f,98.91f,y));
        float blend=step3(plan.key=="yakamo"?.76f:.63f,1,t);
        Vert v;
        V3 p=plan.frame.neck(a,y,-taper+.24f*std::max(cosf(a),0.f));
        v.p=mix(p,rim.p,blend);v.p.y=y;
        if(plan.key=="yakamo"){
            float side=sinf(a),front=cosf(a);
            float tendon=expf(-powf((fabsf(side)-.73f)*8.f,2.f));
            v.p.z+=side*(.14f*tendon-.18f)*sinf(PI*t);
            v.p.x+=.22f*step3(.74f,1.f,front)*sinf(PI*t);
            v.p.y-=.24f*front*step3(.64f,1.f,t)*sinf(PI*t);
        }
        V3 d=rim.p-p;
        float slope=.35f*std::min(2.f,std::max(0.f,dot(d,{cosf(a),0,sinf(a)})))*step3(.56f,.96f,t)
                    -.24f*step3(99.7f,98.62f,y);
        v.n=unit(mix(unit({cosf(a),-slope,sinf(a)}),rim.n,step3(.91f,1,t)));
        float w=step3(97.7f,rim.p.y,y);
        v.w[0]={head,w};v.w[1]={neck,1-w};
        if(w<.5f)std::swap(v.w[0],v.w[1]);
        v.uv[0]=plan.u+.00064f*sinf(a);
        v.uv[1]=plan.v+.00062f*(t-.5f);
        for(int i=0;i<3;i++)v.c[i]=mix(.93f,rim.c[i],t);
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
        if(m.s.size()!=1||m.bones.empty()||m.bones[0]!="head")throw std::runtime_error("wrong donor");
        out=m;out.v.clear();out.s[0].idx.clear();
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
        vector<unsigned char> hair(m.v.size());
        if(plan.key=="yakamo"){
            std::ifstream f(source.parent_path()/"side_yakamo.hair",std::ios::binary);
            if(!f.read(reinterpret_cast<char*>(hair.data()),hair.size()))throw std::runtime_error("missing hair mask");
        }
        auto& ix=m.s[0].idx;
        for(size_t i=0;i<ix.size();i+=3)for(int k=0;k<3;k++){
            auto a=ix[i+k],b=ix[i+(k+1)%3];
            if(!hair[a]&&!hair[b]&&level[a]<0&&level[b]<0)sets.join(weldID[a],weldID[b]);
        }
        vector<int> qty(count);
        for(size_t i=0;i<m.v.size();i++)if(!hair[i]&&level[i]<0)qty[sets.find(weldID[i])]++;
        auto root=std::max_element(qty.begin(),qty.end())-qty.begin();
        if(qty[root]<60)throw std::runtime_error("neck island missing on "+plan.key);
        auto remove=[&](unsigned i){return level[i]<0&&(plan.key=="yakamo"||sets.find(weldID[i])==root);};
        int cut=0,kept=0;
        for(size_t i=0;i<ix.size();i+=3){
            // Two detached fragments of Eriko's old flat base are strictly coplanar.
            if(plan.key=="eriko"&&m.v[ix[i]].p.y<98.41f&&m.v[ix[i+1]].p.y<98.41f&&m.v[ix[i+2]].p.y<98.41f)continue;
            if(plan.key=="yakamo" && hair[ix[i]]+hair[ix[i+1]]+hair[ix[i+2]]>=2){
                tri(keep(ix[i]),keep(ix[i+1]),keep(ix[i+2]));continue;
            }
            vector<unsigned> poly;vector<Vert> lip;
            for(int k=0;k<3;k++){
                auto a=ix[i+k],b=ix[i+(k+1)%3];
                if(!remove(a))poly.push_back(keep(a));
                if(remove(a)==remove(b))continue;
                if(a>b)std::swap(a,b);
                Vert v=between(m.v[a],m.v[b],level[a]/(level[a]-level[b]));
                v.w={{{head,1.f},{0,0.f},{0,0.f},{0,0.f}}};
                poly.push_back(index(v));lip.push_back(v);
            }
            for(size_t j=2;j<poly.size();j++)tri(poly[0],poly[j-1],poly[j]);
            if(lip.size()==2){bridge(lip[0],lip[1]);cut++;}
            else if(!poly.empty())kept++;
        }
        if(cut<28||cut>2400)throw std::runtime_error("unexpected cut on "+plan.key+" "+std::to_string(cut));
        // Locks interrupt the jaw boundary. Continue the neck under them
        // with a closed 360-degree sleeve, recessed into the visible join.
        if(plan.key=="yakamo"){
            constexpr int steps=48;
            unsigned base=unsigned(out.v.size());
            for(int j=0;j<=12;j++){
                float h=97.82f+j*.44f;
                for(int i=0;i<steps;i++){
                    float a=TAU*i/steps;
                    Vert v;
                    v.p=plan.frame.neck(a,h,-.33f-.41f*step3(100.68f,103.f,h));
                    v.n={cosf(a),0,sinf(a)};
                    float t=step3(97.8f,102.f,h);
                    v.w[0]={neck,1-t};v.w[1]={head,t};
                    v.uv[0]=plan.u;v.uv[1]=plan.v;
                    for(float& c:v.c)c=.76f-.3f*t;
                    index(v);
                    if(j){
                        unsigned left=base+(j-1)*steps+i,right=base+(j-1)*steps+(i+1)%steps;
                        tri(left,left+steps,right);tri(right,left+steps,right+steps);
                    }
                }
            }
        }
        character::verify(out);
        auto tan=tangents(out);
        save(out,target.string(),&tan);character::verify(load(target.string()));
        std::cout<<plan.key<<" rim "<<cut<<" original triangles kept "<<kept<<" export "<<out.s[0].idx.size()/3<<"\n";
    }
};
}
int main(int argc,char** argv){
    fs::path src=argc>1?argv[1]:"input",dst=argc>2?argv[2]:"necks";
    const std::string choice=argc>3?argv[3]:"all";
    fs::create_directories(dst);
    character::Frame man,woman;
    man.centre=.68f;man.width=2.53f;man.depth=2.61f;
    woman.centre=.02f;woman.width=2.35f;woman.depth=2.21f;
    for(Recipe r:vector<Recipe>{{"eriko",.78797589f,.87185473f,woman},{"yakamo",.23305104f,.68691539f,man},{"tessai",.88287354f,.54077148f,man},
            {"tatanko",.62267491f,.25909819f,woman},{"yuko",.17787442f,.79052415f,woman},
            {"yasurugi",.35246815f,.94166476f,man},{"takakana",.98103304f,.92156863f,man},
            {"kurako",.87605097f,.33498131f,woman},{"sanae",.25836182f,.5078125f,woman}}){
        bool judge=r.key=="yasurugi"||r.key=="takakana"||r.key=="kurako"||r.key=="sanae"||r.key=="yakamo";
        if(choice!="all"&&choice!=r.key&&!(choice=="judges"&&judge))continue;
        auto [front,rear,width,h]=measuredSocket((src/("side_"+r.key+"_skin.mdl")).string());
        r.frame.centre=.5f*(front+rear);
        r.frame.depth=.5f*(front-rear)-.11f;
        r.frame.width=width-.21f;
        r.frame.forward=.12f;
        std::string n="side_"+r.key+"_portrait_face.mdl";
        Rebuild build;build.plan=r;build.run(src/n,dst/n);
    }
}
