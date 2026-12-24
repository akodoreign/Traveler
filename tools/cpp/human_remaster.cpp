// Remasters the game's human models: rounder outlines, smooth normals, painted shading in every point.
//   human_remaster JOBS.txt [threads]      one job a line: input.mdl <tab> output.mdl <tab> kind,kind,... (one per surface)
// Kinds: skin cloth hair metal leather plain; with a * the surface has no picture and is wrapped in fabric. Points that were there stay where they are (hats, belts, clothes keep
// fitting); new ones are put on the curve between them (PN triangles), only where an outline would show a corner.
// A person is about 113 units tall. Build: tools/cpp/build.bat
#include "mesh.h"
#include "hems.h"

// The normals as they were authored, evened out over the seams between points in one place (within about 40 degrees).
static void smooth(Mesh& m) {
    uint32_t n; auto id = weld(m.v, n);
    vector<vector<uint32_t>> at(n);
    for (uint32_t i = 0; i < m.v.size(); i++) at[id[i]].push_back(i);
    vector<V3> face(m.v.size());
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) {
        V3 a = m.v[s.idx[i]].p, b = m.v[s.idx[i + 1]].p, c = m.v[s.idx[i + 2]].p, f = cross(b - a, c - a);
        for (int k = 0; k < 3; k++) face[s.idx[i + k]] = face[s.idx[i + k]] + f;
    }
    for (size_t i = 0; i < m.v.size(); i++) m.v[i].n = unit(m.v[i].n, unit(face[i]));
    vector<V3> out(m.v.size());
    for (auto& group : at) for (auto i : group) {
        V3 sum; for (auto j : group) if (dot(m.v[i].n, m.v[j].n) > .76f) sum = sum + m.v[j].n;
        out[i] = unit(sum, m.v[i].n);
    }
    for (size_t i = 0; i < out.size(); i++) m.v[i].n = out[i];
}

static Vert between(const Vert& a, const Vert& b) {
    Vert r; r.p = (a.p + b.p) * .5f;
    V3 d = b.p - a.p; float dd = dot(d, d);
    V3 s = a.n + b.n, bent = dd > 1e-12f ? unit(s - d * (2 * dot(d, s) / dd * .5f), unit(s, a.n)) : unit(s, a.n);
    r.n = unit(s * .25f + bent * .5f, a.n);
    for (int k = 0; k < 4; k++) r.uv[k] = (a.uv[k] + b.uv[k]) * .5f;
    for (int k = 0; k < 3; k++) r.c[k] = (a.c[k] + b.c[k]) * .5f;
    std::array<std::pair<int, float>, 8> all; int n = 0;
    for (auto* v : {&a, &b}) for (auto& w : v->w) if (w.second > 0) {
        int k = 0; while (k < n && all[k].first != w.first) k++;
        if (k == n) all[n++] = {w.first, 0.f};
        all[k].second += w.second * .5f;
    }
    std::sort(all.begin(), all.begin() + n, [](auto& x, auto& y) { return x.second != y.second ? x.second > y.second : x.first < y.first; });
    float sum = 0; n = std::min(n, 4); for (int k = 0; k < n; k++) sum += all[k].second;
    for (int k = 0; k < n; k++) r.w[k] = {all[k].first, all[k].second / sum};
    return r;
}

