// Skin of the body, below the head: what a life of work, food and training leaves on it. One centimetre is about one unit.
// Everything follows from two numbers, muscle and fat (0..1), so a lean archer gets veins and a heavy man gets folds that shine and faint stretch marks.
// All of it fades out toward the neck, where the head's own skin takes over.
#pragma once
namespace ring {
struct Physique{float muscle=.6f,fat=.2f,hair=1,age=0;};
// Hairs lying on the skin. x,y: place on the skin; angle: which way they grow; much: how many of the places carry one.
inline float strokes(float x,float y,float cell,float length,float width,float angle,float much,int seed){
    if(much<=.01f)return 0;int i0=int(floorf(x/cell)),j0=int(floorf(y/cell)),reach=int(ceilf(length/cell));float best=0;
    for(int j=j0-reach;j<=j0+reach;j++)for(int i=i0-reach;i<=i0+reach;i++){if(noise(i*3+seed,j*7+1)>much)continue;
        float rx=(i+noise(i,j+seed))*cell,ry=(j+noise(i+9,j+seed))*cell,dx=x-rx,dy=y-ry,L=length*(.45f+.55f*noise(i+5,j+3)),g=angle+.75f*(noise(i+2,j+31)-.5f),c=cosf(g),s=sinf(g),t=(dx*c+dy*s)/L;if(t<0||t>1)continue;
        float bend=.10f*L*sinf(t*4+6*noise(i,j+77))*t,d=fabsf(-dx*s+dy*c-bend),w=width*(1-.85f*t);best=std::max(best,ease(w*1.6f,w*.4f,d)*(.60f+.40f*noise(i+4,j+8))*ease(0,.06f,t));}
    return best;}
// A thread that wanders over the skin: where a slow noise passes through its middle.
inline float thread(V3 p,float width){return bell(turbulence(p),width);}
template<class I> void bodyskin(I& k,const Spot& s,const Complexion& c,const Physique& b,bool arm,bool hand,bool woman,V3 ink){
    const V3 p=s.p,n=s.n;const float side=fabsf(p.z),below=ease(95.5f,90.f,p.y);if(below<=0)return;
    auto stain=[&](V3 q,float w){k.color=mix(k.color,q,sat(w));};const bool leg=!arm&&p.y<50;const float limb=arm||leg?1.f:0.f,around=arm||leg?atan2f(sign(p.z)*(side-(arm?12.8f:5.5f)),p.x+(arm?-.1f:.5f)):atan2f(n.z,n.x);   // round the limb's own middle: bumps in the skin must not curl the hairs
    // ---- grain: a net of small many-sided fields, coarser than on the face, drawn out across the limbs; dry shins and elbows, moist chest and back
    V3 g=limb>0?V3{p.x*5.2f,p.y*7.4f,p.z*5.2f}:V3{p.x*5.6f,p.y*5.9f,p.z*5.6f};g=g+V3{turbulence(p*1.3f),turbulence(p*1.3f+V3{5,1,2}),0}*.9f;Pair w=nearest(g);float net=ease(.20f,.03f,w.second-w.first);
    k.height-=below*(.0034f+.0018f*limb+.0022f*b.age)*net;k.color=k.color-V3{3,4,4}*(net*below);k.rough+=below*(.055f*limb+.02f*net);
    k.rough-=below*(1-limb)*(.045f+.05f*b.fat)*(bell(p.y-85,8)*ease(1,5,p.x)+.8f*bell(p.y-88,7)*ease(-1,-4,p.x));
    // ---- creases where the skin folds with the joint: over the elbow and knee, across the crook of the arm, round the wrist
    float elbow=arm?.8f*bell(p.y-77,1.5f)*ease(-.2f,-.75f,n.x):0,crook=arm?bell(p.y-77.6f,1.0f)*ease(.3f,.8f,n.x):0,knee=leg?.62f*bell(p.y-34.0f,1.75f)*ease(.25f,.8f,n.x)*(.55f+.9f*sat(.5f+turbulence(p*.8f+V3{6,2,3}))):0,wrist=arm?bell(p.y-62.4f,.9f):0;
    {float wave=.75f*turbulence(p*.9f)+.30f*turbulence(p*2.3f+V3{3,0,7}),broken=ease(-.25f,.45f,turbulence(V3{p.x*.8f,p.y*2.6f,p.z*.8f}+V3{1,8,4})),line=powf(fabsf(sinf((p.y+wave)*4.6f)),.55f),fine=1-(1-powf(fabsf(sinf((p.y+wave*.7f)*3.1f+1)),.60f))*broken;
        k.height-=.030f*(elbow+.8f*knee)*(1-line)+.016f*(crook+.8f*wrist)*(1-fine);stain(product(c.blood,V3{.92f,.90f,.90f}),.13f*(elbow+knee));k.rough+=.07f*(elbow+knee);k.color=mix(k.color,product(k.color,V3{.80f,.66f,.62f}),.32f*(crook+.6f*wrist)*(1-fine)+.18f*(elbow+knee)*(1-line));}
    if(hand)return;
    // ---- folds of a heavy build: under the chest, over the belt, at the flank and in the armpit. Skin rubs there: warmer, darker, damp.
    if(!limb){float front=ease(1.5f,5.f,p.x),chest=front*bell(p.y-79.6f,1.3f)*bell(side-5.6f,3.6f),apron=ease(-2,3,p.x)*bell(p.y-63.2f,2.0f),flank=ease(5,8,side)*bell(p.y-72.5f+.25f*p.x,1.1f)*ease(3,-1,p.x),pit=ease(6.5f,9,side)*bell(p.y-86.5f,2.4f);
        float fold=sat(b.fat*(chest*.8f+b.fat*1.1f*apron+.8f*b.fat*flank)+.35f*pit*(.5f+b.fat))*sat(1.35f-s.ao);k.color=mix(k.color,product(k.color,V3{.78f,.60f,.55f}),.75f*fold);k.rough=std::max(.27f,k.rough-.17f*fold);}
    // ---- stretch marks: only where a heavy or very big build pulls the skin, fine silvery streaks, a little sunken and smoother
    float pull=std::max(ease(.50f,.95f,b.fat),.6f*ease(.82f,1.f,b.muscle));if(pull>0){float where=arm?bell(p.y-88,3.5f)*ease(-.2f,.5f,n.x):leg?0.f:ease(5.5f,8.5f,side)*bell(p.y-68,6.5f)+.7f*ease(4,7,p.x)*bell(p.y-65.5f,4)*ease(1.5f,5,side);
        if(where>.02f){float X=(arm?around*3.4f:around*8.5f)+.55f*turbulence(V3{p.y*.35f,side*.3f,2}),cell=X*1.9f,id=floorf(cell),along=p.y*.16f+7*noise(int(id),3),part=along-floorf(along),mark=bell(cell-id-.5f,.13f)*powf(sat(sinf(part*3.14159f)),.7f)*float(noise(int(id),int(floorf(along)))<.55f)*where*pull;
            stain(mix(c.base*1.08f+V3{8,8,10},c.blood,.18f),.50f*mark);k.height-=.012f*mark;k.rough-=.08f*mark;}}
    // ---- veins: thin skin over hard muscle, down the forearm and over the biceps, low on a lean belly
    float lean=ease(.55f,.9f,b.muscle)*ease(.34f,.12f,b.fat);if(lean>0){float where=arm?ease(90,84,p.y)*mix(.55f,1.f,ease(78,73,p.y)):leg?.45f*bell(p.y-28,7):.55f*ease(4,6,p.x)*bell(p.y-65,2.5f)*ease(1.5f,3.5f,side);
        if(where>.02f){V3 q{p.x*.34f+3,p.y*.115f,p.z*.34f};float v=thread(q,.016f)*ease(-.35f,.25f,turbulence(p*.42f+V3{2,5,9}))*where*lean*(woman?.30f:1.f);k.height+=.026f*v;k.color=mix(k.color,product(k.color,V3{.84f,.93f,.96f}),.45f*v);}}
    // ---- hair: forearms and shins, thinner on upper arm and thigh, the chest with a whorl on each side, a line up the belly
    if(woman||b.hair<=0)return;float h=0;
    if(arm)h=strokes(around*3.0f,-p.y,.30f,.95f,.0185f,1.25f+.5f*sinf(around),b.hair*(.42f*ease(80,73,p.y)*ease(60,63,p.y)*mix(1.f,.45f,ease(-.2f,.7f,n.x))+.07f*ease(74,80,p.y)*ease(90,84,p.y)),11);
    else if(leg)h=strokes(around*3.8f,-p.y,.32f,1.05f,.0190f,1.45f+.35f*sinf(around*2),b.hair*(.40f*ease(40,32,p.y)+.16f*ease(30,38,p.y)),23);
    else if(p.x>2.5f){float middle=b.hair*(.62f*bell(p.z,.9f)*bell(p.y-65.f,5.f)+.12f*bell(p.z,.8f)*bell(p.y-74,5)),dx=side-4.4f,dy=p.y-85.f,mat=b.hair*(.50f*bell(p.z,3.4f)*bell(p.y-85.5f,4.2f)+.16f*bell(side-5,3)*bell(p.y-84,3));
        float turn=atan2f(-dy,dx)+1.9f;h=std::max(strokes(p.z,-p.y,.24f,.75f,.0185f,1.57f-sign(p.z)*.5f,middle,5),strokes(p.z,-p.y,.27f,.90f,.0185f,mix(1.57f-sign(p.z)*.9f,sign(p.z)>0?turn:3.14159f-turn,ease(1.f,3.5f,side)),mat,31));}
    stain(ink,.62f*h);k.height+=.004f*h;k.rough+=.10f*h;
}}
