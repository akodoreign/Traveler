// The craftsman's bench: small tools to build things out of real parts (lofts, cords, plates, studs, carved forms),
// all painted from one shared picture of materials (tools/cpp/craft_paint.h). Used by weapon_forge.cpp and wear_forge.cpp.
// Units: a person is about 113 tall. Every piece is closed, so its volume tells which side is out.
#pragma once
#include "mesh.h"
#include <functional>
static const float PI = 3.14159265f, TAU = 6.2831853f;
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V3 mix(V3 a, V3 b, float t) { return a + (b - a) * t; }
static float step3(float a, float b, float x) { x = clampf((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static V3 mul(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float toLinear(float v) { return v <= .04045f ? v / 12.92f : std::pow((v + .055f) / 1.055f, 2.4f); }
static V3 hexColor(const std::string& s) { uint32_t v = (uint32_t)std::stoul(s, 0, 16); return {toLinear((v >> 16 & 255) / 255.f), toLinear((v >> 8 & 255) / 255.f), toLinear((v & 255) / 255.f)}; }

struct Strip { float y0, y1; };                             // a band of the material picture: v = 0..1 lies between (picture parts)
struct Move { V3 x{1, 0, 0}, y{0, 1, 0}, z{0, 0, 1}, o; V3 operator()(V3 p) const { return x * p.x + y * p.y + z * p.z + o; }
    Move then(const Move& b) const { auto d = [&](V3 p) { return b.x * p.x + b.y * p.y + b.z * p.z; }; Move r; r.x = d(x); r.y = d(y); r.z = d(z); r.o = b(o); return r; } };
static Move at(V3 o) { Move m; m.o = o; return m; }
static Move frame(V3 o, V3 along, V3 side) { Move m; m.y = unit(along); m.x = unit(side - m.y * dot(side, m.y), {1, 0, 0}); m.z = cross(m.x, m.y); m.o = o; return m; }   // y runs along
static Move turnY(float a) { Move m; m.x = {std::cos(a), 0, -std::sin(a)}; m.z = {std::sin(a), 0, std::cos(a)}; return m; }

struct Corner3 { V3 p; float u, v; V3 c; };
struct Tri3 { Corner3 k[3]; int bone, patch; };
struct Ring { vector<V3> p; float u = 0; V3 c{1, 1, 1}; vector<V3> each; };

struct Craft {
    vector<Tri3> t; vector<float> crease; int bone = 0, surface = 0; Strip strip{0, 1}; V3 tint{1, 1, 1}; Move move; float density = 32, wide = 2048;     // density: picture points for one unit of length
    vector<int> surfaceOf;
    vector<Tri3> piece;
    float U(float length) const { return length * density / wide; }
    void tri(Corner3 a, Corner3 b, Corner3 c) { piece.push_back({{a, b, c}, bone, 0}); }
    // close one piece: put it in place, turn its faces outward
    void done(float angle = 42) {
        double vol = 0; V3 mid; for (auto& q : piece) mid = mid + q.k[0].p; if (!piece.empty()) mid = mid * (1.f / piece.size());
        for (auto& q : piece) vol += dot(q.k[0].p - mid, cross(q.k[1].p - mid, q.k[2].p - mid));
        if (dot(cross(move.x, move.y), move.z) < 0) vol = -vol;     // (a mirrored place)
        for (auto& q : piece) { if (vol < 0) std::swap(q.k[1], q.k[2]); float fold = std::floor((q.k[0].v + q.k[1].v + q.k[2].v) / 3); for (auto& c : q.k) { c.v -= fold; if ((int)fold & 1) c.v = 1 - c.v; c.v = clampf(c.v, 0, 1); }   // (a picture that goes round more than once runs there and back)
            for (auto& c : q.k) { c.p = move(c.p); c.v = strip.y0 + (strip.y1 - strip.y0) * c.v; c.c = mul(c.c, tint); } q.patch = (int)crease.size(); t.push_back(q); }
        piece.clear(); crease.push_back(std::cos(angle * .0174533f)); surfaceOf.push_back(surface);
    }
    // rings joined to a skin; closed round; the ends closed by a fan (domed ends belong into the rings)
    void loft(const vector<Ring>& r, bool capA = true, bool capB = true, float vScale = 0, float angle = 42, bool closed = true, float vOff = 0) {
        size_t n = r.size(), m = r[0].p.size();
        vector<float> v(m + 1, 0); { size_t w = n / 2; float s = 0; for (size_t j = 0; j < (closed ? m : m - 1); j++) { s += len(r[w].p[(j + 1) % m] - r[w].p[j]); v[j + 1] = s; } if (vScale <= 0) vScale = std::max(1.f, std::round(s * density / ((strip.y1 - strip.y0) * wide))); for (auto& x : v) x = vOff + x / std::max(s, 1e-6f) * vScale; for (float k = 1; k < vScale; k++) { size_t b = 1; for (size_t j = 1; j < m; j++) if (std::fabs(v[j] - k) < std::fabs(v[b] - k)) b = j; v[b] = k; } }
        auto C = [&](size_t i, size_t j) { size_t k = j % m; return Corner3{r[i].p[k], r[i].u, v[j], r[i].each.empty() ? r[i].c : r[i].each[k]}; };
        for (size_t i = 0; i + 1 < n; i++) for (size_t j = 0; j < (closed ? m : m - 1); j++) { auto a = C(i, j), b = C(i, j + 1), c = C(i + 1, j), d = C(i + 1, j + 1); if (len(a.p - d.p) < len(b.p - c.p)) { tri(a, b, d); tri(a, d, c); } else { tri(a, b, c); tri(b, d, c); } }
        auto cap = [&](size_t i, bool flip) { V3 c; for (auto& p : r[i].p) c = c + p; c = c * (1.f / m); Corner3 mid{c, r[i].u, .5f, r[i].c}; for (size_t j = 0; j < m; j++) { auto a = C(i, j), b = C(i, j + 1); a.u += U(len(a.p - c)) ; b.u = a.u; if (flip) tri(mid, b, a); else tri(mid, a, b); } };
        if (closed && capA) cap(0, false); if (closed && capB) cap(n - 1, true);
        done(angle);
    }
    // a skin of one's own making, open at its rim (thin leaves: give both sides)
    void sheet(int n, int m, const std::function<Corner3(int, int)>& f, float angle = 42) {
        for (int i = 0; i + 1 < n; i++) for (int j = 0; j + 1 < m; j++) { auto a = f(i, j), b = f(i, j + 1), c = f(i + 1, j), d = f(i + 1, j + 1); tri(a, b, d); tri(a, d, c); }
        double keep = 0; (void)keep; size_t first = t.size(); done(angle); (void)first;
    }
    // round things turned on a lathe: (height, radius) pairs along y
    void lathe(const vector<std::pair<float, float>>& prof, int sides = 24, float squash = 1, float vScale = 0, float angle = 42) {
        vector<Ring> r; float s = 0; for (size_t i = 0; i < prof.size(); i++) { if (i) s += std::hypot(prof[i].first - prof[i - 1].first, prof[i].second - prof[i - 1].second); Ring g; g.u = U(s); for (int j = 0; j < sides; j++) { float a = TAU * j / sides; g.p.push_back({prof[i].second * std::cos(a), prof[i].first, prof[i].second * squash * std::sin(a)}); } r.push_back(g); }
        loft(r, true, true, vScale, angle);
    }
    // a cord (or wire, or rod) along points; radius may change
    void cord(const vector<V3>& path, const std::function<float(float)>& radius, int sides = 8, bool loop = false, float vScale = 1) {
        size_t n = path.size(); vector<Ring> r; V3 side; float s = 0;
        for (size_t i = 0; i < n + (loop ? 1 : 0); i++) {
            size_t k = i % n; V3 a = loop ? path[(k + n - 1) % n] : path[k ? k - 1 : 0], b = loop ? path[(k + 1) % n] : path[std::min(k + 1, n - 1)], d = unit(b - a);
            if (!i) side = unit(cross(d, std::fabs(d.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0})); else { side = unit(side - d * dot(side, d), side); s += len(path[k] - path[(k + n - 1) % n]); }
            V3 up = cross(side, d); Ring g; g.u = U(s); float R = radius((float)i / (n - (loop ? 0 : 1))); for (int j = 0; j < sides; j++) { float q = TAU * j / sides; g.p.push_back(path[k] + side * (R * std::cos(q)) + up * (R * std::sin(q))); } r.push_back(g); }
        if (loop) { Ring& a = r.front(); Ring& z = r.back(); size_t best = 0; float bd = 1e9f; for (size_t o = 0; o < a.p.size(); o++) { float d = len(z.p[0] - a.p[o]); if (d < bd) { bd = d; best = o; } } auto keep = z.p; for (size_t j = 0; j < a.p.size(); j++) z.p[j] = a.p[(j + best) % a.p.size()]; }
        loft(r, !loop, !loop, vScale, 60);
    }
    void cord(const vector<V3>& path, float radius, int sides = 8, bool loop = false) { cord(path, [=](float) { return radius; }, sides, loop); }
    // a flat band along points; out(i): the way its face looks; over: how high the middle stands
    void band(const vector<V3>& path, const vector<V3>& out, const std::function<float(float)>& width, float thick, float over = .35f) {
        size_t n = path.size(); vector<Ring> r; float s = 0; const float X[8] = {-.5f, -.44f, -.2f, .2f, .44f, .5f, .4f, -.4f}, H[8] = {.35f, .8f, 1, 1, .8f, .35f, 0, 0};
        for (size_t i = 0; i < n; i++) { V3 d = unit(path[std::min(i + 1, n - 1)] - path[i ? i - 1 : 0]), o = unit(out[i] - d * dot(out[i], d)), w = cross(d, o); if (i) s += len(path[i] - path[i - 1]); Ring g; g.u = U(s); float W = width((float)i / (n - 1)); for (int j = 0; j < 8; j++) g.p.push_back(path[i] + w * (W * X[j]) + o * (thick * (H[j] * (1 - over) + (H[j] > .9f ? over : 0)))); r.push_back(g); }
        vector<float> keep; loft(r, true, true, 1, 50);
    }
    // a rounded stud: ry high, rx wide, standing along +y at the origin of move
    void dome(float rx, float ry, float rz, int sides = 12, int rows = 4) {
        vector<Ring> r; for (int i = 0; i <= rows; i++) { float a = PI / 2 * i / rows; Ring g; g.u = U(rx * a); for (int j = 0; j < sides; j++) { float q = TAU * j / sides; float c = i == rows ? .02f : std::cos(a); g.p.push_back({rx * c * std::cos(q), ry * std::sin(a), rz * c * std::sin(q)}); } r.push_back(g); }
        loft(r, true, true, 1, 60);
    }
    void ball(V3 c, float rx, float ry, float rz, int sides = 14, int rows = 8) {
        vector<Ring> r; for (int i = 0; i <= rows; i++) { float a = -PI / 2 + PI * i / rows; Ring g; g.u = U(rx * (a + 2)); float k = i == 0 || i == rows ? .02f : std::cos(a); for (int j = 0; j < sides; j++) { float q = TAU * j / sides; g.p.push_back({c.x + rx * k * std::cos(q), c.y + ry * std::sin(a), c.z + rz * k * std::sin(q)}); } r.push_back(g); }
        loft(r, true, true, 1, 70);
    }
    // a flat figure cut from plate (outline in x,y; thick along z, both edges bevelled)
    void plate(vector<std::array<float, 2>> o, float thick, float bevel = .08f, float dome = 0) {
        size_t n = o.size(); float area = 0; for (size_t i = 0; i < n; i++) { auto a = o[i], b = o[(i + 1) % n]; area += a[0] * b[1] - b[0] * a[1]; } if (area < 0) std::reverse(o.begin(), o.end());
        vector<std::array<float, 2>> in(n); for (size_t i = 0; i < n; i++) { auto a = o[(i + n - 1) % n], b = o[i], c = o[(i + 1) % n]; float x1 = b[0] - a[0], y1 = b[1] - a[1], x2 = c[0] - b[0], y2 = c[1] - b[1], l1 = std::hypot(x1, y1) + 1e-9f, l2 = std::hypot(x2, y2) + 1e-9f, nx = -(y1 / l1 + y2 / l2), ny = x1 / l1 + x2 / l2, l = nx * nx + ny * ny, k = 2 * bevel / std::max(l, .5f); in[i] = {b[0] + nx * k, b[1] + ny * k}; }
        vector<int> left(n), T; for (size_t i = 0; i < n; i++) left[i] = (int)i;
        auto cr = [&](int a, int b, int c) { return (o[b][0] - o[a][0]) * (o[c][1] - o[a][1]) - (o[b][1] - o[a][1]) * (o[c][0] - o[a][0]); };
        while (left.size() > 2) { bool cut = false; size_t m = left.size(), pick = 0; float bestq = -1; for (size_t i = 0; i < m; i++) { int a = left[(i + m - 1) % m], b = left[i], c = left[(i + 1) % m]; float A = cr(a, b, c); if (A <= 1e-9f) continue; bool good = true; for (int q : left) if (q != a && q != b && q != c && cr(a, b, q) >= -1e-9f && cr(b, c, q) >= -1e-9f && cr(c, a, q) >= -1e-9f) { good = false; break; } if (!good) continue; float e = std::hypot(o[a][0] - o[c][0], o[a][1] - o[c][1]), q = A / (e * e + 1e-6f); if (q > bestq) { bestq = q; pick = i; cut = true; } } if (!cut) { if (m > 3) { left.erase(left.begin()); continue; } break; } T.push_back(left[(pick + m - 1) % m]); T.push_back(left[pick]); T.push_back(left[(pick + 1) % m]); left.erase(left.begin() + pick); }
        float lo = 1e9f, hi = -1e9f; for (auto& q : o) { lo = std::min(lo, q[1]); hi = std::max(hi, q[1]); } auto K = [&](std::array<float, 2> q, float z) { return Corner3{{q[0], q[1], z}, U(q[0]), clampf((q[1] - lo) / (hi - lo + 1e-6f), 0, 1), {1, 1, 1}}; };
        float h = thick / 2, e = h - std::min(bevel, h * .8f); (void)dome;
        for (size_t i = 0; i < T.size(); i += 3) { tri(K(in[T[i]], h), K(in[T[i + 1]], h), K(in[T[i + 2]], h)); tri(K(in[T[i]], -h), K(in[T[i + 2]], -h), K(in[T[i + 1]], -h)); }
        for (size_t i = 0; i < n; i++) { size_t j = (i + 1) % n; auto quad = [&](Corner3 a, Corner3 b, Corner3 c, Corner3 d) { tri(a, b, c); tri(a, c, d); }; quad(K(o[i], e), K(o[j], e), K(in[j], h), K(in[i], h)); quad(K(o[i], -e), K(o[j], -e), K(o[j], e), K(o[i], e)); quad(K(in[i], -h), K(in[j], -h), K(o[j], -e), K(o[i], -e)); }
        done(30);
    }

    // ------------------------------------------------ the finished model: normals, shade in the corners, points shared
    Mesh finish(const vector<std::string>& bones, int surfaces = 1, float reach = 5, float dark = .75f) {
        size_t n = t.size(); vector<V3> fn(n); for (size_t i = 0; i < n; i++) fn[i] = cross(t[i].k[1].p - t[i].k[0].p, t[i].k[2].p - t[i].k[0].p);
        struct K { int a, b, c, p; bool operator==(const K& o) const { return a == o.a && b == o.b && c == o.c && p == o.p; } }; struct KH { size_t operator()(const K& k) const { return ((size_t)k.a * 73856093u) ^ ((size_t)k.b * 19349663u) ^ ((size_t)k.c * 83492791u) ^ ((size_t)k.p * 2654435761u); } };
        std::unordered_map<K, vector<uint32_t>, KH> at_; auto key = [&](V3 p, int patch) { return K{(int)std::lround(p.x * 2048), (int)std::lround(p.y * 2048), (int)std::lround(p.z * 2048), patch}; };
        for (uint32_t i = 0; i < n; i++) for (int j = 0; j < 3; j++) at_[key(t[i].k[j].p, t[i].patch)].push_back(i * 3 + j);
        vector<V3> cn(n * 3); for (auto& g : at_) for (auto c : g.second) { V3 s; V3 a = unit(fn[c / 3]); float cr = crease[t[c / 3].patch]; for (auto d : g.second) { V3 b = unit(fn[d / 3]); if (dot(a, b) >= cr) { auto& T = t[d / 3]; int q = d % 3; V3 e = unit(T.k[(q + 1) % 3].p - T.k[q].p), f = unit(T.k[(q + 2) % 3].p - T.k[q].p); s = s + b * std::acos(clampf(dot(e, f), -1, 1)); } } cn[c] = unit(s, a); }
        Mesh m; m.uvdim = 2; m.weights = true; m.bones = bones; m.s.resize(surfaces); m.tail = std::string(9, '\0');
        struct VK { int q[12]; bool operator==(const VK& o) const { return !memcmp(q, o.q, sizeof q); } }; struct VH { size_t operator()(const VK& k) const { size_t h = 1469598103934665603ull; for (int x : k.q) h = (h ^ (uint32_t)x) * 1099511628211ull; return h; } }; std::unordered_map<VK, uint32_t, VH> seen;
        for (uint32_t i = 0; i < n; i++) { if (len(fn[i]) < 1e-9f) continue; uint32_t id[3]; for (int j = 0; j < 3; j++) { auto& c = t[i].k[j]; V3 N = cn[i * 3 + j]; auto r = [](float x, float s) { return (int)std::lround(x * s); }; VK k{{r(c.p.x, 2048), r(c.p.y, 2048), r(c.p.z, 2048), r(N.x, 200), r(N.y, 200), r(N.z, 200), r(c.u, 8192), r(c.v, 8192), r(c.c.x, 400), r(c.c.y, 400), r(c.c.z, 400), t[i].bone * 8 + surfaceOf[t[i].patch]}}; auto f = seen.try_emplace(k, (uint32_t)m.v.size()); if (f.second) { Vert v; v.p = c.p; v.n = N; v.uv[0] = c.u; v.uv[1] = c.v; v.c[0] = c.c.x; v.c[1] = c.c.y; v.c[2] = c.c.z; v.w[0] = {t[i].bone, 1.f}; m.v.push_back(v); } id[j] = f.first->second; } if (id[0] != id[1] && id[1] != id[2] && id[0] != id[2]) for (int j = 0; j < 3; j++) m.s[surfaceOf[t[i].patch]].idx.push_back(id[j]); }
        shade(m, reach, dark); return m;
    }
    // how much of the sky every point sees (rays through a tree of boxes), multiplied into its colour
    static void shade(Mesh& m, float reach, float dark) {
        struct Box { V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; int a = -1, b = -1, first = 0, count = 0; };
        struct T { V3 a, e, f; int bone; }; vector<T> tr; for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) { auto& A = m.v[s.idx[i]]; tr.push_back({A.p, m.v[s.idx[i + 1]].p - A.p, m.v[s.idx[i + 2]].p - A.p, A.w[0].first}); }
        vector<Box> box; vector<int> ord(tr.size()); for (size_t i = 0; i < ord.size(); i++) ord[i] = (int)i;
        std::function<int(int, int)> build = [&](int a, int b) { int id = (int)box.size(); box.push_back({}); Box x; for (int i = a; i < b; i++) { auto& q = tr[ord[i]]; for (V3 p : {q.a, q.a + q.e, q.a + q.f}) { x.lo = {std::min(x.lo.x, p.x), std::min(x.lo.y, p.y), std::min(x.lo.z, p.z)}; x.hi = {std::max(x.hi.x, p.x), std::max(x.hi.y, p.y), std::max(x.hi.z, p.z)}; } } if (b - a <= 6) { x.first = a; x.count = b - a; } else { V3 d = x.hi - x.lo; int k = d.x > d.y ? (d.x > d.z ? 0 : 2) : d.y > d.z ? 1 : 2; int mid = (a + b) / 2; auto c = [&](int i) { auto& q = tr[i]; return (q.a + q.e * .333f + q.f * .333f)[k]; }; std::nth_element(ord.begin() + a, ord.begin() + mid, ord.begin() + b, [&](int i, int j) { return c(i) < c(j); }); x.a = build(a, mid); x.b = build(mid, b); } box[id] = x; return id; };
        if (tr.empty()) return; build(0, (int)tr.size());
        const int R = 40; vector<V3> dir; for (int i = 0; i < R; i++) { float z = 1 - (i + .5f) / R, r = std::sqrt(1 - z * z), a = i * 2.399963f; dir.push_back({r * std::cos(a), r * std::sin(a), z}); }
        std::unordered_map<Key, float, KeyHash> known; vector<float> got(m.v.size());
        std::atomic<size_t> next{0}; auto work = [&] { for (size_t i; (i = next++) < m.v.size();) { auto& v = m.v[i]; V3 n = v.n, s = unit(cross(std::fabs(n.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, n)), u = cross(n, s), o = v.p + n * .02f; float sum = 0, all = 0; for (auto& d : dir) { V3 q = s * d.x + u * d.y + n * d.z; float w = d.z + .15f, hit = reach; all += w; int st[64], top = 0; st[top++] = 0; V3 inv{1 / (std::fabs(q.x) < 1e-7f ? 1e-7f : q.x), 1 / (std::fabs(q.y) < 1e-7f ? 1e-7f : q.y), 1 / (std::fabs(q.z) < 1e-7f ? 1e-7f : q.z)}; while (top) { const Box& b = box[st[--top]]; float t0 = 0, t1 = hit; for (int k = 0; k < 3; k++) { float a = (b.lo[k] - o[k]) * inv[k], c = (b.hi[k] - o[k]) * inv[k]; if (a > c) std::swap(a, c); t0 = std::max(t0, a); t1 = std::min(t1, c); } if (t0 > t1) continue; if (b.count) { for (int k = b.first; k < b.first + b.count; k++) { auto& T_ = tr[ord[k]]; if (T_.bone != v.w[0].first) continue; V3 h = cross(q, T_.f); float det = dot(T_.e, h); if (std::fabs(det) < 1e-9f) continue; float f = 1 / det; V3 S = o - T_.a; float U = f * dot(S, h); if (U < 0 || U > 1) continue; V3 Q = cross(S, T_.e); float V = f * dot(q, Q); if (V < 0 || U + V > 1) continue; float d2 = f * dot(T_.f, Q); if (d2 > .01f && d2 < hit) hit = d2; } } else { st[top++] = b.a; st[top++] = b.b; } } sum += w * std::sqrt(hit / reach); } got[i] = 1 - dark * (1 - sum / all); } };
        vector<std::thread> th; for (int i = 0; i < 4; i++) th.emplace_back(work); for (auto& x : th) x.join();
        for (size_t i = 0; i < m.v.size(); i++) for (float& c : m.v[i].c) c = clampf(c * got[i], 0, 1);
    }
};

// -------------------------------------------------------------- useful outlines
static vector<V3> oval(float rx, float rz, int n, float power = 2) {    // round (2) to nearly square (6), in the x-z plane
    vector<V3> o; for (int i = 0; i < n; i++) { float a = TAU * i / n, c = std::cos(a), s = std::sin(a); o.push_back({rx * std::copysign(std::pow(std::fabs(c), 2 / power), c), 0, rz * std::copysign(std::pow(std::fabs(s), 2 / power), s)}); } return o;
}
static vector<V3> curve(const vector<V3>& k, int per, bool loop = false) {   // a smooth line through points
    vector<V3> o; int n = (int)k.size(); for (int i = 0; i < (loop ? n : n - 1); i++) for (int s = 0; s < per; s++) { float t = (float)s / per; auto P = [&](int q) { return loop ? k[(q + n) % n] : k[std::clamp(q, 0, n - 1)]; }; V3 a = P(i - 1), b = P(i), c = P(i + 1), d = P(i + 2); o.push_back((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * (t * t) + (b * 3 - a - c * 3 + d) * (t * t * t)) * .5f); }
    if (!loop) o.push_back(k.back()); return o;
}
