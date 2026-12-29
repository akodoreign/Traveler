// Finds what a ray hits first on a mesh; shared by the C++ model tools.
#pragma once
#include "mesh.h"
struct Bvh {
    struct Node { V3 lo, hi; int first, count; };           // count 0: children at first, first + 1
    struct Tri { V3 a, e, f; };
    vector<Node> node; vector<Tri> tri;
    explicit Bvh(const Mesh& m) {
        for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) {
            V3 a = m.v[s.idx[i]].p; tri.push_back({a, m.v[s.idx[i + 1]].p - a, m.v[s.idx[i + 2]].p - a});
        }
        node.reserve(tri.size() * 2 + 2); node.push_back({}); build(0, 0, (int)tri.size());
    }
    static V3 mid(const Tri& t) { return t.a + (t.e + t.f) * (1.f / 3); }
    void build(int at, int a, int b) {
        V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}, cl = lo, ch = hi;
        auto grow = [](V3& l, V3& h, V3 p) { l = {std::min(l.x, p.x), std::min(l.y, p.y), std::min(l.z, p.z)}; h = {std::max(h.x, p.x), std::max(h.y, p.y), std::max(h.z, p.z)}; };
        for (int i = a; i < b; i++) { grow(lo, hi, tri[i].a); grow(lo, hi, tri[i].a + tri[i].e); grow(lo, hi, tri[i].a + tri[i].f); grow(cl, ch, mid(tri[i])); }
        node[at].lo = lo; node[at].hi = hi;
        V3 d = ch - cl; int ax = d.x > d.y && d.x > d.z ? 0 : d.y > d.z ? 1 : 2;
        if (b - a <= 4 || d[ax] < 1e-6f) { node[at].first = a; node[at].count = b - a; if (b == a) node[at].count = 0, node[at].first = -1; return; }
        int half = (a + b) / 2;
        std::nth_element(tri.begin() + a, tri.begin() + half, tri.begin() + b, [ax](const Tri& x, const Tri& y) { return mid(x)[ax] < mid(y)[ax]; });
        int c = (int)node.size(); node.push_back({}); node.push_back({});
        node[at].first = c; node[at].count = 0;
        build(c, a, half); build(c + 1, half, b);
    }
    float hit(V3 o, V3 d, float far) const {                // the nearest hit up to `far`, or far
        V3 inv{1 / (std::fabs(d.x) < 1e-9f ? 1e-9f : d.x), 1 / (std::fabs(d.y) < 1e-9f ? 1e-9f : d.y), 1 / (std::fabs(d.z) < 1e-9f ? 1e-9f : d.z)};
        int stack[64], top = 0; stack[top++] = 0;
        while (top) {
            const Node& n = node[stack[--top]];
            if (n.first < 0) continue;
            float x1 = (n.lo.x - o.x) * inv.x, x2 = (n.hi.x - o.x) * inv.x, y1 = (n.lo.y - o.y) * inv.y, y2 = (n.hi.y - o.y) * inv.y, z1 = (n.lo.z - o.z) * inv.z, z2 = (n.hi.z - o.z) * inv.z;
            float t0 = std::max({std::min(x1, x2), std::min(y1, y2), std::min(z1, z2), 0.f}), t1 = std::min({std::max(x1, x2), std::max(y1, y2), std::max(z1, z2), far});
            if (t0 > t1) continue;
            if (!n.count) { stack[top++] = n.first; stack[top++] = n.first + 1; continue; }
            for (int i = n.first; i < n.first + n.count; i++) {
                const Tri& t = tri[i]; V3 p = cross(d, t.f); float det = dot(t.e, p);
                if (std::fabs(det) < 1e-12f) continue;
                float q = 1 / det; V3 s = o - t.a; float u = dot(s, p) * q; if (u < 0 || u > 1) continue;
                V3 r = cross(s, t.e); float v = dot(d, r) * q; if (v < 0 || u + v > 1) continue;
                float h = dot(t.f, r) * q; if (h > 1e-4f && h < far) far = h;
            }
        }
        return far;
    }
};
