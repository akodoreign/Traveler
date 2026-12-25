// The engine's model files (.mdl, big-endian), and helpers shared by the C++ model tools.
#pragma once
#include <algorithm>
#include <atomic>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <unordered_map>
#include <vector>
using std::vector;
typedef uint8_t u8;

struct V3 {
    float x = 0, y = 0, z = 0;
    V3 operator+(V3 b) const { return {x + b.x, y + b.y, z + b.z}; }
    V3 operator-(V3 b) const { return {x - b.x, y - b.y, z - b.z}; }
    V3 operator*(float s) const { return {x * s, y * s, z * s}; }
    float operator[](int i) const { return i == 0 ? x : i == 1 ? y : z; }
};
static float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static float len(V3 a) { return std::sqrt(dot(a, a)); }
static V3 unit(V3 a, V3 other = {0, 1, 0}) { float l = len(a); return l > 1e-12f ? a * (1 / l) : other; }
static float clampf(float v, float a, float b) { return v < a ? a : v > b ? b : v; }

struct Vert {
    V3 p, n; float uv[4] = {0, 0, 0, 0};
    std::array<std::pair<int, float>, 4> w{};       // bone, weight
    float c[3] = {1, 1, 1}, a = 1;
};
struct Surface { vector<uint32_t> idx; };
struct Mesh {
    vector<Vert> v; vector<Surface> s; vector<std::string> bones;
    int uvdim = 0; bool uvshort = false, weights = false, tangents = false;
    std::string tail;
};

// ---------------------------------------------------------------- the engine's model file (big-endian)
struct In {
    std::string d; size_t o = 0;
    void need(size_t n) const { if (o + n > d.size()) throw std::runtime_error("file ends early"); }
    u8 b() { need(1); return (u8)d[o++]; }
    uint32_t u4() { uint32_t r = 0; for (int i = 0; i < 4; i++) r = r << 8 | b(); return r; }
    uint32_t u2() { uint32_t r = b(); return r << 8 | b(); }
};
struct Out {
    std::string d;
    void b(int v) { d.push_back((char)v); }
    void u2(uint32_t v) { b(v >> 8); b(v); }
    void u4(uint32_t v) { u2(v >> 16); u2(v & 65535); }
    void f4(float f) { uint32_t v; memcpy(&v, &f, 4); u4(v); }
};
static int typeSize(int t) { return t == 1 || t == 7 || t == 8 ? 4 : t == 5 || t == 6 ? 1 : 2; }
static float half(uint32_t h) {
    int e = h >> 10 & 31; float m = (float)(h & 1023), r = e ? std::ldexp(1024 + m, e - 25) : std::ldexp(m, -24);
    return h >> 15 ? -r : r;
}

static Mesh load(const std::string& path) {
    In in; { std::ifstream f(path, std::ios::binary); std::stringstream ss; ss << f.rdbuf(); in.d = ss.str(); }
    if (in.d.compare(0, 4, "SMDL")) throw std::runtime_error("not a model");
    in.o = 9; int channels = in.b(); in.u4();
    Mesh m;
    for (int c = 0; c < channels; c++) {
        int role = in.b(), type = in.b(), norm = in.b(), dim = in.b(); in.b(); in.b(); in.u4();
        uint32_t n = in.u4();
        if (m.v.empty()) m.v.resize(n);
        if (n != m.v.size()) throw std::runtime_error("channels of different length");
        if (role == 4) { m.uvdim = dim; m.uvshort = type == 3; }
        if (role == 6) m.weights = true;
        if (role == 8) m.tangents = true;
        if (role != 0 && role != 1 && role != 2 && role != 4 && role != 6 && role != 7 && role != 8)
            throw std::runtime_error("unknown channel " + std::to_string(role));
        in.need((size_t)n * dim * typeSize(type));
        for (uint32_t i = 0; i < n; i++) for (int k = 0; k < dim; k++) {
            float x;
            switch (type) {
            case 1: { uint32_t v = in.u4(); memcpy(&x, &v, 4); break; }
            case 2: x = half(in.u2()); break;
            case 3: x = (float)in.u2(); if (norm) x /= 65535; break;
            case 4: x = (float)(int16_t)in.u2(); if (norm) x /= 32767; break;
            case 5: x = in.b(); if (norm) x /= 255; break;
            case 6: x = (float)(int8_t)in.b(); if (norm) x /= 127; break;
            default: throw std::runtime_error("unknown number type");
            }
            Vert& v = m.v[i];
            if (role == 0) (k == 0 ? v.p.x : k == 1 ? v.p.y : v.p.z) = x;
            else if (role == 1) (k == 0 ? v.n.x : k == 1 ? v.n.y : v.n.z) = x;
            else if (role == 2 && k < 3) v.c[k] = x;
            else if (role == 4 && k < 4) v.uv[k] = x;
            else if (role == 6 && k < 4) v.w[k].first = (int)x;
            else if (role == 7 && k < 4) v.w[k].second = x;
        }
    }
    in.u4();
    int faces = in.b();
    for (int f = 0; f < faces; f++) {
        in.b(); in.b(); in.b(); int type = in.b(); in.u4(); uint32_t n = in.u4();
        Surface s; s.idx.resize(n);
        for (auto& i : s.idx) { i = type == 7 ? in.u4() : in.u2(); if (i >= m.v.size()) throw std::runtime_error("index too high"); }
        if (n % 3) throw std::runtime_error("not triangles");
        in.u4();
        m.s.push_back(std::move(s));
    }
    in.u4();
    int bones = in.b();
    for (int i = 0; i < bones; i++) { uint32_t n = in.u2(); in.need(n); m.bones.push_back(in.d.substr(in.o, n)); in.o += n; }
    m.tail = in.d.substr(in.o);                     // shape keys (none on people) and closing bytes, as they were
    return m;
}

