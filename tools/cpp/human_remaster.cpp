// Remasters the game's human models: rounder outlines, smooth normals, painted shading in every point.
//   human_remaster JOBS.txt [threads]      one job a line: input.mdl <tab> output.mdl <tab> kind,kind,... (one per surface)
// Kinds: skin cloth hair metal leather plain. Points that were there stay where they are (hats, belts, clothes keep
// fitting); new ones are put on the curve between them (PN triangles), only where an outline would show a corner.
// A person is about 113 units tall. Build: tools/cpp/build.bat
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
    float c[3] = {1, 1, 1};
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

static void save(const Mesh& m, const std::string& path, const vector<std::array<float, 4>>* keepTan) {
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
            case 1: o.u2(snorm(v.n.x)); o.u2(snorm(v.n.y)); o.u2(snorm(v.n.z)); break;
            case 2: for (int k = 0; k < 3; k++) o.b((int)std::lround(clampf(v.c[k], 0, 1) * 255)); o.b(255); break;
            case 4: for (int k = 0; k < m.uvdim; k++) if (m.uvshort) o.u2((uint32_t)std::lround(clampf(v.uv[k], 0, 1) * 65535)); else o.f4(v.uv[k]); break;
            case 6: for (auto& w : v.w) o.b(w.second > 0 ? w.first : 0); break;
            case 7: {
                int q[4], sum = 0; for (int k = 0; k < 4; k++) sum += q[k] = (int)std::lround(v.w[k].second * 255);
                if (sum) q[0] += 255 - sum;
                for (int x : q) o.b(x); break; }
            case 8: for (float x : (*keepTan)[i]) o.u2(snorm(x)); break;
            }
        }
    }
    o.u4(0); o.b((int)m.s.size());
    for (auto& s : m.s) {
        bool big = n > 65535;
        o.b(4); o.b(0); o.b(0); o.b(big ? 7 : 3); o.u4((uint32_t)s.idx.size() * (big ? 4 : 2)); o.u4((uint32_t)s.idx.size());
        for (auto i : s.idx) if (big) o.u4(i); else o.u2(i);
        o.u4(0);
    }
    o.u4(0); o.b((int)m.bones.size());
    for (auto& b : m.bones) { o.u2((uint32_t)b.size()); o.d += b; }
    o.d += m.tail;
    std::ofstream f(path, std::ios::binary); f.write(o.d.data(), o.d.size());
    if (!f) throw std::runtime_error("cannot write");
}

// ---------------------------------------------------------------- points that share a place
struct Key { uint32_t a, b, c; bool operator==(const Key& k) const { return a == k.a && b == k.b && c == k.c; } };
struct KeyHash { size_t operator()(const Key& k) const { return (k.a * 73856093u) ^ (k.b * 19349663u) ^ (k.c * 83492791u); } };
static vector<uint32_t> weld(const vector<Vert>& v, uint32_t& count) {
    std::unordered_map<Key, uint32_t, KeyHash> seen; seen.reserve(v.size() * 2);
    vector<uint32_t> id(v.size());
    auto bits = [](float f) { f = std::round(f * 4096) + 0.f; uint32_t u; memcpy(&u, &f, 4); return u; };
    for (size_t i = 0; i < v.size(); i++)
        id[i] = seen.try_emplace(Key{bits(v[i].p.x), bits(v[i].p.y), bits(v[i].p.z)}, (uint32_t)seen.size()).first->second;
    count = (uint32_t)seen.size();
    return id;
}

// The normals as they were authored, evened out over the seams between points in one place (within about 40 degrees).
static void smooth(Mesh& m) {
    uint32_t n; auto id = weld(m.v, n);
    vector<vector<uint32_t>> at(n);
    for (uint32_t i = 0; i < m.v.size(); i++) at[id[i]].push_back(i);
    vector<V3> face(m.v.size());
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) {
        V3 a = m.v[s.idx[i]].p, b = m.v[s.idx[i + 1]].p, c = m.v[s.idx[i + 2]].p, f = cross(b - a, c - a);
        for (int k = 0; k < 3; k++) face[s.idx[i + k]] = face[s.idx[i + k]] + f;
    }
    for (size_t i = 0; i < m.v.size(); i++) m.v[i].n = unit(m.v[i].n, unit(face[i]));
    vector<V3> out(m.v.size());
    for (auto& group : at) for (auto i : group) {
        V3 sum; for (auto j : group) if (dot(m.v[i].n, m.v[j].n) > .76f) sum = sum + m.v[j].n;
        out[i] = unit(sum, m.v[i].n);
    }
    for (size_t i = 0; i < out.size(); i++) m.v[i].n = out[i];
}

