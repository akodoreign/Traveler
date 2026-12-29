// A wrestler's bare body. The shared carrier is read as an oriented surface, turned into one smooth implicit volume, sculpted
// with muscle and weight, and extracted again as a single skin. Joint weights are pulled back from the carrier.
// Bind space: +X forward, +Y up, +Z the actor's far side.
#pragma once
#include "bvh.h"
#include "studio.h"
#undef near
#undef far
#include <unordered_map>
#include <array>
#include <functional>
namespace ring {
using namespace studio;
inline float smin(float a,float b,float k){float h=std::max(k-fabsf(a-b),0.f)/k;return std::min(a,b)-h*h*k*.25f;}
inline float smax(float a,float b,float k){return -smin(-a,-b,k);}
inline float egg(V3 p,V3 c,V3 r){V3 q=p-c;V3 a{q.x/r.x,q.y/r.y,q.z/r.z},b{a.x/r.x,a.y/r.y,a.z/r.z};float k=len(a),j=len(b);return j<1e-6f?-std::min({r.x,r.y,r.z}):k*(k-1)/j;}
inline float limb(V3 p,V3 a,V3 b,float r0,float r1){V3 d=b-a;float t=sat(dot(p-a,d)/dot(d,d));return len(p-(a+d*t))-mix(r0,r1,t);}
struct Grid {
    static constexpr float h=.28f;
    static constexpr int nx=116,ny=372,nz=156;
    static constexpr float ox=-15.f,oy=-1.6f,oz=-21.70f;
    vector<float> f;
    Grid():f(size_t(nx)*ny*nz,0.f){}
    static size_t id(int i,int j,int k){return (size_t(k)*ny+j)*nx+i;}
    static V3 at(int i,int j,int k){return {ox+i*h,oy+j*h,oz+k*h};}
    float operator()(V3 p)const{
        float x=clampf((p.x-ox)/h,0,nx-1.001f),y=clampf((p.y-oy)/h,0,ny-1.001f),z=clampf((p.z-oz)/h,0,nz-1.001f);
        int i=int(x),j=int(y),k=int(z);x-=i;y-=j;z-=k;const float* q=f.data()+id(i,j,k);
        auto L=[&](size_t o){return mix(mix(q[o],q[o+1],x),mix(q[o+nx],q[o+nx+1],x),y);};
        return mix(L(0),L(size_t(nx)*ny),z);
    }
    V3 grad(V3 p,float e=.22f)const{return V3{(*this)(p+V3{e,0,0})-(*this)(p-V3{e,0,0}),(*this)(p+V3{0,e,0})-(*this)(p-V3{0,e,0}),(*this)(p+V3{0,0,e})-(*this)(p-V3{0,0,e})}*(.5f/e);}
    V3 snap(V3 p,float level=0,int n=7)const{for(int i=0;i<n;i++){V3 g=grad(p);float d=(*this)(p)-level;p=p-g*(clampf(d,-1.2f,1.2f)/std::max(.25f,dot(g,g)));}return p;}
    void blur(int passes){
        vector<float> t(f.size());
        for(int n=0;n<passes;n++)for(size_t s:{size_t(1),size_t(nx),size_t(nx)*ny}){
            parallel(nz,[&](int k){for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){size_t a=id(i,j,k);
                bool edge=s==1?(i==0||i==nx-1):s==size_t(nx)?(j==0||j==ny-1):(k==0||k==nz-1);t[a]=edge?f[a]:.25f*f[a-s]+.5f*f[a]+.25f*f[a+s];}},16);
            f.swap(t);
        }
    }
};
struct Carrier {
    struct Dot{V3 p,n;int group;std::array<std::pair<int,float>,4> w;};
    Mesh mesh;vector<Dot> dots;Grid base;vector<uint8_t> hand,wrap;
    std::unordered_map<uint64_t,vector<int>> bins;
    static constexpr float R=1.1f;
    static uint64_t bin(int x,int y,int z){return (uint64_t(x+512)<<40)|(uint64_t(y+512)<<20)|uint64_t(z+512);}
    template<class F> void around(V3 p,F fn)const{int x=int(floorf(p.x/R)),y=int(floorf(p.y/R)),z=int(floorf(p.z/R));
        for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){auto it=bins.find(bin(x+a,y+b,z+c));if(it!=bins.end())for(int i:it->second)fn(dots[i]);}}
    explicit Carrier(const string& file):mesh(load(file)){
        if(mesh.s.size()!=5)throw std::runtime_error("unexpected carrier");
        // The modelled shorts hang on skirt joints that wrestling clips do not have. Give those shares to hips and thighs.
        auto at=[&](const string& n){auto i=std::find(mesh.bones.begin(),mesh.bones.end(),n);if(i==mesh.bones.end())throw std::runtime_error("no joint "+n);return int(i-mesh.bones.begin());};
        const int pelvis=at("pelvis"),tn=at("thighN"),tf=at("thighF");
        for(auto& v:mesh.v){std::map<int,float> w;for(auto [b,x]:v.w)if(x>0){if(!mesh.bones[b].starts_with("skirt")){w[b]+=x;continue;}float hip=ease(49.5f,59.f,v.p.y),far_=ease(-1.6f,1.6f,v.p.z);w[pelvis]+=x*hip;w[tf]+=x*(1-hip)*far_;w[tn]+=x*(1-hip)*(1-far_);}
            float t=0;for(auto& o:v.w){o={0,0};auto best=std::max_element(w.begin(),w.end(),[](auto& a,auto& b){return a.second<b.second;});if(best==w.end()||best->second<=0)continue;o=*best;t+=o.second;best->second=0;}for(auto& o:v.w)o.second/=t;}
        Bvh solid(mesh);vector<Dot> all;
        for(int g=0;g<5;g++)for(size_t i=0;i<mesh.s[g].idx.size();i+=3){
            auto&a=mesh.v[mesh.s[g].idx[i]];auto&b=mesh.v[mesh.s[g].idx[i+1]];auto&c=mesh.v[mesh.s[g].idx[i+2]];
            V3 fn=cross(b.p-a.p,c.p-a.p);float area=.5f*len(fn);fn=unit(fn);if(dot(fn,a.n+b.n+c.n)<0)fn=fn*-1;
            int n=std::max(1,int(area*26));
            for(int k=0;k<n;k++){
                float u=noise(int(i)+k*7919,g*31+1),v=noise(int(i)+k*7919,g*31+2);if(u+v>1){u=1-u;v=1-v;}float w=1-u-v;
                Dot d{a.p*w+b.p*u+c.p*v,unit(unit(a.n*w+b.n*u+c.n*v)*.6f+fn*.4f),g,{}};
                d.w=w>u&&w>v?a.w:u>v?b.w:c.w;all.push_back(d);
            }
        }
        // Keep only skin the outside can see. Tucked sleeves of the carrier under the shoulder and trunks go away here.
        vector<uint8_t> keep(all.size());
        parallel(256,[&](int s){for(size_t i=s;i<all.size();i+=256){auto& d=all[i];int open=0;V3 o=d.p+d.n*.12f;
            for(int k=0;k<26&&open<2;k++){float y=1-2*(k+.5f)/26,r=sqrtf(1-y*y),a=k*2.399963f;V3 q{r*cosf(a),y,r*sinf(a)};if(dot(q,d.n)<.12f)continue;if(solid.hit(o,q,60.f)>=60.f)open++;}
            keep[i]=open>1;}},16);
        for(size_t i=0;i<all.size();i++)if(keep[i])dots.push_back(all[i]);
        for(int k=0;k<900;k++){float r=3.7f*sqrtf(noise(k,71)),a=tau*noise(k,72);Dot d{{-.2f+r*cosf(a),99.3f,r*sinf(a)},{0,1,0},2,{}};d.w=mesh.v[mesh.s[2].idx[0]].w;dots.push_back(d);}
        for(int i=0;i<int(dots.size());i++){V3 p=dots[i].p;bins[bin(int(floorf(p.x/R)),int(floorf(p.y/R)),int(floorf(p.z/R)))].push_back(i);}
        printf("carrier %zu surface samples of %zu\n",dots.size(),all.size());
        volume();
    }
    void volume(){
        size_t N=base.f.size();vector<uint8_t> known(N);hand.assign(N,0);wrap.assign(N,0);
        parallel(Grid::nz,[&](int k){for(int j=0;j<Grid::ny;j++)for(int i=0;i<Grid::nx;i++){
            V3 p=Grid::at(i,j,k);float s=0,f=0,best=9,hs=0,ws=0;
            around(p,[&](const Dot& d){V3 q=p-d.p;float r=dot(q,q);if(r>1.21f)return;best=std::min(best,r);float w=expf(-r/.20f);s+=w;f+=w*dot(q,d.n);if(d.group==1)hs+=w;if(d.group==3)ws+=w;});
            size_t a=Grid::id(i,j,k);if(best<.95f&&s>1e-9f){known[a]=1;base.f[a]=f/s;hand[a]=hs>.5f*s;wrap[a]=ws>.5f*s;}
        }},16);
        vector<uint8_t> in(N);vector<size_t> q{Grid::id(int((0-Grid::ox)/Grid::h),int((82-Grid::oy)/Grid::h),int((0-Grid::oz)/Grid::h))};in[q[0]]=1;const long long st[6]={1,-1,Grid::nx,-Grid::nx,(long long)Grid::nx*Grid::ny,-(long long)Grid::nx*Grid::ny};
        for(size_t n=0;n<q.size();n++){size_t a=q[n];int i=int(a%Grid::nx),j=int(a/Grid::nx%Grid::ny),k=int(a/Grid::nx/Grid::ny);
            bool ok[6]={i<Grid::nx-1,i>0,j<Grid::ny-1,j>0,k<Grid::nz-1,k>0};
            for(int d=0;d<6;d++)if(ok[d]){size_t b=a+st[d];if(!in[b]&&j<359&&(!known[b]||base.f[b]<-.45f)){in[b]=1;q.push_back(b);}}}
        size_t inside=0;for(size_t a=0;a<N;a++)if(!known[a]){base.f[a]=in[a]?-1e3f:1e3f;inside+=in[a];}
        // spread distance away from the band in both directions
        for(int pass=0;pass<2;pass++){
            auto relax=[&](size_t a,size_t b){if(known[a])return;float s=base.f[a]<0?-1.f:1.f,v=base.f[b]*s;if(v<-.3f)return;v=v+Grid::h;if(v<fabsf(base.f[a]))base.f[a]=s*v;};
            for(int k=1;k<Grid::nz-1;k++)for(int j=1;j<Grid::ny-1;j++)for(int i=1;i<Grid::nx-1;i++){size_t a=Grid::id(i,j,k);relax(a,a-1);relax(a,a-Grid::nx);relax(a,a-size_t(Grid::nx)*Grid::ny);}
            for(int k=Grid::nz-2;k>0;k--)for(int j=Grid::ny-2;j>0;j--)for(int i=Grid::nx-2;i>0;i--){size_t a=Grid::id(i,j,k);relax(a,a+1);relax(a,a+Grid::nx);relax(a,a+size_t(Grid::nx)*Grid::ny);}
        }
        for(auto& v:base.f)v=clampf(v,-9,9);
        base.blur(2);
        printf("volume: %zu interior nodes\n",inside);
    }
    // Weights of the carrier skin beneath a sculpted point. Below the shoulder an arm only learns from the arm and the trunk only from
    // the trunk, however close a heavy build brings them.
    using W=std::array<std::pair<int,float>,4>;
    static float armSplit(float y){return curve(y,{{47,10.5f},{62,10.2f},{68,9.1f},{74,8.3f},{80,8.3f},{84,8.7f},{88,9.0f},{94,10.0f}});}
    // Filled in by the sculptor: positive where the arm's own volume is the nearer one.
    std::shared_ptr<Grid> parting,torso;
    // Sculpting and painting happen with the arms held away from the sides, so a heavy flank can be as full as it is in life.
    // open() and close() travel between that stance and the rig's own rest position.
    static float spread(float y){return 3.6f*ease(91.5f,80,y);}
    float armness(V3 p)const{if(p.y<=47)return 0;if(p.y>=92||!parting)return isArm(p);float b=.02f+1.3f*ease(83,89,p.y);return ease(-b,b,(*parting)(p));}
    V3 close(V3 p,float k)const{p.z-=sign(p.z)*spread(p.y)*k;return p;}
    static V3 open(V3 p){p.z+=(p.z<0?-1:1)*spread(p.y);return p;}
    static V3 tilt(V3 n,V3 p,float k){float s=(spread(p.y+.2f)-spread(p.y-.2f))/.4f;n.y+=n.z*(p.z<0?-1:1)*s*k;return unit(n);}
    bool isArm(V3 p)const{return p.y>47&&(parting&&p.y<92?(*parting)(p)>0:fabsf(p.z)>armSplit(p.y));}
    W weights(V3 p,bool cloth=false)const{
        float sum[80]{};float open=ease(86.5f,92.f,p.y);bool arm=!cloth&&isArm(p);if(cloth)open=0;else p=close(p,armness(p));
        auto gather=[&](int only,float share){if(share<=0)return;V3 q=p;
            if(only<2){auto field=[&](V3 r){float w=curve(r.y,{{47,10.4f},{62,10.f},{68,9.1f},{74,8.2f},{80,8.3f},{86,8.7f},{92,9.f}}),d=fabsf(r.z)-w;return std::max(base(r),only?-d:d);};
                for(int i=0;i<16;i++){V3 g{field(q+V3{.25f,0,0})-field(q-V3{.25f,0,0}),field(q+V3{0,.25f,0})-field(q-V3{0,.25f,0}),field(q+V3{0,0,.25f})-field(q-V3{0,0,.25f})};g=g*2.f;q=q-g*(clampf(field(q),-1.2f,1.2f)/std::max(.25f,dot(g,g)));}}
            else q=base.snap(p,0,14);
            float got[80]{},t=0;for(float reach=.42f;reach<9&&t<1e-4f;reach*=3)around(q,[&](const Dot& d){if(only<2&&(d.group==1)!=(only==1))return;V3 r=q-d.p;float w=expf(-dot(r,r)/reach);for(auto [b,x]:d.w)if(x>0){got[b]+=w*x;t+=w*x;}});
            if(t<=0){float best=1e9f;const Dot* n=nullptr;for(auto& d:dots){if(only<2&&(d.group==1)!=(only==1))continue;V3 r=q-d.p;float k=dot(r,r);if(k<best){best=k;n=&d;}}for(auto [b,x]:n->w){got[b]+=x;t+=x;}}
            for(int i=0;i<80;i++)sum[i]+=share*got[i]/t;};
        gather(arm,1-open);gather(2,open);
        W out{};float s=0;for(int k=0;k<4;k++){int b=int(std::max_element(sum,sum+80)-sum);out[k]={b,sum[b]};s+=sum[b];sum[b]=0;}for(auto& w:out)w.second/=s;return out;
    }
};
// Surface nets over a sculpted grid, limited by a keep() test on cell centres.
struct Skin{vector<V3> p,n;vector<uint32_t> tri;};
template<class Keep> Skin extract(const Grid& g,Keep keep,int st=1){
    const int X=(Grid::nx-1)/st+1,Y=(Grid::ny-1)/st+1,Z=(Grid::nz-1)/st+1;auto at=[&](int i,int j,int k){return (size_t(k)*Y+j)*X+i;};auto val=[&](int i,int j,int k){return g.f[Grid::id(i*st,j*st,k*st)];};
    Skin s;vector<int> cell(size_t(X)*Y*Z,-1);
    for(int k=0;k<Z-1;k++)for(int j=0;j<Y-1;j++)for(int i=0;i<X-1;i++){
        float v[8];int m=0;for(int c=0;c<8;c++){v[c]=val(i+(c&1),j+(c>>1&1),k+(c>>2));if(v[c]<0)m|=1<<c;}
        if(m==0||m==255)continue;V3 sum{};int n=0;
        for(int a=0;a<8;a++)for(int ax=0;ax<3;ax++){int b=a|1<<ax;if(b==a||(m>>a&1)==(m>>b&1))continue;float t=v[a]/(v[a]-v[b]);
            V3 q{float(a&1),float(a>>1&1),float(a>>2)};(ax==0?q.x:ax==1?q.y:q.z)+=t;sum=sum+q;n++;}
        sum=sum*(1.f/n);V3 p=Grid::at(i*st,j*st,k*st)+sum*(Grid::h*st);cell[at(i,j,k)]=int(s.p.size());s.p.push_back(p);
    }
    auto quad=[&](int a,int b,int c,int d,bool flip){if(a<0||b<0||c<0||d<0)return;V3 m=(s.p[a]+s.p[b]+s.p[c]+s.p[d])*.25f;if(!keep(m))return;
        if(flip)std::swap(b,d);bool alt=len(s.p[a]-s.p[c])>len(s.p[b]-s.p[d]);
        if(alt)for(int x:{b,c,d,b,d,a})s.tri.push_back(x);else for(int x:{a,b,c,a,c,d})s.tri.push_back(x);};
    for(int k=1;k<Z-1;k++)for(int j=1;j<Y-1;j++)for(int i=1;i<X-1;i++){
        bool in=val(i,j,k)<0;auto c=[&](int x,int y,int z){return cell[at(i-x,j-y,k-z)];};
        if(in!=(val(i+1,j,k)<0))quad(c(0,1,1),c(0,0,1),c(0,0,0),c(0,1,0),!in);
        if(in!=(val(i,j+1,k)<0))quad(c(1,0,1),c(1,0,0),c(0,0,0),c(0,0,1),!in);
        if(in!=(val(i,j,k+1)<0))quad(c(1,1,0),c(0,1,0),c(0,0,0),c(1,0,0),!in);
    }
    parallel(64,[&](int t){for(size_t i=t;i<s.p.size();i+=64)s.p[i]=g.snap(s.p[i],0,3);},16);
    // even out the lattice along the surface
    for(int it=0;it<3;it++){vector<V3> a(s.p.size());vector<float> c(s.p.size());
        for(size_t i=0;i<s.tri.size();i+=3)for(int k=0;k<3;k++){int x=s.tri[i+k],y=s.tri[i+(k+1)%3];a[x]=a[x]+s.p[y];c[x]++;a[y]=a[y]+s.p[x];c[y]++;}
        parallel(64,[&](int t){for(size_t i=t;i<s.p.size();i+=64)if(c[i]>=8)s.p[i]=g.snap(mix(s.p[i],a[i]*(1.f/c[i]),.5f),0,2);},16);}
    s.n.resize(s.p.size());parallel(64,[&](int t){for(size_t i=t;i<s.p.size();i+=64)s.n[i]=unit(g.grad(s.p[i],.2f));},16);
    for(size_t i=0;i<s.tri.size();i+=3){V3 a=s.p[s.tri[i]],f=cross(s.p[s.tri[i+1]]-a,s.p[s.tri[i+2]]-a);if(dot(f,s.n[s.tri[i]])<0)std::swap(s.tri[i+1],s.tri[i+2]);}
    return s;
}
} // namespace ring
