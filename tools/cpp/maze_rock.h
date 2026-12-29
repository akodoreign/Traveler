// Only the authored rock columns are rebuilt. Floors, bridges, stairs, gate
// timbers, paths and other material groups keep their exact source positions.
// A shared quarter-metre lattice joins the upper shelves to every exposed wall.
static std::string maze(const Mesh& src,const std::string& field,const std::string& out) {
    std::ifstream in(field,std::ios::binary);
    int w=0,d=0,slot=0; in>>w>>d>>slot; in.get();
    if(w<1 || d<1 || w>1024 || d>1024 || slot<0 || slot>=(int)src.s.size())
        throw std::runtime_error("invalid maze field "+field);
    vector<u8> height(w*d), reachable(w*d), floor(w*d), missing(w*d);
    for(auto data:{&height,&reachable,&floor,&missing})
        if(!in.read((char*)data->data(),w*d)) throw std::runtime_error("short maze field");
    auto h=[&](int x,int z){return x<0||x>=w||z<0||z>=d ? 0 : 2*int(height[z*w+x]);};
    bool deep=false;
    for(int i=0;i<w*d;i++) deep |= height[i] && reachable[i];
    struct Node {
        V3 p, rest;
        bool cap=false, base=false, pin=false;
        vector<int> links;
    };
    vector<Node> nodes;
    std::unordered_map<int64_t,int> ids;
    vector<std::array<int,3>> faces;
    auto vertex=[&](int x,int y,int z,bool top,bool root,bool pin) {
        int64_t key=(int64_t(x)<<32)|(int64_t(y)<<16)|z;
        auto a=ids.emplace(key,(int)nodes.size());
        if(a.second) {
            V3 p={.25f*x,.25f*y+.019f,.25f*z};
            nodes.push_back({p,p});
        }
        auto& n=nodes[a.first->second]; n.cap|=top; n.base|=root;
        n.pin|=pin || x==0||z==0||x==w*2||z==d*2;
        return a.first->second;
    };
    auto quad=[&](int a,int b,int c,int e) {
        faces.push_back({a,b,c}); faces.push_back({a,c,e});
        for(auto l:std::array<std::array<int,2>,4>{{{a,b},{b,c},{c,e},{e,a}}}) {
            nodes[l[0]].links.push_back(l[1]); nodes[l[1]].links.push_back(l[0]);
        }
    };
    const int dx[]={-1,0,1,0},dz[]={0,1,0,-1};
    for(int z=0;z<d;z++) for(int x=0;x<w;x++) {
        int y=h(x,z); if(!y) continue;
        bool walk=reachable[z*w+x]!=0;
        auto top=[&](int i,int j){ return vertex(2*x+i,y,2*z+j,true,false,walk&&i==1&&j==1); };
        for(int j=0;j<2;j++) for(int i=0;i<2;i++) quad(top(i,j),top(i,j+1),top(i+1,j+1),top(i+1,j));
        for(int k=0;k<4;k++){
            int X=x+dx[k],Z=z+dz[k],low=h(X,Z);
            bool toe=!low, inside=X>=0&&X<w&&Z>=0&&Z<d;
            if(toe && inside) low=std::min(y-1,2*int(floor[Z*w+X]));
            if(low>=y) continue;
            int ux=dz[k],uz=-dx[k];
            auto edge=[&](int i,int b){
                return vertex(2*x+1+dx[k]+(i-1)*ux,b,2*z+1+dz[k]+(i-1)*uz,
                              b==y,toe&&b==low,toe&&b==low);
            };
            for(int b=low;b<y;b++) for(int i=0;i<2;i++)
                quad(edge(i,b),edge(i+1,b),edge(i+1,b+1),edge(i,b+1));
        }
    }
    // Erode ledges while keeping a continuous joint at every floor. Displacement
    // is bounded so a wall can never cover the centre of a neighbouring cell.
    vector<V3> next(nodes.size());
    for(int pass=0;pass<8;pass++) {
        for(size_t k=0;k<nodes.size();k++) {
            auto& n=nodes[k]; next[k]=n.p;
            if(n.pin||n.links.empty())continue;
            V3 p{};
            for(int j:n.links)p=p+nodes[j].p;
            V3 q=n.p+(p*(1.f/n.links.size())-n.p)*.61f-n.rest;
            float radius=std::hypot(q.x,q.z);
            if(radius>.126f){q.x*=.126f/radius; q.z*=.126f/radius;}
            float down=deep && n.cap?.11f:.42f;
            q.y=clampf(q.y,-down,.11f);
            next[k]=n.rest+q;
        }
        for(size_t k=0;k<nodes.size();k++) nodes[k].p=next[k];
    }
    auto normals=[&](){
        vector<V3> sum(nodes.size());
        for(auto g:faces) {
            V3 a=nodes[g[0]].p,b=nodes[g[1]].p,c=nodes[g[2]].p;
            V3 n=cross(b-a,c-a);
            for(auto i:g) sum[i]=sum[i]+n;
        }
        for(auto& n:sum)n=unit(n);
        return sum;
    };
    auto norm=normals();
    for(size_t k=0;k<nodes.size();k++){
        auto& n=nodes[k]; if(n.pin)continue;
        V3 p=n.p;
        float dip=noise({p.x*.42f,1,p.z*.41f});
        float stratum=std::sin(10*p.y+dip*3.5f+.43f*p.x);
        float relief=.124f*noise(p*.89f)+.052f*noise(p*2.64f)+.071f*stratum;
        V3 delta=p+norm[k]*relief-n.rest;
        float r=std::hypot(delta.x,delta.z);
        if(r>.169f){delta.x*=.169f/r;delta.z*=.169f/r;}
        if(deep&&n.cap)delta.y=clampf(delta.y,-.10f,.045f);
        n.p=n.rest+delta;
    }
    norm=normals();
    Mesh o; o.uvdim=src.uvdim; o.s.resize(src.s.size());
    std::unordered_map<uint32_t,uint32_t> remap;
    for(int i=0;i<(int)src.s.size();++i) if(i!=slot) for(uint32_t v:src.s[i].idx){
        auto a=remap.emplace(v,(uint32_t)o.v.size());
        if(a.second)o.v.push_back(src.v[v]);
        o.s[i].idx.push_back(a.first->second);
    }
    // The foot of an exposed cliff fans out in a low talus apron. Restrict
    // it to 19 cm of the 25 cm half-cell so it cannot cover a walking point.
    for(size_t i=0;i<nodes.size();i++) {
        auto& a=nodes[i];
        if(!a.base || a.cap || a.p.x<=0 || a.p.z<=0 || a.p.x>=w*.5f || a.p.z>=d*.5f)continue;
        V3 outward=unit({norm[i].x,0,norm[i].z},{0,0,0});
        float foot=.135f+.055f*noise(a.p*2.4f);
        a.p=a.p+outward*foot;
        a.p.y-=.035f;
    }

    // M458's ash road bends past a 1.5 m high shelf at (42.5, 10.5).
    // The cutaway can uncover the backs of the uneven strata as detached
    // shards across the boots. Keep the six wall courses in line between
    // the foot and the lip. Only the surveyed southwest-facing bend uses
    // this section. rock_weather.py names each field after its map ID.
    if (field.substr(field.find_last_of("/\\")+1) == "M458.field") {
        constexpr int floorY=8, courses=6;
        constexpr float overhang=.075f;
        const V3 toe={-overhang,0,overhang};
        for (auto& a : nodes) {
            if (!a.base || a.cap || std::abs(a.rest.y-2.019f) > .01f) continue;
            float t=std::max(std::abs(a.rest.x-42.5f)/4.f,
                             std::abs(a.rest.z-(.58f*a.rest.x-14.32f))/1.41f);
            if (t>=1.f) continue;
            float k=clampf((1.f-t)/.5f,0.f,1.f);
            k=k*k*(3.f-2.f*k);

            // Centring on immediate neighbours rounds the 0.5 m steps
            // equally along each side, including the outside corners.
            V3 offset{};
            int count=0;
            for (int j:a.links) if (nodes[j].base) {
                offset=offset+(nodes[j].rest-a.rest);
                ++count;
            }
            if (!count) continue;
            V3 lip=a.rest+offset*(.686f/count);
            V3 foot=lip+toe;
            int64_t key=(int64_t(std::lround(4*a.rest.x))<<32) | int64_t(std::lround(4*a.rest.z));
            Node* wall[courses]={&a};
            int i=1;
            for (;i<courses;i++) {
                auto p=ids.find(key|(int64_t(floorY+i)<<16));
                if (p==ids.end()) break;
                auto& n=nodes[p->second];
                if (n.cap || n.pin) break;
                wall[i]=&n;
            }
            if (i!=courses) continue;
            auto top=ids.find(key|(int64_t(floorY+courses)<<16));
            if (top==ids.end() || !nodes[top->second].cap || nodes[top->second].pin) continue;
            V3& shoulder=nodes[top->second].p;
            shoulder.x+=.65f*k*(lip.x-shoulder.x);
            shoulder.z+=.65f*k*(lip.z-shoulder.z);
            for (int j=0;j<courses;j++) {
                auto& p=wall[j]->p;
                V3 target=foot+(shoulder-foot)*(float(j)/courses);
                p.x+=k*(target.x-p.x);
                p.z+=k*(target.z-p.z);
            }
        }
    }
    norm=normals();
    uint32_t start=(uint32_t)o.v.size();
    for(size_t k=0;k<nodes.size();k++) {
        auto& point=nodes[k]; V3 p=point.p;
        Vert v{};v.p=p;v.n=norm[k];
        // One continuous mineral projection across ledges and side faces.
        v.uv[0]=p.x*.51f+p.y*.38f;v.uv[1]=-p.z*.51f+p.y*.44f;
        float slope=clampf(norm[k].y,0,1);
        float drift=noise({.42f*p.x,1,.41f*p.z});
        float layer=.5f+.5f*std::sin(p.y*10+drift*3.5f+.43f*p.x);
        float occlusion=point.base?.44f:clampf(.81f+.24f*slope+.12f*noise(p*1.7f),.5f,1);
        float rock=.62f+.21f*layer+.21f*drift+.14f*noise(p*.81f);
        v.c[0]=rock*occlusion;v.c[1]=(.40f+.58f*rock)*occlusion;
        v.c[2]=(.48f+.54f*rock)*occlusion;
        o.v.push_back(v);
    }
    for(auto g:faces)for(auto i:g)o.s[slot].idx.push_back(start+i);
    // Restore the missing patches from the closest horizontal source triangle
    // on the same level, including its local grain direction, scale and tint.
    for(int z=0;z<d;z++)for(int x=0;x<w;x++)if(missing[z*w+x]){
        float y=.5f*floor[z*w+x]+.012f;
        float score=10000; int group=-1;
        V3 centre{.5f*x+.25f,y,.5f*z+.25f};
        Vert ref{}; float ux=0,uz=0,vx=0,vz=0;
        for(int i=0;i<(int)src.s.size();i++)if(i!=slot) {
            auto& idx=src.s[i].idx;
            for(size_t k=0;k<idx.size();k+=3) {
                auto &a=src.v[idx[k]], &b=src.v[idx[k+1]], &c=src.v[idx[k+2]];
                V3 u=b.p-a.p,v=c.p-a.p;
                float det=u.x*v.z-u.z*v.x;
                if(std::abs(det)<.001f||std::abs(u.y)+std::abs(v.y)>.025f)continue;
                float cost=len(a.p+(u+v)*(1.f/3)-centre)+std::abs(a.p.y-y)*14;
                if(cost>=score)continue;
                score=cost;group=i;ref=a;
                auto grad=[&](int l,float& gx,float& gz) {
                    float s=b.uv[l]-a.uv[l], t=c.uv[l]-a.uv[l];
                    gx=(s*v.z-t*u.z)/det;gz=(u.x*t-v.x*s)/det;
                };
                grad(0,ux,uz);grad(1,vx,vz);
            }
        }
        if(group<0)throw std::runtime_error("missing floor reference");
        uint32_t first=(uint32_t)o.v.size();
        for(int i:{0,1,3,2}){
            Vert v=ref;v.n={0,1,0};
            v.p=centre+V3{i&2?.269f:-.269f,0,i&1?.269f:-.269f};
            V3 p=v.p-ref.p;v.uv[0]+=ux*p.x+uz*p.z;v.uv[1]+=vx*p.x+vz*p.z;
            o.v.push_back(v);
        }
        for(int i:{0,1,2,0,2,3})o.s[group].idx.push_back(first+i);
    }
    save(o,out,nullptr);
    return out+"\t"+std::to_string(nodes.size())+" joined rock vertices";
}