static Vert between(const Vert& a, const Vert& b) {
    Vert r; r.p = (a.p + b.p) * .5f;
    V3 d = b.p - a.p; float dd = dot(d, d);
    V3 s = a.n + b.n, bent = dd > 1e-12f ? unit(s - d * (2 * dot(d, s) / dd * .5f), unit(s, a.n)) : unit(s, a.n);
    r.n = unit(s * .25f + bent * .5f, a.n);
    for (int k = 0; k < 4; k++) r.uv[k] = (a.uv[k] + b.uv[k]) * .5f;
    for (int k = 0; k < 3; k++) r.c[k] = (a.c[k] + b.c[k]) * .5f;
    std::array<std::pair<int, float>, 8> all; int n = 0;
    for (auto* v : {&a, &b}) for (auto& w : v->w) if (w.second > 0) {
        int k = 0; while (k < n && all[k].first != w.first) k++;
        if (k == n) all[n++] = {w.first, 0.f};
        all[k].second += w.second * .5f;
    }
    std::sort(all.begin(), all.begin() + n, [](auto& x, auto& y) { return x.second != y.second ? x.second > y.second : x.first < y.first; });
    float sum = 0; n = std::min(n, 4); for (int k = 0; k < n; k++) sum += all[k].second;
    for (int k = 0; k < n; k++) r.w[k] = {all[k].first, all[k].second / sum};
    return r;
}

// One round: every edge that bends is split on its curve. Both sides of an edge decide the same, so nothing tears.
static size_t refine(Mesh& m, float lift, float shortest) {
    uint32_t n; auto id = weld(m.v, n);
    vector<V3> pn(n), pp(n); vector<u8> sharp(n, 0); vector<int> first(n, -1);
    for (size_t i = 0; i < m.v.size(); i++) { pn[id[i]] = pn[id[i]] + m.v[i].n; pp[id[i]] = m.v[i].p; }
    for (auto& v : pn) v = unit(v);
    for (size_t i = 0; i < m.v.size(); i++) if (dot(m.v[i].n, pn[id[i]]) < .82f) sharp[id[i]] = 1;
    std::unordered_map<uint64_t, int> uses; uses.reserve(m.v.size() * 4);
    auto key = [](uint32_t a, uint32_t b) { return a < b ? (uint64_t)a << 32 | b : (uint64_t)b << 32 | a; };
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) uses[key(id[s.idx[i + k]], id[s.idx[i + (k + 1) % 3]])]++;
    struct Cut { bool split = false; V3 shift; };
    std::unordered_map<uint64_t, Cut> cuts; cuts.reserve(uses.size() / 2);
    for (auto& [k, used] : uses) {
        uint32_t a = (uint32_t)(k >> 32), b = (uint32_t)k;
        if (a == b) continue;
        V3 d = pp[b] - pp[a]; float l = len(d);
        if (l < shortest || dot(pn[a], pn[b]) < -.2f) continue;
        V3 shift = pn[a] * dot(d, pn[a]) - pn[b] * dot(d, pn[b]);
        shift = shift * -.125f;
        float s = len(shift);
        if (s < lift) continue;
        if (sharp[a] || sharp[b] || used != 2) shift = {};              // a hem or a hard edge keeps its line
        else if (s > l * .16f) shift = shift * (l * .16f / s);
        cuts[k] = {true, shift};
    }
    if (cuts.empty()) return 0;
    std::unordered_map<uint64_t, uint32_t> made; made.reserve(cuts.size() * 2);
    size_t added = 0;
    for (auto& s : m.s) {
        vector<uint32_t> out; out.reserve(s.idx.size() * 2);
        for (size_t i = 0; i < s.idx.size(); i += 3) {
            uint32_t v[3] = {s.idx[i], s.idx[i + 1], s.idx[i + 2]}, e[3]; int mask = 0;
            for (int k = 0; k < 3; k++) {
                uint32_t a = v[k], b = v[(k + 1) % 3];
                auto cut = cuts.find(key(id[a], id[b]));
                if (cut == cuts.end()) continue;
                mask |= 1 << k;
                auto [it, fresh] = made.try_emplace(key(a, b), (uint32_t)m.v.size());
                if (fresh) {
                    bool turn = id[a] > id[b]; Vert x = turn ? between(m.v[b], m.v[a]) : between(m.v[a], m.v[b]);
                    x.p = (pp[std::min(id[a], id[b])] + pp[std::max(id[a], id[b])]) * .5f + cut->second.shift;
                    m.v.push_back(x);
                }
                e[k] = it->second;
            }
            auto tri = [&](uint32_t a, uint32_t b, uint32_t c) { out.insert(out.end(), {a, b, c}); };
            if (!mask) { tri(v[0], v[1], v[2]); continue; }
            if (mask == 7) { tri(v[0], e[0], e[2]); tri(e[0], v[1], e[1]); tri(e[2], e[1], v[2]); tri(e[0], e[1], e[2]); added += 3; continue; }
            int bits = (mask & 1) + (mask >> 1 & 1) + (mask >> 2 & 1);
            if (bits == 1) { int k = mask == 1 ? 0 : mask == 2 ? 1 : 2; uint32_t a = v[k], b = v[(k + 1) % 3], c = v[(k + 2) % 3]; tri(a, e[k], c); tri(e[k], b, c); added++; continue; }
            int k = mask == 3 ? 0 : mask == 6 ? 1 : 2;                   // edges k and k+1 are cut; they meet in b
            uint32_t a = v[k], b = v[(k + 1) % 3], c = v[(k + 2) % 3], ab = e[k], bc = e[(k + 1) % 3];
            tri(ab, b, bc);
            if (len(m.v[ab].p - m.v[c].p) < len(m.v[a].p - m.v[bc].p)) { tri(a, ab, c); tri(ab, bc, c); } else { tri(a, ab, bc); tri(a, bc, c); }
            added += 2;
        }
        s.idx.swap(out);
    }
    return added;
}

