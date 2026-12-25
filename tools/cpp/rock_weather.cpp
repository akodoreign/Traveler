// Block-built cliffs become weathered rock: the blocks' hidden faces go, corners round off, layers and dents stand out. Level ground that is
// walked on keeps its height; the map's outer edge, and whatever touches built things, stays put, so nothing opens and nobody floats.
//   rock_weather JOBS.txt THREADS     lines (tab-separated): IN.mdl OUT.mdl FLAGS   (a number a surface: 1 rock or ground, 0 built: left alone)
#include "mesh.h"
#include <mutex>
#include <set>
struct P { V3 p; float uv[4], c[3]; };
static P mix(const P& a, const P& b, float k) { P r; r.p = a.p + (b.p - a.p) * k; for (int i = 0; i < 4; i++) r.uv[i] = a.uv[i] + (b.uv[i] - a.uv[i]) * k; for (int i = 0; i < 3; i++) r.c[i] = a.c[i] + (b.c[i] - a.c[i]) * k; return r; }
struct T3 { P p[3]; int s; V3 n; };
static float hash(int x, int y, int z) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65535.f; }
static float noise(V3 q) { int x = (int)std::floor(q.x), y = (int)std::floor(q.y), z = (int)std::floor(q.z); float f[3] = {q.x - x, q.y - y, q.z - z}, r = 0; for (float& t : f) t = t * t * (3 - 2 * t);
    for (int i = 0; i < 8; i++) r += hash(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2)) * ((i & 1) ? f[0] : 1 - f[0]) * ((i & 2) ? f[1] : 1 - f[1]) * ((i & 4) ? f[2] : 1 - f[2]); return r * 2 - 1; }
static float ax(V3 v, int a) { return a == 0 ? v.x : a == 1 ? v.y : v.z; }
static int64_t k3(V3 p) { return ((int64_t)std::lround(p.x * 200) & 0x1fffff) << 42 | ((int64_t)std::lround(p.y * 200) & 0x1fffff) << 21 | ((int64_t)std::lround(p.z * 200) & 0x1fffff); }

#include "maze_rock.h"

