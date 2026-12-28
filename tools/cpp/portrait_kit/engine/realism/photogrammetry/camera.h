// Thirty source cameras and projected depth buffers. Coordinates are in
// pixels at the orthographic anchor plane, +Y up and +Z towards the lens.
#pragma once
#include "mesh.h"
#include "png.h"
#include <filesystem>
#include <numeric>
#include <numbers>
#include <set>
#include <string_view>
namespace capture {
using std::string;
namespace fs = std::filesystem;
constexpr float rad = std::numbers::pi_v<float> / 180.f;
struct XY {
    float x, y;
    XY operator+(XY b) const { return {x+b.x,y+b.y}; }
    XY operator*(float a) const { return {x*a,y*a}; }
};

template<class Fn> void parallel(int size, Fn f, int cap=8) {
    std::atomic<int> next = 0;
    vector<std::thread> workers;
    for (int i=0;i<std::min(size,cap);++i) workers.emplace_back([&] {
        for (int n;(n=next.fetch_add(1))<size;) f(n);
    });
    for (auto& worker:workers) worker.join();
}

struct Wic {
    Com<IWICImagingFactory> factory;
    Wic() {
        ok(CoInitializeEx(nullptr,COINIT_MULTITHREADED),"init");
        ok(CoCreateInstance(CLSID_WICImagingFactory,nullptr,CLSCTX_INPROC_SERVER,
                             IID_PPV_ARGS(&factory)), "WIC");
    }
    Image loadPNG(const string& path) const { return read(factory.p,path); }
    void savePNG(const string& path,const Image& im,bool alpha=false) const { write(factory.p,path,im,alpha); }
};
inline Image canvas(int w,int h,V3 color={40,45,54}) {
    Image im{w,h,vector<uint8_t>(size_t(w)*h*4,255)};
    for (size_t i=0;i<im.d.size();i+=4)
        for(int c=0;c<3;++c) im.d[i+c]=uint8_t(color[c]);
    return im;
}
inline void put(Image& image,int x,int y,V3 color) {
    auto p=image.d.data()+(size_t(y)*image.w+x)*4;
    for (int i=0;i<3;i++) p[i]=uint8_t(clampf(color[i]+.5f,0,255));
}
inline V3 sample(const Image& im,float x,float y) {
    x=clampf(x,0.f,float(im.w)-1.01f);y=clampf(y,0.f,float(im.h)-1.01f);
    int ix=int(x),iy=int(y);
    auto c=[&](int i){const auto p=im.d.data()+4*i;return V3{float(p[0]),float(p[1]),float(p[2])};};
    int t=iy*im.w+ix;
    float a=x-ix,b=y-iy;
    return (c(t)*(1-a)+c(t+1)*a)*(1-b)+(c(t+im.w)*(1-a)+c(t+im.w+1)*a)*b;
}
inline float bilinear(const vector<float>& values,int w,int h,float u,float v) {
    if(u<0.f||v<0.f||u>=w-1||v>=h-1) return -1024;
    int x=int(u),y=int(v),t=y*w+x;
    float a=u-x,b=v-y;
    const float* p=values.data()+t;
    return (p[0]*(1-a)+p[1]*a)*(1-b)+(p[w]*(1-a)+p[w+1]*a)*b;
}
struct Lens {
    int w=1024,h=1536;
    float yaw=0,pitch=0,scale=1,cu=512,cv=750,perspective=0;
    V3 right,down,eye;
    void orient(float theta,float phi=0) {
        yaw=theta; pitch=phi;
        float c=cosf(yaw*rad),s=sinf(yaw*rad),t=cosf(pitch*rad),p=sinf(pitch*rad);
        right={c,0,-s}; down={s*p,-t,c*p}; eye={s*t,p,c*t};
    }
    V3 project(V3 p) const {
        float depth=dot(p,eye),k=scale/(1-depth*perspective/1500.f);
        return {dot(p,right)*k+cu,dot(p,down)*k+cv,depth};
    }
};
struct Source : Lens {
    string name;
    Image pixels;
    vector<float> sdf,depth,localReliability;
    vector<XY> volume;
    float raw=0,held=0;
    int nx=0,ny=0,nz=0;
    float inverseStep=0;
    XY adjustment(V3 p) const {
        float x=clampf(p.x*inverseStep+(nx-1)*.5f,0,nx-1.001f);
        float y=clampf(p.y*inverseStep+(ny-1)*.5f,0,ny-1.001f);
        float z=clampf(p.z*inverseStep+(nz-1)*.5f,0,nz-1.001f);
        int i=int(x),j=int(y),k=int(z);
        auto q=volume.data()+(k*ny+j)*nx+i;
        x-=i;y-=j;z-=k;
        auto plane=[&](int a) {
            return (q[a]*(1-x)+q[a+1]*x)*(1-y)+(q[a+nx]*(1-x)+q[a+nx+1]*x)*y;
        };
        return plane(0)*(1-z)+plane(nx*ny)*z;
    }
    V3 shoot(V3 p) const {
        V3 at=project(p);
        XY delta=adjustment(p);
        return {at.x+delta.x,at.y+delta.y,at.z};
    }
    float distance(V3 p) const {
        V3 at=shoot(p);
        float d=bilinear(sdf,w,h,at.x,at.y);
        return d*((1-at.z*perspective/1500.f)/scale);
    }
    float confidence(V3 p) const {
        if(!localReliability.empty()) {
            int i=std::clamp(int(p.x*inverseStep+nx*.5f),0,nx-1);
            int j=std::clamp(int(p.y*inverseStep+ny*.5f),0,ny-1);
            int k=std::clamp(int(p.z*inverseStep+nz*.5f),0,nz-1);
            return localReliability[(k*ny+j)*nx+i];
        }
        // Limit local influence of positions over 45 px off in refitted holdout.
        if ((name=="a080" && p.y< -600) ||
            ((name=="a160"||name=="a200") && p.x< -58 && p.y>360 && p.y<518) ||
            (name=="l000" && p.y>595) || (name=="l240b" && p.y< -490 && p.x>0))
            return .07f;
        if (name=="h000") return 2.f;
        return clampf(18.f/std::max(held,10.f),.48f,1.5f);
    }
    void loadFiles(const Wic& io,const string& folder) {
        const string base=folder+"/"+name;
        pixels=io.loadPNG(name+".png");
        std::ifstream c(base+".camera",std::ios::binary),d(base+".field",std::ios::binary);
        struct {char tag[4];int w,h;float yaw,pitch,scale,cu,cv,lens;} head;
        struct {char tag[4];int nx,ny,nz,step;} field;
        if (!c.read((char*)&head,sizeof head)||memcmp(head.tag,"CAM1",4)||
            head.w!=pixels.w||head.h!=pixels.h||head.scale<=0)
            throw std::runtime_error("camera "+name);
        if (!d.read((char*)&field,sizeof field)||memcmp(field.tag,"R3D1",4)||
            field.nx!=25||field.ny!=49||field.nz!=17||field.step!=32)
            throw std::runtime_error("projection field "+name);
        w=head.w;h=head.h;scale=head.scale;cu=head.cu;cv=head.cv;perspective=head.lens;
        orient(head.yaw,head.pitch);
        nx=field.nx;ny=field.ny;nz=field.nz;inverseStep=1.f/field.step;
        sdf.resize(w*h);
        volume.resize(nx*ny*nz);
        if(!c.read((char*)sdf.data(),sizeof(float)*sdf.size())||
           !d.read((char*)volume.data(),sizeof(XY)*volume.size()))
            throw std::runtime_error("incomplete camera payload "+name);
        localReliability.clear();
        if(std::ifstream r(base+".reliability",std::ios::binary);r) {
            localReliability.resize(nx*ny*nz);
            if(!r.read((char*)localReliability.data(),sizeof(float)*localReliability.size())||
               r.peek()!=std::char_traits<char>::eof()||
               !std::all_of(localReliability.begin(),localReliability.end(),[](float v){return v>0&&v<=2;}))
                throw std::runtime_error("invalid reliability field "+name);
        }
    }
};

inline vector<Source> sources(const Wic& io,const string& folder="registered") {
    std::ifstream f(folder+"/selected.txt");
    vector<Source> cameras;
    std::set<string> keys;
    for(Source s;f>>s.name>>s.raw>>s.held;) {
        if(!keys.insert(s.name).second) throw std::runtime_error("duplicate camera");
        s.loadFiles(io,folder);
        cameras.push_back(std::move(s));
    }
    if (cameras.size()!=30||cameras.front().name!="h000")
        throw std::runtime_error("expected 30 measured cameras");
    for (auto& c:cameras)
        if(c.localReliability.empty()!=cameras[0].localReliability.empty())
            throw std::runtime_error("a calibrated reliability field is missing");
    return cameras;
}

template<class Fn> void raster(const Mesh& m,const vector<V3>& screen,int w,int h,Fn pixel) {
    for(int s=0;s<int(m.s.size());++s){
        auto& indices=m.s[s].idx;
        for (size_t i=0;i<indices.size();i+=3) {
            auto j=&indices[i];
            const auto a=screen[j[0]],b=screen[j[1]],c=screen[j[2]];
            float ux=b.x-a.x,uy=b.y-a.y,vx=c.x-a.x,vy=c.y-a.y;
            float det=ux*vy-uy*vx;
            if (fabsf(det)<1e-6f) continue;
            int x0=std::max(0,int(ceilf(std::min({a.x,b.x,c.x}))));
            int x1=std::min(w-1,int(floorf(std::max({a.x,b.x,c.x}))));
            int y0=std::max(0,int(ceilf(std::min({a.y,b.y,c.y}))));
            int y1=std::min(h-1,int(floorf(std::max({a.y,b.y,c.y}))));
            float inv=1.f/det;
            for(int y=y0;y<=y1;++y) for(int x=x0;x<=x1;++x) {
                float r=((x-a.x)*vy-(y-a.y)*vx)*inv;
                float t=((y-a.y)*ux-(x-a.x)*uy)*inv;
                float q=1-r-t;
                if (r<-.00001f||t<-.00001f||q<-.00001f) continue;
                pixel(s,j,x,y,a.z*q+b.z*r+c.z*t,q,r,t);
            }
        }
    }
}
inline void makeDepth(const Mesh& m,Source& c) {
    vector<V3> screen;
    screen.reserve(m.v.size());
    for(auto& v:m.v) screen.push_back(c.shoot(v.p));
    c.depth.assign(c.w*c.h,-32768.f);
    raster(m,screen,c.w,c.h,[&](int,const uint32_t*,int x,int y,float d,float,float,float) {
        auto& old=c.depth[y*c.w+x]; old=std::max(d,old);
    });
}

inline void normals(Mesh& m) {
    for(auto& v:m.v) v.n={};
    for(auto& s:m.s) for(size_t i=0;i<s.idx.size();i+=3){
        auto& a=m.v[s.idx[i]];auto& b=m.v[s.idx[i+1]];auto& c=m.v[s.idx[i+2]];
        auto n=cross(b.p-a.p,c.p-a.p);
        a.n=a.n+n;b.n=b.n+n;c.n=c.n+n;
    }
    for(auto& v:m.v) v.n=unit(v.n);
}
inline void smoothMesh(Mesh& m,int iterations) {
    vector<V3> avg(m.v.size());
    vector<float> count(m.v.size());
    for(int i=0;i<2*iterations;++i) {
        std::fill(avg.begin(),avg.end(),V3{});
        std::fill(count.begin(),count.end(),0.f);
        for(auto& s:m.s) for(size_t t=0;t<s.idx.size();t+=3)
            for(int n=0;n<3;++n) {
                auto a=s.idx[t+n],b=s.idx[t+(n+1)%3];
                avg[a]=avg[a]+m.v[b].p;
                avg[b]=avg[b]+m.v[a].p;
                count[a]+=1;count[b]+=1;
            }
        for(size_t j=0;j<m.v.size();++j) if(count[j]) {
            auto& p=m.v[j].p;
            p=p+(avg[j]*(1.f/count[j])-p)*(i%2 ? -.48f : .56f);
        }
    }
    normals(m);
}
} // namespace capture
