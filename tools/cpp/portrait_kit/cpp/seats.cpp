// Carries everything a Traveler can wear on the head from their former head to the new one.
//   seats.exe <former_base> <former_hat> <new_base> <new_hat> <list.txt>      one line per piece:
//     hat <id> <mesh.mdl> sx sy sz dx dy dz [head.mdl]    prints "seat <id> .." : the same hat, sitting on the new skull as it sat on the old one, then cleared of hair (the head named last instead of new_hat)
//     mask <id> <mesh.mdl> sx sy sz dx dy dz    the same for a mask: eyes over eyes, chin over chin, as near to the skin as it can lie
//     wrap <id> <mesh.mdl> <out.mdl>            a cloth band with its knot, laid round the new hair with the distance it had from the old
//   seats.exe bake <mesh.mdl> <out.mdl> sx sy sz dx dy dz    writes a seat into the points themselves (masks made for one person, and their crests)
#include "villager.h"
#include <numeric>
#include <map>
#include <array>
using namespace ring;
struct Seat{V3 s{1,1,1},d{0,0,0};V3 operator()(V3 p)const{return {p.x*s.x+d.x,p.y*s.y+d.y,p.z*s.z+d.z};}
    Seat then(V3 k,V3 from,V3 to)const{return {{s.x*k.x,s.y*k.y,s.z*k.z},{(d.x-from.x)*k.x+to.x,(d.y-from.y)*k.y+to.y,(d.z-from.z)*k.z+to.z}};}};
static float quant(vector<float> v,float q){if(v.empty())throw std::runtime_error("nothing to measure");std::sort(v.begin(),v.end());return v[size_t(q*(v.size()-1))];}
struct Landmarks{V3 eye;float chin,nose,half,top,wide,deep,front,back;};
static Landmarks landmarks(const Mesh& base,const Mesh& hat){Landmarks k{};V3 lo{99,999,99},hi{-99,-99,-99};for(unsigned i:base.s.at(2).idx){V3 p=base.v[i].p;if(p.z<.8f||p.z>3.6f||p.y<105.f||p.y>111||p.x<4)continue;lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};}k.eye=(lo+hi)*.5f;
    Mesh bare=base;bare.s.resize(1);Bvh skin(bare);auto front=[&](float y,float z){float h=skin.hit({25,y,z},{-1,0,0},25);return h<25?25-h:-9.f;};auto side=[&](float x,float y){float h=skin.hit({x,y,20},{0,0,-1},20);return h<20?20-h:0.f;};
    k.nose=-9;for(float y=k.eye.y-4;y<k.eye.y;y+=.1f)k.nose=std::max(k.nose,front(y,0));
    float y=k.eye.y-5;const float at=front(y,0);for(;y>k.eye.y-11&&front(y,0)>at-1.7f;y-=.04f);k.chin=y;            // below the lips the profile falls back under the chin
    vector<float> w;for(float Y=k.eye.y-3;Y<k.eye.y-.8f;Y+=.2f)w.push_back(side(3.2f,Y));k.half=quant(w,.5f);
    vector<float> x,z,t;for(int part=0;part<2;part++)for(unsigned i:hat.s.at(part).idx){V3 p=hat.v[i].p;if(hypotf(p.x+.5f,p.z)>10)continue;if(p.y>k.eye.y+2.6f&&p.y<k.eye.y+4.6f){x.push_back(p.x);z.push_back(fabsf(p.z));}if(hypotf(p.x+.5f,p.z)<3)t.push_back(p.y);}
    k.front=quant(x,.985f);k.back=quant(x,.015f);k.deep=(k.front-k.back)*.5f;k.wide=quant(z,.985f);k.top=quant(t,.985f);return k;}
