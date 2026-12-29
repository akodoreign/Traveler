// Kamen's buried shops. Run once on the original border produced by the terrain baker.
// cl /std:c++20 /EHsc /O2 /fp:fast /arch:AVX2 market_terrace.cpp
// market_terrace original/bdr_M364.mdl native_environment/bdr_M364.mdl
#include "nature_paint.h"

// Blend into the vault beside the shop wall. The street and the cavern's outer
// silhouette are untouched, and the continuous floor underneath remains visible.
static void cutBack(Mesh& m) {
    constexpr float shops[][4] = {
        {22.45f, 30.65f, 15.1f, 22.85f},  // bell forge
        {31.56f, 39.95f, 14.0f, 21.33f},  // workshop
        {38.82f, 43.58f, 15.6f, 21.97f},  // masks
        {42.7f,  51.2f,  14.0f, 21.85f},  // teashop
        {52.64f, 58.76f, 16.8f, 23.26f},  // porch
        {60.38f, 61.58f, 15.3f, 17.81f},  // hanging banner
        {62.63f, 65.86f, 19.2f, 23.55f},  // shrine
    };
    vector<bool> moved(m.v.size(),false);
    for (auto i : m.s[0].idx) {
        V3& p = m.v[i].p;
        if (moved[i] || p.y <= 1.91f) continue;
        float influence = 0;
        for (auto& b : shops) {
            float x = std::max({0.f, b[0]-p.x, p.x-b[1]});
            float z = std::max({0.f, b[2]-p.z, p.z-b[3]});
            influence = std::max(influence, smooth(.97f,0.f,std::sqrt(x*x + z*z)));
        }
        if (influence > 0) {
            p.y = mixf(p.y,1.91f,influence);
            moved[i] = true;
        }
    }
    vector<V3> normals(m.v.size());
    vector<bool> touched = moved;
    auto& f = m.s[0].idx;
    for (size_t i=0; i<f.size(); i+=3) {
        uint32_t a=f[i], b=f[i+1], c=f[i+2];
        auto& v = m.v;
        V3 n = cross(v[b].p-v[a].p,v[c].p-v[a].p);
        for (auto j : {a,b,c}) {
            normals[j] = normals[j] + n;
            if (moved[a] || moved[b] || moved[c]) touched[j] = true;
        }
    }
    for (size_t i=0; i<m.v.size(); ++i)
        if (touched[i]) m.v[i].n = unit(normals[i],m.v[i].n);
}

// Octagonal timber, metal bindings and dressed stone. Reuse the warm, fine-grain
// paving material and its existing draw call. Keep the entire frame in the bounds.
static void beam(Mesh& m, V3 a, V3 b, float r, V3 tint) {
    V3 axis=unit(b-a), u=unit(cross(axis,std::abs(axis.y)>.95f ? V3{1,0,0} : V3{0,1,0}));
    V3 v=cross(axis,u);
    auto& f=m.s[1].idx;
    auto vert=[&](V3 p, V3 n, float x, float y){
        Vert q{};
        q.p=p; q.n=n;
        q.uv[0]=.12f+x*.18f; q.uv[1]=.2f+y*.16f;
        for (int i=0; i<3; ++i) q.c[i]=tint[i];
        m.v.push_back(q);
    };
    auto radial=[&](int i){
        float angle=(i+.5f)*PI_/4;
        return (u*std::cos(angle)+v*std::sin(angle))*r;
    };
    for (int i=0; i<8; i++) {
        V3 p=radial(i), q=radial(i+1), n=unit(p+q);
        uint32_t k=(uint32_t)m.v.size();
        vert(a+p,n,0,0); vert(a+q,n,r,0);
        vert(b+q,n,r,len(b-a)); vert(b+p,n,0,len(b-a));
        f.insert(f.end(),{k,k+1,k+2,k,k+2,k+3});
    }
    for (int j=0; j<2; j++) {
        uint32_t k=(uint32_t)m.v.size();
        for (int i=0; i<8; i++) {
            V3 p=radial(j?i:-i);
            vert((j?b:a)+p,axis*(j?1.f:-1.f),dot(p,u),dot(p,v));
        }
        for (unsigned i=2; i<8; i++) f.insert(f.end(),{k,k+i-1,k+i});
    }
}
static const V3 lacquer{.35f,.21f,.19f}, bronze{.96f,.77f,.48f}, stone{.66f,.58f,.6f};

