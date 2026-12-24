// Takes the blockiness out of the game's places: ground, walls, stairs, buildings.
//   world_remaster JOBS.txt [threads]     lines (tab-separated):  INPUT.mdl  OUTPUT.mdl  kind,kind,...  (one per surface)
// Kinds: ground (grass, earth, sand, snow, gravel: may flow into each other), laid (paving, stairs), stone, wood, plaster,
//        roof, cliff (natural rock and the sides of banks), still (left exactly as it is: water, glass, cloth, anything see-through)
//  - big faces are divided; borders between two kinds of ground wander instead of running along a ruler
//  - outer edges of stone, wood and plaster are worn round
//  - cliffs lose their right angles: seen from above their line is a curve, and the face is uneven
//  - stones set singly in a wall get mortar behind their joints
//  - shade gathers where walls meet the ground, and wide areas vary a little in tone (point colours)
// Nothing moves by more than a hand's breadth, except ground borders sideways: people walk on the map's blocks, not on this.
// Lengths are metres. Build: tools/cpp/build.bat
#include "mesh.h"
#include <functional>
#include <tuple>
#include <algorithm>

enum Kind { GROUND, LAID, STONE, WOOD, PLASTER, ROOF, CLIFF, STILL, KINDS };
static const char* NAMES[] = {"ground", "laid", "stone", "wood", "plaster", "roof", "cliff", "still"};
static const float WEAR[] = {.05f, .025f, .05f, .018f, .02f, .012f, .05f, 0}, STEP[] = {.6f, 1.2f, 1.2f, 1.6f, 1.6f, 1.6f, .8f, 1e9f};

