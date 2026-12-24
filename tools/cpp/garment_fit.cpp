// Lets clothes move like cloth: evens out the ties between cloth and bones exactly where a garment tears in some pose.
//   garment_fit POSES.bin JOBS.txt THREADS BODY.mdl [BODY.mdl]     lines (tab-separated): IN.mdl  OUT.mdl  [FOLLOWER_IN.mdl  FOLLOWER_OUT.mdl ...]
// POSES.bin (tools/garment_fit.py): bones' names, then for every pose the 3x4 matrix that carries each bone's points from the
// resting figure into the pose. Followers (crests, trims) are tied like the cloth right under them, so they stay on it.
//  1 points that sit on one spot, and layers of cloth that lie on each other, are treated as one piece: layers cannot cross
//  2 the garment is put through every pose; where an edge grows by more than a quarter, both ends take on more of what
//    their neighbours follow; repeated until the cloth holds together everywhere
//  0 where the skin of the bodies would show through, the cloth is lifted; close to the skin it is tied like the skin
//  3 sleeves and trunk stay apart except at the armpit
// Build: tools/cpp/build.bat
#include "mesh.h"
#include "poses.h"
#include "skirt.h"
#include <mutex>

struct Cloth {
    Mesh m; int N = 0, B = 0; vector<int> node, first; vector<V3> p, nrm; vector<std::array<int, 2>> edge; vector<vector<int>> near; vector<float> w; vector<int> slot;
};
static void prepare(Cloth& c, const Poses& ps) {
    Mesh& m = c.m; c.B = (int)m.bones.size(); c.slot.assign(c.B, -1);
    for (int b = 0; b < c.B; b++) for (size_t i = 0; i < ps.bone.size(); i++) if (ps.bone[i] == m.bones[b]) c.slot[b] = (int)i;
    std::map<std::array<int, 3>, int> spot; c.node.resize(m.v.size());
    for (size_t i = 0; i < m.v.size(); i++) { V3 q = m.v[i].p; std::array<int, 3> k{(int)std::lround(q.x * 500), (int)std::lround(q.y * 500), (int)std::lround(q.z * 500)};
        auto [it, fresh] = spot.insert({k, c.N}); if (fresh) { c.N++; c.p.push_back(q); c.first.push_back((int)i); c.nrm.push_back({}); } c.node[i] = it->second; c.nrm[it->second] = c.nrm[it->second] + m.v[i].n; }
    c.w.assign((size_t)c.N * c.B, 0); for (int i = 0; i < c.N; i++) { float s = 0; for (auto& [b, v] : m.v[c.first[i]].w) if (b < c.B) c.w[(size_t)i * c.B + b] += v, s += v; if (s > 0) for (int b = 0; b < c.B; b++) c.w[(size_t)i * c.B + b] /= s; c.nrm[i] = unit(c.nrm[i]); }
    vector<std::array<int, 2>> e; for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) { int a = c.node[s.idx[i + k]], b = c.node[s.idx[i + (k + 1) % 3]]; if (a != b) e.push_back({std::min(a, b), std::max(a, b)}); }
    std::sort(e.begin(), e.end()); e.erase(std::unique(e.begin(), e.end()), e.end()); c.edge = e; c.near.resize(c.N); for (auto& x : e) c.near[x[0]].push_back(x[1]), c.near[x[1]].push_back(x[0]);
}
static float armOf(const Cloth& c, int i) { float s = 0; for (int b = 0; b < c.B; b++) { auto& n = c.m.bones[b]; if (n.rfind("upper", 0) == 0 || n.rfind("fore", 0) == 0 || n.rfind("hand", 0) == 0) s += c.w[(size_t)i * c.B + b]; } return s; }
// other layers of the same cloth close by (not the sleeve against the trunk)
static void layers(Cloth& c, vector<vector<int>>& over) {
    const float R = 1.1f; over.assign(c.N, {}); std::unordered_map<int64_t, vector<int>> cell; auto key = [&](int x, int y, int z) { return ((int64_t)(x + 5000) << 40) | ((int64_t)(y + 5000) << 20) | (z + 5000); };
    auto ij = [&](float v) { return (int)std::floor(v / R); }; vector<float> arm(c.N); for (int i = 0; i < c.N; i++) { arm[i] = armOf(c, i); cell[key(ij(c.p[i].x), ij(c.p[i].y), ij(c.p[i].z))].push_back(i); }
    for (int i = 0; i < c.N; i++) { vector<std::pair<float, int>> got; V3 p = c.p[i];
        for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) for (int z = -1; z < 2; z++) { auto f = cell.find(key(ij(p.x) + x, ij(p.y) + y, ij(p.z) + z)); if (f == cell.end()) continue;
            for (int j : f->second) if (j != i && std::fabs(arm[i] - arm[j]) < .35f && std::fabs(dot(c.nrm[i], c.nrm[j])) > .5f) { V3 d = c.p[j] - p; float l = len(d); if (l < R && std::fabs(dot(d, c.nrm[i])) > .5f * l && std::find(c.near[i].begin(), c.near[i].end(), j) == c.near[i].end()) got.push_back({l, j}); } }
        std::sort(got.begin(), got.end()); for (size_t k = 0; k < got.size() && k < 3; k++) over[i].push_back(got[k].second); }
}
struct Torn { int over15 = 0, over2 = 0, worstPose = 0; vector<float> grow; vector<std::pair<int, int>> pose; };
static Torn stretch(const Cloth& c, const Poses& ps, const vector<int>* some = nullptr) {
    Torn t; t.grow.assign(c.edge.size(), 1); vector<V3> q(c.N); vector<float> rest(c.edge.size()); for (size_t e = 0; e < rest.size(); e++) rest[e] = len(c.p[c.edge[e][0]] - c.p[c.edge[e][1]]);
    for (int z = 0; z < (some ? (int)some->size() : ps.count); z++) { int f = some ? (*some)[z] : z, now = 0;
        for (int i = 0; i < c.N; i++) { float M[12] = {}; const float* w = &c.w[(size_t)i * c.B]; for (int b = 0; b < c.B; b++) if (w[b] > .001f && c.slot[b] >= 0) { const float* s = ps.at(f, c.slot[b]); for (int k = 0; k < 12; k++) M[k] += w[b] * s[k]; } q[i] = through(M, c.p[i]); }
        for (size_t e = 0; e < rest.size(); e++) { float g = len(q[c.edge[e][0]] - q[c.edge[e][1]]) - rest[e]; if (g < .15f) continue; float r = 1 + g / std::max(rest[e], .5f); if (r > t.grow[e]) t.grow[e] = r; now += r > 1.5f; }
        t.worstPose = std::max(t.worstPose, now); t.pose.push_back({now, f}); }
    for (float g : t.grow) t.over15 += g > 1.5f, t.over2 += g > 2; return t;
}
static void sweep(Cloth& c, const vector<vector<int>>& over, const vector<float>& a, int times) {
    vector<float> n(c.w.size()); int B = c.B;
    for (int t = 0; t < times; t++) { for (int i = 0; i < c.N; i++) { float* to = &n[(size_t)i * B]; const float* me = &c.w[(size_t)i * B]; if (a[i] <= 0 || c.near[i].empty()) { std::copy(me, me + B, to); continue; }
            std::fill(to, to + B, 0.f); float s = 0; for (int j : c.near[i]) { const float* o = &c.w[(size_t)j * B]; for (int b = 0; b < B; b++) to[b] += o[b]; s += 1; }
            for (int j : over[i]) { const float* o = &c.w[(size_t)j * B]; for (int b = 0; b < B; b++) to[b] += 1.5f * o[b]; s += 1.5f; }
            for (int b = 0; b < B; b++) to[b] = me[b] * (1 - a[i]) + a[i] * to[b] / s; }
        c.w.swap(n); }
}
static void four(Cloth& c) {        // a point can follow four bones: the fifth fades to nothing instead of being cut off
    vector<std::pair<float, int>> o(c.B); for (int i = 0; i < c.N; i++) { float* w = &c.w[(size_t)i * c.B]; for (int b = 0; b < c.B; b++) o[b] = {w[b], b}; std::sort(o.rbegin(), o.rend()); float cut = c.B > 4 ? o[4].first : 0, s = 0;
        for (int b = 0; b < c.B; b++) { w[b] = std::max(0.f, w[b] - cut); if (w[b] < .004f) w[b] = 0; s += w[b]; } if (s <= 0) { w[o[0].second] = s = 1; } for (int b = 0; b < c.B; b++) w[b] /= s; }
}
static void tie(Cloth& c) { for (size_t i = 0; i < c.m.v.size(); i++) { const float* w = &c.w[(size_t)c.node[i] * c.B]; vector<std::pair<float, int>> o; for (int b = 0; b < c.B; b++) if (w[b] > 0) o.push_back({w[b], b}); std::sort(o.rbegin(), o.rend()); auto& t = c.m.v[i].w; for (int k = 0; k < 4; k++) t[k] = k < (int)o.size() ? std::pair<int, float>{o[k].second, o[k].first} : std::pair<int, float>{0, 0.f}; } }

