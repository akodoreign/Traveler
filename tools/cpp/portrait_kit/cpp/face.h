// The head engine. A wrestler supplies measured curves; the engine turns them into one skin from crown to collarbone with
// working lids, lips, jaw, eyes, ears and individually laid brows and lashes.
// Portrait units: u to the side, v down, z depth. seat() is the one place where they become the game's bind space.
#pragma once
#include "eyes.h"
#include <memory>
#include <mutex>
#include <tuple>
namespace ring {
// How much hair a head gets: 1 for the wrestlers and hosts seen close up, less for the many people of a town. Fewer strands grow a little wider, so the hair stays as dense.
inline float Detail=1;
enum Area{Face,Neck,Eye,Dark,Ear,EarBack,Mouth,Tie,Limbs,Cloth};
inline Link area(Area a,float s=0,float t=0){return {Binding(int(a)),s,t};}
struct Pt{float x,y,z;};
struct Visage {
    bool measuredPortrait=false; float submentalLift=0;
    static constexpr int side=116,cols=side*2,stride=cols+1,upper=56,lower=57,seam=108,jaw=109,chin=148,last=184;
    const Carrier& rig;const Grid& flesh;
    float sx=.01378f,sy=.01338f,sz=.01446f;                 // bind units per portrait unit
    Visage(const Carrier& c,const Grid& g):rig(c),flesh(g){}
    virtual ~Visage()=default;
    // ---- the sculpt: one set per person
    virtual float radius(float v)const=0;                   // half width of the skull and jaw
    virtual float profile(float v)const=0;                  // depth of the face plane, without the nose
    virtual float pivot(float v)const=0;
    virtual float nape(float v)const=0;
    virtual float relief(float u,float v,float a)const=0;   // everything modelled on top of the plane
    virtual float boxy(float v)const{return .82f;}
    virtual float jawRise(float ca)const{return 52*(1-sq(sat(ca)))+26*ease(.14f,-.78f,ca);}
    struct Slit{float hi,lo,open;};
    mutable std::pair<unsigned,unsigned> loose{0,0};        // vertices of hair that swings free
    float heft=0;                                          // 0 lean .. 1 Gonta: jowls along the jaw and a soft roll under the chin
    // Shape of the upper face and its bones, set before nose, chin and mouth. Portrait units, zeros are the plain face. Lids, lashes, eyeballs and brow hairs are laid on the finished surface, so they follow.
    struct Orbit{float ridge=0,high=0,arch=0,glabella=0,depth=0,slant=0,hood=0;};             // brow bone forward, brow up, its tail up, frown bone forward, eye set deeper, outer corner up, fold over the lid
    struct Bones{float wide=0,out=0,high=0,full=0,corner=0,drop=0;};                          // cheekbone sideways, forward, higher; cheek fuller (never sunken: at least -3); jaw corner wider (share) and lower
    Orbit orbit;Bones bones;
    // Between the brows the brow bone leans into the root of the nose over a centimetre. As a short step it threw one hard line of shadow from brow to brow, which read as a single eyebrow.
    // What is added is the difference between the profile there and the same profile averaged up and down; out at the sockets nothing changes.
    float rootEase(float u,float v,float a)const{float k=ease(74,30,fabsf(u))*ease(462,496,v)*ease(612,572,v);if(k<=0)return 0;float sum=0,all=0;auto at=[&](float y){return profile(y)+relief(fabsf(u)<34?u*.4f:u,y,a);};for(int i=-4;i<=4;i++){float w=5-std::abs(i);sum+=w*at(v+i*9.5f);all+=w;}
        return k*.9f*(sum/all-at(v));}
    float browAt(float t)const{return browLine(t)-orbit.high-orbit.arch*(t-.3f);}
    float eyeX=150,eyeHalf=68,eyeY=576,lidUp=17,lidLow=12,tilt=-3,eyeball=818;
    virtual Slit lids(float u)const{float t=clampf((u-eyeX)/eyeHalf,-1.f,1.f),r=sqrtf(std::max(0.f,1-t*t)),y=eyeY+(tilt-orbit.slant)*t+5*t*t;return {y-lidUp*powf(r,.82f)*(1-.12f*t),y+lidLow*r*(1+.1f*t),r};}
    virtual float globe(float u,float v)const{return eyeball-.85f*orbit.depth-.29f*(u-eyeX)-.0040f*sq(u-eyeX)-.0060f*sq(v-eyeY);}
    int lashes=64;float lash=1,liner=1,irisSize=1;          // how many lashes, how long, how heavy the lash line, size of the iris
    // Shape of nose, chin and mouth, worked in that order, each read from the person's portrait. In portrait units (1 is about a fifth of a millimetre); all zeros and ones is the plain face.
    struct Nose{float height=0,width=1,bump=0,bumpAt=.36f,root=0,tilt=0,red=.06f;};          // bridge forward, width, hump and its place (0 root .. 1 tip), depth between the brows, tip up (+) or down (-), redness
    struct Chin{float height=0,out=0,width=1,crease=0,cleft=0;};                              // longer (+), forward (+), pointed (<1) or square (>1), deeper crease under the lip, dimple
    struct Lips{float upper=0,lower=0,bow=0,pitch=0,ring=0;};                                 // fuller (+) or thinner (-) as a share, sharper cupid's bow, corners up (+) or down (-), muscle round the mouth
    Nose nose;Chin chinform;Lips lipform;
    float along(float v)const{return (v-mouthY)/195;}                                        // down the chin: 0 where the lips meet, 1 at its lowest point
    float mouthHalf=140,mouthY=898,mouthDrop=8;
    virtual float lips(float u)const{return mouthY-mouthDrop*sq(sat(u/mouthHalf))-2.f*bell(u-90,40)-lipform.pitch*ease(.35f,1.f,u/mouthHalf)*ease(mouthHalf*2.1f,mouthHalf*1.05f,u);}
    // brow: centre line, half thickness, lean of the hair
    virtual float browLine(float t)const=0;virtual float browThick(float t)const=0;float browIn=46,browOut=262;int browHairs=430;
    // Full cheeks: from cheekbone to jaw the side of the face stays round and carries its width down to the mouth and lower lip, so the front outline runs in one line to the jaw
    // and never caves in (the user's two reference photos: men .91 of the widest at mouth height and .84 at the lower lip, women .85 and .77; outline.py measures it).
    virtual float plump()const{return 0;}
    // Seen from the front, the side of the face is one curve from the cheekbone down over the chewing muscle to the jaw. It only ever turns in faster on its way down:
    // a pad added on top of it reads as a lump at the corner of the jaw (knob.py measures that). How far it comes in follows each person's own jaw.
    float outline(float y)const{float s=clampf((radius(950)/radius(630)-.709f)/.091f+bones.corner,-.25f,1.2f);
        return mix(curve(y,{{560,1},{640,.998f},{700,.980f},{740,.960f},{780,.936f},{820,.910f},{860,.880f},{900,.845f},{940,.797f},{980,.735f},{1020,.662f},{1060,.585f},{1140,.42f}}),
                   curve(y,{{560,1},{640,.998f},{700,.990f},{740,.979f},{780,.965f},{820,.949f},{860,.929f},{900,.904f},{940,.866f},{980,.813f},{1020,.747f},{1060,.670f},{1140,.50f}}),s);}
    V3 earAt{0,684,300};V3 earSize{1,1,1};
    virtual Ink paint(const Spot& s,float a,float v)const=0;
    virtual V3 iris()const{return {74,46,28};}
    float bloodshot=.45f,dry=.15f;                          // veins in the white of the eye; lips from moist (0) to chapped (1)
    Marks marks;                                           // freckles and scars, read from the portrait
    // ---- engine
    V3 seat(Pt p)const{return {(p.z-490)*sz+.17f,108.47f-(p.y-573)*sy,p.x*sx};}
    V3 shift(float x,float y,float z)const{return {z*sz,-y*sy,x*sx};}
    static float theta(int i){float s=float(i-side);return sign(s)*curve(fabsf(s),{{0,0},{12,.224f},{23,.408f},{34,.608f},{46,1.0f},{62,1.571f},{86,2.37f},{116,tau*.5f}});}
    // Lips, chin crease and brow belong to the front of the face. Carried round to the ear at the same height they show as streaks across the cheek,
    // so away from the middle the face follows softened versions of its own curves.
    struct Soft{std::once_flag once;vector<float> front,box,mid,wide;};std::shared_ptr<Soft> soft=std::make_shared<Soft>();
    float eased(const vector<float>& t,float v)const{float x=clampf(v,0,1198.9f);int i=int(x);return mix(t[i],t[i+1],x-i);}
    const Soft& calm()const{std::call_once(soft->once,[&]{auto fill=[&](vector<float>& t,float sigma,auto f){t.resize(1201);int R=int(sigma*2.6f);for(int i=0;i<=1200;i++){float s=0,w=0;for(int d=-R;d<=R;d+=3){float k=expf(-.5f*sq(d/sigma));s+=k*f(clampf(float(i+d),16,1140));w+=k;}t[i]=s/w;}};
            fill(soft->front,52,[&](float v){return profile(v);});fill(soft->box,38,[&](float v){return boxy(v);});fill(soft->mid,38,[&](float v){return pivot(v);});fill(soft->wide,30,[&](float v){return radius(v);});});return *soft;}
    virtual Pt portraitSurface(Pt p,float a,float v)const{return p;}
    Pt at(float a,float v)const{
        float ca=cosf(a),sa=sinf(a),u=fabsf(sa)*378,x=radius(v)*(1+.035f*heft*bell(v-985,70))*sa,rise=ease(740,1100,v),y=v-jawRise(ca)*rise+heft*17*bell(v-1010,58)*bell(ca-.42f,.26f),c=pivot(v),z,front=0,box=0,pad=0;
        if(ca>0){float t=along(v);y+=chinform.height*ease(.30f,1.f,t)*ease(215,70,u);x*=1+(chinform.width-1)*bell(t-.88f,.34f)*ease(225,80,u)*ease(.10f,.35f,t);}
        if(plump()>0){const Soft& S=calm();float low=ease(300,430,v),side=low*ease(mix(215.f,95.f,ease(690,800,v)),mix(335.f,215.f,ease(690,800,v)),u);
            x+=(eased(S.wide,v)-radius(v))*(1+.035f*heft*bell(v-985,70))*sa*side;c=mix(c,eased(S.mid,v),low);front=mix(profile(v),eased(S.front,v),side);box=mix(boxy(v),eased(S.box,v),low);
            float A=fabsf(a),k=ease(.50f,1.10f,A)*ease(2.15f,1.62f,A)*ease(620,740,y);if(!measuredPortrait&&k>0)x=mix(x,eased(S.wide,635)*outline(y)*(1+.035f*heft*bell(v-985,70))*sa,k);
            // the soft part of the cheek between the corner of the mouth and the jaw: broad, and gone before it reaches the outline
            if(!measuredPortrait){pad=plump()*17*bell(v-958,112)*bell(A-.70,.33)+std::max(-3.f,bones.full)*bell(v-845,88)*bell(A-.80f,.34f);x+=sign(sa)*(pad*.70f+bones.wide*bell(v-(655-bones.high),72)*bell(A-1.10f,.50f)*ease(2.f,1.6f,A));}
        }else{front=profile(v);box=boxy(v);}
        if(ca>0){
            z=c+(front-c)*powf(ca,box)+pad*.72f;z+=(relief(u,v,a)+heft*20*bell(u-290,58)*bell(v-985,58))*ease(.02f,.30f,ca);z+=rootEase(u,v,a)*ease(.02f,.30f,ca);
            auto e=lids(u);float blend=ease(eyeX-eyeHalf-30,eyeX-eyeHalf-2,u)*ease(eyeX+eyeHalf+36,eyeX+eyeHalf+4,u),gap=std::max({0.f,e.hi-v,v-e.lo});
            float rim=globe(u,v)+6.5f+5.5f*bell(v-e.hi+8,7)+4.5f*bell(v-e.lo-7,8);
            z=mix(z,rim,blend*bell(gap,v<e.hi?25.f:24.f));
        }else z=mix(c,nape(v),powf(-ca,.94f));
        float ear=ease(earAt.z-95,earAt.z-10,z)*ease(earAt.z+140,earAt.z+45,z)*ease(500,570,y)*ease(870,790,y);x-=sign(x)*13*ear;
        return measuredPortrait ? portraitSurface({x,y,z},a,v) : Pt{x,y,z};
    }
    float lane(float a,int j)const{
        float u=fabsf(sinf(a))*378;auto e=lids(u);if(cosf(a)<.3f)e={eyeY,eyeY,0};float m=cosf(a)>0?lips(u):lips(378);
        if(j<=upper)return curve(float(j),{{0,16},{1,17},{2,21},{4,34},{8,68},{18,173},{28,296},{36,396},{41,452},{47,506},{52,e.hi-17},{upper,e.hi}});
        if(j<=seam)return curve(float(j),{{lower,e.lo},{62,e.lo+20},{67,641},{76,690},{84,742},{91,780},{96,814},{100,848},{104,m-20},{seam,m}});
        return curve(float(j),{{jaw,m},{113,m+20},{118,944},{128,1000},{136,1040},{143,1075},{chin,1100}});
    }
    static XY uv(float a,float v){return {.5f+a*.153f,v/2048};}
    static float neckRow(int j){return mix(1100.f,1552.f,float(j-chin)/(last-chin));}
    // Shares of the joints: head to neck to chest by height, then the carrier's own.
    std::array<std::pair<int,float>,4> shares(V3 p)const{
        std::map<int,float> sum;float h=p.y;auto id=[&](const char* n){auto& b=rig.mesh.bones;auto i=std::find(b.begin(),b.end(),n);if(i==b.end())throw std::runtime_error(string("no joint ")+n);return int(i-b.begin());};
        float own=ease(92.4f,96.2f,h)*mix(ease(7.6f,5.4f,fabsf(p.z)),1.f,ease(96.2f,98.6f,h));
        if(own>0){float head=curve(h,{{95,0},{96,.03f},{97,.21f},{98,.43f},{99,.70f},{99.7f,.85f},{100.3f,.96f},{101,1}}),chest=curve(h,{{91,1},{92,.88f},{93,.68f},{94,.47f},{95,.25f},{96,.08f},{97,0}});
            chest=std::min(chest,1-head);sum[id("head")]+=own*head;sum[id("chest")]+=own*chest;sum[id("neck")]+=own*(1-head-chest);}
        if(own<1)for(auto [b,w]:rig.weights(p))sum[b]+=(1-own)*w;
        std::array<std::pair<int,float>,4> out{};float t=0;for(auto& o:out){auto best=std::max_element(sum.begin(),sum.end(),[](auto& a,auto& b){return a.second<b.second;});if(best==sum.end()||best->second<1e-4f)break;o=*best;t+=o.second;sum.erase(best);}
        if(t<=0)throw std::runtime_error("bare point");for(auto& o:out)o.second/=t;return out;
    }
    Movement move(float a,Pt p,float v,bool low,bool mandible)const{
        Movement o;float u=fabsf(sinf(a))*378,s=sign(p.x),f=ease(.09f,.75f,cosf(a));auto e=lids(u);float rim=low?e.lo:e.hi;
        float dy=(mix(e.hi,e.lo,.80f)-rim+(low?-1:1)*1.5f*e.open)*bell(v-rim,low?20.f:27.f);
        o.d[s<0?BlinkR:BlinkL]=shift(0,dy,globe(u,v+dy)-globe(u,v)+.16f*fabsf(dy))*f;
        float brow=bell(u-155,145)*bell(v-498,54)*ease(1,30,e.hi-v);
        o.d[Raise]=shift(s*2,-36,5)*f*brow;
        o.d[Knit]=(shift(-s*13,20,9)*bell(u-79,88)*bell(v-505,46)*ease(1,26,e.hi-v)+shift(0,low?-3.6f:3.8f,0)*e.open*bell(v-rim,28))*f;
        float corner=bell(u-mouthHalf,76)*bell(v-mouthY+8,94),cheek=bell(u-215,112)*bell(v-700,86);
        o.d[Smile]=shift(s*13*corner,-24*corner-10*cheek,-5*corner+14*cheek)*f;
        o.d[Frown]=shift(-s*4,28,-3)*f*corner;
        float split=ease(mouthHalf+2,0,u),open=ease(mouthY-4,995,v)*ease(1210,1105,v)*ease(330,95,fabsf(p.x));
        const float whole=open*ease(mouthHalf-10,mouthHalf+2,u);                          // past the corner of the mouth the skin is whole: both sides of the seam travel together
        o.d[Open]=(mandible?shift(0,50*split*bell(v-mouthY-4,88)+30*open,-9*split-12*open):shift(0,-3.2f*split*bell(v-mouthY,46)+30*whole,3*split*bell(v-mouthY,48)-12*whole))*f;
        return o;
    }
    // The end of the head's skin: a ring over collarbones, shoulders and the top of the back.
    virtual V3 hem(float a)const{float c=cosf(a),s=sinf(a),y=c>0?mix(95.6f,87.2f,powf(c,1.3f)):mix(95.6f,91.4f,powf(-c,.8f));return flesh.snap({(c>0?7.6f:6.8f)*c-.4f,y,6.3f*s},0,24);}
    // Row at which each meridian leaves the head for the neck (Codex's connected throat): at the chin in front, but high behind the jaw.
    // The jaw turns up at its corner and ends at the earlobe. Everything behind that is neck, rising to the skull behind the ear.
    virtual float leave(float a)const{return curve(fabsf(a),{{0,148},{.75f,148},{1.15f,138},{1.42f,127},{1.60f,117},{1.76f,103},{1.92f,95},{2.2f,93},{2.6f,96},{tau/2,98}});}
    // Under the jaw (the user's second reference photo): from the chin the skin runs back almost level, arched a little upward, and turns down only at the throat,
    // so the neck keeps its own space below the chin. Heavy people keep a fuller slope here, which carries their roll.
    struct Under{V3 p,c,e;float share=0,arch=0,f=0;V3 at(float s)const{if(s<share){float t=s/share;V3 o=mix(p,c,t);o.y+=arch*4*t*(1-t);return o;}return mix(c,e,(s-share)/(1-share));}};
    Under under(float a,V3 p,V3 e)const{
        Under U;U.p=p;U.e=e;U.f=ease(.30f,.72f,cosf(a))*sat(1-1.4f*heft);if(U.f<=0)return U;
        V3 to{-.6f,p.y+.30f,0};float lo=0;const int N=96;for(int i=1;i<=N;i++){float h=float(i)/N;if(flesh(mix(p,to,h))<.05f)break;lo=h;}
        U.c=mix(p,to,lo);float n=len(U.c-p);if(lo<=0||lo>=1||n<.3f){U.f=0;return U;}U.arch=.22f*sat(n/3);U.share=n/(n+len(e-U.c));return U;}
    // Every regular sheet of points a head is made of, so a light model can keep only every second row and column (thin.h).
    struct Sheet{int part;unsigned first;int cols,rows;bool flip;};mutable vector<Sheet> sheets;
    void skin(Model& m)const{
        unsigned first=m.count();const int top=78;
        auto fine=[&](float a,float j){int k=int(j);return mix(lane(a,k),lane(a,std::min(k+1,chin)),j-k);};
        vector<V3> g(size_t(last-top+1)*stride);auto G=[&](int i,int j)->V3&{return g[size_t(j-top)*stride+i];};
        auto run=[](int j){return float(j>seam?j-1:j);};auto join=[&](int i){if(leave(theta(i))<jaw)G(i,jaw)=G(i,seam);};
        auto level=[&](float s){return mix(.06f,-.07f,ease(.76f,1,s));};
        vector<Under> jawline(stride);auto hug=[&](int i,float from,float to,float s){const Under& U=jawline[i];float w=ease(from,to,s);return U.f>0?mix(w,ease(U.share*.92f,U.share+.10f,s),U.f):w;};
        parallel(stride,[&](int i){float a=theta(i),js=leave(a);V3 p=seat(at(a,fine(a,js))),t=unit(p-seat(at(a,fine(a,js-1.5f)))),e=hem(a),n=unit(flesh.grad(e)),down=unit(V3{cosf(a)*.5f,-1,sinf(a)*.5f});down=unit(down-n*dot(n,down));
            float d=len(e-p);V3 q=p+t*(d*.12f),r=e-down*(d*.42f);const Under U=under(a,p,e);jawline[i]=U;
            for(int j=top;j<=last;j++){if(j<=js){G(i,j)=seat(at(a,lane(a,j)));continue;}float s=js<seam?(run(j)-js)/(run(last)-js):(j-js)/(last-js),k=1-s;V3 b=p*(k*k*k)+q*(3*k*k*s)+r*(3*k*s*s)+e*(s*s*s);if(U.f>0)b=mix(b,U.at(s),U.f);G(i,j)=mix(b,flesh.snap(b,level(s),12),hug(i,.02f,.34f,s));}},12);
        // Where the front of the face meets the back of the skull, at the corner of the jaw, the two shapes meet in an edge: round it off.
        if(plump()>0)for(int pass=0;pass<40;pass++){auto old=g;auto O=[&](int i,int j){return old[size_t(j-top)*stride+(i+cols)%cols];};
            parallel(cols,[&](int i){float a=fabsf(theta(i)),side=ease(1.02f,1.42f,a)*ease(2.02f,1.72f,a);if(side<=0)return;for(int j=top+2;j<=leave(a)&&j<last;j++){V3 b=(O(i-1,j)+O(i+1,j))*.35f+(O(i,j==jaw?seam-1:j-1)+O(i,j==seam?jaw+1:j+1))*.15f;G(i,j)=mix(O(i,j),b,.55f*side*ease(top+1,top+22,float(j)));}},12);
            for(int j=top;j<=last;j++)G(cols,j)=G(0,j);}
        for(int pass=0;pass<30;pass++){auto old=g;auto O=[&](int i,int j){return old[size_t(j-top)*stride+(i+cols)%cols];};
            parallel(cols,[&](int i){float js=leave(theta(i));for(int j=std::max(top+1,int(js)-3);j<last;j++){float s=std::max(0.f,(j-js)/(last-js));V3 b=(O(i-1,j)+O(i+1,j)+O(i,j==jaw&&js<jaw?seam-1:j-1)+O(i,j==seam&&js<jaw?jaw+1:j+1))*.25f;float w=.5f*ease(js-4,js+3,float(j))*ease(1,.9f,s);b=mix(O(i,j),b,w);G(i,j)=mix(b,flesh.snap(b,level(s),3),hug(i,.06f,.36f,s));}},12);
            for(int i=0;i<cols;i++)join(i);for(int j=top;j<=last;j++)G(cols,j)=G(0,j);}
        // Behind the jaw lies the parotid gland: it fills the hollow between jaw, earlobe and neck. Only hollows are filled, nothing is worn down.
        if(plump()>0)for(int pass=0;pass<80;pass++){auto old=g;auto O=[&](int i,int j){return old[size_t(j-top)*stride+(i+cols)%cols];};
            parallel(cols,[&](int i){float a=theta(i),A=fabsf(a),side=ease(1.15f,1.45f,A)*ease(2.45f,2.05f,A),js=leave(a);if(side<=0)return;V3 out=unit(V3{cosf(a)*.6f,-.25f,sinf(a)});
                for(int j=top+2;j<last-6;j++){float s=std::max(0.f,(j-js)/(last-js)),w=side*ease(top+1,top+20,float(j))*ease(.45f,.20f,s);if(w<=0)continue;
                    V3 b=(O(i-1,j)+O(i+1,j)+O(i,j==jaw?seam-1:j-1)+O(i,j==seam?jaw+1:j+1))*.25f,d=b-O(i,j);G(i,j)=O(i,j)+d*(w*(dot(d,out)>0?.60f:.12f));}},12);
            for(int i=0;i<cols;i++)join(i);for(int j=top;j<=last;j++)G(cols,j)=G(0,j);}
        // The end of that filling can leave a fine crease at the side of the neck: iron it out. Every pass inward is followed by one outward,
        // so creases go and the neck keeps its size.
        if(plump()>0)for(int pass=0;pass<160;pass++){auto old=g;auto O=[&](int i,int j){return old[size_t(j-top)*stride+(i+cols)%cols];};const float step=pass%2?-.53f:.50f;
            parallel(cols,[&](int i){float a=theta(i),A=fabsf(a),js=leave(a),side=ease(1.15f,1.55f,A);if(side<=0)return;
                for(int j=std::max(top+2,int(js)-2);j<last-4;j++){float s=std::max(0.f,(j-js)/(last-js)),w=side*ease(js-3,js+3,float(j))*ease(.92f,.72f,s);if(w<=0)continue;
                    V3 b=(O(i-1,j)+O(i+1,j)+O(i,j==jaw?seam-1:j-1)+O(i,j==seam?jaw+1:j+1))*.25f;G(i,j)=O(i,j)+(b-O(i,j))*(step*w);}},12);
            for(int i=0;i<cols;i++)join(i);for(int j=top;j<=last;j++)G(cols,j)=G(0,j);}
        // A slim neck meets the shoulder in a tighter bend, where rows bunch up and leave slits and streaks: even it out wider, first round, then back to size.
        if(snug){const int A0=120,A1=200;const float MU=.505f;
            for(int pass=0;pass<A0+A1;pass++){auto old=g;auto O=[&](int i,int j){return old[size_t(j-top)*stride+(i+cols)%cols];};const float step=pass<A0?.5f:pass%2?-MU:.50f;
            parallel(cols,[&](int i){float a=theta(i),A=fabsf(a),js=leave(a),side=ease(1.05f,1.40f,A);if(side<=0)return;
                for(int j=std::max(top+2,int(js)-2);j<last-2;j++){float s=std::max(0.f,(j-js)/(last-js)),w=side*ease(js-3,js+5,float(j))*ease(.98f,.86f,s);if(w<=0)continue;
                    V3 b=(O(i-1,j)+O(i+1,j)+O(i,j==jaw?seam-1:j-1)+O(i,j==seam?jaw+1:j+1))*.25f;G(i,j)=O(i,j)+(b-O(i,j))*(step*w);}},12);
            for(int i=0;i<cols;i++)join(i);for(int j=top;j<=last;j++)G(cols,j)=G(0,j);}}
        // The roll hangs between chin and throat and tucks in again above the neck.
        // It swells along the skin's own normal, so it stays round and never folds, and thins out below the jowls.
        if(heft>0){auto old=g;auto O=[&](int i,int j){return old[size_t(std::clamp(j,top,int(last))-top)*stride+(i+cols)%cols];};
            vector<V3> push(g.size());for(int i=0;i<cols;i++){float a=theta(i),js=leave(a),f=ease(-.45f,.60f,cosf(a));if(f<=0)continue;V3 out{cosf(a),-.35f,sinf(a)};
                for(int j=std::max(top+1,int(js)-4);j<last;j++){float s=(j-js)/(last-js);V3 n=unit(cross(O(i+3,j)-O(i-3,j),O(i,j+3)-O(i,j-3)));if(dot(n,out)<0)n=n*-1;push[size_t(j-top)*stride+i]=n*(heft*f*1.40f*bell(s-.17f,.095f));}}
            for(int pass=0;pass<14;pass++){auto q=push;for(int j=top+1;j<last;j++)for(int i=0;i<cols;i++){auto P=[&](int x,int y){return q[size_t(y-top)*stride+(x+cols)%cols];};push[size_t(j-top)*stride+i]=P(i,j)*.4f+(P(i-1,j)+P(i+1,j)+P(i,j-1)+P(i,j+1))*.15f;}}
            for(int j=top;j<=last;j++){for(int i=0;i<cols;i++)G(i,j)=O(i,j)+push[size_t(j-top)*stride+i];}for(int i=0;i<cols;i++)join(i);for(int j=top;j<=last;j++)G(cols,j)=G(0,j);
            for(int pass=0;pass<8;pass++){auto o=g;auto Q=[&](int i,int j){return o[size_t(j-top)*stride+(i+cols)%cols];};for(int i=0;i<cols;i++){float a=theta(i),js=leave(a),f=ease(-.45f,.2f,cosf(a));for(int j=int(js)+1;j<last-8;j++){float s=(j-js)/(last-js);G(i,j)=mix(Q(i,j),(Q(i-1,j)+Q(i+1,j)+Q(i,j-1)+Q(i,j+1))*.25f,.6f*f*ease(.75f,.5f,s));}join(i);}for(int j=top;j<=last;j++)G(cols,j)=G(0,j);}}
        if(measuredPortrait){
            for(int pass=0;pass<54;pass++){
                auto prev=g;
                auto atRow=[&](int i,int j){return prev[size_t(j-top)*stride+(i+cols)%cols];};
                for(int i=0;i<cols;i++){
                    float a=fabsf(theta(i)), w=ease(.40f,.61f,a)*ease(1.77f,1.43f,a);
                    if(!w)continue;
                    for(int j=seam-16;j<=jaw+16;j++){
                        if(j==jaw)continue;
                        auto avg=(atRow(i-1,j)+atRow(i+1,j)+atRow(i,j==jaw+1?seam:j-1)+atRow(i,j==seam?jaw+1:j+1))*.25f;
                        G(i,j)=mix(atRow(i,j),avg,.60f*w*ease(16,5,fabsf(float(j-seam))));
                    }
                    G(i,jaw)=G(i,seam);
                }
            }
        }
        if(submentalLift>0){
            const float tip=seat(at(0,1100)).x;
            const float ear=(earAt.z-490)*sz+.17f;
            const float eye=seat(at(0,eyeY)).y, span=eye-seat(at(0,1100)).y;
            for(int i=0;i<cols;i++){
                for(int j=jaw+1;j<last;j++){
                    auto& b=G(i,j);
                    float t=(eye-b.y)/span;
                    float zoneZ=ease(ear-1.5f,tip-2.4f,b.x)*ease(tip-.6f,tip-1.8f,b.x);
                    float zoneY=ease(.78f,1.02f,t)*ease(1.28f,1.08f,t);
                    b.y=b.y+submentalLift*zoneZ*zoneY;
                }
            }
        }
        // Round the angle of the jaw into the padded lower cheek.
        // Relax across the junction with the underside, leaving lip seams,
        // attachment ring and the bottom two thirds of the neck fixed.
        if(measuredPortrait){
            for(int pass=0;pass<124;pass++){
                auto prev=g;
                auto sample=[&](int i,int j){return prev[size_t(j-top)*stride+(i+cols)%cols];};
                for(int i=0;i<cols;i++){
                    float a=fabsf(theta(i)),side=ease(.18f,.78f,a);
                    for(int j=jaw+1;j<chin+13;j++){
                        float k=ease(1.95f,1.34f,a)*ease(chin+13,chin+4,float(j));
                        k*=mix(ease(131,145,float(j)),ease(117,132,float(j)),side);
                        if(k<=0)continue;
                        V3 avg=(sample(i-1,j)+sample(i+1,j)+sample(i,j-1)+sample(i,j+1))*.25f;
                        G(i,j)=mix(sample(i,j),avg,.68f*k);
                    }
                }
                for(int j=top;j<=last;j++)G(cols,j)=G(0,j);
            }
        }
        for(int j=0;j<=last;j++)for(int i=0;i<=cols;i++){float a=theta(i),v=j<=chin?lane(a,j):neckRow(j);bool neck=j>leave(a);auto p=at(a,std::min(v,1100.f));auto o=j<=chin?move(a,p,v,j>=lower,j>=jaw):Movement{};
            m.vertex(j>=top?G(i,j):seat(p),uv(a,v),area(neck?Neck:Face,a,v),o);}
        for(int i=0;i<=cols;i++){auto fade=m.motion[first+chin*stride+i];for(int j=chin+1;j<chin+9;j++)for(int c=0;c<Count;c++)m.motion[first+j*stride+i].d[c]=fade.d[c]*ease(9,0,float(j-chin));}
        for(int j=0;j<last;j++)if(j!=seam&&j!=upper)for(int i=0;i<cols;i++){unsigned a=first+j*stride+i;m.bridge(0,a,a+1,a+stride,a+stride+1);}
    }
    // The mouth's lining stays behind the skin of even the narrowest jaw.
    bool snug=false;
    float cavity(float x,float v)const{float z=1e9f;if(snug)for(float d:{0.f,30.f,60.f}){float r=radius(v+d),s=clampf(x/r,-1,1);z=std::min(z,at(asinf(s),v+d).z-12);}return z;}
    void features(Model& m)const{
        for(int s:{-1,1}){
            unsigned first=m.count();
            for(int j=0;j<=28;j++)for(int i=0;i<=68;i++){float t=i/68.f,f=j/28.f,u=eyeX+(2*t-1)*(eyeHalf+8);auto e=lids(u);float v=mix(e.hi-6,e.lo+6,f);
                auto spot=[&](float du){float q=u+du,k=radius(v)/378;return seat({s*q*k,v,globe(q,v)});};V3 p=spot(0);Movement o;o.d[s<0?BlinkR:BlinkL]={-.012f,0,0};
                for(int d:{-1,1}){float dx=d*s*17.f*(1-sq(t*2-1))*(1-.5f*sq(2*f-1));o.d[d<0?LookL:LookR]=spot(dx)-p;}
                m.vertex(p,{(s<0?.304f:.535f)+t*.20f,.82f+f*.128f},area(Eye),o);}
            m.grid(2,first,68,28,s<0);sheets.push_back({2,first,68,28,s<0});
            for(bool top:{true,false}){first=m.count();
                for(int j=0;j<=4;j++)for(int i=0;i<=64;i++){float t=i/64.f,f=j/4.f,u=eyeX+(2*t-1)*eyeHalf*.995f,a=s*asinf(u/378);auto e=lids(u);float v=top?e.hi:e.lo;auto p=at(a,v);auto o=move(a,p,v,!top,false);
                    p.y+=(top?-6.f*liner:2.6f)*bell(t-.6f,.55f)*(f-.13f);p.z+=1.2f+f*3.6f-(top?0:f*6);m.vertex(seat(p),{.252f+.01f*f,.85f+f*.1f},area(Dark),o,top?V3{.8f,.8f,.8f}:V3{1,1,1});}
                m.grid(2,first,64,4,(s<0)!=top);sheets.push_back({2,first,64,4,(s<0)!=top});}
        }
        unsigned first=m.count();
        for(int j=0;j<=17;j++)for(int i=0;i<=64;i++){float t=i/64.f,f=j/17.f,x=(2*t-1)*(mouthHalf+8),v=mouthY-24+(measuredPortrait?99:122)*f,z=std::min(profile(mouthY)-26-84*sq(x/152)-(measuredPortrait?65:20)*f,cavity(x,v)),corner=bell(fabsf(x)-mouthHalf,72);Movement o;
            o.d[Smile]=shift(sign(x)*13,-24,-5)*corner;o.d[Frown]=shift(-sign(x)*4,28,-3)*corner;m.vertex(seat({x,v,z}),{.754f+t*.224f,.83f+f*.14f},area(Mouth),o);}
        m.grid(2,first,64,17);sheets.push_back({2,first,64,17,false});
    }
    // Ears carry no controls, so they come after everything that moves.
    void ears(Model& m)const{
        for(int s:{-1,1}){unsigned first;
            // outer ear
            first=m.count();V3 E=earAt;float R=radius(E.y)*.985f;
            auto ear=[&](float r,float b){float u=r*cosf(b),v=r*sinf(b);                                  // u: toward the face, v: down
                float helix=bell(r-.86f,.11f)*ease(.95f,.35f,v+.35f*u),anti=bell(r-.56f-.05f*sinf(2*b),.105f)*ease(.75f,.25f,v)*ease(.55f,.05f,u),fork=bell(v+.36f+.30f*u,.10f)*ease(-.42f,-.1f,u)*ease(.52f,.2f,u);
                float bowl=bell(u-.16f,.33f)*bell(v-.06f,.33f),trag=bell(u-.60f,.15f)*bell(v-.05f,.19f),lobe=bell(v-.76f,.27f)*bell(u-.12f,.42f),groove=bell(r-.71f,.075f)*ease(.6f,.1f,v)*ease(.7f,.2f,u);
                float h=22*helix+17*anti+11*fork+13*lobe+27*trag-27*bowl-11*groove-20*ease(.9f,1,r);
                float flare=30-40*u-10*v;                                                                    // the back of the ear stands away
                return Pt{s*(R+(flare+h)*earSize.x),E.y+(152*v-14*u-10*bell(v+.8f,.4f)*u)*earSize.y,E.z+(94*u*(1+.10f*bell(v+.45f,.5f)-.22f*ease(.3f,1,v))+34*v*.9f)*earSize.z};};
            for(int j=0;j<=32;j++)for(int i=0;i<=72;i++){float r=.002f+.998f*j/32.f,b=tau*i/72;m.vertex(seat(ear(r,b)),{.125f+.097f*r*cosf(b),.881f+.091f*r*sinf(b)},area(Ear,r*cosf(b),r*sinf(b)));}
            m.grid(0,first,72,32,s<0);sheets.push_back({0,first,72,32,s<0});unsigned old=first;first=m.count();V3 in=seat({s*(R-75),E.y+12,E.z+38});
            for(int j=0;j<=8;j++)for(int i=0;i<=72;i++){float t=j/8.f;V3 q=mix(m.mesh.v[old+32*73+i].p,in,t);q.x-=.09f*sinf(t*3.14159f);q.z+=s*.05f*sinf(t*3.14159f);m.vertex(q,{.125f+.088f*sinf(i*tau/72),.982f+.012f*t},area(EarBack));}
            m.grid(0,first,72,8,s<0);sheets.push_back({0,first,72,8,s<0});
        }
    }
    // Every brow hair and lash is laid on the moving skin and follows the same controls.
    virtual void whiskers(Model&)const{}
    // The game draws only the front of a surface, so each flat hair is wound to face away from the head, whichever way it was combed.
    mutable int facing[2]={0,0};
    // The game draws only fronts, so every piece of a strand must face out, also where the strand twists: each piece gets its own winding.
    void outward(Model& m,unsigned first,int n)const{auto P=[&](int i){return m.mesh.v[first+i].p;};
        for(int j=0;j<n;j++){V3 a=cross(P(2*j+1)-P(2*j),P(2*j+2)-P(2*j)),b=cross(P(2*j+2)-P(2*j+1),P(2*j+3)-P(2*j+1)),mid=(P(2*j)+P(2*j+3))*.5f,out{mid.x-1.f,0,mid.z};
            bool turn=dot(a,out)-dot(b,out)<0;facing[1]++;facing[0]+=(dot(a,out)<0)==turn;m.grid(1,first+2*j,1,1,turn);}}
    // One facial hair laid along the moving skin from (u0,v0); bow lifts its middle, curl raises its tip.
    void bristle(Model& m,int s,float u0,float v0,float du,float dv,float w,float bow,float curl,int k,int n=3)const{
        unsigned first=m.count();float len=std::max(1.f,hypotf(du,dv));
        for(int j=0;j<=n;j++){float f=float(j)/n,u=u0+du*f,v=v0+dv*f;float a=s*asinf(clampf(u/378,-1,1));auto p=at(a,v);auto o=move(a,p,v,v>eyeY,v>mouthY);p.y-=curl*f*f*f;p.z+=1.5f+bow*sinf(f*2.7f)+.25f*curl*f*f;float half=w*(std::min(1.f,.14f+3.f*f)*(1-powf(f,1.8f))+.05f);
            for(int e:{-1,1}){auto h=p;h.x+=-s*dv/len*half*-e;h.y+=du/len*half*e;h.z+=.3f*half*e;float c=.55f+.55f*noise(k,8)+.14f*f;m.vertex(seat(h),{.03f+.9f*noise(k,3)+.0012f*e,.12f+.5f*f},{Hair},o,{c,c,c});}}
        outward(m,first,n);}
    void hairs(Model& m)const{
        // Every brow hair and lash is its own tapered hair: thick and dark where it leaves the skin, running out to a fine lighter tip, no two of one shade.
        // Facial controls can reach 65534 points: beard and lashes come first, the brows use the room that is left (at least browHairs, at most twice that).
        whiskers(m);const int under=int(lashes*.42f),room=(65300-int(m.count())-2*(lashes*10+under*8))/16,finer=measuredPortrait?browHairs:std::clamp(room,browHairs,browHairs*2);const float stout=clampf(sqrtf(2.f*browHairs/finer),1.f,1.35f);
        if(getenv("FACING"))fprintf(stderr,"brow hairs %d of %d wished\n",finer,browHairs*2);
        auto lay=[&](int s,int k,int n,float w,float dark,auto spot){unsigned first=m.count();float u0=0,v0=0,u1=0,v1=0;
            for(int j=0;j<=n;j++){float f=float(j)/n;float u,v;V3 up;std::tie(u,v,up)=spot(f);float a=s*asinf(clampf(u/378,-1,1));auto q=at(a,v);bool low=v>eyeY;auto o=move(a,q,v,low,false);q.y+=up.y;q.z+=up.z;
                {float g=std::min(1.f,f+.1f),h=std::max(0.f,f-.1f);V3 z;std::tie(u0,v0,z)=spot(h);std::tie(u1,v1,z)=spot(g);}
                float half=std::max(.10f,w*(1-powf(f,1.65f))),du=u1-u0,dv=v1-v0,len=std::max(1e-3f,hypotf(du,dv)),shade=(dark+.46f*noise(k,8))*(.80f+.38f*f);
                for(int e:{-1,1}){auto h=q;h.x+=-s*dv/len*half*e*-1;h.y+=du/len*half*e;h.z+=.3f*half*e;m.vertex(seat(h),{.03f+.9f*noise(k,3)+.0012f*e,.12f+.5f*f},{Hair},o,{shade,shade,shade});}}
            outward(m,first,n);};
        for(int s:{-1,1}){
            // brows: the inner hairs stand up, further out they sweep along the arch, and from above and below they lean together on its ridge
            for(int k=0;k<finer;k++){float t=powf(noise(k,664+s),.92f),r=noise(k,1327+s)*2-1,q=noise(k,91+s),u0=mix(browIn,browOut,t),v0=browAt(t)+r*browThick(t),up=ease(.50f,0,t),L=(21+23*q)*mix(.62f,1,ease(0,.3f,t))*mix(1.f,.72f,ease(.85f,1,t));
                float du=L*mix(.42f,1.f,ease(0,.35f,t)),dv=-29*up*(.6f+.4f*q)+(browAt(std::min(1.f,t+.1f))-browAt(t))*2.1f*(1-up)-r*7.5f+3.5f*(noise(k,57)-.5f),bow=2.6f*(noise(k,58)-.5f);
                if(measuredPortrait){
                    float len=sqrtf(du*du+dv*dv),scale=(58.f+20.f*q)/std::max(len,1.f);
                    du*=scale;dv*=scale;
                    u0-=.34f*du;v0-=.34f*dv;
                }
                lay(s,k,3,measuredPortrait?(.56f+.24f*noise(k,59)):(.92f+.34f*noise(k,59))*stout,.52f,[=](float f){return std::tuple<float,float,V3>(u0+du*f,v0+dv*f+(5*ease(.2f,.8f,t)+bow)*f*f,V3{0,0,.9f+5.f*sinf(f*2.6f)});});}
            // lashes: one after another along the lid, longest past the middle, fanning outward, tips drawn together in small groups
            for(int k=0;k<lashes+under;k++){bool low=k>=lashes;int c=low?k-lashes:k,N=low?under:lashes;float t=sat((c+.5f+.7f*(noise(k,664+s)-.5f))/N),q=noise(k,91+s);t=low?.14f+.80f*t:.06f+.94f*t;float u0=eyeX+eyeHalf*(2*t-1)*.97f;auto e=lids(u0);float v0=low?e.lo+1:e.hi-1;
                float fan=(t-.34f)*30,clump=(sinf(t*N*1.05f)*2.6f)*(low?.6f:1.f),grow=lash*(.62f+.60f*sinf(sat(t*.92f+.06f)*2.75f-.25f))*(.80f+.40f*q);
                float du=(fan+clump)*lash*(low?.42f:.92f),dv=(low?4.5f:-4.5f)*grow,out=(low?5.f:11.5f)*grow,curl=(low?-1.2f:4.6f)*grow;
                lay(s,k+5000,low?3:4,low?.52f:.86f,low?.46f:.40f,[=](float f){return std::tuple<float,float,V3>(u0+du*f*(.55f+.45f*f),v0+dv*f*f,V3{0,-curl*f*f*(low?-1.f:1.f)+(low?0.f:2.2f*sinf(f*2.7f)),1.0f+out*sinf(f*1.45f)});});}
        }
        if(getenv("FACING"))fprintf(stderr,"facial hair faces out: %.3f of %d pieces\n",facing[0]/float(std::max(1,facing[1])),facing[1]);
        if(m.count()>(Detail<1?130000u:65534u))throw std::runtime_error("facial controls exceed the index limit: "+std::to_string(m.count()));
    }
    // Bind everything. Skin takes graded joints, the rest rides the head.
    void bind(Model& m)const{
        auto& M=m.mesh;M.weights=true;M.bones=rig.mesh.bones;int head=int(std::find(M.bones.begin(),M.bones.end(),"head")-M.bones.begin());
        parallel(64,[&](int t){for(unsigned i=t;i<m.count();i+=64){auto& v=M.v[i];float s=m.links[i].part==Binding(int(Neck))?1.f:0.f;
            if(s<=0){v.w={};v.w[0]={head,1.f};continue;}
            auto w=shares(v.p);bool had=false;for(auto& x:w){x.second*=s;if(x.first==head&&x.second>0){x.second+=1-s;had=true;}}
            if(!had){auto k=std::min_element(w.begin(),w.end(),[](auto& a,auto& b){return a.second<b.second;});if(s<1||k->second<=0){*k={head,1-s};}float q=0;for(auto& x:w)q+=x.second;for(auto& x:w)x.second/=q;}
            std::sort(w.begin(),w.end(),[](auto& a,auto& b){return a.second>b.second;});v.w=w;}},12);
    }
    // ---- shared painting of eyes, mouth and lash line
    Ink inner(const Spot& s)const{
        float U=s.uv.x,V=s.uv.y;Ink k;
        if(s.area==Dark){k.color={46,26,20};k.rough=.6f;return k;}
        if(s.area==Eye){bool rt=U<.522f;float t=(U-(rt?.304f:.535f))/.20f,f=(V-.82f)/.128f,u=eyeX+(2*t-1)*(eyeHalf+8);auto e=lids(u);float x=u-eyeX-2,y=mix(e.hi-6,e.lo+6,f)-(eyeY-3.5f),r=hypotf(x,y)/(22.5f*irisSize);
            static const Veins veins[2]={Veins(int(eyeX*7+eyeHalf*13+iris().x)),Veins(int(eyeX*11+eyeHalf*5+iris().y)+400)};float edge=fabsf(2*t-1);
            V3 c=mix(ring::iris(x,y,22.5f*irisSize,iris()),ring::white(x,y,22.5f*irisSize,edge,bloodshot,veins[rt]),ease(.93f,1.06f,r));float wet=bell(e.lo-mix(e.hi-6,e.lo+6,f)-1.6f,1.3f);
            c=c*(.36f+.64f*ease(.02f,.46f,f))*(1-.16f*ease(.75f,.95f,f));float g=rt?-1.f:1.f;
            c=mix(c,{238,234,230},.92f*bell(g*x+6,3.6f)*bell(y+6.5f,3.2f));c=mix(c,{190,190,195},.6f*bell(g*x-6,3)*bell(y-7,2.2f));c=mix(c,{226,208,200},.30f*wet);k.color=c;k.rough=mix(.13f,.07f,wet);return k;}
        float a=(U-.754f)/.224f,f=(V-.83f)/.14f,edge=ease(.97f,.62f,fabsf(a*2-1)),tooth=fabsf(remainderf((a-.5f)*8,1.f));
        k.color=mix(V3{46,14,14},V3{136,58,54},bell(f-.74f,.18f)*edge);float line=.40f+.03f*bell(tooth,.13f),e=ease(.10f,.16f,f)*ease(line+.02f,line-.015f,f)*edge;
        k.color=mix(k.color,V3{216,198,168}*(.78f+.22f*ease(.02f,.13f,tooth)),e);k.rough=mix(.35f,.24f,e);return k;
    }
};
} // namespace ring
