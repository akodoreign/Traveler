// The body to wear under an outfit: everything an eye could reach through a collar, sleeve, slit or hem stays, and only skin that
// is closed in by cloth from every side goes, so it can never come through in a wild move.
//   body_trim POSES.bin JOBS.txt THREADS      lines (tab-separated): GARMENT.mdl  BODY.mdl  OUT.tri  KEEP     (KEEP: surfaces never cut, "1,4")
// From the middle of every triangle of the body rays go out over the half round; the triangle stays when some leave the clothes in
// the resting figure or in one of the calm poses.
// Build: tools/cpp/build.bat
#include "bvh.h"
#include "poses.h"
#include <mutex>
#include <set>
static Mesh posed(const Mesh& m, const Poses& ps, int f) {
    std::map<std::string, int> id; for (size_t i = 0; i < ps.bone.size(); i++) id[ps.bone[i]] = (int)i; vector<int> slot(m.bones.size(), -1); for (size_t i = 0; i < slot.size(); i++) if (auto it = id.find(m.bones[i]); it != id.end()) slot[i] = it->second;
    Mesh o = m; for (auto& v : o.v) { V3 p, n; float s = 0; for (auto& [b, w] : v.w) if (w > 0 && b < (int)slot.size() && slot[b] >= 0) { const float* a = ps.at(f, slot[b]); p = p + through(a, v.p) * w; V3 z{a[9], a[10], a[11]}; n = n + (through(a, v.n) - z) * w; s += w; } if (s > .5f) v.p = p * (1 / s), v.n = unit(n); } return o;
}
static std::string job(const Poses& ps, const vector<std::string>& a) {
    Mesh cloth = load(a[0]), body = load(a[1]); std::set<int> keep; { std::stringstream ss(a[3]); std::string x; while (std::getline(ss, x, ',')) if (x != "-") keep.insert(stoi(x)); }
    vector<V3> ray; const int R = 64; for (int i = 0; i < R; i++) { float z = std::sqrt(1 - (i + .5f) / R * .97f), r = std::sqrt(1 - z * z), t = i * 2.399963f; ray.push_back({r * std::cos(t), r * std::sin(t), z}); }
    vector<vector<char>> stay(body.s.size()); for (size_t s = 0; s < stay.size(); s++) stay[s].assign(body.s[s].idx.size() / 3, keep.count((int)s) ? 1 : 0);
    // triangles that lie together and look the same way share one answer (three of them are asked): the patches are a third of the later rim
    vector<vector<std::pair<int, int>>> patch; { std::map<std::array<int, 5>, int> at; for (size_t s = 0; s < stay.size(); s++) if (!keep.count((int)s)) for (size_t t = 0; t < stay[s].size(); t++) { auto* q = &body.s[s].idx[t * 3]; V3 p = (body.v[q[0]].p + body.v[q[1]].p + body.v[q[2]].p) * (1 / 3.f), n = unit(body.v[q[0]].n + body.v[q[1]].n + body.v[q[2]].n); float ax = std::fabs(n.x), ay = std::fabs(n.y), az = std::fabs(n.z); int d = ax > ay && ax > az ? (n.x > 0) : ay > az ? 2 + (n.y > 0) : 4 + (n.z > 0);
        auto it = at.insert({{(int)std::floor(p.x / .7f), (int)std::floor(p.y / .7f), (int)std::floor(p.z / .7f), d, 0}, (int)patch.size()}); if (it.second) patch.emplace_back(); patch[it.first->second].push_back({(int)s, (int)t}); } }
    vector<char> open(patch.size(), 0), may(patch.size(), 1);   // the new whole clothes (L_...): only what lies near an opening, a hand or a foot can ever come into view
    const bool whole_cloth = a[0].substr(a[0].find_last_of("/\\") + 1).rfind("L_", 0) == 0;
    auto place = [&](size_t g) { auto [s, t] = patch[g][0]; return body.v[body.s[s].idx[t * 3]].p; };
    // an upper arm in a sleeve and a thigh in a skirt never come into view, whatever tiny gap a ray finds: told by the bone that carries the skin
    auto region = [&](int s, int t) { float arm = 0, leg = 0, y = 0; for (int j = 0; j < 3; j++) { auto& v = body.v[body.s[s].idx[t * 3 + j]]; y += v.p.y / 3; for (auto& [k, w] : v.w) if (w > 0 && k < (int)body.bones.size()) { auto& n = body.bones[k]; if (n == "upperN" || n == "upperF") arm += w / 3; if (n == "thighN" || n == "thighF") leg += w / 3; } } return arm > .3f && y > 71 ? 1 : leg > .4f && y > 36 && y < 63 ? 2 : 0; };
    vector<char> where(patch.size()); for (size_t g = 0; g < patch.size(); g++) where[g] = (char)region(patch[g][0].first, patch[g][0].second);
    bool shut[3] = {false, whole_cloth, whole_cloth}, covered = whole_cloth;
    for (int f = -1; f < ps.count; f++) { if (f == 0) { int all[3] = {0, 0, 0}, seen[3] = {0, 0, 0}; for (size_t g = 0; g < patch.size(); g++) all[where[g]]++, seen[where[g]] += open[g]; for (int k = 1; k < 3; k++) shut[k] = shut[k] || (all[k] && seen[k] < all[k] * .12f); covered = covered || (shut[1] && shut[2] && seen[0] < all[0] * .5f); for (size_t g = 0; g < patch.size(); g++) if (shut[where[g]]) may[g] = open[g] = 0; }
        if (f == 0 && covered) { vector<V3> at; for (size_t g = 0; g < patch.size(); g++) if (open[g]) at.push_back(place(g)); for (size_t g = 0; g < patch.size(); g++) if (!open[g] && may[g]) { V3 p = place(g); if (p.y < 33 || (std::fabs(p.z) > 10 && p.y < 71)) continue; may[g] = 0; for (auto& q : at) if (dot(q - p, q - p) < 9) { may[g] = 1; break; } } }
        Mesh c = f < 0 ? cloth : posed(cloth, ps, f), b = f < 0 ? body : posed(body, ps, f); Bvh tree(c);
        for (size_t g = 0; g < patch.size(); g++) for (size_t a = 0; a < 3 && a < patch[g].size() && !open[g] && may[g]; a++) { auto [s, t] = patch[g][a * (patch[g].size() - 1) / 2 % patch[g].size()]; auto* q = &body.s[s].idx[t * 3]; V3 p = (b.v[q[0]].p + b.v[q[1]].p + b.v[q[2]].p) * (1 / 3.f), n = unit(b.v[q[0]].n + b.v[q[1]].n + b.v[q[2]].n), u = unit(cross(std::fabs(n.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, n)), v = cross(n, u); p = p + n * .06f; int out = 0; if (tree.hit(p, n * -1.f, 3) < 3) continue;      // cloth right under the skin: it has come through here, that is no opening
           
            for (int k = f < 0 ? 0 : (int)(g % 3); k < R; k += f < 0 ? 1 : 3) { auto& d = ray[k]; V3 way = u * d.x + v * d.y + n * d.z; if (way.y < -.3f) continue;      // nobody looks up from the floor
                out += tree.hit(p, way, 60) >= 60; if (f < 0 ? out >= 2 : out > 9) break; } open[g] = f < 0 ? out >= 2 : out >= 2 && out <= 9; } }
    for (size_t g = 0; g < patch.size(); g++) if (open[g]) for (auto [s, t] : patch[g]) stay[s][t] = 1;
    // two rows of triangles more, so that no edge is ever at the rim of an opening
    std::map<std::array<int, 3>, int> spot; vector<int> node(body.v.size()); for (size_t i = 0; i < node.size(); i++) { V3 p = body.v[i].p; node[i] = spot.insert({{(int)std::lround(p.x * 200), (int)std::lround(p.y * 200), (int)std::lround(p.z * 200)}, (int)spot.size()}).first->second; }
    for (int k = 0; k < 3; k++) { vector<char> on(spot.size(), 0); for (size_t s = 0; s < stay.size(); s++) for (size_t t = 0; t < stay[s].size(); t++) if (stay[s][t]) for (int j = 0; j < 3; j++) on[node[body.s[s].idx[t * 3 + j]]] = 1; for (size_t s = 0; s < stay.size(); s++) for (size_t t = 0; t < stay[s].size(); t++) if (!stay[s][t]) for (int j = 0; j < 3; j++) stay[s][t] |= on[node[body.s[s].idx[t * 3 + j]]]; }
    for (size_t s = 0; s < stay.size(); s++) if (!keep.count((int)s)) for (size_t t = 0; t < stay[s].size(); t++) if (stay[s][t] && shut[region((int)s, (int)t)]) stay[s][t] = 0;
    // the triangles that stay, surface by surface, as the engine reads them in a model file (RokuganNativeChara.sk underBody)
    size_t all = 0, left = 0; Out o2; o2.b((int)stay.size()); bool wide = body.v.size() > 65535; for (size_t s = 0; s < stay.size(); s++) { vector<uint32_t> idx; for (size_t t = 0; t < stay[s].size(); t++) { all++; if (stay[s][t]) { left++; idx.insert(idx.end(), body.s[s].idx.begin() + t * 3, body.s[s].idx.begin() + t * 3 + 3); } }
        bool whole = idx.size() == body.s[s].idx.size(); o2.b(whole ? 2 : idx.empty() ? 0 : 1); if (whole || idx.empty()) continue; o2.b(4); o2.b(0); o2.b(0); o2.b(wide ? 7 : 3); o2.u4((uint32_t)idx.size() * (wide ? 4 : 2)); o2.u4((uint32_t)idx.size()); for (auto k : idx) if (wide) o2.u4(k); else o2.u2(k); o2.u4(0); }
    { std::ofstream f(a[2], std::ios::binary); f.write(o2.d.data(), o2.d.size()); }
    std::stringstream o; o << a[2].substr(a[2].find_last_of("/\\") + 1) << "\t" << all << " -> " << left << " triangles" << (shut[1] ? " sleeves" : "") << (shut[2] ? " skirt" : "") << (covered ? " covered" : ""); return o.str();
}
int main(int argc, char** argv) {
    if (argc < 4) return 1; Poses ps = poses(argv[1]); vector<vector<std::string>> jobs; std::ifstream f(argv[2]); std::string line, x; while (std::getline(f, line)) { std::stringstream ss(line); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() > 3) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; for (int i = 0; i < atoi(argv[3]); i++) t.emplace_back([&] { while (true) { size_t j = next++; if (j >= jobs.size()) return; std::string r; try { r = job(ps, jobs[j]); } catch (std::exception& e) { r = "FAILED " + jobs[j][0] + ": " + e.what(); std::lock_guard g(lock); bad++; } std::lock_guard g(lock); printf("%s\n", r.c_str()); fflush(stdout); } });
    for (auto& q : t) q.join(); return bad ? 2 : 0;
}