static float hash3(int x, int y, int z) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffffff) / 16777215.f; }
static float value(V3 p) {
    int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); float f[3] = {p.x - x, p.y - y, p.z - z}; for (auto& t : f) t = t * t * (3 - 2 * t);
    float r = 0; for (int i = 0; i < 8; i++) r += hash3(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2)) * (i & 1 ? f[0] : 1 - f[0]) * (i & 2 ? f[1] : 1 - f[1]) * (i & 4 ? f[2] : 1 - f[2]);
    return r * 2 - 1;
}
struct Tri { uint32_t v[3]; u8 s; };
struct Work {
    Mesh m; vector<int> kind; vector<Tri> t;
    static Vert mid(const Vert& a, const Vert& b) {
        Vert r; r.p = (a.p + b.p) * .5f; r.n = unit(a.n + b.n, a.n); for (int k = 0; k < 4; k++) r.uv[k] = (a.uv[k] + b.uv[k]) * .5f;
        for (int k = 0; k < 3; k++) r.c[k] = (a.c[k] + b.c[k]) * .5f; r.w = a.w; return r;
    }
    // Splits every edge that `wants` says is too long, the same way for both its neighbours, so no gaps open.
    void divide(const std::function<bool(const V3&, const V3&, uint32_t, uint32_t, int)>& wants, int turns, size_t most) {
        for (int turn = 0; turn < turns && t.size() < most; turn++) {
            uint32_t n; auto id = weld(m.v, n); std::unordered_map<uint64_t, char> split;
            auto key = [&](uint32_t a, uint32_t b) { uint64_t x = id[a], y = id[b]; return x < y ? x << 32 | y : y << 32 | x; };
            for (auto& q : t) if (kind[q.s] != STILL) for (int k = 0; k < 3; k++) { uint32_t a = q.v[k], b = q.v[(k + 1) % 3]; if (wants(m.v[a].p, m.v[b].p, id[a], id[b], kind[q.s])) split[key(a, b)] = 1; }
            if (split.empty()) break;
            std::unordered_map<uint64_t, uint32_t> made; vector<Tri> out;
            auto half = [&](uint32_t a, uint32_t b) { uint64_t k = a < b ? (uint64_t)a << 32 | b : (uint64_t)b << 32 | a; auto it = made.find(k); if (it != made.end()) return it->second; m.v.push_back(mid(m.v[a], m.v[b])); return made[k] = (uint32_t)m.v.size() - 1; };
            for (auto& q : t) {
                int with = 0, first = 0; bool s[3]; for (int k = 0; k < 3; k++) { s[k] = split.count(key(q.v[k], q.v[(k + 1) % 3])) > 0; with += s[k]; }
                if (!with) { out.push_back(q); continue; }
                auto add = [&](uint32_t a, uint32_t b, uint32_t c) { out.push_back({{a, b, c}, q.s}); };
                if (with == 3) { uint32_t a = half(q.v[0], q.v[1]), b = half(q.v[1], q.v[2]), c = half(q.v[2], q.v[0]); add(q.v[0], a, c); add(a, q.v[1], b); add(c, b, q.v[2]); add(a, b, c); continue; }
                if (with == 1) { while (!s[first]) first++; uint32_t a = q.v[first], b = q.v[(first + 1) % 3], c = q.v[(first + 2) % 3], h = half(a, b); add(a, h, c); add(h, b, c); continue; }
                while (s[first]) first++; uint32_t a = q.v[first], b = q.v[(first + 1) % 3], c = q.v[(first + 2) % 3], h = half(b, c), g = half(c, a);     // a-b stays whole
                add(h, c, g); if (len(m.v[a].p - m.v[h].p) < len(m.v[b].p - m.v[g].p)) { add(a, b, h); add(a, h, g); } else { add(a, b, g); add(b, h, g); }
            }
            t.swap(out);
        }
    }
    // Pieces laid side by side often share a border but not its points: each gets the other's, so both can move as one.
    void stitch(int turns, size_t most) {
        for (int turn = 0; turn < turns && t.size() < most; turn++) {
            uint32_t n; auto id = weld(m.v, n); std::unordered_map<uint64_t, int> count; vector<V3> at(n); vector<char> loose(n);
            for (size_t i = 0; i < m.v.size(); i++) at[id[i]] = m.v[i].p;
            auto key = [&](uint32_t a, uint32_t b) { uint64_t x = id[a], y = id[b]; return x < y ? x << 32 | y : y << 32 | x; };
            for (auto& q : t) if (kind[q.s] != STILL) for (int k = 0; k < 3; k++) count[key(q.v[k], q.v[(k + 1) % 3])]++;
            for (auto& e : count) if (e.second == 1) loose[e.first >> 32] = loose[(uint32_t)e.first] = 1;
            auto slot = [](int x, int y, int z) { return (int64_t)(x & 0x1fffff) << 42 | (int64_t)(y & 0x1fffff) << 21 | (z & 0x1fffff); }; auto fl = [](float f) { return (int)std::floor(f * 4); };                       // quarter-metre cells
            std::unordered_map<int64_t, vector<uint32_t>> grid; for (uint32_t p = 0; p < n; p++) if (loose[p]) grid[slot(fl(at[p].x), fl(at[p].y), fl(at[p].z))].push_back(p);
            size_t cuts = 0; vector<Tri> out;
            for (auto& q : t) {
                bool cut = false;
                for (int k = 0; k < 3 && !cut && kind[q.s] != STILL; k++) {
                    uint32_t a = q.v[k], b = q.v[(k + 1) % 3], c = q.v[(k + 2) % 3]; if (count[key(a, b)] != 1) continue;
                    V3 A = m.v[a].p, d = m.v[b].p - A; float l = len(d); if (l < .02f || l > 12) continue; float best = 1; float s = -1;
                    int seenAt[3] = {INT32_MAX, 0, 0};
                    for (float along = 0; along < l + .1f; along += .1f) for (int side = 0; side < 8; side++) {
                        V3 g0 = A + d * std::min(1.f, along / l); int x = fl(g0.x + (side & 1 ? .004f : -.004f)), y = fl(g0.y + (side & 2 ? .004f : -.004f)), z = fl(g0.z + (side & 4 ? .004f : -.004f));
                        if (x == seenAt[0] && y == seenAt[1] && z == seenAt[2]) continue; seenAt[0] = x; seenAt[1] = y; seenAt[2] = z;
                        auto it = grid.find(slot(x, y, z)); if (it == grid.end()) continue;
                        for (auto p : it->second) if (p != id[a] && p != id[b]) { V3 g = at[p] - A; float u = dot(g, d) / (l * l); if (u * l < .008f || (1 - u) * l < .008f || len(g - d * u) > .003f) continue; if (std::fabs(u - .5f) < best) best = std::fabs(u - .5f), s = u; }
                    }
                    if (s < 0) continue;
                    Vert h = mid(m.v[a], m.v[b]); h.p = A + d * s; for (int j = 0; j < 4; j++) h.uv[j] = m.v[a].uv[j] * (1 - s) + m.v[b].uv[j] * s; for (int j = 0; j < 3; j++) h.c[j] = m.v[a].c[j] * (1 - s) + m.v[b].c[j] * s;
                    h.p.x = std::round(h.p.x * 4096) / 4096; h.p.y = std::round(h.p.y * 4096) / 4096; h.p.z = std::round(h.p.z * 4096) / 4096;
                    uint32_t i = (uint32_t)m.v.size(); m.v.push_back(h); out.push_back({{a, i, c}, q.s}); out.push_back({{i, b, c}, q.s}); cut = true; cuts++;
                }
                if (!cut) out.push_back(q);
            }
            t.swap(out); if (!cuts) break;
        }
    }
};
static V3 faceOf(const Mesh& m, const Tri& q) { return cross(m.v[q.v[1]].p - m.v[q.v[0]].p, m.v[q.v[2]].p - m.v[q.v[0]].p); }

