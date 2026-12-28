// A common facial parameterization in the coordinates of a detailed frontal
// crop. Trace the central profile, the eye arcs, nostrils, chin and jaw from
// matching high-resolution references. The 30-camera hull fixes the overall
// head scale. Nothing here loads an old head or a donor mesh.
#pragma once
#include "studio.h"
namespace studio {
struct Face {
    Image front,profile;
    // Eye centres are 345 pixels apart in the close-up and 47.4 in h000.
    // The profile ear and nasal tip are 709 pixels apart, 94 in the full body.
    float sideScale=7.29f,verticalScale=7.61f,depthScale=7.53f;
    static constexpr int side=132,cols=side*2,rows=184,top=58,lower=59,lip=126,jaw=127;
    static constexpr float u0=526.f,v0=638.f;
    const Hull& hull;
    Face(const Wic& io,const Hull& volume):front(io.loadPNG("face000.png")),
        profile(io.loadPNG("face270.png")),hull(volume) {
        if(front.w!=1024||front.h!=1536||profile.w!=1024||profile.h!=1536)
            throw std::runtime_error("changed portrait framing");
        float eyeRadius=hull.width(4,163,10,84,33,62);
        sideScale*=clampf(62/eyeRadius,.965f,1.035f);
        auto tip=hull.range(4,189,110,68,92);
        depthScale*=clampf(92/tip,.963f,1.045f);
        printf("Cranial scale from 30-view volume %.3f x %.3f x %.3f, tip %.2f, orbit section %.2f\n",sideScale,verticalScale,depthScale,tip,eyeRadius);
    }
    V3 point(float x,float v,float d) const {
        return {3.0f+x/sideScale,587.5f-(v-v0)/verticalScale,(d-293.f)/depthScale};
    }
    static float radius(float v) {
        return curve(v,{{-160,2},{-120,154},{-36,282},{126,378},{321,391},{518,380},
            {630,382},{745,379},{854,360},{929,350},{1006,337},{1084,315},
            {1160,279},{1220,251},{1265,239},{1300,238},{1422,238}});
    }
    static float theta(int i){
        float j=float(i-side);
        return sign(j)*curve(fabsf(j),{{0,0},{14,asinf(92.f/382.f)},{18,asinf(117.f/382.f)},
            {27,asinf(173.f/382.f)},{40,asinf(254.f/382.f)},{61,1.235f},{74,1.57f},
            {111,2.56f},{132,tau*.5f}});
    }
    struct Arc {float lo,hi,amount;};
    // lo and hi use raster coordinates, increasing toward the chin.
    static Arc eyelid(float a) {
        float q=clampf((a-173)/81,-1,1);
        float f=sqrtf(std::max(0.f,1-q*q));
        float middle=652-8*q-6*sq(q)+6*bell(q+1,.2f);
        return {middle-(32+3*q)*f,middle+(24-1*q)*f,f};
    }
    static float lipline(float a) {
        return 1017.7f+1.8f*bell(a,19)-1.9f*bell(a-48,24)+3.4f*ease(71,116,a);
    }
    static float globe(float a,float v) {
        return 824.f-.21f*(a-173)-.0058f*sq(a-173)-.0046f*sq(v-642);
    }
    static float midline(float v) {
        // Profile X at the nose, septum, upper lip, lower lip, chin and
        // submental fold. The small change of pitch is corrected explicitly.
        return curve(v,{{-160,257},{-99,538},{58,729},{261,856},{436,899},{537,910},
            {610,890},{656,891},{704,901},{744,920},{790,946},{831,971},{855,981},
            {871,978},{888,961},{899,933},{914,909},{938,906},{960,910},{982,919},
            {999,912},{1018,891},{1039,902},{1062,899},{1076,883},{1091,867},
            {1112,856},{1150,858},{1178,849},{1199,830},{1213,805},{1224,761},
            {1234,687},{1246,622},{1263,585},{1290,559},{1342,535},{1380,519},{1410,508}});
    }
    static float maxilla(float v){
        return curve(v,{{-160,257},{-99,538},{58,729},{261,856},{436,899},
            {531,887},{640,850},{733,840},{844,833},{937,837},{1035,820},
            {1114,804},{1175,789},{1204,755},{1220,718},{1233,660},
            {1250,594},{1270,569},{1305,547},{1350,531},{1410,508}});
    }
    struct SkinPoint {float x,v,d;};
    static SkinPoint skin(float angle,float v) {
        float s=sinf(angle),c=cosf(angle),face=std::max(c,0.f);
        float x=s*radius(v),a=fabsf(x);
        // The lateral jaw rises towards each auricle. The central section
        // turns under the chin before it reaches the neck overlap.
        // Avoid bunching the rows into a shelf beneath the auricle. The
        // submental fold rises back towards the hyoid on the profile view.
        float rise=ease(741,1246,v)*(1-ease(1242,1417,v));
        float y=v-(64*ease(.76f,-.51f,c)+64*(1-face))*rise;
        y-=23*ease(1186,1255,v)*ease(1354,1266,v)*ease(.63f,.99f,c);
        float rear=curve(v,{{-160,246},{-60,-7},{195,-192},{500,-268},{665,-246},
            {859,-201},{1020,-84},{1160,-11},{1270,42},{1400,61}});
        float pivot=curve(v,{{-160,257},{0,277},{650,286},{950,298},{1080,317},
            {1190,334},{1260,308},{1380,278}});
        float d=rear;
        if(c<=0)d=mix(pivot,rear,-c);
        else{
            float center=maxilla(v),bump=midline(v)-center;
            float span=curve(v,{{430,125},{582,54},{687,37},{792,44},
                {859,55},{897,50},{941,81},{986,91},{1064,94},{1120,131},
                {1190,143},{1234,111},{1280,81}});
            float strength=curve(v,{{-160,1},{260,.86f},{535,.66f},{760,.58f},
                {970,.67f},{1130,.78f},{1210,.93f},{1240,.90f},{1350,1}});
            // A rounded superellipse retains the breadth of both cheeks.
            float shape=face*(1+(1-strength)*(1-face));
            d=mix(pivot,center,shape)+bump*bell(a,span);
            float cheek=bell(a-219,107)*bell(v-787,92);
            float brow=bell(a-162,110)*bell(v-544,45);
            float orbit=bell(a-179,99)*bell(v-645,60);
            d+=31*cheek+21*brow-18*orbit;
            d+=48*bell(a-63,27)*bell(v-869,35)-17*bell(a-50,19)*bell(v-888,9);
            d-=9*bell(a-89,10)*bell(v-877,26);
            d+=5*bell(a-23,11)*bell(v-940,26)-4*bell(a,12)*bell(v-947,29);
            float mouth=bell(a,115);
            d+=8*mouth*bell(v-988,20)+5*mouth*bell(v-1043,23)-6*mouth*bell(v-lipline(a),6);
            d-=12*bell(a-120,19)*bell(v-1020,19);
            // The thin scar is predominantly pigment. A large ridge here
            // casts an unrelated line over the nose as the face turns.
            d+=.19f*bell(v-741-39*(1-bell(a,66)),4.1f)*ease(277,211,a);
            float influence=ease(68,100,a)*ease(295,246,a);
            Arc e=eyelid(a);
            float dist=std::max({0.f,e.lo-v,v-e.hi});
            float target=globe(a,v)+3.8f+6*bell(v-e.lo+7,6)+3*bell(v-e.hi-6,5);
            d=mix(d,target,influence*bell(dist,v<e.lo?40.f:33.f));
            d-=4.5f*bell(v-e.lo+19,4)*influence;
        }
        return {x,y,d};
    }
    static float row(float angle,int j) {
        float a=fabsf(sinf(angle))*382;
        Arc e=eyelid(a);
        if(fabsf(angle)>1.3f)e={638,638,0};
        float seam=lipline(a);
        if(j<=top) return curve(float(j),{{0,-159},{6,-92},{14,70},{22,256},
                 {31,408},{42,511},{50,e.lo-49},{top,e.lo}});
        if(j<=lip) return curve(float(j),{{lower,e.hi},{70,731},{85,815},{97,877},
                 {103,903},{115,965},{lip,seam}});
        return curve(float(j),{{jaw,seam},{138,1074},{151,1168},{157,1204},{161,1222},
                 {166,1237},{170,1274},{173,1316},{174,1330},{176,1347},
                 {178,1360},{180,1375},{182,1390},{rows,1404}});
    }
    static XY uv(SkinPoint p,float angle,float row) {
        // Front and temporal skin occupy a continuous band. A separate ear,
        // iris and mouth atlas below avoids sampling the neighbouring skin.
        // Map the front and temporal arcs once. Reusing the frontal x on
        // the far side would mirror a cheek into the area behind the jaw.
        float a=fabsf(angle);
        float u=a<1.15f?.248f*a:.248f*1.15f+(a-1.15f)*.103f;
        return {.5f+sign(angle)*u,(row+180)/2048.f};
    }
    Movement muscle(float angle,SkinPoint p,float v,int j)const{
        Movement out;
        if(fabsf(angle)>1.44f||v<260||v>1218)return out;
        float a=std::abs(p.x),q=fabsf(sinf(angle))*382;
        Arc eye=eyelid(q);
        float brow=bell(v-548,60)*bell(a-161,133);
        out.d[Raise]={0,4.3f*brow,.61f*brow};
        out.d[Knit]={-sign(p.x)*1.66f*brow,-2.85f*brow*ease(237,58,a),1.03f*brow};
        if(eye.amount>0) {
            bool upper=j<=top;
            float border=upper?eye.lo:eye.hi;
            float target=mix(eye.lo,eye.hi,.81f);
            float weight=ease(upper?92.f:53.f,0,fabsf(v-border));
            float dy=(target-border)*weight;
            float dd=std::max((globe(a,v+dy)-globe(a,v))*weight,
                (globe(a,v+dy)+6-p.d)*ease(71,0,fabsf(v-border)));
            out.d[p.x<0?BlinkR:BlinkL]={0,-dy/verticalScale,dd/depthScale};
        }
        float corner=bell(a-110,67)*bell(v-1020,75);
        float cheek=bell(a-182,80)*bell(v-797,95);
        out.d[Smile]={sign(p.x)*1.62f*corner,3.44f*corner+1.34f*cheek,1.46f*cheek-.83f*corner};
        out.d[Frown]={-sign(p.x)*.54f*corner,-2.72f*corner,-.53f*corner};
        float opening=ease(120,0,q);
        float chin=ease(1012,1140,v)*ease(1293,1210,v)*ease(310,93,a);
        if(j==jaw) chin=0;
        if(j>=jaw) out.d[Open]={0,-6.22f*opening*bell(v-1019,116)-4.12f*chin,
                                 -1.38f*opening*bell(v-1023,162)-1.34f*chin};
        else out.d[Open]={0,.63f*opening*bell(v-1017,46),.26f*opening*bell(v-1017,47)};
        for(auto& delta:out.d)delta=delta*ease(1218,1168,v);
        return out;
    }
    void facialSurface(Model& model)const{
        unsigned first=model.count();
        for(int j=0;j<=rows;++j)for(int i=0;i<=cols;++i){
            float a=theta(i),v=row(a,j);
            auto s=skin(a,v);
            float fit=ease(1250,1376,v);
            model.vertex(point(s.x,s.v,s.d),uv(s,a,v),{fit>0?Socket:Cranium,a,fit},muscle(a,s,v,j));
        }
        // Two explicit apertures. The upper and lower borders are coincident
        // at the lip and in the outer skin. They split only under animation.
        for(int j=0;j<rows;++j)for(int i=0;i<cols;++i) {
            int a=first+j*(cols+1)+i;
            if (j==top||j==lip) continue;
            model.bridge(0,a,a+1,a+cols+1,a+cols+2);
        }
        for(int sideSign:{-1,1}){
            int start=model.count();
            for(int j=0;j<28;++j)for(int i=0;i<69;++i){
                float t=i/68.f,f=j/27.f;
                float a=88+170*t;
                Arc e=eyelid(a);
                float v=mix(e.lo-5,e.hi+5,f);
                V3 p=point(a*sideSign,v,globe(a,v));
                Movement m;
                m.d[sideSign<0?BlinkR:BlinkL]={0,0,-.91f};
                for(int direction:{-1,1}){
                    float da=direction*sideSign*13.6f*(1-sq(t*2-1))*(1-sq(2*f-1));
                    m.d[direction<0?LookL:LookR]=point(sideSign*(a+da),v,globe(a+da,v))-p;
                }
                model.vertex(p,{(sideSign<0?.304f:.535f)+t*.20f,.82f+f*.128f},{},m);
            }
            model.grid(2,start,68,27,sideSign<0);
        }
        int start=model.count();
        for(int j=0;j<=16;++j)for(int i=0;i<=56;++i) {
            float t=i/56.f,f=j/16.f;
            float x=(t*2-1)*125,v=1001+92*f;
            float z=841-51*sq(x/125)-12*f;
            Movement m;
            float corner=bell(fabsf(x)-110,67);
            m.d[Smile]={sign(x)*1.62f*corner,3.44f*corner,-.83f*corner};
            m.d[Frown]={-sign(x)*.54f*corner,-2.72f*corner,-.53f*corner};
            model.vertex(point(x,v,z),{.754f+t*.224f,.83f+f*.14f},{},m);
        }
        model.grid(2,start,56,16);
        lashes(model);
        ears(model);
    }
    void lashes(Model& model)const{
        for(int s:{-1,1})for(bool upper:{false,true}){
            int start=model.count();
            for(int j=0;j<=3;j++)for(int i=0;i<=64;i++){
                float f=i/64.f,t=j/3.f,a=92+162*f,angle=s*asinf(a/382);
                auto e=eyelid(a);
                float v=upper?e.lo:e.hi;
                auto sk=skin(angle,v);
                float push=(upper?6.f:2.f)*bell(f-.59f,.55f);
                auto m=muscle(angle,sk,v,upper?top:lower);
                auto pointOnEdge=point(sk.x,sk.v+(upper?-1:1)*(t-.18f)*push,sk.d+2+t*4);
                model.vertex(pointOnEdge,{.255f,.871f+.045f*t},{},m,upper?V3{1,1,1}:V3{2.7f,2.3f,2.1f});
            }
            model.grid(2,start,64,3,(s<0)!=upper);
            for(int i=0;i<(upper?47:31);i++) {
                int idx=model.count();
                float f=.09f+.90f*(i+noise(i,s))/(upper?47:31);
                float a=92+162*f,angle=s*asinf(a/382);
                auto e=eyelid(a);float v=upper?e.lo:e.hi;
                auto sk=skin(angle,v);
                auto m=muscle(angle,sk,v,upper?top:lower);
                float length=(upper?21.f:10.f)*(.50f+noise(i,s)*.68f)*(.4f+.8f*f);
                for(int k=0;k<=4;k++)for(int sideEdge:{-1,1}){
                    float q=k*.25f,w=(1-.96f*q)*(upper?.98f:.51f);
                    float u=sk.x+sideEdge*w+s*length*q*.64f*f;
                    float y=sk.v+sign(upper?-1.f:1.f)*length*(.26f*q+.52f*q*q);
                    model.vertex(point(u,y,sk.d+2+length*q*1.06f),{.255f,.886f},{},m);
                }
                model.grid(2,idx,1,4,upper);
            }
        }
    }
    void ears(Model& model)const{
        for(int s:{-1,1}){
            int start=model.count();
            for(int j=0;j<=25;++j) for(int i=0;i<=64;++i) {
                float r=.001f+.999f*j/25,theta=tau*i/64;
                float u=cosf(theta)*r,v=sinf(theta)*r;
                float X=251+91*u+39*v-15*v*u;
                float Y=719+159*v-12*u;
                // Sculpt a rolled helix, branched antihelix, concha,
                // tragus and lobe independently from the profile landmarks.
                float concha=bell(u-.36f,.49f)*bell(v-.12f,.26f);
                float rim=bell(r-.815f,.157f)*ease(.86f,.45f,v);
                float anti=bell(u+.31f-.82f*sq(v-.049f),.166f)*ease(.54f,.28f,v)*ease(-.68f,-.34f,v);
                float fork=bell(v+.26f+.246f*u,.082f)*ease(-.41f,-.13f,u)*ease(.66f,.28f,u);
                float tragus=bell(u-.735f,.18f)*bell(v-.015f,.15f);
                float lobe=bell(u-.09f,.64f)*bell(v-.72f,.28f);
                float height=15*rim+14*anti+9*fork-19*concha+20*tragus+15*lobe-26*ease(.90f,1,r);
                float a=404+height-34*u-9*v*v;
                model.vertex(point(a*s,Y,X),{.128f+u*.095f,.883f+v*.089f});
            }
            model.grid(0,start,64,25,s<0);
        }
    }
    V3 skinTone(float u,float v) const {
        float a=fabsf(u-u0);
        float ux=clampf(u,0,1022),vy=clampf(v,0,1534);
        V3 src=sample(front,ux,vy);
        // Keep the fine mark and its asymmetry in the frontal photograph.
        // Separate the specular rim from the broader cheek pigmentation.
        if(v>694 && v<831 && a<290){
            float center=curve(u,{{228,781},{273,778},{340,775},{401,775},
                {452,768},{487,749},{520,738},{545,739},{586,755},
                {630,771},{697,784},{737,783},{780,783},{821,779}});
            float band=ease(23,7,fabsf(v-center))*ease(290,235,a);
            auto adjacent=mix(sample(front,ux,center-19),sample(front,ux,center+19),
                              remap(center-19,center+19,v));
            src=mix(src,adjacent,.48f*band);
        }
        // Neutralise the baked fringe and any projected shadow around the
        // ear. New strands, lashes and brow geometry carry their own detail.
        V3 base{211,151,117};
        float skin=ease(75,133,src.x)*ease(5,37,src.x-src.z);
        float mask=std::max({ease(283,243,a)*ease(557,605,v)*ease(725,690,v),
                            ease(150,87,a)*ease(947,990,v)*ease(1101,1054,v),
                            ease(108,72,a)*bell(v-887,17),
                            ease(305,265,a)*ease(476,513,v)*ease(614,573,v)});
        // The right brow is hidden in the detailed source. Transfer only
        // the exposed opposite brow and temple to the skin below the fringe.
        if(u>u0&&v<635){
            float overlap=ease(636,572,v)*ease(17,93,a);
            src=mix(src,sample(front,clampf(u0-a,0,1022),vy),overlap);
            skin=ease(75,133,src.x)*ease(5,37,src.x-src.z);
        }
        mask*=ease(267,212,a)+ease(230,281,a)*ease(601,674,v);
        auto e=eyelid(a);
        // Lids contain skin, never a second set of irises. Sample from the
        // adjoining orbital skin as the eyelid closes over its own globe.
        if(a<265 && a>85 && v>e.lo-5 && v<e.hi+3) {
            float blend=ease(e.lo-5,e.hi+3,v);
            src=mix(sample(front,ux,e.lo-8),sample(front,ux,e.hi+7),blend);
        }
        float edge=ease(242,345,a);
        auto temporal=sample(profile,clampf(721-(a-254)*.625f,621,736),clampf(v-17,392,1048));
        temporal=mix(base,temporal,ease(90,157,temporal.x));
        auto color=mix(base,src,std::max(skin,mask)*ease(1200,1125,v)*ease(352,284,a)*ease(348,409,v));
        color=mix(color,temporal,edge*.63f*ease(448,612,v)*ease(1230,928,v));
        float chin=1179-130*sq(a/330);
        color=mix(color,base,ease(chin,chin+93,v)*ease(1050,1150,v));
        color=mix(color,base,ease(325,398,a));
        float glabella=ease(583,493,v)*ease(87,35,a);
        color=mix(color,sample(front,365+u*.03f,clampf(v,381,486)),glabella);
        color=mix(color,base,ease(419,346,v));
        if(v<511) {
            auto patch=sample(front,361+55*sinf(u*.019f),428+33*cosf(v*.018f));
            color=mix(color,patch,ease(509,445,v)*ease(260,150,a)*.91f);
        }
        if(a>192&&v<551){
            float weight=ease(193,267,a)*ease(550,510,v);
            color=mix(color,base,weight);
        }
        return color;
    }
    V3 complexion(const SkinPoint& p,float angle,float row)const{
        float x=fabsf(p.x);
        auto color=skinTone(u0+p.x,p.v);
        // Avoid transferring a second eye, the lock in front of the ear,
        // or the background under the profile chin. The cheek sample is
        // taken only from unobstructed skin in the right-profile closeup.
        float vx=clampf(p.d,600,779);
        float vy=clampf(p.v-13,395,1085);
        V3 side=sample(profile,vx,vy);
        float safe=ease(136,181,side.x)*ease(608,670,p.d)*ease(763,706,p.d)*
                   ease(1088,985,p.v)*ease(680,734,p.v);
        // Extend unmarked cheek skin across the hidden temporal arc. A
        // two-dimensional patch replaces clamping one edge into long lines.
        float uu=.5f+.5f*sinf(angle*5.13f+row*.0031f+1.59f);
        float vv=.5f+.5f*sinf(row*.0113f+.95f*cosf(angle*3.62f));
        V3 temple=sample(profile,671+79*uu,814+157*vv);
        auto sideColor=mix(temple,side,safe);
        V3 tone{200,140,110};
        sideColor=mix(sideColor,tone,.19f+.36f*ease(1.14f,1.90f,fabsf(angle)));
        float gate=ease(.58f,.98f,fabsf(angle))*ease(533,690,p.v);
        gate=std::max(gate,ease(.76f,1.18f,fabsf(angle)));
        color=mix(color,sideColor,gate);
        float under=ease(1108,1322,row);
        auto neck=sample(profile,196+108*uu,948+113*vv);
        auto throat=mix(neck,tone,.82f);
        color=mix(color,throat,under);
        color=mix(color,tone,ease(1270,1380,row));
        // Occlusion follows the angle of the mandible rather than a
        // horizontal band around the throat. Neck shadow comes from light.
        float jaw=1155+63*ease(.14f,.94f,cosf(angle));
        color=color*(1.f-.023f*bell(row-jaw,87)*ease(.14f,.93f,cosf(angle)));
        color=mix(color,tone,.24f*ease(978,1205,row));
        return color;
    }
    void texture(Maps& dest)const{
        int n=dest.color.w;
        const int stride=4,g=n/stride+2;
        vector<V3> patch(g*g);
        vector<float> angle(g);
        for(int i=0;i<g;i++){
            float q=(i*stride+.5f)/n-.5f;
            float a=fabsf(q);
            angle[i]=sign(q)*std::min(tau*.5f,a<.248f*1.15f?a/.248f:1.15f+(a-.248f*1.15f)/.103f);
        }
        parallel(g,[&](int j){
            float row=(j*stride+.5f)*2048/n-180;
            for(int i=0;i<g;i++){
                auto p=skin(angle[i],row);
                patch[j*g+i]={p.x,p.v,p.d};
            }
        });
        parallel(n,[&](int y){
            float vv=(y+.5f)/n;
            for(int x=0;x<n;++x) {
                float uu=(x+.5f)/n;
                float u=uu*1024,v=vv*2048-180;
                V3 col{};float rough=.61f,relief=.043f;
                if(vv<.777f){
                    int i=x/stride,j=y/stride,k=j*g+i;
                    float a=float(x%stride)/stride,b=float(y%stride)/stride;
                    auto p=mix(mix(patch[k],patch[k+1],a),mix(patch[k+g],patch[k+g+1],a),b);
                    col=complexion({p.x,p.y,p.z},mix(angle[i],angle[i+1],a),v);
                    u=u0+p.x;
                    float pores=grain(x*.34f,y*.44f)-.5f;
                    float gloss=bell(u-u0,75)*bell(v-813,142)+bell(u-u0,109)*bell(v-1027,47);
                    float freckle=ease(.79f,.98f,grain(u*.28f,v*.24f))*bell(fabsf(u-u0)-206,116)*bell(v-813,96);
                    float pigment=3.7f*pores+1.82f*(grain(u*.13f,v*.1f)-.5f);
                    // Continue the low-contrast mottling of the cheek
                    // through the overlap. Fade only at the body contact.
                    float transition=ease(1027,1220,v)*ease(1385,1302,v);
                    float warm=(grain(x*.037f,y*.034f)-.5f);
                    float poreMap=(grain(x*.126f,y*.147f)-.5f);
                    pigment+=transition*(6.1f*warm+7.5f*poreMap+2.9f*pores);
                    col=col+V3{.7f,-1.7f,-2.3f}*(warm*transition);
                    col=col+V3{1,1,.83f}*pigment-V3{18,20,15}*freckle;
                    rough-=.16f*gloss+.054f*pores;
                    relief*=.87f+.29f*pores;
                } else if(uu<.238f){
                    float a=(uu-.128f)/.095f,b=(vv-.883f)/.089f;
                    col=sample(profile,251+91*a+39*b-15*a*b,719+159*b-12*a);
                    col=mix({167,102,70},col,ease(61,132,col.x));
                    col=mix(col,V3{200,140,110},.15f+.21f*ease(.72f,.98f,hypotf(a,b)));
                }else if(uu<.28f)col={33,21,17};
                else if(uu<.745f){
                    bool right=uu<.522f;
                    float t=(uu-(right?.304f:.535f))/.20f;
                    float f=(vv-.82f)/.128f;
                    float a=88+170*t;
                    auto e=eyelid(a);
                    float b=mix(e.lo-5,e.hi+5,f);
                    float xiris=a-173,yiris=b-639;
                    float r=hypotf(xiris,yiris)/34,phi=atan2f(yiris,xiris);
                    V3 sclera=mix({202,194,187},{169,111,91},.82f*sq(2*t-1));
                    float fibre=grain(phi*39,r*4)+.37f*grain(phi*159,r*12);
                    auto iris=V3{108,73,39}*(.55f+.50f*fibre+.15f*sin(phi*69+r*4));
                    iris=mix(iris,{46,29,21},ease(.76f,.98f,r));
                    iris=mix(iris,{17,12,13},ease(.5f,.37f,r));
                    float shadow=(.33f+.67f*ease(.01f,.47f,f))*(1-.18f*ease(.71f,.97f,f));
                    col=mix(iris,sclera,ease(.96f,1.04f,r))*shadow*(.6f+.4f*ease(0,.21f,std::min(t,1-t)));
                    col=mix(col,{238,238,244},.97f*bell((right?-1:1)*xiris+9,5.2f)*bell(yiris+10,4.4f));
                    col=mix(col,{198,217,239},.45f*bell((right?-1:1)*xiris-14,2.3f)*bell(yiris-7,2.7f));
                    rough=.17f;relief=0;
                }else {
                    float a=(uu-.754f)/.224f,f=(vv-.83f)/.14f;
                    float edge=ease(.96f,.52f,fabsf(a*2-1)), tooth=fabsf(remainderf((a-.5f)*7,1.f));
                    col=mix({43,11,17},{133,49,54},bell(f-.73f,.18f)*edge);
                    float enamel=ease(.19f,.22f,f)*ease(.41f,.37f,f+.019f*bell(tooth,.17f))*edge;
                    col=mix(col,V3{207,183,157}*(.80f+.20f*ease(.01f,.14f,tooth)),enamel);
                    rough=.36f;
                }
                dest.pixel(x,y,col,rough,relief*(noise(x,y)-.5f),relief*(noise(x+13,y)-.5f));
            }
        });
    }
};
} // namespace studio
