// Convert an actor from registered photo space (+Z forward, +X camera right)
// to native bind space (+X forward, +Z camera right). Every piece retains its
// own anchor. The game supplies all finger, weapon and locomotion transforms.
#pragma once
#include "groom.h"
#include "limbs.h"
namespace studio {
struct SocketRing {
    static constexpr int samples=512;
    float height=0;
    struct K {float radius,head;V3 normal;};
    K ring[samples];
    K sample(float radians)const{
        float x=radians*(samples/tau)+samples;
        int i=int(floorf(x));float f=x-i;
        auto a=ring[i%samples],b=ring[(i+1)%samples];
        return {mix(a.radius,b.radius,f),mix(a.head,b.head,f),unit(mix(a.normal,b.normal,f))};
    }
};
struct Bind {
    SocketRing lo,hi,mid,base,end;
    explicit Bind(const fs::path& dir){
        static_assert(sizeof(SocketRing)==(1+5*SocketRing::samples)*sizeof(float));
        std::ifstream file(dir/"socket.bin",std::ios::binary);
        if(!file.read((char*)&lo,sizeof lo)||!file.read((char*)&hi,sizeof hi)||lo.height>=hi.height)
            throw std::runtime_error("missing shared neck sections");
        if(!file.read((char*)&mid,sizeof mid)||!file.read((char*)&base,sizeof base)||
           !file.read((char*)&end,sizeof end)||!(end.height<base.height&&base.height<mid.height&&mid.height<lo.height))
            throw std::runtime_error("resample lower socket before this export");
    }
    SocketRing::K throat(float row,float a)const{
        auto pair=[&](const SocketRing& r,const SocketRing& s,float t) {
            auto left=r.sample(a),right=s.sample(a);
            return SocketRing::K{mix(left.radius,right.radius,t),mix(left.head,right.head,t),
                                 unit(mix(left.normal,right.normal,t))};
        };
        if(row<=1347)return pair(hi,lo,remap(1330,1347,row));
        if(row<=1360)return pair(lo,mid,remap(1347,1360,row));
        if(row<=1375)return pair(mid,base,remap(1360,1375,row));
        return pair(base,end,remap(1375,1390,row));
    }
    struct Painter {
        Mesh& m;
        Vert& v;
        int n=0;
        void add(const string& bone,float weight=1) {
            if(weight<=1e-5f)return;
            if(n>=4||weight>1.001f)throw std::runtime_error("invalid bind weights");
            auto it=std::find(m.bones.begin(),m.bones.end(),bone);
            int index=int(it-m.bones.begin());
            if(it==m.bones.end())m.bones.push_back(bone);
            v.w[n++]={index,weight};
        }
        void done(){
            if(n==0)throw std::runtime_error("unbound");
            float w=0;
            for(int j=0;j<n;j++){
                w+=v.w[j].second;
                if(v.w[j].second>v.w[0].second)std::swap(v.w[0],v.w[j]);
            }
            if(fabsf(w-1)>.0001f)throw std::runtime_error("unbalanced");
        }
    };
    static V3 orient(V3 p){return V3{p.z,p.y,p.x}*.077f;}
    static void handedness(Mesh& m) {
        for(auto& surface:m.s)for(size_t i=0;i<surface.idx.size();i+=3)
            std::swap(surface.idx[i+1],surface.idx[i+2]);
    }
    void contactNormals(const Model& source,Mesh& ready)const{
        for(unsigned i=0;i<source.count();++i){
            auto link=source.links[i];
            if(i>=unsigned((Face::rows+1)*(Face::cols+1)))continue;
            auto& v=ready.v[i];
            float row=2048*v.uv[1]-180;
            // Broad indirect light along the jaw, tapering to the measured
            // socket normals. Keep the lip, chin and ear contours sharp.
            float front=ease(.35f,.92f,cosf(link.side));
            float spread=ease(mix(842,1134,front),mix(1030,1228,front),row)*ease(1354,1306,row);
            V3 radial=unit({v.p.x-.17f,-.10f,v.p.z});
            float lower=ease(-.04f,-.76f,v.n.y);
            v.n=unit(mix(v.n,radial,spread*lower*mix(.54f,.64f,front)));
            if(link.part!=Socket)continue;
            // The original neck cap turns upward to close behind the skull.
            // Follow the outer wall through that cap. Only blend to the
            // source normals on the trunk-side rings below the overlap.
            // At the back and sides, the lower neck sweeps out towards
            // the shoulders. Interpolating through the front-facing
            // downward slope on that arc makes a band behind both ears.
            V3 seam=end.sample(link.side).normal;
            float arc=ease(.67f,-.32f,cosf(link.side));
            auto dir=unit(V3{cosf(link.side),mix(-.23f,.04f,arc),sinf(link.side)});
            auto shell=unit(mix(dir,seam,ease(mix(1310,1255,arc),1384,row)));
            v.n=unit(mix(v.n,shell,ease(mix(1249,1210,arc),mix(1342,1295,arc),row)));
            // The oblique contour can double back where the mandible
            // overlaps the source neck. Carry one continuous inclination
            // to the sampled ring while preserving its azimuth.
            float ny=mix(mix(-.49f,-.29f,arc),seam.y,ease(1215,1387,row));
            float up=mix(v.n.y,ny,ease(1194,1259,row));
            V3 flat=unit(V3{v.n.x,0,v.n.z});
            v.n=flat*sqrtf(std::max(0.f,1-up*up))+V3{0,up,0};
        }
    }
    void head(Model& actor)const{
        actor.mesh.weights=true;
        handedness(actor.mesh);
        for(unsigned j=0;j<actor.count();++j){
            auto& v=actor.mesh.v[j];
            auto link=actor.links[j];
            Painter w{actor.mesh,v};
            v.p=orient(v.p-V3{3,511,0})+V3{.17f,100.6f,0};
            for(auto& d:actor.motion[j].d)d=orient(d);
            if(link.part==Socket){
                float row=2048*v.uv[1]-180;
                auto joint=throat(row,link.side);
                // The last strip extends INSIDE the unaltered native neck.
                // The upper strip clears the closed source cap.
                float y=curve(row,{{1260,hi.height+.93f},{1316,hi.height+.19f},
                                    {1330,hi.height},{1347,lo.height},{1360,mid.height},
                                    {1375,base.height},{1390,end.height},{1404,end.height-.15f}});
                float radius=joint.radius+curve(row,
                    {{1270,.32f},{1325,.182f},{1330,.15f},{1347,.105f},{1360,.073f},
                     {1375,.05f},{1390,-.047f},{1404,-.16f}});
                float blend=ease(1251,1330,row);
                V3 seam={.17f+radius*cosf(link.side),y,radius*sinf(link.side)};
                v.p=mix(v.p,seam,blend);
                float neck=blend*(1-joint.head);
                w.add("neck",neck);w.add("head",1-neck);
            } else if(link.part==Hair){
                w.add("tail",.19f*link.amount);w.add("head",1-.19f*link.amount);
            } else w.add("head");
            w.done();
        }
    }
    static float torsoY(float row) {
        return curve(row,{{217,100.27f},{231,99.f},{269,96.18f},{311,93.33f},{355,89.72f},
          {419,84.79f},{503,77.9f},{549,73.85f},{611,66.85f},{652,63.36f},{740,57.25f},{845,49.75f}});
    }
    static void upper(Painter& w,V3 p,Link link){
        float v=750-p.y,y=torsoY(v);
        float scale=curve(v,{{228,.081f},{281,.085f},{324,.082f},{386,.079f},
                             {538,.081f},{612,.081f},{845,.078f}});
        w.v.p={p.z*scale,y,p.x*scale};
        if(link.part==Skirt||(link.part==Waist&&v>610)){
            float center=link.part==Skirt?link.amount:.65f;
            int k=int(roundf(center*(8/tau)))&7;
            // Keep propped-up plates just below the sash. The seated
            // skirt joints already translate upwards during seiza.
            float panel=ease(626,793,v)*.86f;
            w.add("skirt"+std::to_string(k)+"a",panel);
            float spine=.43f*ease(638,610,v);
            w.add("spine",spine);w.add("pelvis",1-panel-spine);
        } else {
            float neck=ease(289,225,v)*.52f;
            float chest=ease(73,88,y);
            float spine=(1-chest)*ease(62.1f,72.6f,y);
            w.add("neck",neck);w.add("chest",chest-neck);
            w.add("spine",spine);w.add("pelvis",1-chest-spine);
        }
    }
    static void arm(Painter& w,V3 p,Link link){
        float s=link.side, v=750-p.y;
        string side=s>0?"F":"N";
        // Unwind each inclined cross section before lowering the arm. The
        // shoulder plates remain rigid sheets with their own slope.
        float slope=link.part==Shoulder?.04f:link.part==Glove?.15f:.31f;
        for(int i=0;i<3;i++)v=750-p.y+slope*(s*p.x-Limbs::armAxis(v));
        float y=curve(v,{{250,98.4f},{278,96.55f},{318,93.9f},{399,87.4f},
              {493,79.52f},{535,76.5f},{594,71.32f},{684,61.55f},{755,57.42f},{800,54.8f}});
        float axis=curve(y,{{51,13.2f},{61.5f,13.2f},{76.5f,12.5f},{93,11.5f},{97,10.3f}});
        float scale=curve(v,{{268,.087f},{347,.087f},{417,.079f},{534,.074f},
                             {573,.072f},{671,.069f},{708,.063f},{790,.060f}});
        float dx=p.x-s*Limbs::armAxis(v);
        float extent=scale;
        if(link.part==Sleeve)extent*=1+.21f*ease(414,315,v)*ease(0,-18,s*dx);
        w.v.p={(p.z-Limbs::armDepth(v))*scale,y,s*axis+dx*extent};
        if(link.part==Shoulder)w.add("upper"+side);
        else if(link.part==Glove)w.add("hand"+side);
        else {
            float chest=link.part==Sleeve?.64f*ease(361,262,v)*ease(13,-29,s*dx):0;
            auto f=armShare(w.v.p,1-chest,true);
            w.add("chest",chest);w.add("upper"+side,f.upper);
            w.add("fore"+side,f.fore);w.add("hand"+side,f.hand);
        }
    }
    static void leg(Painter& w,V3 p,Link link){
        float s=link.side,v=750-p.y;
        string side=s>0?"F":"N";
        float y=curve(v,{{610,66.85f},{652,63.36f},{740,57.25f},{845,49.75f},{981,37.95f},
                         {1057,31.5f},{1196,20.45f},{1387,6},{1430,3.39f},{1493,.20f},{1499,.0f}});
        float r=curve(v,{{611,.075f},{881,.062f},{990,.063f},{1076,.066f},{1290,.070f},{1499,.070f}});
        float axis=Limbs::legAxis(v);
        float x=p.z*curve(v,{{620,.070f},{785,.066f},{1050,.068f},{1387,.071f},{1499,.074f}});
        w.v.p={x,y,5.5f*s+(p.x-axis*s)*r};
        if(link.part==Boot)w.add("foot"+side);
        else if(link.part==Knee)w.add("shin"+side);
        else {
            float pelvis=ease(52,61.5f,y),shin=ease(35.1f,29.55f,y);
            float foot=ease(8,4,y);
            w.add("pelvis",pelvis);w.add("thigh"+side,1-pelvis-shin);
            w.add("shin"+side,shin-foot);w.add("foot"+side,foot);
        }
    }
    void garment(Model& kit)const {
        kit.mesh.weights=true;
        handedness(kit.mesh);
        for(unsigned j=0;j<kit.count();++j){
            auto& v=kit.mesh.v[j];
            auto link=kit.links[j];
            Painter w{kit.mesh,v};
            switch(link.part){
            case Trunk:case Collar:case Skirt:case Waist:upper(w,v.p,link);break;
            case Sleeve:case Shoulder:case Bracer:case Glove:arm(w,v.p,link);break;
            case Trouser:case Knee:case Shin:case Boot:leg(w,v.p,link);break;
            default:throw std::runtime_error("unexpected part or preview geometry");
            }
            w.done();
            for(float& f:v.c)f=std::min(f,1.f);
        }
    }
};
} // namespace studio
