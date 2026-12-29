// The poses that tools/garment_fit.py writes: for every pose the 3x4 matrix of every bone.
#pragma once
#include "mesh.h"
struct Poses { vector<std::string> bone; int count = 0; vector<float> m; const float* at(int pose, int b) const { return &m[((size_t)pose * bone.size() + b) * 12]; } };
static Poses poses(const std::string& path) {
    std::ifstream f(path, std::ios::binary); int n = 0; Poses p; f.read((char*)&n, 4);
    for (int i = 0; i < n; i++) { char name[32]; f.read(name, 32); p.bone.push_back(name); }
    f.read((char*)&p.count, 4); p.m.resize((size_t)p.count * n * 12); f.read((char*)p.m.data(), p.m.size() * 4);
    if (!f) throw std::runtime_error("poses cut short"); return p;
}
static V3 through(const float* m, V3 p) { return {p.x * m[0] + p.y * m[3] + p.z * m[6] + m[9], p.x * m[1] + p.y * m[4] + p.z * m[7] + m[10], p.x * m[2] + p.y * m[5] + p.z * m[8] + m[11]}; }