// ---------------------------------------------------------------- how much sky each point sees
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

static float hash(int x, int y, int z) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffffff) / 16777215.f; }
static float noise(V3 p) {
    int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); float u = p.x - x, v = p.y - y, w = p.z - z;
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); float r = 0;
    for (int i = 0; i < 8; i++) r += hash(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2)) * (i & 1 ? u : 1 - u) * (i & 2 ? v : 1 - v) * (i & 4 ? w : 1 - w);
    return r;
}

static void paint(Mesh& m, const vector<std::string>& kinds) {
    uint32_t n; auto id = weld(m.v, n);
    vector<V3> pp(n), pn(n), sum(n); vector<float> cnt(n, 0), edge(n, 0);
    for (size_t i = 0; i < m.v.size(); i++) { pp[id[i]] = m.v[i].p; pn[id[i]] = pn[id[i]] + m.v[i].n; }
    for (auto& v : pn) v = unit(v);
    vector<std::pair<uint32_t, uint32_t>> links;
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) {
        uint32_t a = id[s.idx[i + k]], b = id[s.idx[i + (k + 1) % 3]]; if (a == b) continue;
        links.push_back({a, b}); float l = len(pp[a] - pp[b]);
        sum[a] = sum[a] + pp[b]; sum[b] = sum[b] + pp[a]; cnt[a]++; cnt[b]++; edge[a] += l; edge[b] += l;
    }
    Bvh bvh(m);
    const int RAYS = 48; vector<V3> dir;                    // cosine-weighted, evenly spread
    for (int i = 0; i < RAYS; i++) { float r = std::sqrt((i + .5f) / RAYS), a = i * 2.399963f; dir.push_back({r * std::cos(a), r * std::sin(a), std::sqrt(1 - r * r)}); }
    vector<float> open(n, 1), bend(n, 0);
    const float FAR_ = 11;
    for (uint32_t i = 0; i < n; i++) {
        if (!cnt[i]) continue;
        V3 N = pn[i], T = unit(cross(std::fabs(N.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, N)), B = cross(N, T);
        float turn = hash(i, 7, 3) * 6.2832f, cs = std::cos(turn), sn = std::sin(turn), got = 0; V3 o = pp[i] + N * .09f;
        for (auto d : dir) {
            float x = d.x * cs - d.y * sn, y = d.x * sn + d.y * cs, h = bvh.hit(o, T * x + B * y + N * d.z, FAR_) / FAR_;
            got += std::sqrt(h);
        }
        open[i] = got / RAYS;
        float e = edge[i] / cnt[i]; if (e > 1e-6f) bend[i] = clampf(dot(sum[i] * (1 / cnt[i]) - pp[i], N) / e * 3, -1, 1);   // + in a fold, - on a ridge
    }
    for (int round = 0; round < 3; round++) {               // even out the grain
        vector<float> a(n, 0), b(n, 0);
        for (auto [p, q] : links) { a[p] += open[q]; a[q] += open[p]; b[p] += bend[q]; b[q] += bend[p]; }
        for (uint32_t i = 0; i < n; i++) if (cnt[i]) { open[i] = open[i] * .5f + a[i] / cnt[i] * .5f; bend[i] = bend[i] * .5f + b[i] / cnt[i] * .5f; }
    }
    vector<int> kind(m.v.size(), 0);
    static const char* NAMES[] = {"plain", "skin", "cloth", "hair", "metal", "leather"};
    for (size_t s = 0; s < m.s.size(); s++) for (int k = 0; k < 6; k++) if (s < kinds.size() && kinds[s] == NAMES[k]) for (auto i : m.s[s].idx) kind[i] = k;
    static const float RIDGE[] = {.05f, .03f, .09f, .12f, .20f, .13f}, FOLD[] = {.18f, .16f, .30f, .30f, .32f, .30f}, GRAIN[] = {.02f, .025f, .06f, .10f, .05f, .10f};
    for (size_t i = 0; i < m.v.size(); i++) {
        int k = kind[i]; uint32_t p = id[i]; float a = clampf(.36f + .70f * open[p], .36f, 1);
        float g = .93f - std::max(bend[p], 0.f) * FOLD[k] + std::max(-bend[p], 0.f) * RIDGE[k];
        g += (noise(pp[p] * .33f) * .65f + noise(pp[p] * 1.1f) * .35f - .5f) * 2 * GRAIN[k];
        float deep = 1 - a;                                 // skin glows red in its creases, everything else goes a little warm
        float tint[3] = {1 + deep * (k == 1 ? .42f : .12f), 1 - deep * (k == 1 ? .10f : 0), 1 - deep * (k == 1 ? .12f : .06f)};
        for (int c = 0; c < 3; c++) m.v[i].c[c] = clampf(a * g * tint[c], .12f, 1);
    }
}