// How the hanging arm of the resting figure follows its bones: skin and every layer of cloth over it use the same shares, so
// they bend together. arm: how much of the point belongs to the arm at all.
struct ArmShare { float upper, fore, hand; };
static ArmShare armShare(V3 p, float arm, bool hands) {
    auto ramp = [](float x) { x = clampf(x, 0, 1); return x * x * (3 - 2 * x); };
    float fore = ramp((80.f - p.y) / 7.f), dz = std::fabs(p.z) - 13.2f, hand = hands ? ramp((62.8f - p.y) / 2.2f) * ramp((3.4f - std::sqrt(p.x * p.x + dz * dz)) / 1.4f) : 0;
    return {arm * (1 - fore), arm * fore * (1 - hand), arm * fore * hand};
}

static int snorm(float v) { return (int)std::lround(clampf(v, -1, 1) * 32767) & 65535; }

static vector<std::array<float, 4>> tangents(const Mesh& m) {
    vector<V3> t(m.v.size()), b(m.v.size());
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) {
        const Vert &A = m.v[s.idx[i]], &B = m.v[s.idx[i + 1]], &C = m.v[s.idx[i + 2]];
        V3 e = B.p - A.p, f = C.p - A.p;
        float u1 = B.uv[0] - A.uv[0], v1 = B.uv[1] - A.uv[1], u2 = C.uv[0] - A.uv[0], v2 = C.uv[1] - A.uv[1], r = u1 * v2 - u2 * v1;
        if (std::fabs(r) < 1e-14f) continue;
        float area = len(cross(e, f));
        V3 T = unit((e * v2 - f * v1) * (r > 0 ? 1.f : -1.f), {0, 0, 0}) * area, U = unit((f * u1 - e * u2) * (r > 0 ? 1.f : -1.f), {0, 0, 0}) * area;
        for (int k = 0; k < 3; k++) { auto j = s.idx[i + k]; t[j] = t[j] + T; b[j] = b[j] + U; }
    }
    vector<std::array<float, 4>> out(m.v.size());
    for (size_t i = 0; i < out.size(); i++) {
        V3 n = m.v[i].n, a = t[i] - n * dot(n, t[i]);
        a = unit(a, unit(cross(std::fabs(n.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, n)));
        out[i] = {a.x, a.y, a.z, dot(cross(n, a), b[i]) < 0 ? -1.f : 1.f};
    }
    return out;
}