// One round: every edge that bends is split on its curve. Both sides of an edge decide the same, so nothing tears.
static size_t refine(Mesh& m, float lift, float shortest, float most = .55f) {
    uint32_t n; auto id = weld(m.v, n);
    vector<V3> pn(n), pp(n); vector<u8> sharp(n, 0); vector<int> first(n, -1);
    for (size_t i = 0; i < m.v.size(); i++) { pn[id[i]] = pn[id[i]] + m.v[i].n; pp[id[i]] = m.v[i].p; }
    for (auto& v : pn) v = unit(v);
    for (size_t i = 0; i < m.v.size(); i++) if (dot(m.v[i].n, pn[id[i]]) < .82f) sharp[id[i]] = 1;
    std::unordered_map<uint64_t, int> uses; uses.reserve(m.v.size() * 4);
    auto key = [](uint32_t a, uint32_t b) { return a < b ? (uint64_t)a << 32 | b : (uint64_t)b << 32 | a; };
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) uses[key(id[s.idx[i + k]], id[s.idx[i + (k + 1) % 3]])]++;
    struct Cut { bool split = false; V3 shift; };
    std::unordered_map<uint64_t, Cut> cuts; cuts.reserve(uses.size() / 2);
    for (auto& [k, used] : uses) {
        uint32_t a = (uint32_t)(k >> 32), b = (uint32_t)k;
        if (a == b) continue;
        V3 d = pp[b] - pp[a]; float l = len(d);
        if (l < shortest || dot(pn[a], pn[b]) < -.2f) continue;
        V3 shift = pn[a] * dot(d, pn[a]) - pn[b] * dot(d, pn[b]);
        shift = shift * -.125f;
        float s = len(shift);
        if (s < lift || l > 9) continue;                                // (a spear shaft or a blade is not a sleeve)
        if (sharp[a] || sharp[b] || used != 2) shift = {};              // a hem or a hard edge keeps its line
        else if (s > std::min(l * .13f, most)) shift = shift * (std::min(l * .13f, most) / s);
        cuts[k] = {true, shift};
    }
    if (cuts.empty()) return 0;
    std::unordered_map<uint64_t, uint32_t> made; made.reserve(cuts.size() * 2);
    size_t added = 0;
    for (auto& s : m.s) {
        vector<uint32_t> out; out.reserve(s.idx.size() * 2);
        for (size_t i = 0; i < s.idx.size(); i += 3) {
            uint32_t v[3] = {s.idx[i], s.idx[i + 1], s.idx[i + 2]}, e[3]; int mask = 0;
            for (int k = 0; k < 3; k++) {
                uint32_t a = v[k], b = v[(k + 1) % 3];
                auto cut = cuts.find(key(id[a], id[b]));
                if (cut == cuts.end()) continue;
                mask |= 1 << k;
                auto [it, fresh] = made.try_emplace(key(a, b), (uint32_t)m.v.size());
                if (fresh) {
                    bool turn = id[a] > id[b]; Vert x = turn ? between(m.v[b], m.v[a]) : between(m.v[a], m.v[b]);
                    x.p = (pp[std::min(id[a], id[b])] + pp[std::max(id[a], id[b])]) * .5f + cut->second.shift;
                    m.v.push_back(x);
                }
                e[k] = it->second;
            }
            auto tri = [&](uint32_t a, uint32_t b, uint32_t c) { out.insert(out.end(), {a, b, c}); };
            if (!mask) { tri(v[0], v[1], v[2]); continue; }
            if (mask == 7) { tri(v[0], e[0], e[2]); tri(e[0], v[1], e[1]); tri(e[2], e[1], v[2]); tri(e[0], e[1], e[2]); added += 3; continue; }
            int bits = (mask & 1) + (mask >> 1 & 1) + (mask >> 2 & 1);
            if (bits == 1) { int k = mask == 1 ? 0 : mask == 2 ? 1 : 2; uint32_t a = v[k], b = v[(k + 1) % 3], c = v[(k + 2) % 3]; tri(a, e[k], c); tri(e[k], b, c); added++; continue; }
            int k = mask == 3 ? 0 : mask == 6 ? 1 : 2;                   // edges k and k+1 are cut; they meet in b
            uint32_t a = v[k], b = v[(k + 1) % 3], c = v[(k + 2) % 3], ab = e[k], bc = e[(k + 1) % 3];
            tri(ab, b, bc);
            if (len(m.v[ab].p - m.v[c].p) < len(m.v[a].p - m.v[bc].p)) { tri(a, ab, c); tri(ab, bc, c); } else { tri(a, ab, bc); tri(a, bc, c); }
            added += 2;
        }
        s.idx.swap(out);
    }
    return added;
}