static void used(Mesh& m) {                                 // drop points no triangle uses
    vector<uint32_t> to(m.v.size(), ~0u); vector<Vert> v;
    for (auto& s : m.s) for (auto& i : s.idx) { if (to[i] == ~0u) { to[i] = (uint32_t)v.size(); v.push_back(m.v[i]); } i = to[i]; }
    if (!v.empty()) m.v.swap(v);
}

static size_t tris(const Mesh& m) { size_t n = 0; for (auto& s : m.s) n += s.idx.size() / 3; return n; }

static std::string job(const std::string& in, const std::string& out, const std::string& list) {
    vector<std::string> kinds; { std::stringstream ss(list); std::string k; while (std::getline(ss, k, ',')) kinds.push_back(k); }
    Mesh m = load(in); size_t before = tris(m), points = m.v.size();
    if (m.v.empty() || !before) { std::ifstream a(in, std::ios::binary); std::ofstream b(out, std::ios::binary); b << a.rdbuf(); return "copied"; }
    smooth(m);
    // An outline corner shows from about 0.04 units (a tenth of a pixel in the field, one in the closest shot).
    size_t most = std::max<size_t>(before + 6000, before > 60000 ? before + before / 8 : before * 9 / 4);
    for (float lift : {.05f, .05f, .07f}) {
        Mesh was = m;
        if (!refine(m, lift, .35f)) break;
        if (tris(m) > most) { m = was; if (!refine(m, lift * 3, .5f) || tris(m) > most) { m = was; break; } }
    }
    used(m); paint(m, kinds);
    vector<std::array<float, 4>> t; if (m.tangents) t = tangents(m);
    save(m, out, m.tangents ? &t : nullptr);
    char line[160]; snprintf(line, sizeof line, "points %zu -> %zu, triangles %zu -> %zu", points, m.v.size(), before, tris(m));
    return line;
}

int main(int argc, char** argv) {
    if (argc < 2) { puts("human_remaster JOBS.txt [threads]"); return 2; }
    vector<std::array<std::string, 3>> jobs; std::ifstream f(argv[1]); std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::array<std::string, 3> j; std::stringstream ss(line); for (auto& x : j) std::getline(ss, x, '\t');
        if (!j[1].empty()) jobs.push_back(j);
    }
    int threads = argc > 2 ? atoi(argv[2]) : std::max(1, (int)std::thread::hardware_concurrency() - 6);
    std::atomic<size_t> next{0}, bad{0}; vector<std::string> said(jobs.size()); vector<std::thread> crew;
    for (int t = 0; t < threads; t++) crew.emplace_back([&] {
        for (size_t i; (i = next++) < jobs.size();)
            try { said[i] = job(jobs[i][0], jobs[i][1], jobs[i][2]); } catch (std::exception& e) { said[i] = std::string("FAILED ") + e.what(); bad++; }
    });
    for (auto& t : crew) t.join();
    for (size_t i = 0; i < jobs.size(); i++) printf("%s\t%s\n", jobs[i][1].c_str(), said[i].c_str());
    fprintf(stderr, "%zu models, %zu failed\n", jobs.size(), bad.load());
    return bad ? 1 : 0;
}
