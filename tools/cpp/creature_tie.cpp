// Creatures whose skin tears or folds in motion: evens out the ties between skin and bones where an edge grows too long (or is crushed)
// in some pose; the rest of the body keeps its ties.
//   creature_tie IN.mdl POSES.bin OUT.mdl [THREADS]      POSES.bin: tools/creature_forge.py write_poses, one 3x4 matrix a bone and pose
// Build: tools/cpp/build.bat
#include "creature.h"
#include "poses.h"

int main(int argc, char** argv) {
    if (argc < 4) return 1; const int threads = argc > 4 ? atoi(argv[4]) : 4;
    Mesh m = load(argv[1]); Poses ps = poses(argv[2]); uint32_t n = 0; auto id = weld(m.v, n); const int B = (int)m.bones.size(); if (!B) { save(m, argv[3], nullptr); return 0; }
    vector<int> slot(B, -1); for (int b = 0; b < B; b++) for (size_t i = 0; i < ps.bone.size(); i++) if (ps.bone[i] == m.bones[b]) slot[b] = (int)i;
    vector<V3> at(n); vector<float> w((size_t)n * B, 0); for (size_t i = 0; i < m.v.size(); i++) { at[id[i]] = m.v[i].p; for (auto& [b, v] : m.v[i].w) if (v > 0 && b < B) w[(size_t)id[i] * B + b] += v; }
    for (uint32_t i = 0; i < n; i++) { float s = 0; for (int b = 0; b < B; b++) s += w[(size_t)i * B + b]; for (int b = 0; b < B; b++) w[(size_t)i * B + b] /= std::max(s, 1e-6f); }
    vector<std::pair<uint32_t, uint32_t>> e; for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) { uint32_t a = id[s.idx[i + k]], b = id[s.idx[i + (k + 1) % 3]]; if (a != b) e.push_back({std::min(a, b), std::max(a, b)}); }
    std::sort(e.begin(), e.end()); e.erase(std::unique(e.begin(), e.end()), e.end()); vector<vector<uint32_t>> near_(n); for (auto& [a, b] : e) near_[a].push_back(b), near_[b].push_back(a);
    V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; for (auto& p : at) { lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)}; } const float size = len(hi - lo);
    vector<int> take; for (int i = 0, c = std::min(ps.count, 48); i < c; i++) take.push_back((int)((long long)i * (ps.count - 1) / std::max(1, c - 1)));
    vector<float> worst(e.size()); auto measure = [&](int& torn, float& most) {
        std::fill(worst.begin(), worst.end(), 0.f); vector<vector<float>> part(threads, vector<float>(e.size(), 0.f));
        parallel((int)take.size(), threads, [&](int t) { static thread_local vector<V3> q; q.resize(n); for (uint32_t i = 0; i < n; i++) { V3 p; for (int b = 0; b < B; b++) { float v = w[(size_t)i * B + b]; if (v > .002f && slot[b] >= 0) p = p + through(ps.at(take[t], slot[b]), at[i]) * v; } q[i] = p; }
            static std::atomic<int> next{0}; static thread_local int me = next++ ; auto& o = part[me % threads]; for (size_t k = 0; k < e.size(); k++) { auto [a, b] = e[k]; float r = len(at[a] - at[b]), l = len(q[a] - q[b]), slack = size * .0025f; o[k] = std::max(o[k], std::max((l - slack) / (r + slack * .5f) - 1.25f, (r * .30f - l) / (r + slack * 2) * 2)); } });
        torn = 0; most = 0; for (size_t k = 0; k < e.size(); k++) { for (auto& p : part) worst[k] = std::max(worst[k], p[k]); if (worst[k] > .25f) torn++; most = std::max(most, worst[k]); } };
    int first = 0, now = 0; float most0 = 0, most = 0; measure(first, most0); now = first; most = most0; int turns = 0;
    for (; turns < 90 && now > 0; turns++) {
        vector<float> heat(n, 0); for (size_t k = 0; k < e.size(); k++) if (worst[k] > .02f) { float h = clampf(worst[k] * 1.6f, 0, 1); auto [a, b] = e[k]; heat[a] = std::max(heat[a], h); heat[b] = std::max(heat[b], h); }
        for (int ring = 0; ring < 3; ring++) { auto o = heat; for (uint32_t i = 0; i < n; i++) for (auto j : near_[i]) o[i] = std::max(o[i], heat[j] * .72f); heat.swap(o); }
        for (int s = 0; s < 3; s++) { auto o = w; parallel((int)n, threads, [&](int i) { if (heat[i] < .02f || near_[i].empty()) return; float k = heat[i] * .7f / near_[i].size(); for (int b = 0; b < B; b++) { float v = 0; for (auto j : near_[i]) v += w[(size_t)j * B + b]; o[(size_t)i * B + b] = w[(size_t)i * B + b] * (1 - heat[i] * .7f) + v * k; } }); w.swap(o); }
        measure(now, most);
    }
    for (size_t i = 0; i < m.v.size(); i++) { vector<std::pair<float, int>> l; for (int b = 0; b < B; b++) { float v = w[(size_t)id[i] * B + b]; if (v > .004f) l.push_back({v, b}); } std::sort(l.rbegin(), l.rend()); l.resize(std::min<size_t>(l.size(), 4)); float s = 0; for (auto& x : l) s += x.first; for (int k = 0; k < 4; k++) m.v[i].w[k] = k < (int)l.size() ? std::pair<int, float>{l[k].second, l[k].first / s} : std::pair<int, float>{0, 0.f}; }
    save(m, argv[3], nullptr); printf("%d of %zu edges tore (%.1f), now %d (%.1f), %d turns\n", first, e.size(), most0, now, most, turns); return 0;
}
