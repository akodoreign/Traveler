// Geometry, expression weights and texture sampling for a reconstructed
// actor before the measured A pose is seated on the shared performance rig.
#pragma once
#include "camera.h"
#include <functional>
namespace studio {
using namespace capture;
constexpr float tau=2*std::numbers::pi_v<float>;
inline float sq(float a){return a*a;}
inline float sat(float a){return clampf(a,0,1);}
inline float remap(float a,float b,float x){return sat((x-a)/(b-a));}
inline float ease(float a,float b,float x){float t=remap(a,b,x);return t*t*(3-2*t);}
inline float bell(float x,float w){return expf(-sq(x/w));}
inline float sign(float a){return a<0?-1.f:1.f;}
inline float mix(float x,float y,float k){return x+(y-x)*k;}
inline V3 mix(V3 x,V3 y,float k){return x+(y-x)*k;}
inline V3 product(V3 a,V3 b){return {a.x*b.x,a.y*b.y,a.z*b.z};}
inline float noise(int x,int y=0) {
    uint32_t a=uint32_t(x)*0x64ca991fu+uint32_t(y)*0x869d12e5u+84217u;
    a^=a>>16;a*=0x7feb352du;a^=a>>15;a*=0x846ca68bu;a^=a>>16;
    return float(a>>8)*(1.f/16777216.f);
}
inline float grain(float x,float y) {
    int a=int(floorf(x)),b=int(floorf(y));
    float fx=ease(0,1,x-a),fy=ease(0,1,y-b);
    return mix(mix(noise(a,b),noise(a+1,b),fx),mix(noise(a,b+1),noise(a+1,b+1),fx),fy);
}
struct Sample {float t,value;};
// Local cubic interpolation through measured contours. Slope limiting keeps
// silhouette bounds from ringing at a flat toe, eyelid corner or chin.
inline float curve(float t,std::initializer_list<Sample> data) {
    auto first=data.begin(),end=data.end();
    if(t<=first->t)return first->value;
    if(t>=(end-1)->t)return (end-1)->value;
    auto right=std::upper_bound(first,end,t,[](float v,const Sample& s){return v<s.t;});
    auto left=right-1;
    float dt=right->t-left->t,dy=right->value-left->value;
    auto slope=[&](const Sample* s) {
        if(s==first||s+1==end)return dy;
        float a=(s->value-(s-1)->value)/(s->t-(s-1)->t);
        float b=((s+1)->value-s->value)/((s+1)->t-s->t);
        return a*b<=0?0.f:2*a*b/(a+b)*dt;
    };
    float u=(t-left->t)/dt,w=1-u;
    return mix(left->value,right->value,u*u*(3-2*u))+u*w*(w*slope(left)-u*slope(right));
}
struct Hull {
    int nx=0,ny=0,nz=0,step=0;
    vector<float> volume;
    Hull(const string& path="registered/hull2/occupancy.bin"){
        std::ifstream in(path,std::ios::binary);
        char magic[4];int shape[4];
        if(!in.read(magic,4)||memcmp(magic,"VHL1",4)||!in.read((char*)shape,16))
            throw std::runtime_error("invalid volume");
        nx=shape[0];ny=shape[1];nz=shape[2];step=shape[3];
        if((nx-1)*step!=768||(ny-1)*step!=1536||(nz-1)*step!=512)
            throw std::runtime_error("unexpected volume scale");
        volume.resize(size_t(nx)*ny*nz);
        if(!in.read((char*)volume.data(),volume.size()*4))throw std::runtime_error("short volume");
    }
    float at(float x,float v,float z) const {
        x=(x+384)/step;v=(1518-v)/step;z=(z+256)/step;
        if(x<0||v<0||z<0||x>=nx-1||v>=ny-1||z>=nz-1)return -100;
        int i=int(x),j=int(v),k=int(z);
        x-=i;v-=j;z-=k;
        auto p=volume.data()+(k*ny+j)*nx+i;
        auto layer=[&](int d){
            return mix(mix(p[d],p[d+1],x),mix(p[d+nx],p[d+nx+1],x),v);
        };
        return mix(layer(0),layer(nx*ny),z);
    }
    // Intersect toward the first visible depth in a specified anatomical
    // window. Callers constrain depth so rear hair cannot replace a jacket.
    float range(float x,float v,float from,float to,float fallback)const{
        float d=sign(to-from)*step,prev=at(x,v,from);
        if(prev>=0)return from;
        for(float z=from+d;(z-to)*d<0;z+=d){
            float current=at(x,v,z);
            if(current>=0)return z-d*current/(current-prev);
            prev=current;
        }
        return fallback;
    }
    float width(float x,float v,float z,float from,float to,float fallback) const{
        float d=sign(to-from)*step,prev=at(x+from,v,z);
        if(prev>=0)return from;
        for(float a=from+d;(a-to)*d<0;a+=d) {
            float n=at(x+a,v,z);
            if(n>=0)return a-d*n/(n-prev);
            prev=n;
        }
        return fallback;
    }
};
enum Control { BlinkL,BlinkR,Raise,Knit,Smile,Frown,Open,LookL,LookR,Count };
const char* const controls[Count]={"blink_left","blink_right","brow_raise","brow_knit","smile",
                                   "frown","mouth_open","look_left","look_right"};
struct Movement { V3 d[Count]{}; };
enum Binding { Cranium,Socket,Hair,Trunk,Collar,Sleeve,Shoulder,Bracer,Glove,Waist,Skirt,
               Trouser,Knee,Shin,Boot,Underlay,Accessory };
struct Link {
    Binding part=Cranium;
    float side=0, amount=0; // sign in the source front and continuous attachment weight
};
struct Model {
    Mesh mesh;
    vector<Movement> motion;
    vector<Link> links;
    Model(int slots=3){mesh.s.resize(slots);mesh.uvdim=2;}
    unsigned count() const{return unsigned(mesh.v.size());}
    unsigned vertex(V3 p,XY uv,Link link={},Movement m={},V3 tint={1,1,1}){
        if(!std::isfinite(dot(p,p))||!std::isfinite(uv.x+uv.y))throw std::runtime_error("invalid vertex");
        Vert v;v.p=p;v.uv[0]=uv.x;v.uv[1]=uv.y;
        for(int k=0;k<3;k++)v.c[k]=tint[k];
        mesh.v.push_back(v);motion.push_back(m);links.push_back(link);
        return count()-1;
    }
    void triangle(int mat,unsigned a,unsigned b,unsigned c,bool reverse=false) {
        if(reverse)std::swap(b,c);
        auto& idx=mesh.s.at(mat).idx;
        idx.push_back(a);idx.push_back(b);idx.push_back(c);
    }
    void bridge(int mat,unsigned a,unsigned b,unsigned c,unsigned d,bool reverse=false) {
        triangle(mat,a,c,b,reverse);triangle(mat,b,c,d,reverse);
    }
    void grid(int mat,int first,int cols,int rows,bool reverse=false){
        if(first<0||size_t(first)+(cols+1)*(rows+1)>mesh.v.size())throw std::runtime_error("bad grid");
        for(int j=0;j<rows;++j)for(int i=0;i<cols;++i) {
            int a=first+j*(cols+1)+i;
            bridge(mat,a,a+1,a+cols+1,a+cols+2,reverse);
        }
    }
    Mesh pose(const vector<std::pair<int,float>>& weights)const{
        Mesh m=mesh;
        for(auto [i,w]:weights)for(unsigned j=0;j<m.v.size();++j)m.v[j].p=m.v[j].p+motion[j].d[i]*w;
        normals(m);
        uint32_t total=0;
        auto grouped=weld(m.v,total);
        vector<V3> sums(total);
        for(size_t i=0;i<grouped.size();++i)sums[grouped[i]]=sums[grouped[i]]+m.v[i].n;
        for(size_t i=0;i<grouped.size();++i)m.v[i].n=unit(sums[grouped[i]],m.v[i].n);
        return m;
    }
    void report(const char* label)const{
        printf("%s: %u vertices",label,count());
        for(const auto& s:mesh.s)printf("  %zu",s.idx.size()/3);
        printf(" triangles by material\n");
    }
};
struct Maps {
    Image color,normal,finish;
    Maps(int size=4096):color(canvas(size,size)),normal(canvas(size,size,{128,128,255})),finish(canvas(size,size,{255,155,0})){}
    void pixel(int x,int y,V3 albedo,float rough=.65f,float dx=0,float dy=0,float metal=0) {
        float k=127.5f/sqrtf(1+dx*dx+dy*dy);
        put(color,x,y,albedo);
        put(normal,x,y,{127.5f+dx*k,127.5f+dy*k,127.5f+k});
        put(finish,x,y,{255,255*rough,255*metal});
    }
    void writeSet(const Wic& io,const string& prefix) const {
        io.savePNG(prefix+"_srgb.png",color);io.savePNG(prefix+"_n.png",normal);
        io.savePNG(prefix+"_s.png",finish);
    }
};
inline V3 rgb(const Vert& v){return {v.c[0],v.c[1],v.c[2]};}
struct Shot {
    int w=768,h=896;
    float size=3.9f, angle=0,pitch=0;
    V3 focus{0,587,0};
    bool clay=false;
    int aa=2;
};
inline Image render(const Mesh& object,const vector<const Image*>& material,const Shot& shot) {
    Lens cam;cam.orient(shot.angle,shot.pitch);
    cam.w=shot.w*shot.aa;cam.h=shot.h*shot.aa;
    cam.scale=shot.size*shot.aa;
    cam.cu=cam.w*.5f-dot(cam.right,shot.focus)*cam.scale;
    cam.cv=cam.h*.5f-dot(cam.down,shot.focus)*cam.scale;
    vector<V3> projected;
    projected.reserve(object.v.size());
    for(const auto& v:object.v)projected.push_back(cam.project(v.p));
    vector<float> depth(cam.w*cam.h,-1e5f);
    Image frame=canvas(cam.w,cam.h);
    for(int y=0;y<cam.h;++y)for(int x=0;x<cam.w;++x){
        float radius=sq((x/(float)cam.w-.5f)*1.4f)+sq(y/(float)cam.h-.4f);
        put(frame,x,y,mix({191,195,204},{111,117,133},sat(radius*.90f)));
    }
    auto light=unit(cam.eye*.75f-cam.right*.64f-cam.down*.70f);
    raster(object,projected,cam.w,cam.h,[&](int slot,const uint32_t* j,int x,int y,float z,float a,float b,float c){
        float& old=depth[y*cam.w+x];if(z<=old)return;old=z;
        const auto& u=object.v[j[0]];const auto& v=object.v[j[1]];const auto& w=object.v[j[2]];
        V3 n=unit(u.n*a+v.n*b+w.n*c);
        if(dot(n,cam.eye)<0)n=n*-1;
        float diffuse=sat(dot(light,n));
        float contour=sq(1-sat(dot(n,cam.eye)));
        V3 base{214,194,172};
        if(!shot.clay) {
            auto& im=*material.at(slot);
            float s=(u.uv[0]*a+v.uv[0]*b+w.uv[0]*c)*im.w-.5f;
            float t=(u.uv[1]*a+v.uv[1]*b+w.uv[1]*c)*im.h-.5f;
            base=product(sample(im,s,t),rgb(u)*a+rgb(v)*b+rgb(w)*c);
        }
        float incidence=sat(dot(n,unit(cam.eye+light)));
        float sheen=powf(incidence,42)*(.9f+8*float(slot==1));
        float bright=shot.clay?.46f+.59f*diffuse:.77f+.29f*diffuse;
        V3 out=base*bright+V3{13,17,24}*contour+V3{1,.9f,.82f}*sheen;
        put(frame,x,y,out);
    });
    if(shot.aa==1)return frame;
    Image out=canvas(shot.w,shot.h);
    for(int y=0;y<shot.h;y++)for(int x=0;x<shot.w;x++){
        V3 avg{};
        for(int a=0;a<shot.aa;++a)for(int b=0;b<shot.aa;++b){
            auto pix=frame.at(x*shot.aa+a,y*shot.aa+b);
            avg=avg+V3{float(pix[0]),float(pix[1]),float(pix[2])};
        }
        put(out,x,y,avg*(1.f/sq(float(shot.aa))));
    }
    return out;
}
inline Image assemble(const vector<Image>& imgs,int cols) {
    int w=imgs[0].w,h=imgs[0].h;
    Image plate=canvas(w*cols,h*((int(imgs.size())+cols-1)/cols));
    for(int i=0;i<int(imgs.size());i++) {
        if(imgs[i].w!=w||imgs[i].h!=h)throw std::runtime_error("mixed sizes");
        for(int y=0;y<h;y++)memcpy(plate.at((i%cols)*w,(i/cols)*h+y),imgs[i].d.data()+size_t(y)*w*4,w*4);
    }
    return plate;
}
} // namespace studio