// Walls of single stones have pinholes where the corners of neighbours meet, and round corners make them wider. So every
// such stone gets a body of mortar: a dark box inside it that reaches under its neighbours, only where there are any.
struct Stone { V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; float uv0[4] = {1e9f, 1e9f, 1e9f, 1e9f}, uv1[4] = {-1e9f, -1e9f, -1e9f, -1e9f}; double volume = 0; bool fine = true; Vert v; u8 s = 0; int faces = 0; };
static float& ax(V3& v, int k) { return k == 0 ? v.x : k == 1 ? v.y : v.z; }
static vector<Stone> findStones(const Work& w) {
    const Mesh& m = w.m; uint32_t n; auto id = weld(m.v, n); vector<uint32_t> up(n); for (uint32_t i = 0; i < n; i++) up[i] = i;
    auto root = [&](uint32_t i) { while (up[i] != i) i = up[i] = up[up[i]]; return i; };
    for (auto& q : w.t) { up[root(id[q.v[0]])] = root(id[q.v[1]]); up[root(id[q.v[1]])] = root(id[q.v[2]]); }
    std::unordered_map<uint32_t, Stone> all;
    for (auto& q : w.t) { auto& o = all[root(id[q.v[0]])]; if (!o.faces++) o.v = m.v[q.v[0]], o.s = q.s; o.fine &= q.s == o.s && w.kind[q.s] == STONE;
        for (auto i : q.v) { V3 p = m.v[i].p; for (int k = 0; k < 3; k++) ax(o.lo, k) = std::min(ax(o.lo, k), ax(p, k)), ax(o.hi, k) = std::max(ax(o.hi, k), ax(p, k)); for (int k = 0; k < 4; k++) o.uv0[k] = std::min(o.uv0[k], m.v[i].uv[k]), o.uv1[k] = std::max(o.uv1[k], m.v[i].uv[k]); }
        o.volume += dot(m.v[q.v[0]].p - o.v.p, cross(m.v[q.v[1]].p - o.v.p, m.v[q.v[2]].p - o.v.p)) / 6; }
    vector<Stone> r; for (auto& x : all) { auto& o = x.second; V3 d = o.hi - o.lo; float big = std::max({d.x, d.y, d.z}), small = std::min({d.x, d.y, d.z}); if (o.fine && o.faces >= 8 && big < 4 && small > .08f && std::fabs(o.volume) > .7 * d.x * d.y * d.z) r.push_back(o); }
    std::sort(r.begin(), r.end(), [](const Stone& a, const Stone& b) { return std::tie(a.lo.x, a.lo.y, a.lo.z) < std::tie(b.lo.x, b.lo.y, b.lo.z); });
    return r;
}
static void mortar(Work& w, vector<Stone>& r) {
    if (r.size() < 6) return; const float reach = .12f, under = .045f;
    for (size_t i = 0; i < r.size(); i++) {
        auto& a = r[i]; bool by[3][2] = {};
        for (size_t j = 0; j < r.size(); j++) { if (j == i) continue; auto& b = r[j]; if (b.lo.x > a.hi.x + reach) break; if (b.hi.x < a.lo.x - reach) continue;
            for (int k = 0; k < 3; k++) { int u = (k + 1) % 3, v = (k + 2) % 3; if (std::min(ax(a.hi, u), ax(b.hi, u)) - std::max(ax(a.lo, u), ax(b.lo, u)) < .05f || std::min(ax(a.hi, v), ax(b.hi, v)) - std::max(ax(a.lo, v), ax(b.lo, v)) < .05f) continue;
                if (std::fabs(ax(b.lo, k) - ax(a.hi, k)) < reach) by[k][1] = true; if (std::fabs(ax(a.lo, k) - ax(b.hi, k)) < reach) by[k][0] = true; } }
        int along = 0; for (int k = 0; k < 3; k++) along += by[k][0] || by[k][1]; if (along < 2) continue;            // a wall runs two ways; a lone row does not need it
        V3 lo = a.lo, hi = a.hi; for (int k = 0; k < 3; k++) { float in = std::min(.13f, (ax(a.hi, k) - ax(a.lo, k)) * .4f); ax(lo, k) += by[k][0] ? -under : in; ax(hi, k) -= by[k][1] ? -under : in; }
        for (int k = 0; k < 3; k++) for (int side = 0; side < 2; side++) {
            int u = (k + 1) % 3, v = (k + 2) % 3; uint32_t first = (uint32_t)w.m.v.size();
            for (int c = 0; c < 4; c++) { Vert h = a.v; float fu = c == 1 || c == 2, fv = c > 1; ax(h.p, k) = side ? ax(hi, k) : ax(lo, k); ax(h.p, u) = fu ? ax(hi, u) : ax(lo, u); ax(h.p, v) = fv ? ax(hi, v) : ax(lo, v);
                h.n = {}; ax(h.n, k) = side ? 1.f : -1.f; for (int j = 0; j < 4; j++) { float f = .1f + .8f * (j & 1 ? fv : fu); h.uv[j] = a.uv0[j] + (a.uv1[j] - a.uv0[j]) * f; } for (auto& t : h.c) t *= .42f; w.m.v.push_back(h); }
            bool turned = (a.volume > 0) == (side == 1); for (auto q : {std::array<uint32_t, 3>{0, 1, 2}, std::array<uint32_t, 3>{0, 2, 3}}) w.t.push_back(turned ? Tri{{first + q[0], first + q[1], first + q[2]}, a.s} : Tri{{first + q[0], first + q[2], first + q[1]}, a.s});
        }
    }
}
static void remaster(Work& w) {
    Mesh& m = w.m; for (size_t s = 0; s < m.s.size(); s++) for (size_t i = 0; i + 2 < m.s[s].idx.size(); i += 3) w.t.push_back({{m.s[s].idx[i], m.s[s].idx[i + 1], m.s[s].idx[i + 2]}, (u8)s});
    auto stones = findStones(w);
    size_t before = w.t.size(), most; {
        double lawn = 0; for (auto& q : w.t) if (w.kind[q.s] == GROUND) lawn += len(faceOf(m, q)) * .5;
        most = before + (size_t)std::min(45000., 2500 + before * 3. + lawn * 5); }
    // which way the authored faces wind compared with their normals (mirrored parts exist)
    auto out = [&](const Tri& q) { V3 f = unit(faceOf(m, q)); return dot(f, m.v[q.v[0]].n + m.v[q.v[1]].n + m.v[q.v[2]].n) < 0 ? f * -1 : f; };
    struct Edge { V3 n; int count = 0; float worst = 1; bool hollow = false; V3 mid; };
    auto sharp = [&](vector<char>& at, vector<char>& open, uint32_t& n, vector<uint32_t>& id) {       // points on an outer corner
        id = weld(m.v, n); at.assign(n, 0); open.assign(n, 0); std::unordered_map<uint64_t, Edge> e;
        for (auto& q : w.t) { V3 f = out(q), c = (m.v[q.v[0]].p + m.v[q.v[1]].p + m.v[q.v[2]].p) * (1 / 3.f); for (int k = 0; k < 3; k++) {
            uint64_t a = id[q.v[k]], b = id[q.v[(k + 1) % 3]]; if (a == b) continue; auto& x = e[a < b ? a << 32 | b : b << 32 | a];
            if (x.count) { x.worst = std::min(x.worst, dot(x.n, f)); if (dot(x.n, c - x.mid) > 1e-4f) x.hollow = true; } else x.n = f, x.mid = c;
            x.count++; } }
        for (auto& x : e) { uint32_t a = (uint32_t)(x.first >> 32), b = (uint32_t)x.first; if (x.second.count == 1) open[a] = open[b] = 1; else if (x.second.count == 2 && x.second.worst < .55f && !x.second.hollow) at[a] = at[b] = 1; }
    };
    vector<char> at, open; uint32_t n; vector<uint32_t> id; vector<float> thick;                    // how thin the part is that a point belongs to
    auto parts = [&] { vector<uint32_t> up(n); for (uint32_t i = 0; i < n; i++) up[i] = i; std::function<uint32_t(uint32_t)> root = [&](uint32_t i) { while (up[i] != i) i = up[i] = up[up[i]]; return i; };
        for (auto& q : w.t) { up[root(id[q.v[0]])] = root(id[q.v[1]]); up[root(id[q.v[1]])] = root(id[q.v[2]]); }
        vector<V3> lo(n, {1e9f, 1e9f, 1e9f}), hi(n, {-1e9f, -1e9f, -1e9f}); for (size_t i = 0; i < m.v.size(); i++) { auto& a = lo[root(id[i])]; auto& b = hi[root(id[i])]; V3 p = m.v[i].p; a = {std::min(a.x, p.x), std::min(a.y, p.y), std::min(a.z, p.z)}; b = {std::max(b.x, p.x), std::max(b.y, p.y), std::max(b.z, p.z)}; }
        thick.assign(n, 0); for (uint32_t i = 0; i < n; i++) { V3 d = hi[root(i)] - lo[root(i)]; thick[i] = std::min({d.x, d.y, d.z}); } };
    w.divide([&](const V3& a, const V3& b, uint32_t, uint32_t, int k) { return len(a - b) > STEP[k] * 1.4f; }, 7, most);
    w.stitch(6, most); sharp(at, open, n, id);
    // rows of points beside worn edges, so the round has something to bend
    for (int turn = 0; turn < 4 && w.t.size() < most; turn++) {
        vector<char> hot = at; parts(); for (uint32_t i = 0; i < n; i++) if (thick[i] < .22f) hot[i] = 2;
        w.divide([&](const V3& a, const V3& b, uint32_t i, uint32_t j, int k) { return (i < hot.size() && j < hot.size()) && (hot[i] + hot[j] == 1) && k != GROUND && k != ROOF && len(a - b) > .16f; }, 1, most);
        sharp(at, open, n, id);
    }
    w.stitch(6, most); sharp(at, open, n, id); parts();
    vector<V3> pos(n), push(n); vector<float> wear(n, 9), up(n, 2), low(n, 1e9f); vector<int> mask(n), count(n);
    for (size_t i = 0; i < m.v.size(); i++) pos[id[i]] = m.v[i].p;
    vector<vector<V3>> sides(n);
    for (auto& q : w.t) { V3 f = out(q); int k = w.kind[q.s]; for (auto v : q.v) { uint32_t p = id[v]; mask[p] |= 1 << k; up[p] = std::min(up[p], f.y); wear[p] = std::min(wear[p], WEAR[k]); bool known = false; for (auto& o : sides[p]) known |= dot(o, f) > .97f; if (!known) sides[p].push_back(f); } }
    vector<float> thin(n, 1); for (auto& q : w.t) for (int k = 0; k < 3; k++) { uint32_t a = id[q.v[k]], b = id[q.v[(k + 1) % 3]]; float l = len(pos[a] - pos[b]); if (l > .001f) thin[a] = std::min(thin[a], l), thin[b] = std::min(thin[b], l); }
    // worn edges: outer corners go in along all their sides
    for (uint32_t p = 0; p < n; p++) if (at[p] && !open[p] && !(mask[p] & (1 << STILL | 1 << ROOF))) {
        V3 in; for (auto& s : sides[p]) in = in - s; float grain = .75f + .5f * value(pos[p] * 2.3f); push[p] = in * (std::min({wear[p] * .55f, thick[p] * .05f, thin[p] * .1f}) * grain);
    }
    // ground: a field that wanders sideways, still wherever something stands on it, ends or is laid by hand
    // (a lawn is often a sheet lying on the gravel: its edge may wander as long as there is ground all round it)
    auto flat = [](float x, float z) { return ((int64_t)std::floor(x) << 32) ^ (uint32_t)(int)std::floor(z); };
    std::unordered_map<int64_t, vector<uint32_t>> floors;
    for (uint32_t i = 0; i < w.t.size(); i++) { auto& q = w.t[i]; int k = w.kind[q.s]; V3 a = m.v[q.v[0]].p, b = m.v[q.v[1]].p, c = m.v[q.v[2]].p; bool level = out(q).y > .9f; if (k == STILL || (level && k != GROUND)) continue;
        for (int x = (int)std::floor(std::min({a.x, b.x, c.x})); x <= (int)std::floor(std::max({a.x, b.x, c.x})); x++) for (int z = (int)std::floor(std::min({a.z, b.z, c.z})); z <= (int)std::floor(std::max({a.z, b.z, c.z})); z++) if (level) floors[flat((float)x, (float)z)].push_back(i); }
    auto ground = [&](float x, float y, float z) {
        auto it = floors.find(flat(x, z)); if (it == floors.end()) return false;
        for (auto i : it->second) { V3 a = m.v[w.t[i].v[0]].p, b = m.v[w.t[i].v[1]].p, c = m.v[w.t[i].v[2]].p; float det = (b.x - a.x) * (c.z - a.z) - (c.x - a.x) * (b.z - a.z); if (std::fabs(det) < 1e-9f) continue;
            float s = ((x - a.x) * (c.z - a.z) - (c.x - a.x) * (z - a.z)) / det, r = ((b.x - a.x) * (z - a.z) - (x - a.x) * (b.z - a.z)) / det;
            if (s > -1e-3f && r > -1e-3f && s + r < 1.001f && std::fabs(a.y + s * (b.y - a.y) + r * (c.y - a.y) - y) < .12f) return true; }
        return false; };
    vector<uint32_t> fixed; for (uint32_t p = 0; p < n; p++) if (mask[p] & 1 << GROUND) {
        bool stay = up[p] < .9f || mask[p] != 1 << GROUND;
        if (!stay && open[p]) { for (int k = 0; k < 8 && !stay; k++) stay = !ground(pos[p].x + .42f * std::cos(k * .7854f), pos[p].y, pos[p].z + .42f * std::sin(k * .7854f)); if (!stay) open[p] = 0; }
        if (stay) fixed.push_back(p);
    } else if (up[p] < .5f && !(mask[p] & 1 << STILL)) fixed.push_back(p);           // the foot of a wall that stands in the grass
    std::unordered_map<int64_t, vector<uint32_t>> cell; auto slot = [](float x, float z) { return ((int64_t)std::floor(x) << 32) ^ (uint32_t)(int)std::floor(z); };
    for (auto p : fixed) cell[slot(pos[p].x, pos[p].z)].push_back(p);
    for (uint32_t p = 0; p < n; p++) if (mask[p] == 1 << GROUND && !open[p] && up[p] >= .9f) {
        float d = 1; for (int x = -1; x < 2; x++) for (int z = -1; z < 2; z++) { auto it = cell.find(slot(pos[p].x + x, pos[p].z + z)); if (it != cell.end()) for (auto q : it->second) { V3 g = pos[q] - pos[p]; if (std::fabs(g.y) < .6f) d = std::min(d, std::sqrt(g.x * g.x + g.z * g.z)); } }
        V3 a = pos[p]; float s = d * d * (3 - 2 * d);
        push[p] = V3{value(a * .55f) * .30f + value(a * 1.7f + V3{9, 0, 0}) * .12f, 0, value(a * .55f + V3{0, 0, 31}) * .30f + value(a * 1.7f + V3{0, 5, 31}) * .12f} * s;
    }
    // cliffs: every upright line of points is one bead on a string seen from above; the string is pulled smooth
    vector<char> bent(n); {
        std::unordered_map<int64_t, uint32_t> col; vector<uint32_t> of(n, UINT32_MAX); vector<V3> at0; vector<char> held; vector<vector<uint32_t>> next2;
        auto beam = [](V3 p) { return ((int64_t)std::lround(p.x * 64) << 32) ^ (uint32_t)(int)std::lround(p.z * 64); };
        auto place = [&](uint32_t p) { if (of[p] != UINT32_MAX) return of[p]; auto it = col.emplace(beam(pos[p]), (uint32_t)at0.size()); if (it.second) at0.push_back({pos[p].x, 0, pos[p].z}), held.push_back(0), next2.emplace_back(); return of[p] = it.first->second; };
        for (auto& q : w.t) if (w.kind[q.s] == CLIFF && std::fabs(out(q).y) < .5f) for (int k = 0; k < 3; k++) { uint32_t a = place(id[q.v[k]]), c = place(id[q.v[(k + 1) % 3]]); bent[id[q.v[k]]] = 1; if (a != c) { next2[a].push_back(c); next2[c].push_back(a); } }
        for (uint32_t p = 0; p < n; p++) if (mask[p]) { auto it = col.find(beam(pos[p])); if (it != col.end() && (open[p] || mask[p] & ~(1 << CLIFF | 1 << GROUND))) held[it->second] = 1; }
        for (auto& l : next2) { std::sort(l.begin(), l.end()); l.erase(std::unique(l.begin(), l.end()), l.end()); }
        auto now = at0; for (int turn = 0; turn < 20; turn++) { auto old = now; for (size_t i = 0; i < now.size(); i++) if (!held[i] && next2[i].size() > 1) { V3 c; for (auto j : next2[i]) c = c + old[j]; now[i] = old[i] + (c * (1.f / next2[i].size()) - old[i]) * .5f; V3 d = now[i] - at0[i]; float l = len(d); if (l > .38f) now[i] = at0[i] + d * (.38f / l); } }
        for (uint32_t p = 0; p < n; p++) if (bent[p]) { auto i = of[p]; if (held[i]) { bent[p] = 0; continue; } V3 a = pos[p], d = now[i] - at0[i]; d.x += value(a * .9f) * .10f + value(a * 2.6f + V3{7, 0, 0}) * .05f; d.z += value(a * .9f + V3{0, 0, 23}) * .10f + value(a * 2.6f + V3{0, 7, 23}) * .05f; push[p] = d; }
    }
    // shade: ground beside anything that rises from it, and the foot of what rises
    std::unordered_map<int64_t, vector<uint32_t>> foot; for (uint32_t p = 0; p < n; p++) if (up[p] < .5f && !(mask[p] & 1 << STILL)) foot[slot(pos[p].x, pos[p].z)].push_back(p);
    for (size_t i = 0; i < m.v.size(); i++) {
        uint32_t p = id[i]; if (mask[p] & 1 << STILL || !mask[p]) continue; V3 a = pos[p]; float shade = 1, tone = 1 + value(a * .13f) * .07f + value(a * .47f + V3{3, 0, 0}) * .05f;
        if (m.v[i].n.y > .8f) { float near2 = 1; auto look = foot.find(slot(a.x, a.z)); for (int x = -1; x < 2; x++) for (int z = -1; z < 2; z++) { look = foot.find(slot(a.x + x, a.z + z)); if (look == foot.end()) continue;
            for (auto q : look->second) { V3 g = pos[q] - a; if (g.y > .25f && g.y < 3) near2 = std::min(near2, g.x * g.x + g.z * g.z); } } shade = .70f + .30f * std::sqrt(near2); }
        float warmth = value(a * .21f + V3{0, 0, 50}) * .035f;
        float c[3] = {tone * shade * (1 + warmth), tone * shade, tone * shade * (1 - warmth)}; for (int k = 0; k < 3; k++) m.v[i].c[k] = clampf(m.v[i].c[k] * c[k] * .95f, .1f, 1);
    }
    // pictures stay where they lie while the ground's points move under them: shift the coordinates with the point
    vector<char> done(m.v.size());
    for (auto& q : w.t) if (w.kind[q.s] == GROUND) { Vert o[3] = {m.v[q.v[0]], m.v[q.v[1]], m.v[q.v[2]]}; V3 e1 = pos[id[q.v[1]]] - pos[id[q.v[0]]], e2 = pos[id[q.v[2]]] - pos[id[q.v[0]]];
        float det = e1.x * e2.z - e2.x * e1.z; if (std::fabs(det) < 1e-6f) continue;
        for (int k = 0; k < 3; k++) if (!done[q.v[k]]) { V3 d = push[id[q.v[k]]]; float s = (d.x * e2.z - e2.x * d.z) / det, r = (e1.x * d.z - d.x * e1.z) / det;
            for (int u = 0; u < 4; u++) m.v[q.v[k]].uv[u] += s * (o[1].uv[u] - o[0].uv[u]) + r * (o[2].uv[u] - o[0].uv[u]); done[q.v[k]] = 1; } }
    // round light over the bent cliffs
    { vector<V3> side(n); for (auto& q : w.t) if (w.kind[q.s] == CLIFF && std::fabs(out(q).y) < .5f) { V3 a = pos[id[q.v[0]]] + push[id[q.v[0]]], b = pos[id[q.v[1]]] + push[id[q.v[1]]], c = pos[id[q.v[2]]] + push[id[q.v[2]]], f = cross(b - a, c - a); if (dot(f, out(q)) < 0) f = f * -1; for (auto v : q.v) side[id[v]] = side[id[v]] + f; }
      for (auto& q : w.t) if (w.kind[q.s] == CLIFF && std::fabs(out(q).y) < .5f) for (auto v : q.v) if (bent[id[v]]) m.v[v].n = unit(side[id[v]], m.v[v].n); }
    // round light over the worn edges
    for (size_t i = 0; i < m.v.size(); i++) { uint32_t p = id[i]; if (at[p] && !open[p] && !bent[p] && len(push[p]) > 0) { V3 s; for (auto& f : sides[p]) s = s + f; m.v[i].n = unit(m.v[i].n + unit(s, m.v[i].n) * 1.2f, m.v[i].n); } m.v[i].p = m.v[i].p + push[p]; }
    mortar(w, stones);
    for (auto& s : m.s) s.idx.clear(); for (auto& q : w.t) for (auto v : q.v) m.s[q.s].idx.push_back(v);
}
int main(int argc, char** argv) {
    if (argc < 2) return 1;
    struct Job { std::string in, out, kinds; }; vector<Job> jobs; std::ifstream f(argv[1]); std::string line;
    while (std::getline(f, line)) { std::stringstream ss(line); Job j; if (std::getline(ss, j.in, '\t') && std::getline(ss, j.out, '\t') && std::getline(ss, j.kinds)) jobs.push_back(j); }
    std::atomic<size_t> next{0}; std::atomic<int> bad{0}; vector<std::thread> pool;
    for (int t = 0; t < (argc > 2 ? std::stoi(argv[2]) : 8); t++) pool.emplace_back([&] {
        for (size_t i; (i = next++) < jobs.size();) try {
            Work w; w.m = load(jobs[i].in); std::stringstream ss(jobs[i].kinds); std::string k; while (std::getline(ss, k, ',')) { int at = STILL; for (int j = 0; j < KINDS; j++) if (k == NAMES[j]) at = j; w.kind.push_back(at); }
            w.kind.resize(w.m.s.size(), STILL); size_t a = 0; for (auto& s : w.m.s) a += s.idx.size() / 3; remaster(w);
            if (w.m.tangents) { auto tan = tangents(w.m); save(w.m, jobs[i].out, &tan); } else save(w.m, jobs[i].out, nullptr);
            printf("%zu -> %zu\t%s\n", a, w.t.size(), jobs[i].out.c_str());
        } catch (std::exception& e) { bad++; printf("FAILED %s: %s\n", jobs[i].in.c_str(), e.what()); }
    });
    for (auto& t : pool) t.join();
    return bad ? 2 : 0;
}