// ---------------------------------------------------------------- how much sky each point sees
struct Bvh {
    struct Node { V3 lo, hi; int first, count; };           // count 0: children at first, first + 1
    struct Tri { V3 a, e, f; };
    vector<Node> node; vector<Tri> tri;
    explicit Bvh(const Mesh& m) {
        for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) {
            V3 a = m.v[s.idx[i]].p; tri.push_back({a, m.v[s.idx[i + 1]].p - a, m.v[s.idx[i + 2]].p - a});
        }
        node.reserve(tri.size() * 2 + 2); node.push_back({}); build(0, 0, (int)tri.size());
    }
    static V3 mid(const Tri& t) { return t.a + (t.e + t.f) * (1.f / 3); }
    void build(int at, int a, int b) {
        V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}, cl = lo, ch = hi;
        auto grow = [](V3& l, V3& h, V3 p) { l = {std::min(l.x, p.x), std::min(l.y, p.y), std::min(l.z, p.z)}; h = {std::max(h.x, p.x), std::max(h.y, p.y), std::max(h.z, p.z)}; };
        for (int i = a; i < b; i++) { grow(lo, hi, tri[i].a); grow(lo, hi, tri[i].a + tri[i].e); grow(lo, hi, tri[i].a + tri[i].f); grow(cl, ch, mid(tri[i])); }
        node[at].lo = lo; node[at].hi = hi;
        V3 d = ch - cl; int ax = d.x > d.y && d.x > d.z ? 0 : d.y > d.z ? 1 : 2;
        if (b - a <= 4 || d[ax] < 1e-6f) { node[at].first = a; node[at].count = b - a; if (b == a) node[at].count = 0, node[at].first = -1; return; }
        int half = (a + b) / 2;
        std::nth_element(tri.begin() + a, tri.begin() + half, tri.begin() + b, [ax](const Tri& x, const Tri& y) { return mid(x)[ax] < mid(y)[ax]; });
        int c = (int)node.size(); node.push_back({}); node.push_back({});
        node[at].first = c; node[at].count = 0;
        build(c, a, half); build(c + 1, half, b);
    }
    float hit(V3 o, V3 d, float far) const {                // the nearest hit up to `far`, or far
        V3 inv{1 / (std::fabs(d.x) < 1e-9f ? 1e-9f : d.x), 1 / (std::fabs(d.y) < 1e-9f ? 1e-9f : d.y), 1 / (std::fabs(d.z) < 1e-9f ? 1e-9f : d.z)};
        int stack[64], top = 0; stack[top++] = 0;
        while (top) {
            const Node& n = node[stack[--top]];
            if (n.first < 0) continue;
            float x1 = (n.lo.x - o.x) * inv.x, x2 = (n.hi.x - o.x) * inv.x, y1 = (n.lo.y - o.y) * inv.y, y2 = (n.hi.y - o.y) * inv.y, z1 = (n.lo.z - o.z) * inv.z, z2 = (n.hi.z - o.z) * inv.z;
            float t0 = std::max({std::min(x1, x2), std::min(y1, y2), std::min(z1, z2), 0.f}), t1 = std::min({std::max(x1, x2), std::max(y1, y2), std::max(z1, z2), far});
            if (t0 > t1) continue;
            if (!n.count) { stack[top++] = n.first; stack[top++] = n.first + 1; continue; }
            for (int i = n.first; i < n.first + n.count; i++) {
                const Tri& t = tri[i]; V3 p = cross(d, t.f); float det = dot(t.e, p);
                if (std::fabs(det) < 1e-12f) continue;
                float q = 1 / det; V3 s = o - t.a; float u = dot(s, p) * q; if (u < 0 || u > 1) continue;
                V3 r = cross(s, t.e); float v = dot(d, r) * q; if (v < 0 || u + v > 1) continue;
                float h = dot(t.f, r) * q; if (h > 1e-4f && h < far) far = h;
            }
        }
        return far;
    }
};

static float hash(int x, int y, int z) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffffff) / 16777215.f; }
static float noise(V3 p) {
    int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); float u = p.x - x, v = p.y - y, w = p.z - z;
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); float r = 0;
    for (int i = 0; i < 8; i++) r += hash(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2)) * (i & 1 ? u : 1 - u) * (i & 2 ? v : 1 - v) * (i & 4 ? w : 1 - w);
    return r;
}

