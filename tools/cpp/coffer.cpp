// Hinged merchant's coffer, authored in box_hinge.mot bind space (metres).
// Usage: coffer.exe <project/resource/native_environment>
#include "mesh.h"
#include <filesystem>
#include <fstream>
#include <iomanip>

namespace {
enum Finish { Cedar, Lacquer, Iron, Brass, Lining, Count };
struct Material { const char* name; const char* color; float rough, metal; };
const Material finishes[] = {
    {"cedar", "ffaca1", .45f, 0}, {"vermilion", "932d1c", .37f, .03f},
    {"iron", "262432", .48f, .35f}, {"gilt", "f1b858", .34f, .42f},
    {"lining", "371722", .88f, 0}
};

struct Coffer {
    Mesh m;
    Coffer() { m.uvdim=2; m.s.resize(Count); }
    void quad(int f,V3 a,V3 b,V3 c,V3 d) {
        V3 n=unit(cross(b-a,c-a));
        auto k=uint32_t(m.v.size());
        for(V3 p:{a,b,c,d}) {
            Vert v{}; v.p=p; v.n=n;
            v.uv[0]=.5f+.83f*(fabsf(n.x)>.7f?p.z:p.x);
            v.uv[1]=.5f+(fabsf(n.y)>.7f?p.z:p.y);
            m.v.push_back(v);
        }
        auto& idx=m.s[f].idx;
        idx.insert(idx.end(),{k,k+1,k+2,k,k+2,k+3});
    }
    // Full dimensions along three orthogonal axes.
    void block(int f,V3 p,V3 x,V3 y,V3 z) {
        V3 axes[]={x*.5f,y*.5f,z*.5f};
        for(int i=0;i<3;i++) for(float s:{-1.f,1.f}) {
            V3 o=p+axes[i]*s,u=axes[(i+1)%3]*s,v=axes[(i+2)%3];
            quad(f,o-u-v,o+u-v,o+u+v,o-u+v);
        }
    }
    void box(int f,float x,float y,float z,float w,float h,float d) {
        block(f,{x,y,z},{w,0,0},{0,h,0},{0,0,d});
    }
    // Raised hardware. Local X and Y define the face and winding.
    void ring(int f,V3 p,V3 x,V3 y,float outer,float inner,float h,int sides=24) {
        V3 n=unit(cross(x,y))*h;
        auto at=[&](int i){
            float a=6.2831853f*i/sides;
            return x*cosf(a)+y*sinf(a);
        };
        for(int i=0;i<sides;i++) {
            V3 a=at(i),b=at(i+1),u=p+a*outer,v=p+b*outer,q=p+a*inner,r=p+b*inner;
            quad(f,u,v,v+n,u+n);
            quad(f,u+n,v+n,r+n,q+n);
            if(inner>0) quad(f,r,q,q+n,r+n);
        }
    }
    void base() {
        // Recessed lining, boarded walls, corner shoes and ring pulls.
        box(Lining,0,.096f,0,1.04f,.10f,.82f);
        for(float s:{-1.f,1.f}) {
            box(Lining,0,.27f,s*.389f,1.04f,.322f,.042f);
            box(Lining,s*.489f,.27f,0,.042f,.322f,.76f);
            for(int j=0;j<3;j++) {
                float y=.158f+.101f*j;
                box(Cedar,0,y,s*.418f,1.04f,.097f,.044f);
                box(Cedar,s*.518f,y,0,.044f,.097f,.82f);
            }
            box(Iron,s*.544f,.277f,0,.024f,.089f,.254f);
            ring(Brass,{s*.551f,.242f,0},{0,0,-s},{0,1,0},.088f,.067f,.023f);
            box(Brass,s*.568f,.312f,0,.039f,.04f,.063f);
            for(float t:{-1.f,1.f}) {
                box(Iron,s*.495f,.067f,t*.395f,.13f,.134f,.13f);
                box(Iron,s*.516f,.264f,t*.414f,.068f,.30f,.068f);
                box(Iron,s*.376f,.267f,t*.442f,.089f,.328f,.028f);
                for(float y:{.166f,.345f})
                    ring(Brass,{s*.376f,y,t*.455f},{t,0,0},{0,1,0},.018f,0,.009f,10);
            }
            for(float y:{.096f,.404f}) {
                box(Iron,0,y,s*.42f,1.106f,.06f,.078f);
                box(Iron,s*.515f,y,0,.078f,.06f,.77f);
                box(Brass,0,y,s*.46f,1.1f,.012f,.005f);
                box(Brass,s*.555f,y,0,.005f,.012f,.91f);
            }
        }
        box(Lacquer,0,.149f,0,.916f,.01f,.713f);
        box(Lining,0,.155f,0,.86f,.006f,.66f);
        V3 x={-1,0,0},y={0,1,0};
        ring(Iron,{0,.279f,-.44f},x,y,.142f,0,.026f);
        ring(Brass,{0,.279f,-.466f},x,y,.126f,.103f,.009f);
        ring(Brass,{0,.279f,-.466f},x,y,.084f,0,.013f,8);
        ring(Iron,{0,.293f,-.479f},x,y,.025f,0,.005f,12);
        box(Iron,0,.263f,-.482f,.025f,.05f,.006f);
    }
    void lid() {
        // Shallow arched crown. Wrap the straps and their brass piping over it.
        box(Iron,0,.476f,0,1.11f,.074f,.91f);
        box(Brass,0,.48f,0,1.116f,.016f,.916f);
        box(Lining,0,.436f,0,.977f,.01f,.766f);
        for(float s:{-1.f,1.f}) {
            box(Brass,0,.431f,s*.343f,.90f,.004f,.006f);
            box(Brass,s*.447f,.431f,0,.006f,.004f,.68f);
            for(float t:{-1.f,1.f})
                ring(Brass,{s*.444f,.432f,t*.34f},{1,0,0},{0,0,1},.024f,.015f,.005f,8);
        }
        box(Lacquer,0,.53f,0,1.076f,.078f,.876f);
        box(Iron,0,.448f,-.474f,.092f,.155f,.026f);
        box(Brass,0,.448f,-.488f,.049f,.128f,.009f);
        for(float s:{-1.f,1.f}) {
            box(Iron,s*.376f,.536f,-.44f,.09f,.079f,.022f);
            box(Iron,s*.376f,.47f,.452f,.09f,.083f,.042f);
        }
        for(int i=-5;i<=5;i++) {
            float z=.08f*i,a=.75f*z,h=.648f-.375f*z*z;
            V3 p={0,h,z},n={0,cosf(a),sinf(a)},v={0,-sinf(a),cosf(a)};
            float span=.08f/cosf(a);
            block(Cedar,p-n*.056f,{1.07f,0,0},n*.112f,v*(span-.002f));
            for(float s:{-1.f,1.f}) {
                block(Iron,p+V3{s*.376f,0,0},{.09f,0,0},n*.032f,v*(span+.002f));
                block(Iron,p+V3{s*.522f,0,0}-n*.053f,{.058f,0,0},n*.131f,v*(span+.002f));
                block(Brass,p+V3{s*.496f,0,0}+n*.013f,{.014f,0,0},n*.008f,v*(span+.002f));
                if(i%3==0) ring(Brass,p+V3{s*.376f,0,0}+n*.015f,v,{1,0,0},.021f,0,.012f,10);
            }
        }
        // Five-petal plum blossom on a circular lacquer cartouche.
        V3 o={0,.653f,0},x={1,0,0},z={0,0,1};
        ring(Iron,o-V3{0,.028f,0},z,x,.215f,0,.028f,40);
        ring(Brass,o,z,x,.201f,.184f,.007f,40);
        ring(Lacquer,o,z,x,.174f,0,.002f,40);
        for(int i=0;i<5;i++) {
            float a=1.25663706f*i;
            V3 d={sinf(a),0,-cosf(a)};
            ring(Brass,o+d*.101f,z,x,.054f,0,.006f,16);
        }
        ring(Brass,o,z,x,.033f,0,.009f,16);
    }
    void write(const std::string& path) {
        save(m,path+".mdl",nullptr);
        auto check=load(path+".mdl");
        if(check.s.size()!=Count || check.v.size()!=m.v.size()) throw std::runtime_error("coffer readback");
        std::ofstream pm(path+".pm",std::ios::binary);
        pm<<"return {\nmodeldata = \""<<std::filesystem::path(path).filename().string()
          <<".mdl\"\nbnd = [0, 0.34, 0, 0.6, 0.35, 0.5]\nmaterial = [\n";
        for(auto& f:finishes) {
            pm<<"  { name = \""<<f.name<<"\" tec = \"pbr.basic\" mtype = 0 basecol = 0x"<<f.color
              <<"ff rough = "<<std::fixed<<std::setprecision(2)<<f.rough<<" metal = "<<f.metal
              <<" mparam = 0xff000000 texmap = 0 texture0 = "
              <<(&f==finishes?"\"tex/cav_wood_warm.png\"":"null")<<" texture1 = null texture2 = null }\n";
        }
        pm<<"]\n}\n";
        if(!pm) throw std::runtime_error("writing coffer material");
    }
};
}
int main(int argc,char** argv) {
    if(argc!=2 || !std::filesystem::is_directory(argv[1])) return 1;
    std::string folder=argv[1];
    Coffer base, lid;
    base.base(); base.write(folder+"/coffer_base");
    lid.lid(); lid.write(folder+"/coffer_lid");
}