// how far out hair or skin reaches from the middle of the skull, by direction; gaps between locks closed
struct Shell{static const int N=96,R=48;vector<float> r=vector<float>(N*R);V3 C;
    Shell(const Mesh& m,V3 c):C(c){Bvh all(m);Mesh bare=m;bare.s.resize(1);Bvh skin(bare);for(int j=0;j<R;j++)for(int i=0;i<N;i++){V3 d=dir(i,j);float s=skin.hit(C+d*24.f,d*-1.f,24.f);s=s<24?24-s:6;float far=s+1.6f,h=all.hit(C+d*far,d*-1.f,far);r[j*N+i]=h<far?far-h:s;}
        vector<float> o;for(int pass=0;pass<8;pass++){o=r;for(int j=0;j<R;j++)for(int i=0;i<N;i++){float a=o[j*N+(i+1)%N],b=o[j*N+(i+N-1)%N],u=o[std::min(j+1,R-1)*N+i],v=o[std::max(j-1,0)*N+i],m0=(a+b+u+v)*.25f;r[j*N+i]=pass<2?std::max(o[j*N+i],m0):mix(o[j*N+i],m0,.4f);}}}
    static V3 dir(float i,float j){float a=tau*i/N,e=mix(-1.25f,1.57f,j/(R-1));return {cosf(e)*cosf(a),sinf(e),cosf(e)*sinf(a)};}
    float at(V3 d)const{float a=atan2f(d.z,d.x)/tau*N;if(a<0)a+=N;float f=clampf((asinf(clampf(d.y,-1,1))+1.25f)/2.82f*(R-1),0,R-1.001f);int i=int(a),j=int(f);float u=a-i,v=f-j;auto g=[&](int y,int x){return r[y*N+x%N];};return mix(mix(g(j,i),g(j,i+1),u),mix(g(j+1,i),g(j+1,i+1),u),v);}};
