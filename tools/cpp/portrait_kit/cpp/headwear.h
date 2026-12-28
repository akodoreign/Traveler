// Cloth tied round a finished head: a headband (hachimaki), a headcloth or a face cloth (veil: over the nose, round the cheeks, tucked under the chin, tied behind), wrapped over that person's own hair and never under the skin.
#pragma once
#include "attire.h"
#include "groom.h"
namespace ring {
struct Headwear{enum Kind{None,Band,Cloth,Veil} kind=None;V3 dark{40,44,64},light{84,92,124};float front=111.25f,back=110.0f,half=.80f;};
struct Tied{
    static constexpr float X=-.2f;Model m{1};const Mesh &all,&skin;Bvh hair,bare;const Headwear& w;
    Tied(const Mesh& all,const Mesh& skin,const Headwear& w):all(all),skin(skin),hair(all),bare(skin),w(w){}
    static float ray(const Bvh& b,V3 c,V3 d){return 24-b.hit(c+d*24.f,d*-1.f,24.f);}
    float level(float az)const{return mix(w.back,w.front,.5f+.5f*cosf(az));}
    // Distance out to the hair over a ring of directions, closed over gaps between locks and softened; pressed in a little, but outside the skin.
    template<class Dir> vector<float> wrap(int C,int R,Dir dir,bool pole,int grow,int soft,float press,float gap)const{
        vector<float> h(C*(R+1)),s(h),top;parallel(R+1,[&](int j){for(int i=0;i<C;i++){auto [c,d]=dir(i,j);h[j*C+i]=ray(hair,c,d);s[j*C+i]=ray(bare,c,d);}},12);auto at=[&](vector<float>& q,int i,int j){return q[std::clamp(j,0,R)*C+(i+C)%C];};
        for(int n=0;n<grow;n++){auto q=h;for(int j=0;j<=R;j++)for(int i=0;i<C;i++)h[j*C+i]=std::max({at(q,i,j),at(q,i-1,j),at(q,i+1,j),at(q,i,j-1),at(q,i,j+1)});}
        top=h;for(int n=0;n<soft;n++){auto q=h;for(int j=0;j<=R;j++)for(int i=0;i<C;i++)h[j*C+i]=.4f*at(q,i,j)+.15f*(at(q,i-1,j)+at(q,i+1,j)+at(q,i,j-1)+at(q,i,j+1));if(pole){float a=0;for(int i=0;i<C;i++)a+=h[R*C+i]/C;for(int i=0;i<C;i++)h[R*C+i]=a;}}
        for(size_t k=0;k<h.size();k++)h[k]=std::max({h[k]-press,s[k]+gap,press<0?top[k]:0.f});return h;}     // press below 0: nothing underneath may show
    void sheet(int first,int cols,int rows,V3 in){V3 a=m.mesh.v[first+cols/2+(rows/2)*(cols+1)].p,b=m.mesh.v[first+cols/2+1+(rows/2)*(cols+1)].p,c=m.mesh.v[first+cols/2+(rows/2+1)*(cols+1)].p;m.grid(0,first,cols,rows,dot(cross(c-a,b-a),a-in)<0);}
    // a flat strip of cloth with thickness, along a path
    template<class Path,class Width> void strip(Path path,Width width,V3 face,float thick,float v0,float v1){const int N=22,S=12;unsigned first=m.count();for(int j=0;j<=N;j++){float t=float(j)/N;V3 p=path(t),T=unit(path(std::min(1.f,t+.02f))-path(std::max(0.f,t-.02f))),F=unit(face-T*dot(face,T)),Q=unit(cross(F,T));for(int i=0;i<=S;i++){float a=tau*i/S,x=cosf(a),y=sinf(a);x=sign(x)*powf(fabsf(x),.35f);m.vertex(p+Q*(x*width(t))+F*(y*thick),{mix(v0,v1,float(i)/S),mix(.56f,.98f,t)},{Hair});}}
        V3 mid=path(.5f);sheet(first,S,N,mid);}
    void knot(V3 k,float size){unsigned first=m.count();const int C=24,R=14;for(int j=0;j<=R;j++)for(int i=0;i<=C;i++){float a=tau*i/C,q=3.14159f*j/R;float g=1+.07f*sinf(3*a+4*q);m.vertex(k+V3{-.62f*sinf(q)*cosf(a)*g,.86f*cosf(q),.80f*sinf(q)*sinf(a)*g}*size,{.52f+.20f*i/C,.60f+.36f*j/R},{Hair});}sheet(first,C,R,k);
        for(float s:{-1.f,1.f}){V3 a=k+V3{-.10f,-.1f,s*.35f}*size;float L=s<0?4.4f:3.7f;strip([&](float t){return a+V3{-.95f*sinf(t*2.3f)-.25f*t,-L*t*t*.72f-L*.28f*t,s*(.55f*t+.35f*sinf(t*2.6f))};},[&](float t){return curve(t,{{0,.24f},{.25f,.52f},{.85f,.66f},{1,.60f}});},V3{-1,.35f,s*.25f},.055f,s<0?.02f:.27f,s<0?.23f:.48f);}}
    void band(){const int C=Detail<1?120:240,R=6;auto dir=[&](int i,int j){float az=tau*i/C+3.14159f;return std::make_pair(V3{X,level(az)+w.half*(2.f*j/R-1),0},V3{cosf(az),0,sinf(az)});};auto r=wrap(C,R,dir,false,4,22,.20f,.10f);
        auto rad=[&](int i,float h){float x=std::clamp((h/w.half+1)*.5f,0.f,1.f)*R;int j=std::min(R-1,int(x));return mix(r[j*C+i%C],r[(j+1)*C+i%C],x-j);};
        const int S=Detail<1?16:30;unsigned first=m.count();for(int j=0;j<=S;j++)for(int i=0;i<=C;i++){float az=tau*(i%C)/C+3.14159f,b=tau*j/S,h=sinf(b),o=cosf(b);h=sign(h)*powf(fabsf(h),.55f);o=sign(o)*powf(fabsf(o),.55f);float y=w.half*h*(1-.05f*sinf(5*az+1));
            float fold=.045f*sinf(y*8.5f+1.7f*sinf(2*az+.5f))+.03f*sinf(y*15+3*az);float R1=rad(i,y)+.13f+.13f*o+(o>0?fold*o:0);m.vertex({X+R1*cosf(az),level(az)+y,R1*sinf(az)},{.012f+.976f*i/C,.02f+.46f*j/S},{Hair});}
        // the ring is a tube: judge its outside at the outer face
        V3 a=m.mesh.v[first+C/8].p,b=m.mesh.v[first+C/8+1].p,c=m.mesh.v[first+C/8+C+1].p;m.grid(0,first,C,S,dot(cross(c-a,b-a),V3{a.x-X,0,a.z})<0);
        float back=rad(0,0)+.42f;knot({X-back,level(3.14159f),0},.78f);}
    void cloth(){const int C=Detail<1?120:240,R=Detail<1?28:48;V3 c{X,109.2f,0},top=unit(V3{-.22f,1,0});auto rim=[&](float az){return unit(V3{7.6f*cosf(az),level(az)-w.half-c.y,6.6f*sinf(az)});};auto way=[&](float az,float t){return slerp(rim(az),top,t*.995f);};
        auto r=wrap(C,R,[&](int i,int j){return std::make_pair(c,way(tau*i/C+3.14159f,float(j)/R));},true,2,40,-.10f,.16f);
        const int H=5;unsigned first=m.count();for(int j=-H;j<=R;j++)for(int i=0;i<=C;i++){float az=tau*(i%C)/C+3.14159f,t=std::max(0,j)/float(R);float k=r[std::max(0,j)*C+i%C];V3 d=way(az,t);
            // folds gather toward the knot behind; the hem is turned under
            float to=ease(.2f,1,-cosf(az)*.5f+.5f)*ease(.95f,.35f,t),fold=(.05f+.11f*to)*(.85f+sinf(9*az+5*t+1.3f*sinf(3*az)))*ease(1,.8f,t)*ease(0,.12f,t)+.05f*(1+sinf(4*az+9*t));if(Detail<1)fold=1.7f*fold+.16f*ease(.1f,.5f,t)*powf(.5f+.5f*sinf(5*az+2.2f*sinf(2*az+.6f)+3*t),3.f)*ease(1,.75f,t);float roll=.10f*bell(t-.018f,.018f);V3 p=c+d*(k+.12f+fold+roll);
            if(j<0){float q=float(-j)/H;p=c+d*(k+.12f+.10f*0-.30f*q)+V3{0,.10f*sinf(q*3.14159f)*-1+.35f*q*q,0};}m.vertex(p,{.012f+.976f*i/C,.02f+.50f*(j+H)/float(R+H)},{Hair});}
        V3 a=m.mesh.v[first+(H+R/3)*(C+1)+C/8].p,b=m.mesh.v[first+(H+R/3)*(C+1)+C/8+1].p,e=m.mesh.v[first+(H+R/3+1)*(C+1)+C/8].p;m.grid(0,first,C,R+H,dot(cross(e-a,b-a),a-c)<0);
        V3 d=way(3.14159f,.03f);knot(c+d*(r[C]+.42f),.82f);}
    void veil(){const int C=Detail<1?144:240,R=Detail<1?18:32;auto out=[&](const Bvh& b,float y,float az){return ray(b,{X,y,0},{cosf(az),0,sinf(az)});};
        // the tip of the nose, and where the chin turns under
        float nose=105,chin=99,far=0;for(float y=102.5f;y<107;y+=.05f){float r=out(bare,y,0);if(r>far){far=r;nose=y;}}{float r0=0;for(float y=nose-3.2f;y>nose-10;y-=.05f){float r=out(bare,y,0);r0=std::max(r0,r);if(r<r0-1.3f){chin=y;break;}}}
        auto hi=[&](float az){return mix(nose+1.15f,103.7f,ease(.55f,1.75f,fabsf(az)));};auto lo=[&](float az){return mix(chin-1.5f,102.5f,ease(.45f,1.80f,fabsf(az)));};
        auto turn=[&](int i){return tau*(i%C)/C-3.14159f;};auto high=[&](int i,int j){float a=turn(i);return mix(lo(a),hi(a),float(j)/R);};
        // behind the ears the tie lies on the hair: over the outermost locks and closed over the gaps between them, never through them
        vector<float> h(C*(R+1)),s(h),lie(h);parallel(C,[&](int i){float a=turn(i);for(int j=0;j<=R;j++){float y=high(i,j),b=out(bare,y,a);s[j*C+i]=b;lie[j*C+i]=std::max({b,out(hair,y,a),out(hair,y+.22f,a),out(hair,y-.22f,a)});}},12);
        {const int W=C/18;auto q=lie;for(int j=0;j<=R;j++)for(int i=0;i<C;i++)for(int e=-W;e<=W;e++)for(int g=-1;g<=1;g++)lie[j*C+i]=std::max(lie[j*C+i],q[std::clamp(j+g,0,R)*C+(i+e+C)%C]-.012f*e*e*324.f/(C*C)*64);}
        parallel(C,[&](int i){float a=turn(i),k=ease(1.35f,1.85f,fabsf(a));for(int j=0;j<=R;j++){float b=s[j*C+i];h[j*C+i]=mix(b,lie[j*C+i],k);s[j*C+i]=h[j*C+i];}   // locks in front of the cheeks hang over the cloth, behind the ears it lies on the hair
            // stretched cloth: straight from nose to chin, and from the chin back to the throat at a slant
            vector<float> q(R+1);for(int j=0;j<=R;j++)q[j]=h[j*C+i];for(int j=1;j<R;j++){float best=h[j*C+i];for(int u=0;u<j;u++)for(int v=j+1;v<=R;v++){float t=float(j-u)/(v-u);best=std::max(best,mix(h[u*C+i],h[v*C+i],t));}q[j]=mix(h[j*C+i],best,.85f);}
            for(int j=R-1;j>=0;j--)q[j]=std::max(q[j],q[j+1]-1.05f*(high(i,j+1)-high(i,j)));for(int j=0;j<=R;j++)h[j*C+i]=q[j];},12);
        auto at=[&](vector<float>& q,int i,int j){return q[std::clamp(j,0,R)*C+(i+C)%C];};
        for(int n=0;n<14;n++){auto q=h;for(int j=0;j<=R;j++)for(int i=0;i<C;i++)h[j*C+i]=std::max(s[j*C+i],.36f*at(q,i,j)+.22f*(at(q,i-1,j)+at(q,i+1,j))+.10f*(at(q,i,j-1)+at(q,i,j+1)));}
        unsigned first=m.count();const int L=2*R+2;for(int k=0;k<=L;k++){bool inner=k>R&&k<L;int j=k<=R?k:k<L?2*R+1-k:0;for(int i=0;i<=C;i++){float a=turn(i),y=high(i,j),t=float(j)/R,side=ease(.5f,1.5f,fabsf(a));
            float fold=(.035f+.10f*side)*sinf(3.2f*t*(1+side)*2+1.4f*sinf(2*a+.6f))*sinf(3.14159f*t)+.04f*sinf(7*a+5*t)*sinf(3.14159f*t);float r=h[j*C+i%C]+(inner?.05f:.20f+fold+.05f*(bell(t,.05f)+bell(1-t,.05f)));m.vertex({X+r*cosf(a),y,r*sinf(a)},{.012f+.976f*i/C,.02f+.46f*k/L},{Hair});}}
        V3 a=m.mesh.v[first+(R/2)*(C+1)+C/2].p,b=m.mesh.v[first+(R/2)*(C+1)+C/2+1].p,c=m.mesh.v[first+(R/2+1)*(C+1)+C/2].p;m.grid(0,first,C,L,dot(cross(c-a,b-a),V3{a.x-X,0,a.z})<0);
        knot({X-h[(R/2)*C]-.42f,high(0,R/2),0},.62f);}
    Ink paint(const Spot& s)const{V3 p=s.p;Ink k;float th=Attire::weave(p,58),slub=turbulence(p*3.f),wear=turbulence(p*.8f);k.color=mix(w.dark,w.light,sat(.55f+.35f*(wear-.5f)+.25f*(slub-.5f)))*(1+.09f*th);k.rough=.84f;k.height=.0045f*th+.004f*turbulence(p*24.f);
        bool main=s.uv.y<.54f;if(main&&w.kind==Headwear::Cloth){float hem=s.uv.y-.115f;k.color=k.color*(1-.22f*bell(hem,.003f));}return k;}
    void write(const Carrier& rig,const fs::path& human,const string& name,int size){
        if(w.kind==Headwear::Band)band();else if(w.kind==Headwear::Veil)veil();else cloth();(void)rig;finish(human,name,size,[&](const Spot& s){return paint(s);});}
    template<class Paint> void finish(const fs::path& human,const string& name,int size,Paint colour){auto posed=m.pose({});{Bvh solid(posed);auto ao=skylight(posed,solid,3.f);if(size){Wic io;Maps maps(size);bake(maps,posed,0,m.links,ao,colour);maps.writeSet(io,(human/"tex"/name).string());}for(size_t i=0;i<ao.size();i++)for(float& c:posed.v[i].c)c=mix(1,ao[i],.5f);}
        posed.weights=true;posed.bones={"head"};for(auto& v:posed.v){v.w={};v.w[0]={0,1.f};}auto tan=tangents(posed);save(posed,(human/(name+".mdl")).string(),&tan);}
};
}
