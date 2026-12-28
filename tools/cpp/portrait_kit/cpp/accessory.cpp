// Lifts a Traveler's own accessories (headband, bow, hair ties, glasses) out of their former head, refits them to the new one and adds them to it as a fourth part.
//   accessory.exe <former.mdl> <new.mdl> <out.mdl> <name> [tie.txt]        tie.txt: centre, direction and radius of the bound hair, written by travelers.exe
// Shape, shading and texture places stay. A band keeps its folds and its distance from the hair and follows the new outline; ties and glasses move as one stiff piece.
#include "villager.h"
using namespace ring;
struct Piece{vector<uint32_t> idx;vector<unsigned> v;V3 lo{99,999,99},hi{-99,-999,-99};size_t n()const{return idx.size()/3;}};
static vector<Piece> pieces(const Mesh& m,int part){vector<unsigned> up(m.v.size());for(unsigned i=0;i<up.size();i++)up[i]=i;auto root=[&](unsigned i){while(up[i]!=i)i=up[i]=up[up[i]];return i;};auto& x=m.s.at(part).idx;
    for(size_t t=0;t<x.size();t+=3)for(int e=1;e<3;e++)up[root(x[t+e])]=root(x[t]);std::map<unsigned,Piece> g;for(size_t t=0;t<x.size();t+=3){auto& p=g[root(x[t])];for(int e=0;e<3;e++)p.idx.push_back(x[t+e]);}
    vector<Piece> out;for(auto& [k,p]:g){p.v=p.idx;std::sort(p.v.begin(),p.v.end());p.v.erase(std::unique(p.v.begin(),p.v.end()),p.v.end());for(unsigned i:p.v){V3 q=m.v[i].p;p.lo={std::min(p.lo.x,q.x),std::min(p.lo.y,q.y),std::min(p.lo.z,q.z)};p.hi={std::max(p.hi.x,q.x),std::max(p.hi.y,q.y),std::max(p.hi.z,q.z)};}out.push_back(p);}return out;}
static V3 eyeOf(const Mesh& m){V3 lo{99,999,99},hi{-99,-99,-99};for(unsigned i:m.s.at(2).idx){V3 p=m.v[i].p;if(p.z<.8f||p.z>3.6f||p.y<105.8f||p.y>111||p.x<4)continue;lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};}return (lo+hi)*.5f;}
// The outline a band lies on: outermost hair or skin within reach of the skull, gaps between locks closed.
struct Outline{static const int N=96,R=44;float r[R][N];static constexpr float y0=103.5f,dy=.3f,X=-.4f;
    Outline(const Mesh& all){Mesh bare=all;bare.s.resize(1);Bvh skin(bare),solid(all);static float o[R][N];for(int j=0;j<R;j++)for(int i=0;i<N;i++){float a=tau*i/N,y=y0+dy*j;V3 d{cosf(a),0,sinf(a)},c{X,y,0};float s=24-skin.hit(c+d*24.f,d*-1.f,24.f),far=s+1.25f,h=solid.hit(c+d*far,d*-1.f,far);r[j][i]=h<far?far-h:s;}
        for(int pass=0;pass<2;pass++){memcpy(o,r,sizeof r);for(int j=0;j<R;j++)for(int i=0;i<N;i++){float m=0;for(int k=-2;k<=2;k++)m=std::max(m,o[j][(i+k+N)%N]-.03f*k*k);r[j][i]=mix(o[j][i],m,.7f);}}
        static float peak[R][N];memcpy(peak,r,sizeof r);for(int pass=0;pass<10;pass++){memcpy(o,r,sizeof r);for(int j=0;j<R;j++)for(int i=0;i<N;i++)r[j][i]=(o[j][i]*2+o[j][(i+1)%N]+o[j][(i+N-1)%N]+o[std::min(j+1,R-1)][i]+o[std::max(j-1,0)][i])/6;}
        for(int j=0;j<R;j++)for(int i=0;i<N;i++)r[j][i]=std::max(r[j][i],peak[j][i]);for(int pass=0;pass<2;pass++){memcpy(o,r,sizeof r);for(int j=0;j<R;j++)for(int i=0;i<N;i++)r[j][i]=std::max(o[j][i],(o[j][(i+1)%N]+o[j][(i+N-1)%N])*.5f);}}      // no lock may stand through the cloth
    float at(V3 p)const{float a=atan2f(p.z,p.x-X)/tau*N;if(a<0)a+=N;float f=clampf((p.y-y0)/dy,0,R-1.001f);int i=int(a),j=int(f);float u=a-i,v=f-j;return mix(mix(r[j][i%N],r[j][(i+1)%N],u),mix(r[j+1][i%N],r[j+1][(i+1)%N],u),v);}};