static void put(const char* what,const string& id,const Seat& s){printf("%s %s %.5f %.5f %.5f %.5f %.5f %.5f",what,id.c_str(),s.s.x,s.s.y,s.s.z,s.d.x,s.d.y,s.d.z);}
int main(int c,char** a)try{
    if(c==10&&string(a[1])=="bake"){Mesh m=load(a[2]);Seat s{{std::stof(a[4]),std::stof(a[5]),std::stof(a[6])},{std::stof(a[7]),std::stof(a[8]),std::stof(a[9])}};for(auto& v:m.v){v.p=s(v.p);v.n=unit(V3{v.n.x/s.s.x,v.n.y/s.s.y,v.n.z/s.s.z});}if(m.tangents){auto t=tangents(m);save(m,a[3],&t);}else save(m,a[3],nullptr);return 0;}
    // seats.exe hug <mask> <out> <seat..> <head.mdl>: a seated eye mask whose ribbons, behind the face, are laid on the hair
    if(c==11&&string(a[1])=="hug"){Mesh m=load(a[2]),h=load(a[10]);Seat s{{std::stof(a[4]),std::stof(a[5]),std::stof(a[6])},{std::stof(a[7]),std::stof(a[8]),std::stof(a[9])}};for(auto& v:m.v){v.p=s(v.p);v.n=unit(V3{v.n.x/s.s.x,v.n.y/s.s.y,v.n.z/s.s.z});}
        const V3 C{-.5f,109.f,0};Shell hair(h,C);float most=0;for(auto& v:m.v){V3 e=v.p-C;const float R=len(e),w=ease(3.6f,2.2f,v.p.x);if(w<=0||R<1)continue;V3 d=e*(1/R);const float r0=hair.at(d),off=R-r0,to=std::clamp(off,.05f,.20f);v.p=C+d*mix(R,r0+to,w);most=std::max(most,fabsf(off-to)*w);}
        if(m.tangents){auto t=tangents(m);save(m,a[3],&t);}else save(m,a[3],nullptr);printf("ribbons laid on the hair, at most %.2f\n",most);return 0;}
    // seats.exe cord <hat> <out> <seat..> <head.mdl>: a seated hat; its stiff side loops come off and a real cord goes down before the ears, along the jaw and under the chin, with a knot and two tassels
    if(c==11&&string(a[1])=="cord"){Mesh m=load(a[2]),h=load(a[10]);Seat s{{std::stof(a[4]),std::stof(a[5]),std::stof(a[6])},{std::stof(a[7]),std::stof(a[8]),std::stof(a[9])}};for(auto& v:m.v){v.p=s(v.p);v.n=unit(V3{v.n.x/s.s.x,v.n.y/s.s.y,v.n.z/s.s.z});}
        const Landmarks B=landmarks(h,h);Mesh bare=h;bare.s.resize(1);Bvh skin(bare);vector<float> y;for(auto& v:m.v)if(hypotf(v.p.x,v.p.z)>13.f)y.push_back(v.p.y);const float rim=quant(y,.25f);auto R=[](V3 p){return hypotf(p.x,p.z);};
        // what hangs under the brim near the head, with everything that is sewn to it unless that is the hat itself
        auto low=[&](V3 p){return p.y<rim-.12f&&R(p)<12.6f;};vector<unsigned> up(m.v.size());std::iota(up.begin(),up.end(),0u);std::map<std::array<int,3>,unsigned> at;for(unsigned i=0;i<m.v.size();i++){V3 p=m.v[i].p;up[i]=at.emplace(std::array<int,3>{int(lroundf(p.x*500)),int(lroundf(p.y*500)),int(lroundf(p.z*500))},i).first->second;}
        auto root=[&](unsigned i){while(up[i]!=i)i=up[i]=up[up[i]];return i;};for(auto& f:m.s)for(size_t i=0;i<f.idx.size();i+=3)for(int e=1;e<3;e++)up[root(f.idx[i+e])]=root(f.idx[i]);
        std::map<unsigned,std::array<float,2>> reach;for(unsigned i=0;i<m.v.size();i++){auto& q=reach.emplace(root(i),std::array<float,2>{0.f,999.f}).first->second;q[0]=std::max(q[0],R(m.v[i].p));q[1]=std::min(q[1],m.v[i].p.y);}
        size_t gone=0;int like=-1;float best=1e9f;for(auto& f:m.s){vector<unsigned> k;for(size_t i=0;i<f.idx.size();i+=3){const unsigned* t=&f.idx[i];auto& q=reach[root(t[0])];const bool loose=q[0]<12.6f&&q[1]<rim-1.f,all=low(m.v[t[0]].p)&&low(m.v[t[1]].p)&&low(m.v[t[2]].p);if(loose||all){gone++;const float d=fabsf(m.v[t[0]].p.y-(rim-1.5f));if(d<best){best=d;like=int(t[0]);}}else k.insert(k.end(),t,t+3);}f.idx=k;}
        if(like<0)throw std::runtime_error("no cord found on this hat");
        float sign=0;for(size_t i=0;i<m.s[0].idx.size();i+=30){const unsigned* t=&m.s[0].idx[i];sign+=dot(unit(cross(m.v[t[1]].p-m.v[t[0]].p,m.v[t[2]].p-m.v[t[0]].p)),m.v[t[0]].n);}
        // the plane of the cord: from the temples, before the ears, to the hollow behind the point of the chin
        float tip=-9;for(float Y=B.chin;Y<B.chin+2;Y+=.1f){float d=skin.hit({25,Y,0},{-1,0,0},25);if(d<25)tip=std::max(tip,25-d);}
        const V3 top{2.1f,rim+1.6f,0},foot{tip-2.1f,B.chin-.1f,0},U=unit(top-foot),Z{0,0,1},O=foot+U*(len(top-foot)*.45f);const float r=.19f;vector<std::array<float,2>> pt;
        auto reachOut=[&](V3 d){const float cu=dot(d,U),cz=d.z,b=cu<0?len(O-foot)+.9f:18.f;return 1/sqrtf(cu*cu/(b*b)+cz*cz/(8.8f*8.8f));};      // feel for the head from close by, not from beyond the shoulders

        for(int i=0;i<360;i++){const float f=tau*i/360;V3 d=U*cosf(f)+Z*sinf(f);const float far=reachOut(d),g=skin.hit(O+d*far,d*-1.f,far);if(g>=far)continue;const float q=far-g+r+.03f;V3 p=O+d*q;if(p.y>rim+1.8f)continue;pt.push_back({q*sinf(f),q*cosf(f)});}
        std::sort(pt.begin(),pt.end());vector<std::array<float,2>> hull;for(auto& q:pt){while(hull.size()>1){auto&A=hull[hull.size()-2],&C=hull.back();if((C[0]-A[0])*(q[1]-A[1])-(C[1]-A[1])*(q[0]-A[0])<=0)hull.pop_back();else break;}hull.push_back(q);}      // a taut cord bridges the hollows
        auto P=[&](std::array<float,2> q){return O+Z*q[0]+U*q[1];};vector<V3> way;{V3 e=P(hull.front());way.push_back({top.x,rim+1.6f,e.z-.1f});if(e.y<rim+1.3f)way.push_back(e);for(size_t i=1;i+1<hull.size();i++)way.push_back(P(hull[i]));e=P(hull.back());if(e.y<rim+1.3f)way.push_back(e);way.push_back({top.x,rim+1.6f,e.z+.1f});}
        auto even=[](const vector<V3>& w,float step){vector<V3> o{w[0]};float left=step;for(size_t i=1;i<w.size();i++){V3 a=w[i-1],b=w[i];float L=len(b-a),t=0;while(L-t>=left){t+=left;left=step;o.push_back(a+(b-a)*(t/L));}left-=L-t;}return o;};
        auto soft=[](vector<V3> w,int n){while(n--){auto o=w;for(size_t i=1;i+1<w.size();i++)w[i]=(o[i-1]+o[i]*2.f+o[i+1])*.25f;}return w;};
        const auto pattern=m.v[like];auto& idx=m.s[0].idx;
        auto tube=[&](const vector<V3>& w,auto radius,float twist){const int S=12;const unsigned b0=unsigned(m.v.size());V3 side{1,0,0};float run=0;for(size_t i=0;i<w.size();i++){V3 T=unit(w[std::min(i+1,w.size()-1)]-w[i?i-1:0]);side=unit(side-T*dot(side,T));V3 up2=cross(T,side);if(i)run+=len(w[i]-w[i-1]);for(int j=0;j<S;j++){const float f=tau*j/S;V3 n=side*cosf(f)+up2*sinf(f);auto v=pattern;v.p=w[i]+n*(radius(float(i)/(w.size()-1))*(1+.13f*cosf(2*f+run*twist)));v.n=n;for(int k=0;k<3;k++)v.c[k]=std::max(v.c[k],.92f)*(.86f+.14f*cosf(2*f+run*twist));m.v.push_back(v);}}
            for(size_t i=0;i+1<w.size();i++)for(int j=0;j<S;j++){unsigned A=b0+unsigned(i)*S+j,C=b0+unsigned(i)*S+(j+1)%S;unsigned q[6]={A,C,A+S,C,C+S,A+S};for(int t=0;t<6;t+=3){V3 g=cross(m.v[q[t+1]].p-m.v[q[t]].p,m.v[q[t+2]].p-m.v[q[t]].p);if(dot(g,m.v[q[t]].n)*sign<0)std::swap(q[t+1],q[t+2]);idx.insert(idx.end(),q+t,q+t+3);}}};
        auto line=soft(even(way,.12f),6);float in=0;for(auto& p:line)if(p.y<rim-.3f){V3 e=p-O;const float q=len(e);V3 d=e*(1/q);const float far=reachOut(d),g=skin.hit(O+d*far,d*-1.f,far);if(g<far){const float want=far-g+r*.8f;if(q<want){in=std::max(in,want-q);p=O+d*want;}}}
        tube(line,[&](float){return r;},7.f);
        const V3 K=line[line.size()/2]-V3{0,r*.9f,0};
        {vector<V3> w;for(int i=0;i<=8;i++)w.push_back(K+V3{0,.05f,(i/8.f-.5f)*.62f});tube(w,[&](float t){return .04f+.29f*sqrtf(std::max(0.f,1-(2*t-1)*(2*t-1)));},9.f);}      // the knot
        for(int e:{-1,1}){vector<V3> w;for(int i=0;i<=36;i++){const float f=tau*(i/36.f);V3 p=K+V3{.10f+.05f*sinf(f),-.42f*sinf(f)*(1-cosf(f))*.75f-.32f*(1-cosf(f))*.5f,e*(.06f+1.25f*(1-cosf(f))*.5f)};float d=skin.hit({p.x+1.2f,p.y,p.z},{-1,0,0},1.2f);if(d<1.2f)p.x+=1.2f-d+.16f;w.push_back(p);}tube(w,[&](float){return .125f;},7.f);}      // the bow
        for(int e:{-1,1}){vector<V3> w;for(int i=0;i<=24;i++){const float t=i/24.f;V3 p=K+V3{-.10f*t,-2.3f*t,e*(.10f+.34f*sqrtf(t))};float d=skin.hit({25,p.y,p.z},{-1,0,0},25);if(d<25)p.x=std::max(p.x,25-d+.22f);w.push_back(p);}w=soft(w,3);tube(w,[&](float t){return t<.60f?.13f:t<.68f?.13f+.12f*(t-.60f)/.08f:t<.97f?.23f+.07f*(t-.68f)/.29f:.04f;},6.f);}
        if(m.tangents){auto t=tangents(m);save(m,a[3],&t);}else save(m,a[3],nullptr);printf("old loops off %zu triangles, new cord %.1f long, pressed out %.2f, rim %.2f over the brow %.2f\n",gone,line.size()*.12f,in,rim,rim-B.eye.y-1.9f);return 0;}
    // seats.exe tuck <mesh> <out> <seat..> <head.mdl>: a cloth mask, seated, then drawn in under the chin so that it cups it and does not run out into a beak
    if(c==11&&string(a[1])=="tuck"){Mesh m=load(a[2]),h=load(a[10]);Seat s{{std::stof(a[4]),std::stof(a[5]),std::stof(a[6])},{std::stof(a[7]),std::stof(a[8]),std::stof(a[9])}};const Landmarks B=landmarks(h,h);Mesh bare=h;bare.s.resize(1);Bvh skin(bare);
        auto front=[&](float y,float z){float d=skin.hit({25,y,z},{-1,0,0},25);return d<25?25-d:-9.f;};float tip=-9;for(float y=B.chin;y<B.chin+2;y+=.1f)tip=std::max(tip,front(y,0));
        vector<V3> old(m.v.size());int n=0;float most=0;for(size_t i=0;i<m.v.size();i++){auto& v=m.v[i];old[i]=v.p=s(v.p);v.n=unit(V3{v.n.x/s.s.x,v.n.y/s.s.y,v.n.z/s.s.z});V3 q=v.p;if(q.x<1.5f)continue;
            // folds and crests keep their order but stand off less: up to .4 as they are, the rest at a third; below the chin the cloth turns in under it
            const float side=ease(1.5f,3.2f,q.x),f=front(std::max(q.y,B.chin+.25f),q.z);if(f>-9){const float off=q.x-f,to=off>.4f?.4f+(off-.4f)*.33f:off;v.p.x+=(to-off)*side;}
            const float under=ease(B.chin+.35f,B.chin-1.2f,q.y)*(1-ease(1.5f,4.5f,fabsf(q.z)));v.p.x-=1.5f*under*side;if(q.y<B.chin-.35f)v.p.y=mix(q.y,B.chin-.35f-.4f*(1-expf(-(B.chin-.35f-q.y)/.9f)),side*(1-ease(1.5f,4.5f,fabsf(q.z))));
            const float g=skin.hit({v.p.x+8,v.p.y,v.p.z},{-1,0,0},16);if(g<16&&g-8<.10f&&g-8>-1.6f)v.p.x+=.10f-(g-8);const float dx=q.x-v.p.x;if(dx>.01f){n++;most=std::max(most,dx);}}
        vector<V3> N(m.v.size());for(auto& f:m.s)for(size_t i=0;i<f.idx.size();i+=3){V3 g=cross(m.v[f.idx[i+1]].p-m.v[f.idx[i]].p,m.v[f.idx[i+2]].p-m.v[f.idx[i]].p),g0=cross(old[f.idx[i+1]]-old[f.idx[i]],old[f.idx[i+2]]-old[f.idx[i]]);for(int e=0;e<3;e++)N[f.idx[i+e]]=N[f.idx[i+e]]+unit(g,{0,0,0})-unit(g0,{0,0,0});}
        for(size_t i=0;i<N.size();i++)if(len(m.v[i].p-old[i])>1e-4f)m.v[i].n=unit(m.v[i].n+N[i]*.2f,m.v[i].n);if(m.tangents){auto t=tangents(m);save(m,a[3],&t);}else save(m,a[3],nullptr);printf("tucked %d points, at most %.2f; chin %.2f tip %.2f\n",n,most,B.chin,tip);return 0;}
    if(c!=6)throw std::runtime_error("seats <former_base> <former_hat> <new_base> <new_hat> <list>");
    Mesh ob=load(a[1]),oh=load(a[2]),nb=load(a[3]),nh=load(a[4]);const Landmarks A=landmarks(ob,oh),B=landmarks(nb,nh);
    for(auto* k:{&A,&B})printf("# eye %.2f %.2f %.2f chin %.2f nose %.2f half %.2f top %.2f wide %.2f x %.2f..%.2f\n",k->eye.x,k->eye.y,k->eye.z,k->chin,k->nose,k->half,k->top,k->wide,k->back,k->front);
    Mesh bare=nb;bare.s.resize(1);Bvh skin(bare);std::ifstream f(a[5]);string line;
    while(std::getline(f,line)){std::istringstream in(line);string kind,id,mesh;if(!(in>>kind>>id>>mesh))continue;Mesh m=load(mesh);
        if(kind=="wrap"){string out;in>>out;const V3 ca{-.5f,A.eye.y+1.5f,0},cb{-.5f,B.eye.y+1.5f,0};Shell sa(ob,ca),sb(nb,cb);int in_=0;for(auto& v:m.v){V3 e=v.p-ca;float r=len(e);V3 d=e*(1/r);float off=r-sa.at(d);if(off<.06f){off=.06f;in_++;}v.p=cb+d*(sb.at(d)+off);}
            auto n=vector<V3>(m.v.size());for(auto& s:m.s)for(size_t i=0;i<s.idx.size();i+=3){V3 g=cross(m.v[s.idx[i+1]].p-m.v[s.idx[i]].p,m.v[s.idx[i+2]].p-m.v[s.idx[i]].p);for(int e=0;e<3;e++)n[s.idx[i+e]]=n[s.idx[i+e]]+g;}
            float sign=0;for(size_t i=0;i<n.size();i++)sign+=dot(unit(n[i]),m.v[i].n);for(size_t i=0;i<n.size();i++){V3 g=unit(n[i]*(sign<0?-1.f:1.f),m.v[i].n);if(dot(g,m.v[i].n)>.2f)m.v[i].n=g;}
            if(m.tangents){auto t=tangents(m);save(m,out,&t);}else save(m,out,nullptr);printf("wrap %s points %zu pressed out %d\n",id.c_str(),m.v.size(),in_);continue;}
        Seat s;in>>s.s.x>>s.s.y>>s.s.z>>s.d.x>>s.d.y>>s.d.z;if(!in)throw std::runtime_error("bad line: "+line);
        if(kind=="mask"){const float ky=(B.eye.y-B.chin)/(A.eye.y-A.chin),kz=B.half/A.half,kx=std::clamp((B.nose-B.eye.x)/(A.nose-A.eye.x),.9f,1.06f);s=s.then({kx,ky,kz},{A.eye.x,A.eye.y,0},{B.eye.x,B.eye.y,0});
            if(id=="A151")s.d.y+=.45f;if(id=="A174")s.d.y+=.9f;                      // the carved face looked out from under its own lids
            // flatter and narrower as far as that brings the whole mask nearer the skin; its nearest points all but touch
            auto gaps=[&](const Seat& t){vector<float> g;for(size_t i=0;i<m.v.size();i+=13){V3 q=t(m.v[i].p);if(q.x<2.6f||fabsf(q.z)>5.4f)continue;float h=skin.hit({q.x+8,q.y,q.z},{-1,0,0},20);if(h<20)g.push_back(h-8);}return g;};
            auto sides=[&](const Seat& t){vector<float> g;for(size_t i=0;i<m.v.size();i+=13){V3 q=t(m.v[i].p);if(q.x>4||q.x<-1||fabsf(q.z)<2.5f||q.y<B.chin)continue;float d=q.z<0?-1.f:1.f,h=skin.hit({q.x,q.y,d*20},{0,0,-d},20);if(h<20)g.push_back(fabsf(q.z)-(20-h));}return g;};
            const float was=quant(gaps(s),.5f);Seat best=s;float cost=1e9f,d=0,grow=1;for(float X=.55f;X<1.11f;X+=.05f)for(float Z=.84f;Z<1.13f;Z+=.04f){Seat t=s;t.s.x*=X;t.d.x=(t.d.x-B.eye.x)*X+B.eye.x;t.s.z*=Z;auto g=gaps(t);if(g.size()<80)continue;t.d.x+=.05f-quant(g,.006f);
                g=gaps(t);auto e=sides(t);float C=quant(g,.5f)+.35f*quant(g,.9f)+1.2f*fabsf(Z-1)+.4f*fabsf(X-1);if(e.size()>12)C+=.6f*std::max(0.f,quant(e,.5f)-.25f)+4*std::max(0.f,-quant(e,.03f));if(C<cost){cost=C;best=t;d=X;grow=Z;}}
            s=best;auto g=gaps(s);printf("# %s stood off %.2f, now %.2f\n",id.c_str(),was,quant(g,.5f));
            put("seat",id,s);printf("  moved %.2f wider %.3f gap low %.2f middle %.2f\n",d,grow,quant(g,.006f),quant(g,.5f));continue;}
        Mesh other;const Mesh* head=&nh;if(string h;in>>h){other=load(h);head=&other;}
        s=s.then({B.deep/A.deep,1,B.wide/A.wide},{(A.front+A.back)*.5f,A.top,0},{(B.front+B.back)*.5f,B.top,0});if(s.s.y<.95f){const float ky=(B.top-B.eye.y)/(A.top-A.eye.y);s.d.y=(s.d.y-B.top)*ky+B.top;s.s.y*=ky;}      // helmets reach down over the brow
        // The seat itself is found by contact: the hat comes down until its inside rests on the hair, but never over the brows; a helmet's cord goes under the chin.
        const bool helmet=id=="A110"||id=="A160",costume=head!=&nh||id.rfind("head:",0)==0;const float brow=B.eye.y+1.9f,mx=(B.front+B.back)*.5f;Bvh hat(m);
        // room between the hair and the crown over it, seen from above (cords, tassels and linings do not count)
        auto room=[&](const Seat& t){vector<float> g;for(auto& q0:head->s)for(size_t i=0;i<q0.idx.size();i+=29){V3 p=head->v[q0.idx[i]].p;if(p.y<B.eye.y+4.4f||hypotf(p.x+.5f,p.z)>7)continue;V3 q{(p.x-t.d.x)/t.s.x,200,(p.z-t.d.z)/t.s.z};float h=hat.hit(q,{0,-1,0},150);if(h<150)g.push_back((200-h)*t.s.y+t.d.y-p.y);}return g;};
        auto visor=[&](const Seat& t){vector<float> y;for(auto& v:m.v){V3 q=t(v.p);if(q.x>B.front-.4f&&q.x<B.front+3.2f&&fabsf(q.z)<2.4f&&q.y>B.eye.y-3)y.push_back(q.y);}return y.empty()?brow+3:quant(y,.01f);};
        auto cord=[&](const Seat& t){vector<float> y;for(auto& v:m.v){V3 q=t(v.p);if(fabsf(q.z)<1.6f&&q.x>1&&q.y<B.eye.y-3)y.push_back(q.y);}return y.size()<12?999.f:quant(y,.3f);};
        // the hanging edge of a wide brim in front, which hides the eyes from anyone who looks level at the face
        auto edge=[&](const Seat& t){vector<float> y;for(auto& v:m.v){V3 q=t(v.p);if(q.x>10.5f&&fabsf(q.z)<5)y.push_back(q.y);}return y.size()<40?999.f:quant(y,.10f);};
        const Seat from=s;const float hung=quant(room(s),.01f),v0=visor(s),c0=cord(s);
        if(!costume){
            if(helmet&&c0<900){const float want=brow+.8f,under=B.chin-.25f,k=std::clamp((want-under)/(v0-c0),.75f,1.35f);s.s.y*=k;s.d.y=want-(v0-s.d.y)*k;}
            for(int turn=0;turn<30;turn++){float g=quant(room(s),.01f);const float floor_=brow+(helmet?.8f:.4f);if(g>.40f){float down=std::min(g-.35f,std::min(visor(s)-floor_,edge(s)-brow-.25f));if(!helmet&&down>.02f){s.d.y-=down;continue;}break;}
                if(g>.25f)break;const float k=1.012f;if(s.s.x<from.s.x*1.16f){s.s.x*=k;s.s.z*=k;s.d.x=(s.d.x-mx)*k+mx;s.d.z*=k;}else s.d.y+=.06f;}}
        const float c1=cord(s);if(id=="head:clerk"){s.d.y-=.9f;s.s.x*=1.05f;s.s.z*=1.05f;s.d.x=(s.d.x-mx)*1.05f+mx;s.d.z*=1.05f;}
        put("seat",id,s);printf("  rests %.2f -> %.2f  brim over brow %.2f -> %.2f  cord under chin %.2f -> %.2f  hanging edge over brow %.2f\n",hung,quant(room(s),.01f),v0-brow,visor(s)-brow,c0>900?0.f:B.chin-c0,c1>900?0.f:B.chin-c1,edge(s)-brow);}
    return 0;
}catch(const std::exception& e){fprintf(stderr,"%s\n",e.what());return 2;}
