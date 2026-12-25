// Shared parts of the creature forge: noise, a quick search tree for rays, points scattered evenly over a skin.
#pragma once
#include "mesh.h"
#include "png.h"
#include <functional>
#include <random>

static float mixf(float a, float b, float t) { return a + (b - a) * t; }
static V3 mix3(V3 a, V3 b, float t) { return a + (b - a) * t; }
static float stepf(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static V3 mul(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float lum(V3 c) { return c.x * .2126f + c.y * .7152f + c.z * .0722f; }
static float toLin(float c) { return c <= .04045f ? c / 12.92f : std::pow((c + .055f) / 1.055f, 2.4f); }
static float toS(float c) { c = clampf(c, 0, 1); return c <= .0031308f ? c * 12.92f : 1.055f * std::pow(c, 1 / 2.4f) - .055f; }
static V3 hexColor(const std::string& s) { unsigned v = std::stoul(s[0] == '#' ? s.substr(1) : s, nullptr, 16); return {toLin((v >> 16 & 255) / 255.f), toLin((v >> 8 & 255) / 255.f), toLin((v & 255) / 255.f)}; }
static V3 toLab(V3 c) {                                     // Oklab: distances look even to the eye
    float l = std::cbrt(.4122f * c.x + .5363f * c.y + .0515f * c.z), m = std::cbrt(.2119f * c.x + .6807f * c.y + .1074f * c.z), s = std::cbrt(.0883f * c.x + .2817f * c.y + .63f * c.z);
    return {.2105f * l + .7936f * m - .0041f * s, 1.978f * l - 2.4286f * m + .4506f * s, .0259f * l + .7828f * m - .8087f * s};
}
static V3 fromLab(V3 c) {
    float l = c.x + .3963f * c.y + .2158f * c.z, m = c.x - .1056f * c.y - .0639f * c.z, s = c.x - .0895f * c.y - 1.2915f * c.z; l = l * l * l; m = m * m * m; s = s * s * s;
    return {std::max(0.f, 4.0767f * l - 3.3077f * m + .231f * s), std::max(0.f, -1.2684f * l + 2.6098f * m - .3413f * s), std::max(0.f, -.0042f * l - .7034f * m + 1.7076f * s)};
}

// ---------------------------------------------------------------- noise
static uint32_t hashi(int x, int y, int z, int s = 0) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u + s * 1274126177u; h = (h ^ (h >> 13)) * 1274126177u; h = (h ^ (h >> 15)) * 2246822519u; return h ^ (h >> 16); }
static float hashf(int x, int y, int z, int s = 0) { return (hashi(x, y, z, s) & 0xffffff) / 16777215.f; }
static float noise(V3 p, int s = 0) {                       // -1 .. 1
    int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); float f[3] = {p.x - x, p.y - y, p.z - z}; for (auto& t : f) t = t * t * t * (t * (t * 6 - 15) + 10);
    float r = 0; for (int i = 0; i < 8; i++) r += hashf(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2), s) * (i & 1 ? f[0] : 1 - f[0]) * (i & 2 ? f[1] : 1 - f[1]) * (i & 4 ? f[2] : 1 - f[2]);
    return r * 2 - 1;
}
static float fbm(V3 p, int oct = 4, int s = 0) { float a = .5f, r = 0, n = 0; for (int i = 0; i < oct; i++) { r += a * noise(p, s + i); n += a; p = {p.x * 2.03f + 7.1f, p.y * 2.03f + 3.7f, p.z * 2.03f + 1.9f}; a *= .5f; } return r / n; }
static float ridge(V3 p, int oct = 4, int s = 0) { float a = .5f, r = 0, n = 0; for (int i = 0; i < oct; i++) { r += a * (1 - std::fabs(noise(p, s + i)) * 2); n += a; p = {p.x * 2.1f + 5, p.y * 2.1f, p.z * 2.1f + 9}; a *= .5f; } return r / n; }
struct Cell { float f1 = 9, f2 = 9; uint32_t id = 0; };
static Cell cells(V3 p, int s = 0) {
    int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); Cell c; float a = 81, b = 81;
    for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) { uint32_t h = hashi(x + i, y + j, z + k, s); V3 q{x + i + (h & 1023) / 1023.f, y + j + (h >> 10 & 1023) / 1023.f, z + k + (h >> 20 & 1023) / 1023.f}; V3 d = q - p; float l = dot(d, d);
        if (l < a) { b = a; a = l; c.id = h; } else if (l < b) b = l; }
    c.f1 = std::sqrt(a); c.f2 = std::sqrt(b); return c;
}

