// Reading, posing and writing the engine's .mot files; shared by the C++ motion tools.
#pragma once
#include "mesh.h"
#include <map>
#include <mutex>
struct D3 { double x = 0, y = 0, z = 0; };
static D3 operator+(D3 a, D3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static D3 operator-(D3 a, D3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static D3 operator*(D3 a, double s) { return {a.x * s, a.y * s, a.z * s}; }
static double dot(D3 a, D3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static D3 cross(D3 a, D3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static double len(D3 a) { return std::sqrt(dot(a, a)); }
static D3 unit(D3 a, D3 o = {0, 1, 0}) { double l = len(a); return l < 1e-9 ? o : a * (1 / l); }
struct M3 { D3 r[3]{{1, 0, 0}, {0, 1, 0}, {0, 0, 1}}; };                                   // rows: where x, y, z go (p' = p.x*r0 + p.y*r1 + p.z*r2)
static D3 operator*(D3 p, const M3& m) { return m.r[0] * p.x + m.r[1] * p.y + m.r[2] * p.z; }
static M3 operator*(const M3& a, const M3& b) { M3 o; for (int i = 0; i < 3; i++) o.r[i] = a.r[i] * b; return o; }      // first a, then b
static M3 T(const M3& m) { return {{{m.r[0].x, m.r[1].x, m.r[2].x}, {m.r[0].y, m.r[1].y, m.r[2].y}, {m.r[0].z, m.r[1].z, m.r[2].z}}}; }
struct Q { double w = 1, x = 0, y = 0, z = 0; };
static Q norm(Q a) { double l = std::sqrt(a.w * a.w + a.x * a.x + a.y * a.y + a.z * a.z); return l < 1e-9 ? Q{} : Q{a.w / l, a.x / l, a.y / l, a.z / l}; }
static M3 mat(Q q) { double w = q.w, x = q.x, y = q.y, z = q.z; return {{{1 - 2 * y * y - 2 * z * z, 2 * x * y + 2 * w * z, 2 * x * z - 2 * w * y}, {2 * x * y - 2 * w * z, 1 - 2 * x * x - 2 * z * z, 2 * y * z + 2 * w * x}, {2 * x * z + 2 * w * y, 2 * y * z - 2 * w * x, 1 - 2 * x * x - 2 * y * y}}}; }
static Q quat(const M3& m) {
    double a = m.r[0].x, b = m.r[1].y, c = m.r[2].z, t = a + b + c; Q q;
    if (t > 0) { double s = std::sqrt(t + 1) * 2; q = {s / 4, (m.r[1].z - m.r[2].y) / s, (m.r[2].x - m.r[0].z) / s, (m.r[0].y - m.r[1].x) / s}; }
    else if (a > b && a > c) { double s = std::sqrt(1 + a - b - c) * 2; q = {(m.r[1].z - m.r[2].y) / s, s / 4, (m.r[0].y + m.r[1].x) / s, (m.r[2].x + m.r[0].z) / s}; }
    else if (b > c) { double s = std::sqrt(1 + b - a - c) * 2; q = {(m.r[2].x - m.r[0].z) / s, (m.r[0].y + m.r[1].x) / s, s / 4, (m.r[1].z + m.r[2].y) / s}; }
    else { double s = std::sqrt(1 + c - a - b) * 2; q = {(m.r[0].y - m.r[1].x) / s, (m.r[2].x + m.r[0].z) / s, (m.r[1].z + m.r[2].y) / s, s / 4}; }
    return norm(q);
}
static Q slerp(Q a, Q b, double t) { double d = a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z; if (d < 0) b = {-b.w, -b.x, -b.y, -b.z}, d = -d; double u = 1 - t, v = t; if (d < .9995) { double g = std::acos(d); u = std::sin(u * g) / std::sin(g); v = std::sin(t * g) / std::sin(g); } return norm({a.w * u + b.w * v, a.x * u + b.x * v, a.y * u + b.y * v, a.z * u + b.z * v}); }
static M3 about(D3 ax, double a) { ax = unit(ax); double s = std::sin(a / 2); return mat(norm({std::cos(a / 2), ax.x * s, ax.y * s, ax.z * s})); }
static M3 fromTo(D3 a, D3 b) { a = unit(a); b = unit(b); D3 c = cross(a, b); double d = dot(a, b); if (d < -.9999) return about(std::fabs(a.x) < .8 ? cross(a, {1, 0, 0}) : cross(a, {0, 1, 0}), 3.14159265); return mat(norm({1 + d, c.x, c.y, c.z})); }

struct Pose { D3 p, s{1, 1, 1}; Q q; };
struct Part { std::string name; u8 id, parent; bool pivot; float piv[3], bind[16], length; int start; vector<Pose> k; };
struct Motion { u8 ver; vector<Part> part; vector<u8> rest; };
static double halfIn(uint16_t h) { int e = h >> 10 & 31, m = h & 1023; double v = e == 0 ? std::ldexp(m, -24) : e == 31 ? 0 : std::ldexp(1024 + m, e - 25); return h & 0x8000 ? -v : v; }
static uint16_t halfOut(double v) { uint16_t s = std::signbit(v) ? 0x8000 : 0; v = std::fabs(v); if (v < std::ldexp(1, -24)) return s; int e; std::frexp(v, &e); e += 14; if (e <= 0) return s | (uint16_t)std::lround(std::ldexp(v, 24)); int m = (int)std::lround(std::ldexp(v, 25 - e)); if (m == 2048) { m = 1024; e++; } if (e > 30) return s | 0x7bff; return s | (uint16_t)(e << 10 | (m - 1024)); }
struct Rd { vector<u8> d; size_t o = 0; u8 b() { return d.at(o++); } int s() { int v = b() << 8; v |= b(); return (int16_t)v; } uint32_t i() { uint32_t v = 0; for (int k = 0; k < 4; k++) v = v << 8 | b(); return v; } float f() { uint32_t v = i(); float r; memcpy(&r, &v, 4); return r; } double h() { return halfIn((uint16_t)s()); } std::string t() { int n = s() & 0xffff; std::string r; while (n--) r += (char)b(); return r; } };
struct Wr { vector<u8> d; void b(int v) { d.push_back((u8)v); } void s(int v) { b(v >> 8); b(v); } void i(uint32_t v) { s(v >> 16); s(v & 0xffff); } void f(float v) { uint32_t r; memcpy(&r, &v, 4); i(r); } void t(const std::string& v) { s((int)v.size()); for (char c : v) b(c); } };
static Motion read(const std::string& path, bool normalizeRotations = true) {
    std::ifstream f(path, std::ios::binary); Rd r; r.d.assign(std::istreambuf_iterator<char>(f), {}); if (r.d.size() < 8 || memcmp(r.d.data(), "SMOT", 4)) throw std::runtime_error("not a motion"); r.o = 4;
    Motion m; m.ver = r.b(); int n = r.b();
    for (int i = 0; i < n; i++) { Part p; p.name = r.t(); p.id = r.b(); p.parent = r.b(); p.pivot = r.b() != 0; if (p.pivot) for (auto& v : p.piv) v = r.f(); for (auto& v : p.bind) v = r.f(); p.length = r.f(); p.start = r.s(); int end = r.s(); Pose k;
        for (int j = p.start; j <= end; j++) { int g = r.b(); if (!(g & 1)) k.p.x = r.h(), k.p.y = r.h(), k.p.z = r.h(); if (!(g & 2)) k.s.x = r.h(), k.s.y = r.h(), k.s.z = r.h(); if (!(g & 4)) { Q q; q.w = r.h(); q.x = r.h(); q.y = r.h(); q.z = r.h(); k.q = normalizeRotations ? norm(q) : q; } p.k.push_back(k); }
        if (r.i()) throw std::runtime_error("timeline misread"); m.part.push_back(p); }
    m.rest.assign(r.d.begin() + r.o, r.d.end()); return m;
}
static void write(const Motion& m, const std::string& path) {
    Wr w; for (char c : {'S', 'M', 'O', 'T'}) w.b(c); w.b(m.ver); w.b((int)m.part.size());
    for (auto& p : m.part) { w.t(p.name); w.b(p.id); w.b(p.parent); w.b(p.pivot); if (p.pivot) for (auto v : p.piv) w.f(v); for (auto v : p.bind) w.f(v); w.f(p.length); w.s(p.start); w.s(p.start + (int)p.k.size() - 1);
        uint16_t was[10]; bool first = true; for (auto& k : p.k) { double v[10] = {k.p.x, k.p.y, k.p.z, k.s.x, k.s.y, k.s.z, k.q.w, k.q.x, k.q.y, k.q.z}; uint16_t h[10]; for (int j = 0; j < 10; j++) h[j] = halfOut(v[j]);
            int g = first ? 0 : (memcmp(h, was, 6) ? 0 : 1) | (memcmp(h + 3, was + 3, 6) ? 0 : 2) | (memcmp(h + 6, was + 6, 8) ? 0 : 4); w.b(g); for (int j = 0; j < 10; j++) if (!(g & (j < 3 ? 1 : j < 6 ? 2 : 4))) w.s(h[j]); memcpy(was, h, 20); first = false; }
        w.i(0); }
    w.d.insert(w.d.end(), m.rest.begin(), m.rest.end()); std::ofstream f(path, std::ios::binary); f.write((const char*)w.d.data(), w.d.size());
}
struct X { M3 r; D3 p; double size = 1; };                                              // where a bone is
struct Clip { int st, en; bool loop; int fist; };        // fist 1: clenched, 2: pointing
struct Rig {
    Motion& m; std::map<std::string, int> at; vector<int> up; explicit Rig(Motion& m) : m(m) { std::map<int, int> id; for (size_t i = 0; i < m.part.size(); i++) at[m.part[i].name] = (int)i, id[m.part[i].id] = (int)i; for (auto& p : m.part) up.push_back(p.parent && id.count(p.parent - 1) ? id[p.parent - 1] : -1); }
    X local(int b, int f) const { auto& k = m.part[b].k[std::min(f, (int)m.part[b].k.size() - 1)]; M3 o = mat(k.q); o.r[0] = o.r[0] * (k.s.x < 0 ? -1 : 1); o.r[1] = o.r[1] * (k.s.y < 0 ? -1 : 1); o.r[2] = o.r[2] * (k.s.z < 0 ? -1 : 1); return {o, k.p, std::max({std::fabs(k.s.x), std::fabs(k.s.y), std::fabs(k.s.z)})}; }    // (some bones are kept mirrored)
    X world(int b, int f) const { X x = local(b, f); for (int u = up[b]; u >= 0; u = up[u]) { X y = local(u, f); x.p = x.p * y.r + y.p; x.r = x.r * y.r; } return x; }
    X bind(int b) const { auto& v = m.part[b].bind; X x; for (int i = 0; i < 3; i++) x.r.r[i] = unit(D3{v[i * 4], v[i * 4 + 1], v[i * 4 + 2]}); x.p = {v[12], v[13], v[14]}; return x; }
    bool has(const std::string& n) const { return at.count(n) > 0; }
};
static double soft(double x) { x = std::clamp(x, 0., 1.); return x * x * (3 - 2 * x); }
static void smooth(vector<double>& v, bool loop, double sigma) { int n = (int)v.size(), r = std::max(1, (int)(sigma * 2.5)); vector<double> o(n); for (int i = 0; i < n; i++) { double s = 0, w = 0; for (int k = -r; k <= r; k++) { int j = i + k; if (loop) j = ((j % n) + n) % n; else j = std::clamp(j, 0, n - 1); double g = std::exp(-k * k / (2 * sigma * sigma)); s += v[j] * g; w += g; } o[i] = s / w; } v = o; }

// ---- one hand through one clip
static void setWorld(Rig& r, int b, int f, const M3& world) { X p = r.up[b] >= 0 ? r.world(r.up[b], f) : X{}; auto& k = r.m.part[b].k[f]; M3 o = world * T(p.r); o.r[0] = o.r[0] * (k.s.x < 0 ? -1 : 1); o.r[1] = o.r[1] * (k.s.y < 0 ? -1 : 1); o.r[2] = o.r[2] * (k.s.z < 0 ? -1 : 1); k.q = quat(o); }