static std::string work(const std::string& in, const std::string& out, const std::string& flags) {
    Mesh m = load(in);
    if (flags.rfind("maze:",0)==0) return maze(m,flags.substr(5),out);
    vector<int> natural; { std::stringstream ss(flags); int r; while (ss >> r) natural.push_back(r); } natural.resize(m.s.size(), 0);
    auto get = [&](uint32_t i) { P q; q.p = m.v[i].p;
        // Undo tiny clearance offsets at shared seams of the source blocks.
        auto snap = [](float v) { float g = std::round(v * 2) * .5f; return std::abs(g - v) < .021f ? g : v; };
        q.p = {snap(q.p.x), snap(q.p.y), snap(q.p.z)}; for (int k = 0; k < 4; k++) q.uv[k] = m.v[i].uv[k]; for (int k = 0; k < 3; k++) q.c[k] = m.v[i].c[k]; return q; };
    vector<T3> tri; V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f};
    std::set<std::pair<int, int>> built;
    for (size_t s = 0; s < m.s.size(); s++) { auto& I = m.s[s].idx; for (size_t i = 0; i + 2 < I.size(); i += 3) {
        T3 t; for (int k = 0; k < 3; k++) t.p[k] = get(I[i + k]); t.s = (int)s; V3 n = cross(t.p[1].p - t.p[0].p, t.p[2].p - t.p[0].p); float l = len(n); if (l < 1e-9f) continue; t.n = n * (1 / l);
        V3 vn = m.v[I[i]].n + m.v[I[i + 1]].n + m.v[I[i + 2]].n; if (dot(vn, t.n) < 0) t.n = t.n * -1.f;
        if (!natural[s]) { float x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f; for (auto& q : t.p) { x0 = std::min(x0, q.p.x); x1 = std::max(x1, q.p.x); z0 = std::min(z0, q.p.z); z1 = std::max(z1, q.p.z); }
            for (int x = (int)std::floor(x0 * 4) - 1; x <= (int)std::floor(x1 * 4) + 1; x++) for (int z = (int)std::floor(z0 * 4) - 1; z <= (int)std::floor(z1 * 4) + 1; z++) built.insert({x, z}); continue; }
        if (t.n.y < -.9f) continue;                                                     // undersides: nobody sees them
        for (auto& q : t.p) { for (int a = 0; a < 3; a++) lo = {std::min(lo.x, q.p.x), std::min(lo.y, q.p.y), std::min(lo.z, q.p.z)}; hi = {std::max(hi.x, q.p.x), std::max(hi.y, q.p.y), std::max(hi.z, q.p.z)}; }
        tri.push_back(t); } }
    if (tri.empty()) return "";
    // The old inflated model has thousands of slightly different coordinate
    // values on the land. Cutting every face by every one of those planes
    // is quadratic and creates sub-millimetre splinters. Cut on shared half
    // metre stations through the scene, then subdivide the weathered areas.
    vector<float> plane[3];
    for (int a = 0; a < 3; a++) {
        int first = (int)std::floor(ax(lo, a) * 2), last = (int)std::ceil(ax(hi, a) * 2);
        for (int i = first; i <= last; i++) plane[a].push_back(i * .5f);
    }
    // which half-metre columns hold a wall: only there is the ground cut up
    std::set<std::pair<int, int>> dirty;
    for (auto& t : tri) if (std::fabs(t.n.y) < .9f) { float x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f; for (auto& q : t.p) { x0 = std::min(x0, q.p.x); x1 = std::max(x1, q.p.x); z0 = std::min(z0, q.p.z); z1 = std::max(z1, q.p.z); }
        for (int x = (int)std::floor(x0 * 2) - 1; x <= (int)std::floor(x1 * 2) + 1; x++) for (int z = (int)std::floor(z0 * 2) - 1; z <= (int)std::floor(z1 * 2) + 1; z++) dirty.insert({x, z}); }
    std::map<int, float> area; for (auto& t : tri) if (t.n.y > .95f) area[(int)std::lround(t.p[0].p.y * 10)] += len(cross(t.p[1].p - t.p[0].p, t.p[2].p - t.p[0].p));
    // the ground: the lowest level that holds a good share of all level land
    float all = 0, base = lo.y; for (auto& [y, a] : area) all += a; for (auto& [y, a] : area) if (a > .12f * all) { base = y / 10.f; break; }
    vector<T3> piece; piece.reserve(tri.size() * 4);
    for (auto& t0 : tri) { vector<T3> todo{t0};
        while (!todo.empty()) { T3 t = todo.back(); todo.pop_back(); int cut = -1; float at = 0;
            float b0[3], b1[3]; for (int a = 0; a < 3; a++) { b0[a] = std::min({ax(t.p[0].p, a), ax(t.p[1].p, a), ax(t.p[2].p, a)}); b1[a] = std::max({ax(t.p[0].p, a), ax(t.p[1].p, a), ax(t.p[2].p, a)}); }
            bool near_ = std::fabs(t.n.y) < .9f || t.p[0].p.y > base + .9f; if (!near_) for (int x = (int)std::floor(b0[0] * 2); !near_ && x <= (int)std::floor(b1[0] * 2); x++) for (int z = (int)std::floor(b0[2] * 2); z <= (int)std::floor(b1[2] * 2); z++) if (dirty.count({x, z})) { near_ = true; break; }
            if (near_) for (int a = 0; a < 3 && cut < 0; a++) { auto i = std::upper_bound(plane[a].begin(), plane[a].end(), b0[a] + .004f), j = std::lower_bound(plane[a].begin(), plane[a].end(), b1[a] - .004f); if (i < j) { cut = a; at = *(i + (j - i) / 2); } }
            if (cut < 0) { if (piece.size() > 450000) throw std::runtime_error("unexpected mesh density"); piece.push_back(t); continue; }
            P side[2][4]; int n[2] = {0, 0};
            for (int k = 0; k < 3; k++) { const P &A = t.p[k], &B = t.p[(k + 1) % 3]; float da = ax(A.p, cut) - at, db = ax(B.p, cut) - at; bool za = std::fabs(da) < .003f, zb = std::fabs(db) < .003f;
                if (za) { side[0][n[0]++] = A; side[1][n[1]++] = A; } else side[da > 0][n[da > 0]++] = A;
                if (!za && !zb && (da > 0) != (db > 0)) { P q = k3(A.p) < k3(B.p) ? mix(A, B, da / (da - db)) : mix(B, A, db / (db - da)); side[0][n[0]++] = q; side[1][n[1]++] = q; } }
            for (int h = 0; h < 2; h++) for (int k = 2; k < n[h]; k++) { T3 q = t; q.p[0] = side[h][0]; q.p[1] = side[h][k - 1]; q.p[2] = side[h][k]; if (len(cross(q.p[1].p - q.p[0].p, q.p[2].p - q.p[0].p)) > 1e-7f) todo.push_back(q); }
        } }
    // where two blocks touch, both faces go
    auto cell = [&](const T3& t, int& a) { a = std::fabs(t.n.x) > .99f ? 0 : std::fabs(t.n.z) > .99f ? 2 : -1; V3 c = (t.p[0].p + t.p[1].p + t.p[2].p) * (1 / 3.f); auto w = [&](int b) { return (int64_t)(std::upper_bound(plane[b].begin(), plane[b].end(), ax(c, b)) - plane[b].begin()); };
        if (a < 0) return (int64_t)-1; int b = a == 0 ? 2 : 0; return (int64_t)a << 60 | (int64_t)(std::lround(ax(c, a) * 1000) & 0xfffff) << 36 | w(b) << 18 | w(1); };
    std::unordered_map<int64_t, int> way; for (auto& t : piece) { int a; auto k = cell(t, a); if (k >= 0) way[k] |= ax(t.n, a) > 0 ? 1 : 2; }
    { vector<T3> q; for (auto& t : piece) { int a; auto k = cell(t, a); if (k >= 0 && way[k] == 3) continue; q.push_back(t); } piece.swap(q); }
    // points that share a place
    std::unordered_map<int64_t, int> id; vector<V3> at; vector<std::array<int, 3>> f(piece.size());
    auto point = [&](V3 p) { auto k = k3(p); auto i = id.find(k); if (i != id.end()) return i->second; id[k] = (int)at.size(); at.push_back(p); return (int)at.size() - 1; };
    auto weld = [&] { id.clear(); at.clear(); f.resize(piece.size()); for (size_t i = 0; i < piece.size(); i++) for (int k = 0; k < 3; k++) f[i][k] = point(piece[i].p[k].p); };
    weld();
    vector<V3> start = at; const size_t N0 = at.size(); vector<u8> wall(N0), level(N0), high(N0), pin(N0);
    for (size_t i = 0; i < piece.size(); i++) for (int k : f[i]) { if (std::fabs(piece[i].n.y) < .9f) wall[k] = 1; else { level[k] = 1; if (piece[i].p[0].p.y > base + .9f) high[k] = 1; } }
    for (size_t i = 0; i < N0; i++) { V3 p = at[i]; pin[i] = p.x < lo.x + .02f || p.x > hi.x - .02f || p.z < lo.z + .02f || p.z > hi.z - .02f || built.count({(int)std::floor(p.x * 4), (int)std::floor(p.z * 4)}); }
    vector<vector<int>> nb(N0); for (auto& t : f) for (int k = 0; k < 3; k++) { nb[t[k]].push_back(t[(k + 1) % 3]); nb[t[(k + 1) % 3]].push_back(t[k]); }
    for (int turn = 0; turn < 5; turn++) { vector<V3> q = at;
        for (size_t i = 0; i < N0; i++) { if (pin[i] || !wall[i] || nb[i].empty()) continue; V3 s{}; for (int j : nb[i]) s = s + at[j]; s = s * (1.f / nb[i].size()); V3 d = (s - at[i]) * .5f; if (level[i] && !high[i]) d.y = 0;
            V3 g = at[i] + d - start[i]; float h = std::hypot(g.x, g.z); if (h > .34f) { g.x *= .34f / h; g.z *= .34f / h; } g.y = clampf(g.y, -.34f, .2f); q[i] = start[i] + g; }
        at.swap(q); }
    // finer pieces where the rock is, then layers and dents
    vector<T3> fine; vector<V3> to; { std::unordered_map<int64_t, V3> mv;                        // (start place -> new place)
        auto ed = [&](int a, int b) { return (pin[a] && pin[b]) || (at[a].x == start[a].x && at[a].z == start[a].z && at[a].y == start[a].y && at[b].x == start[b].x && at[b].z == start[b].z && at[b].y == start[b].y); };
        for (size_t i = 0; i < piece.size(); i++) { auto& t = piece[i]; auto& g = f[i]; bool still = ed(g[0], g[1]) && ed(g[1], g[2]) && ed(g[2], g[0]) && !(high[g[0]] && high[g[1]] && high[g[2]]);
            for (int k = 0; k < 3; k++) mv[k3(start[g[k]])] = at[g[k]];
            if (still) { fine.push_back(t); continue; }
            P q[3]; for (int k = 0; k < 3; k++) { q[k] = mix(t.p[k], t.p[(k + 1) % 3], .5f); int a = g[k], b = g[(k + 1) % 3]; mv[k3(q[k].p)] = (at[a] + at[b]) * .5f; }
            T3 u = t; u.p[0] = t.p[0]; u.p[1] = q[0]; u.p[2] = q[2]; fine.push_back(u); u.p[0] = q[0]; u.p[1] = t.p[1]; u.p[2] = q[1]; fine.push_back(u); u.p[0] = q[2]; u.p[1] = q[1]; u.p[2] = t.p[2]; fine.push_back(u); u.p[0] = q[0]; u.p[1] = q[1]; u.p[2] = q[2]; fine.push_back(u); }
        piece.swap(fine); weld(); to.resize(at.size()); for (size_t i = 0; i < at.size(); i++) { auto q = mv.find(k3(at[i])); to[i] = q == mv.end() ? at[i] : q->second; } }
    const size_t N = at.size(); start = at; at = to; wall.assign(N, 0); level.assign(N, 0); high.assign(N, 0); pin.assign(N, 0);
    for (size_t i = 0; i < piece.size(); i++) for (int k : f[i]) { if (std::fabs(piece[i].n.y) < .9f) wall[k] = 1; else { level[k] = 1; if (piece[i].p[0].p.y > base + .9f) high[k] = 1; } }
    for (size_t i = 0; i < N; i++) { V3 p = start[i]; pin[i] = p.x < lo.x + .02f || p.x > hi.x - .02f || p.z < lo.z + .02f || p.z > hi.z - .02f || built.count({(int)std::floor(p.x * 4), (int)std::floor(p.z * 4)}); }
    auto turned = [&](size_t i) { auto& g = f[i]; V3 a = cross(start[g[1]] - start[g[0]], start[g[2]] - start[g[0]]), n = cross(at[g[1]] - at[g[0]], at[g[2]] - at[g[0]]); return dot(a, piece[i].n) < 0 ? n * -1.f : n; };
    auto normals = [&](bool ground) { vector<V3> n(N); for (size_t i = 0; i < f.size(); i++) { auto& g = f[i]; bool gr = piece[i].n.y > .9f && !(high[g[0]] && high[g[1]] && high[g[2]]); if (gr != ground) continue; V3 q = turned(i); for (int k : g) n[k] = n[k] + q; } return n; };
    { nb.assign(N, {}); for (auto& t : f) for (int k = 0; k < 3; k++) { nb[t[k]].push_back(t[(k + 1) % 3]); nb[t[(k + 1) % 3]].push_back(t[k]); }
      for (int turn = 0; turn < 2; turn++) { vector<V3> q = at; for (size_t i = 0; i < N; i++) { if (pin[i] || !wall[i] || nb[i].empty()) continue; V3 s{}; for (int j : nb[i]) s = s + at[j]; V3 d = (s * (1.f / nb[i].size()) - at[i]) * .5f; if (level[i] && !high[i]) d.y = 0; q[i] = at[i] + d; } at.swap(q); } }
    auto n = normals(false);
    for (size_t i = 0; i < N; i++) { if (pin[i] || !(wall[i] || high[i])) continue; V3 u = unit(n[i]), p = start[i];
        float big = noise(p * .55f), mid = noise({p.x * 1.3f + 9, p.y * 1.7f, p.z * 1.3f}), layer = p.y * 1.55f + .8f * noise({p.x * .35f, 3.3f, p.z * .35f}); layer -= std::floor(layer); layer = layer < .75f ? layer / .75f : (1 - layer) / .25f;       // each layer juts out, then breaks back
        float side = 1 - std::fabs(u.y), d = side * (.17f * big + .10f * mid + .15f * (layer - .5f)) + (1 - side) * (.10f * big + .07f * mid);
        if (level[i] && !high[i]) { V3 h = unit({u.x, 0, u.z}, {0, 0, 0}); at[i] = at[i] + h * (.16f * big + .08f * mid); } else at[i] = at[i] + u * d; }
    auto nr = normals(false), ng = normals(true);
    Mesh o; o.uvdim = m.uvdim; o.uvshort = false; o.s.resize(m.s.size()); std::map<std::array<int, 5>, uint32_t> had;
    for (size_t s = 0; s < m.s.size(); s++) if (!natural[s]) { std::unordered_map<uint32_t, uint32_t> w; for (auto i : m.s[s].idx) { auto q = w.find(i); if (q == w.end()) { q = w.emplace(i, (uint32_t)o.v.size()).first; o.v.push_back(m.v[i]); } o.s[s].idx.push_back(q->second); } }
    for (size_t i = 0; i < f.size(); i++) { auto& t = piece[i]; auto& g = f[i]; bool gr = t.n.y > .9f && !(high[g[0]] && high[g[1]] && high[g[2]]); V3 face = turned(i); if (len(face) < 1e-7f) continue;
        for (int k = 0; k < 3; k++) { std::array<int, 5> key{g[k], t.s * 2 + gr, (int)std::lround(t.p[k].uv[0] * 1000), (int)std::lround(t.p[k].uv[1] * 1000), (int)std::lround(t.p[k].c[0] * 60)}; auto q = had.find(key);
            if (q == had.end()) { Vert v; v.p = at[g[k]]; v.n = unit(gr ? ng[g[k]] : nr[g[k]]); for (int j = 0; j < 4; j++) v.uv[j] = t.p[k].uv[j]; for (int j = 0; j < 3; j++) v.c[j] = t.p[k].c[j];
                if (!gr && !pin[g[k]]) {
                    float layer = v.p.y * 9.2f + noise(v.p * .39f) * 2.2f;
                    float vein = .80f + .10f * noise(v.p * 1.4f) + .085f * std::cos(layer);
                    float grit = clampf(.92f + .12f * v.n.y + .11f * noise(v.p * .58f), .65f, 1);
                    v.c[0] *= vein * grit;
                    v.c[1] *= (.47f+.55f*vein) * grit;
                    v.c[2] *= (.63f+.43f*vein) * grit;
                } q = had.emplace(key, (uint32_t)o.v.size()).first; o.v.push_back(v); }
            o.s[t.s].idx.push_back(q->second); } }
    for (auto& s : o.s) if (s.idx.empty()) s.idx = {0, 0, 0};
    save(o, out, nullptr); size_t was = 0, is = 0; for (auto& s : m.s) was += s.idx.size() / 3; for (auto& s : o.s) is += s.idx.size() / 3;
    return out + "\t" + std::to_string(was) + " -> " + std::to_string(is) + " triangles, ground at " + std::to_string(base);
}
int main(int c, char** a) {
    if (c < 3) return 2;
    vector<std::array<std::string, 3>> jobs; { std::ifstream f(a[1]); std::string l; while (std::getline(f, l)) { if (!l.empty() && l.back() == '\r') l.pop_back(); std::stringstream ss(l); std::array<std::string, 3> j; for (auto& x : j) std::getline(ss, x, '\t'); if (!j[0].empty()) jobs.push_back(j); } }
    std::atomic<size_t> next{0}; std::mutex say; vector<std::thread> T; int bad = 0;
    for (int i = 0; i < std::atoi(a[2]); i++) T.emplace_back([&] { for (size_t k; (k = next++) < jobs.size();) { std::string r; try { r = work(jobs[k][0], jobs[k][1], jobs[k][2]); } catch (std::exception& e) { std::lock_guard g(say); bad++; printf("FAILED %s %s\n", jobs[k][0].c_str(), e.what()); continue; } if (!r.empty()) { std::lock_guard g(say); puts(r.c_str()); } } });
    for (auto& t : T) t.join();
    return bad != 0;
}
