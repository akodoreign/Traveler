// One program per wrestler: head in three cuts with facial shapes, or the ring body with belt.
#pragma once
#include "attire.h"
#include "groom.h"
#include "headwear.h"
#include "traveler_export.h"
#include "binding.h"
using namespace ring;
// Hair that swings free throws no fixed shadow on the face.
static Mesh settled(Mesh q,std::pair<unsigned,unsigned> loose){if(loose.first<loose.second)for(auto& s:q.s){vector<std::decay_t<decltype(s.idx[0])>> keep;for(size_t i=0;i<s.idx.size();i+=3)if(s.idx[i]<loose.first||s.idx[i]>=loose.second)for(int k=0;k<3;k++)keep.push_back(s.idx[i+k]);s.idx=keep;}return q;}
static void light(Model& m,float strength,float hair,std::pair<unsigned,unsigned> loose){auto posed=m.pose({});Bvh solid(settled(posed,loose));auto ao=skylight(posed,solid,5.f);if(loose.first<loose.second){Bvh all(posed);auto own=skylight(posed,all,5.f,loose.first,loose.second);std::copy(own.begin()+loose.first,own.begin()+loose.second,ao.begin()+loose.first);}for(size_t i=0;i<ao.size();i++){float k=mix(1,ao[i],(m.links[i].part==Hair?hair:strength*.45f));for(float& c:m.mesh.v[i].c)c=std::min(1.f,c)*k;}}
// Keep only joints that carry something, so clips without skirts or tails still find every one.
static void joints(Mesh& m){vector<int> id(m.bones.size(),-1);vector<string> keep;for(auto& v:m.v)for(auto& w:v.w){if(w.second<=0){w={0,0};continue;}if(id[w.first]<0){id[w.first]=int(keep.size());keep.push_back(m.bones[w.first]);}w.first=id[w.first];}m.bones=keep;}
#include <chrono>
static void tick(const char* what){static auto t=std::chrono::steady_clock::now();auto n=std::chrono::steady_clock::now();if(getenv("CLOCK"))fprintf(stderr,"  %s %.1fs\n",what,std::chrono::duration<double>(n-t).count());t=n;}
struct Look{string key,kit;float gut=0;bool tucked=false;Dye dye;V3 hair0{17,14,15},hair1{70,58,54};float depth=.8f;bool woman=false;Kit::Cut cut{};Headwear headwear{};};
template<class Head,class Build> int wrestler(int argc,char** argv,const Look& who,Build build)try{
    if(argc!=5)throw std::runtime_error("<carrier> <output> <map size or 0> head|ring");const string job=argv[4];
    fs::path out=argv[2],human=out/"resource/native_human",shapes=out/"shapes";fs::create_directories(human/"tex");fs::create_directories(shapes);int size=std::stoi(argv[3]);
    Carrier rig(argv[1]);Grid flesh=sculpt(rig,build);Head head(rig,flesh);
    if(job=="ring"){
        fs::path tailor=out/"resource/native_tailoring";fs::create_directories(tailor/"cloth");Kit kit(rig,flesh,head);kit.gut=who.gut;kit.wobble=who.woman?0.f:.85f*ease(.30f,.90f,who.dye.fat);kit.tucked=who.tucked;kit.vested=who.woman;kit.cut=who.cut;kit.belt();kit.flesh();if(who.woman)kit.vest();kit.trunks(who.tucked?60.4f:63.4f-(who.gut<1?2.2f*(1-who.gut):0));kit.wraps();kit.strip();kit.knot();kit.cords();kit.wind();kit.pack();
        auto posed=kit.m.pose({});for(size_t i=0;i<posed.v.size();i++)if(len(kit.m.mesh.v[i].n)>.5f)posed.v[i].n=kit.m.mesh.v[i].n;Bvh solid(posed);auto ao=skylight(posed,solid,6.f);
        // The belt lifts off the seat when he leans, so cloth it covers at rest keeps only a soft shadow.
        for(size_t i=0;i<ao.size();i++)if(kit.m.links[i].part==Trunks)ao[i]=std::max(ao[i],.66f*ease(50.5f,53.f,kit.m.mesh.v[i].p.y));
        if(size){Attire look{head.tone,kit,who.dye};auto prefix=(tailor/"cloth"/who.kit).string();for(int slot=0;slot<2;slot++){Wic io;auto maps=skinMaps(size);bake(maps,posed,slot,kit.m.links,ao,[&](const Spot& s){return slot?look.cloth(s):look.skin(s);});if(slot)maps.writeSet(io,prefix+"_cloth");else writeSkin(io,maps,prefix+"_skin");}}
        for(size_t i=0;i<ao.size();i++)for(float& c:posed.v[i].c)c=mix(1,ao[i],.35f);kit.rest(posed);std::swap(posed.s[0],posed.s[1]);joints(posed);auto tan=tangents(posed);save(posed,(tailor/(who.kit+".mdl")).string(),&tan);kit.m.report(who.kit.c_str());return 0;
    }
    const string stem=who.key+"_portrait_face";const char* cuts[]={"","_hat","_helmet"};
    const int only=getenv("CUTS")?atoi(getenv("CUTS")):3;                          // drafts look at the first cut alone
    for(int c=0;c<only;c++){
        Model m;head.loose={0,0};head.skin(m);unsigned skin=m.count();Skull skull(m,skin);head.features(m);head.hairs(m);head.ears(m);head.hair(m,skull,c);studio::Bind::handedness(m.mesh);head.bind(m);tick("shape and hair");
        if(!c&&who.headwear.kind!=Headwear::None){auto body=m.pose({});Mesh hair=settled(body,head.loose),bare=body;bare.s.resize(1);Tied(hair,bare,who.headwear).write(rig,human,who.key+(who.headwear.kind==Headwear::Band?"_hachimaki":"_headcloth"),std::min(size,2048));tick("headwear");}
        if(size&&!c){auto maps=skinMaps(size);auto posed=m.pose({});Bvh solid(settled(posed,head.loose));auto ao=skylight(posed,solid,4.f);Wic io;
            bake(maps,posed,0,m.links,ao,[&](const Spot& s){return s.area==Ear||s.area==EarBack?head.ear(s):head.paint(s,(s.uv.x-.5f)/.153f,s.uv.y*2048);});
            bake(maps,posed,2,m.links,{},[&](const Spot& s){return head.fitting(s);});writeSkin(io,maps,(human/"tex"/(stem+"_skin")).string());
            Maps h(size);parallel(size,[&](int y){for(int x=0;x<size;x++){XY uv{(x+.5f)/size,(y+.5f)/size};auto k=strand(uv,who.hair0,who.hair1),q=strand({uv.x+1.f/size,uv.y},who.hair0,who.hair1);h.pixel(x,y,k.color,k.rough,(k.height-q.height)*60);}},12);h.writeSet(io,(human/"tex"/(stem+"_hair")).string());}
        tick("maps");joints(m.mesh);light(m,.8f,who.depth,head.loose);traveler::model(m,human,stem+cuts[c]);tick("light");traveler::shapes(m,shapes/(stem+cuts[c]));tick("save");
    }
    return 0;
}catch(const std::exception& e){fprintf(stderr,"%s\n",e.what());return 2;}