// Numbers are rounded to what an eye could never tell (a hundredth of a millimetre on a person): files pack far better.
static void save(const Mesh& given, const std::string& path, const vector<std::array<float, 4>>* keepTan) {
    Mesh m = given; float big = 0; for (auto& v : m.v) big = std::max({big, std::fabs(v.p.x), std::fabs(v.p.y), std::fabs(v.p.z)});
    const float grid = std::exp2(std::ceil(std::log2(std::max(big, 1e-6f))) - 17), one = 1 / grid;
    auto dir = [](float x) { return (uint32_t)(std::clamp((int)std::lround(clampf(x, -1, 1) * 256) * 128, -32767, 32767) & 65535); };
    for (auto& v : m.v) { v.p = {std::round(v.p.x * one) * grid, std::round(v.p.y * one) * grid, std::round(v.p.z * one) * grid}; if (!m.uvshort) for (float& u : v.uv) u = std::round(u * 16384) / 16384; }
    struct Ch { int role, type, norm, dim, bytes; };
    vector<Ch> ch = {{0, 1, 0, 3, 16}, {1, 4, 1, 3, 8}, {2, 5, 1, 4, 4}};
    if (m.uvdim) ch.push_back({4, m.uvshort ? 3 : 1, m.uvshort, m.uvdim, m.uvdim * (m.uvshort ? 2 : 4)});
    if (m.weights) { ch.push_back({6, 5, 0, 4, 4}); ch.push_back({7, 5, 1, 4, 4}); }
    if (keepTan) ch.push_back({8, 4, 1, 4, 8});
    int stride = 0; for (auto& c : ch) stride += c.bytes;
    uint32_t n = (uint32_t)m.v.size();
    Out o; o.d.reserve((size_t)n * stride + 1000);
    o.d = "SMDL"; o.b(0); o.b(1); o.b(0); o.b(0); o.b(0); o.b((int)ch.size()); o.u4(n * stride);
    int off = 0;
    for (auto& c : ch) {
        o.b(c.role); o.b(c.type); o.b(c.norm); o.b(c.dim); o.b(stride); o.b(0); o.u4(off); o.u4(n); off += c.bytes;
        for (uint32_t i = 0; i < n; i++) {
            const Vert& v = m.v[i];
            switch (c.role) {
            case 0: o.f4(v.p.x); o.f4(v.p.y); o.f4(v.p.z); break;
            case 1: o.u2(dir(v.n.x)); o.u2(dir(v.n.y)); o.u2(dir(v.n.z)); break;
            case 2: for (int k = 0; k < 3; k++) o.b((int)std::lround(clampf(v.c[k], 0, 1) * 255)); o.b((int)std::lround(clampf(v.a, 0, 1) * 255)); break;
            case 4: for (int k = 0; k < m.uvdim; k++) if (m.uvshort) o.u2((uint32_t)std::lround(clampf(v.uv[k], 0, 1) * 65535)); else o.f4(v.uv[k]); break;
            case 6: for (auto& w : v.w) o.b(w.second > 0 ? w.first : 0); break;
            case 7: {
                int q[4], sum = 0; for (int k = 0; k < 4; k++) sum += q[k] = (int)std::lround(v.w[k].second * 255);
                if (sum) q[0] += 255 - sum;
                for (int x : q) o.b(x); break; }
            case 8: for (float x : (*keepTan)[i]) o.u2(dir(x)); break;
            }
        }
    }
    o.u4(0); o.b((int)m.s.size());
    for (auto& s : m.s) {
        bool wide = n > 65535;
        o.b(4); o.b(0); o.b(0); o.b(wide ? 7 : 3); o.u4((uint32_t)s.idx.size() * (wide ? 4 : 2)); o.u4((uint32_t)s.idx.size());
        for (auto i : s.idx) if (wide) o.u4(i); else o.u2(i);
        o.u4(0);
    }
    o.u4(0); o.b((int)m.bones.size());
    for (auto& b : m.bones) { o.u2((uint32_t)b.size()); o.d += b; }
    o.d += m.tail.empty() ? std::string(9, 0) : m.tail;                    // the game reads nine closing bytes after the bones
    std::ofstream f(path, std::ios::binary); f.write(o.d.data(), o.d.size());
    if (!f) throw std::runtime_error("cannot write");
}

// ---------------------------------------------------------------- points that share a place
struct Key { uint32_t a, b, c; bool operator==(const Key& k) const { return a == k.a && b == k.b && c == k.c; } };
struct KeyHash { size_t operator()(const Key& k) const { uint64_t h = (k.a * 0x9E3779B97F4A7C15ull) ^ (k.b * 0xC2B2AE3D27D4EB4Full) ^ (k.c * 0x165667B19E3779F9ull); return (size_t)(h ^ h >> 32 ^ h >> 47); } };
static vector<uint32_t> weld(const vector<Vert>& v, uint32_t& count) {
    std::unordered_map<Key, uint32_t, KeyHash> seen; seen.reserve(v.size() * 2);
    vector<uint32_t> id(v.size());
    auto bits = [](float f) { f = std::round(f * 4096) + 0.f; uint32_t u; memcpy(&u, &f, 4); return u; };
    for (size_t i = 0; i < v.size(); i++)
        id[i] = seen.try_emplace(Key{bits(v[i].p.x), bits(v[i].p.y), bits(v[i].p.z)}, (uint32_t)seen.size()).first->second;
    count = (uint32_t)seen.size();
    return id;
}

