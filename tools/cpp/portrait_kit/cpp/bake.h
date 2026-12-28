// Position-driven texture baking. Skin is painted in the round, so charts, head and body meet without a visible edge.
#pragma once
#include "flesh.h"
namespace ring {
inline float noise3(int x,int y,int z){return noise(x+z*7919,y-z*104729);}
inline float cloud(V3 p){
    int x=int(floorf(p.x)),y=int(floorf(p.y)),z=int(floorf(p.z));float a=p.x-x,b=p.y-y,c=p.z-z;a=a*a*(3-2*a);b=b*b*(3-2*b);c=c*c*(3-2*c);
    auto L=[&](int k){return mix(mix(noise3(x,y,k),noise3(x+1,y,k),a),mix(noise3(x,y+1,k),noise3(x+1,y+1,k),a),b);};
    return mix(L(z),L(z+1),c)-.5f;                          // -.5 to .5
}
inline float turbulence(V3 p){return .57f*cloud(p)+.29f*cloud(p*2.03f+V3{7,3,1})+.14f*cloud(p*4.1f+V3{1,9,5});}
// Distance to the nearest scattered point: pores, goosebumps, freckles.
inline float cells(V3 p,int* id=nullptr){
    int x=int(floorf(p.x)),y=int(floorf(p.y)),z=int(floorf(p.z));float best=9;
    for(int k=z-1;k<=z+1;k++)for(int j=y-1;j<=y+1;j++)for(int i=x-1;i<=x+1;i++){V3 q{i+noise3(i,j,k),j+noise3(i+31,j,k),k+noise3(i,j+57,k)};q=q-p;float d=dot(q,q);if(d<best){best=d;if(id)*id=i*73856093^j*19349663^k*83492791;}}
    return sqrtf(best);
}
// The two nearest scattered points: where they are equally far away runs a net of lines.
struct Pair{float first=9,second=9;};
inline Pair nearest(V3 p){int x=int(floorf(p.x)),y=int(floorf(p.y)),z=int(floorf(p.z));Pair o;
    for(int k=z-1;k<=z+1;k++)for(int j=y-1;j<=y+1;j++)for(int i=x-1;i<=x+1;i++){V3 q{i+noise3(i,j,k),j+noise3(i+31,j,k),k+noise3(i,j+57,k)};q=q-p;float d=dot(q,q);if(d<o.first){o.second=o.first;o.first=d;}else o.second=std::min(o.second,d);}
    o.first=sqrtf(o.first);o.second=sqrtf(o.second);return o;}
struct Spot{V3 p,n,t,b;XY uv;float ao=1,s=0,w=0;int area=0;};        // t and b: change of position per texel
struct Ink{V3 color;float rough=.55f,height=0,metal=0,thick=.8627f;};   // thick: 1 lets no light through, .8627 is the game's ordinary skin
template<class Paint> void bake(Maps& out,const Mesh& m,int slot,const vector<Link>& links,const vector<float>& ao,Paint paint){
    const int n=out.color.w,B=n/128;auto& idx=m.s[slot].idx;vector<vector<uint32_t>> bin(B);
    for(uint32_t t=0;t<idx.size();t+=3){float lo=9,hi=-9;for(int k=0;k<3;k++){float v=m.v[idx[t+k]].uv[1]*n;lo=k?std::min(lo,v):v;hi=k?std::max(hi,v):v;}
        for(int b=std::max(0,int((lo-2)/128));b<=std::min(B-1,int((hi+2)/128));b++)bin[b].push_back(t);}
    vector<uint8_t> have(size_t(n)*n);
    parallel(B,[&](int b){
        const int y0=b*128-1,H=130;vector<Spot> s(size_t(n)*H);vector<uint8_t> on(size_t(n)*H);
        for(uint32_t t:bin[b]){const Vert* v[3];float x[3],y[3];for(int k=0;k<3;k++){v[k]=&m.v[idx[t+k]];x[k]=v[k]->uv[0]*n-.5f;y[k]=v[k]->uv[1]*n-.5f-y0;}
            float ux=x[1]-x[0],uy=y[1]-y[0],vx=x[2]-x[0],vy=y[2]-y[0],det=ux*vy-uy*vx;if(fabsf(det)<1e-7f)continue;
            V3 e=v[1]->p-v[0]->p,f=v[2]->p-v[0]->p,T=(e*vy-f*uy)*(1/det),U=(f*ux-e*vx)*(1/det);
            int ja=std::max(0,int(floorf(std::min({y[0],y[1],y[2]})-.6f))),jb=std::min(H-1,int(ceilf(std::max({y[0],y[1],y[2]})+.6f)));
            int ia=std::max(0,int(floorf(std::min({x[0],x[1],x[2]})-.6f))),ib=std::min(n-1,int(ceilf(std::max({x[0],x[1],x[2]})+.6f)));
            float grow=.6f*(fabsf(ux)+fabsf(uy)+fabsf(vx)+fabsf(vy))/fabsf(det);
            for(int j=ja;j<=jb;j++)for(int i=ia;i<=ib;i++){float X=i-x[0],Y=j-y[0],r=(X*vy-Y*vx)/det,q=(Y*ux-X*uy)/det,k=1-r-q;bool in=r>=0&&q>=0&&k>=0;
                if(r<-grow||q<-grow||k<-grow)continue;size_t a=size_t(j)*n+i;if(on[a]==2||(on[a]&&!in))continue;on[a]=in?2:1;
                auto& o=s[a];o.p=v[0]->p*k+v[1]->p*r+v[2]->p*q;o.n=unit(v[0]->n*k+v[1]->n*r+v[2]->n*q);o.t=T;o.b=U;o.uv={(i+.5f)/n,(j+y0+.5f)/n};
                o.area=int(links[idx[t]].part);{auto&A=links[idx[t]];auto&B=links[idx[t+1]];auto&C=links[idx[t+2]];o.s=A.side*k+B.side*r+C.side*q;o.w=A.amount*k+B.amount*r+C.amount*q;}if(!ao.empty())o.ao=ao[idx[t]]*k+ao[idx[t+1]]*r+ao[idx[t+2]]*q;}}
        vector<Ink> ink(size_t(n)*H);for(size_t a=0;a<s.size();a++)if(on[a])ink[a]=paint(s[a]);
        for(int j=1;j<H-1;j++)for(int i=1;i<n-1;i++){size_t a=size_t(j)*n+i;if(!on[a])continue;auto& k=ink[a];
            auto slope=[&](size_t p,size_t q){bool P=on[p]&&s[p].area==s[a].area,Q=on[q]&&s[q].area==s[a].area;return P&&Q?.5f*(ink[q].height-ink[p].height):Q?ink[q].height-k.height:P?k.height-ink[p].height:0.f;};
            float dx=-slope(a-1,a+1)/std::max(1e-5f,len(s[a].t)),dy=-slope(a-n,a+n)/std::max(1e-5f,len(s[a].b));
            int y=j+y0;out.pixel(i,y,k.color,k.rough,clampf(dx,-1.4f,1.4f),clampf(dy,-1.4f,1.4f),k.metal);out.finish.at(i,y)[3]=uint8_t(255*sat(k.thick)+.5f);have[size_t(y)*n+i]=1;}
    },12);
    // bleed chart edges outward for mip levels
    for(int pass=0;pass<10;pass++){vector<uint8_t> next=have;
        parallel(64,[&](int s){for(int y=std::max(1,n*s/64);y<std::min(n-1,n*(s+1)/64);y++)for(int x=1;x<n-1;x++){size_t a=size_t(y)*n+x;if(have[a])continue;
            for(int d:{-1,1,-n,n})if(have[a+d]){int q=int(a+d);for(auto* im:{&out.color,&out.normal,&out.finish})memcpy(im->at(x,y),im->at(q%n,q/n),4);next[a]=1;break;}}},12);have.swap(next);}
}
// Skin pictures carry the thickness in the fourth channel of the finish map (texmap 0x00020307, see finish.py).
inline Maps skinMaps(int size){Maps m(size);for(size_t i=3;i<m.finish.d.size();i+=4)m.finish.d[i]=220;return m;}
inline void writeSkin(const Wic& io,const Maps& m,const string& prefix){io.savePNG(prefix+"_srgb.png",m.color);io.savePNG(prefix+"_n.png",m.normal);io.savePNG(prefix+"_s.png",m.finish,true);}
inline vector<float> skylight(const Mesh& m,const Bvh& solid,float reach,size_t from=0,size_t to=SIZE_MAX){
    static const int rays=getenv("RAYS")?atoi(getenv("RAYS")):40;to=std::min(to,m.v.size());
    vector<float> ao(m.v.size());parallel(256,[&](int s){for(size_t i=from+s;i<to;i+=256){V3 n=m.v[i].n,o=m.v[i].p+n*(m.v[i].p.y>62.6f&&m.v[i].p.y<66.4f&&fabsf(m.v[i].p.z)>9.2f?.32f:.05f);   /* at the wrist two skins overlap: look out from above both */ float sum=0,got=0;
        for(int k=0;k<rays;k++){float y=1-2*(k+.5f)/rays,r=sqrtf(1-y*y),a=k*2.399963f;V3 d{r*cosf(a),y,r*sinf(a)};float c=dot(d,n);if(c<.05f)continue;sum+=c;got+=c*sat(solid.hit(o,d,reach)/reach);}
        ao[i]=sum>0?got/sum:1;}},12);return ao;
}
} // namespace ring
