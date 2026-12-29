#pragma once
// Supplied 4K triangle raster and gutter algorithm using Traveler's unflipped
// UV, bind-space Spot, height normals and RGBA finish. Each worker owns
// a disjoint strip with one extra row of height samples for derivatives.
#include "bake.h"
namespace ring {
template<class Paint> void rasterizeHeadUV(Maps& out,vector<uint8_t>& have,const Mesh& m,int slot,const vector<Link>& links,const vector<float>& ao,Paint paint){
    const int n=out.color.w,B=n/128;auto& idx=m.s[slot].idx;vector<vector<uint32_t>> bin(B);
    for(uint32_t t=0;t<idx.size();t+=3){float lo=9,hi=-9;for(int k=0;k<3;k++){float v=m.v[idx[t+k]].uv[1]*n;lo=k?std::min(lo,v):v;hi=k?std::max(hi,v):v;}
        for(int b=std::max(0,int((lo-2)/128));b<=std::min(B-1,int((hi+2)/128));b++)bin[b].push_back(t);}
    if(n!=4096||have.size()!=size_t(n)*n||idx.size()%3)throw std::runtime_error("invalid 4K raster inputs");
    parallel(B,[&](int b){
        const int y0=b*128-1,H=130;vector<Spot> s(size_t(n)*H);vector<uint8_t> on(size_t(n)*H);
        for(uint32_t t:bin[b]){const Vert* v[3];float x[3],y[3];for(int k=0;k<3;k++){v[k]=&m.v[idx[t+k]];x[k]=v[k]->uv[0]*n-.5f;y[k]=v[k]->uv[1]*n-.5f-y0;}
            float ux=x[1]-x[0],uy=y[1]-y[0],vx=x[2]-x[0],vy=y[2]-y[0],det=ux*vy-uy*vx;if(fabsf(det)<1e-6f)continue;
            V3 e=v[1]->p-v[0]->p,f=v[2]->p-v[0]->p,T=(e*vy-f*uy)*(1/det),U=(f*ux-e*vx)*(1/det);
            int ja=std::max(0,int(floorf(std::min({y[0],y[1],y[2]})-.6f))),jb=std::min(H-1,int(ceilf(std::max({y[0],y[1],y[2]})+.6f)));
            int ia=std::max(0,int(floorf(std::min({x[0],x[1],x[2]})-.6f))),ib=std::min(n-1,int(ceilf(std::max({x[0],x[1],x[2]})+.6f)));
            for(int j=ja;j<=jb;j++)for(int i=ia;i<=ib;i++){// Barycentric pixel centers. Exactly covered texels take priority.
                float k=((x[1]-i)*(y[2]-j)-(x[2]-i)*(y[1]-j))/det;
                float r=((x[2]-i)*(y[0]-j)-(x[0]-i)*(y[2]-j))/det,q=1-k-r;bool in=r>=0&&q>=0&&k>=0;
                if(std::min({r,q,k})<-.002f)continue;size_t a=size_t(j)*n+i;if(on[a]==2||(on[a]&&!in))continue;on[a]=in?2:1;
                auto& o=s[a];o.p=v[0]->p*k+v[1]->p*r+v[2]->p*q;o.n=unit(v[0]->n*k+v[1]->n*r+v[2]->n*q);o.t=T;o.b=U;o.uv={(i+.5f)/n,(j+y0+.5f)/n};
                o.area=int(links[idx[t]].part);{auto&A=links[idx[t]];auto&B=links[idx[t+1]];auto&C=links[idx[t+2]];o.s=A.side*k+B.side*r+C.side*q;o.w=A.amount*k+B.amount*r+C.amount*q;}if(!ao.empty())o.ao=ao[idx[t]]*k+ao[idx[t+1]]*r+ao[idx[t+2]]*q;}}
        vector<Ink> ink(size_t(n)*H);for(size_t a=0;a<s.size();a++)if(on[a])ink[a]=paint(s[a]);
        for(int j=1;j<H-1;j++)for(int i=1;i<n-1;i++){size_t a=size_t(j)*n+i;if(!on[a] || j+y0<0 || j+y0>=n)continue;auto& k=ink[a];
            auto slope=[&](size_t p,size_t q){bool P=on[p]&&s[p].area==s[a].area,Q=on[q]&&s[q].area==s[a].area;return P&&Q?.5f*(ink[q].height-ink[p].height):Q?ink[q].height-k.height:P?k.height-ink[p].height:0.f;};
            float dx=-slope(a-1,a+1)/std::max(1e-5f,len(s[a].t)),dy=-slope(a-n,a+n)/std::max(1e-5f,len(s[a].b));
            int y=j+y0;out.pixel(i,y,k.color,k.rough,clampf(dx,-1.4f,1.4f),clampf(dy,-1.4f,1.4f),k.metal);out.finish.at(i,y)[3]=uint8_t(255*sat(k.thick)+.5f);have[size_t(y)*n+i]=1;}
    },12);

}
// Snapshot validity per pass. Read only the previous frontier, advance all
// three maps in lockstep and normalize the averaged tangent normals again.
inline void dilateTextureGuttersRGBA8(Maps& out,vector<uint8_t>& mask,int passes=16){
    const int n=out.color.w;
    const int dx[8]={-1,0,1,-1,1,-1,0,1},dy[8]={-1,-1,-1,0,0,1,1,1};
    const size_t covered=std::count(mask.begin(),mask.end(),uint8_t(1));
    if(!covered)throw std::runtime_error("empty head atlas");
    for(int pass=0;pass<passes;pass++){
        auto next=mask;
        parallel(64,[&](int band){
            for(int y=n*band/64;y<n*(band+1)/64;y++)for(int x=0;x<n;x++){
                int i=y*n+x;if(mask[i])continue;
                int ids[8],count=0;
                for(int k=0;k<8;k++){
                    int u=x+dx[k],v=y+dy[k];
                    if(u>=0&&u<n&&v>=0&&v<n&&mask[v*n+u])ids[count++]=v*n+u;
                }
                if(!count)continue;
                for(auto* im:{&out.color,&out.normal,&out.finish}){
                    auto dst=im->at(x,y);
                    for(int c=0;c<4;c++){
                        int sum=0;for(int k=0;k<count;k++)sum+=im->d[4*ids[k]+c];
                        dst[c]=uint8_t((sum+count/2)/count);
                    }
                }
                auto nn=out.normal.at(x,y);
                V3 v=unit(V3{nn[0]-127.5f,nn[1]-127.5f,nn[2]-127.5f});
                for(int c=0;c<3;c++)nn[c]=uint8_t(clampf(128+127.5f*v[c],0,255));
                next[i]=1;
            }
        },12);
        mask.swap(next);
    }
    printf("ATLAS %d covered %zu padded %zu passes %d\n",n,covered,std::count(mask.begin(),mask.end(),uint8_t(1))-covered,passes);
}
template<class Head> void bakePhotoreal4KHeadMaps(Maps& maps,const Mesh& posed,const vector<Link>& links,const vector<float>& ao,const Head& head){
    vector<uint8_t> valid(size_t(4096)*4096);
    rasterizeHeadUV(maps,valid,posed,0,links,ao,[&](const Spot& s){
        return s.area==Ear||s.area==EarBack?head.ear(s):head.paint(s,(s.uv.x-.5f)/.153f,s.uv.y*2048);
    });
    rasterizeHeadUV(maps,valid,posed,2,links,{},[&](const Spot& s){return head.fitting(s);});
    dilateTextureGuttersRGBA8(maps,valid,16);
}
}