static void paint(Mesh& m, const vector<std::string>& kinds) {
    uint32_t n; auto id = weld(m.v, n);
    vector<V3> pp(n), pn(n), sum(n); vector<float> cnt(n, 0), edge(n, 0);
    for (size_t i = 0; i < m.v.size(); i++) { pp[id[i]] = m.v[i].p; pn[id[i]] = pn[id[i]] + m.v[i].n; }
    for (auto& v : pn) v = unit(v);
    vector<std::pair<uint32_t, uint32_t>> links;
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) {
        uint32_t a = id[s.idx[i + k]], b = id[s.idx[i + (k + 1) % 3]]; if (a == b) continue;
        links.push_back({a, b}); float l = len(pp[a] - pp[b]);
        sum[a] = sum[a] + pp[b]; sum[b] = sum[b] + pp[a]; cnt[a]++; cnt[b]++; edge[a] += l; edge[b] += l;
    }
    Bvh bvh(m);
    const int RAYS = 48; vector<V3> dir;                    // cosine-weighted, evenly spread
    for (int i = 0; i < RAYS; i++) { float r = std::sqrt((i + .5f) / RAYS), a = i * 2.399963f; dir.push_back({r * std::cos(a), r * std::sin(a), std::sqrt(1 - r * r)}); }
    vector<float> open(n, 1), bend(n, 0);
    const float FAR_ = 11;
    for (uint32_t i = 0; i < n; i++) {
        if (!cnt[i]) continue;
        V3 N = pn[i], T = unit(cross(std::fabs(N.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, N)), B = cross(N, T);
        float turn = hash(i, 7, 3) * 6.2832f, cs = std::cos(turn), sn = std::sin(turn), got = 0; V3 o = pp[i] + N * .09f;
        for (auto d : dir) {
            float x = d.x * cs - d.y * sn, y = d.x * sn + d.y * cs, h = bvh.hit(o, T * x + B * y + N * d.z, FAR_) / FAR_;
            got += std::sqrt(h);
        }
        open[i] = got / RAYS;
        float e = edge[i] / cnt[i]; if (e > 1e-6f) bend[i] = clampf(dot(sum[i] * (1 / cnt[i]) - pp[i], N) / e * 3, -1, 1);   // + in a fold, - on a ridge
    }
    for (int round = 0; round < 3; round++) {               // even out the grain
        vector<float> a(n, 0), b(n, 0);
        for (auto [p, q] : links) { a[p] += open[q]; a[q] += open[p]; b[p] += bend[q]; b[q] += bend[p]; }
        for (uint32_t i = 0; i < n; i++) if (cnt[i]) { open[i] = open[i] * .5f + a[i] / cnt[i] * .5f; bend[i] = bend[i] * .5f + b[i] / cnt[i] * .5f; }
    }
    vector<int> kind(m.v.size(), 0);
    static const char* NAMES[] = {"plain", "skin", "cloth", "hair", "metal", "leather"};
    for (size_t s = 0; s < m.s.size(); s++) for (int k = 0; k < 6; k++) if (s < kinds.size() && kinds[s] == NAMES[k]) for (auto i : m.s[s].idx) kind[i] = k;
    static const float RIDGE[] = {.05f, .07f, .09f, .12f, .20f, .13f}, FOLD[] = {.18f, .55f, .30f, .30f, .32f, .30f}, GRAIN[] = {.02f, .035f, .06f, .10f, .05f, .10f};
    for (size_t i = 0; i < m.v.size(); i++) {
        int k = kind[i]; uint32_t p = id[i]; float a = clampf(.36f + .70f * open[p], .36f, 1);
        float g = .93f - std::max(bend[p], 0.f) * FOLD[k] + std::max(-bend[p], 0.f) * RIDGE[k];
        g += (noise(pp[p] * .33f) * .65f + noise(pp[p] * 1.1f) * .35f - .5f) * 2 * GRAIN[k];
        float deep = 1 - a;                                 // skin glows red in its creases, everything else goes a little warm
        float tint[3] = {1 + deep * (k == 1 ? .42f : .12f), 1 - deep * (k == 1 ? .10f : 0), 1 - deep * (k == 1 ? .12f : .06f)};
        if (k == 1) {                                       // living skin: blood under it here and there, warmer in the hollows
            float flush = (noise(pp[p] * .16f + V3{40, 0, 0}) - .5f) * .16f + std::max(bend[p], 0.f) * .25f;
            tint[1] -= flush * .55f; tint[2] -= flush * .75f;
        }
        for (int c = 0; c < 3; c++) m.v[i].c[c] = clampf(a * g * tint[c], .12f, 1);
    }
}

static void wrap(Mesh& m, const vector<u8>& fabric) {
    vector<Corner> corner = fabricCoords(m, fabric); size_t c = 0;
    struct Made { float u, v; uint32_t i; };
    std::unordered_map<uint32_t, vector<Made>> made;
    for (size_t s = 0; s < m.s.size(); s++) if (fabric[s]) for (auto& at : m.s[s].idx) {
        auto& list = made[at]; float U = corner[c].u, V = corner[c].v; uint32_t got = ~0u; c++;
        for (auto& x : list) if (std::fabs(x.u - U) < 1e-3f && std::fabs(x.v - V) < 1e-3f) got = x.i;
        if (got == ~0u) { got = (uint32_t)m.v.size(); Vert x = m.v[at]; x.uv[0] = U; x.uv[1] = V; m.v.push_back(x); list.push_back({U, V, got}); }
        at = got;
    }
    m.uvshort = false; m.tangents = true; if (!m.uvdim) m.uvdim = 2;
}

