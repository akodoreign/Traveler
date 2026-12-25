// Grounds that meet get a ragged rim: the upper one (grass, snow ...) is laid a little way over its neighbour's own surface, so it follows
// every slope; how near the rim is goes into the colour's fourth number, and the shader (pbr.skfx, fringe) cuts the edge with noise.
//   ground_edges JOBS.txt THREADS     lines (tab-separated): IN.mdl OUT.mdl RANKS   (one number a surface, -1 = no ground; higher lies on lower)
// Prints OUT.mdl and the surfaces of IN the new model wears, in order.
#include "mesh.h"
#include <mutex>
static const float REACH = .9f, FINE = .55f, STEP = .30f;
struct Tri { V3 p[3]; uint32_t v[3]; };
struct Hit { float d; const Tri* t; V3 at; };
static V3 nearest(V3 q, const Tri& t) {                      // the triangle's nearest point, seen from above
    auto cr = [](V3 a, V3 b, V3 c) { return (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x); };
    float A = cr(t.p[0], t.p[1], t.p[2]), u = cr(q, t.p[1], t.p[2]) / A, v = cr(t.p[0], q, t.p[2]) / A, w = 1 - u - v;
    if (u >= 0 && v >= 0 && w >= 0) return t.p[0] * u + t.p[1] * v + t.p[2] * w;
    V3 best{}; float bd = 1e9f;
    for (int i = 0; i < 3; i++) { V3 a = t.p[i], b = t.p[(i + 1) % 3], e = b - a; float l = e.x * e.x + e.z * e.z, k = l > 0 ? clampf(((q.x - a.x) * e.x + (q.z - a.z) * e.z) / l, 0, 1) : 0; V3 c = a + e * k; float d = std::hypot(c.x - q.x, c.z - q.z); if (d < bd) { bd = d; best = c; } }
    return best;
}
struct Field {                                                // one ground's level triangles, by square metre
    vector<Tri> t; std::unordered_map<int64_t, vector<int>> at;
    static int64_t key(int x, int z) { return ((int64_t)x << 32) ^ (uint32_t)z; }
    void close() { for (int i = 0; i < (int)t.size(); i++) { auto& p = t[i].p; int x0 = (int)std::floor(std::min({p[0].x, p[1].x, p[2].x}) - REACH), x1 = (int)std::floor(std::max({p[0].x, p[1].x, p[2].x}) + REACH), z0 = (int)std::floor(std::min({p[0].z, p[1].z, p[2].z}) - REACH), z1 = (int)std::floor(std::max({p[0].z, p[1].z, p[2].z}) + REACH);
        for (int x = x0; x <= x1; x++) for (int z = z0; z <= z1; z++) at[key(x, z)].push_back(i); } }
    Hit find(V3 q) const {
        Hit h{1e9f, nullptr, {}}; auto f = at.find(key((int)std::floor(q.x), (int)std::floor(q.z))); if (f == at.end()) return h;
        for (int i : f->second) { V3 c = nearest(q, t[i]); if (std::fabs(c.y - q.y) > STEP) continue; float d = std::hypot(c.x - q.x, c.z - q.z); if (d < h.d) h = {d, &t[i], c}; }
        return h; }
    bool any(V3 a, V3 b, V3 c) const { for (int x = (int)std::floor(std::min({a.x, b.x, c.x})); x <= (int)std::floor(std::max({a.x, b.x, c.x})); x++) for (int z = (int)std::floor(std::min({a.z, b.z, c.z})); z <= (int)std::floor(std::max({a.z, b.z, c.z})); z++) if (at.count(key(x, z))) return true; return false; }
};
static std::string work(const std::string& in, const std::string& out, const std::string& ranks) {
    Mesh m = load(in); vector<float> rank; { std::stringstream ss(ranks); float r; while (ss >> r) rank.push_back(r); } rank.resize(m.s.size(), -1);
    vector<Field> f(m.s.size());
    for (size_t s = 0; s < m.s.size(); s++) if (rank[s] >= 0) {
        auto& I = m.s[s].idx;
        for (size_t i = 0; i + 2 < I.size(); i += 3) { Tri t; for (int k = 0; k < 3; k++) { t.v[k] = I[i + k]; t.p[k] = m.v[I[i + k]].p; } V3 n = cross(t.p[1] - t.p[0], t.p[2] - t.p[0]); float l = len(n), up = m.v[I[i]].n.y + m.v[I[i + 1]].n.y + m.v[I[i + 2]].n.y; if (l > 1e-7f && std::fabs(n.y) > .75f * l && up > 0) f[s].t.push_back(t); }
        f[s].close(); }
    Mesh o; o.uvdim = m.uvdim; o.uvshort = false; std::string worn;
    for (size_t a = 0; a < f.size(); a++) {
        if (rank[a] < 0 || f[a].t.empty()) continue;
        Surface S; std::map<std::array<int, 6>, uint32_t> had;
        for (size_t b = 0; b < f.size(); b++) {
            if (b == a || rank[b] < 0 || rank[b] > rank[a] || (rank[b] == rank[a] && b > a)) continue;
            for (auto& t : f[b].t) {
                if (!f[a].any(t.p[0], t.p[1], t.p[2])) continue;
                struct P { std::array<V3, 3> p, n; }; vector<P> todo{{{t.p[0], t.p[1], t.p[2]}, {m.v[t.v[0]].n, m.v[t.v[1]].n, m.v[t.v[2]].n}}};
                while (!todo.empty()) {
                    P q = todo.back(); todo.pop_back();
                    float e = 0; for (int k = 0; k < 3; k++) e = std::max(e, len(q.p[k] - q.p[(k + 1) % 3]));
                    if (!f[a].any(q.p[0], q.p[1], q.p[2])) continue;
                    if (e > FINE) {                            // across the longest side, so that pieces stay plump
                        int k = 0; for (int i = 1; i < 3; i++) if (len(q.p[i] - q.p[(i + 1) % 3]) > len(q.p[k] - q.p[(k + 1) % 3])) k = i;
                        int l = (k + 1) % 3, r = (k + 2) % 3; V3 mp = (q.p[k] + q.p[l]) * .5f, mn = q.n[k] + q.n[l]; mn = unit(mn);
                        todo.push_back({{q.p[k], mp, q.p[r]}, {q.n[k], mn, q.n[r]}}); todo.push_back({{mp, q.p[l], q.p[r]}, {mn, q.n[l], q.n[r]}}); continue; }
                    Hit h[3]; float lo = 1e9f, hi = 0; for (int k = 0; k < 3; k++) { h[k] = f[a].find(q.p[k]); lo = std::min(lo, h[k].d); hi = std::max(hi, std::min(h[k].d, 9.f)); }
                    if (lo >= REACH * .82f || hi < .004f) continue;                              // out of reach, or wholly under the other ground
                    V3 c = (q.p[0] + q.p[1] + q.p[2]) * (1 / 3.f); Hit g = f[a].find(c); if (!g.t) { for (auto& x : h) if (x.t && x.d < g.d) g = x; }
                    if (!g.t) continue;
                    auto& T = g.t->p; float A = (T[1].x - T[0].x) * (T[2].z - T[0].z) - (T[1].z - T[0].z) * (T[2].x - T[0].x);
                    float ux, uy, uz; { V3 r = g.at; ux = ((T[1].x - r.x) * (T[2].z - r.z) - (T[1].z - r.z) * (T[2].x - r.x)) / A; uy = ((r.x - T[0].x) * (T[2].z - T[0].z) - (r.z - T[0].z) * (T[2].x - T[0].x)) / A; uz = 1 - ux - uy; }
                    for (int k = 0; k < 3; k++) {
                        Vert v; v.p = q.p[k]; v.n = q.n[k]; V3 r = v.p;            // the upper ground's picture runs on over the neighbour
                        float w0 = ((T[1].x - r.x) * (T[2].z - r.z) - (T[1].z - r.z) * (T[2].x - r.x)) / A, w1 = ((r.x - T[0].x) * (T[2].z - T[0].z) - (r.z - T[0].z) * (T[2].x - T[0].x)) / A, w2 = 1 - w0 - w1;
                        for (int j = 0; j < m.uvdim && j < 4; j++) v.uv[j] = m.v[g.t->v[0]].uv[j] * w0 + m.v[g.t->v[1]].uv[j] * w1 + m.v[g.t->v[2]].uv[j] * w2;
                        for (int j = 0; j < 3; j++) v.c[j] = clampf(m.v[g.t->v[0]].c[j] * ux + m.v[g.t->v[1]].c[j] * uy + m.v[g.t->v[2]].c[j] * uz, 0, 1);
                        v.a = clampf(1 - h[k].d / REACH, 0, 1);
                        std::array<int, 6> key{(int)std::lround(v.p.x * 500), (int)std::lround(v.p.y * 500), (int)std::lround(v.p.z * 500), (int)std::lround(v.uv[0] * 2000), (int)std::lround(v.uv[1] * 2000), (int)std::lround(v.c[1] * 40)};
                        auto it = had.find(key); if (it == had.end()) { it = had.emplace(key, (uint32_t)o.v.size()).first; o.v.push_back(v); }
                        S.idx.push_back(it->second); }
                }
            }
        }
        if (!S.idx.empty()) { o.s.push_back(std::move(S)); worn += " " + std::to_string(a); }
    }
    if (o.s.empty()) return "";
    save(o, out, nullptr);
    return out + "\t" + std::to_string(o.v.size()) + "\t" + worn;
}
int main(int c, char** a) {
    if (c < 3) return 2;
    vector<std::array<std::string, 3>> jobs; { std::ifstream f(a[1]); std::string l; while (std::getline(f, l)) { if (!l.empty() && l.back() == '\r') l.pop_back(); std::stringstream ss(l); std::array<std::string, 3> j; for (auto& x : j) std::getline(ss, x, '\t'); if (!j[0].empty()) jobs.push_back(j); } }
    std::atomic<size_t> next{0}; std::mutex say; vector<std::thread> T; int bad = 0;
    for (int i = 0; i < std::atoi(a[2]); i++) T.emplace_back([&] { for (size_t k; (k = next++) < jobs.size();) { std::string r; try { r = work(jobs[k][0], jobs[k][1], jobs[k][2]); } catch (std::exception& e) { std::lock_guard g(say); bad++; printf("FAILED %s %s\n", jobs[k][0].c_str(), e.what()); continue; } if (!r.empty()) { std::lock_guard g(say); puts(r.c_str()); } } });
    for (auto& t : T) t.join();
    return bad != 0;
}