static V3 closest(V3 p, V3 a, V3 b, V3 c, float& u, float& v) {      // on a triangle; u, v: shares of b and c
    V3 ab = b - a, ac = c - a, ap = p - a; float d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) { u = v = 0; return a; }
    V3 bp = p - b; float d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) { u = 1; v = 0; return b; }
    float vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) { u = d1 / (d1 - d3); v = 0; return a + ab * u; }
    V3 cp = p - c; float d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) { u = 0; v = 1; return c; }
    float vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) { u = 0; v = d2 / (d2 - d6); return a + ac * v; }
    float va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { v = (d4 - d3) / ((d4 - d3) + (d5 - d6)); u = 1 - v; return b + (c - b) * v; }
    float n = 1 / (va + vb + vc); u = vb * n; v = vc * n; return a + ab * u + ac * v;
}

// ---- the body under the clothes
struct Body {
    Mesh m; vector<int> bone; std::unordered_map<int64_t, vector<std::array<int, 3>>> cell; static constexpr float R = 2;
    static int64_t key(int x, int y, int z) { return ((int64_t)(x + 5000) << 40) | ((int64_t)(y + 5000) << 20) | (z + 5000); } static int ij(float v) { return (int)std::floor(v / R); }
    Body(const std::string& path) { m = load(path); for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) { std::array<int, 3> t{(int)s.idx[i], (int)s.idx[i + 1], (int)s.idx[i + 2]}; V3 lo = m.v[t[0]].p, hi = lo; for (int k : t) { V3 p = m.v[k].p; lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)}; }
        for (int x = ij(lo.x); x <= ij(hi.x); x++) for (int y = ij(lo.y); y <= ij(hi.y); y++) for (int z = ij(lo.z); z <= ij(hi.z); z++) cell[key(x, y, z)].push_back(t); } }
    // the nearest skin within 4: point, normal, triangle and shares; false = none
    bool nearest(V3 p, V3& q, V3& n, std::array<int, 3>& tri, float& u, float& v) const { float best = 16; bool got = false; for (int r = 0; r < 3; r++) { if (got && r * R - R > std::sqrt(best)) break; for (int x = -r; x <= r; x++) for (int y = -r; y <= r; y++) for (int z = -r; z <= r; z++) { if (std::max({std::abs(x), std::abs(y), std::abs(z)}) != r) continue; auto c = cell.find(key(ij(p.x) + x, ij(p.y) + y, ij(p.z) + z)); if (c == cell.end()) continue;
        for (auto& t : c->second) { float a, b; V3 h = closest(p, m.v[t[0]].p, m.v[t[1]].p, m.v[t[2]].p, a, b); float d = dot(h - p, h - p); if (d < best) best = d, q = h, tri = t, u = a, v = b, got = true; } } }
        if (got) n = unit(m.v[tri[0]].n * (1 - u - v) + m.v[tri[1]].n * u + m.v[tri[2]].n * v); return got; }
};
struct Anchor { int body = -1; std::array<int, 3> t{}; float u = 0, v = 0, away = 9; V3 n; };
// Lifts cloth off the skin where the body would come through, with its neighbourhood, so folds and thickness stay.
static int lift(Cloth& c, const vector<Body>& bodies, float margin) {
    int inside = 0; for (int round = 0; round < 4; round++) for (auto& b : bodies) { vector<float> need(c.N, 0); vector<V3> dir(c.N); for (int i = 0; i < c.N; i++) { V3 q, n; std::array<int, 3> t; float u, v; if (!b.nearest(c.p[i], q, n, t, u, v)) continue; float d = dot(c.p[i] - q, n), l = len(c.p[i] - q); dir[i] = n; if (d < 0 && l > 3.2f) continue; if (d < 0 ? true : l < margin) need[i] = d < 0 ? l + margin : margin - l; if (!round && d < 0) inside++; }
        vector<float> g = need; for (int k = 0; k < 5; k++) { auto o = g; for (int i = 0; i < c.N; i++) for (int j : c.near[i]) g[i] = std::max(g[i], o[j] * .80f); } for (int k = 0; k < 4; k++) { auto o = g; for (int i = 0; i < c.N; i++) if (!c.near[i].empty()) { float s = 0; for (int j : c.near[i]) s += o[j]; g[i] = std::max(need[i], .5f * o[i] + .5f * s / c.near[i].size()); } }
        for (int k = 0; k < 6; k++) { auto o = dir; for (int i = 0; i < c.N; i++) { V3 s = o[i]; for (int j : c.near[i]) s = s + o[j]; dir[i] = unit(s, o[i]); } }
        for (int i = 0; i < c.N; i++) if (g[i] > .002f && len(dir[i]) > .5f) c.p[i] = c.p[i] + dir[i] * std::min(g[i], 1.2f); }
    return inside;
}
static vector<Anchor> anchors(const Cloth& c, const vector<Body>& bodies) { vector<Anchor> a(c.N); for (int i = 0; i < c.N; i++) for (size_t b = 0; b < bodies.size(); b++) { V3 q, n; std::array<int, 3> t; float u, v; if (!bodies[b].nearest(c.p[i], q, n, t, u, v)) continue; float l = len(c.p[i] - q); if (l < a[i].away) a[i] = {(int)b, t, u, v, l, n}; } return a; }
static std::map<std::string, float> tied(const Body& b, const Anchor& a) { std::map<std::string, float> w; float s[3] = {1 - a.u - a.v, a.u, a.v}; for (int k = 0; k < 3; k++) for (auto& x : b.m.v[a.t[k]].w) if (x.second > 0) w[b.m.bones[x.first]] += x.second * s[k]; return w; }
// Cloth close to the skin follows what the skin follows.
static void cling(Cloth& c, const vector<Body>& bodies, const vector<Anchor>& a, vector<float>& tight, const vector<float>& free) {
    std::map<std::string, int> id; for (int b = 0; b < c.B; b++) id[c.m.bones[b]] = b; tight.assign(c.N, 0); for (int i = 0; i < c.N; i++) if (a[i].body >= 0) { float t = clampf((2.4f - a[i].away) / 1.6f, 0, 1); tight[i] = t * t * (3 - 2 * t) * (1 - free[i]); }
    for (int k = 0; k < 6; k++) { auto o = tight; for (int i = 0; i < c.N; i++) if (!c.near[i].empty()) { float s = 0; for (int j : c.near[i]) s += o[j]; tight[i] = .5f * o[i] + .5f * s / c.near[i].size(); } }
    for (int i = 0; i < c.N; i++) { if (tight[i] < .01f || a[i].body < 0) { tight[i] = 0; continue; } auto w = tied(bodies[a[i].body], a[i]); float known = 0; for (auto& [n, x] : w) if (id.count(n)) known += x; if (known < .5f) { tight[i] = 0; continue; } float* me = &c.w[(size_t)i * c.B]; for (int b = 0; b < c.B; b++) me[b] *= 1 - tight[i]; for (auto& [n, x] : w) if (id.count(n)) me[id[n]] += tight[i] * x / known; }
}
// how often skin comes through in the poses: cloth points that sink below the skin they lie on
static std::pair<int, int> through(const Cloth& c, const Poses& ps, const vector<Body>& bodies, const vector<Anchor>& a, std::map<std::string, int>* where = nullptr) {
    std::map<std::string, int> id; for (size_t i = 0; i < ps.bone.size(); i++) id[ps.bone[i]] = (int)i; int near = 0, bad = 0, worst = 0; vector<std::array<vector<std::pair<int, float>>, 3>> skin(c.N); vector<int> list; for (int i = 0; i < c.N; i++) if (a[i].body >= 0 && a[i].away < 2) { list.push_back(i); near++; for (int k = 0; k < 3; k++) for (auto& x : bodies[a[i].body].m.v[a[i].t[k]].w) if (x.second > 0) { auto f = id.find(bodies[a[i].body].m.bones[x.first]); if (f != id.end()) skin[i][k].push_back({f->second, x.second}); } }
    for (int f = 0; f < ps.count; f++) { int now = 0; for (int i : list) { V3 t[3]; for (int k = 0; k < 3; k++) for (auto& [b, w] : skin[i][k]) t[k] = t[k] + through(ps.at(f, b), bodies[a[i].body].m.v[a[i].t[k]].p) * w; V3 q = t[0] * (1 - a[i].u - a[i].v) + t[1] * a[i].u + t[2] * a[i].v, n = cross(t[1] - t[0], t[2] - t[0]), p; auto& bt = a[i]; auto& bm = bodies[bt.body].m; V3 rn = cross(bm.v[bt.t[1]].p - bm.v[bt.t[0]].p, bm.v[bt.t[2]].p - bm.v[bt.t[0]].p); if (dot(rn, bt.n) < 0) n = n * -1.f; n = unit(n);
            const float* w = &c.w[(size_t)i * c.B]; for (int b = 0; b < c.B; b++) if (w[b] > 0 && c.slot[b] >= 0) p = p + through(ps.at(f, c.slot[b]), c.p[i]) * w[b]; bool in = dot(p - q, n) < -.12f; now += in; if (in && where) { auto& w0 = bodies[a[i].body].m; int bb = 0; float bw = 0; for (auto& x : w0.v[a[i].t[0]].w) if (x.second > bw) bw = x.second, bb = x.first; (*where)[w0.bones[bb]]++; } } bad += now; worst = std::max(worst, now); }
    return {ps.count && near ? (int)std::lround(10000. * bad / ((double)ps.count * near)) : 0, near ? (int)std::lround(10000. * worst / near) : 0};      // hundredths of a percent
}
// A sleeve is tied along the arm in it (which hangs straight down in the resting figure): upper arm, elbow, forearm, and at the
// wrist the hand. The old ties were a patchwork. Returns which points belong to a sleeve below the armpit: they stay so.
static vector<float> sleeves(Cloth& c, const Poses& ps, const vector<vector<int>>& over) {
    vector<float> stay(c.N, 0); int id[2][3]; const char* part[3] = {"upper", "fore", "hand"}; for (int s = 0; s < 2; s++) for (int k = 0; k < 3; k++) { std::string n = std::string(part[k]) + (s ? "F" : "N"); auto it = std::find(c.m.bones.begin(), c.m.bones.end(), n); id[s][k] = it == c.m.bones.end() ? -1 : (int)(it - c.m.bones.begin()); if (id[s][k] < 0 && k < 2) return stay; }
    vector<float> a(c.N), b; for (int i = 0; i < c.N; i++) a[i] = armOf(c, i); for (int t = 0; t < 14; t++) { b = a; for (int i = 0; i < c.N; i++) if (!c.near[i].empty()) { float s = 0; for (int j : c.near[i]) s += b[j]; a[i] = .4f * b[i] + .6f * s / c.near[i].size(); } }
    auto ramp = [](float x) { x = clampf(x, 0, 1); return x * x * (3 - 2 * x); };
    for (int i = 0; i < c.N; i++) { float arm = ramp((a[i] - .15f) / .7f), *w = &c.w[(size_t)i * c.B]; if (arm <= .001f) { continue; } V3 p = c.p[i]; int s = p.z > 0;
        float rest = 0; for (int q = 0; q < c.B; q++) { bool isArm = false; for (auto& r : id) for (int k : r) isArm |= k == q; if (isArm) w[q] = 0; rest += w[q]; } for (int q = 0; q < c.B; q++) w[q] *= rest > 0 ? (1 - arm) / rest : 0; if (rest <= 0) arm = 1;
        ArmShare q3 = armShare(p, arm, id[s][2] >= 0);
        w[id[s][0]] += q3.upper; w[id[s][1]] += q3.fore; if (id[s][2] >= 0) w[id[s][2]] += q3.hand; stay[i] = arm * ramp((86.f - p.y) / 5.f); }
    return stay;
}
// ---- skirts hang on the cloth bones (skirt.h, cloth_motion.cpp), trousers and leggings stay on the legs
static void addSkirtBones(Mesh& m, const Poses& ps) { for (int s = 0; s < 2; s++) for (int k = 0; k < skirt::COLS; k++) { auto n = skirt::name(k, s); if (std::find(ps.bone.begin(), ps.bone.end(), n) != ps.bone.end() && std::find(m.bones.begin(), m.bones.end(), n) == m.bones.end()) m.bones.push_back(n); } if (std::find(m.bones.begin(), m.bones.end(), "pelvis") == m.bones.end()) m.bones.push_back("pelvis"); }
// 1: hangs free round both legs, 0: anything else. A piece of cloth that passes between the legs at some height is a trouser leg there.
static vector<float> hangs(const Cloth& c) {
    vector<float> k(c.N, 0), n(c.N, 0); vector<int> part(c.N); for (float h = 0; h < 58; h += 3) { std::fill(part.begin(), part.end(), -1); vector<int> list; for (int i = 0; i < c.N; i++) if (c.p[i].y >= h && c.p[i].y < h + 7) list.push_back(i), part[i] = -2;
        for (int i : list) if (part[i] == -2) { vector<int> me{i}; part[i] = i; int in = 0; for (size_t q = 0; q < me.size(); q++) { V3 p = c.p[me[q]]; in += std::fabs(p.z) < 3.6f && std::fabs(p.x) < 5; for (int j : c.near[me[q]]) if (part[j] == -2) part[j] = i, me.push_back(j); } bool leg = in > 2 && in * 60 > (int)me.size(); for (int j : me) n[j]++, k[j] += !leg; } }
    for (int i = 0; i < c.N; i++) { k[i] = n[i] > 0 ? k[i] / n[i] : 0; k[i] *= 1 - clampf((armOf(c, i) - .1f) / .3f, 0, 1); }
    for (int t = 0; t < 14; t++) { auto o = k; for (int i = 0; i < c.N; i++) if (!c.near[i].empty()) { float s = 0; for (int j : c.near[i]) s += o[j]; k[i] = .4f * o[i] + .6f * s / c.near[i].size(); } }
    auto ramp = [](float x) { x = clampf(x, 0, 1); return x * x * (3 - 2 * x); }; for (int i = 0; i < c.N; i++) k[i] = ramp((k[i] - .15f) / .6f) * ramp((63.5f - c.p[i].y) / 6.f); return k;
}
static void hang(Cloth& c, const vector<float>& k) {
    std::map<std::string, int> id; for (int b = 0; b < c.B; b++) id[c.m.bones[b]] = b; if (!id.count(skirt::name(0, 0))) return; int col[skirt::COLS][2]; for (int s = 0; s < 2; s++) for (int q = 0; q < skirt::COLS; q++) col[q][s] = id[skirt::name(q, s)]; auto ramp = [](float x) { x = clampf(x, 0, 1); return x * x * (3 - 2 * x); };
    for (int i = 0; i < c.N; i++) if (k[i] > .004f) { float* w = &c.w[(size_t)i * c.B]; V3 p = c.p[i]; for (int b = 0; b < c.B; b++) w[b] *= 1 - k[i]; float on = ramp((skirt::TOP + 1.5f - p.y) / 7.5f), low = ramp((skirt::KNEE + 4.5f - p.y) / 9.f), t; int x, y; skirt::between(p.x, p.z, p.y, x, y, t); t = ramp(t) * .5f + t * .5f; w[id["pelvis"]] += k[i] * (1 - on); on *= k[i]; w[col[x][0]] += on * (1 - t) * (1 - low); w[col[y][0]] += on * t * (1 - low); w[col[x][1]] += on * (1 - t) * low; w[col[y][1]] += on * t * low; }
}
static void dropUnused(Mesh& m) { vector<int> to(m.bones.size(), -1); vector<std::string> keep; vector<char> used(m.bones.size(), 0); for (auto& v : m.v) for (auto& [b, w] : v.w) if (w > 0 && b < (int)used.size()) used[b] = 1; for (size_t b = 0; b < used.size(); b++) if (used[b]) to[b] = (int)keep.size(), keep.push_back(m.bones[b]); for (auto& v : m.v) for (auto& x : v.w) x.first = x.second > 0 && x.first < (int)to.size() ? to[x.first] : 0; m.bones = keep; }
static void follow(const Cloth& c, Mesh& f, const vector<V3>& was) {        // was: where the cloth was before it was lifted
    const float R = 2; std::unordered_map<int64_t, vector<std::array<int, 3>>> cell; auto key = [](int x, int y, int z) { return ((int64_t)(x + 5000) << 40) | ((int64_t)(y + 5000) << 20) | (z + 5000); }; auto ij = [&](float v) { return (int)std::floor(v / R); };
    for (auto& s : c.m.s) for (size_t i = 0; i < s.idx.size(); i += 3) { std::array<int, 3> t{(int)s.idx[i], (int)s.idx[i + 1], (int)s.idx[i + 2]}; V3 lo = was[c.node[t[0]]], hi = lo; for (int k : t) { V3 p = was[c.node[k]]; lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)}; }
        for (int x = ij(lo.x); x <= ij(hi.x); x++) for (int y = ij(lo.y); y <= ij(hi.y); y++) for (int z = ij(lo.z); z <= ij(hi.z); z++) cell[key(x, y, z)].push_back(t); }
    std::map<std::string, int> name; for (size_t i = 0; i < f.bones.size(); i++) name[f.bones[i]] = (int)i;
    for (auto& v : f.v) { float best = 1e9f, bu = 0, bv = 0; std::array<int, 3> bt{};
        for (int r = 1; r < 4 && best > 1e8f; r++) for (int x = -r; x <= r; x++) for (int y = -r; y <= r; y++) for (int z = -r; z <= r; z++) { auto q = cell.find(key(ij(v.p.x) + x, ij(v.p.y) + y, ij(v.p.z) + z)); if (q == cell.end()) continue;
            for (auto& t : q->second) { float u, w; V3 h = closest(v.p, was[c.node[t[0]]], was[c.node[t[1]]], was[c.node[t[2]]], u, w); float d = len(h - v.p) + (dot(c.m.v[t[0]].n, v.n) < 0 ? .4f : 0); if (d < best) best = d, bu = u, bv = w, bt = t; } }
        if (best > 4) continue;
        std::map<int, float> sum; float share[3] = {1 - bu - bv, bu, bv}; for (int k = 0; k < 3; k++) v.p = v.p + (c.p[c.node[bt[k]]] - was[c.node[bt[k]]]) * share[k]; for (int k = 0; k < 3; k++) for (int b = 0; b < c.B; b++) if (float w = c.w[(size_t)c.node[bt[k]] * c.B + b]) { auto n = name.find(c.m.bones[b]); if (n == name.end()) { name[c.m.bones[b]] = (int)f.bones.size(); f.bones.push_back(c.m.bones[b]); n = name.find(c.m.bones[b]); } sum[n->second] += w * share[k]; }
        vector<std::pair<float, int>> o; for (auto& [b, w] : sum) o.push_back({w, b}); std::sort(o.rbegin(), o.rend()); if (o.size() > 4) o.resize(4); float s = 0; for (auto& x : o) s += x.first; for (int k = 0; k < 4; k++) v.w[k] = k < (int)o.size() ? std::pair<int, float>{o[k].second, o[k].first / s} : std::pair<int, float>{0, 0.f}; }
}
static std::string job(const Poses& ps, const vector<Body>& bodies, const vector<std::string>& a) {
    Cloth c; c.m = load(a[0]); addSkirtBones(c.m, ps); prepare(c, ps); vector<vector<int>> over; layers(c, over); Torn before = stretch(c, ps);
    const vector<float> given = c.w; const vector<V3> was0 = c.p; int inside = lift(c, bodies, .22f); auto anchor = anchors(c, bodies); auto poke0 = through(c, ps, bodies, anchor);
    vector<float> tight, free = hangs(c); cling(c, bodies, anchor, tight, free); vector<float> stay = sleeves(c, ps, over); hang(c, free); for (int i = 0; i < c.N; i++) stay[i] = std::max({stay[i], tight[i], free[i]}); float hanging = 0; for (float x : free) hanging += x;
    // where the ties of neighbours still pull the cloth apart (between the legs, under the arms) they give way, but only there
    for (int turn = 0; turn < 4; turn++) { Torn t = stretch(c, ps); vector<float> h(c.N, 0); for (size_t e = 0; e < c.edge.size(); e++) if (t.grow[e] > 1.5f) for (int k : c.edge[e]) h[k] = std::max(h[k], clampf((t.grow[e] - 1.5f) / .5f, 0, 1)); for (int d = 0; d < 7; d++) { auto g = h; for (int i = 0; i < c.N; i++) for (int j : c.near[i]) g[i] = std::max(g[i], h[j] * .86f); h = g; } for (int i = 0; i < c.N; i++) stay[i] *= 1 - .7f * h[i], h[i] *= .7f; sweep(c, over, h, 10); } vector<float> all(c.N, .5f); for (int i = 0; i < c.N; i++) all[i] *= 1 - stay[i]; sweep(c, over, all, before.over2 * 50 > (int)c.edge.size() ? 6 : 2);
    int rounds = 0, was = 1 << 30; vector<int> hard;
    for (; rounds < 200; rounds++) {                                    // every tenth round all poses, else the hardest ones
        bool full = rounds % 10 == 0; Torn t = stretch(c, ps, full ? nullptr : &hard);
        if (full) { if (t.over15 < (int)c.edge.size() / 2000 || t.over15 > was * .985) break; was = t.over15; std::sort(t.pose.rbegin(), t.pose.rend()); hard.clear(); for (int k = 0; k < (int)t.pose.size() && k < 18; k++) hard.push_back(t.pose[k].second); }
        vector<float> h(c.N, 0); for (size_t e = 0; e < c.edge.size(); e++) { float s = clampf((t.grow[e] - 1.25f) / .6f, 0, 1); if (s > 0) for (int k : c.edge[e]) h[k] = std::max(h[k], s); }
        for (int d = 0; d < 6; d++) { auto g = h; for (int i = 0; i < c.N; i++) for (int j : c.near[i]) g[i] = std::max(g[i], h[j] * .85f); h = g; } for (int i = 0; i < c.N; i++) h[i] *= .8f * (1 - stay[i]); sweep(c, over, h, 12); }
    four(c); Torn after = stretch(c, ps); bool kept = false; std::map<std::string, int> where, where0; auto poke = through(c, ps, bodies, anchor, &where); if (getenv("GARMENT_WHERE")) { int all = 0; vector<std::pair<int, std::string>> o; for (auto& [n, k] : where) all += k, o.push_back({k, n}); std::sort(o.rbegin(), o.rend()); std::stringstream z; for (size_t k = 0; k < o.size() && k < 9; k++) z << o[k].second << " " << o[k].first * 100 / std::max(1, all) << "%  "; fprintf(stderr, "%s: %s\n", a[0].c_str(), z.str().c_str()); } tie(c);
    // the lifted points, and normals that fit them
    { vector<V3> moved(c.N); for (int i = 0; i < c.N; i++) moved[i] = c.p[i] - was0[i]; vector<V3> n0(c.m.v.size()), n1 = n0; auto normals = [&](vector<V3>& n) { for (auto& s : c.m.s) for (size_t i = 0; i < s.idx.size(); i += 3) { V3 x = cross(c.m.v[s.idx[i + 1]].p - c.m.v[s.idx[i]].p, c.m.v[s.idx[i + 2]].p - c.m.v[s.idx[i]].p); for (int k = 0; k < 3; k++) n[s.idx[i + k]] = n[s.idx[i + k]] + x; } }; normals(n0); for (size_t i = 0; i < c.m.v.size(); i++) c.m.v[i].p = c.m.v[i].p + moved[c.node[i]]; normals(n1);
      for (size_t i = 0; i < c.m.v.size(); i++) if (len(moved[c.node[i]]) > .001f) c.m.v[i].n = unit(c.m.v[i].n + (unit(n1[i]) - unit(n0[i])), c.m.v[i].n); } { Mesh o = c.m; dropUnused(o); auto tan = tangents(o); save(o, a[1], o.tangents ? &tan : nullptr); }
    for (size_t k = 2; k + 1 < a.size(); k += 2) { Mesh f = load(a[k]); follow(c, f, was0); dropUnused(f); auto ft = tangents(f); save(f, a[k + 1], f.tangents ? &ft : nullptr); }
    std::stringstream s; s << a[1].substr(a[1].find_last_of("/\\") + 1) << "\tedges " << c.edge.size() << "\ttorn " << before.over2 << " -> " << after.over2 << "\tpulled " << before.over15 << " -> " << after.over15 << "\tworst pose " << before.worstPose << " -> " << after.worstPose << "\tskin through " << poke0.first / 100. << "% -> " << poke.first / 100. << "% (worst " << poke0.second / 100. << " -> " << poke.second / 100. << ")\thanging " << std::lround(100 * hanging / std::max(1, c.N)) << "%\tlifted " << inside << "\trounds " << rounds << (kept ? " (left as it was)" : ""); return s.str();
}
int main(int argc, char** argv) {
    if (argc < 5) return 1; Poses ps = poses(argv[1]); vector<Body> bodies; for (int i = 4; i < argc; i++) bodies.emplace_back(argv[i]); vector<vector<std::string>> jobs; std::ifstream f(argv[2]); std::string line, x; while (std::getline(f, line)) { std::stringstream ss(line); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() > 1) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; int n = argc > 3 ? atoi(argv[3]) : 10;
    for (int i = 0; i < n; i++) t.emplace_back([&] { while (true) { size_t j = next++; if (j >= jobs.size()) return; std::string r; try { r = job(ps, bodies, jobs[j]); } catch (std::exception& e) { r = "FAILED " + jobs[j][0] + ": " + e.what(); std::lock_guard g(lock); bad++; } std::lock_guard g(lock); printf("%s\n", r.c_str()); fflush(stdout); } });
    for (auto& q : t) q.join(); return bad ? 2 : 0;
}
