// The open edges of clothes: teeth from cutting a garment triangle by triangle are evened out, and a thin rolled hem is
// sewn along the edge, so cloth has a thickness. Closed garments have no open edges and stay as they are.
#pragma once
#include "mesh.h"
#include <map>

struct Rim { vector<uint32_t> at; bool ring = false; };     // welded points along one open edge, in order

struct Rims {
    vector<uint32_t> id, first; uint32_t n = 0;             // welded point of every vertex; one vertex of every welded point
    vector<Rim> rims; vector<V3> inward;                    // at a rim point: the way into the cloth
};

static Rims findRims(const Mesh& m, const vector<u8>& cloth) {
    Rims r; r.id = weld(m.v, r.n); r.first.assign(r.n, ~0u); r.inward.assign(r.n, {});
    for (size_t i = 0; i < m.v.size(); i++) if (r.first[r.id[i]] == ~0u) r.first[r.id[i]] = (uint32_t)i;
    struct Edge { int count = 0; bool cloth = false; uint32_t third = 0, corner = 0; };
    std::unordered_map<uint64_t, Edge> edges;
    for (size_t s = 0; s < m.s.size(); s++) for (size_t i = 0; i + 2 < m.s[s].idx.size(); i += 3) for (int k = 0; k < 3; k++) {
        uint32_t c = m.s[s].idx[i + k], x = r.id[c], y = r.id[m.s[s].idx[i + (k + 1) % 3]], z = r.id[m.s[s].idx[i + (k + 2) % 3]];
        if (x == y || y == z || x == z) continue;
        auto& e = edges[(uint64_t)std::min(x, y) << 32 | std::max(x, y)]; e.count++; e.cloth = s < cloth.size() && cloth[s]; e.third = z; e.corner = c;
    }
    std::map<uint32_t, vector<uint32_t>> next;              // (ordered, so every run gives the same file)
    for (auto& [key, e] : edges) if (e.count == 1 && e.cloth) {
        uint32_t x = key >> 32, y = (uint32_t)key; next[x].push_back(y); next[y].push_back(x);
        V3 a = m.v[r.first[x]].p, b = m.v[r.first[y]].p, c = m.v[r.first[e.third]].p, t = unit(b - a), in = c - a; in = unit(in - t * dot(in, t), {});
        r.inward[x] = r.inward[x] + in; r.inward[y] = r.inward[y] + in; r.first[r.id[e.corner]] = e.corner;   // (a vertex of the cloth itself)
    }
    for (auto& [k, v] : next) std::sort(v.begin(), v.end());
    std::unordered_map<uint32_t, bool> done;
    auto walk = [&](uint32_t from, uint32_t to) {
        Rim rim; rim.at = {from}; uint32_t was = from, now = to;
        while (true) {
            if (now == from) { rim.ring = true; break; }
            rim.at.push_back(now); auto& n = next[now];
            if (n.size() != 2 || done[now]) break;
            done[now] = true; uint32_t on = n[0] == was ? n[1] : n[0]; was = now; now = on;
        }
        if (rim.at.size() > 3) r.rims.push_back(rim);
    };
    for (auto& [k, v] : next) if (v.size() != 2) for (uint32_t to : v) if (next[to].size() == 2 && !done[to]) walk(k, to);
    for (auto& [k, v] : next) if (v.size() == 2 && !done[k]) { done[k] = true; walk(k, v[0]); }
    return r;
}

static float rimLength(const Mesh& m, const Rims& r, const Rim& rim) {
    float l = 0; for (size_t i = 1; i < rim.at.size(); i++) l += len(m.v[r.first[rim.at[i]]].p - m.v[r.first[rim.at[i - 1]]].p); return l;
}

