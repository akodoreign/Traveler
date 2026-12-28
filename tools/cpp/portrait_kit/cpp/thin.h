// A light copy of a finished head. The head is sculpted, painted and lit in full detail; then only every second row and column of its regular sheets is kept
// (face, ears, eyes, lash lines, mouth), so the painted relief still comes from the fine surface. The edges of the lips and of every sheet always stay.
// Call it after Bind::handedness, which turns every triangle over for the game: the sheets are laid again here, so they are turned over too.
#pragma once
#include "hairdo.h"
namespace ring {
inline void thin(Model& m,const Visage& P){
    const unsigned n=m.count();vector<char> keep(n,1);struct Part{Visage::Sheet s;vector<int> c,r;bool skin;};vector<Part> parts;
    auto pick=[](int last,std::initializer_list<int> must){vector<int> v;for(int i=0;i<=last;i++)if(i%2==0||i==last||std::find(must.begin(),must.end(),i)!=must.end())v.push_back(i);return v;};
    // a cropped or shaven head shows its skull and has hardly any hair: its skin keeps every column
    const bool bare=m.mesh.s[1].idx.size()/3<22000;vector<int> all(Visage::cols+1);for(int i=0;i<=Visage::cols;i++)all[i]=i;
    parts.push_back({{0,0,Visage::cols,Visage::last,false},bare?all:pick(Visage::cols,{}),pick(Visage::last,{Visage::upper-1,Visage::upper,Visage::lower,Visage::lower+1,Visage::seam,Visage::jaw}),true});
    for(auto& s:P.sheets)if(s.rows>=8)parts.push_back({s,pick(s.cols,{}),pick(s.rows,{}),false});
    for(auto& p:parts){for(int j=0;j<=p.s.rows;j++)for(int i=0;i<=p.s.cols;i++)keep[p.s.first+j*(p.s.cols+1)+i]=2;
        for(int j:p.r)for(int i:p.c)keep[p.s.first+j*(p.s.cols+1)+i]=3;}
    vector<unsigned> id(n,~0u);Model q(int(m.mesh.s.size()));q.mesh.bones=m.mesh.bones;q.mesh.weights=m.mesh.weights;q.mesh.uvdim=m.mesh.uvdim;unsigned k=0;
    for(unsigned i=0;i<n;i++)if(keep[i]!=2){id[i]=k++;q.mesh.v.push_back(m.mesh.v[i]);q.motion.push_back(m.motion[i]);q.links.push_back(m.links[i]);}
    for(auto& p:parts)for(size_t j=0;j+1<p.r.size();j++){if(p.skin&&(p.r[j]==Visage::seam||p.r[j]==Visage::upper))continue;for(size_t i=0;i+1<p.c.size();i++){auto V=[&](int r,int c){return id[p.s.first+r*(p.s.cols+1)+c];};
        q.bridge(p.s.part,V(p.r[j],p.c[i]),V(p.r[j],p.c[i+1]),V(p.r[j+1],p.c[i]),V(p.r[j+1],p.c[i+1]),!p.s.flip);}}
    for(size_t s=0;s<m.mesh.s.size();s++){auto& x=m.mesh.s[s].idx;for(size_t t=0;t<x.size();t+=3)if(keep[x[t]]==1&&keep[x[t+1]]==1&&keep[x[t+2]]==1)for(int e=0;e<3;e++)q.mesh.s[s].idx.push_back(id[x[t+e]]);}
    m=std::move(q);
}
}
