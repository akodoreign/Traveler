// Rebuild the two visible shores. The maps, events and collision grid stay in gen_maps.py.
// Run tidal_shore.exe with the path to resource/native_environment.
#include "mesh.h"
#include <filesystem>

namespace {
float smooth(float a, float b, float x) {
    float t = clampf((x-a)/(b-a), 0, 1);
    return t*t*(3-2*t);
}
float unite(float a, float b, float r) {
    float t = std::max(0.f, r-std::abs(a-b));
    return std::max(a,b) + .25f*t*t/r;
}
float oval(float x, float z, float rx, float rz) {
    return (1-std::hypot(x/rx,z/rz))*std::min(rx,rz);
}
// Positive on sand. The same bank profile is used for both tides.
float distance(float x, float z, bool high) {
    float edge = smooth(0,3,z)*smooth(26,22,z);
    float ripples = .054f*sinf(4.3f*x+3.2f*z)+.028f*sinf(9.2f*z-2.4f*x);
    float dx = std::min(x-17,69-x);
    float u = x<43 ? z : z-.46f;
    float headlands = 1.09f*expf(-.62f*(u-6.45f)*(u-6.45f))
                    + 1.13f*expf(-.51f*(u-14.96f)*(u-14.96f));
    float shore = -dx + edge*(headlands+.21f*sinf(1.33f*u)+.16f*cosf(2.08f*u)+ripples+(high?.08f:.56f));
    if (high) return shore;
    // The crossing bends with the walkable cells. Carry enough shoulder past
    // the outer cell centres to roll down to sea level without narrowing it.
    float t = 2*(x-13)-.5f;
    float centre = 10.25f+.74f*sinf((t-4)*.077f)+.2f*sinf(t*.28f);
    float bar = 2.78f-std::abs(z-centre)+.12f*sinf(1.2f*x+.3f*z)+ripples;
    float bank = unite(shore,bar,2.4f);
    // Tidal pool on the south side with a narrow continuous sand lip.
    float a=x-49.5f,b=z-13.75f;
    float pocket=oval(a+.17f*b,b-.06f*a,1.73f,1.49f)+ripples;
    float lagoon=oval(a+.24f*b,b-.10f*a,.98f,.72f)+ripples*.6f;
    return std::min(unite(bank,pocket,1.15f),-lagoon);
}

struct Point {float x,z,d;};
using Poly = vector<Point>;
Poly clip(const Poly& poly, float level, bool above) {
    Poly out;
    if(poly.empty()) return out;
    Point a=poly.back();
    for(Point b:poly) {
        bool p=(a.d>=level)==above,q=(b.d>=level)==above;
        if(p!=q) {
            float f=(level-a.d)/(b.d-a.d);
            out.push_back({a.x+f*(b.x-a.x),a.z+f*(b.z-a.z),level});
        }
        if(q) out.push_back(b);
        a=b;
    }
    return out;
}

struct Sheet {
    Mesh mesh;
    std::map<std::pair<int,int>,uint32_t> ids;
    bool high, sea;
    Sheet(bool h,bool w):high(h),sea(w) {
        mesh.uvdim=2;
        mesh.s.resize(sea?1:high?2:3);
    }
    uint32_t vertex(Point p) {
        float x=p.x,z=p.z,d=p.d;
        auto key=std::make_pair(int(lroundf(1024*x)),int(lroundf(1024*z)));
        auto old=ids.find(key);
        if(old!=ids.end()) return old->second;
        float y=high?1.479f:1.079f;
        float u=x, v=z;
        if(sea) {
            float fade = smooth(0,2,z)*smooth(26,24,z);
            if(high) y+=.100f*smooth(0,.70f,-d);
            u+=fade*(.22f*sinf(.77f*z+x*.54f)+.13f*sinf(1.76f*z-.19f*x));
            v+=fade*(.17f*sinf(.61f*x+.9f*z)+.07f*sinf(1.87f*x-.24f*z));
        } else {
            float beach=smooth(0,high?.42f:.85f,d);
            y+=(1.549f-y)*beach;
            y+=smooth(0,1,d)*smooth(4,1,d)*(.028f*sinf(1.84f*x+z)+.018f*cosf(3.28f*z-x));
            u+=.06f*sinf(z*1.7f+x*.52f);
            v+=.09f*sinf(x*1.19f+z*.22f);
        }
        Vert vert{};
        vert.p={x,y,z};
        float tile=sea?4.7f:4.6f;
        vert.uv[0]=u/tile; vert.uv[1]=1-v/tile;
        uint32_t k=(uint32_t)mesh.v.size();
        mesh.v.push_back(vert);
        return ids[key]=k;
    }
    void face(int slot,uint32_t a,uint32_t b,uint32_t c) {
        auto& v=mesh.v;
        V3 n=cross(v[b].p-v[a].p,v[c].p-v[a].p);
        if(len(n)<1e-8f) return;
        mesh.s[slot].idx.insert(mesh.s[slot].idx.end(),{a,b,c});
        for(auto i:{a,b,c}) v[i].n=v[i].n+n;
    }
    void draw(const Poly& p,int slot) {
        if(p.size()<3) return;
        uint32_t a=vertex(p[0]),b=vertex(p[1]);
        for(size_t i=2;i<p.size();i++) {
            uint32_t c=vertex(p[i]);
            face(slot,a,b,c);
            b=c;
        }
    }
    // Low, wave-worn stones in small groups, always off the walking surface.
    void stone(float x,float z,float size,float phase) {
        uint32_t first=(uint32_t)mesh.v.size();
        for(int i=0;i<=4;i++) for(int j=0;j<10;j++) {
            float t=j*.62831853f, a=i*.39f;
            float r=size*cosf(a)*(1+.10f*sinf(3*t+phase)+.08f*cosf(5*t-phase));
            Vert v{};
            v.p={x+r*cosf(t),1.02f+size*.78f*sinf(a),z+r*.70f*sinf(t)};
            v.uv[0]=v.p.x*.9f; v.uv[1]=v.p.z*.9f;
            mesh.v.push_back(v);
        }
        for(int i=0;i<4;i++) for(int j=0;j<10;j++) {
            uint32_t a=first+i*10+j,b=first+i*10+(j+1)%10;
            face(2,a,a+10,b); face(2,b,a+10,b+10);
        }
        for(int j=1;j<9;j++) face(2,first+40,first+41+j,first+40+j);
    }
    void finish(std::string path) {
        for(auto& v:mesh.v) v.n=unit(v.n);
        for(auto& s:mesh.s) if(s.idx.empty()) throw std::runtime_error("missing surface");
        save(mesh,path,nullptr);
        auto check=load(path);
        if(check.v.size()!=mesh.v.size()) throw std::runtime_error("mesh failed readback");
        printf("%s: %zu vertices\n",path.c_str(),mesh.v.size());
    }
};

void build(const std::string& folder,bool high) {
    Sheet land(high,false),water(high,true);
    const float wet=high?.36f:.61f;
    auto point=[&](int i,int j) {
        float x=i*.2f,z=j*.2f;
        return Point{x,z,distance(x,z,high)};
    };
    auto split=[&](const Poly& p) {
        auto sand=clip(p,0,true);
        land.draw(clip(sand,wet,true),0);
        land.draw(clip(sand,wet,false),1);
        water.draw(clip(p,0,false),0);
    };
    for(int j=0;j<130;j++) for(int i=0;i<430;i++) {
        auto a=point(i,j),b=point(i,j+1),c=point(i+1,j+1),d=point(i+1,j);
        split({a,b,c}); split({a,c,d});
    }
    if(!high) {
        for(float x:{18.4f,24.6f,32.9f,41.2f,52.4f,60.7f,67.1f}) {
            float side=sinf(3*x)>0?1.f:-1.f;
            float z=10;
            while(distance(x,z,false)>-.22f && z>2 && z<22) z+=.05f*side;
            land.stone(x,z,.34f,x);
            land.stone(x+.45f,z+.12f*side,.20f,x+.4f);
            land.stone(x-.34f,z+.24f*side,.15f,x-.3f);
        }
    }
    std::string path=folder+(high?"/m236_landbridge":"/m212_landbridge");
    land.finish(path+".mdl");
    water.finish(path+"_water.mdl");
}
}
int main(int argc,char** argv) {
    if(argc!=2 || !std::filesystem::is_directory(argv[1])) return 1;
    build(argv[1],false);
    build(argv[1],true);
}