int main(int c,char** a)try{
    if(c<5)throw std::runtime_error("accessory <former.mdl> <new.mdl> <out.mdl> <name> [tie.txt]");const string who=a[4];Mesh old=load(a[1]),m=load(a[2]);if(m.s.size()!=3)throw std::runtime_error("the head already has more than three parts");
    int head=-1;for(int i=0;i<int(m.bones.size());i++)if(m.bones[i]=="head")head=i;if(head<0)throw std::runtime_error("no head joint");
    const int part=who=="gendo"?2:1;vector<Piece> band,bow,ring,glass;for(auto& p:pieces(old,part)){const size_t n=p.n();
        if(who=="natsuko"){if(n==13440)band.push_back(p);if(n==1152&&p.lo.y>112)ring.push_back(p);}if(who=="rensei"&&n==880&&p.lo.y>112)ring.push_back(p);if(who=="tamotsu"&&n==6144&&p.lo.y>115)ring.push_back(p);
        if(who=="shizue"){if(n==13440)band.push_back(p);if((n==2304||n==1672||n==1024)&&p.lo.z>5)bow.push_back(p);}if(who=="gendo"&&n!=2392&&n!=1680)glass.push_back(p);}
    printf("%s: band %zu, bow %zu, tie %zu, glasses %zu pieces\n",who.c_str(),band.size(),bow.size(),ring.size(),glass.size());const size_t want=who=="natsuko"?5:who=="rensei"?4:who=="tamotsu"?1:who=="shizue"?5:who=="gendo"?19:0;if(band.size()+bow.size()+ring.size()+glass.size()!=want)throw std::runtime_error("not the pieces expected");if(getenv("NOBAND")){band.clear();bow.clear();}      // under a headband of the wardrobe the own one comes off
    vector<V3> now(old.v.size());for(size_t i=0;i<now.size();i++)now[i]=old.v[i].p;const V3 e0=eyeOf(old),e1=eyeOf(m);printf("eye %.2f %.2f %.2f -> %.2f %.2f %.2f\n",e0.x,e0.y,e0.z,e1.x,e1.y,e1.z);
    if(!band.empty()){Mesh rest=old;std::set<unsigned> mine;for(auto* l:{&band,&bow})for(auto& p:*l)mine.insert(p.v.begin(),p.v.end());auto& x=rest.s[part].idx;vector<uint32_t> keep;for(size_t t=0;t<x.size();t+=3)if(!mine.count(x[t]))for(int e=0;e<3;e++)keep.push_back(x[t+e]);x=keep;
        Outline A(rest),B(m);const float up=e1.y-e0.y;float lo=9,hi=-9;for(auto& p:band)for(unsigned i:p.v){V3 q=old.v[i].p,d{q.x-Outline::X,0,q.z};float r=len(d);d=d*(1/r);float off=std::max(.05f,std::min(r-A.at(q),1.1f));V3 k{q.x,q.y+up,q.z};float t=B.at(k)+off;lo=std::min(lo,t-r);hi=std::max(hi,t-r);now[i]=V3{Outline::X,k.y,0}+d*t;}
        printf("band up %.2f, in or out %.2f to %.2f\n",up,lo,hi);
        for(auto& p:bow){V3 s{0,0,0};float w=0;for(auto& b:band)for(unsigned j:b.v)for(unsigned i:bow[0].v){V3 e=old.v[i].p-old.v[j].p;float g=dot(e,e);if(g<.25f){s=s+(now[j]-old.v[j].p);w++;}}if(w<1)throw std::runtime_error("the bow is not on the band");s=s*(1/w);for(unsigned i:p.v)now[i]=old.v[i].p+s;}}
    if(!ring.empty()){if(c<6)throw std::runtime_error("no tie.txt");V3 at,up;float R=0;{std::ifstream f(a[5]);if(!(f>>at.x>>at.y>>at.z>>up.x>>up.y>>up.z>>R))throw std::runtime_error("bad tie.txt");}up=unit(up);
        V3 mid{0,0,0};float n=0;for(auto& p:ring)for(unsigned i:p.v){mid=mid+old.v[i].p;n++;}mid=mid*(1/n);
        // its axis: the direction in which one turn of the tie is thinnest
        V3 axis{0,1,0};float thin=1e9f;for(int i=0;i<4000;i++){float y=1-.7f*i/4000,s=sqrtf(1-y*y),b=i*2.399963f;V3 d{cosf(b)*s,y,sinf(b)*s};float q=0;for(auto& p:ring){V3 g{0,0,0};for(unsigned j:p.v)g=g+old.v[j].p*(1.f/p.v.size());for(size_t j=0;j<p.v.size();j+=5)q+=sq(dot(old.v[p.v[j]].p-g,d));}if(q<thin){thin=q;axis=d;}}
        float r0=1e9f;{vector<float> r;for(auto& p:ring)for(unsigned i:p.v){V3 e=old.v[i].p-mid;r.push_back(len(e-axis*dot(e,axis)));}std::sort(r.begin(),r.end());r0=r[r.size()/20];}
        // how thick the bound hair really is there
        vector<float> t;for(unsigned i:m.s[1].idx){V3 e=m.v[i].p-at;float h=dot(e,up),r=len(e-up*h);if(fabsf(h)<.45f&&r<R*1.6f)t.push_back(r);}if(t.size()<50)throw std::runtime_error("no hair in the tie");std::sort(t.begin(),t.end());const float g=std::clamp((t[size_t(.93f*(t.size()-1))]+.02f)/r0,.5f,1.9f);
        V3 ax=cross(axis,up);float s=len(ax),co=dot(axis,up);if(s>1e-5f)ax=ax*(1/s);auto turn=[&](V3 v){return s<1e-5f?v:v*co+cross(ax,v)*s+ax*(dot(ax,v)*(1-co));};
        for(auto& p:ring)for(unsigned i:p.v){now[i]=at+turn(old.v[i].p-mid)*g;old.v[i].n=turn(old.v[i].n);}printf("tie radius %.2f x %.2f\n",r0,g);}
    if(!glass.empty()){Mesh bare=m;bare.s.resize(1);Bvh skin(bare),solid(m);V3 rim{0,0,0};float n=0;for(auto& p:glass)if(p.n()==1408&&p.lo.z>0){rim=(p.lo+p.hi)*.5f;n++;}if(n!=1)throw std::runtime_error("no rim");
        const float gz=(e1.z-e0.z)*.6f,up=e1.y-e0.y;float push=-9;for(auto& p:glass)for(unsigned i:p.v){V3 q=old.v[i].p;if(q.x<5.7f)continue;q.y+=up;q.z+=q.z<0?-gz:gz;float h=skin.hit({q.x+8,q.y,q.z},{-1,0,0},20);if(h<20)push=std::max(push,(q.x+8-h)+.10f-q.x);}
        float ear=0,earTop=-99,earX=0;for(unsigned i:bare.s[0].idx){V3 p=bare.v[i].p;if(p.y>104&&p.y<111&&p.x<1.5f&&fabsf(p.z)>ear)ear=fabsf(p.z);}for(unsigned i:bare.s[0].idx){V3 p=bare.v[i].p;if(p.y>104&&p.y<111&&fabsf(p.z)>ear-1.1f&&p.y>earTop){earTop=p.y;earX=p.x;}}
        // the arms run from the rim to just over the ear, close along the temple
        const float x0=5.75f,x1=-1.9f,X0=x0+push,X1=earX-1.0f,Y1=earTop+.10f;auto side=[&](float x,float y){float h=skin.hit({x,y,20},{0,0,-1},20);return h<20?20-h:0.f;};
        vector<float> z(41);for(int i=0;i<=40;i++){float t=i/40.f,x=mix(X0,X1,t),y=mix(107.1f+up,Y1,t);z[i]=std::max(side(x,y)+.10f,mix(3.75f+gz,4.1f,t));}for(int p=0;p<60;p++)for(int i=1;i<40;i++)z[i]=std::max(z[i],.5f*(z[i-1]+z[i+1]));
        for(auto& p:glass)for(unsigned i:p.v){V3 q=old.v[i].p;const float s=q.z<0?-1.f:1.f;if(p.hi.x>5.8f&&p.lo.x>5.6f){now[i]={q.x+push,q.y+up,q.z+(fabsf(q.z)<.05f?0:s*gz*std::min(1.f,fabsf(q.z)))};continue;}
            float t=clampf((x0-q.x)/(x0-x1),0,1.05f),base=mix(3.75f,4.16f,ease(0,.5f,t)),line=mix(106.75f,107.1f,ease(0,.3f,t)),f=std::min(t,1.f)*39.999f;int k=int(f);now[i]={mix(X0,X1,t),mix(107.0f+up,Y1,ease(0,1,t))+(q.y-line),s*(mix(z[k],z[k+1],f-k)+fabsf(q.z)-base)};}
        printf("glasses forward %.2f, ear top %.2f at %.2f\n",push,earTop,earX);}
    m.s.resize(4);std::map<unsigned,uint32_t> id;for(auto* l:{&band,&bow,&ring,&glass})for(auto& p:*l)for(unsigned i:p.idx){auto [it,fresh]=id.try_emplace(i,uint32_t(m.v.size()));if(fresh){Vert v=old.v[i];v.p=now[i];v.w={};v.w[0]={head,1.f};m.v.push_back(v);}m.s[3].idx.push_back(it->second);}
    auto tan=tangents(m);save(m,a[3],&tan);printf("%zu points, %zu triangles added\n",id.size(),m.s[3].idx.size()/3);return 0;
}catch(const std::exception& e){fprintf(stderr,"%s\n",e.what());return 2;}