// ---------------------------------------------------------------- rays
struct Bvh {
    struct Node { V3 lo, hi; int first, count; };
    struct Tri { V3 a, e, f; uint32_t id; };
    vector<Node> node; vector<Tri> tri;
    explicit Bvh(const Mesh& m) {
        uint32_t id = 0; for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3, id++) { V3 a = m.v[s.idx[i]].p; tri.push_back({a, m.v[s.idx[i + 1]].p - a, m.v[s.idx[i + 2]].p - a, id}); }
        node.reserve(tri.size() * 2 + 2); node.push_back({}); build(0, 0, (int)tri.size());
    }
    static V3 mid(const Tri& t) { return t.a + (t.e + t.f) * (1.f / 3); }
    void build(int at, int a, int b) {
        V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}, cl = lo, ch = hi;
        auto grow = [](V3& l, V3& h, V3 p) { l = {std::min(l.x, p.x), std::min(l.y, p.y), std::min(l.z, p.z)}; h = {std::max(h.x, p.x), std::max(h.y, p.y), std::max(h.z, p.z)}; };
        for (int i = a; i < b; i++) { grow(lo, hi, tri[i].a); grow(lo, hi, tri[i].a + tri[i].e); grow(lo, hi, tri[i].a + tri[i].f); grow(cl, ch, mid(tri[i])); }
        node[at].lo = lo; node[at].hi = hi; V3 d = ch - cl; int ax = d.x > d.y && d.x > d.z ? 0 : d.y > d.z ? 1 : 2;
        if (b - a <= 4 || d[ax] < 1e-6f) { node[at].first = a; node[at].count = b - a; if (b == a) node[at].first = -1; return; }
        int half = (a + b) / 2; std::nth_element(tri.begin() + a, tri.begin() + half, tri.begin() + b, [ax](const Tri& x, const Tri& y) { return mid(x)[ax] < mid(y)[ax]; });
        int c = (int)node.size(); node.push_back({}); node.push_back({}); node[at].first = c; node[at].count = 0; build(c, a, half); build(c + 1, half, b);
    }
    float hit(V3 o, V3 d, float far_, uint32_t* which = nullptr) const {
        V3 inv{1 / (std::fabs(d.x) < 1e-9f ? 1e-9f : d.x), 1 / (std::fabs(d.y) < 1e-9f ? 1e-9f : d.y), 1 / (std::fabs(d.z) < 1e-9f ? 1e-9f : d.z)}; int stack[64], top = 0; stack[top++] = 0;
        while (top) {
            const Node& n = node[stack[--top]]; if (n.first < 0) continue;
            float x1 = (n.lo.x - o.x) * inv.x, x2 = (n.hi.x - o.x) * inv.x, y1 = (n.lo.y - o.y) * inv.y, y2 = (n.hi.y - o.y) * inv.y, z1 = (n.lo.z - o.z) * inv.z, z2 = (n.hi.z - o.z) * inv.z;
            float t0 = std::max({std::min(x1, x2), std::min(y1, y2), std::min(z1, z2), 0.f}), t1 = std::min({std::max(x1, x2), std::max(y1, y2), std::max(z1, z2), far_}); if (t0 > t1) continue;
            if (!n.count) { stack[top++] = n.first; stack[top++] = n.first + 1; continue; }
            for (int i = n.first; i < n.first + n.count; i++) {
                const Tri& t = tri[i]; V3 p = cross(d, t.f); float det = dot(t.e, p); if (std::fabs(det) < 1e-12f) continue;
                float q = 1 / det; V3 s = o - t.a; float u = dot(s, p) * q; if (u < 0 || u > 1) continue; V3 r = cross(s, t.e); float v = dot(d, r) * q; if (v < 0 || u + v > 1) continue;
                float h = dot(t.f, r) * q; if (h > 1e-3f && h < far_) { far_ = h; if (which) *which = t.id; }
            }
        }
        return far_;
    }
};

// ---------------------------------------------------------------- points spread evenly over a skin, each with the way the hair lies there
struct Seed { V3 p, n, d, c, col; float rnd; std::array<uint32_t, 3> t{}; float u = 0, v = 0; };             // d along, c across
struct Scatter {
    vector<Seed> s; std::unordered_map<int64_t, vector<int>> grid; float cell = 1;
    static int64_t key(int x, int y, int z) { return ((int64_t)(x & 0x1fffff) << 42) | ((int64_t)(y & 0x1fffff) << 21) | (z & 0x1fffff); }
    int at(float v) const { return (int)std::floor(v / cell); }
    void place(float reach) { cell = reach; grid.clear(); for (int i = 0; i < (int)s.size(); i++) grid[key(at(s[i].p.x), at(s[i].p.y), at(s[i].p.z))].push_back(i); }
    template <class F> void near_(V3 p, F f) const { int x = at(p.x), y = at(p.y), z = at(p.z); for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) { auto it = grid.find(key(x + i, y + j, z + k)); if (it != grid.end()) for (int q : it->second) f(s[q]); } }
};

static void parallel(int n, int threads, const std::function<void(int)>& f) { std::atomic<int> next{0}; vector<std::thread> t; for (int i = 0; i < threads; i++) t.emplace_back([&] { for (int j; (j = next++) < n;) f(j); }); for (auto& x : t) x.join(); }