static void used(Mesh& m) {                                 // drop points no triangle uses
    vector<uint32_t> to(m.v.size(), ~0u); vector<Vert> v;
    for (auto& s : m.s) for (auto& i : s.idx) { if (to[i] == ~0u) { to[i] = (uint32_t)v.size(); v.push_back(m.v[i]); } i = to[i]; }
    if (!v.empty()) m.v.swap(v);
}

static size_t tris(const Mesh& m) { size_t n = 0; for (auto& s : m.s) n += s.idx.size() / 3; return n; }

static std::string job(const std::string& in, const std::string& out, const std::string& list) {
    vector<std::string> kinds; { std::stringstream ss(list); std::string k; while (std::getline(ss, k, ',')) kinds.push_back(k); }
    vector<u8> fabric(kinds.size(), 0); bool any = false;
    for (size_t i = 0; i < kinds.size(); i++) if (!kinds[i].empty() && kinds[i].back() == '*') { kinds[i].pop_back(); fabric[i] = any = true; }
    Mesh m = load(in); size_t before = tris(m), points = m.v.size();
    if (m.v.empty() || !before) { std::ifstream a(in, std::ios::binary); std::ofstream b(out, std::ios::binary); b << a.rdbuf(); return "copied"; }
    smooth(m);
    vector<u8> cloth; if (m.weights && in.find("_decal") == std::string::npos) for (auto& k : kinds) cloth.push_back(k == "cloth" || k == "leather");
    evenRims(m, cloth);
    // An outline corner shows from about 0.04 units (a tenth of a pixel in the field, one in the closest shot).
    size_t most = std::max<size_t>(before + 6000, before > 60000 ? before + before / 8 : before * 9 / 4);
    bool prop = std::all_of(kinds.begin(), kinds.end(), [](auto& k) { return k == "plain"; });      // books, boards: flat stays flat
    for (float lift : {.05f, .05f, .07f}) {
        Mesh was = m;
        if (!refine(m, lift, .35f, prop ? .12f : .55f)) break;
        if (tris(m) > most) { m = was; if (!refine(m, lift * 3, .5f, prop ? .12f : .55f) || tris(m) > most) { m = was; break; } }
    }
    fabric.resize(m.s.size(), 0); if (any && m.weights) wrap(m, fabric);
    used(m); size_t hem = rollHems(m, cloth); paint(m, kinds);
    vector<std::array<float, 4>> t; if (m.tangents) t = tangents(m);
    save(m, out, m.tangents ? &t : nullptr);
    char line[160]; snprintf(line, sizeof line, "points %zu -> %zu, triangles %zu -> %zu, hems %zu", points, m.v.size(), before, tris(m), hem);
    return line;
}

int main(int argc, char** argv) {
    if (argc < 2) { puts("human_remaster JOBS.txt [threads]"); return 2; }
    vector<std::array<std::string, 3>> jobs; std::ifstream f(argv[1]); std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::array<std::string, 3> j; std::stringstream ss(line); for (auto& x : j) std::getline(ss, x, '\t');
        if (!j[1].empty()) jobs.push_back(j);
    }
    int threads = argc > 2 ? atoi(argv[2]) : std::max(1, (int)std::thread::hardware_concurrency() - 6);
    std::atomic<size_t> next{0}, bad{0}; vector<std::string> said(jobs.size()); vector<std::thread> crew;
    for (int t = 0; t < threads; t++) crew.emplace_back([&] {
        for (size_t i; (i = next++) < jobs.size();)
            try { said[i] = job(jobs[i][0], jobs[i][1], jobs[i][2]); } catch (std::exception& e) { said[i] = std::string("FAILED ") + e.what(); bad++; }
    });
    for (auto& t : crew) t.join();
    for (size_t i = 0; i < jobs.size(); i++) printf("%s\t%s\n", jobs[i][1].c_str(), said[i].c_str());
    fprintf(stderr, "%zu models, %zu failed\n", jobs.size(), bad.load());
    return bad ? 1 : 0;
}
