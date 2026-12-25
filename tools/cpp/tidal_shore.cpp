// Rebuild the two visible shores. The maps, events and collision grid stay in gen_maps.py.
// Run tidal_shore.exe with the path to resource/native_environment.
#include "nature_paint.h"
#include <filesystem>

namespace {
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
    float shore = -dx + edge*(headlands+.21f*sinf(1.33f*u)+.16f*cosf(2.08f*u)+ripples+(high?.60f:.86f));
    if (high) return shore;
    // The crossing bends with the walkable cells. Carry enough shoulder past
    // the outer cell centres to roll down to sea level without narrowing it.
    float t = 2*(x-13)-.5f;
    float centre = 10.25f+.74f*sinf((t-4)*.077f)+.2f*sinf(t*.28f);
    float bar = 3.04f-std::abs(z-centre)+.12f*sinf(1.2f*x+.3f*z)+ripples;
    float bank = unite(shore,bar,2.4f);
    // Tidal pool on the south side with a narrow continuous sand lip.
    float a=x-49.5f,b=z-13.75f;
    float pocket=oval(a+.17f*b,b-.06f*a,1.98f,1.79f)+ripples;
    float lagoon=oval(a+.24f*b,b-.10f*a,.89f,.59f)+ripples*.6f;
    return std::min(unite(bank,pocket,1.15f),-lagoon);
}

float beachY(float x,float z,float d,bool high) {
    float water=high?1.479f:1.079f;
    float blend=smooth(0,high?.24f:.32f,d);
    float swale=.014f*sinf(1.84f*x+z)+.009f*cosf(3.28f*z-x)+.009f*sinf(.46f*x+1.34f*z);
    float edge=smooth(0,1.6f,z)*smooth(26,24.4f,z)*smooth(0,1,x)*smooth(86,85,x);
    float dry=mixf(1.549f,1.520f+swale,edge);
    // A narrower lip keeps toes grounded even on the tide pool's single-cell rim.
    return mixf(water,dry,blend);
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
        mesh.s.resize(sea?1:4);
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
            y=beachY(x,z,d,high);
            u+=.14f*sinf(z*1.17f+x*.52f)+.064f*sinf(z*.27f+x*.72f);
            v+=.096f*sinf(x*1.19f+z*.22f)+.21f*cosf(x*.36f+z*.69f);
        }
        Vert vert{};
        if(!sea){
            float q=fbm(x*.53f,z*.49f,0,0,64,3);
            float washes=d+.49f*(q-.5f)+.12f*sinf(4.6f*z-1.48f*x);
            float dry=smooth(.02f,1.55f,washes);
            float breakup=.70f+.30f*q+.10f*sinf(x*.74f+z*.57f)*sinf(z*.97f);
            V3 col=mix({.39f,.48f,.53f},{1,.95f,.87f},dry)*breakup;
            // Sea grass roots and windblown sand collect under groups of pines.
            float bank=std::min(x,86-x);
            float canopy=hypotf(bank-14.7f,std::min(std::abs(z-16.4f),std::abs(z-5.9f)));
            col=mix(col,{.40f,.48f,.23f},smooth(2.4f,.32f,canopy+.9f*(q-.42f))*.75f);
            col=mix({1,1,1},col,smooth(0,1.4f,z)*smooth(26,24.6f,z)*smooth(0,1,x)*smooth(86,85,x));
            vert.c[0]=col.x; vert.c[1]=col.y; vert.c[2]=col.z;
        }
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
    #include "tidal_detail.h"
    void finish(std::string path) {
        for(auto& v:mesh.v) v.n=unit(v.n);
        for(auto& s:mesh.s) if(s.idx.empty()) throw std::runtime_error("missing surface");
        auto tan=tangents(mesh);
        save(mesh,path,sea?nullptr:&tan);
        auto check=load(path);
        if(check.v.size()!=mesh.v.size()) throw std::runtime_error("mesh failed readback");
        printf("%s: %zu vertices\n",path.c_str(),mesh.v.size());
    }
};

void build(const std::string& folder,bool high) {
    Sheet land(high,false),water(high,true);
    const float wet=high?.21f:.26f;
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
    land.decorate();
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
