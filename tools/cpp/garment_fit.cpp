// Lets clothes move like cloth: evens out the ties between cloth and bones exactly where a garment tears in some pose.
//   garment_fit POSES.bin JOBS.txt [threads]     lines (tab-separated): IN.mdl  OUT.mdl  [FOLLOWER_IN.mdl  FOLLOWER_OUT.mdl ...]
// POSES.bin (tools/garment_fit.py): bones' names, then for every pose the 3x4 matrix that carries each bone's points from the
// resting figure into the pose. Followers (crests, trims) are tied like the cloth right under them, so they stay on it.
//  1 points that sit on one spot, and layers of cloth that lie on each other, are treated as one piece: layers cannot cross
//  2 the garment is put through every pose; where an edge grows by more than a quarter, both ends take on more of what
//    their neighbours follow; repeated until the cloth holds together everywhere
//  3 sleeves and trunk stay apart except at the armpit
// Build: tools/cpp/build.bat
#include "mesh.h"
#include <mutex>

struct Poses { vector<std::string> bone; int count = 0; vector<float> m; const float* at(int pose, int b) const { return &m[((size_t)pose * bone.size() + b) * 12]; } };
static Poses poses(const std::string& path) {
    std::ifstream f(path, std::ios::binary); int n = 0; Poses p; f.read((char*)&n, 4);
    for (int i = 0; i < n; i++) { char name[32]; f.read(name, 32); p.bone.push_back(name); }
    f.read((char*)&p.count, 4); p.m.resize((size_t)p.count * n * 12); f.read((char*)p.m.data(), p.m.size() * 4);
    if (!f) throw std::runtime_error("poses cut short"); return p;
}
static V3 through(const float* m, V3 p) { return {p.x * m[0] + p.y * m[3] + p.z * m[6] + m[9], p.x * m[1] + p.y * m[4] + p.z * m[7] + m[10], p.x * m[2] + p.y * m[5] + p.z * m[8] + m[11]}; }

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
static float armShare(const Cloth& c, int i) { float s = 0; for (int b = 0; b < c.B; b++) { auto& n = c.m.bones[b]; if (n.rfind("upper", 0) == 0 || n.rfind("fore", 0) == 0 || n.rfind("hand", 0) == 0) s += c.w[(size_t)i * c.B + b]; } return s; }
// other layers of the same cloth close by (not the sleeve against the trunk)
static void layers(Cloth& c, vector<vector<int>>& over) {
    const float R = 1.1f; over.assign(c.N, {}); std::unordered_map<int64_t, vector<int>> cell; auto key = [&](int x, int y, int z) { return ((int64_t)(x + 5000) << 40) | ((int64_t)(y + 5000) << 20) | (z + 5000); };
    auto ij = [&](float v) { return (int)std::floor(v / R); }; vector<float> arm(c.N); for (int i = 0; i < c.N; i++) { arm[i] = armShare(c, i); cell[key(ij(c.p[i].x), ij(c.p[i].y), ij(c.p[i].z))].push_back(i); }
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
static void follow(const Cloth& c, Mesh& f) {
    const float R = 2; std::unordered_map<int64_t, vector<std::array<int, 3>>> cell; auto key = [](int x, int y, int z) { return ((int64_t)(x + 5000) << 40) | ((int64_t)(y + 5000) << 20) | (z + 5000); }; auto ij = [&](float v) { return (int)std::floor(v / R); };
    for (auto& s : c.m.s) for (size_t i = 0; i < s.idx.size(); i += 3) { std::array<int, 3> t{(int)s.idx[i], (int)s.idx[i + 1], (int)s.idx[i + 2]}; V3 lo = c.m.v[t[0]].p, hi = lo; for (int k : t) { V3 p = c.m.v[k].p; lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)}; }
        for (int x = ij(lo.x); x <= ij(hi.x); x++) for (int y = ij(lo.y); y <= ij(hi.y); y++) for (int z = ij(lo.z); z <= ij(hi.z); z++) cell[key(x, y, z)].push_back(t); }
    std::map<std::string, int> name; for (size_t i = 0; i < f.bones.size(); i++) name[f.bones[i]] = (int)i;
    for (auto& v : f.v) { float best = 1e9f, bu = 0, bv = 0; std::array<int, 3> bt{};
        for (int r = 1; r < 4 && best > 1e8f; r++) for (int x = -r; x <= r; x++) for (int y = -r; y <= r; y++) for (int z = -r; z <= r; z++) { auto q = cell.find(key(ij(v.p.x) + x, ij(v.p.y) + y, ij(v.p.z) + z)); if (q == cell.end()) continue;
            for (auto& t : q->second) { float u, w; V3 h = closest(v.p, c.m.v[t[0]].p, c.m.v[t[1]].p, c.m.v[t[2]].p, u, w); float d = len(h - v.p) + (dot(c.m.v[t[0]].n, v.n) < 0 ? .4f : 0); if (d < best) best = d, bu = u, bv = w, bt = t; } }
        if (best > 4) continue;
        std::map<int, float> sum; float share[3] = {1 - bu - bv, bu, bv}; for (int k = 0; k < 3; k++) for (int b = 0; b < c.B; b++) if (float w = c.w[(size_t)c.node[bt[k]] * c.B + b]) { auto n = name.find(c.m.bones[b]); if (n == name.end()) { name[c.m.bones[b]] = (int)f.bones.size(); f.bones.push_back(c.m.bones[b]); n = name.find(c.m.bones[b]); } sum[n->second] += w * share[k]; }
        vector<std::pair<float, int>> o; for (auto& [b, w] : sum) o.push_back({w, b}); std::sort(o.rbegin(), o.rend()); if (o.size() > 4) o.resize(4); float s = 0; for (auto& x : o) s += x.first; for (int k = 0; k < 4; k++) v.w[k] = k < (int)o.size() ? std::pair<int, float>{o[k].second, o[k].first / s} : std::pair<int, float>{0, 0.f}; }
}
static std::string job(const Poses& ps, const vector<std::string>& a) {
    Cloth c; c.m = load(a[0]); prepare(c, ps); vector<vector<int>> over; layers(c, over); Torn before = stretch(c, ps);
    const vector<float> given = c.w; vector<float> all(c.N, .5f); sweep(c, over, all, before.over2 * 50 > (int)c.edge.size() ? 6 : 2);
    int rounds = 0, was = 1 << 30; vector<int> hard;
    for (; rounds < 200; rounds++) {                                    // every tenth round all poses, else the hardest ones
        bool full = rounds % 10 == 0; Torn t = stretch(c, ps, full ? nullptr : &hard);
        if (full) { if (t.over15 < (int)c.edge.size() / 2000 || t.over15 > was * .985) break; was = t.over15; std::sort(t.pose.rbegin(), t.pose.rend()); hard.clear(); for (int k = 0; k < (int)t.pose.size() && k < 18; k++) hard.push_back(t.pose[k].second); }
        vector<float> h(c.N, 0); for (size_t e = 0; e < c.edge.size(); e++) { float s = clampf((t.grow[e] - 1.25f) / .6f, 0, 1); if (s > 0) for (int k : c.edge[e]) h[k] = std::max(h[k], s); }
        for (int d = 0; d < 6; d++) { auto g = h; for (int i = 0; i < c.N; i++) for (int j : c.near[i]) g[i] = std::max(g[i], h[j] * .85f); h = g; } for (float& x : h) x *= .8f; sweep(c, over, h, 12); }
    four(c); Torn after = stretch(c, ps); bool kept = after.over2 + after.over15 >= before.over2 + before.over15; if (kept) c.w = given, after = before; tie(c); auto tan = tangents(c.m); save(c.m, a[1], c.m.tangents ? &tan : nullptr);
    for (size_t k = 2; k + 1 < a.size(); k += 2) { Mesh f = load(a[k]); follow(c, f); auto ft = tangents(f); save(f, a[k + 1], f.tangents ? &ft : nullptr); }
    std::stringstream s; s << a[1].substr(a[1].find_last_of("/\\") + 1) << "\tedges " << c.edge.size() << "\ttorn " << before.over2 << " -> " << after.over2 << "\tpulled " << before.over15 << " -> " << after.over15 << "\tworst pose " << before.worstPose << " -> " << after.worstPose << "\trounds " << rounds << (kept ? " (left as it was)" : ""); return s.str();
}
int main(int argc, char** argv) {
    if (argc < 3) return 1; Poses ps = poses(argv[1]); vector<vector<std::string>> jobs; std::ifstream f(argv[2]); std::string line, x; while (std::getline(f, line)) { std::stringstream ss(line); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() > 1) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; int n = argc > 3 ? atoi(argv[3]) : 10;
    for (int i = 0; i < n; i++) t.emplace_back([&] { while (true) { size_t j = next++; if (j >= jobs.size()) return; std::string r; try { r = job(ps, jobs[j]); } catch (std::exception& e) { r = "FAILED " + jobs[j][0] + ": " + e.what(); std::lock_guard g(lock); bad++; } std::lock_guard g(lock); printf("%s\n", r.c_str()); fflush(stdout); } });
    for (auto& q : t) q.join(); return bad ? 2 : 0;
}
