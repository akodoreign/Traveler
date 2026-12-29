// Native rest-space measurements. X forward, Y up, Z lateral. No mesh mutation.
// Include this alongside tools/cpp/mesh.h and bvh.h. Output is in native units.
#pragma once
#include "mesh.h"
#include "bvh.h"
#include <set>
#include <limits>
namespace socketfit {
using Report = std::map<std::string,float>;
struct Parts {
    int neck, core, throat, wrap;
    bool coverCore, showThroat;
};
constexpr float missing = std::numeric_limits<float>::quiet_NaN();
inline float median(vector<float> x) {
    if(x.empty()) return missing;
    std::sort(x.begin(),x.end());
    return .5f*(x[(x.size()-1)/2]+x[x.size()/2]);
}
struct Band {
    float lo=1e6f,hi=-1e6f;
    void add(float a) {lo=std::min(a,lo);hi=std::max(a,hi);}
    float span() const {return hi>=lo?hi-lo:missing;}
};
// Use horizontal triangle-plane intersections rather than vertex counts to avoid
// overweighting detailed faces, hair tips, or the denser side of a neck seam.
struct Segment { V3 a,b; };
inline vector<Segment> section(const Mesh& m,float y,int mat=-1) {
    vector<Segment> out;
    for (int j=0;j<int(m.s.size());++j) {
        if(mat>=0 && mat!=j) continue;
        const auto& I=m.s[j].idx;
        for(size_t i=0;i<I.size();i+=3) {
            V3 p[3]={m.v[I[i]].p,m.v[I[i+1]].p,m.v[I[i+2]].p};
            if((p[0].y<y)==(p[1].y<y) && (p[1].y<y)==(p[2].y<y))continue;
            V3 q[3]; int n=0;
            for(int k=0;k<3;k++) {
                V3 a=p[k],b=p[(k+1)%3];
                if((a.y<y)!=(b.y<y)) q[n++]=a+(b-a)*((y-a.y)/(b.y-a.y));
            }
            if(n==2)out.push_back({q[0],q[1]});
        }
    }
    return out;
}
inline float det(V3 a,V3 b) {return a.x*b.z-a.z*b.x;}
inline float ray(const vector<Segment>& s,V3 centre,V3 d){
    float best=1e6f;
    for(auto l:s) {
        V3 a=l.a-centre,e=l.b-l.a;
        float k=det(d,e);
        if(std::abs(k)<1e-8f)continue;
        float u=det(a,d)/k,r=det(a,e)/k;
        if(u>=-1e-5f&&u<1.00001f&&r>0.001f)best=std::min(best,r);
    }
    return best;
}
inline Band lateral(const Mesh& m,float y,int index=-1){
    Band b;
    for(auto e:section(m,y,index)){b.add(e.a.z);b.add(e.b.z);}
    return b;
}
struct Ring {
    float y,dx=missing,dz=missing,residual=missing,coverage=0,bodyD=missing,bodyW=missing,faceD=missing,faceW=missing;
};
inline Ring ring(const Mesh& body,int neck,const Mesh& face,float y){
    Ring s{y};
    auto b=section(body,y,neck),f=section(face,y);
    Band X,Z;
    for(auto e:b){X.add(e.a.x);Z.add(e.a.z);}
    if(b.empty()||f.empty())return s;
    V3 c{(X.lo+X.hi)*.5f,y,(Z.lo+Z.hi)*.5f};
    // Median of near-axis opposing chord midpoints cancels asymmetric topology.
    vector<float> dx,dz,err;
    for(int k=0;k<48;k++){
        float a=6.283185307f*k/48.f;
        V3 d{std::cos(a),0,std::sin(a)};
        float r=ray(b,c,d),q=ray(f,c,d);
        if(r<6.5f&&q<6.5f)err.push_back(std::abs(q-r));
    }
    for(int k=0;k<2;k++) {
        V3 axis=k?V3{0,0,1}:V3{1,0,0}, side=k?V3{1,0,0}:V3{0,0,1};
        vector<float> bd,fd;
        for(int j=-4;j<=4;j++) {
            V3 o=c+side*(j*.2f);
            float rb=ray(b,o,axis),lb=ray(b,o,axis*(-1)),rf=ray(f,o,axis),lf=ray(f,o,axis*(-1));
            if(std::max({rb,lb,rf,lf})>6.5f)continue;
            (k?dz:dx).push_back((rf-lf-rb+lb)*.5f);
            bd.push_back(rb+lb);fd.push_back(rf+lf);
        }
        (k?s.bodyW:s.bodyD)=median(bd);
        (k?s.faceW:s.faceD)=median(fd);
    }
    s.dx=median(dx);s.dz=median(dz);s.residual=median(err);s.coverage=float(err.size())/48;
    return s;
}
// Point-to-triangle distance for sampled clearance when surface crossings are absent.
// The sampled minimum is an upper bound, not a continuous collision proof.
inline float dist2(V3 p,V3 a,V3 b,V3 c) {
    auto seg2=[](V3 e,V3 d){
        V3 v=e-d*clampf(dot(e,d)/std::max(1e-15f,dot(d,d)),0,1);
        return dot(v,v);
    };
    V3 n=cross(b-a,c-a);
    float n2=dot(n,n);
    if(n2>1e-15f && dot(n,cross(b-a,p-a))>=0 && dot(n,cross(c-b,p-b))>=0 && dot(n,cross(a-c,p-c))>=0) {
        float d=dot(p-a,n);return d*d/n2;
    }
    return std::min({seg2(p-a,b-a),seg2(p-b,c-b),seg2(p-c,a-c)});
}
inline float sampleDist(const Mesh& neck,const Mesh& face) {
    float best=1e12f;
    vector<V3> points;
    for(auto& s:neck.s)for(auto i:s.idx)points.push_back(neck.v[i].p);
    if(points.empty())return missing;
    for(auto& s:face.s)for(size_t i=0;i<s.idx.size();i+=3){
        V3 a=face.v[s.idx[i]].p,b=face.v[s.idx[i+1]].p,c=face.v[s.idx[i+2]].p;
        float bottom=std::min({a.y,b.y,c.y});
        for(auto p:points) {
            if(bottom>p.y&&(bottom-p.y)*(bottom-p.y)>best)continue;
            best=std::min(best,dist2(p,a,b,c));
        }
    }
    return best<1e12f?std::sqrt(best):missing;
}
// Count distinct half-unit cells hit by actual triangle-edge crossings. Trace both
// directions to catch a coarse cloth triangle grazing a small skin triangle.
// Intentional overlap, hidden body, hair and decorative trims are not proof of clipping.
struct Hits {
    std::set<std::array<int,3>> cells;
    void add(V3 p){cells.insert({int(std::floor(2*p.x)),int(std::floor(2*p.y)),int(std::floor(2*p.z))});}
    float size() const {return float(cells.size());}
};
template<class Fn>
inline void crossings(const Mesh& m,const Bvh& other,float ylo,float yhi,Fn count) {
    for(const auto& s:m.s)for(size_t i=0;i<s.idx.size();i+=3)for(int j=0;j<3;j++) {
        auto a=m.v[s.idx[i+j]].p,b=m.v[s.idx[i+(j+1)%3]].p;
        if(std::max(a.y,b.y)<ylo||std::min(a.y,b.y)>yhi)continue;
        V3 e=b-a;
        float l=len(e);
        if(l<.0003f)continue;
        auto d=e*(1/l);float q=other.hit(a,d,l);
        if(q>=l-.0001f)continue;
        V3 p=a+d*q;
        if(p.y>=ylo&&p.y<=yhi)count(p);
    }
}
// Compare the *external* collar surface against its wearer. Triangle crossings
// alone also count seams buried under the skin. X points out toward the camera.
inline void neckline(Report& out,const Bvh& cloth,const Bvh& face,const Bvh& body,
                     const Bvh& neck,float top) {
    auto front=[](const Bvh& mesh,float y,float z) {
        float d=mesh.hit({24,y,z},{-1,0,0},48);
        return d<48?24-d:missing;
    };
    // Use the neck's own center, not a fixed model origin. A reconstructed
    // donor's front/back axis is defined only when paired chords were found.
    vector<float> axis,throat;
    for(float d:{1.25f,1.75f,2.25f})for(int j=-2;j<=2;++j) {
        float y=top-d,z=.3f*j;
        float x=front(neck,y,z),back=neck.hit({-12,y,z},{1,0,0},24)-12;
        if(!std::isfinite(x)||x-back<1||x-back>10)continue;
        axis.push_back(.5f*(x+back));throat.push_back(x);
    }
    float nx=median(axis),fx=median(throat);
    out["neck_axis_x"]=nx;out["neck_front_x"]=fx;
    float dx=out.at("low_dx");
    if(!std::isfinite(dx))dx=out.at("high_dx");
    out["donor_axis_estimate_x"]=nx+dx;
    // Top view without head. Locate the crown of the garment across seven
    // parallel strips and measure whether it sits in front of the throat.
    // A flat shoulder line has no strong peak. Use the center of the plateau.
    vector<float> peakX,peakY,shoulderY;
    for(int j=-11;j<=11;++j) {
        if(std::abs(j)>3&&std::abs(j)<8)continue;
        float z=.5f*j+.013f,high=-1e4f;
        float y[65];
        for(int i=0;i<65;++i){
            float x=.25f*i-6.013f;
            y[i]=112-cloth.hit({x,112,z},{0,-1,0},22);
            high=std::max(high,y[i]);
        }
        if(high<91)continue;
        if(std::abs(j)>3){shoulderY.push_back(high);continue;}
        vector<float> crest;
        for(int i=0;i<65;++i)if(y[i]>=high-.20f)crest.push_back(.25f*i-6.013f);
        peakX.push_back(median(crest));peakY.push_back(high);
    }
    float cx=peakX.size()>=4?median(peakX):missing;
    out["collar_crest_x"]=cx;out["collar_crest_y"]=median(peakY);
    out["crest_ahead_neck"]=cx-nx;out["crest_ahead_donor"]=cx-(nx+dx);
    out["crest_above_sides"]=median(peakY)-median(shoulderY);
    // Orthographic front z-buffer. A shallow depression in the lining
    // is different from an empty ray through the assembled outfit and body.
    constexpr int H=49,W=49,M=W/2;
    float g[H][W],skin[H][W];
    vector<float> widths,heights,visibleY,lead;
    float hiddenDepth=missing,seenDepth=missing;
    int open=0,closed=0,exposed=0;
    for(int i=0;i<H;++i) {
        float y=93.013f+.25f*i;
        for(int j=0;j<W;++j) {
            float z=.25f*(j-M)+.013f;
            g[i][j]=front(cloth,y,z);
            float a=front(body,y,z),b=front(face,y,z);
            skin[i][j]=std::fmax(a,b);
        }
        vector<float> mid,left,right;
        int showing=0;
        for(int j=-3;j<=3;++j) {
            float x=g[i][M+j],s=skin[i][M+j];
            if(!std::isfinite(x))continue;
            mid.push_back(x);
            if(!std::isfinite(s)||x>s+.015f)++showing;
        }
        for(int k=10;k<=18;++k) {
            if(std::isfinite(g[i][M-k]))left.push_back(g[i][M-k]);
            if(std::isfinite(g[i][M+k]))right.push_back(g[i][M+k]);
        }
        if(mid.size()>=5) {
            float x=median(mid);
            if(showing>=5) {
                visibleY.push_back(y);
                if(y>=top-3.2f&&y<=top+2.5f)lead.push_back(x-fx);
            }
            if(left.size()>=5&&right.size()>=5&&y>=95) {
                float recess=std::max(0.f,std::min(median(left),median(right))-x);
                if(showing>=5) {
                    seenDepth=std::fmax(seenDepth,recess);
                    if(recess>.65f)++exposed;
                }else if(showing<=2)hiddenDepth=std::fmax(hiddenDepth,recess);
            }
        }
        // Width of the continuous exposed skin strip, before the projecting
        // chin begins. Limit depth so side locks and rear hair are excluded.
        if(y<95||y>top+1.5f||!std::isfinite(nx))continue;
        auto skinAt=[&](int j){
            float x=skin[i][j];
            return x>nx-1.5f&&x<=fx+1.55f&&(!std::isfinite(g[i][j])||x>g[i][j]+.015f);
        };
        if(!skinAt(M))continue;
        int l=M,r=M;
        while(l>0&&skinAt(l-1))--l;
        while(r<W-1&&skinAt(r+1))++r;
        if(r-l<8||l==0||r==W-1)continue;
        widths.push_back(.25f*(r-l+1));heights.push_back(y);
    }
    // Only enclosed, unoccluded holes in the central window are counted.
    // Require solid rays on both sides and above and below each empty sample.
    auto solid=[&](int i,int j){return std::isfinite(g[i][j])||std::isfinite(skin[i][j]);};
    for(int i=6;i<H-6;++i)for(int j=M-8;j<=M+8;++j){
        if(!solid(i-6,j)||!solid(i+6,j)||!solid(i,j-12)||!solid(i,j+12))continue;
        if(!solid(i,j))++open;else ++closed;
    }
    out["neckline_empty_area"]=open+closed>=40?open*.0625f:missing;
    out["visible_lining_recess"]=seenDepth;out["buried_lining_recess"]=hiddenDepth;
    out["visible_recess_height"]=exposed*.25f;
    out["visible_collar_y"]=visibleY.empty()?missing:visibleY.back();
    out["visible_collar_lead"]=lead.size()>=3?median(lead):missing;
    out["exposed_neck_height"]=widths.size()*.25f;
    float low=missing,high=missing;
    if(widths.size()>=6&&heights.back()-heights.front()<=.25f*widths.size()+.25f) {
        low=median({widths[0],widths[1],widths[2]});
        high=median({widths[widths.size()-1],widths[widths.size()-2],widths[widths.size()-3]});
    }
    out["exposed_neck_low_width"]=low;out["exposed_neck_high_width"]=high;
    out["exposed_neck_flare"]=high-low;
}
inline Report measure(const Mesh& body,const Mesh& face,const Mesh& outfit,Parts cfg,const Mesh* worn=nullptr) {
    if(cfg.neck<0||cfg.core<0||std::max(cfg.neck,cfg.core)>=int(body.s.size()))throw std::runtime_error("missing neck or core material");
    if(face.v.empty()||outfit.v.empty()||body.v.empty())throw std::runtime_error("missing input geometry");
    Report r;
    Band by,fy,ny,base;
    for(auto i:body.s[cfg.neck].idx)ny.add(body.v[i].p.y);
    for(const auto& v:body.v)by.add(v.p.y);
    for(const auto& v:face.v){
        fy.add(v.p.y);
        if(std::hypot(v.p.x,v.p.z)<4.75f && v.p.y>90)base.add(v.p.y);
    }
    if(!std::isfinite(ny.span())) throw std::runtime_error("empty neck");
    // Central donor floor excludes long side locks. Never substitute hair for
    // a missing socket. Positive axial distance means a possible open seam.
    r["neck_top"]=ny.hi;r["central_floor"]=std::isfinite(base.span())?base.lo:missing;
    r["axial_gap"]=r["central_floor"]-ny.hi;
    r["crown"]=fy.hi;r["standing"]=fy.hi-by.lo;
    r["head_above_neck_ratio"]=(fy.hi-ny.hi)/(fy.hi-by.lo);
    float lo=std::max(ny.lo,base.lo),hi=ny.hi;
    for(int k=0;k<2;k++) {
        Ring s=hi>lo?ring(body,cfg.neck,face,lo+(hi-lo)*(k?.60f:.25f)):Ring{missing};
        std::string tag=k?"high_":"low_";
        r[tag+"y"]=s.y;r[tag+"dx"]=s.dx;r[tag+"dz"]=s.dz;r[tag+"coverage"]=s.coverage;
        r[tag+"radial_mismatch"]=s.residual;r[tag+"neck_depth"]=s.bodyD;r[tag+"neck_width"]=s.bodyW;
        r[tag+"donor_depth"]=s.faceD;r[tag+"donor_width"]=s.faceW;
    }
    vector<float> shoulder,dressed,temple;
    for(int i=0;i<12;i++) {
        float y=90.25f+i*.45f;
        auto core=lateral(body,y,cfg.core),cloth=lateral(outfit,y),width=lateral(face,y+15.8f);
        if(std::isfinite(core.span()))shoulder.push_back(core.span());
        if(std::isfinite(cloth.span()))dressed.push_back(cloth.span());
        if(std::isfinite(width.span()))temple.push_back(width.span());
    }
    Band shoulder_span;
    for(auto j:body.s[cfg.core].idx) {
        auto v=body.v[j].p;
        if(v.y>89 && v.y<96) shoulder_span.add(v.z);
    }
    float shoulder_w=std::isfinite(shoulder_span.span()) ? shoulder_span.span() : median(shoulder);
    r["shoulder"]=shoulder_w;r["dressed_span"]=median(dressed);r["temple_span"]=median(temple);
    r["head_over_shoulder"]=median(temple)/shoulder_w;
    r["head_over_dressed"]=median(temple)/median(dressed);
    // Material visibility follows human_fit.triangles. Omit deliberately hidden core.
    // Keep the anatomical reference even when wearUnder removed its covered triangles.
    if(worn && (worn->s.size()!=body.s.size() || worn->v.size()!=body.v.size()))
        throw std::runtime_error("under-body mask does not match the reference");
    Mesh visible=worn?*worn:body,neck=body;
    for(int i=0;i<int(body.s.size());i++) {
        if(!worn && cfg.coverCore && (i==cfg.core||i==cfg.wrap||(i==cfg.throat&&!cfg.showThroat)))visible.s[i].idx.clear();
        if(i!=cfg.neck)neck.s[i].idx.clear();
    }
    Bvh cb(outfit),fb(face),nb(neck),vb(visible);
    neckline(r,cb,fb,vb,nb,ny.hi);
    Hits upper,torso,legs,collar,head,front,join,chin;
    Band chinY;
    auto clothSkin=[&](V3 p){
        if(p.y>=95 && std::hypot(p.x,p.z)<7)collar.add(p);
        else if(p.y>=86)upper.add(p);
        else if(p.y>=46)torso.add(p);
        else legs.add(p);
    };
    auto clothHead=[&](V3 p){head.add(p);if(p.x>2&&p.y>99.5f&&std::abs(p.z)<5.5f)front.add(p);
        if(p.x>4&&p.y>100&&std::abs(p.z)<5.5f){chin.add(p);chinY.add(p.y);}};
    auto socket=[&](V3 p){join.add(p);};
    crossings(visible,cb,by.lo,by.hi,clothSkin);crossings(outfit,vb,by.lo,by.hi,clothSkin);
    crossings(face,cb,fy.lo,fy.hi,clothHead);crossings(outfit,fb,fy.lo,fy.hi,clothHead);
    crossings(face,nb,ny.lo,ny.hi,socket);crossings(neck,fb,ny.lo,ny.hi,socket);
    r["cloth_chin_cells"]=chin.size();r["chin_crossing_y"]=chin.cells.empty()?missing:chinY.hi;
    r["sampled_separation"]=join.cells.empty()?sampleDist(neck,face):0;
    r["socket_cells"]=join.size();r["cloth_head_cells"]=head.size();r["cloth_front_cells"]=front.size();
    r["cloth_neck_cells"]=collar.size();r["cloth_shoulder_cells"]=upper.size();
    r["cloth_torso_arm_cells"]=torso.size();r["cloth_lower_cells"]=legs.size();
    // Axial gap alone can miss a sideways floating socket. Sample the nearest donor
    // surface vertically above the body rim inside its footprint.
    vector<float> vertical;
    for(int i=-5;i<=5;i++)for(int j=-5;j<=5;j++){
        V3 o{i*.45f,ny.hi+12,j*.45f};
        float a=nb.hit(o,{0,-1,0},20);
        if(a>=20)continue;
        V3 q{o.x,ny.lo-9,o.z};
        float b=fb.hit(q,{0,1,0},30);
        if(b<30 && q.y+b<ny.hi+5 && q.y+b>ny.lo-3)vertical.push_back(q.y+b-(o.y-a));
    }
    r["paired_columns"]=float(vertical.size());
    r["gap_min"]=vertical.empty()?missing:*std::min_element(vertical.begin(),vertical.end());
    r["column_gap_median"]=median(vertical);
    return r;
}
} // namespace socketfit
