// The wrestler as he steps into the ring: one skin, trunks, belt, cords and leg wraps, unwrapped and painted in the round.
#pragma once
#include "face.h"
#include "skin.h"
namespace ring {
enum Part{Skin_=Limbs,HandSkin=Cloth+1,Trunks,Belt,Strip,Knot,Cord,Bead,Wrap,Vest};
struct Kit{
    const Carrier& rig;const Grid& body;const Visage& head;Model m{2};
    vector<int> chart;vector<int> slotOf;                                    // chart per vertex, slot per chart
    Kit(const Carrier& c,const Grid& b,const Visage& h):rig(c),body(b),head(h){m.mesh.bones=c.mesh.bones;m.mesh.weights=true;}
    int joint(const string& n)const{auto& b=m.mesh.bones;return int(std::find(b.begin(),b.end(),n)-b.begin());}
    unsigned put(int ch,V3 p,XY flat,Area a,float s,float t,std::array<std::pair<int,float>,4> w){auto i=m.vertex(p,flat,area(a,s,t));m.mesh.v[i].w=w;chart.push_back(ch);return i;}
    int open(int slot){slotOf.push_back(slot);return int(slotOf.size())-1;}
    using W=std::array<std::pair<int,float>,4>;
    W hip(V3 p)const{W w{};float k=.55f*ease(62.5f,68,p.y);w[0]={joint("pelvis"),1-k};w[1]={joint("spine"),k};return w;}
    // Split a closed skin into flat charts by facing, so every texel keeps nearly the same size.
    template<class Class,class Weigh> void shell(const Skin& s,int slot,Area a,Class part,Weigh weigh,int ease_=0){
        const int T=int(s.tri.size()/3);static const V3 D[6]={{1,0,0},{-1,0,0},{0,0,1},{0,0,-1},{0,1,0},{0,-1,0}};
        vector<int> tag(T);vector<V3> fn(T);
        for(int t=0;t<T;t++){V3 c=(s.p[s.tri[t*3]]+s.p[s.tri[t*3+1]]+s.p[s.tri[t*3+2]])*(1.f/3);V3 n=unit(s.n[s.tri[t*3]]+s.n[s.tri[t*3+1]]+s.n[s.tri[t*3+2]]);fn[t]=n;int b=0;for(int d=1;d<6;d++)if(dot(n,D[d])*(d>3?.86f:1)>dot(n,D[b])*(b>3?.86f:1))b=d;tag[t]=part(c)*6+b;}
        std::unordered_map<uint64_t,std::array<int,2>> edge;vector<std::array<int,3>> nb(T,{-1,-1,-1});
        for(int t=0;t<T;t++)for(int k=0;k<3;k++){uint64_t x=s.tri[t*3+k],y=s.tri[t*3+(k+1)%3];if(x>y)std::swap(x,y);auto [it,fresh]=edge.try_emplace(x<<32|y,std::array<int,2>{t,k});if(!fresh){nb[t][k]=it->second[0];nb[it->second[0]][it->second[1]]=t;}}
        for(int pass=0;pass<10;pass++){auto old=tag;for(int t=0;t<T;t++){int x=nb[t][0]<0?-1:old[nb[t][0]],y=nb[t][1]<0?-1:old[nb[t][1]],z=nb[t][2]<0?-1:old[nb[t][2]];int v=x>=0&&(x==y||x==z)?x:y>=0&&y==z?y:old[t];if(v/6==old[t]/6&&dot(fn[t],D[v%6])>.35f)tag[t]=v;}}
        auto flood=[&](vector<int>& comp,vector<int>& size){comp.assign(T,-1);size.clear();for(int t=0;t<T;t++)if(comp[t]<0){int c=int(size.size());size.push_back(0);vector<int> q{t};comp[t]=c;for(size_t i=0;i<q.size();i++){size[c]++;for(int n:nb[q[i]])if(n>=0&&comp[n]<0&&tag[n]==tag[t]){comp[n]=c;q.push_back(n);}}}};
        vector<int> comp,size;
        for(int pass=0;pass<6;pass++){flood(comp,size);bool any=false;for(int t=0;t<T;t++)if(size[comp[t]]<90)for(int n:nb[t])if(n>=0&&comp[n]!=comp[t]&&size[comp[n]]>=90&&tag[n]/6==tag[t]/6){tag[t]=tag[n];any=true;break;}if(!any)break;}
        flood(comp,size);
        vector<W> w(s.p.size());vector<uint8_t> used(s.p.size());for(auto i:s.tri)used[i]=1;
        parallel(64,[&](int t){for(size_t i=t;i<w.size();i+=64)if(used[i])w[i]=weigh(s.p[i]);},12);
        if(ease_){vector<vector<int>> ring(s.p.size());for(int t=0;t<T;t++)for(int k=0;k<3;k++)ring[s.tri[t*3+k]].push_back(s.tri[t*3+(k+1)%3]);
            for(int pass=0;pass<ease_;pass++){auto old=w;parallel(64,[&](int t){for(size_t i=t;i<w.size();i+=64){if(!used[i]||s.p[i].y>91||ring[i].empty())continue;float sum[80]{};auto add=[&](const W& q,float k){for(auto [b,x]:q)if(x>0)sum[b]+=x*k;};add(old[i],.5f);for(int n:ring[i])add(old[n],.5f/ring[i].size());W o{};float tot=0;for(auto& x:o){int b=int(std::max_element(sum,sum+80)-sum);x={b,sum[b]};tot+=sum[b];sum[b]=0;}for(auto& x:o)x.second/=tot;w[i]=o;}},12);}}
        std::map<std::pair<int,int>,unsigned> made;vector<int> ids(size.size(),-1);
        for(int t=0;t<T;t++){int c=comp[t];if(ids[c]<0)ids[c]=open(slot);V3 d=D[tag[t]%6];unsigned k[3];for(int e=0;e<3;e++){int i=s.tri[t*3+e];auto [it,fresh]=made.try_emplace({c,i},0);if(fresh){V3 p=s.p[i];XY f=fabsf(d.y)>.5f?XY{p.z,p.x}:fabsf(d.x)>.5f?XY{d.x*p.z,-p.y}:XY{-d.z*p.x,-p.y};it->second=put(ids[c],p,f,a,0,0,w[i]);m.mesh.v[it->second].n=s.n[i];}k[e]=it->second;}m.triangle(slot,k[0],k[1],k[2]);}
        printf("  shell %d: %d triangles in %zu charts\n",int(a),T,size.size());
    }
    // A tidy patch with its own flat layout. at(u,v) gives the point, sizes are in units.
    template<class At,class Weigh> void patch(int slot,Area a,int cols,int rows,float w,float h,At at,Weigh weigh,bool flip=false){int c=open(slot);unsigned first=m.count();for(int j=0;j<=rows;j++)for(int i=0;i<=cols;i++){float u=float(i)/cols,v=float(j)/rows;V3 p=at(u,v);put(c,p,{u*w,v*h},a,u,v,weigh(p));}m.grid(slot,first,cols,rows,flip);}
    // Cloth folded into a flat tube along a path.
    template<class Path,class Size,class Weigh> void tube(int slot,Area a,Path path,Size size,V3 face,int steps,int sides,Weigh weigh,float square=1){
        float L=0;for(int i=0;i<24;i++)L+=len(path((i+1)/24.f)-path(i/24.f));XY big=size(.5f);V3 last{};vector<V3> S(steps+1),N(steps+1);
        for(int j=0;j<=steps;j++){float t=float(j)/steps;V3 T=unit(path(std::min(1.f,t+.02f))-path(std::max(0.f,t-.02f))),n=unit(face-T*dot(face,T)),q=unit(cross(n,T));if(j&&dot(q,last)<0){q=q*-1;n=n*-1;}S[j]=last=q;N[j]=n;}
        int c=open(slot);unsigned first=m.count();float W=2.2f*(big.x+big.y);
        for(int j=0;j<=steps;j++)for(int i=0;i<=sides;i++){float t=float(j)/steps,u=float(i)/sides,b=tau*u;XY z=size(t);auto pw=[&](float x){return sign(x)*powf(fabsf(x),square);};V3 p=path(t)+S[j]*(z.x*pw(sinf(b)))+N[j]*(z.y*pw(cosf(b)));put(c,p,{u*W,t*L},a,u,t,weigh(p));}
        m.grid(slot,first,sides,steps);
        for(int e:{0,1}){int k=open(slot);V3 o=path(float(e));auto mid=put(k,o,{0,0},a,.5f,float(e),weigh(o));unsigned f=m.count();for(int i=0;i<=sides;i++){V3 p=m.mesh.v[first+e*steps*(sides+1)+i].p;float b=tau*i/sides;put(k,p,{big.x*sinf(b),big.y*cosf(b)},a,float(i)/sides,float(e),weigh(p));}for(int i=0;i<sides;i++)m.triangle(slot,mid,f+i,f+i+1,e==0);}
    }
    void ball(int slot,Area a,V3 c,float r,W w){int k=open(slot);unsigned f=m.count();for(int j=0;j<=8;j++)for(int i=0;i<=12;i++){float b=tau*i/12,q=3.14159f*j/8;put(k,c+V3{r*sinf(q)*cosf(b),r*cosf(q),r*sinf(q)*sinf(b)},{r*b,r*q},a,i/12.f,j/8.f,w);}m.grid(slot,f,12,8,true);}
    // Make every closed piece face outward: compare each chart with the smooth normals it was given or with its own middle.
    void wind(){auto& M=m.mesh;for(int s=0;s<2;s++){auto& idx=M.s[s].idx;std::map<int,std::pair<V3,int>> mid;for(auto i:idx){auto& q=mid[chart[i]];q.first=q.first+M.v[i].p;q.second++;}std::map<int,float> vote;
        for(size_t i=0;i<idx.size();i+=3){auto&a=M.v[idx[i]];V3 f=cross(M.v[idx[i+1]].p-a.p,M.v[idx[i+2]].p-a.p);auto& q=mid[chart[idx[i]]];V3 o=len(a.n)>.5f?a.n:a.p-q.first*(1.f/q.second);vote[chart[idx[i]]]+=dot(f,o);}
        for(size_t i=0;i<idx.size();i+=3)if(vote[chart[idx[i]]]<0)std::swap(idx[i+1],idx[i+2]);}}
    // Shelf packing at one scale per material.
    void pack(int size=4096){
        for(int slot=0;slot<2;slot++){struct Box{int c;float x0,y0,w,h;bool turn;float X,Y;};std::map<int,Box> box;
            for(unsigned i=0;i<m.count();i++)if(slotOf[chart[i]]==slot){auto& v=m.mesh.v[i];auto [it,f]=box.try_emplace(chart[i],Box{chart[i],1e9f,1e9f,-1e9f,-1e9f,false,0,0});auto& b=it->second;b.x0=std::min(b.x0,v.uv[0]);b.y0=std::min(b.y0,v.uv[1]);b.w=std::max(b.w,v.uv[0]);b.h=std::max(b.h,v.uv[1]);}
            vector<Box*> o;for(auto& [c,b]:box){b.w-=b.x0;b.h-=b.y0;b.turn=b.h>b.w;if(b.turn)std::swap(b.w,b.h);o.push_back(&b);}std::sort(o.begin(),o.end(),[](auto a,auto b){return a->h>b->h;});
            auto fit=[&](float k){float x=6,y=6,row=0;for(auto b:o){float w=b->w*k+12,h=b->h*k+12;if(x+w>size-6){x=6;y+=row;row=0;}if(x+w>size-6||y+h>size-6)return false;b->X=x+6;b->Y=y+6;x+=w;row=std::max(row,h);}return true;};
            float lo=1,hi=400;for(int i=0;i<30;i++){float k=.5f*(lo+hi);(fit(k)?lo:hi)=k;}fit(lo);printf("  slot %d: %zu charts at %.1f texels a unit\n",slot,o.size(),lo);
            for(unsigned i=0;i<m.count();i++)if(slotOf[chart[i]]==slot){auto& v=m.mesh.v[i];auto& b=box[chart[i]];float x=v.uv[0]-b.x0,y=v.uv[1]-b.y0;if(b.turn){float t=x;x=y;y=b.h-t;}v.uv[0]=(b.X+x*lo)/size;v.uv[1]=(b.Y+y*lo)/size;}
        }}
    // ---- the pieces every wrestler shares
    static float armSplit(float y){return Carrier::armSplit(y);}
    int region(V3 p)const{if(rig.isArm(p))return p.z>0?2:1;if(p.y<54)return p.z>0?4:3;return 0;}
    Grid soft(int passes)const{Grid g=*rig.torso;g.blur(passes);return g;}
    // Behind, the small of the back bends with the spine from the belt up, so the back stays one long line.
    // A heavy belly hangs from the spine, not from the hips: it swings forward and down over the belt as he leans. 0 lean, 1 big gut.
    float gut=0;bool tucked=false;                          // tucked: a flat waist, skin meeting the belt with the trunks hidden inside it
    W settle(V3 p)const{W w=head.shares(p);w=rig.isArm(p)?w:bend(p,w);return vested?follow(p,w):w;}
    // Skin under the vest moves exactly as the cloth does, or a raised arm lifts it through the cloth behind the armhole. Two centimetres outside the edge it is its own again.
    W follow(V3 p,W w)const{float k=ease(2.f,0,edge(p));if(k<=0||p.y>94)return w;k*=ease(94,91,p.y);W c=garment(p);std::map<int,float> sum;for(auto [j,x]:w)sum[j]+=x*(1-k);for(auto [j,x]:c)sum[j]+=x*k;
        W o{};float t=0;for(auto& q:o){auto best=std::max_element(sum.begin(),sum.end(),[](auto& a,auto& b){return a.second<b.second;});if(best->second<=0)break;q=*best;t+=q.second;best->second=0;}for(auto& q:o)q.second/=t;return o;}
    // Cloth over the chest and back follows the trunk alone; only the shoulder straps go with the skin they lie on.
    W garment(V3 p)const{float k=ease(90,94,p.y);W a=rig.weights(p,true);if(k>0){W b=head.shares(p);std::map<int,float> sum;for(auto [j,x]:a)sum[j]+=x*(1-k);for(auto [j,x]:b)sum[j]+=x*k;float t=0;for(auto& q:a){auto best=std::max_element(sum.begin(),sum.end(),[](auto& x,auto& y){return x.second<y.second;});q=*best;t+=q.second;best->second=0;}for(auto& q:a)q.second/=t;}
        // Cloth without sleeves hangs from the trunk alone. The little the arms still held (up to a sixth at the armhole) dragged its edge out like a wing.
        for(auto& q:a)for(const char* arm:{"upperN","upperF","foreN","foreF"})if(q.second>0&&q.first==joint(arm))q.first=joint("chest");
        std::map<int,float> one;for(auto [j,x]:a)one[j]+=x;size_t i=0;a={};for(auto [j,x]:one)if(x>0)a[i++]={j,x};return bend(p,a);}
    W bend(V3 p,W w)const{float belly=gut*ease(-3.5f,5.f,p.x)*ease(55.5f,60.5f,p.y),spine=.92f*(tucked?1.f:ease(3.f,-3.5f,p.x))*ease(61.f,72.f,p.y),k=std::max(belly,spine)*ease(87,80,p.y);if(k<=0)return w;
        std::map<int,float> sum;for(auto [b,x]:w)sum[b]+=x*(1-k);sum[joint("spine")]+=k;W o{};float t=0;for(auto& q:o){auto best=std::max_element(sum.begin(),sum.end(),[](auto& a,auto& b){return a.second<b.second;});if(best->second<=0)break;q=*best;t+=q.second;best->second=0;}for(auto& q:o)q.second/=t;return o;}
    // ---- a sleeveless ring vest, cut from the trunk's own shape. Edges are signed distances: negative is under the cloth.
    struct Cut{float hem=71.6f,front=91.6f,back=95.2f,strap=4.7f;};bool vested=false;Cut cut;
    float neckline(V3 p)const{float z=fabsf(p.z),top=mix(cut.back,cut.front,ease(-1.5f,1.5f,p.x));top+=(102-top)*sq(ease(.8f,cut.strap+.7f,z));return (p.y-top)*.72f;}
    // The hole reaches further back than forward: cloth shaped round a lowered arm stands out like a wing once the arm is lifted.
    float armhole(V3 p)const{V3 q{p.x*mix(.62f,.80f,ease(-3.f,0,p.x)),p.y,fabsf(p.z)};return -limb(q,{-.3f,98.5f,11.7f},{0,85.6f,12.0f},3.75f,4.05f);}
    float hemline(V3 p)const{return cut.hem-p.y-.6f*bell(p.x-6,4);}
    float edge(V3 p)const{return std::max({neckline(p),armhole(p),hemline(p)});}
    // The near lapel crosses over the far one: distance from the middle of the band, and whether the point lies inside the V.
    static float along(float z,float y,float az,float ay,float bz,float by){float dz=bz-az,dy=by-ay,t=sat(((z-az)*dz+(y-ay)*dy)/(dz*dz+dy*dy));return hypotf(z-az-dz*t,y-ay-dy*t);}
    float lapel(V3 p)const{if(p.x<-1.5f)return 9;return std::min(std::min(along(p.z,p.y,4.6f,98,.0f,82.5f),along(p.z,p.y,0,82.5f,-3.4f,cut.hem)),std::max(along(p.z,p.y,-4.6f,98,.0f,82.5f),0.f));}
    bool open(V3 p)const{return p.x>-1.5f&&p.y>82.5f&&fabsf(p.z)<4.6f*(p.y-82.5f)/15.5f;}
    static float ribs(float y){return mix(8.55f,9.8f,ease(91,96,y));}      // how wide the cloth may stand: the ribcage's own width, and the full shoulder on top
    void vest(){Grid t=soft(6),b=body;b.blur(4);Grid g=t;parallel(Grid::nz,[&](int k){for(int j=0;j<Grid::ny;j++)for(int i=0;i<Grid::nx;i++){V3 p=Grid::at(i,j,k);size_t a=Grid::id(i,j,k);float f=mix(t.f[a],b.f[a],ease(85.5f,89.f,p.y));
            f=smin(f,egg(p,{2.6f,84.6f,0},{4.6f,5.2f,4.6f}),2.4f);                 // cloth spans the middle of the chest
            float fold=ease(82,77,p.y)*(.055f*sinf(1.9f*p.y+1.1f*p.z+.8f*sinf(p.z*.7f)))+.05f*bell(p.y-81,3)*sinf(2.2f*p.z+.7f*p.y),e=edge(p),band=open(p)?0.f:.13f*ease(.95f,.80f,lapel(p))*ease(-2.5f,-1.f,p.x);
            f=f-.36f-fold-band-.09f*bell(e+.42f,.34f);g.f[a]=std::max({f,e,fabsf(p.z)-ribs(p.y)});}},12);g.blur(1);
        auto s=extract(g,[&](V3 p){return body(p)>-.7f;},1);shell(s,1,Area(Vest),[](V3){return 0;},[&](V3 p){return garment(p);},6);}
    // The part of a heavy belly that may swing: a share of its spine weight is kept apart in the fourth slot, still tied to the spine.
    // Nothing changes by itself; the ring script can hang that slot on a joint with a spring (see BELLY in RokuganSumai.sk). Nothing at the belt, the back or the ribs.
    float wobble=0;
    void loose(){if(wobble<=0)return;const int back=joint("spine");int n=0;for(size_t i=0;i<m.mesh.v.size();i++){auto& v=m.mesh.v[i];if(Area(m.links[i].part)!=Area(Skin_)||rig.isArm(v.p))continue;
            float k=wobble*ease(-1.5f,6.f,v.p.x)*ease(57.5f,62.5f,v.p.y)*ease(82,73,v.p.y);if(k<.02f)continue;std::map<int,float> sum;for(auto [b,x]:v.w)if(x>0)sum[b]+=x;k=std::min(k,.92f*sum[back]);if(k<.02f)continue;sum[back]-=k;
            vector<std::pair<float,int>> best;for(auto [b,x]:sum)best.push_back({x,b});std::sort(best.rbegin(),best.rend());if(best.size()>3)best.resize(3);bool kept=false;for(auto& q:best)kept|=q.second==back;if(!kept)best.back().second=back;
            float t=0;for(auto& q:best)t+=q.first;v.w={};for(size_t j=0;j<best.size();j++)v.w[j]={best[j].second,best[j].first/t*(1-k)};v.w[3]={back,k};n++;}printf("  belly that swings: %d points\n",n);}
    void flesh(){
        // Drop only the skin that truly lies under the head's own throat, a few rows inside its edge.
        Model hd{3};head.skin(hd);Mesh cover;cover.s.resize(1);cover.v.assign(hd.mesh.v.begin(),hd.mesh.v.end());const unsigned rim=(Visage::last-9)*Visage::stride;
        for(size_t i=0;i<hd.mesh.s[0].idx.size();i+=3){auto* q=&hd.mesh.s[0].idx[i];if(q[0]<rim&&q[1]<rim&&q[2]<rim)for(int k=0;k<3;k++)cover.s[0].idx.push_back(q[k]);}
        Bvh lid(cover);auto under=[&](V3 p){V3 n=unit(body.grad(p));return lid.hit(p+n*.9f,n*-1.f,1.8f)<1.8f;};
        auto s=extract(body,[&](V3 p){int r=region(p);if(r==1||r==2)return p.y>62.5f;if(p.y<19.4f||(p.y>44&&p.y<(tucked?58.6f:mix(62.f,56.5f,gut*ease(0,4,p.x)))))return false;if(p.y>100.2f)return false;if(vested&&p.y>cut.hem&&edge(p)<-1.1f&&armhole(p)<-3.2f)return false;return !(p.y>85&&fabsf(p.z)<8.5f&&under(p));},2);
        for(size_t i=0;i<s.p.size();i++){int a=region(s.p[i]);if((a==1||a==2)&&s.p[i].y<64.3f)s.p[i]=s.p[i]-s.n[i]*(.16f*ease(64.3f,63.3f,s.p[i].y));}   // the forearm's cut edge slips well under the hand: skin behind every crack
        shell(s,0,Area(Skin_),[&](V3 q){return region(q);},[&](V3 p){return settle(p);},16);loose();
        // The carrier's own hands, smoothed and a little fuller, tucked inside the wrist.
        Skin h;std::unordered_map<uint32_t,uint32_t> id;vector<W> keep;auto& src=rig.mesh.s[1].idx;
        for(size_t i=0;i<src.size();i+=3){bool in=true;for(int k=0;k<3;k++)in&=rig.mesh.v[src[i+k]].p.y<67.f;if(!in)continue;for(int k=0;k<3;k++){auto [it,f]=id.try_emplace(src[i+k],uint32_t(h.p.size()));if(f){auto& v=rig.mesh.v[src[i+k]];h.p.push_back(Carrier::open(v.p));h.n.push_back(v.n);keep.push_back(v.w);}h.tri.push_back(it->second);}}
        // The carrier's hand and wrist are two pieces with a hair's breadth between them: close it.
        {vector<size_t> rim;for(size_t i=0;i<h.p.size();i++)if(h.p[i].y>62.4f&&h.p[i].y<63.8f)rim.push_back(i);vector<char> done(h.p.size());
            for(size_t a:rim){if(done[a])continue;vector<size_t> near;V3 c{0,0,0};for(size_t b:rim)if(!done[b]){V3 d=h.p[b]-h.p[a];if(dot(d,d)<.05f*.05f){near.push_back(b);c=c+h.p[b];}}c=c*(1.f/near.size());W w=keep[a];for(size_t b:near){h.p[b]=c;keep[b]=w;done[b]=1;}}}
        // Where the two rims carry different numbers of points a hairline stays open: a strip of skin runs on behind every such edge.
        {std::map<std::array<int,3>,int> spot;vector<int> at(h.p.size());for(size_t i=0;i<h.p.size();i++)at[i]=spot.try_emplace({int(lroundf(h.p[i].x*500)),int(lroundf(h.p[i].y*500)),int(lroundf(h.p[i].z*500))},int(i)).first->second;
            std::map<std::pair<int,int>,int> seen;for(size_t t=0;t<h.tri.size();t+=3)for(int e=0;e<3;e++)seen[{at[h.tri[t+e]],at[h.tri[t+(e+1)%3]]}]++;const size_t T=h.tri.size();
            for(size_t t=0;t<T;t+=3)for(int e=0;e<3;e++){int a=h.tri[t+e],b=h.tri[t+(e+1)%3],o=h.tri[t+(e+2)%3];if(h.p[a].y<62.4f||h.p[a].y>63.8f||h.p[b].y<62.4f||h.p[b].y>63.8f||seen.count({at[b],at[a]}))continue;
                float up=.5f*(h.p[a].y+h.p[b].y)>h.p[o].y?.22f:-.22f;int c=int(h.p.size());for(int q:{a,b}){h.p.push_back(h.p[q]+V3{0,up,0});h.n.push_back(h.n[q]);keep.push_back(W(keep[q]));}for(int q:{b,a,c,b,c,c+1})h.tri.push_back(q);}}
        std::map<std::array<int,3>,V3> sum;auto key=[&](V3 p){return std::array<int,3>{int(lroundf(p.x*500)),int(lroundf(p.y*500)),int(lroundf(p.z*500))};};for(size_t i=0;i<h.tri.size();i+=3){V3 a=h.p[h.tri[i]],f=cross(h.p[h.tri[i+1]]-a,h.p[h.tri[i+2]]-a);for(int k=0;k<3;k++){auto& q=sum[key(h.p[h.tri[i+k]])];q=q+f;}}
        for(size_t i=0;i<h.p.size();i++){h.n[i]=unit(sum[key(h.p[i])]);V3 p=h.p[i]+h.n[i]*.055f;float t=ease(59.8f,63.2f,p.y);h.p[i]=mix(p,body.snap(p,mix(.05f,-.14f,ease(64.2f,65.3f,p.y)),6),t);h.n[i]=unit(mix(h.n[i],unit(body.grad(h.p[i])),t));}   // the hand covers the forearm's edge, then dives under it, lit like the forearm
        size_t n=0;std::map<std::array<int,3>,W> own;for(size_t i=0;i<h.p.size();i++)own[key(h.p[i])]=keep[i];(void)n;
        shell(h,0,Area(HandSkin),[](V3 p){return p.z>0?6:5;},[&](V3 p){return own.at(key(p));});
    }
    // Return the arms to the rig's rest position once everything is painted.
    void rest(Mesh& q)const{for(size_t i=0;i<q.v.size();i++){Area a=Area(m.links[i].part);if(a!=Area(Skin_)&&a!=Area(HandSkin))continue;auto& v=q.v[i];float k=a==Area(HandSkin)?1.f:rig.armness(v.p);if(k<=0)continue;v.n=Carrier::tilt(v.n,v.p,k);v.p=rig.close(v.p,k);}}
    void trunks(float top=63.4f,float hem=42.6f){Grid g=soft(9);parallel(Grid::nz,[&](int k){for(int j=0;j<Grid::ny;j++)for(int i=0;i<Grid::nx;i++){V3 p=Grid::at(i,j,k);float& f=g.f[Grid::id(i,j,k)];
            float a=atan2f(p.z,p.x),z=fabsf(p.z),leg=atan2f(z-5.2f,p.x),low=ease(56,46,p.y);
            float fold=low*(.075f*sinf(7*leg+.55f*p.y+1.3f*sinf(.5f*p.y+leg))+.05f*sinf(12*leg-.8f*p.y))+.08f*bell(z,3.4f)*bell(p.y-51.5f,3.2f)*sinf(2.9f*p.y+1.1f*z);(void)a;
            if(tucked)f=smin(f,egg(p,{-.3f,54,0},{4.4f,7.5f,3.2f}),1.f);        // lean thighs leave a gap: the seat closes it, and below that each leg has its own hem
            f=f-.40f-.16f*bell(p.y-hem-.45f,.55f)-fold;if(tucked)f=smax(f,std::min(.55f-z,47.2f-p.y),.4f);f=std::max({f,p.y-top+5.2f*gut*ease(-1,6,p.x),hem-p.y});}},12);g.blur(3);
        auto s=extract(g,[&](V3){return true;},2);shell(s,1,Area(Trunks),[](V3 q){return q.y<54?(q.z>0?4:3):0;},[&](V3 p){return rig.weights(p,true);},10);}
    void wraps(float top=20.4f){Grid g=soft(7);parallel(Grid::nz,[&](int k){for(int j=0;j<Grid::ny;j++)for(int i=0;i<Grid::nx;i++){V3 p=Grid::at(i,j,k);float& f=g.f[Grid::id(i,j,k)];
            float z=fabsf(p.z)-5.6f,a=atan2f(z,p.x+1);float band=.5f+.5f*sinf(tau*(p.y/1.55f+.16f*sinf(a)+.10f*a));f=f-.32f-.05f*band*ease(6,8,p.y)*ease(top-1.4f,top-2,p.y)-.17f*bell(p.y-top+.75f,.62f);f=std::max({f,p.y-top,-p.y-.02f});}},12);g.blur(2);
        auto s=extract(g,[&](V3){return true;},2);shell(s,1,Area(Wrap),[](V3 p){return p.z>0?4:3;},[&](V3 p){return rig.weights(p,true);},4);}
    // The belt: seven turns of stiff cloth, low in front under the belly, riding up over the hips.
    float lay(const Grid& g,V3 o,V3 d,float from=16)const{float s=from;while(s>1&&g(o+d*s)>0)s-=.2f;for(int i=0;i<7;i++)s-=clampf(g(o+d*s),-.4f,.4f)*(-1.f)*-1.f*.8f;return s;}
    vector<float> girth;static constexpr int GN=256;Grid waist;float beltLow=55.6f,beltHigh=63.0f;
    float beltY(float a,float t)const{float c=cosf(a);return mix(beltLow,beltHigh,t)-(1.5f+1.5f*gut)*ease(-.2f,1,c)+.5f*ease(.2f,-1,c);}
    V3 around(float a,float t,float out)const{float x=(a/tau+4)*GN,y=clampf(t,0,1)*15.99f;int i=int(floorf(x)),j=std::min(14,int(y));float f=x-i,h=y-j;auto R=[&](int p,int q){return girth[size_t(q)*GN+p%GN];};float r=mix(mix(R(i,j),R(i+1,j),f),mix(R(i,j+1),R(i+1,j+1),f),h)+out;return {-.3f+r*cosf(a),beltY(a,t),r*sinf(a)};}
    void belt(){
        waist=soft(8);parallel(Grid::nz,[&](int k){for(int j=0;j<Grid::ny;j++)for(int i=0;i<Grid::nx;i++){V3 p=Grid::at(i,j,k);float& f=waist.f[Grid::id(i,j,k)];if(vested)f=smin(f,egg(p,{-.3f,54,0},{4.4f,7.5f,3.2f}),1.f);f=std::max(f,fabsf(p.z)-11.2f);}},12);girth.assign(16*GN,0);
        auto measure=[&](int i,int j){float a=tau*i/GN;auto r=[&](int k){return lay(waist,{-.3f,beltY(a,k/15.f),0},{cosf(a),0,sinf(a)});};float own=r(j);if(gut<=0||cosf(a)<-.75f||j<3)return own;return mix(own,std::min(own,r(2)+.10f*(j-2)),gut*ease(-.75f,.0f,cosf(a)));};
        parallel(16,[&](int j){for(int i=0;i<GN;i++)girth[j*GN+i]=measure(i,j);});auto tight=girth;
        for(int pass=0;pass<40;pass++){auto o=girth;for(int j=0;j<16;j++)for(int i=0;i<GN;i++){auto g=[&](int p,int q){return o[clampf(float(q),0,15)*GN+(p+GN)%GN];};float s=.25f*(g(i-3,j)+g(i+3,j)+g(i,j-1)+g(i,j+1));girth[j*GN+i]=std::max(pass<30?o[j*GN+i]-.012f:0.f,s);}}
        for(int pass=0;pass<4;pass++){auto o=girth;for(int j=0;j<16;j++)for(int i=0;i<GN;i++){float raw=tight[j*GN+i];girth[j*GN+i]=std::max(raw,(o[j*GN+(i+2)%GN]+o[j*GN+(i+GN-2)%GN]+2*o[j*GN+i])*.25f);}}
        if(vested)for(int pass=0;pass<12;pass++){auto o=girth;for(int j=7;j<16;j++)for(int i=0;i<GN;i++){auto g=[&](int p){return o[j*GN+(p+GN)%GN];};float r=.5f*g(i)+.25f*(g(i-2)+g(i+2));girth[j*GN+i]=std::max(tight[j*GN+i]+.06f,r-.05f*ease(6,15,float(j)));}}   // narrow waists: the top turns draw in with the body
        const int R=40;patch(1,Area(Belt),GN,R,62,16,[&](float u,float v){float a=tau*u-3.14159f;
            float t=curve(v,{{0,.97f},{.10f,1.0f},{.17f,.985f},{.86f,.015f},{.93f,0},{1,.03f}}),out=curve(v,{{0,.10f},{.07f,.42f},{.15f,.80f},{.22f,.92f},{.80f,.92f},{.88f,.74f},{.95f,.38f},{1,.08f}});
            float q=t*4;out+=.10f*sqrtf(std::max(0.f,1-sq(2*(q-floorf(q))-1)))*ease(.12f,.2f,v)*ease(.9f,.82f,v)-.05f+.035f*sinf(9*a+5*t)+.02f*sinf(23*a-3*t);return around(a,t,out);},[&](V3 p){return hip(p);});
    }
    // Under the belt the strap rides on the seat of the trunks, shared evenly by both thighs.
    W seat(V3 p)const{float k=ease(55.6f,52.4f,p.y);if(k<=0)return hip(p);auto t=rig.weights({p.x,p.y,.5f},true),o=rig.weights({p.x,p.y,-.5f},true);float legs=0;int f=joint("thighF"),n=joint("thighN");for(auto& q:{t,o})for(auto [b,w]:q)if(b==f||b==n)legs+=.5f*w;legs*=k;W w{};w[0]={joint("pelvis"),1-legs};w[1]={f,.5f*legs};w[2]={n,.5f*legs};if(w[1].second>w[0].second)std::swap(w[0],w[1]);return w;}       // the writer gives the rounding to the first joint, so it must be the heaviest
    void strip(){
        const float A=tucked?.30f:mix(.50f,.02f,gut),B=-3.92f;auto spine=[&](float t){float a=mix(A,B,t);V3 o{-.2f,57.5f,0},d{cosf(a),sinf(a),0};float s=lay(waist,o,d,15);if(vested){s=std::max({s,lay(waist,o+V3{0,0,1.1f},d,15),lay(waist,o-V3{0,0,1.1f},d,15)})+.16f;if(d.y<0)s=std::min(s,(57.5f-46.9f)/-d.y);}return o+d*(s+.52f);};
        patch(1,Area(Strip),26,120,5.0f,36,[&](float u,float v){V3 p=spine(v),T=unit(spine(std::min(1.f,v+.01f))-spine(std::max(0.f,v-.01f))),N=unit(cross(V3{0,0,1},T));float w=curve(v,{{0,2.35f},{.22f,2.2f},{.45f,1.05f},{.58f,.85f},{.75f,1.25f},{1,1.7f}}),x=2*u-1;
            float pleat=.085f*sinf(x*w*7.5f),edge=-.30f*powf(fabsf(x),8.f);V3 c=p-N*0.f;float s=dot(N,p-V3{-.2f,57.5f,0})<0?-1.f:1.f;V3 q=c+V3{0,0,x*w};float drop=.028f*sq(x*w);return q+N*(s*(pleat+edge-drop+.12f));},[&](V3 p){return seat(p);});
    }
    void knot(){V3 c=around(3.14159f,.52f,1.35f);auto w=[&](V3 p){return hip(p);};auto lens=[](float a,float b){return [=](float t){float e=ease(0,.10f,t)*ease(1,.90f,t);return XY{a*(.72f+.28f*e),b*(.55f+.45f*e)};};};
        for(int s:{-1,1}){tube(1,Area(Knot),[&](float t){return c+V3{-.35f+.75f*t*t,.25f+.35f*sinf(t*2.6f)-1.75f*t*t,s*(.25f+4.7f*t)};},[&](float t){return XY{curve(t,{{0,.9f},{.35f,1.5f},{.8f,1.95f},{1,1.9f}}),curve(t,{{0,.75f},{.4f,.85f},{1,.62f}})};},V3{-1,.25f,0},22,28,w,.72f);}
        tube(1,Area(Knot),[&](float t){return c+V3{-.15f-.95f*sinf(t*3.14159f),2.95f-5.6f*t,0};},lens(1.5f,.72f),V3{-1,0,0},24,28,w,.7f);
        tube(1,Area(Knot),[&](float t){return c+V3{-.95f+.25f*t,2.0f+2.6f*t,.25f*t};},[](float t){return XY{mix(.95f,1.15f,t),mix(.5f,.40f,t)};},V3{-1,0,0},12,24,w,.7f);
    }
    // Cords lie on the lap: under the belt they hold to the hips, below it they rise with the cloth they rest on. Each cord moves as one strand,
    // and the strands fan out between the two thighs.
    W drape(V3 p,float strand,float top,float L)const{float legs=0;int F=joint("thighF"),N=joint("thighN");for(auto [b,w]:rig.weights({p.x,p.y,strand},true))if(b==F||b==N)legs+=w;legs=std::max(legs,.78f*ease(0,.62f,(top-p.y)/L))*ease(0,.16f,(top-p.y)/L);
        float f=ease(-3.4f,3.4f,strand);W w{};w[0]={joint("pelvis"),1-legs};w[1]={F,legs*f};w[2]={N,legs*(1-f)};std::sort(w.begin(),w.end(),[](auto& a,auto& b){return a.second>b.second;});return w;}
    void cords(int n=13,float spread=.60f,float length=9.2f){for(int i=0;i<n;i++){float x=2*float(i)/(n-1)-1,a=x*spread;V3 p=around(a,.06f,.72f),o{cosf(a),0,sinf(a)};float L=length*(1-.09f*x*x)+.35f*(noise(i,3)-.5f);
            auto path=[&](float t){return p+o*(.42f*ease(0,.2f,t)-.55f*t*t)+V3{.05f*sinf(t*5+i),-L*t,x*1.1f*t+.05f*sinf(t*4+2*i)};};tube(1,Area(Cord),path,[](float t){return XY{.235f+.03f*sinf(t*9),.215f};},o,26,12,[&](V3 q){return drape(q,p.z,p.y,L);});ball(1,Area(Bead),path(1.f)-V3{0,.22f,0},.34f,drape(path(1.f),p.z,p.y,L));}}
};
} // namespace ring