static void evenRims(Mesh& m, const vector<u8>& cloth) {
    Rims r = findRims(m, cloth); if (r.rims.empty()) return;
    vector<V3> p(r.n), start; for (uint32_t i = 0; i < r.n; i++) p[i] = m.v[r.first[i]].p;
    start = p;
    vector<u8> rimmed(r.n, 0); for (auto& rim : r.rims) for (auto k : rim.at) rimmed[k] = 1;
    vector<vector<std::array<uint32_t, 3>>> around(r.n);    // the triangles at each rim point and at the row behind it
    vector<vector<uint32_t>> near(r.n);
    for (auto& s : m.s) for (size_t i = 0; i + 2 < s.idx.size(); i += 3) {
        std::array<uint32_t, 3> t{r.id[s.idx[i]], r.id[s.idx[i + 1]], r.id[s.idx[i + 2]]};
        if (t[0] == t[1] || t[1] == t[2] || t[0] == t[2] || !(rimmed[t[0]] || rimmed[t[1]] || rimmed[t[2]])) continue;
        for (int k = 0; k < 3; k++) { around[t[k]].push_back(t); near[t[k]].push_back(t[(k + 1) % 3]); near[t[k]].push_back(t[(k + 2) % 3]); }
    }
    auto face = [&](const std::array<uint32_t, 3>& t, const vector<V3>& q) { return cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]]); };
    auto move = [&](uint32_t k, V3 to) {                    // as far as no triangle folds over or shrinks to a sliver
        V3 was = p[k], step = to - was;
        V3 far = was + step - start[k]; float d = len(far); if (d > 1.6f) step = start[k] + far * (1.6f / d) - was;
        for (int tries = 0; tries < 4; tries++, step = step * .5f) {
            p[k] = was + step; bool good = true;
            for (auto& t : around[k]) { V3 a = face(t, start), b = face(t, p); if (dot(a, b) < .12f * dot(a, a)) { good = false; break; } }
            if (good) return;
        }
        p[k] = was;
    };
    vector<uint32_t> behind; for (uint32_t k = 0; k < r.n; k++) if (!rimmed[k] && !around[k].empty()) behind.push_back(k);
    for (int round = 0; round < 24; round++) {
        for (auto& rim : r.rims) {
            size_t n = rim.at.size();
            for (size_t i = rim.ring ? 0 : 1; i < (rim.ring ? n : n - 1); i++) {
                V3 a = p[rim.at[(i + n - 1) % n]], b = p[rim.at[(i + 1) % n]]; move(rim.at[i], p[rim.at[i]] * .45f + (a + b) * .275f);
            }
        }
        if (round % 3 == 2) for (uint32_t k : behind) {     // the row behind follows, so the cloth stays even
            V3 shift{}; float w = 0; for (uint32_t q : near[k]) if (rimmed[q]) { shift = shift + (p[q] - start[q]); w += 1; }
            if (w) move(k, start[k] + shift * (.45f / w));
        }
    }
    for (size_t i = 0; i < m.v.size(); i++) if (len(p[r.id[i]] - start[r.id[i]]) > 1e-5f) m.v[i].p = p[r.id[i]];
}

static size_t rollHems(Mesh& m, const vector<u8>& cloth, float thick = .3f) {
    const int SIDES = 6; Rims r = findRims(m, cloth); size_t made = 0;
    vector<int> surface(m.v.size(), -1); for (size_t s = 0; s < m.s.size(); s++) for (auto i : m.s[s].idx) surface[i] = (int)s;
    long turn = 0;                                          // which way round this model's triangles go
    for (auto& s : m.s) for (size_t i = 0; i + 2 < s.idx.size(); i += 3) {
        auto &a = m.v[s.idx[i]], &b = m.v[s.idx[i + 1]], &c = m.v[s.idx[i + 2]]; turn += dot(cross(b.p - a.p, c.p - a.p), a.n + b.n + c.n) > 0 ? 1 : -1;
    }
    for (auto& rim : r.rims) {
        if (rimLength(m, r, rim) < 9) continue;             // pinholes
        vector<uint32_t> keep; size_t n = rim.at.size(); V3 dir{};
        for (size_t i = 0; i < n; i++) {                    // every bend, and at least every 2.2 units
            uint32_t v = r.first[rim.at[i]];
            if (!keep.empty() && i + 1 < n) {
                V3 d = m.v[v].p - m.v[keep.back()].p, ahead = m.v[r.first[rim.at[i + 1]]].p - m.v[v].p; float l = len(d);
                if (l < .5f || (l < 2.2f && dot(unit(d), unit(ahead, d)) > .985f)) continue;
            }
            keep.push_back(v);
        }
        n = keep.size(); if (n < 3) continue;
        uint32_t base = (uint32_t)m.v.size(); V3 out0{};
        for (size_t i = 0; i < n; i++) {
            Vert c = m.v[keep[i]];
            V3 a = m.v[keep[rim.ring ? (i + n - 1) % n : i ? i - 1 : 0]].p, b = m.v[keep[rim.ring ? (i + 1) % n : std::min(i + 1, n - 1)]].p, t = unit(b - a);
            V3 up = unit(c.n - t * dot(c.n, t)), out = cross(t, up); if (dot(out, r.inward[r.id[keep[i]]]) > 0) out = out * -1;
            float end = !rim.ring && (i == 0 || i == n - 1) ? .3f : 1;
            for (int k = 0; k < SIDES; k++) {
                float g = 6.2831853f * k / SIDES; Vert v = c; V3 d = out * std::cos(g) + up * std::sin(g);
                v.p = c.p + d * (thick * end); v.n = unit(d); m.v.push_back(v);
            }
        }
        auto& idx = m.s[std::max(0, surface[keep[0]])].idx;
        for (size_t i = 0; i < (rim.ring ? n : n - 1); i++) for (int k = 0; k < SIDES; k++) {
            uint32_t a = base + (uint32_t)(i * SIDES + k), b = base + (uint32_t)(i * SIDES + (k + 1) % SIDES), c = base + (uint32_t)((i + 1) % n * SIDES + k), d = base + (uint32_t)((i + 1) % n * SIDES + (k + 1) % SIDES);
            for (auto t : {std::array<uint32_t, 3>{a, b, c}, std::array<uint32_t, 3>{b, d, c}}) {
                V3 f = cross(m.v[t[1]].p - m.v[t[0]].p, m.v[t[2]].p - m.v[t[0]].p); if (dot(f, m.v[t[0]].n + m.v[t[1]].n + m.v[t[2]].n) * turn < 0) std::swap(t[1], t[2]);
                idx.insert(idx.end(), t.begin(), t.end()); made++;
            }
        }
    }
    return made;
}
