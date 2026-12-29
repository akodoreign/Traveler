// Decorative meshes for both states of the tidal causeway. Static pieces only.
// No collision volumes, event data or edits to the half-metre grid.
uint32_t detail(V3 p,V3 c) {
    Vert v{};
    v.p=p;
    v.c[0]=c.x; v.c[1]=c.y; v.c[2]=c.z;
    v.uv[0]=p.x*.66f+p.y*.51f;
    v.uv[1]=-p.z*.71f+p.y*.63f;
    mesh.v.push_back(v);
    return (uint32_t)mesh.v.size()-1;
}
void strip(int slot,int start,int u,int v) {
    for(int i=0;i<v;i++) for(int j=0;j<u;j++) {
        uint32_t a=start+i*u+j,b=start+i*u+(j+1)%u;
        face(slot,a,a+u,b); face(slot,b,a+u,b+u);
    }
}
// Slanted, eroded strata. All outcrops share the same bedding angle. Dark
// intertidal algae and bands of exposed stone rise with the slope of the rock.
void crag(float x,float z,float size,float height,float phase,float floor=1.01f) {
    int first=(int)mesh.v.size(), u=size>.3f?20:9, v=size>.3f?10:4;
    for(int j=0;j<=v;j++) for(int i=0;i<u;i++) {
        float t=i*6.283185f/u,k=(float)j/v;
        float r=size*(.025f+.975f*sqrtf(1-k*k*k))*(1+.093f*sinf(3*t+phase)+.068f*sinf(7*t-2*k+phase)+.06f*sinf(k*13+phase));
        float dx=r*cosf(t),dz=r*sinf(t)*.69f;
        float h=height*k*(.96f+.11f*sinf(3*t+phase)*(1-k)+.04f*sinf(dx*7+dz*6))-.21f*dx*k;
        V3 p={x+dx+.25f*dz+.15f*h,floor+h,z+dz-.23f*dx};
        float band=.74f+.24f*sinf(p.y*25+p.x*4.2f+.7f*sinf(t*3))+.07f*cosf(p.x*9+p.z*15);
        float green=smooth(1.17f,1.48f,p.y)*smooth(1.83f,1.48f,p.y);
        V3 col=V3{.32f-.04f*green,.35f+.048f*green,.39f-.15f*green}*(band*(.52f+.48f*k));
        detail(p,col);
    }
    strip(2,first,u,v);
    for(int j=1;j<u-1;j++) face(2,first+u*v,first+u*v+j+1,first+u*v+j);
}
void shingle(float x,float z,float y,float s,float a,V3 color) {
    int first=(int)mesh.v.size();
    for(int i=0;i<6;i++) {
        float t=i*1.04719755f, h=s*.57f*sinf(t), w=s*cosf(t);
        detail({x+w*cosf(a)-h*sinf(a),y-.010f,z+w*sinf(a)+h*cosf(a)},color*.39f);
    }
    auto center=detail({x+s*.13f,y+s*.42f,z},color);
    for(int i=0;i<6;i++) face(3,first+i,center,first+(i+1)%6);
}
void stake(float x,float z,float tilt,float h) {
    // A tide gauge cut from drift cedar, painted in alternating spans.
    V3 tar{.062f,.049f,.036f}, wood{.23f,.116f,.052f}, cord{.56f,.38f,.16f};
    V3 red{.59f,.073f,.021f}, ivory{.93f,.79f,.57f};
    int first=(int)mesh.v.size(),n=0;
    auto ring=[&](float y,float r,V3 c){
        for(int j=0;j<12;j++) {
            float t=j*.523599f, q=r*(1+.049f*sinf(3*t));
            detail({x+tilt*y+q*cosf(t),y+h-1.0f,z+.025f*y+q*sinf(t)},c*(.83f+.16f*cosf(5*t)));
        }
        n++;
    };
    ring(.0f,.083f,tar); ring(.6f,.082f,tar); ring(.87f,.078f,wood);
    for(int i=0;i<5;i++) {
        auto c=i%2?ivory:red;
        ring(.875f+i*.125f,.079f,c); ring(.995f+i*.125f,.079f,c);
    }
    ring(1.501f,.078f,wood);
    for(int i=0;i<4;i++) {
        float y=1.52f+i*.04f;
        ring(y,.082f,wood); ring(y+.013f,.099f,cord); ring(y+.027f,.098f,cord);
    }
    ring(1.693f,.08f,wood); ring(1.84f,.077f,tar); ring(1.88f,.066f,tar); ring(1.885f,.002f,wood);
    strip(3,first,12,n-1);
}
void sedge(float x,float z,float y,float h,uint32_t seed) {
    Rng r(seed);
    for(int k=0;k<35;k++) {
        float angle=r.in(0,6.28f), w=r.in(.012f,.032f), height=h*r.in(.55f,1);
        V3 lean{cosf(angle),0,sinf(angle)}, width{-sinf(angle)*w,0,cosf(angle)*w};
        V3 root=V3{x,y-.042f,z}+lean*r.in(0,.20f);
        V3 c=V3{.30f,.40f,.077f}*r.in(.54f,1.1f);
        uint32_t a=0,b=0;
        for(int i=0;i<=3;i++) {
            float f=i/3.f;
            V3 v=root+(lean+V3{.43f,0,.19f})*(height*.55f*f*f)+V3{0,height*f,0};
            V3 t=c*(.24f+.74f*f)+V3{.18f,.09f,.015f}*(f*f*f);
            uint32_t l=detail(v-width*(1-.99f*f),t),q=detail(v+width*(1-.99f*f),t);
            if(i){ face(3,a,l,b); face(3,b,l,q); }
            a=l; b=q;
        }
    }
}
void decorate() {
    // Each group follows a fault in the same outcrop. The largest rocks are
    // visible at both tides. Their feet stay outside the crossing at low tide.
    Rng r(212);
    for(auto q:vector<V3>{{19.8f,.91f,5.0f},{22.7f,.49f,16.9f},{30.3f,1.25f,18.85f},
                        {33.9f,.64f,5.2f},{42.4f,1.45f,3.26f},{48.5f,.67f,16.6f},
                        {54.1f,.89f,17.3f},{56.4f,.44f,5.5f},{63.8f,.98f,3.9f},
                        {66.6f,1.18f,16.0f}}) {
        for(int i=0;i<9;i++) {
            float a=r.in(0,6.28f),sz=q.y*(i?r.in(.17f,.71f):1);
            float x=q.x+(i?cosf(a)*q.y*1.29f:0),z=q.z+(i?sinf(a)*q.y:0);
            if(distance(x,z,false)<-sz-0.15f)
                crag(x,z,sz,sz*r.in(.55f,1.43f),r.in(0,6.28f));
        }
    }
    for(int i=0;i<10;i++) {
        float x=19.4f+5.25f*i,side=i%2?-1.f:1.f,z=10;
        while(distance(x,z,false)>-.31f && z>2 && z<22) z+=.025f*side;
        stake(x,z,r.in(-.075f,.075f),r.in(1.05f,1.39f));
        for(int j=0;j<4;j++) crag(x+r.in(-.22f,.22f),z+side*r.in(.03f,.22f),r.in(.09f,.24f),r.in(.14f,.31f),x+j);
    }
    // Clumps follow the existing pines, rather than crossing either portal.
    for(auto root:vector<V3>{{14.7f,0,16.83f},{13.7f,0,5.85f},{71.23f,0,16.75f},{72.25f,0,5.8f},
                              {14.95f,0,14.42f},{70.92f,0,14.31f}}) {
        for(int i=0;i<10;i++) {
            float x=root.x+r.in(-1.04f,.96f),z=root.z+r.in(-.49f,.58f);
            sedge(x,z,1.517f,r.in(.26f,.69f),r.next());
        }
    }
    for(int i=0;i<1900;i++) {
        float x=r.in(12,74),z=r.in(1,24),d=distance(x,z,high);
        if(d<.48f||d>2.4f) continue;
        float wrack=.89f+.23f*sinf(1.16f*x+.34f*z)+.14f*sinf(1.3f*z);
        if(std::abs(d-wrack)>.21f && r.f()<.87f) continue;
        V3 tint=r.f()<.36f?V3{.95f,.87f,.78f}:V3{.25f,.19f,.13f};
        for(int j=0;j<r.n(5)+2;j++){
            float qx=x+r.in(-.20f,.20f),qz=z+r.in(-.11f,.11f);
            float depth=distance(qx,qz,high);
            if(depth>.45f) shingle(qx,qz,beachY(qx,qz,depth,high)+.003f,r.in(.023f,.091f),r.in(0,6.28f),tint*r.in(.5f,1));
        }
    }
}
