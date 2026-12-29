// Half-metre squares strewn over a floor like a chess board (once meant as light from a window) become floor again.
//   floor_mend JOBS.txt THREADS     lines (tab-separated): IN.mdl OUT.mdl SURFACES (numbers that may be such squares)
// Prints OUT.mdl, squares mended, and from-to surface numbers. Nothing is written where nothing was found.
#include "mesh.h"
#include <mutex>
#include <set>
struct Cell { int s; float y; };
static bool in2(V3 q, V3 a, V3 b, V3 c, float& y) {
    float A = (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x); if (std::fabs(A) < 1e-9f) return false;
    float u = ((b.x - q.x) * (c.z - q.z) - (b.z - q.z) * (c.x - q.x)) / A, v = ((q.x - a.x) * (c.z - a.z) - (q.z - a.z) * (c.x - a.x)) / A, w = 1 - u - v;
    if (u < 0 || v < 0 || w < 0) return false; y = a.y * u + b.y * v + c.y * w; return true;
}
static std::string work(const std::string& in, const std::string& out, const std::string& list) {
    Mesh m = load(in); std::set<int> may; { std::stringstream ss(list); int r; while (ss >> r) may.insert(r); }
    std::map<std::pair<int, int>, vector<Cell>> top;                                  // what lies at every cell's middle
    auto level = [&](const vector<uint32_t>& I, size_t i) { V3 n = cross(m.v[I[i + 1]].p - m.v[I[i]].p, m.v[I[i + 2]].p - m.v[I[i]].p); float l = len(n); return l > 1e-8f && std::fabs(n.y) > .9f * l; };
    for (int s = 0; s < (int)m.s.size(); s++) { auto& I = m.s[s].idx;
        for (size_t i = 0; i + 2 < I.size(); i += 3) { if (!level(I, i)) continue; V3 a = m.v[I[i]].p, b = m.v[I[i + 1]].p, c = m.v[I[i + 2]].p;
            int x0 = (int)std::floor(std::min({a.x, b.x, c.x}) * 2 - .5f), x1 = (int)std::ceil(std::max({a.x, b.x, c.x}) * 2 - .5f), z0 = (int)std::floor(std::min({a.z, b.z, c.z}) * 2 - .5f), z1 = (int)std::ceil(std::max({a.z, b.z, c.z}) * 2 - .5f);
            if ((int64_t)(x1 - x0) * (z1 - z0) > 4000000) continue;
            for (int x = x0; x <= x1; x++) for (int z = z0; z <= z1; z++) { float y; if (in2({x * .5f + .26f, 0, z * .5f + .24f}, a, b, c, y)) top[{x, z}].push_back({s, y}); } } }
    auto has = [&](int x, int z, int s, float y) { auto f = top.find({x, z}); if (f == top.end()) return false; for (auto& c : f->second) if (c.s == s && std::fabs(c.y - y) < .12f) return true; return false; };
    int mended = 0; std::string say; const size_t old = m.v.size();
    for (int s : may) {
        if (s >= (int)m.s.size()) continue;
        std::map<std::pair<int, int>, float> lone;
        for (auto& [k, v] : top) for (auto& c : v) if (c.s == s) { auto [x, z] = k; if (has(x + 1, z, s, c.y) || has(x - 1, z, s, c.y) || has(x, z + 1, s, c.y) || has(x, z - 1, s, c.y)) continue; if (has(x + 1, z + 1, s, c.y) || has(x - 1, z + 1, s, c.y) || has(x + 1, z - 1, s, c.y) || has(x - 1, z - 1, s, c.y)) lone[k] = c.y; }
        if (lone.size() < 3) continue;
        std::map<int, int> beside; for (auto& [k, y] : lone) for (auto [dx, dz] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) { auto f = top.find({k.first + dx, k.second + dz}); if (f != top.end()) for (auto& c : f->second) if (c.s != s && std::fabs(c.y - y) < .12f) beside[c.s]++; }
        int to = -1, best = 0; for (auto& [a, n] : beside) if (n > best) { best = n; to = a; }
        if (to < 0 || best < (int)lone.size()) continue;
        vector<std::array<uint32_t, 3>> floor; { auto& I = m.s[to].idx; for (size_t i = 0; i + 2 < I.size(); i += 3) if (level(I, i)) floor.push_back({I[i], I[i + 1], I[i + 2]}); }
        vector<uint32_t> keep; auto I = m.s[s].idx; int moved = 0;
        for (size_t i = 0; i + 2 < I.size(); i += 3) {
            V3 c = (m.v[I[i]].p + m.v[I[i + 1]].p + m.v[I[i + 2]].p) * (1 / 3.f); auto f = lone.find({(int)std::floor(c.x * 2), (int)std::floor(c.z * 2)});
            if (f == lone.end() || std::fabs(f->second - c.y) > .12f || !level(I, i)) { keep.insert(keep.end(), {I[i], I[i + 1], I[i + 2]}); continue; }
            float bd = 1e9f; const std::array<uint32_t, 3>* g = nullptr;               // the floor's picture runs on from its nearest piece
            for (auto& t : floor) { V3 d = (m.v[t[0]].p + m.v[t[1]].p + m.v[t[2]].p) * (1 / 3.f) - c; V3 a = m.v[t[1]].p - m.v[t[0]].p, b = m.v[t[2]].p - m.v[t[0]].p; if (std::fabs(a.x * b.z - a.z * b.x) < 1e-5f) continue; float q = d.x * d.x + d.z * d.z + 40 * d.y * d.y; if (q < bd) { bd = q; g = &t; } }
            if (!g) { keep.insert(keep.end(), {I[i], I[i + 1], I[i + 2]}); continue; }
            const Vert &A = m.v[(*g)[0]], &B = m.v[(*g)[1]], &C = m.v[(*g)[2]]; float S = (B.p.x - A.p.x) * (C.p.z - A.p.z) - (B.p.z - A.p.z) * (C.p.x - A.p.x);
            float uv[3][4]; float col[3]; for (int k = 0; k < 3; k++) col[k] = (A.c[k] + B.c[k] + C.c[k]) / 3;
            for (int k = 0; k < 3; k++) { V3 q = m.v[I[i + k]].p; float u = ((B.p.x - q.x) * (C.p.z - q.z) - (B.p.z - q.z) * (C.p.x - q.x)) / S, v = ((q.x - A.p.x) * (C.p.z - A.p.z) - (q.z - A.p.z) * (C.p.x - A.p.x)) / S, w = 1 - u - v; for (int j = 0; j < 4; j++) uv[k][j] = A.uv[j] * u + B.uv[j] * v + C.uv[j] * w; }
            for (int k = 0; k < 3; k++) { Vert v = m.v[I[i + k]]; for (int j = 0; j < 4; j++) v.uv[j] = uv[k][j]; for (int j = 0; j < 3; j++) v.c[j] = col[j]; m.s[to].idx.push_back((uint32_t)m.v.size()); m.v.push_back(v); }
            moved++; }
        if (!moved) continue;
        if (keep.empty()) keep = {0, 0, 0};                                            // (the engine wants every surface to have a triangle)
        m.s[s].idx = keep; mended += (int)lone.size(); say += " " + std::to_string(s) + ">" + std::to_string(to) + ":" + std::to_string(lone.size());
    }
    (void)old; if (!mended) return "";
    auto t = tangents(m); save(m, out, m.tangents ? &t : nullptr); return out + "\t" + std::to_string(mended) + "\t" + say;
}
int main(int c, char** a) {
    if (c < 3) return 2;
    vector<std::array<std::string, 3>> jobs; { std::ifstream f(a[1]); std::string l; while (std::getline(f, l)) { if (!l.empty() && l.back() == '\r') l.pop_back(); std::stringstream ss(l); std::array<std::string, 3> j; for (auto& x : j) std::getline(ss, x, '\t'); if (!j[0].empty()) jobs.push_back(j); } }
    std::atomic<size_t> next{0}; std::mutex say; vector<std::thread> T; int bad = 0;
    for (int i = 0; i < std::atoi(a[2]); i++) T.emplace_back([&] { for (size_t k; (k = next++) < jobs.size();) { std::string r; try { r = work(jobs[k][0], jobs[k][1], jobs[k][2]); } catch (std::exception& e) { std::lock_guard g(say); bad++; printf("FAILED %s %s\n", jobs[k][0].c_str(), e.what()); continue; } if (!r.empty()) { std::lock_guard g(say); puts(r.c_str()); } } });
    for (auto& t : T) t.join();
    return bad != 0;
}