static void hanger(Mesh& m, float x, float z, float back) {
    auto column=[&](float bottom, float top, float radius, V3 tint) {
        beam(m,{x,bottom,back},{x,top,back},radius,tint);
    };
    // Footings occupy solid cliff cells behind the road.
    column(1.94f,2.19f,.209f,stone);
    column(2.19f,2.29f,.16f,stone);
    column(2.28f,6.21f,.096f,lacquer);
    column(2.28f,2.39f,.109f,bronze);
    column(5.32f,5.39f,.109f,bronze);
    column(6.17f,6.245f,.116f,bronze);
    beam(m,{x,6.07f,z-.095f},{x,6.07f,back+.23f},.082f,lacquer);
    beam(m,{x,5.44f,back},{x,6.07f,back-.65f},.052f,lacquer);
    beam(m,{x-.393f,6.045f,z},{x+.393f,6.045f,z},.049f,lacquer);
    for (float sign: {-1.f,1.f})
        beam(m,{x+sign*.334f,6.045f,z},{x+sign*.386f,6.045f,z},.062f,bronze);
}
// Join the tiled street to the six thresholds. Match the original paving UVs,
// leaving a thin lip above the coarse cave substrate.
static void apron(Mesh& m, float left, float right, float front, float rear) {
    uint32_t k=(uint32_t)m.v.size();
    for (float x: {left,right})
        for (float z: {front,rear}) {
            Vert v{};
            v.p={x,2.03125f,z}; v.n={0,1,0};
            v.uv[0]=x/2.6f; v.uv[1]=1-z/2.6f;
            v.c[0]=.94f; v.c[1]=.91f; v.c[2]=.89f;
            m.v.push_back(v);
        }
    m.s[1].idx.insert(m.s[1].idx.end(),{k,k+1,k+3,k,k+3,k+2});
}
// Low counters in the two solid alcoves. The small masks used to sit on the
// walking lane with the display faces turned away from their merchants.
static void counter(Mesh& m, float x, float z, float width, float drop=0.f) {
    float edge=width*.5f;
    for (float sign: {-1.f,1.f}) {
        for (float side: {-1.f,1.f}) {
            float px=x+sign*(edge-.14f), pz=z+side*.205f;
            beam(m,{px,2.01f,pz},{px,2.76f-drop,pz},.06f,lacquer);
            beam(m,{px,2.04f,pz},{px,2.11f,pz},.067f,bronze);
        }
        beam(m,{x-edge+.09f,2.53f-drop,z+sign*.21f},{x+edge-.09f,2.53f-drop,z+sign*.21f},.055f,lacquer);
    }
    beam(m,{x-edge,2.697f-drop,z-.29f},{x+edge,2.697f-drop,z-.29f},.036f,bronze);
    for (int i=-2; i<=2; ++i) {
        float p=z+.12f*i;
        beam(m,{x-edge,2.698f-drop,p},{x+edge,2.698f-drop,p},.082f,{.53f,.33f,.24f});
    }
}
int main(int argc,char** argv) {
    if (argc!=3) return 2;
    Mesh m=load(argv[1]);
    if (m.v.size()!=11373 || m.s.size()!=2 || m.s[0].idx.size()!=20707*3 ||
        m.s[1].idx.size()!=682*3 || m.uvdim!=2 || m.tangents)
        throw std::runtime_error("Expected the unmodified M364 border");
    cutBack(m);
    apron(m,23.5f,30.5f,14.9f,22.55f);
    apron(m,31.9f,33.6f,15.35f,18.95f);
    apron(m,33.6f,50.1f,13.6f,21.68f);
    apron(m,52.83f,58.72f,17.65f,22.9f);
    apron(m,62.25f,65.84f,17.94f,23.14f);
    counter(m,41.25f,19.54f,2.74f);
    counter(m,48.75f,14.48f,1.82f,.13f);
    hanger(m,23.f,14.80f,16.83f);
    hanger(m,32.25f,17.30f,18.24f);
    hanger(m,50.5f,16.80f,18.25f);
    hanger(m,61.f,15.30f,16.80f);
    beam(m,{27.25f,4.35f,18.37f},{27.25f,4.35f,19.68f},.068f,lacquer);
    beam(m,{41.25f,5.04f,18.29f},{41.25f,5.04f,19.48f},.068f,lacquer);
    save(m,argv[2],nullptr);
    return 0;
}
