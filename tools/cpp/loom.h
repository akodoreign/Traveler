// The tailor's bench: measures the bodies and sews cloth round them. Every piece is a shell with folds, hems that have thickness,
// fabric coordinates that run with the cloth, painted light in its folds, and the shares of the bones of the skin beneath.
// Units: a person is about 100 tall, front = +x, N side z < 0. Used by loom.cpp.
#pragma once
#include "mesh.h"
#include "bvh.h"
#include <functional>
#include <map>
static const float PI = 3.14159265f, TAU = 6.2831853f;
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V3 mix(V3 a, V3 b, float t) { return a + (b - a) * t; }
static float ramp(float a, float b, float x) { x = clampf((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static float smin(float a, float b, float k) { float h = std::max(k - std::fabs(a - b), 0.f) / k; return std::min(a, b) - h * h * h * k / 6; }
static float hashf(int a, int b = 0) { uint32_t h = (uint32_t)a * 374761393u + (uint32_t)b * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65535.f; }
static float wave(float x, int seed) { int i = (int)std::floor(x); float f = x - i; f = f * f * (3 - 2 * f); return mix(hashf(i, seed), hashf(i + 1, seed), f) * 2 - 1; }

// How far a part of the body reaches round an axis, height by height; hollows are bridged (cloth does not follow them).
struct Round {
    float y0 = 0, dy = .5f, cx = 0, z0 = 0, z1 = 0, ya = 0, yb = 1; int ny = 0; static const int NT = 96; vector<float> r;
    float cz(float y) const { return mix(z0, z1, clampf((y - ya) / (yb - ya), 0, 1)); }
    void measure(const vector<V3>& pts, float low, float high) {
        y0 = low; ny = (int)((high - low) / dy) + 1; vector<float> s((size_t)ny * NT, 0); vector<char> seen(ny, 0);
        for (auto& p : pts) { float f = (p.y - y0) / dy; for (int k = (int)std::floor(f - .6f); k <= (int)std::ceil(f + .6f); k++) if (k >= 0 && k < ny) { seen[k] = 1; float x = p.x - cx, z = p.z - cz(p.y); for (int t = 0; t < NT; t++) { float a = t * TAU / NT; s[(size_t)k * NT + t] = std::max(s[(size_t)k * NT + t], x * std::cos(a) + z * std::sin(a)); } } }
        r.assign((size_t)ny * NT, 0); for (int k = 0; k < ny; k++) { int q = k; for (int d = 0; d < ny && !seen[q]; d++) { if (k - d >= 0 && seen[k - d]) q = k - d; else if (k + d < ny && seen[k + d]) q = k + d; }
            for (int t = 0; t < NT; t++) { float best = 1e9f; for (int u = -NT / 4 + 2; u < NT / 4 - 1; u++) best = std::min(best, s[(size_t)q * NT + (t + u + NT) % NT] / std::cos(u * TAU / NT)); r[(size_t)k * NT + t] = std::max(.05f, best); } }
        for (int pass = 0; pass < 3; pass++) { auto o = r; for (int k = 0; k < ny; k++) for (int t = 0; t < NT; t++) { auto g = [&](int a, int b) { return o[(size_t)std::clamp(a, 0, ny - 1) * NT + (b + NT) % NT]; }; r[(size_t)k * NT + t] = std::max(g(k, t) * .5f + (g(k - 1, t) + g(k + 1, t) + g(k, t - 1) + g(k, t + 1)) * .125f, g(k, t) - .12f); } }
    }
    // how cloth hangs over it: straight down from what sticks out, and slanting up from it
    Round hung(float down, float up, float slopeDown, float slopeUp) const { Round o = *this; int d = (int)(down / dy), u = (int)(up / dy); for (int k = 0; k < ny; k++) for (int t = 0; t < NT; t++) { float m = r[(size_t)k * NT + t]; for (int i = 1; i <= d && k + i < ny; i++) m = std::max(m, r[(size_t)(k + i) * NT + t] - i * dy * slopeDown); for (int i = 1; i <= u && k - i >= 0; i++) m = std::max(m, r[(size_t)(k - i) * NT + t] - i * dy * slopeUp); o.r[(size_t)k * NT + t] = m; } return o; }
    float at(float a, float y) const { float f = clampf((y - y0) / dy, 0, ny - 1.001f), g = a / TAU; g = (g - std::floor(g)) * NT; int k = (int)f, t = (int)g % NT; float u = f - k, v = g - std::floor(g); auto q = [&](int i, int j) { return r[(size_t)i * NT + j % NT]; }; return mix(mix(q(k, t), q(k, t + 1), v), mix(q(k + 1, t), q(k + 1, t + 1), v), u); }
};
struct Bodies {
    vector<Mesh> m; Round torso, hang, both, leg[2], arm[2]; vector<V3> all;
    // how high the skin of neck, shoulders and arms reaches above every place: cloth lies on it and follows its slope
    static const int HX = 48, HZ = 80; vector<float> top; float over(float x, float z) const { float a = clampf((x + 12) * 2, 0, HX - 1.01f), b = clampf((z + 20) * 2, 0, HZ - 1.01f); int i = (int)a, j = (int)b; a -= i; b -= j; auto T = [&](int q, int r) { return top[(size_t)r * HX + q]; }; return mix(mix(T(i, j), T(i + 1, j), a), mix(T(i, j + 1), T(i + 1, j + 1), a), b); }
    float lid(V3 p, float e) const { float hx = over(p.x + .5f, p.z) - over(p.x - .5f, p.z), hz = over(p.x, p.z + .5f) - over(p.x, p.z - .5f); return (p.y - over(p.x, p.z) - e) / std::sqrt(1 + hx * hx + hz * hz); }
    // how far the breast reaches forward (all: every body point above y 60)
    vector<V3> chest; vector<float> fore; static const int FY = 76, FZ = 60; float before(float y, float z) const { float a = clampf((y - 60) * 2, 0, FY - 1.01f), b = clampf((z + 15) * 2, 0, FZ - 1.01f); int i = (int)a, j = (int)b; a -= i; b -= j; auto T = [&](int q, int r) { return fore[(size_t)r * FY + q]; }; return mix(mix(T(i, j), T(i + 1, j), a), mix(T(i, j + 1), T(i + 1, j + 1), a), b); }
    void fronts() { fore.assign((size_t)FY * FZ, -9); for (auto& p : chest) { int i = (int)std::lround((p.y - 60) * 2), j = (int)std::lround((p.z + 15) * 2); if (i >= 0 && j >= 0 && i < FY && j < FZ) { float& t = fore[(size_t)j * FY + i]; t = std::max(t, p.x); } } for (int k = 0; k < 12; k++) { auto w = fore; for (int j = 1; j + 1 < FZ; j++) for (int i = 1; i + 1 < FY; i++) { float s = 0; for (int a = -1; a < 2; a++) for (int c = -1; c < 2; c++) s += w[(size_t)(j + a) * FY + i + c]; float& t = fore[(size_t)j * FY + i]; t = std::max(w[(size_t)j * FY + i] - .05f, s / 9); } } }
    void heights() { top.assign((size_t)HX * HZ, 0); for (auto& p : all) { if (p.x * p.x + p.z * p.z < 4.4f * 4.4f) continue; int i = (int)std::lround((p.x + 12) * 2), j = (int)std::lround((p.z + 20) * 2); if (i >= 0 && j >= 0 && i < HX && j < HZ) { float& t = top[(size_t)j * HX + i]; t = std::max(t, p.y); } } auto step = [&](float fall) { for (int pass = 0; pass < 2; pass++) for (int n = 0; n < HX * HZ; n++) { int q = pass ? HX * HZ - 1 - n : n, i = q % HX, j = q / HX; for (int dx = -1; dx < 2; dx++) for (int dz = -1; dz < 2; dz++) if (i + dx >= 0 && i + dx < HX && j + dz >= 0 && j + dz < HZ) top[q] = std::max(top[q], top[(size_t)(j + dz) * HX + i + dx] - fall * std::sqrt((float)(dx * dx + dz * dz))); } }; step(2.2f); step(2.2f);
        for (int k = 0; k < 8; k++) { auto w = top; for (int j = 1; j + 1 < HZ; j++) for (int i = 1; i + 1 < HX; i++) { float s = 0; for (int dx = -1; dx < 2; dx++) for (int dz = -1; dz < 2; dz++) s += w[(size_t)(j + dz) * HX + i + dx]; float& t = top[(size_t)j * HX + i]; t = std::max(w[(size_t)j * HX + i] - .015f, s / 9); } } }
    explicit Bodies(const vector<std::string>& files) {
        vector<V3> t, b, l[2], a[2]; for (auto& f : files) { m.push_back(load(f)); auto& q = m.back(); std::map<std::string, int> id; for (size_t i = 0; i < q.bones.size(); i++) id[q.bones[i]] = (int)i; vector<char> kind(q.bones.size(), 0); for (auto& [n, i] : id) { if (n.rfind("upper", 0) == 0 || n.rfind("fore", 0) == 0) kind[i] = 1; else if (n.rfind("hand", 0) == 0 || n.find_first_of("0123456789") != std::string::npos) kind[i] = 2; else if (n.rfind("thigh", 0) == 0 || n.rfind("shin", 0) == 0) kind[i] = 3; else if (n.rfind("foot", 0) == 0) kind[i] = 4; }
            auto put = [&](V3 p, float ar, float ha, float lg, float ft) { int s = p.z > 0; if (ar > .5f) a[s].push_back(p); if (ft > 0 && p.y > 4 && p.y < 13 && p.x * p.x + (std::fabs(p.z) - 5.5f) * (std::fabs(p.z) - 5.5f) < 18) l[s].push_back(p); if (ar + ha < .35f && ft < .3f && p.y < 97) { if (lg < .97f || p.y > 50) t.push_back(p); if (p.y < 60) b.push_back(p), (lg > .3f ? (l[s].push_back(p), 0) : 0); } };
            for (auto& s : q.s) for (size_t i = 0; i < s.idx.size(); i += 3) { { V3 A = q.v[s.idx[i]].p, B2 = q.v[s.idx[i + 1]].p, C = q.v[s.idx[i + 2]].p; if (A.y > 59 && A.y < 98.5f) { int n = std::clamp((int)(std::max({len(A - B2), len(B2 - C), len(C - A)}) / .22f) + 1, 1, 24); for (int u = 0; u <= n; u++) for (int v = 0; u + v <= n; v++) { V3 p = A + (B2 - A) * (u / (float)n) + (C - A) * (v / (float)n); if (p.y > 80 && p.y < 98) all.push_back(p); if (p.y > 59) chest.push_back(p); } } } float k[3][5] = {}; for (int j = 0; j < 3; j++) for (auto& [bo, w] : q.v[s.idx[i + j]].w) if (w > 0) k[j][kind[bo]] += w; const float B[4][3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}, {.334f, .333f, .333f}}; for (auto& c : B) { V3 p; float g[5] = {}; for (int j = 0; j < 3; j++) { p = p + q.v[s.idx[i + j]].p * c[j]; for (int z = 0; z < 5; z++) g[z] += k[j][z] * c[j]; } put(p, g[1], g[2], g[3], g[4]); } } }
        heights(); fronts(); torso.measure(t, 48, 97); hang = torso.hung(16, 3, .10f, 1.5f); both.measure(b, 6, 60); for (int s = 0; s < 2; s++) { float sg = s ? 1.f : -1.f; leg[s].z0 = leg[s].z1 = 5.5f * sg; leg[s].measure(l[s], 4, 58); arm[s].ya = 61.5f; arm[s].yb = 93; arm[s].z0 = 13.2f * sg; arm[s].z1 = 11.5f * sg; arm[s].measure(a[s], 62, 93); }
    }
};

struct Point { V3 p, n; float u = 0, v = 0; V3 c{1, 1, 1}; };
struct Piece { vector<V3> p; vector<std::array<int, 3>> t; vector<int> label; int surface = 0; };          // label: which panel a point lies on (how the fabric runs)

// The surface where field = 0, cut where cut < 0 (hems, neck, cuffs).
struct Field { std::function<float(V3)> f; std::function<int(V3)> label; std::function<float(V3, int)> cut; V3 lo, hi; float g = .6f; };
static Piece shell(const Field& F) {
    int nx = (int)((F.hi.x - F.lo.x) / F.g) + 2, ny = (int)((F.hi.y - F.lo.y) / F.g) + 2, nz = (int)((F.hi.z - F.lo.z) / F.g) + 2; vector<float> v((size_t)nx * ny * nz); auto id = [&](int x, int y, int z) { return ((size_t)z * ny + y) * nx + x; }; auto at = [&](int x, int y, int z) { return F.lo + V3{x * F.g, y * F.g, z * F.g}; };
    { vector<std::thread> t; for (int k = 0; k < 4; k++) t.emplace_back([&, k] { for (int z = k; z < nz; z += 4) for (int y = 0; y < ny; y++) for (int x = 0; x < nx; x++) v[id(x, y, z)] = F.f(at(x, y, z)); }); for (auto& q : t) q.join(); }
    Piece o; vector<int> cell(v.size(), -1); auto slope = [&](V3 p) { const float e = .08f; return V3{F.f(p + V3{e, 0, 0}) - F.f(p - V3{e, 0, 0}), F.f(p + V3{0, e, 0}) - F.f(p - V3{0, e, 0}), F.f(p + V3{0, 0, e}) - F.f(p - V3{0, 0, e})} * (.5f / e); };
    for (int z = 0; z + 1 < nz; z++) for (int y = 0; y + 1 < ny; y++) for (int x = 0; x + 1 < nx; x++) { float c[8]; int in = 0; for (int i = 0; i < 8; i++) in += (c[i] = v[id(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2 & 1))]) < 0; if (!in || in == 8) continue; V3 sum; int n = 0; for (int i = 0; i < 8; i++) for (int a = 0; a < 3; a++) { int j = i | 1 << a; if (j == i || (c[i] < 0) == (c[j] < 0)) continue; float t = c[i] / (c[i] - c[j]); V3 p{(float)(i & 1), (float)(i >> 1 & 1), (float)(i >> 2 & 1)}; (a == 0 ? p.x : a == 1 ? p.y : p.z) = t; sum = sum + p; n++; }
        V3 p = at(x, y, z) + sum * (F.g / n), was = p; for (int i = 0; i < 3; i++) { V3 s = slope(p); float l = std::max(dot(s, s), .05f); p = p - s * clampf(F.f(p) / l, -.3f, .3f) * .8f; } if (len(p - was) > F.g) p = was; cell[id(x, y, z)] = (int)o.p.size(); o.p.push_back(p); }
    auto quad = [&](int a, int b, int c, int d, bool flip) { if (a < 0 || b < 0 || c < 0 || d < 0) return; if (flip) std::swap(b, d); if (len(o.p[a] - o.p[c]) < len(o.p[b] - o.p[d])) o.t.push_back({a, b, c}), o.t.push_back({a, c, d}); else o.t.push_back({a, b, d}), o.t.push_back({b, c, d}); };
    for (int z = 1; z + 1 < nz; z++) for (int y = 1; y + 1 < ny; y++) for (int x = 1; x + 1 < nx; x++) { bool in = v[id(x, y, z)] < 0; if (in != (v[id(x + 1, y, z)] < 0)) quad(cell[id(x, y - 1, z - 1)], cell[id(x, y, z - 1)], cell[id(x, y, z)], cell[id(x, y - 1, z)], !in); if (in != (v[id(x, y + 1, z)] < 0)) quad(cell[id(x - 1, y, z - 1)], cell[id(x - 1, y, z)], cell[id(x, y, z)], cell[id(x, y, z - 1)], !in); if (in != (v[id(x, y, z + 1)] < 0)) quad(cell[id(x - 1, y - 1, z)], cell[id(x, y - 1, z)], cell[id(x, y, z)], cell[id(x - 1, y, z)], !in); }
    // cut: triangles across the line are divided there
    for (auto& p : o.p) o.label.push_back(F.label ? F.label(p) : 0); if (F.cut) { vector<float> k(o.p.size()); vector<std::array<int, 3>> t; std::map<std::pair<int, int>, int> mid; for (auto& q : o.t) { int l = o.label[q[0]]; if (o.label[q[1]] == o.label[q[2]]) l = o.label[q[1]]; float c[3]; int in = 0; for (int i = 0; i < 3; i++) in += (c[i] = F.cut(o.p[q[i]], l)) >= 0; if (!in) continue; if (in == 3) { t.push_back(q); continue; }
            auto cross1 = [&](int i, int j) { int a = q[i], b = q[j]; auto [it, fresh] = mid.insert({{std::min(a, b), std::max(a, b)}, (int)o.p.size()}); if (fresh) { o.p.push_back(mix(o.p[a], o.p[b], clampf(c[i] / (c[i] - c[j]), .02f, .98f))); o.label.push_back(l); } return it->second; };
            for (int i = 0; i < 3; i++) { int j = (i + 1) % 3, h = (i + 2) % 3; if (in == 1 && c[i] >= 0) t.push_back({q[i], cross1(i, j), cross1(i, h)}); if (in == 2 && c[i] < 0) { int a = cross1(i, j), b = cross1(i, h); t.push_back({a, q[j], q[h]}); t.push_back({a, q[h], b}); } } } o.t = t; }
    vector<int> to(o.p.size(), -1); vector<V3> p; vector<int> l; for (auto& q : o.t) for (int& i : q) { if (to[i] < 0) to[i] = (int)p.size(), p.push_back(o.p[i]), l.push_back(o.label[i]); i = to[i]; } o.p = p; o.label = l; return o;
}
static vector<V3> normals(const Piece& c) { vector<V3> n(c.p.size()); for (auto& q : c.t) { V3 x = cross(c.p[q[1]] - c.p[q[0]], c.p[q[2]] - c.p[q[0]]); for (int i : q) n[i] = n[i] + x; } for (auto& x : n) x = unit(x); return n; }
static vector<vector<int>> around(const Piece& c) { vector<vector<int>> n(c.p.size()); for (auto& q : c.t) for (int i = 0; i < 3; i++) for (int j = 1; j < 3; j++) n[q[i]].push_back(q[(i + j) % 3]); for (auto& x : n) { std::sort(x.begin(), x.end()); x.erase(std::unique(x.begin(), x.end()), x.end()); } return n; }

// Lets the cloth fall: more cloth than body in the given places, pushed out by what lies beneath, drawn down by its weight.
static void drape(Piece& c, const std::function<float(V3)>& under, const std::function<float(V3)>& slack, const std::function<float(V3)>& loose, int steps, float hold = .03f) {
    auto near = around(c); struct E { int a, b; float l; }; vector<E> e; for (size_t i = 0; i < c.p.size(); i++) for (int j : near[i]) if ((int)i < j) { V3 d = c.p[j] - c.p[i]; float s = slack((c.p[i] + c.p[j]) * .5f), flat = 1 - d.y * d.y / std::max(1e-6f, dot(d, d)); e.push_back({(int)i, j, len(d) * (1 + s * flat)}); }
    vector<V3> home = c.p, vel(c.p.size()); vector<float> free(c.p.size()); for (size_t i = 0; i < c.p.size(); i++) free[i] = loose(c.p[i]);
    for (int s = 0; s < steps; s++) { auto was = c.p; for (size_t i = 0; i < c.p.size(); i++) if (free[i] > 0) c.p[i] = c.p[i] + vel[i] * .9f + V3{0, -.012f, 0} * free[i];
        for (int k = 0; k < 4; k++) { for (auto& q : e) { V3 d = c.p[q.b] - c.p[q.a]; float l = len(d), fa = free[q.a], fb = free[q.b], sum = fa + fb; if (sum <= 0 || l < 1e-5f) continue; V3 m = d * ((l - q.l) / l * .7f / sum); c.p[q.a] = c.p[q.a] + m * fa; c.p[q.b] = c.p[q.b] - m * fb; } }
        if (s % 2 == 0) { auto o = c.p; for (size_t i = 0; i < c.p.size(); i++) if (free[i] > 0 && near[i].size() > 3) { V3 q; for (int j : near[i]) q = q + o[j]; c.p[i] = mix(o[i], q * (1.f / near[i].size()), .22f * free[i]); } }
        for (size_t i = 0; i < c.p.size(); i++) { c.p[i] = mix(c.p[i], home[i], hold + (1 - free[i]) * .5f); float d = under(c.p[i]); if (d < .12f) { const float h = .15f; V3 g{under(c.p[i] + V3{h, 0, 0}) - under(c.p[i] - V3{h, 0, 0}), under(c.p[i] + V3{0, h, 0}) - under(c.p[i] - V3{0, h, 0}), under(c.p[i] + V3{0, 0, h}) - under(c.p[i] - V3{0, 0, h})}; c.p[i] = c.p[i] + unit(g, {0, 0, 0}) * std::min(.6f, .12f - d); } vel[i] = c.p[i] - was[i]; float v = len(vel[i]); if (v > .3f) vel[i] = vel[i] * (.3f / v); } }
}

// ---- the finished garment
struct Wear {
    vector<vector<std::array<Point, 3>>> surface; explicit Wear(int n) : surface(n) {}
    void tri(int s, Point a, Point b, Point c) { surface[s].push_back({a, b, c}); }
    // a shell with its fabric; the inside is there as deep as an eye can look in (deep), and hems are closed.
    // uv: fabric coordinates in repeats of the cloth, turn = repeats once round the panel (0: not round)
    struct Weave { float u, v, turn; };
    void add(const Piece& c, const std::function<Weave(V3, V3, int)>& uv, const std::function<V3(V3, V3)>& tint, float thick, float deep, V3 lining = {.6f, .6f, .6f}) {
        auto n = normals(c); std::map<std::pair<int, int>, int> count; for (auto& q : c.t) for (int i = 0; i < 3; i++) { int a = q[i], b = q[(i + 1) % 3]; count[{std::min(a, b), std::max(a, b)}]++; }
        vector<float> rim(c.p.size(), 1e9f); vector<int> todo; auto near = around(c); for (auto& [e, k] : count) if (k == 1) for (int i : {e.first, e.second}) if (rim[i] > 0) rim[i] = 0, todo.push_back(i);
        for (size_t h = 0; h < todo.size(); h++) { int i = todo[h]; for (int j : near[i]) { float d = rim[i] + len(c.p[j] - c.p[i]); if (d < rim[j] - .05f && d < deep + 3) rim[j] = d, todo.push_back(j); } }
        for (auto& q : c.t) { int l = c.label[q[0]]; if (c.label[q[1]] == c.label[q[2]]) l = c.label[q[1]]; Point k[3]; for (int i = 0; i < 3; i++) { k[i].p = c.p[q[i]]; k[i].n = n[q[i]]; Weave w = uv(k[i].p, k[i].n, l); if (i && w.turn > 0) { while (w.u - k[0].u > w.turn * .5f) w.u -= w.turn; while (k[0].u - w.u > w.turn * .5f) w.u += w.turn; } k[i].u = w.u; k[i].v = w.v; k[i].c = tint(k[i].p, k[i].n); }
            tri(c.surface, k[0], k[1], k[2]);
            if (std::min({rim[q[0]], rim[q[1]], rim[q[2]]}) < deep) { Point b[3]; for (int i = 0; i < 3; i++) { b[i] = k[i]; b[i].p = k[i].p - k[i].n * thick; b[i].n = k[i].n * -1.f; float dark = mix(1, .4f, clampf(rim[q[i]] / std::max(.1f, deep), 0, 1)); b[i].c = V3{k[i].c.x * lining.x, k[i].c.y * lining.y, k[i].c.z * lining.z} * dark; } tri(c.surface, b[0], b[2], b[1]); }
            for (int i = 0; i < 3; i++) { int a = q[i], b = q[(i + 1) % 3]; if (count[{std::min(a, b), std::max(a, b)}] != 1) continue; Point A = k[i], B = k[(i + 1) % 3], C = B, D = A; V3 out = unit(cross(B.p - A.p, A.n + B.n)); C.p = B.p - B.n * thick; D.p = A.p - A.n * thick; C.n = unit(out - B.n * .6f); D.n = unit(out - A.n * .6f); A.n = unit(A.n + out * .6f); B.n = unit(B.n + out * .6f); tri(c.surface, A, D, C); tri(c.surface, A, C, B); } }
    }
    // a band of cloth or a cord along a path: at every point its place, the way out of the body, and across
    struct Station { V3 p, out, across; float half, high; };
    void band(int s, const vector<Station>& st, bool closed, float repeats, float uAcross, V3 c, float round = .25f, float edge = .82f) {
        const int K = 10; int N = (int)st.size(); vector<vector<Point>> ring(N); float at = 0; for (int i = 0; i < N; i++) { if (i) at += len(st[i].p - st[i - 1].p); auto& q = st[i]; for (int k = 0; k <= K; k++) { float a = k * TAU / K, x = std::cos(a), y = std::sin(a); auto sq = [&](float v) { return (v < 0 ? -1 : 1) * std::pow(std::fabs(v), round); }; Point w; w.p = q.p + q.across * (sq(x) * q.half) + q.out * (sq(y) * q.high); w.n = unit(q.across * (x * q.high) + q.out * (y * q.half)); w.n = unit(q.across * (std::pow(std::fabs(x), 2 - round) * (x < 0 ? -1 : 1) / q.half) + q.out * (std::pow(std::fabs(y), 2 - round) * (y < 0 ? -1 : 1) / q.high)); w.v = at * repeats; w.u = sq(x) * uAcross + (y < 0 ? .5f : 0); w.c = c * mix(edge, 1, clampf(sq(y), 0, 1)); ring[i].push_back(w); } }
        for (int i = 0; i + 1 < N + (closed ? 1 : 0); i++) { auto& a = ring[i]; auto b = ring[(i + 1) % N]; if (i + 1 == N) { float d = len(st[0].p - st[N - 1].p); for (auto& x : b) x.v = (at + d) * repeats; } for (int k = 0; k < K; k++) { quad(s, a[k], b[k], b[k + 1], a[k + 1]); } }
        if (!closed) for (int e = 0; e < 2; e++) { auto& r = ring[e ? N - 1 : 0]; V3 d = unit(e ? st[N - 1].p - st[N - 2].p : st[0].p - st[1].p); Point m; for (int k = 0; k < K; k++) m.p = m.p + r[k].p * (1.f / K); m.n = d; m.u = 0; m.v = r[0].v; m.c = c * edge; for (int k = 0; k < K; k++) { Point a = r[k], b = r[k + 1]; a.n = b.n = d; if (dot(cross(a.p - m.p, b.p - m.p), d) < 0) std::swap(a, b); tri(s, m, a, b); } }
    }
    void quad(int s, Point a, Point b, Point c, Point d) { V3 f = cross(b.p - a.p, c.p - a.p) + cross(c.p - a.p, d.p - a.p); if (dot(f, a.n + b.n + c.n + d.n) < 0) std::swap(b, d); tri(s, a, b, c); tri(s, a, c, d); }
    // painted light: how much of the open air every point sees, among all layers
    void light(float strength) {
        Mesh m; m.s.resize(1); for (auto& s : surface) for (auto& t : s) for (auto& k : t) { Vert v; v.p = k.p; v.n = k.n; m.s[0].idx.push_back((uint32_t)m.v.size()); m.v.push_back(v); } Bvh tree(m); vector<Point*> all; for (auto& s : surface) for (auto& t : s) for (auto& k : t) all.push_back(&k);
        std::map<std::array<int, 6>, vector<int>> same; for (size_t i = 0; i < all.size(); i++) { auto& k = *all[i]; same[{(int)std::lround(k.p.x * 50), (int)std::lround(k.p.y * 50), (int)std::lround(k.p.z * 50), (int)std::lround(k.n.x * 4), (int)std::lround(k.n.y * 4), (int)std::lround(k.n.z * 4)}].push_back((int)i); } vector<const vector<int>*> todo; for (auto& [a, b] : same) todo.push_back(&b);
        std::atomic<size_t> next{0}; vector<std::thread> t; for (int q = 0; q < 4; q++) t.emplace_back([&] { while (true) { size_t g = next.fetch_add(256); if (g >= todo.size()) return; for (size_t e = g; e < std::min(todo.size(), g + 256); e++) { auto& k = *all[(*todo[e])[0]]; V3 u = unit(cross(std::fabs(k.n.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, k.n)), w = cross(k.n, u); float open = 0; const int R = 28; for (int i = 0; i < R; i++) { float z = std::sqrt(1 - (i + .5f) / R), r = std::sqrt(1 - z * z), a = i * 2.399963f; V3 d = u * (r * std::cos(a)) + w * (r * std::sin(a)) + k.n * z; open += std::min(1.f, tree.hit(k.p + k.n * .05f, d, 9) / 9); } float l = mix(1, .32f + .68f * std::pow(open / R, .8f), strength); for (int i : *todo[e]) all[i]->c = all[i]->c * l; } } }); for (auto& q : t) q.join();
    }
};
