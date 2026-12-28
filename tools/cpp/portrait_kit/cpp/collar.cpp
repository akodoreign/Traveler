// Everyday cut of a wrestler's head. In the ring his neck skin lies over the bare shoulders; in clothes the same skin has to go
// down INSIDE the collar, or it swallows the cloth at the nape. Only the skin's positions and shading
// normals change, so maps, weights and expressions stay valid.
//   collar.exe <ring head.mdl> <everyday head.mdl>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <map>
#include <stdexcept>
#include <tuple>
#include <vector>
typedef std::vector<unsigned char> Bytes;
static uint32_t be(const unsigned char* p){return uint32_t(p[0])<<24|uint32_t(p[1])<<16|uint32_t(p[2])<<8|p[3];}
static float getf(const unsigned char* p){uint32_t u=be(p);float f;memcpy(&f,&u,4);return f;}
static void putf(unsigned char* p,float f){uint32_t u;memcpy(&u,&f,4);p[0]=u>>24;p[1]=u>>16;p[2]=u>>8;p[3]=u;}
static float ease(float a,float b,float x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
struct V{float x,y,z;};
static V sub(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static V unit(V a){float l=std::sqrt(a.x*a.x+a.y*a.y+a.z*a.z);return l>1e-12f?V{a.x/l,a.y/l,a.z/l}:V{0,0,0};}
// Radius of the shared collars round the neck's axis, by height and by direction from straight back (every 15 degrees). The smallest
// of the wrestlers' own outfits, measured with room.py.
static float collar(float y,float turn){
    static const float R[3][7]={{3.9f,3.85f,3.85f,4.2f,4.5f,4.9f,5.7f},{3.5f,3.4f,3.5f,3.7f,4.0f,4.3f,4.8f},{3.1f,3.0f,2.9f,2.9f,3.0f,3.2f,3.6f}};
    float a=turn/15;a=a<0?0:a>6?6:a;int i=a>=6?5:int(a);a-=i;float h=(y-98.75f)/.75f;h=h<0?0:h>2?2:h;int j=h>=2?1:int(h);h-=j;
    float p=R[j][i]+(R[j][i+1]-R[j][i])*a,q=R[j+1][i]+(R[j+1][i+1]-R[j+1][i])*a;return p+(q-p)*h;}
// The neck inside it: a plain column as wide as the narrowest part of the collar lets it be, smooth all the way round. It never widens again
// further down, where the collar does: that made a pinched nape and crumpled skin at the sides.
static float column(float turn){float s=0,w=0;for(int k=-12;k<=12;k++){float t=std::fabs(turn+k*2.5f),g=std::exp(-k*k/40.f);s+=g*(collar(100.25f,t>90?180-t:t)-.25f);w+=g;}return s/w;}
struct Stream{size_t at=0;int kind=0,elems=0,n=0;};
int main(int c,char** a){try{
    if(c!=3&&c!=4)throw std::runtime_error("collar <in> <out> [calm]");   // calm: light meshes; where a triangle would turn over, its corners move like their neighbours
    std::ifstream f(a[1],std::ios::binary);Bytes d((std::istreambuf_iterator<char>(f)),{});
    if(d.size()<64||memcmp(d.data(),"SMDL",4))throw std::runtime_error("not a model");
    const size_t width[9]={0,4,2,2,2,1,1,4,4};Stream s[256];size_t o=14;int streams=d[9];
    for(int i=0;i<streams;i++){if(o+14>d.size())throw std::runtime_error("short header");
        int attr=d[o],kind=d[o+1],elems=d[o+3];int n=int(be(&d[o+10]));o+=14;
        if(kind<1||kind>8||n<0||o+width[kind]*n*elems>d.size())throw std::runtime_error("bad stream");
        s[attr]={o,kind,elems,n};o+=width[kind]*n*elems;}
    const Stream P=s[0],N=s[1];if(P.kind!=1||P.elems<3||N.kind!=4||N.elems<3||N.n!=P.n)throw std::runtime_error("unexpected layout");
    // Skin only: the first surface. Hair that lies on the nape must not be pulled in.
    o+=4;if(o+13>d.size()||!d[o])throw std::runtime_error("no surfaces");o+=1;
    int kind=d[o+3];size_t length=be(&d[o+8]),base=o+12;if((kind!=3&&kind!=7)||base+length*width[kind]>d.size())throw std::runtime_error("bad index");
    std::vector<char> skin(P.n);for(size_t i=0;i<length;i++){size_t v=kind==7?be(&d[base+4*i]):size_t(d[base+2*i])<<8|d[base+2*i+1];if(v>=size_t(P.n))throw std::runtime_error("bad vertex");skin[v]=1;}
    auto index=[&](size_t i){return kind==7?size_t(be(&d[base+4*i])):size_t(d[base+2*i])<<8|d[base+2*i+1];};
    auto place=[&](size_t v){const auto* p=&d[P.at+size_t(4)*P.elems*v];return V{getf(p),getf(p+4),getf(p+8)};};
    // Shape normals, shared by points that lie on the same spot (texture seams).
    std::vector<int> spot(P.n);{std::map<std::tuple<float,float,float>,int> at;for(int i=0;i<P.n;i++)if(skin[i]){V q=place(i);spot[i]=at.emplace(std::make_tuple(q.x,q.y,q.z),int(at.size())).first->second;}}
    auto shape=[&]{std::vector<V> n(P.n,V{0,0,0});for(size_t t=0;t+2<length;t+=3){size_t v[3]={index(t),index(t+1),index(t+2)};V c=cross(sub(place(v[1]),place(v[0])),sub(place(v[2]),place(v[0])));
        for(size_t k:v){V& w=n[spot[k]];w.x+=c.x;w.y+=c.y;w.z+=c.z;}}for(V& w:n)w=unit(w);return n;};
    const auto before=shape();int moved=0;float most=0;std::vector<V> home;if(c==4)for(int i=0;i<P.n;i++)home.push_back(place(i));
    const float TOP=103.6f;                                                      // where the narrowing begins, under the hairline
    // a very wide shoulder comes in less at the sides, where collars are widest: tried only when the ordinary way turns skin over
    int least=1<<30;for(float wide:{0.f,.1f,.2f,.3f,.4f}){if(wide>0){if(c!=4||least==0)break;moved=0;most=0;for(int i=0;i<P.n;i++)if(skin[i]){auto* p=&d[P.at+size_t(4)*P.elems*i];putf(p,home[i].x);putf(p+4,home[i].y);putf(p+8,home[i].z);}}
    for(int i=0;i<P.n;i++){if(!skin[i])continue;V q=place(i);
        float back=ease(2.6f,-.6f,q.x);if(back<=0||q.y>TOP)continue;          // the throat stays: an open robe shows it
        float x=-1-q.x,z=-q.z,l=std::sqrt(x*x+z*z);if(l<1e-4f)continue;
        float turn=std::atan2(fabsf(q.z),x)*57.29578f,deep=(l-column(turn>90?90:turn))*ease(TOP,100.1f,q.y)*back;/* a little less at the very sides, deep inside the clothes, or the skin there turns over */deep*=1-(.42f+.5f*wide)*ease(98.9f+3*wide,97.3f+3*wide,q.y)*ease(50,85,turn);deep*=1-(getenv("TRAVELER_NARROW_COLLAR")?.16f:0.f)*ease(98.15f,99.55f,q.y)*ease(102.25f,100.1f,q.y)*ease(47,74,turn);if(deep<=0)continue;
        float step=deep<l-1?deep:l-1;if(step<0)step=0;
        auto* p=&d[P.at+size_t(4)*P.elems*i];putf(p,q.x+x/l*step);putf(p+8,q.z+z/l*step);moved++;if(deep>most)most=deep;}
    if(c==4){std::vector<V> D(P.n,V{0,0,0});std::vector<std::vector<int>> near(P.n);for(int i=0;i<P.n;i++)if(skin[i])D[spot[i]]=sub(place(i),home[i]);
        for(size_t t=0;t+2<length;t+=3)for(int k=0;k<3;k++){int p=spot[index(t+k)],q=spot[index(t+(k+1)%3)];near[p].push_back(q);near[q].push_back(p);}
        auto best=D;least=1<<30;for(int turn=0;turn<160;turn++){std::vector<char> bad(P.n,0);int count=0;auto go=[&](size_t v){V d=D[spot[v]];return V{home[v].x+d.x,home[v].y+d.y,home[v].z+d.z};};
            for(size_t t=0;t+2<length;t+=3){size_t v[3]={index(t),index(t+1),index(t+2)};V a=cross(sub(home[v[1]],home[v[0]]),sub(home[v[2]],home[v[0]])),b=cross(sub(go(v[1]),go(v[0])),sub(go(v[2]),go(v[0])));if(a.x*b.x+a.y*b.y+a.z*b.z<0){count++;for(size_t k:v)bad[spot[k]]=1;}}
            if(count<least){least=count;best=D;}if(least==0)break;auto E=D;for(int i=0;i<P.n;i++)if(bad[i]&&!near[i].empty()){V s{0,0,0};for(int q:near[i]){s.x+=D[q].x;s.y+=D[q].y;s.z+=D[q].z;}float w=1.f/near[i].size();E[i]={s.x*w,s.y*w,s.z*w};}D=E;}
        D=best;for(int i=0;i<P.n;i++)if(skin[i]){V m=D[spot[i]];auto* p=&d[P.at+size_t(4)*P.elems*i];putf(p,home[i].x+m.x);putf(p+4,home[i].y+m.y);putf(p+8,home[i].z+m.z);}}
    }
    if(c==4 && least!=0)throw std::runtime_error("collar inversion"); if(c==4)printf("turned over %d, ",least);
    const auto after=shape();
    for(int i=0;i<P.n;i++){if(!skin[i])continue;V a=before[spot[i]],b=after[spot[i]],t=sub(b,a);if(t.x*t.x+t.y*t.y+t.z*t.z<1e-8f)continue;
        auto* p=&d[N.at+size_t(2)*N.elems*i];float e[3];for(int k=0;k<3;k++)e[k]=int16_t(p[2*k]<<8|p[2*k+1])/32767.f;V n=unit({e[0]+t.x,e[1]+t.y,e[2]+t.z});float w[3]={n.x,n.y,n.z};
        for(int k=0;k<3;k++){int h=int(std::lround(w[k]*32767));p[2*k]=(h>>8)&255;p[2*k+1]=h&255;}}
    std::ofstream g(a[2],std::ios::binary);g.write((char*)d.data(),d.size());if(!g)throw std::runtime_error("cannot write");
    printf("%s: %d of %d vertices tucked inside the collar, at most %.1f\n",a[2],moved,P.n,most);return 0;
}catch(std::exception& e){fprintf(stderr,"%s\n",e.what());return 1;}}