// Coordinates for woven fabric: round the body, round each arm and leg, a whole number of repeats so nothing jumps.
static const float TILE = 21;
struct Corner { float u, v; int part; };                    // one for every triangle corner of the wrapped surfaces
enum { BODY, ARM_N, ARM_F, LEG_N, LEG_F, PARTS };
static vector<Corner> fabricCoords(const Mesh& m, const vector<u8>& fabric) {
    vector<int> part(m.bones.size() + 1, BODY);
    for (size_t b = 0; b < m.bones.size(); b++) {
        const std::string& n = m.bones[b]; if (n.empty()) continue; bool far_ = n.back() == 'F';
        if (n.rfind("upper", 0) == 0 || n.rfind("fore", 0) == 0 || n.rfind("hand", 0) == 0) part[b] = far_ ? ARM_F : ARM_N;
        if (n.rfind("shin", 0) == 0 || n.rfind("foot", 0) == 0) part[b] = far_ ? LEG_F : LEG_N;
    }
    auto of = [&](const Vert& v) { int b = 0; for (int k = 1; k < 4; k++) if (v.w[k].second > v.w[b].second) b = k; return v.w[b].second > 0 && v.w[b].first < (int)m.bones.size() ? part[v.w[b].first] : (int)BODY; };
    V3 mean[PARTS]; float count[PARTS] = {}, xx[PARTS][6] = {};
    vector<int> tri;
    for (size_t s = 0; s < m.s.size(); s++) if (fabric[s]) for (size_t i = 0; i < m.s[s].idx.size(); i += 3) {
        int a = of(m.v[m.s[s].idx[i]]), b = of(m.v[m.s[s].idx[i + 1]]), c = of(m.v[m.s[s].idx[i + 2]]), p = b == c ? b : a; tri.push_back(p);
        for (int k = 0; k < 3; k++) { mean[p] = mean[p] + m.v[m.s[s].idx[i + k]].p; count[p]++; }
    }
    V3 axis[PARTS], side[PARTS], front[PARTS]; float radius[PARTS] = {}, turns[PARTS] = {};
    for (int p = 0; p < PARTS; p++) { if (count[p]) mean[p] = mean[p] * (1 / count[p]); axis[p] = {0, 1, 0}; }
    size_t t = 0;
    auto each = [&](auto f) { t = 0; for (size_t s = 0; s < m.s.size(); s++) if (fabric[s]) for (size_t i = 0; i < m.s[s].idx.size(); i += 3) { int p = tri[t++]; for (int k = 0; k < 3; k++) f(p, m.v[m.s[s].idx[i + k]].p - mean[p]); } };
    each([&](int p, V3 d) { float v[6] = {d.x * d.x, d.y * d.y, d.z * d.z, d.x * d.y, d.x * d.z, d.y * d.z}; for (int k = 0; k < 6; k++) xx[p][k] += v[k]; });
    for (int p : {(int)ARM_N, (int)ARM_F}) if (count[p]) {      // an arm runs along its longest direction
        V3 a{.1f, -.4f, p == ARM_N ? 1.f : -1.f}; float* q = xx[p];
        for (int i = 0; i < 40; i++) a = unit({q[0] * a.x + q[3] * a.y + q[4] * a.z, q[3] * a.x + q[1] * a.y + q[5] * a.z, q[4] * a.x + q[5] * a.y + q[2] * a.z}, a);
        axis[p] = a;
    }
    for (int p = 0; p < PARTS; p++) { side[p] = unit(cross(std::fabs(axis[p].x) < .9f ? V3{1, 0, 0} : V3{0, 1, 0}, axis[p])); front[p] = cross(axis[p], side[p]); }
    each([&](int p, V3 d) { radius[p] += std::hypot(dot(d, side[p]), dot(d, front[p])); });
    for (int p = 0; p < PARTS; p++) if (count[p]) turns[p] = std::max(1.f, std::round(6.2832f * radius[p] / count[p] / TILE));
    vector<Corner> out; t = 0;
    for (size_t s = 0; s < m.s.size(); s++) if (fabric[s]) for (size_t i = 0; i < m.s[s].idx.size(); i += 3) {
        int p = tri[t++]; float u[3], v[3], r[3];
        for (int k = 0; k < 3; k++) { V3 d = m.v[m.s[s].idx[i + k]].p - mean[p]; float a = dot(d, side[p]), b = dot(d, front[p]); r[k] = std::hypot(a, b); u[k] = std::atan2(b, a) / 6.2832f; v[k] = dot(d, axis[p]) / TILE; }
        int sure = r[0] > r[1] ? (r[0] > r[2] ? 0 : 2) : r[1] > r[2] ? 1 : 2;       // the corner farthest out says which side of the wrap
        for (int k = 0; k < 3; k++) { while (u[k] - u[sure] > .5f) u[k] -= 1; while (u[k] - u[sure] < -.5f) u[k] += 1; }
        for (int k = 0; k < 3; k++) out.push_back({u[k] * turns[p] + p * .37f, v[k], p});
    }
    return out;
}
